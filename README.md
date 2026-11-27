# CSCI 341 Assignment 3 - Conference and Paper Review Manager

**Ualikhan Yertayev | Student ID 202313606**

This implements the supplied Research Conference and Paper Review Management System
using PostgreSQL, Python, SQLAlchemy Core with parameterized `text()` statements,
and FastAPI's interactive API documentation as the administrative web interface.

**Status:** Parts 1 and 2 and the Part 3 CRUD application are implemented and
tested. The database is hosted on Neon PostgreSQL, and the application has been run
against it locally. Public hosting of the web service, the final video/accessible
Drive link and team-registration verification remain outstanding. `links.txt`
identifies missing links honestly. Do not submit this ZIP as fully complete until
those external requirements are finished.

## Software and installation

Tested on Python 3.14.6, PostgreSQL 14.19, SQLAlchemy 2.1.9, FastAPI 0.165.0,
psycopg 3.3.9, uvicorn 0.54.0 and python-dotenv 1.2.4. Runtime versions are pinned
in requirements.txt. The API demonstration was also run against Neon PostgreSQL
18.7. PostgreSQL 16 is the container configuration. No SQLite substitute is used.

From this project's directory, using an existing PostgreSQL server:

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
createdb conference
export DATABASE_URL='postgresql+psycopg://YOUR_USER:YOUR_PASSWORD@localhost:5432/conference'
python manage.py
uvicorn app:app --host 0.0.0.0 --port 8000
```

Use a dedicated assignment database. Substitute your own account in DATABASE_URL;
URL-encode special password characters. `postgres://` and `postgresql://` hosting
URLs are also accepted and normalized to the psycopg SQLAlchemy dialect. Retain
provider-required TLS options, for example `?sslmode=require`.

### Using the Neon database

The hosted database is a Neon project linked to this directory. With access to that
project and the Neon CLI (`npm i -g neon@latest`), replace the last three commands
above with:

```bash
neon login
neon env pull
uvicorn app:app --host 0.0.0.0 --port 8000
```

`neon env pull` writes the Neon connection strings to `.env.local`, which `db.py`
loads automatically. The application uses the pooled `DATABASE_URL`; `manage.py`
and `run_part2.py` use the direct endpoint for table creation. A `DATABASE_URL`
exported in the shell takes precedence over `.env.local`. The Neon database is
already initialized, so do not run `manage.py` against it. `.neon`, `neon.ts` and
`package.json` are Neon CLI configuration only; the application does not use
Node.js. See [docs/DEPLOYMENT.md](docs/DEPLOYMENT.md) for details.

Open http://localhost:8000/ and follow the interactive interface link `/docs`.
Expand an endpoint, click **Try it out**, supply JSON, and click **Execute**.
`/reference` supplies supporting IDs; `/schedule` reads the database view.
`/health` checks an actual database connection. There are no demo credentials.

GET a single existing resource to inspect its nested values. For PUT, remove its
read-only identity field and, for papers, `current_version_no`. PUT replaces the
whole resource and child collections, so include every intended author, keyword
and version. API request schemas and sample bodies are available in `/docs` and
`docs/examples/`. Existing referenced records cannot be deleted until their
references are removed; the API reports this as HTTP 409. Missing resources return
404; input/business-rule violations return 422. Related changes are atomic.

## Alternative: Docker with persistent PostgreSQL

```bash
docker compose up -d --build
docker compose exec web python manage.py
```

Open http://localhost:8000/docs. Database data is stored in the named
`conference_data` volume and persists across container restarts. If port 5432 is
already used, change only the host-side port mapping in compose.yaml.
A fresh web container never resets or seeds the database automatically.

## Recreate the seed and run Part 2

```bash
python run_part2.py --reset > evidence/part2-output.txt
```

This explicitly rebuilds the assignment tables in DATABASE_URL, creates all
constraints and the view, inserts the seed, displays every table's row count,
then runs tasks 3.1 through 8. Task labels, SQL, bound parameter values, results,
and mutation before/after snapshots appear in the transcript. Each demonstration
has its own transaction and rolls back, so the next runs on the original seed.
Task 8 executes CREATE OR REPLACE VIEW before querying it and rolls back that
independent demonstration. The seed's view remains available.

