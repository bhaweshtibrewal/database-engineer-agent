<div align="center">

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="assets/header-dark.png">
  <img src="assets/header-light.png" alt="Database Engineer Agent: Hide a secret column from browser users and see it proved before anyone applies it. A free, open-source AI agent by Bhawesh Tibrewal." width="100%">
</picture>

# Database Engineer: database changes you can test first and undo

AI agent skill for any AI assistant or agent.

<h3>Hide a secret column from browser users and see it proved before anyone applies it.</h3>

<a href="LICENSE"><picture><source media="(prefers-color-scheme: dark)" srcset="assets/badge-licence-dark.svg"><img src="assets/badge-licence-light.svg" alt="Licence: APACHE-2.0" height="30"></picture></a> <a href="CHANGELOG.md"><picture><source media="(prefers-color-scheme: dark)" srcset="assets/badge-version-dark.svg"><img src="assets/badge-version-light.svg" alt="Version: 0.4.4" height="30"></picture></a> <a href="https://www.npmjs.com/package/bhaweshtibrewal-crew"><picture><source media="(prefers-color-scheme: dark)" srcset="assets/badge-mcp-dark.svg"><img src="assets/badge-mcp-light.svg" alt="Mcp: ON NPM" height="30"></picture></a> <a href="https://bhaweshtibrewal.com/ai-agents/database-engineer-agent/"><picture><source media="(prefers-color-scheme: dark)" srcset="assets/badge-site-dark.svg"><img src="assets/badge-site-light.svg" alt="Website of the crew" height="30"></picture></a>

<h3><a href="#quick-install">Install</a> &nbsp;·&nbsp; <a href="https://github.com/bhaweshtibrewal/ai-agents">The whole AI crew</a></h3>

<p><picture><source media="(max-width: 600px)" srcset="assets/demo-phone.svg"><img src="assets/demo.svg" alt="From the worked example: browser users could read a webhook secret, then three proofs pass and the rollback leaves no schema difference." width="100%"></picture></p>

</div>

