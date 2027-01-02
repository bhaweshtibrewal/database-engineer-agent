import importlib.util
import pathlib
import tempfile

ROOT = pathlib.Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location("prove", ROOT / "skills/database-engineer-agent/scripts/prove.py")
pv = importlib.util.module_from_spec(spec)
spec.loader.exec_module(pv)


def test_ordered_migrations_stop_before_new():
    with tempfile.TemporaryDirectory() as tmp:
        for n in ("002_b.sql", "001_a.sql", "003_c.sql"):
            (pathlib.Path(tmp) / n).write_text("select 1;")
        got = [p.name for p in pv.ordered_migrations(tmp, str(pathlib.Path(tmp) / "003_c.sql"))]
        assert got == ["001_a.sql", "002_b.sql"]


def test_new_file_must_be_in_folder():
    with tempfile.TemporaryDirectory() as tmp:
        try:
            pv.ordered_migrations(tmp, "elsewhere/009_x.sql")
        except ValueError:
            return
    raise AssertionError("expected ValueError")


def test_parse_assertions():
    out = "anon cannot read|t\ntenant B sees nothing|f\nnoise line\n"
    assert pv.parse_assertions(out) == [("anon cannot read", True), ("tenant B sees nothing", False)]


def test_schema_diff_ignores_noise():
    a = "-- dump\nSET x = 1;\nCREATE TABLE t (id int);\n"
    b = "-- other dump\nSET x = 2;\nCREATE TABLE t (id int);\n"
    assert pv.schema_diff(a, b) == []
    assert pv.schema_diff(a, b + "CREATE TABLE u (id int);\n") == ["+CREATE TABLE u (id int);"]


def test_only_local_dsn_and_mask():
    assert pv.is_local_dsn("postgresql://app@localhost:5432/scratch")
    assert not pv.is_local_dsn("postgresql://db.example.org:5432/prod")
    assert "***" in pv.mask("postgresql://app:not-a-real-pass@localhost/x")


def test_only_a_plain_local_address_counts_as_local():
    good = ["postgresql://localhost/x", "postgres://me:pw@127.0.0.1:5433/x", "postgresql://me@[::1]:5432/x?sslmode=disable"]
    bad = ["postgresql://localhost/x?host=db.example.org", "postgresql://localhost/x?hostaddr=203.0.113.9",
           "postgresql://localhost:5432,db.example.org:5432/x", "postgresql://localhost/x#?host=db.example.org",
           "postgresql://localhost/x?sslmode=disable&service=prod", "postgresql://localhost/x?%68ost=db.example.org",
           "postgresql://a@localhost" + "@db.example.org/x", "host=localhost dbname=x", "postgresql:///x", "x", "",
           "postgresql://localhost.example.org/x", "postgresql://localhost/x\n?host=db.example.org"]
    assert [d for d in good if not pv.is_local_dsn(d)] == []
    assert [d for d in bad if pv.is_local_dsn(d)] == []


def test_settings_of_the_computer_cannot_redirect_it():
    old = dict(pv.os.environ)
    try:
        pv.os.environ.update(PGHOSTADDR="203.0.113.9", PGSERVICE="prod", PGPASSWORD="kept")
        env = pv.local_env()
        assert "PGHOSTADDR" not in env and "PGSERVICE" not in env and env["PGPASSWORD"] == "kept"
    finally:
        pv.os.environ.clear()
        pv.os.environ.update(old)


def test_a_file_with_a_backslash_never_reaches_the_psql_reader():
    def body(tmp):
        keep, seen = pv.run, []
        pv.run = lambda cmd, **kw: "psql (PostgreSQL) 17.2" if cmd[1] == "--version" else seen.append(cmd) or ""
        try:
            f = pathlib.Path("a.sql")
            for sql in ("\\! ls", "select 1; \\i /etc/hosts", "select 'a\\d'", "\\restrict abc\nselect 1;\n\\unrestrict abc\n"):
                f.write_text(sql)
                pv.psql_file("postgresql://localhost/x", f)
                assert "-f" not in seen[-1] and seen[-1][-2] == "-c" and seen[-1][-1].startswith("\n"), sql
            assert seen[-1][-1].split() == ["select", "1;"]
            f.write_text("select 1;")
            pv.psql_file("postgresql://localhost/x", f)
            assert seen[-1][-2:] == ["-f", "a.sql"]
            for text, answer in (("select '\\';" + " " * pv.MAX_DIRECT, "17.2"), ("select '\\';", "psql (PostgreSQL) 14.9")):
                f.write_text(text)
                pv.run = lambda cmd, **kw: answer
                try:
                    pv.psql_file("postgresql://localhost/x", f)
                    raise AssertionError("it ran")
                except RuntimeError as e:
                    assert "was not run" in str(e)
        finally:
            pv.run = keep
    _in_empty_dir(body)


