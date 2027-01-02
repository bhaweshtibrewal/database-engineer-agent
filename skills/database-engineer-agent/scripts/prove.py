#!/usr/bin/env python3
"""Prove one migration in a throwaway Postgres. Python standard library only.

It never touches a shared database: it refuses any host that is not local.

Flow:
  1. Start a throwaway Postgres in Docker (or use --dsn for a local throwaway database you made).
     With --setup, run that file first: roles and schemas your migrations expect to find.
  2. Apply every migration before the new one, in file-name order. Dump the schema ("before").
  3. Apply the new migration. Run the assertions file. Each assertion query returns rows of (name, ok).
  4. Apply the rollback. Dump the schema ("after"). The diff with "before" must be empty.
  5. Print pass or fail per assertion. Exit 1 on any fail or a non-empty diff.

Example assertions file:
    select 'anon cannot read invoices', not has_table_privilege('anon', 'public.invoices', 'select');
    select 'tenant B sees 0 of A''s rows', count(*) = 0 from as_user_b_invoices();

Usage:
    python3 prove.py --migrations migrations --new migrations/031_invoices.sql \
        --assert proofs/031_assert.sql --rollback proofs/031_rollback.sql
Supabase: a plain Postgres has no anon, authenticated or service_role and no auth.uid(). Add --setup supabase to create
stand-ins (scripts/supabase_setup.sql) or --setup FILE for your own. On a --dsn server the roles stay after the run.
Needs psql and pg_dump on PATH, plus Docker unless --dsn is given. A --dsn login that is a superuser can start programs on your
computer (copy ... from program), so it needs --superuser-ok. Exit code: 0 proved, 1 a check failed, 2 nothing was run.
"""
from __future__ import annotations

import argparse
import difflib
import os
import re
import shutil
import subprocess
import sys
import time
from pathlib import Path

NOISE = re.compile(r"^(--|SET |SELECT pg_catalog\.set_config|\\restrict|\\unrestrict)|^\s*$")


def ordered_migrations(folder: str, new: str) -> list[Path]:
    """Migrations that sort before the new file, by name. The new file must live in the folder."""
    files = sorted(p for p in Path(folder).glob("*.sql"))
    names = [p.name for p in files]
    if Path(new).name not in names:
        raise ValueError(f"{new} is not in {folder}")
    return files[: names.index(Path(new).name)]


def parse_assertions(text: str) -> list[tuple[str, bool]]:
    """psql -A -t -F '|' output: one 'name|t' or 'name|f' per line. 'name|' is an answer of NULL: that check proved nothing, so it failed."""
    out = []
    for line in text.splitlines():
        if "|" not in line:
            continue
        name, _, ok = line.rpartition("|")
        if ok.strip() in ("t", "f", ""):
            out.append((name.strip(), ok.strip() == "t"))
    return out


def no_answer(text: str) -> int:
    """Rows that could be a check but say something else than t or f, or give t or f without a name."""
    return sum(1 for x in text.splitlines() if x.strip() in ("t", "f") or "|" in x and x.rpartition("|")[2].strip() not in ("t", "f", ""))


def schema_lines(dump: str) -> list[str]:
    """The lines that count. Inside the text of a function that is every line, also a comment or one that starts with SET."""
    out, tag = [], None
    for line in dump.splitlines():
        if tag:
            tag = None if tag in line else tag
        elif NOISE.match(line):
            continue
        else:
            m = re.match(r"[ \t]+AS (\$\w*\$)", line)
            tag = m[1] if m and m[1] not in line[m.end():] else None
        out.append(line)
    return out


def schema_diff(before: str, after: str) -> list[str]:
    found = list(difflib.unified_diff(schema_lines(before), schema_lines(after), "before", "after", lineterm="", n=0))
    return [l for l in found[2:] if l.startswith(("+", "-"))]  # the first two lines are the names of the two sides


