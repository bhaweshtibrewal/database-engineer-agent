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
