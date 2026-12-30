# Changelog

All notable changes to Database Engineer are listed here. Versions follow semantic versioning.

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