# The whole address has to fit this shape. libpq takes more than one host, a host after "?" and a "#" that URL parsers
# read in another way, so anything that is not plainly this machine is refused, not interpreted.
LOCAL_DSN = re.compile(r"postgres(?:ql)?://(?:[^@/?#,\s]*@)?(?:localhost|127\.0\.0\.1|\[::1\])(?::\d{1,5})?"
                       r"(?:/[^/?#\s]*)?(?:\?(?P<query>[^#\s]*))?")
SAFE_OPTIONS = {"sslmode", "application_name", "connect_timeout", "client_encoding"}
# Settings of the computer that can send a local address somewhere else.
REDIRECTS = ("PGHOST", "PGHOSTADDR", "PGPORT", "PGSERVICE", "PGSERVICEFILE", "PGDATABASE")
# The two lines pg_dump writes for psql. The server does not know them.
DUMP_LINES = re.compile(r"^\\(?:un)?restrict \w+[ \t]*\r?$", re.M)
MAX_DIRECT = 100_000  # bytes: the shortest limit of one argument among common systems, with room to spare
# Anything a person or a tool made: tables, views, sequences, functions, types and schemas.
OBJECTS = """with s as (select oid from pg_namespace where nspname !~ '^pg_' and nspname <> 'information_schema')
 select (select count(*) from pg_class where relnamespace in (select oid from s))
 + (select count(*) from pg_proc where pronamespace in (select oid from s))
 + (select count(*) from pg_type where typnamespace in (select oid from s))
 + (select count(*) from s) - (select count(*) from pg_namespace where nspname = 'public')"""


# May this login start programs on the computer (copy ... from program), itself or through a role it can take or give itself?
POWER = """select coalesce(bool_or(pg_has_role(session_user, oid, 'member')), false)
 or (select rolcreaterole and current_setting('server_version_num')::int < 160000 from pg_roles where rolname = session_user)
 from pg_roles where rolsuper or rolname in ('pg_execute_server_program', 'pg_write_server_files')"""
# The only image a profile may name. A profile can come with a cloned repo, and an image is a program.
OFFICIAL = re.compile(r"(?:docker\.io/)?(?:library/)?postgres(?::[\w.-]{1,128})?(?:@sha256:[0-9a-f]{64})?")


def is_local_dsn(dsn: str) -> bool:
    m = LOCAL_DSN.fullmatch(dsn)
    return bool(m) and all(o.split("=", 1)[0] in SAFE_OPTIONS for o in (m["query"] or "").split("&") if o)


def local_env() -> dict[str, str]:
    return {k: v for k, v in os.environ.items() if k not in REDIRECTS}


def mask(dsn: str) -> str:
    return re.sub(r"//([^:/@]*):[^@]+@", r"//\1:***@", dsn)


def run(cmd: list[str], dsn: str | None = None, check: bool = True) -> str:
    try:
        p = subprocess.run(cmd, capture_output=True, text=True, env=local_env(), stdin=subprocess.DEVNULL)
    except FileNotFoundError:
        raise RuntimeError(f"{cmd[0]} is not on PATH") from None
    if check and p.returncode != 0:
        raise RuntimeError(f"{cmd[0]} failed: {p.stderr.strip()[:400]}")
    return p.stdout


