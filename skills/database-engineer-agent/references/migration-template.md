# Migration, rollback and proof shapes

## Migration

```sql
-- <NNN>_<name>.sql
-- Goal: <one line>
-- Depends on: <NNN of earlier migrations>
-- Re-runnable: yes | no
-- Data effect: none | backfills <table> | drops <column> (data lost: <what>)

begin;

create table if not exists public.invoices (
  id uuid primary key default gen_random_uuid(),
  tenant_id uuid not null references public.tenants(id) on delete cascade,
  amount_cents bigint not null check (amount_cents >= 0),
  status text not null default 'draft' check (status in ('draft','sent','paid','void')),
  created_at timestamptz not null default now()
);
create index if not exists invoices_tenant_created on public.invoices (tenant_id, created_at desc);

alter table public.invoices enable row level security;
revoke all on table public.invoices from public, anon, authenticated;
grant select on table public.invoices to authenticated;
create policy invoices_read on public.invoices for select
  using (tenant_id in (select private.my_tenant_ids()));

commit;
```

Notes:
- Keep RLS, grants and policies in the same file as the table. A table without them for even one deploy is a leak.
- Large index builds: `create index concurrently` in its own file, outside a transaction.
- Backfills on big tables: batch them and make them resumable.

## Rollback

```sql
-- <NNN>_rollback.sql
-- Undoes <NNN>. Data lost: all rows in public.invoices.
begin;
drop table if exists public.invoices;
commit;
```

## Proof script outline

1. Start a throwaway Postgres. Apply every migration up to and including the new one.
2. Create tenant A and tenant B. Add a user and sample rows to each.
3. As user A: read own rows (expect n), read B's rows (expect 0), insert (expect refused).
4. Check privileges: `has_table_privilege('anon','public.invoices','select')` is false.
5. For hidden columns: `has_column_privilege('authenticated','public.t','secret','select')` is false.
6. For racing functions: two sessions call it at once with one key. Expect one effect.
7. Apply the rollback. Dump the schema. Diff with the dump taken before the migration. Expect no lines.
8. Print every assertion with pass or fail. Exit non-zero on any fail.
