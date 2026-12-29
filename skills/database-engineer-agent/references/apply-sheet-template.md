# Apply sheet template

A human runs this. Write it so they can follow it cold.

```markdown
# Apply <NNN>_<name>

**What it does:** <one line>
**Risk:** low | medium | high. Why: <one line>
**Time:** <expected seconds or minutes>. Locks: <tables and lock level>
**Rollback:** <file name>. Data lost on rollback: <what>

## Before: read-only checks
| # | Query | Expected |
|---|-------|----------|
| 1 | select max(version) from schema_migrations; | <NNN-1> |
| 2 | select count(*) from information_schema.tables where table_name='invoices'; | 0 |

Stop if any answer differs. Send the answers back before going on.

## Apply
<one command, with the connection taken from the environment, never pasted>

## After: checks
| # | Query | Expected |
|---|-------|----------|
| 1 | select relrowsecurity from pg_class where relname='invoices'; | true |
| 2 | select has_table_privilege('anon','public.invoices','select'); | false |
```

## Restore check

After any restore or copy into a new database, do not trust it until:

- A schema-only dump of the source and the target diff to zero lines.
- Grants match the source, not the platform defaults. Restores often hand back default grants.
- Row counts and a few spot-checked rows match on key tables.
- Any database setting that calls out to other systems (webhook secrets, triggers that call URLs) is off in a copy, so
  the copy cannot act on production.
