# RLS and grant rules

These rules catch most multi-tenant leaks in Postgres. Check each one on every change.

**Role names are an example.** The sketches use Supabase-style names: `anon` (signed-out browser), `authenticated`
(signed-in browser), `service_role` (server) and the helper `auth_user_id()`. In plain Postgres, map them to your own
roles: an app role that the API connects as, a read-only role for reporting and an owner role that runs migrations.
Replace `auth_user_id()` with however your app passes the user id, for example `current_setting('app.user_id')`.
A throwaway Postgres has none of these roles. `prove.py --setup supabase` creates stand-ins, `--setup FILE` runs yours.

## 1. Decide read and write separately

If a policy covers every command and has no `WITH CHECK` clause, Postgres reuses the `USING` condition to judge writes. Teams write a policy meaning
"who may read" and Postgres enforces it as "who may write". Write separate policies per command, or set both clauses.

```sql
create policy invoices_read on invoices for select
  using (tenant_id in (select private.my_tenant_ids()));
create policy invoices_insert on invoices for insert
  with check (false);   -- only the server inserts, through a definer function or the service role
```

## 2. No two policies read each other's table

If the policy on `projects` reads `members`, and the policy on `members` reads `projects`, every read fails with
infinite recursion. Put membership lookups in `security definer` helper functions in a private schema. Policies call
the helpers. Helpers set a fixed `search_path`.

```sql
create function private.my_tenant_ids() returns setof uuid
language sql stable security definer set search_path = '' as $$
  select tenant_id from public.members where user_id = auth_user_id()
$$;
revoke all on function private.my_tenant_ids() from public;
grant execute on function private.my_tenant_ids() to authenticated;
```

## 3. A column revoke cannot remove a table grant

If a role has table-level `SELECT`, revoking one column does nothing. To hide a column:

1. `revoke select on table t from <client roles>;` (this also clears column grants)
2. `grant select (<every other column>) on t to <client roles>;`

From then on, any migration that adds a column to that table must grant it itself. Default privileges do not reach a
new column of a table that uses column grants.

## 4. Server-only tables

- RLS on, no policies.
- `revoke all on table t from public, <client roles>;`
- Reached only through the service role or a definer function that only the service role may execute.

## 5. Privileged functions (balances, counters, ownership)

```sql
revoke all on function charge_credits(uuid, int) from public, <client roles>;
grant execute on function charge_credits(uuid, int) to service_role;
```

Make them idempotent on a key. Lock the row they change (`select ... for update`) or use a conditional update.

## 6. Read the live catalogue before a grant change

Write the read-only query and the answer you expect. A human runs it or approves it. Example:

```sql
select grantee, privilege_type from information_schema.role_table_grants
where table_name = 'invoices' order by 1, 2;
```

## 7. Security rules never read attacker-controlled data

A policy or check that reads a flag from a row the user can write lets the user switch the check off. Keep switches in
places only the server can write.