def test_refuses_remote_dsn():
    assert pv.main(["--migrations", ".", "--new", "x.sql", "--assert", "a.sql", "--rollback", "r.sql",
                    "--dsn", "postgresql://db.example.org/prod"]) == 2


def test_schema_diff_ignores_restrict_keys():
    a = "\\restrict keyA1\nCREATE TABLE t (id int);\n\\unrestrict keyA1\n"
    b = "\\restrict keyB2\nCREATE TABLE t (id int);\n\\unrestrict keyB2\n"
    assert pv.schema_diff(a, b) == []


def _in_empty_dir(body):
    import os
    import tempfile
    old = os.getcwd()
    with tempfile.TemporaryDirectory() as tmp:
        os.chdir(tmp)
        try:
            assert not os.path.exists(".crew")
            body(tmp)
        finally:
            os.chdir(old)


def test_runs_with_no_crew_folder_and_reads_profile():
    import contextlib, io, os
    def body(tmp):
        assert pv.load_profile(".crew/profile.md") == {}
        with contextlib.redirect_stdout(io.StringIO()):
            rc = pv.main(["--migrations", "m", "--new", "m/001.sql", "--assert", "a.sql", "--rollback", "r.sql",
                          "--dsn", "postgresql://db.example.com/x"])
        assert rc == 2, "refuses a non-local database before touching Docker"
        os.makedirs(".crew")
        with open(".crew/database-engineer-agent.md", "w") as fh:
            fh.write("postgres_image: postgres:17\n")
        facts = pv.load_profile(".crew/profile.md")
        assert pv._pick(None, facts, "postgres_image", str, "postgres:16") == "postgres:17"
        assert pv._pick("postgres:15", facts, "postgres_image", str, "postgres:16") == "postgres:15"
    _in_empty_dir(body)


# Supabase-style migrations name roles that a plain Postgres does not have.

ARGS = ["--migrations", "m", "--new", "m/002_hide.sql", "--assert", "assert.sql", "--rollback", "rollback.sql", "--profile", "none.md"]
FILES = {
    "m/001_members.sql": """create schema private;
create table public.members (tenant_id int not null, user_id uuid not null references auth.users(id));
create table public.projects (id int primary key, tenant_id int not null, name text, webhook_secret text);
alter table public.members enable row level security;
alter table public.projects enable row level security;
create function private.my_tenant_ids() returns setof int language sql stable security definer set search_path = '' as
$$ select tenant_id from public.members where user_id = auth.uid() $$;
revoke all on function private.my_tenant_ids() from public;
grant usage on schema private to authenticated;
grant execute on function private.my_tenant_ids() to authenticated;
revoke all on table public.projects from anon, authenticated;
grant select on table public.projects to authenticated;
create policy projects_read on public.projects for select using (tenant_id in (select private.my_tenant_ids()));
""",
    "m/002_hide.sql": """begin;
revoke select on table public.projects from anon, authenticated;
grant select (id, tenant_id, name) on public.projects to authenticated;
commit;
""",
    "assert.sql": """begin;
insert into auth.users (id) values ('aaaaaaaa-aaaa-aaaa-aaaa-aaaaaaaaaaaa'), ('bbbbbbbb-bbbb-bbbb-bbbb-bbbbbbbbbbbb');
insert into public.members values (1, 'aaaaaaaa-aaaa-aaaa-aaaa-aaaaaaaaaaaa'), (2, 'bbbbbbbb-bbbb-bbbb-bbbb-bbbbbbbbbbbb');
insert into public.projects values (1, 1, 'a', 'x'), (2, 2, 'b', 'y'), (3, 2, 'c', 'z');
select 'anon has no select on projects', not has_table_privilege('anon', 'public.projects', 'select');
select 'a new table is open to anon until it is revoked', has_table_privilege('anon', 'public.members', 'select');
set local role authenticated;
set local request.jwt.claims = '{"sub": "aaaaaaaa-aaaa-aaaa-aaaa-aaaaaaaaaaaa", "role": "authenticated"}';
select 'tenant A reads 1 row', count(id) = 1 from public.projects;
set local request.jwt.claims = '{"sub": "bbbbbbbb-bbbb-bbbb-bbbb-bbbbbbbbbbbb", "role": "authenticated"}';
select 'tenant B reads 2 rows and none of A', count(id) = 2 and bool_and(tenant_id = 2) from public.projects;
rollback;
""",
    "rollback.sql": """begin;
revoke select on table public.projects from authenticated;
grant select on table public.projects to authenticated;
commit;
""",
}


