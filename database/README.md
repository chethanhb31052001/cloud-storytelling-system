# Database

PostgreSQL database for the Cloud Storytelling System. It stores the shared story, keeps every accepted version, and rejects stale updates using optimistic concurrency control.

## Files

| File | Purpose |
|---|---|
| `schema.sql` | Creates tables, indexes and functions. Safe to run more than once on an unchanged schema. |
| `roles.sql` | Creates the least-privilege application role `story_app`. |
| `reset_dev.sql` | **Destructive.** Drops all tables and functions. Disposable development databases only. |
| `../tests/test_database.sql` | Functional tests with PASS/FAIL assertions. |
| `../tests/test_concurrency.py` | Concurrent update test. |

## Tested environment

Fill in after running the tests on your machine (`SELECT version();`):

- PostgreSQL version: `18.7`
- Operating system: `x86_64-windows`
- Test date: `19-11-2026`

## Setup

1. Install PostgreSQL and set a password for the `postgres` superuser.
2. Create the database:

   ```
   psql -U postgres -c "CREATE DATABASE storytelling;"
   ```

3. Load the schema from the repository root:

   ```
   psql -U postgres -d storytelling -f database/schema.sql
   ```

4. Create the application role (choose a password; it is not stored in the file):

   ```
   psql -U postgres -d storytelling -v app_password="<choose a password>" -f database/roles.sql
   ```

5. Check the tables:

   ```
   psql -U postgres -d storytelling -c "\dt"
   ```

`schema.sql` uses `CREATE TABLE IF NOT EXISTS`, so running it again does not change tables that already exist. If a table definition is changed in a later version of the file, use a fresh database (or `reset_dev.sql` on a disposable one) instead of relying on a re-run.

To start again on a disposable development database:

```
psql -U postgres -d storytelling -f database/reset_dev.sql
psql -U postgres -d storytelling -f database/schema.sql
```

## Connection

| Item | Value |
|---|---|
| Database | `storytelling` |
| Application role | `story_app` (no superuser rights; cannot delete rows or change the schema) |
| Port | `5432` |
| `DATABASE_URL` | `postgresql://story_app:<password>@<database-host>:5432/storytelling` |

Applications must read the connection string from the environment and must never hard-code or commit a password. Locally the host is `localhost`. In Docker or Kubernetes it is the database Service name, not `localhost`.

## Tables

| Table | Contents |
|---|---|
| `stories` | Current state of each story: `id`, `title`, `content`, `version`, `updated_by`, timestamps. |
| `story_versions` | One row per accepted update. `(story_id, version)` is unique. |
| `conflict_log` | One row per rejected update: agent, expected version, actual version, rejected content. |

`story_versions` and `conflict_log` each reference `stories(id)` with `ON DELETE CASCADE`.

## Operations (interface for the application)

| Operation | Call | Returns |
|---|---|---|
| Create story | `SELECT create_story(title, content, agent);` | New story id (integer). The story starts at version 1. |
| Get story | `SELECT * FROM get_story(story_id);` | `story_id`, `title`, `content`, `version`, `updated_by`, `updated_at`. No row if the story does not exist. |
| Save story | `SELECT * FROM save_story_version(story_id, expected_version, content, agent);` | `out_success`, `out_new_version`, `out_current_version`. |
| Get history | `SELECT * FROM get_story_history(story_id);` | `version`, `content`, `created_by`, `created_at`, ordered by version ascending. |

Parameter types: `story_id` and `expected_version` are integers; `title`, `content` and `agent` are text.

### Save result

| Case | `out_success` | `out_new_version` | `out_current_version` |
|---|---|---|---|
| Accepted | `true` | the new version | the new version |
| Stale (someone saved first) | `false` | `NULL` | the version now stored |

### Errors

The functions raise an error for: an empty title, an empty or null agent name, a null story id, null content, an expected version below 1, and (for `save_story_version`) a story id that does not exist.

### Retry rule for the application

The database detects a stale update but does not resolve it. When `out_success` is `false`, the application must:

1. Call `get_story` to read the latest content and version.
2. Reapply its contribution to that latest content.
3. Call `save_story_version` again with the latest version as `expected_version`.

Retries must be limited (a maximum number of attempts, with a short delay between them) and never run indefinitely. The limit is agreed with the application owner.

### Shared stories

Each story has one `story_id`. Every user and agent working on the same story must use that same id so all updates go through the same version check. The Gateway/Coordinator passes the correct id. There is no users table.

## Tests

From the repository root, as a superuser, on a database where `schema.sql` has been loaded:

```
psql -U postgres -d storytelling -f tests/test_database.sql
python tests/test_concurrency.py
```

- `test_database.sql` runs inside a transaction that is rolled back, so it leaves no data behind. It stops with a non-zero exit code if any check fails.
- `test_concurrency.py` opens independent database sessions that all wait for the same start time and then save the same story with the same expected version. It expects exactly one success, the others rejected and logged, and the stored content and history to hold the accepted update only. It deletes its own test story. Pass a number to change the number of writers (default 2), for example `python tests/test_concurrency.py 8`.
- `test_concurrency.py` needs only the `psql` client on the PATH and Python 3. No Python packages are required. Set `PGPASSWORD` (and `PGHOST`, `PGPORT`, `PGDATABASE`, `PGUSER` if they differ from `localhost`, `5432`, `storytelling`, `postgres`).

Save the full terminal output of both tests as evidence, together with the PostgreSQL version.

## Deployment requirements (for Docker / Kubernetes)

- Image: official `postgres` image; use the same major version as the one tested above.
- Data directory: `/var/lib/postgresql/data` for the official image (verify for the chosen image). It must be on a persistent volume; the container's writable layer is lost when the container is replaced.
- Environment variables: `POSTGRES_DB`, `POSTGRES_USER`, `POSTGRES_PASSWORD` (supplied from a Kubernetes Secret, never committed). Applications use `DATABASE_URL` as shown above.
- Initialisation: `schema.sql` and `roles.sql` must be run once after the database is first created. The official image runs `.sql` files placed in `/docker-entrypoint-initdb.d/` on first start only. `roles.sql` needs the `app_password` value, so it is easiest to run it manually with `psql -v`.
- Networking: application containers connect through the Kubernetes Service DNS name (for example `<service-name>.<namespace>`), not `localhost`. The final name is agreed during deployment.
- Readiness check: `pg_isready -U postgres -d storytelling`.

## Limitations

- Single PostgreSQL instance. If it or its VM fails, reads and writes stop until it is restored. Correctness is preferred over availability.
- No replication, automatic failover or sharding.
- Data survives restarts only if the deployment uses persistent storage.
- Conflict resolution (merging and retrying) is the application's responsibility.
