# Deploy the Python application with Neon PostgreSQL

**Status:** The database is hosted on Neon: project `conference-paper-review`
(PostgreSQL 18, AWS eu-central-1, Free plan), branch `production`. Its schema and
seed were loaded once on 2026-11-27, and the application was run locally against
it through a full create/update/delete cycle. The web service itself is not yet
publicly hosted. A temporary localhost URL or tunnel is not a completed persistent
hosting deployment. No hosting purchase has been made.

## Neon database

This directory is linked to the Neon project with the Neon CLI:

```bash
npm i -g neon@latest
neon login
neon init -y --org-id ORG_ID --project-id PROJECT_ID --branch production --services postgres
neon deploy
```

`neon init` writes `.neon` (the project and branch link), `neon.ts` (the Neon
service configuration) and `package.json` (the CLI's configuration packages). These
files are Neon tooling only; the application does not use Node.js. `neon deploy`
provisions the database declared in `neon.ts` and writes its connection strings to
`.env.local`:

- `DATABASE_URL` is the pooled connection (hostname ends in `-pooler`). The web
  application uses it.
- `DATABASE_URL_UNPOOLED` is the direct connection. Use it for `pg_dump`, `psql`
  restores and other work that needs a session.

`db.py` loads `.env.local`, then `.env`, with python-dotenv. A `DATABASE_URL` that
is already set in the environment takes precedence, so hosting secrets and
`compose.yaml` are unaffected. `manage.py` and `run_part2.py` create tables, so they
switch to the direct endpoint by removing `-pooler` from the hostname. They always
target the same database as `DATABASE_URL`. After a password reset, refresh the
file with `neon env pull`.

`.env.local` contains the database password. `.gitignore` and `.dockerignore`
exclude it. Never commit it, put it in the submission ZIP or show it in the video.

### Initialize once, never reset production

The empty `production` branch was initialized once with:

```bash
python manage.py
```

Without `--reset`, this refuses to run if the tables already exist. Because
`.env.local` is loaded automatically, `python manage.py --reset`,
`python run_part2.py --reset` and the pytest suite would all rebuild the Neon
production data unless `DATABASE_URL` is exported to another database. Run them on
a Neon development branch instead. A new branch starts as a copy of production and,
under the policy in `neon.ts`, expires after 7 days:

```bash
neon checkout dev --create
ASSIGNMENT_TEST_DATABASE=1 python -m pytest -q
neon checkout production
```

`neon checkout` records the branch in `.neon` and rewrites `.env.local` with that
branch's connection strings. Always check out `production` again afterwards and
confirm with `cat .neon`.

### Free plan limits

The project is on Neon's Free plan. The database compute suspends after 5 minutes
without queries, so the first request after a pause is slightly slower. If the
monthly compute or data-transfer allowance runs out, Neon suspends the database
until the next billing period and every request fails with SQLSTATE 53000. Check
usage in the Neon Console before and during the grading period.

## Host the web service

1. Upload/push this directory as the application source. Configure the provider to
   build the included Dockerfile. If deploying the parent repository, set the build
   root to `assignment3`.
2. Add `DATABASE_URL` to the service secrets. Use the **pooled** value from
   `.env.local`, without the surrounding quotes. This is the only variable the
   service needs. `postgresql://` URLs are converted to the psycopg driver
   automatically. Keep `sslmode=require&channel_binding=require`.
3. Set `PORT` if required by the provider. The Dockerfile runs
   `uvicorn app:app --host 0.0.0.0 --port ${PORT:-8000}`. Configure health check `/health`.
4. Do not initialize the database again: the Neon `production` branch already holds
   the schema and seed. Never run `manage.py` on application startup. Restarts of the
   web service must retain CRUD changes.
5. Assign an externally reachable HTTPS domain. Verify `/health`, `/docs`, supporting
   lists, and a complete create/update/delete cycle from outside the hosting account.
6. Verify persistence by creating a temporary user, restarting the web service,
   retrieving that user, and then deleting the temporary user. Do not reset the DB
   during grading.
7. Put the exact verified URL into links.txt. There is no authentication, as permitted
   by the assignment, so demo credentials should read `Not required`.

## Railway configuration

Railway hosts only the web service; the database stays on Neon, so no Railway
PostgreSQL service is needed. Create a project with one application service from
this directory; the included Dockerfile and `railway.json` configure the build and
the `/health` check. Set the application's `DATABASE_URL` variable to the pooled
Neon URL and generate an application domain. Exact dashboard labels can vary; the
provider's Dockerfile guide is the reference:
https://docs.railway.com/guides/dockerfiles

If using another host, use the same Docker image, `DATABASE_URL`, `PORT` and health
path. The web service is stateless; all mutable assignment data resides in Neon.

## Run locally against Neon

Requires access to the Neon project (`neon login`):

```bash
source .venv/bin/activate
pip install -r requirements.txt
neon env pull
uvicorn app:app --host 127.0.0.1 --port 8000
```

Do not export `DATABASE_URL` in the same shell, or it will replace the Neon URL from
`.env.local`.

## Reproduce locally in Docker without Neon

`compose.yaml` runs its own PostgreSQL 16 container and sets `DATABASE_URL` for the
web container, so this path does not touch Neon:

```bash
docker compose up -d --build
docker compose exec web python manage.py
# http://localhost:8000/docs
```

Stop/restart with `docker compose stop` and `docker compose start`. Keep the named
volume. To deliberately restore the seed, use:

```bash
docker compose exec web python manage.py --reset
```

This last command discards assignment changes and should not run during grading.
