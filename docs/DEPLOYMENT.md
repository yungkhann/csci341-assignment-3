# Deployment: Render web service with Neon PostgreSQL

The application is deployed at https://csci341-assignment-3.onrender.com (interface at
`/docs`). The web service runs on a free Render instance built from the `Dockerfile`.
The database is the Neon project `conference-paper-review` (PostgreSQL 18, AWS
eu-central-1, Free plan), branch `production`. Its schema and seed were loaded once on
2026-11-27.

On 2026-11-27 I checked the live URL with `/health`, `/docs`, the supporting lists and
a full `demo.py` run (30 requests): create, read, update and delete for users,
sessions, papers and reviews, plus the self-review and invalid session assignment
rejections. I also read a user created through the live app directly from Neon, which
confirmed that the data is stored in Neon and not inside the web container.

## Render configuration

The service was created in the Render Dashboard with **New > Web Service** from the
GitHub repository that contains this project:

- Language: **Docker** (it has to be selected manually). The `Dockerfile` is at the
  repository root.
- Branch: `main`. Every push to it starts a new deploy.
- Instance type: Free, Frankfurt region (closest to the Neon database).
- Environment variable: `DATABASE_URL`, set to the pooled Neon connection string
  without quotes. It is the only variable the service needs. `postgresql://` URLs are
  converted to the psycopg driver automatically. Keep
  `sslmode=require&channel_binding=require`.
- Health check path: `/health`.

Render sets `PORT=10000`, and the Dockerfile starts
`uvicorn app:app --host 0.0.0.0 --port ${PORT:-8000}`. A free instance stops after 15
minutes without traffic, and the next request waits about a minute while it starts
again. The 750 free instance hours per month are enough for one service running all
month (https://render.com/docs/free). The web service stores nothing itself; all data
is in Neon, so restarts keep CRUD changes.

## Neon database

The project folder is linked to Neon with the Neon CLI:

```bash
npm i -g neon@latest
neon login
neon init -y --org-id ORG_ID --project-id PROJECT_ID --branch production --services postgres
neon deploy
```

`neon init` creates `.neon` (the project and branch link), `neon.ts` (the Neon service
configuration) and `package.json` (the CLI's packages). `neon deploy` creates the
database and writes its connection strings to `.env.local`:

- `DATABASE_URL` is the pooled connection (the hostname ends in `-pooler`). The web
  application uses it.
- `DATABASE_URL_UNPOOLED` is the direct connection, needed for `pg_dump` and `psql`.

`db.py` loads `.env.local` and then `.env`. A `DATABASE_URL` already set in the
environment takes precedence, so the Render secret and `compose.yaml` are not
affected. `manage.py` and `run_part2.py` switch to the direct connection by removing
`-pooler` from the hostname. After a password reset, run `neon env pull` to refresh
`.env.local`.

`.env.local` contains the database password. It is listed in `.gitignore` and
`.dockerignore` and is not part of the submission.

### Do not reset production

The empty `production` branch was initialized once with `python manage.py`. Because
`.env.local` is loaded automatically, `python manage.py --reset`,
`python run_part2.py --reset` and the test suite would rebuild the production data
unless `DATABASE_URL` points to another database. Run them on a Neon development
branch instead. A new branch starts as a copy of production and, under the policy in
`neon.ts`, is deleted after 7 days:

```bash
neon checkout dev --create
ASSIGNMENT_TEST_DATABASE=1 python -m pytest -q
neon checkout production
```

`neon checkout` saves the branch in `.neon` and rewrites `.env.local` with that
branch's connection strings. Switch back to `production` afterwards and check with
`cat .neon`.

To dump the Neon database, use `DATABASE_URL_UNPOOLED`. Neon runs PostgreSQL 18, and
`pg_dump` cannot dump a newer server than itself, so a PostgreSQL 18 client is needed.

### Free plan limits

The database compute suspends after 5 minutes without queries, so the first request
after a pause is slightly slower. If the monthly compute or data-transfer allowance
runs out, Neon suspends the database until the next billing period and every request
fails with SQLSTATE 53000. Usage can be checked in the Neon Console.

## Run locally against Neon

This requires access to the Neon project (`neon login`):

```bash
source .venv/bin/activate
pip install -r requirements.txt
neon env pull
uvicorn app:app --host 127.0.0.1 --port 8000
```

Do not export `DATABASE_URL` in the same shell, or it will replace the Neon URL from
`.env.local`.

## Run locally in Docker without Neon

`compose.yaml` starts its own PostgreSQL 16 container and sets `DATABASE_URL` for the
web container, so this does not touch Neon:

```bash
docker compose up -d --build
docker compose exec web python manage.py
# http://localhost:8000/docs
```

Use `docker compose stop` and `docker compose start` to stop and restart; the named
volume keeps the data. To restore the seed data:

```bash
docker compose exec web python manage.py --reset
```

This discards all changes made to the assignment data.
