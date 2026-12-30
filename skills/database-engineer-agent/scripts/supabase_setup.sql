-- What a Supabase project has before your first migration, for a throwaway proof database only.
-- Used by: prove.py --setup supabase. Never run it on a real project.
-- It is a small stand-in, not a copy: the API roles, auth.users with two columns, auth.uid(), auth.role(), auth.jwt()
-- and the open default grants. Storage, realtime, vault and extensions are not here. Add what you need in your own
-- file and pass that file with --setup.
do $$
declare r text;
begin
  -- Roles belong to the whole server, so a second database on the same server finds them already there.
  foreach r in array array['anon', 'authenticated', 'service_role'] loop
    if not exists (select 1 from pg_roles where rolname = r) then
      execute format('create role %I nologin noinherit', r);
    end if;
  end loop;
  alter role service_role bypassrls;
end $$;

create schema if not exists extensions;
create schema if not exists auth;

create table if not exists auth.users (
  id uuid primary key default gen_random_uuid(),
  email text
);

-- The API puts the signed-in user's claims in this setting. In an assertion:
--   set local role authenticated;
--   set local request.jwt.claims = '{"sub": "<user id>", "role": "authenticated"}';
create or replace function auth.jwt() returns jsonb language sql stable as $$
  select coalesce(nullif(current_setting('request.jwt.claims', true), ''), '{}')::jsonb
$$;
create or replace function auth.uid() returns uuid language sql stable as $$
  select nullif(auth.jwt() ->> 'sub', '')::uuid
$$;
create or replace function auth.role() returns text language sql stable as $$
  select auth.jwt() ->> 'role'
$$;

grant usage on schema public, auth, extensions to anon, authenticated, service_role;
grant execute on all functions in schema auth to anon, authenticated, service_role;

-- New objects in public start open to all three roles. A migration that forgets its revoke then fails its assertion.
alter default privileges in schema public grant all on tables to anon, authenticated, service_role;
alter default privileges in schema public grant all on sequences to anon, authenticated, service_role;
alter default privileges in schema public grant execute on functions to anon, authenticated, service_role;
