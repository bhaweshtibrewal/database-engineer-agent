# Worked example: hide one column end to end

Everything here is invented. Company A stores a `webhook_secret` on `public.projects`. Browser clients must not read
it. Role names follow the example mapping in `rls-and-grants.md`.

## 1. Know the state

Migrations folder ends at `030_project_labels.sql`. Next free number: 031. `projects` has table-level select granted
to `authenticated` (migration 012).

## 2. Migration `031_hide_webhook_secret.sql`

```sql
-- Goal: browser clients cannot read projects.webhook_secret
-- Depends on: 012, 030
-- Re-runnable: yes
set lock_timeout = '3s';
begin;
revoke select on table public.projects from anon, authenticated;
grant select (id, tenant_id, name, labels, created_at) on public.projects to authenticated;
commit;
```

## 3. Assertions `proofs/031_assert.sql`

```sql
select 'authenticated cannot read webhook_secret',
       not has_column_privilege('authenticated', 'public.projects', 'webhook_secret', 'select');
select 'authenticated can still read name',
       has_column_privilege('authenticated', 'public.projects', 'name', 'select');
select 'anon has no select on projects',
       not has_table_privilege('anon', 'public.projects', 'select');
```

## 4. Rollback `proofs/031_rollback.sql`

```sql
-- Undoes 031. Data lost: none.
begin;
revoke select on table public.projects from authenticated;
grant select on table public.projects to authenticated;
commit;
```

## 5. Proof run

```
python3 scripts/prove.py --migrations migrations --new migrations/031_hide_webhook_secret.sql \
  --assert proofs/031_assert.sql --rollback proofs/031_rollback.sql --setup supabase
pass  authenticated cannot read webhook_secret
pass  authenticated can still read name
pass  anon has no select on projects
rollback schema diff: empty
```

## 6. Apply sheet (excerpt)

| # | Before: query | Expected |
|---|-------|----------|
| 1 | `select has_column_privilege('authenticated','public.projects','webhook_secret','select');` | true |

Apply: `psql -d "$DATABASE_URL" -f migrations/031_hide_webhook_secret.sql` (connection from the environment).

| # | After: query | Expected |
|---|-------|----------|
| 1 | same query | false |

Note for the future: any migration that adds a column to `projects` must grant it to `authenticated` itself.