**Database Engineer Agent** is a free, open-source AI agent skill. It writes forward-only Postgres migrations with a local proof and rollback SQL, plus row level security policies, grants and indexes. It works in any AI assistant or agent that loads the open Agent Skills format, local agents included (see [Use it with](#use-it-with)). An `AGENTS.md` copy covers other coding agents.

## What it does

<h3>A migration with its undo</h3>

<img align="right" src="assets/row-1.svg" alt="A migration with its undo: quoted from the worked example" width="470">

Every change comes with rollback SQL that says up front whether any data would be lost.

<br clear="all">

<h3>Proof in a throwaway database</h3>

<img align="right" src="assets/row-2.svg" alt="Proof in a throwaway database: quoted from the worked example" width="470">

Each change runs in a throwaway local Postgres and never touches a shared database.

<br clear="all">

<h3>A sheet a person can follow</h3>

<img align="right" src="assets/row-3.svg" alt="A sheet a person can follow: quoted from the worked example" width="470">

The apply sheet starts with a read-only query and its expected answer, then the change, then the same query again.

<br clear="all">

**What it won't do:** route code (use the [Backend Engineer Agent](https://github.com/bhaweshtibrewal/backend-engineer-agent)) or sizing and plan cost (use the [Database Cost Strategist Agent](https://github.com/bhaweshtibrewal/database-cost-strategist-agent)).

<details>
<summary><b>Everything it does, in full</b></summary>

The Database Engineer agent makes Postgres schema changes that are proven, reversible and safe for multi-tenant data.

1. **Migrations.** Forward-only, numbered, with RLS and grants in the same file as the table.
2. **Policies and grants.** Read and write decided separately, no recursive policies, column hiding done right. Role
   names map to plain Postgres or Supabase.
3. **Zero downtime.** Lock and statement timeouts, expand then contract and safe NOT NULL.
4. **Proof runner.** `prove.py` starts a throwaway Postgres, applies, runs assertions, rolls back and diffs the schema.
   It refuses any non-local database. `--setup supabase` creates stand-in Supabase roles and auth functions first.
5. **Rollback and apply sheet.** A proven rollback and a read-only-first sheet for the human who applies it.
6. **Migration hygiene.** Reserved numbers for parallel builders, a recorded history for every manual apply,
   whole-body function replacements and typed tenant ids.
7. **Self-setup.** On first use it reads `.crew/profile.md` and `.crew/database-engineer-agent.md`, detects what it
   can and asks at most 5 questions with defaults (never a secret, never over your edits).

A worked invented column-hiding change ships in `references/worked-example.md`.

</details>

## Quick install

```bash
npx skills add bhaweshtibrewal/database-engineer-agent
```

It works in any AI assistant or agent that loads the open Agent Skills format. The routes are under [Use it with](#use-it-with). Every install route is under [Install](#install).

## Use it over MCP

Load this agent, or the whole AI crew, into any AI assistant or agent that speaks MCP with the free local MCP server [bhaweshtibrewal-crew](https://github.com/bhaweshtibrewal/bhaweshtibrewal-crew).
It runs on your own machine and checks every file against the hub catalogue.

```bash
# this agent only
npx -y bhaweshtibrewal-crew --only database-engineer-agent
# the whole crew
npx -y bhaweshtibrewal-crew
```

Add the line as an MCP server in your assistant's settings. Setup lines for each kind of client are in the [MCP server README](https://github.com/bhaweshtibrewal/bhaweshtibrewal-crew#readme).

<details>
<summary><b>First run, how it works and the rules it follows</b></summary>

## First run

Install it and ask for a task. The first time, it looks for `.crew/profile.md` (facts every crew member shares) and
`.crew/database-engineer-agent.md` (this role's answers). If they are missing it detects what it can from your
project, asks at most 5 short questions with a default for each and shows what it will save before saving it. Say
"skip" to use the defaults and get the task done now, or "reconfigure" later to change the answers. It never stores a
secret (only the name of an environment variable) and never overwrites a line you edited.

## How it works

1. The skill is one folder: `skills/database-engineer-agent/SKILL.md` plus 5 reference files that load only when a step needs them.
2. The agent loads it when a request matches the skill's description, or when it is asked for by name.
3. It follows the written workflow step by step and asks only for what is missing.
4. The skill is Markdown plus one standard-library Python script (`prove.py`) that runs only when you call it. No account.

## Rules it follows

From `SKILL.md`, word for word:

- Work in short, plain sentences.
- Ask only what you need. If the user gave enough, go ahead and say what you assumed.
- Never invent facts, numbers or quotes.
- Do not run migrations on a live database or open a production connection. Write the command for a human to run.
- Never edit a migration that has been applied anywhere. Add the next one.
- Keep credentials out of output: no passwords in connection strings, no keys, no secret values.

</details>

<details>
<summary><b>When to use it and example prompts</b></summary>

## When to use it

The skill loads when a request looks like one of these:

- "Add a table for invoices with tenant isolation."
- "Hide this secret column from browser clients."
- "Our policies recurse and every read fails."
- "Write the migration and rollback for this feature, and an apply checklist."
- "We restored a backup. Check that grants and policies match production."
- "This query is slow. Propose an index and prove it."

## Example prompts

```text
Add an invoices table with tenant isolation. Write the migration, rollback, assertions and apply sheet.

Hide the webhook_secret column on projects from browser clients and prove it with prove.py.

Rename orders.zone to orders.region without downtime.

Our policies recurse and every read fails. Find the loop and fix it with a definer helper.
```

</details>

<details>
<summary><b>Use it with any AI assistant or agent</b></summary>

## Use it with

Database Engineer Agent is one folder in the open Agent Skills format (`skills/database-engineer-agent/SKILL.md`), so any AI assistant or agent that loads that format can use it as a skill. This repo's CI checks the format with the Agent Skills validator.

| Where you work | How to add it |
| --- | --- |
| A coding agent that loads skills | Copy `skills/database-engineer-agent/` into `.agents/skills/` in the project or `~/.agents/skills/` for every project, or into the skills folder your agent's docs name |
| An assistant with a plugin marketplace | `/plugin marketplace add bhaweshtibrewal/ai-agents` then `/plugin install database-engineer-agent@bhaweshtibrewal` |
| A chat assistant that takes skill uploads | Upload the folder, a `.zip` of it (ready on the [latest release](https://github.com/bhaweshtibrewal/database-engineer-agent/releases/latest)) or `SKILL.md` as a skill, with code execution on where it asks |
| A chat assistant without skills | Add `SKILL.md` to a project and ask it to follow the file |
| Any assistant that speaks MCP | Add `npx -y bhaweshtibrewal-crew --only database-engineer-agent` as an MCP server |
| A local agent on a local model | Copy the folder into the agent's skills folder, the same way as a coding agent |
| Any other agent | Point it at `AGENTS.md`, or paste `SKILL.md` into its instructions |

One copy into the shared `.agents/skills/` folder serves every agent that reads it:

```bash
git clone https://github.com/bhaweshtibrewal/database-engineer-agent
mkdir -p ~/.agents/skills && cp -R database-engineer-agent/skills/database-engineer-agent ~/.agents/skills/
```

Helper scripts run only where the agent can run code. Some hosted assistants give them no internet access.

</details>

<details>
<summary><b>FAQ</b></summary>

## FAQ

### What is Database Engineer Agent?

Database Engineer Agent is a free, open-source AI agent skill published as part of Bhawesh Tibrewal's AI Crew. It writes forward-only Postgres migrations with a local proof and rollback SQL, plus row level security policies, grants and indexes.

### Does Database Engineer Agent work with my AI assistant?

Yes. Database Engineer Agent is a skill in the open Agent Skills format, so any AI assistant or agent that loads `SKILL.md` folders can use it: coding agents, chat assistants that take skill uploads and local agents. One that does not load skills can follow `AGENTS.md`. Every route is under [Use it with](#use-it-with).

### Can Database Engineer Agent run with a local model?

Yes, through any local agent that loads skills. Copy the folder into `~/.agents/skills/` (or the folder that agent's docs name), then start the agent on a local model.

### How is Database Engineer Agent installed?

Run `npx skills add bhaweshtibrewal/database-engineer-agent`. The other routes are under [Install](#install): a plugin marketplace, a manual copy or `AGENTS.md`.

### Is Database Engineer Agent free?

Yes. It is licensed under Apache-2.0, so it can be used, changed and shared, in commercial work too.

</details>

<details>
<summary><b>Every install route</b></summary>

## Install

### 1. From the crew marketplace (all agents)

```text
/plugin marketplace add bhaweshtibrewal/ai-agents
/plugin install database-engineer-agent@bhaweshtibrewal
```

### 2. From this repo alone

```text
/plugin marketplace add bhaweshtibrewal/database-engineer-agent
/plugin install database-engineer-agent@database-engineer-agent
```

### 3. `npx skills add`

```bash
npx skills add bhaweshtibrewal/database-engineer-agent
```

### 4. Manual copy

```bash
git clone https://github.com/bhaweshtibrewal/database-engineer-agent
cp -R database-engineer-agent/skills/database-engineer-agent ~/.agents/skills/
```

For one project only, copy into `<project>/.agents/skills/` instead. An agent that reads skills from another folder names it in its docs.

### 5. Any other AI assistant or agent

Copy `skills/database-engineer-agent/` into `.agents/skills/` (one project) or `~/.agents/skills/` (all projects). The routes are
under [Use it with](#use-it-with). An agent that does not load skills can follow `AGENTS.md`.

Installer commands change between versions. If one fails, check it against your tool's docs.

</details>

<details>
<summary><b>Repo layout and checks</b></summary>

## Repo layout

```text
skills/database-engineer-agent/SKILL.md          the workflow (Agent Skills format)
skills/database-engineer-agent/scripts/prove.py  the throwaway Postgres proof runner
skills/database-engineer-agent/scripts/supabase_setup.sql  stand-in Supabase roles for a proof run
skills/database-engineer-agent/references/apply-sheet-template.md   reference
skills/database-engineer-agent/references/migration-template.md   reference
skills/database-engineer-agent/references/rls-and-grants.md   reference
skills/database-engineer-agent/references/migration-hygiene.md   reference
AGENTS.md                         the same workflow for other agents
tests/                            offline tests: python3 tests/run_all.py
tools/check_repo.py               lint: leaks, ids, contact details, house style
.claude-plugin/plugin.json        plugin manifest
.claude-plugin/marketplace.json   single-plugin marketplace
.github/workflows/check.yml       CI: lint, skill format check, gitleaks
CHANGELOG.md                      release notes
assets/                           header, demo and social preview images
llms.txt                          a short map of this repo for coding agents
CITATION.cff                      how to cite this repo
.github/repo-meta.json            GitHub description and topics
```

## Checking the repo

```bash
export CHECK_BANNED_WORDS=path/to/banned-words.txt   # your own private list, one word per line, never committed
python3 tools/check_repo.py --generic   # --generic: the video-study checks (post ids, view counts, captions) are off
gitleaks detect --source .
pip install skills-ref && agentskills validate skills/database-engineer-agent   # the skills-ref package installs agentskills
```

In CI the word list comes from the `CHECK_BANNED_WORDS` repo secret (the words themselves, one per line) and the
allow list from the `CHECK_ALLOW_PATTERNS` repo secret (one pattern per line).

</details>

## Make this agent better

Did it get something wrong? You can help from your browser. No terminal and no setup.

- **Tell us what went wrong:** [open the form](https://github.com/bhaweshtibrewal/database-engineer-agent/issues/new?template=agent-got-it-wrong.yml&agent=Database%20Engineer%20Agent). It asks three things: what you asked, what came back and what you expected.
- **Fix the words yourself:** [open this agent's text](https://github.com/bhaweshtibrewal/database-engineer-agent/edit/main/skills/database-engineer-agent/SKILL.md), change it and press the green button. GitHub makes
  your own copy and the pull request.
- **Suggest an agent we do not have:** [open the form](https://github.com/bhaweshtibrewal/ai-agents/issues/new?template=request-an-agent.yml).

Every report gets an answer or a fix within 15 days. [How it works, in one page](https://github.com/bhaweshtibrewal/ai-agents/blob/main/CONTRIBUTING.md).

## About the maker

Built by **Bhawesh Tibrewal**, an AI entrepreneur helping the world adapt to AI. His ventures:

- **[Xtarvrse](https://xtarvrse.com)**: starts and runs AI companies, one for each problem people face with AI.
- **[Quayutec](https://quayutec.com)**: one room where AI agents, tools and people work together.
- **[Xtarwall](https://xtarwall.com)**: agentic security for everything you ship.

Want help getting more from this skill, or a version tuned to your team? Connect with Bhawesh on
[LinkedIn](https://www.linkedin.com/in/bhaweshtibrewal), [GitHub](https://github.com/bhaweshtibrewal) or
[bhaweshtibrewal.com](https://bhaweshtibrewal.com).

## Licence

Apache License 2.0. See `LICENSE` and `NOTICE`. To cite this repo, use `CITATION.cff`.

Database Engineer Agent, Copyright 2026 Bhawesh Tibrewal.

> **See every agent in Bhawesh Tibrewal's AI Crew:** [the crew hub](https://github.com/bhaweshtibrewal/ai-agents) · [the website with every agent](https://bhaweshtibrewal.com/ai-agents/)