def psql_file(dsn: str, path: Path) -> str:
    """Run a SQL file. psql acts on backslash commands, which can open files, start programs or connect elsewhere. Only a
    file without a single backslash is sure to hold none. So a file with one goes to the server as it is and psql never reads it."""
    psql = ["psql", "-X", "-q", "-A", "-t", "-F", "|", "-v", "ON_ERROR_STOP=1", "-d", dsn]
    if b"\\" not in path.read_bytes():
        return run([*psql, "-f", str(path)])
    try:
        text = path.read_text(encoding="utf-8-sig")
    except UnicodeDecodeError:
        raise RuntimeError(f"{path.name} was not run: it holds a backslash and is not saved as UTF-8.") from None
    sql = "\n" + DUMP_LINES.sub("", text)  # psql reads -c as a command only when "\" comes first
    if len(sql.encode()) > MAX_DIRECT:
        raise RuntimeError(f"{path.name} was not run: it holds a backslash and is too long to send in one piece. Split it.")
    version = re.search(r"\d+", run(["psql", "--version"]))
    if not version or int(version[0]) < 15:
        raise RuntimeError(f"{path.name} was not run: it holds a backslash, which needs psql 15 or newer here.")
    try:
        return run([*psql, "-c", sql])
    except RuntimeError as e:
        raise RuntimeError(f"{path.name}: {e} (a file with a backslash runs as one transaction, without psql commands)") from None


def start_docker(image: str) -> tuple[str, str]:
    if not shutil.which("docker"):
        raise RuntimeError("Docker not found. Pass --dsn for a local throwaway database instead.")
    cid = run(["docker", "run", "-d", "--rm", "-e", "POSTGRES_HOST_AUTH_METHOD=trust", "-p", "127.0.0.1::5432", image]).strip()
    try:
        port = run(["docker", "port", cid, "5432/tcp"]).strip().splitlines()[0].rsplit(":", 1)[1]
        dsn = f"postgresql://postgres@127.0.0.1:{port}/postgres"
        for _ in range(60):
            if subprocess.run(["pg_isready", "-d", dsn], capture_output=True, env=local_env()).returncode == 0:
                return cid, dsn
            time.sleep(1)
        raise RuntimeError("Postgres did not become ready in 60 seconds")
    except BaseException:  # also Ctrl+C: nobody else knows this container
        subprocess.run(["docker", "stop", cid], capture_output=True)
        raise


SUPABASE_SETUP = Path(__file__).resolve().with_name("supabase_setup.sql")
MISSING = re.compile(r'role "(?:anon|authenticated|service_role)" does not exist|schema "auth" does not exist')


def setup_file(value: str | None) -> Path | None:
    """--setup supabase is the file beside this script. Anything else is a path."""
    if not value:
        return None
    path = SUPABASE_SETUP if value == "supabase" else Path(value)
    if not path.is_file():
        raise ValueError(f"setup file not found: {value}")
    return path


MEMBER = "database-engineer-agent"


def load_profile(path, member=MEMBER):
    """Key: value facts from the crew profile and this member's file beside it (.crew/<member>.md).

    A missing folder or file gives an empty dict, so the script runs the same with no .crew/ at all.
    Only plain keys are read; secrets never belong in these files.
    """
    import os
    import re
    facts = {}
    if not path:
        return facts
    folder = os.path.dirname(os.path.abspath(path))
    for p in (path, os.path.join(folder, member + ".md")):
        try:
            with open(p, encoding="utf-8") as fh:
                for line in fh:
                    m = re.match(r"^([a-z][a-z0-9_]*):[ \t]*(.*?)\s*$", line)
                    if m and m.group(2):
                        facts[m.group(1)] = m.group(2)
        except (OSError, UnicodeDecodeError):
            continue
    return facts