def _run(argv):
    import contextlib
    import io
    out = io.StringIO()
    with contextlib.redirect_stdout(out):
        code = pv.main(argv)
    return code, out.getvalue()


def _project():
    for name, text in FILES.items():
        p = pathlib.Path(name)
        p.parent.mkdir(exist_ok=True)
        p.write_text(text)


def _fake(calls, error=None):
    """Swap psql and pg_dump for a recorder. Returns the function that puts them back."""
    keep = pv.psql_file, pv.run

    def psql_file(dsn, path):
        calls.append(pathlib.Path(path).name)
        if error and pathlib.Path(path).name == "001_members.sql":
            raise RuntimeError(error)
        return "ok|t\n"

    pv.psql_file = psql_file
    pv.run = lambda cmd, **kw: "0" if pv.OBJECTS in cmd else "f" if pv.POWER in cmd else calls.append(cmd[0]) or ""

    def back():
        pv.psql_file, pv.run = keep
    return back


LOCAL = ["--dsn", "postgresql://postgres@127.0.0.1:1/x"]


def test_setup_runs_before_the_first_migration():
    def body(tmp):
        _project()
        pathlib.Path("mine.sql").write_text("select 1;")
        for setup, name in (("supabase", "supabase_setup.sql"), ("mine.sql", "mine.sql")):
            calls = []
            back = _fake(calls)
            try:
                assert _run(ARGS + LOCAL + ["--setup", setup])[0] == 0
            finally:
                back()
            assert calls[:4] == [name, "001_members.sql", "pg_dump", "002_hide.sql"], calls
    _in_empty_dir(body)


def test_a_database_that_is_not_empty_is_not_touched():
    def body(tmp):
        _project()
        for answer in ("3", ""):  # tables found, or no clear answer
            calls = []
            back = _fake(calls)
            pv.run = lambda cmd, **kw: answer
            try:
                assert _run(ARGS + LOCAL)[0] == 2
            finally:
                back()
            assert calls == [], calls
    _in_empty_dir(body)


def test_a_missing_role_gives_the_way_out():
    def body(tmp):
        _project()
        back = _fake([], 'psql failed: ERROR:  role "anon" does not exist')
        try:
            code, out = _run(ARGS + LOCAL)
        finally:
            back()
        assert code == 1 and "--setup supabase" in out and 'role "anon" does not exist' in out
    _in_empty_dir(body)


def test_a_missing_setup_file_stops_before_the_database():
    def body(tmp):
        _project()
        calls = []
        back = _fake(calls)
        try:
            code, out = _run(ARGS + LOCAL + ["--setup", "nowhere.sql"])
        finally:
            back()
        assert code == 2 and "nowhere.sql" in out and calls == []
    _in_empty_dir(body)


