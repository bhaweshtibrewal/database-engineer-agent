# Changelog

All notable changes to Database Engineer are listed here. Versions follow semantic versioning.

## v0.4.5

- Fixed: `prove.py` called a rollback clean when it left a function changed in a line that starts with `SET` or `--`. Every line inside a function counts now.
- Fixed: A wrong file name or a folder without the new migration gave a Python error, often after Docker had started. It is one line and exit 2 now, before anything runs.
- Fixed: Without `psql` on the computer `--dsn` gave a Python error. It says so in one line now.
- Fixed: A file with a backslash and a byte order mark failed with a syntax error. It runs now. One that is not UTF-8 is named.
- Fixed: A password in a `--dsn` address with no user name was printed. It is hidden now.

## v0.4.4

- The public text no longer names specific AI tools: it says any AI assistant or agent.
- The checks on GitHub also run on Python 3.9, the Python that comes with a Mac.

## v0.4.3

- The page has a new title: "Database Engineer: database changes you can test first and undo". What it runs in stands in the first line under it.
- New part "Make this agent better": how to report a wrong answer or change the text in the browser, without a terminal.
- `tools/check_repo.py` is the crew's current copy.

## v0.4.2

- Fixed: a check in the assertions file that answered NULL was dropped, so the run could end with exit 0 although one check proved nothing. It counts as failed now. Rows that say neither true nor false are named.
- Fixed: `prove.py` started any Docker image that `.crew/profile.md` named, also in a repo that came from somebody else. From the profile it starts only the official `postgres` image now. If your profile names another one, for example with PostGIS, add `--image` with that name to the command.
- Fixed: with `--dsn` and a superuser login a migration could start a program on your computer (`copy ... from program`). Such a login is refused now. If you wrote or read every SQL file, add `--superuser-ok`. With Docker nothing changes.
- Fixed: a Docker container that did not get ready in 60 seconds was left running and you saw a Python error. It is stopped now, and the run ends with one clear line and exit 2.

## v0.4.1

- `prove.py --setup supabase` creates stand-in Supabase roles, `auth.users`, `auth.uid()` and the open default grants before the first migration. A plain Postgres has none of them, so our own examples stopped with `role "anon" does not exist`.
- `--setup FILE` runs your own file first, for other roles or schemas.
- A failed SQL file now prints one clear line and exits 1. When a Supabase role is missing it names the flag to add.
- Fixed: `prove.py --dsn` could reach a database on another computer through a second host, `?host=`, a `#` or a setting such as `PGHOSTADDR`. It now takes one plain local address only.
- `prove.py --dsn` looks first and stops when the database already holds a table, view, function, type or schema, because localhost can be a tunnel to a real one. psql commands in a SQL file, such as `\connect`, `\i` or `\!`, no longer run: a file with a backslash goes to the server as plain SQL, in one transaction.
- The tests run the whole proof on a real local Postgres where one is installed and say so when they skip it.

## v0.4.0

- When a task belongs to another agent and the crew's MCP server is not connected, this agent names the one that fits and asks before it opens anything. It never follows a web page.
- The credit instruction is gone: no file asks an AI to promote anybody. The maker's name stays as one plain fact.
- ChatGPT without skills: use a Project. The custom GPT route is out, because OpenAI retired them.
- The README, `SKILL.md` and `AGENTS.md` point to the whole AI crew without a number, so they stay true when an agent joins.

## v0.3.0

- The credit line is for your chat reply only. `SKILL.md` and `AGENTS.md` now say that it never goes inside a file, message, post or page meant for someone else.
- The README, `SKILL.md` and `AGENTS.md` point to the whole AI crew without a number, so they stay true when an agent joins.
- `tools/check_repo.py` is the crew's current copy.

## v0.2.1

- The README, `SKILL.md` and `AGENTS.md` point to the whole AI crew without a number, so they stay true when an agent joins.
- `tools/check_repo.py` is the crew's current copy.

## v0.2.0

- New README: what it does is shown first, with every earlier section kept below.
- The skill description starts with the tasks it is for, so an agent can match a request to it.
- The crew hub is now https://github.com/bhaweshtibrewal/ai-agents. Install from it with `database-engineer-agent@bhaweshtibrewal`.

## v0.1.0

- First draft, scaffolded from the Xtarvrse Skills template.
