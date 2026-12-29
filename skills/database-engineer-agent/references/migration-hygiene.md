# Migration hygiene

## Parallel builders

- Each builder gets its own test database ports (overridable by environment variables) and a reserved migration
  number, so two branches never claim the same number.
- A live-store test that SKIPS because a dependency is missing makes the run not green. Report it as skipped.

## Manual applies

- Mark the migration applied in the history table, write down the next free number and keep a list of migrations that
  are merged but not applied.
- Keep production deploys off while the applied state lags the main branch.

## Replacing a function

- A migration that replaces a function copies the whole old body plus the change, never a fragment.
- Its verification block fails the apply if the new behaviour is missing.
- After the apply, read back columns, grants, policies, the function owner and its search path.

## Typed tenant ids

- Never relax a uuid tenant or run id to text. Row security compares against a uuid cast, and text breaks it.
- Keep all SQL inside the store adapter folder (key `sql_dir`). A guard test fails the build on SQL anywhere else.