def _pick(cli, facts, key, cast, default):
    """Command-line value first, then the profile key, then the built-in default."""
    if cli is not None:
        return cli
    try:
        return cast(facts[key])
    except (KeyError, ValueError, TypeError):
        return default


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--migrations", required=True)
    ap.add_argument("--new", required=True)
    ap.add_argument("--assert", dest="assertions", required=True)
    ap.add_argument("--rollback", required=True)
    ap.add_argument("--dsn", help="a LOCAL throwaway database; default: start one in Docker")
    ap.add_argument("--setup", help="SQL file to run before the first migration (the word supabase uses the file that ships with this script)")
    ap.add_argument("--image", default=None, help="Postgres image (profile key postgres_image, default postgres:16)")
    ap.add_argument("--profile", default=".crew/profile.md", help="crew profile with project facts (default .crew/profile.md; a missing file is fine)")
    ap.add_argument("--superuser-ok", action="store_true", help="use a --dsn login that can start programs on this computer: only when you "
                    "wrote or read every SQL file")
    a = ap.parse_args(argv)
    facts = load_profile(a.profile)
    if not a.dsn and a.image is None and not OFFICIAL.fullmatch(facts.get("postgres_image", "postgres")):
        print(f"Refusing: the profile names the image {facts['postgres_image'][:120]!r}. From a profile only the official postgres image is started, "
              "because a profile can come with somebody else's repo. If you trust the image, name it yourself with --image.")
        return 2
    a.image = _pick(a.image, facts, "postgres_image", str, "postgres:16")
    try:
        setup = setup_file(a.setup)
        for name in (a.new, a.assertions, a.rollback):
            if not Path(name).is_file():
                raise ValueError(f"file not found: {name}. Nothing was run.")
        try:
            ordered_migrations(a.migrations, a.new)
        except ValueError as e:
            raise ValueError(f"{e}. Nothing was run.") from None
    except ValueError as e:
        print(e)
        return 2
    cid = None
    if a.dsn:
        if not is_local_dsn(a.dsn):
            print("Refusing: --dsn must be one plain address on this computer, like postgresql://me@localhost:5432/scratch. "
                  "This runner is for throwaway databases only.")
            return 2
        dsn = a.dsn
        try:  # localhost can be a tunnel to a real database, so an address alone is not enough
            found = int(run(["psql", "-X", "-A", "-t", "-d", dsn, "-c", OBJECTS]).strip())
        except (RuntimeError, ValueError) as e:
            print(f"Could not look into the database first: {e}")
            return 2
        if found:
            print(f"Refusing: this database already holds {found} object(s), so it is not an empty throwaway one. Nothing was run.")
            return 2
        if not a.superuser_ok and run(["psql", "-X", "-A", "-t", "-d", dsn, "-c", POWER], check=False).strip() != "f":
            print("Refusing: this login is a superuser or can become one that starts programs, so a SQL file could start a program on this computer. "
                  "Leave --dsn out to use Docker or use a login without that right. When you wrote or read every SQL file, add --superuser-ok. "
                  "Nothing was run.")
            return 2
    else:
        try:
            cid, dsn = start_docker(a.image)
        except (RuntimeError, OSError) as e:
            print(f"Nothing was proved. {e}")
            return 2
    print(f"Throwaway database: {mask(dsn)}")
    try:
        if setup:
            psql_file(dsn, setup)
        for m in ordered_migrations(a.migrations, a.new):
            psql_file(dsn, m)
        before = run(["pg_dump", "--schema-only", "-d", dsn])
        psql_file(dsn, Path(a.new))
        said = psql_file(dsn, Path(a.assertions))
        results = parse_assertions(said)
        for name, ok in results:
            print(f"{'pass' if ok else 'FAIL'}  {name}")
        if no_answer(said):
            print(f"NOTE  {no_answer(said)} row(s) of the assertions file are no check: a check gives a name and true or false")
        psql_file(dsn, Path(a.rollback))
        diff = schema_diff(before, run(["pg_dump", "--schema-only", "-d", dsn]))
        print("rollback schema diff: " + ("empty" if not diff else f"{len(diff)} lines"))
        for line in diff[:40]:
            print("  " + line)
        bad = (not results) or any(not ok for _, ok in results) or bool(diff)
        if not results:
            print("FAIL  the assertions file returned no rows")
        return 1 if bad else 0
    except RuntimeError as e:
        print(f"FAIL  {e}")
        if MISSING.search(str(e)) and not setup:
            print("This is a plain Postgres. Your SQL names Supabase roles or its auth schema. Run again with --setup supabase.")
        return 1
    finally:
        if cid:
            subprocess.run(["docker", "stop", cid], capture_output=True)


if __name__ == "__main__":
    sys.exit(main())