def test_supabase_setup_on_a_real_postgres():
    """Runs only where the Postgres server programs are on PATH. Local, no Docker, no network."""
    import shutil
    import socket
    import subprocess
    if not all(shutil.which(x) for x in ("initdb", "pg_ctl", "psql", "pg_dump")):
        print("skipped the real Postgres run: initdb is not on PATH")
        return

    def body(tmp):
        _project()
        if subprocess.run(["initdb", "-D", "data", "-U", "postgres", "-A", "trust"], capture_output=True).returncode:
            print("skipped the real Postgres run: initdb did not work here")
            return
        with socket.socket() as s:
            s.bind(("127.0.0.1", 0))
            port = s.getsockname()[1]
        opts = f"-p {port} -c listen_addresses=127.0.0.1 -c unix_socket_directories=''"
        subprocess.run(["pg_ctl", "-D", "data", "-o", opts, "-l", "log", "-w", "start"], check=True, stdout=subprocess.DEVNULL)
        try:
            dsn = ["--dsn", f"postgresql://postgres@127.0.0.1:{port}/postgres", "--superuser-ok"]
            url = f"postgresql://{{}}@127.0.0.1:{port}/postgres"
            subprocess.run(["psql", "-qX", "-d", dsn[1], "-c", "create role plain login; create role maker login createrole; "
                            "create role runner login; grant pg_execute_server_program to runner; create role boss login; grant postgres to boss"], check=True)
            power = lambda who: pv.run(["psql", "-XAt", "-d", url.format(who), "-c", pv.POWER]).strip()
            assert [power(x) for x in ("postgres", "plain", "runner", "boss")] == ["t", "f", "t", "t"]
            code, out = _run(ARGS + dsn[:2])
            assert code == 2 and "--superuser-ok" in out and "Nothing was run" in out, out
            code, out = _run(ARGS + dsn)
            assert code == 1 and "--setup supabase" in out, out
            for db in ("one", "two"):
                subprocess.run(["psql", "-qX", "-d", dsn[1], "-c", f"create database {db}"], check=True)
                code, out = _run(ARGS + ["--dsn", f"postgresql://postgres@127.0.0.1:{port}/{db}", "--setup", "supabase", "--superuser-ok"])
                again = _run(ARGS + ["--dsn", f"postgresql://postgres@127.0.0.1:{port}/{db}"])
                assert again[0] == 2 and "already holds" in again[1], again
                # The real psql: no command starts, plain backslashes and more than one result come through.
                for sql in ("\\! touch ran.txt", "select 1; \\! touch ran.txt", "select 1 \\g ran.txt", "\\o ran.txt\nselect 1;",
                            "copy members from stdin;\n/*\n\\.\n\\! touch ran.txt\n", "select $\u00e9$ ' $\u00e9$; \\! touch ran.txt",
                            "select e'a'\n'\\''; \\! touch ran.txt --'"):
                    pathlib.Path("trick.sql").write_text(sql, encoding="utf-8")
                    try:
                        pv.psql_file(f"postgresql://postgres@127.0.0.1:{port}/{db}", pathlib.Path("trick.sql"))
                        raise AssertionError("no error for " + sql)
                    except RuntimeError:
                        assert not pathlib.Path("ran.txt").exists(), sql
                pathlib.Path("fine.sql").write_text("select 'one', '7' ~ '^\\d$'; select 'two', 'x' ~ '^\\d$';")
                got = pv.psql_file(f"postgresql://postgres@127.0.0.1:{port}/{db}", pathlib.Path("fine.sql"))
                assert pv.parse_assertions(got) == [("one", True), ("two", False)], got
                assert code == 0 and out.count("pass  ") == 4 and "schema diff: empty" in out, out
        finally:
            subprocess.run(["pg_ctl", "-D", "data", "-m", "immediate", "stop"], capture_output=True)
    _in_empty_dir(body)


# Independent review of 2026-12-31.
def test_a_check_that_answers_null_failed():
    assert pv.parse_assertions("anon cannot read|t\nB sees 0 of A|\n") == [("anon cannot read", True), ("B sees 0 of A", False)]
    assert pv.no_answer("a|t\nb|\nc|1\nf\nplain text\n") == 2

    def body(tmp):
        _project()
        back = _fake([])
        pv.psql_file = lambda dsn, path: "one|t\ntwo|\n"
        try:
            code, out = _run(ARGS + LOCAL)
        finally:
            back()
        assert code == 1 and "FAIL  two" in out, out
    _in_empty_dir(body)


def _docker(ready):
    """Stand-ins for docker, pg_isready, psql and pg_dump. Returns the list of docker calls and the function that puts all back."""
    import types
    keep, calls = (pv.subprocess, pv.shutil, pv.time), []

    def run(cmd, **kw):
        calls.append(cmd)
        out = {"run": "c1\n", "port": "127.0.0.1:5\n"}.get(cmd[1], "") if cmd[0] == "docker" else ""
        return types.SimpleNamespace(returncode=0 if cmd[0] == "docker" or ready else 1, stdout=out, stderr="not here")
    pv.subprocess = types.SimpleNamespace(run=run, DEVNULL=None)
    pv.shutil = types.SimpleNamespace(which=lambda x: x)
    pv.time = types.SimpleNamespace(sleep=lambda s: None)

    def back():
        pv.subprocess, pv.shutil, pv.time = keep
    return calls, back