`python manage.py --reset` restores the original seed without running queries.
Both reset commands delete existing assignment records; never point them at an
unrelated/shared database. Without --reset, initialization requires an empty
assignment database and fails if these tables already exist. This avoids silently
mixing fresh seed rows with an altered dataset.

`.env.local` is loaded automatically, so in this directory both reset commands
target the Neon production database unless `DATABASE_URL` is exported to another
database. Run them against a local database or a Neon development branch
(`neon checkout dev --create`), as described in docs/DEPLOYMENT.md.

For the required plain SQL export, restore into an **empty** database:

```bash
createdb conference_restored
psql -v ON_ERROR_STOP=1 -d conference_restored -f database.sql
```

Then set DATABASE_URL to conference_restored and start the application directly;
do not run manage.py on the already-restored database. `database.sql` is an actual
`pg_dump --no-owner --no-privileges` export containing schema, seed rows, sequences,
constraints, indexes and accepted_paper_schedule. To regenerate it from a pristine
seed, use the PostgreSQL native connection URL rather than the SQLAlchemy driver
URL:

```bash
pg_dump --no-owner --no-privileges --dbname='postgresql://USER:PASSWORD@HOST/DB' > database.sql
```

For Neon, use `DATABASE_URL_UNPOOLED` from `.env.local`, since `pg_dump` and
`psql` restores need a direct connection. Neon runs PostgreSQL 18, and `pg_dump`
refuses to dump a server newer than itself, so a PostgreSQL 18 or newer client is
required.

Source scripts are also supplied under sql/: schema.sql, seed.sql, view.sql. The
Python initialization executes schema, view and seed scripts via SQLAlchemy.
No triggers are required or installed.

## Sample data and query parameters

12 users, 6 authors, 8 reviewers, 3 conferences, 5 tracks, 6 sessions, 12 papers,
14 versions and 15 completed reviews are included. Other counts appear in the
Part 2 transcript. Authors 1-4 are author-only; 5-6 have both roles; 7-12 are
reviewer-only. Reviewer 12 has zero reviews. Paper 1 has version numbers 1 and 3.

| Task | Bound parameters / intended result                                                      |
| ---- | --------------------------------------------------------------------------------------- |
| 3.1  | email=arman.armanov@example.com, phone=+77773414141; one user                           |
| 3.2  | city=Astana; conferences 1 and 3 gain 7 days, conference 2 gains 3                      |
| 4.1  | status=withdrawn, email=amina.aminova@example.com; papers 5 and 9 plus their children   |
| 4.2  | city=Astana; empty sessions 4 and 6; retain Almaty's empty session 5                    |
| 5.1  | status=accepted; papers 1, 2, 7, 12, one row per paper                                  |
| 5.2  | phrase=%machine learning%; papers 1, 3, 5, 11 with varied letter case                   |
| 5.3  | paper_id=1; versions 3, then 1                                                          |
| 5.4  | conference_id=1, expertise=Databases, years=3; reviewers 5, 6, 7                        |
| 6.1  | All tracks; tracks 4 and 5 have zero papers and authors                                 |
| 6.2  | All reviewers; reviewer 12 has count 0 and NULL average                                 |
| 6.3  | All conferences; conference 3 has zero papers and NULL review average                   |
| 6.4  | All 8 reviewers in denominator; counts 4,3,3,2,1,1,1,0; mean 1.875; IDs 5,6,7,8 qualify |
| 7    | Acceptance rates: conference 1 = 75.00%, conference 2 = 50.00%, conference 3 = NULL     |
| 8    | Assigned accepted papers in sort order: 1,12,7; unscheduled accepted paper 2 omitted    |

6.1 uses distinct counts after joining authorship. 6.3 counts distinct papers but
averages actual review rows, so multi-review papers do not inflate paper counts.
6.4 builds counts from every reviewer using LEFT JOIN, including zero-review users.
Task 7's denominator contains only accepted and rejected papers and uses NULLIF
to handle no decisions. Filtering, joining, aggregation and sorting happen in SQL.

