# Zero-downtime migrations

A correct migration can still cause an outage by taking a long lock. These patterns keep the app running.

## Always

```sql
set lock_timeout = '3s';         -- give up instead of queueing behind a long query
set statement_timeout = '60s';   -- no runaway statement
```

Put both at the top of every migration. If a lock times out, retry later. Never raise them to "make it work".

## Rename a column: expand, then contract

1. Add the new column. Deploy code that writes both and reads the old.
2. Backfill in batches. Deploy code that reads the new.
3. Stop writing the old column. Wait one release.
4. Drop the old column in a later migration, only after no code reads it.

## Add NOT NULL safely

```sql
alter table orders add column region text;                                          -- 1. nullable
-- 2. backfill in batches of a few thousand rows, resumable, outside one big transaction
alter table orders add constraint orders_region_nn check (region is not null) not valid;  -- 3. no scan
alter table orders validate constraint orders_region_nn;                            -- 4. scans, light lock
alter table orders alter column region set not null;                                -- 5. uses the valid check
alter table orders drop constraint orders_region_nn;
```

## Indexes

- `create index concurrently` in its own file, outside a transaction.
- If it fails, drop the invalid index and retry. Check `pg_index.indisvalid`.

## Dropping things

- Drop a column, table or function only after the deployed code stopped using it for a full release.
- Say in the apply sheet what data the drop loses.

## Foreign keys on big tables

Add them `not valid`, then `validate constraint` in a second step.