def test_a_profile_cannot_choose_the_image_freely():
    def body(tmp):
        _project()
        args = ARGS[:-1] + ["profile.md"]
        for image, extra, ok in (("evil.example/pg:latest", [], False), ("postgres.evil.example/x", [], False), ("--privileged", [], False),
                                 ("postgres:17-alpine", [], True), ("docker.io/library/postgres:16", [], True),
                                 ("evil.example/pg:latest", ["--image", "mine/pg:1"], True)):
            pathlib.Path("profile.md").write_text(f"postgres_image: {image}\n")
            calls, back = _docker(ready=True)
            try:
                code, out = _run(args + extra)
            finally:
                back()
            started = [c[-1] for c in calls if c[:2] == ["docker", "run"]]
            assert started == ([extra[1] if extra else image] if ok else []), (image, started)
            assert ok or code == 2 and "--image" in out, out
    _in_empty_dir(body)


def test_a_container_that_never_gets_ready_is_stopped():
    def body(tmp):
        _project()
        calls, back = _docker(ready=False)
        try:
            code, out = _run(ARGS)
        finally:
            back()
        assert code == 2 and "did not become ready" in out and ["docker", "stop", "c1"] in calls, (code, out)
    _in_empty_dir(body)


# Found on 2 Jan 2027.
def test_a_changed_line_inside_a_function_is_a_difference():
    dump = """SET statement_timeout = 0;
CREATE FUNCTION public.pay() RETURNS void
    LANGUAGE sql
    AS $$
UPDATE bills
SET status = '%s'
%s
$$;

-- %s
CREATE TABLE t (id int);
"""
    a = dump % ("paid", "-- keep", "one")
    assert pv.schema_diff(a, dump % ("paid", "-- keep", "two")) == []
    assert pv.schema_diff(a, dump % ("open", "-- keep", "one")) == ["-SET status = 'paid'", "+SET status = 'open'"]
    short = "CREATE FUNCTION f() RETURNS int\n    LANGUAGE sql\n    AS $$ select 1 $$;\n-- note %s\n"
    assert pv.schema_diff(short % 1, short % 2) == []


def test_a_missing_file_stops_before_anything_starts():
    def body(tmp):
        _project()
        for flag, value in (("--new", "m/009_none.sql"), ("--new", "002_hide.sql"), ("--assert", "none.sql"), ("--rollback", "none.sql"),
                            ("--migrations", "nowhere")):
            args = list(ARGS)
            args[args.index(flag) + 1] = value
            calls, back = _docker(ready=True)
            try:
                code, out = _run(args)
            finally:
                back()
            assert code == 2 and "Nothing was run" in out and calls == [], (flag, value, code, out, calls)
    _in_empty_dir(body)


def test_a_missing_psql_is_one_clear_line():
    def body(tmp):
        _project()
        keep = pv.subprocess.run

        def gone(cmd, **kw):
            raise FileNotFoundError(2, "No such file or directory", cmd[0])
        pv.subprocess.run = gone
        try:
            code, out = _run(ARGS + LOCAL)
        finally:
            pv.subprocess.run = keep
        assert code == 2 and "psql is not on PATH" in out, out
    _in_empty_dir(body)


def test_a_file_with_a_backslash_and_a_byte_order_mark_or_another_encoding():
    def body(tmp):
        keep, seen = pv.run, []
        pv.run = lambda cmd, **kw: "psql (PostgreSQL) 17.2" if cmd[1] == "--version" else seen.append(cmd) or ""
        try:
            f = pathlib.Path("a.sql")
            f.write_bytes("select 'a\\d';".encode("utf-8-sig"))
            pv.psql_file("postgresql://localhost/x", f)
            assert seen[-1][-1] == "\nselect 'a\\d';", seen[-1]
            f.write_bytes("select 'caf\u00e9\\d';".encode("latin-1"))
            try:
                pv.psql_file("postgresql://localhost/x", f)
                raise AssertionError("it ran")
            except RuntimeError as e:
                assert "UTF-8" in str(e)
        finally:
            pv.run = keep
    _in_empty_dir(body)


def test_a_password_without_a_user_is_hidden():
    dsn = "postgresql://:not-a-real-pass@localhost/x"
    assert pv.is_local_dsn(dsn) and "not-a-real-pass" not in pv.mask(dsn)


def test_a_password_is_hidden_in_every_form_of_address():
    for dsn in ("postgres://u:s3cret@h/db", "postgres://:s3cret@h/db", "postgresql+asyncpg://u:s3cret@h/db", " postgres://u:s3cret@h/db"):
        assert "s3cret" not in pv.mask(dsn) and "h/db" in pv.mask(dsn), pv.mask(dsn)
    assert pv.mask("postgres://h:5432/db") == "postgres://h:5432/db"