## Integrity and design documentation

[docs/SCHEMA.md](docs/SCHEMA.md) states every primary key, reference, additional
unique key, nullability rule, required value check, optional business rule,
deletion action, and material mapping change from the earlier EER/UML diagrams.

The required application checks are implemented in service.py and shared by all
create/update routes. Self-review checks cover review creation/replacement and
paper-author changes. Scheduling checks cover paper status, track, assigned session,
and session-conference changes. Invalid edits are rejected, preserving prior values.
Composite foreign keys also enforce coordinator/chair membership in reviewer pools.
No advanced concurrency handling is claimed or required.

## Verification and demonstration

Install development dependencies and use a **disposable** PostgreSQL database:

```bash
pip install -r requirements-dev.txt
export ASSIGNMENT_TEST_DATABASE=1
python -m pytest -q
```

Tests rebuild assignment tables. Never run them against production. Because
`.env.local` is loaded automatically, first export `DATABASE_URL` for a disposable
local database or run `neon checkout dev --create`; otherwise the tests rebuild the
Neon production data. They assert
exact query results, both update branches, both required deletions and cascades,
CRUD for all four resources, role/child workflows, self-review prevention in both
directions, scheduling changes, rejected referenced deletion, database constraints,
and rollback after a nested FK failure. `evidence/test-results.txt` records the run.

With the API running and the seed present:

```bash
python demo.py --url http://localhost:8000
```

This makes real HTTP requests demonstrating every CRUD operation and key failures,
saves requests/responses to `evidence/api-demo.json`, and cleans up its temporary
records. It preserves seeded values; generated ID sequences may advance. Reset
before recording a repeatable presentation. `docs/VIDEO_SCRIPT.md` provides an
ordered walkthrough under ten minutes. The video itself must be uploaded to Drive,
not included in the Moodle ZIP.

The ZIP export was also restored into a second empty PostgreSQL database. The
extracted source passed its query assertions and all four CRUD workflows without
reseeding; `evidence/restore-results.txt` and `evidence/VERIFICATION.md` record this.

Browser visual verification was unavailable because the browser access host could
not be reached. HTTP endpoints, OpenAPI generation, and CRUD were exercised directly.

## Deployment and final submission

See [docs/DEPLOYMENT.md](docs/DEPLOYMENT.md) for the Neon database, web service
hosting and Docker launch steps. Set DATABASE_URL to the pooled Neon URL as a hosting
secret; do not expose it in links.txt or the video. Use the running public
application for the final recording.
The existing Sites runtime cannot host this Python/psycopg server directly, so no
unrelated JavaScript/SQLite deployment is substituted.

Before submitting Assignment-3_Yertayev.zip:

1. Deploy the FastAPI service with DATABASE_URL set to the Neon database, and keep both
   available during grading. Check Neon Free plan usage so the database is not suspended.
2. Record the walkthrough, upload it to Google Drive, enable access for the instructor/TAs,
   and test the link from another account.
3. Replace outstanding entries in links.txt and update the executive summary's completion status.
4. Verify individual team registration. The assignment specified November 15 for registration;
   no registration was submitted or verified by this project.
5. Restore database.sql into an empty database, install dependencies, rerun queries and check the app.
6. Leave `.env.local`, `.neon`, `node_modules` and `.venv` out of the ZIP;
   `.env.local` contains the database password.
7. Submit the ZIP with only the actual individual member's surname.

## Documentation references

Course sources are listed in docs/SCHEMA.md. Implementation API references:
[SQLAlchemy transactions and connections](https://docs.sqlalchemy.org/en/20/core/connections.html),
[FastAPI request bodies](https://fastapi.tiangolo.com/tutorial/body/),
[PostgreSQL constraints](https://www.postgresql.org/docs/14/ddl-constraints.html), and
[Neon connection pooling](https://neon.com/docs/connect/connection-pooling).
