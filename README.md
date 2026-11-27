# CSCI 341 Assignment 3 - Conference and Paper Review Manager

**Ualikhan Yertayev | Student ID 202313606 | Individual submission**

This project implements the Research Conference and Paper Review Management System
from Assignment 1. It uses PostgreSQL, Python, SQLAlchemy Core with parameterized
`text()` statements, and FastAPI. FastAPI's interactive documentation page (`/docs`)
is the administrative web interface.

- Deployed application: https://csci341-assignment-3.onrender.com (interface at `/docs`)
- Hosting: Render web service (free plan) with a Neon PostgreSQL database. The first
  request after an idle period can take up to a minute while the service starts.
- The video and application links are in `links.txt`.

## Software versions

Tested with Python 3.14.6, PostgreSQL 14.19, SQLAlchemy 2.1.9, FastAPI 0.165.0,
psycopg 3.3.9, uvicorn 0.54.0 and python-dotenv 1.2.4. The runtime versions are
pinned in `requirements.txt`. The deployed database runs Neon PostgreSQL 18.7, and
the Docker setup uses PostgreSQL 16.

## Run the application locally

With an existing PostgreSQL server:

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
createdb conference
export DATABASE_URL='postgresql+psycopg://YOUR_USER:YOUR_PASSWORD@localhost:5432/conference'
python manage.py
uvicorn app:app --host 0.0.0.0 --port 8000
```

`manage.py` creates the tables, constraints and view, inserts the seed data and
prints the row count of every table. It stops with an error if the tables already
exist. URL-encode special characters in the password. `postgres://` and
`postgresql://` URLs also work and are converted to the psycopg driver. `db.py` also
reads `DATABASE_URL` from a `.env.local` or `.env` file in the project folder; a
value exported in the shell takes precedence.

Open http://localhost:8000/docs, expand an endpoint, click **Try it out**, enter the
JSON body and click **Execute**. Example bodies are in `docs/examples/`.

- `/reference` lists the read-only supporting data: conferences, hosts, tracks,
  reviewer pools and research/expertise labels.
- `/schedule` reads the `accepted_paper_schedule` view.
- `/health` checks the database connection.
- There is no login.

PUT replaces the whole resource, including the author/reviewer profiles of a user and
the authors, keywords and versions of a paper. To edit a record, GET it, remove its
ID field (and `current_version_no` for papers), change the values and send it with
PUT. A missing record returns 404, a validation or business-rule error returns 422,
and a database constraint error (duplicate value, or a record that is still
referenced) returns 409. Each request runs in a single transaction, so a failed
request changes nothing.

### Docker alternative

```bash
docker compose up -d --build
docker compose exec web python manage.py
```

Open http://localhost:8000/docs. The data is kept in the `conference_data` volume and
survives container restarts. Starting the web container never resets or seeds the
database. If port 5432 is already in use, change the host port in `compose.yaml`.

## Part 2: run the SQL operations

```bash
python run_part2.py --reset > evidence/part2-output.txt
```

This rebuilds the tables (Task 1), inserts the seed and prints each table's row count
(Task 2), then runs Tasks 3.1 to 8. For every task the output shows the task number,
the SQL, the bound parameters and the result. Updates and deletions also show the
rows before and after. Each task runs in its own transaction and is rolled back, so
every task starts from the original seed. Task 8 runs `CREATE OR REPLACE VIEW` and
then queries the view. The SQL and parameter values are in `queries.py`.

`--reset` drops the assignment tables first, so only run it on a dedicated database.

## Restore the initial dataset

Rebuild from the source scripts:

```bash
python manage.py --reset
```

Or restore the plain SQL export into an **empty** database:

```bash
createdb conference_restored
psql -v ON_ERROR_STOP=1 -d conference_restored -f database.sql
```

Then set `DATABASE_URL` to `conference_restored` and start the application. Do not
run `manage.py` on a restored database. `database.sql` was created with
`pg_dump --no-owner --no-privileges` (pg_dump 14.19) and contains the schema, seed
rows, sequences, constraints, indexes and the `accepted_paper_schedule` view. To
create it again from a freshly seeded database, use a plain `postgresql://` URL,
not the SQLAlchemy one:

```bash
pg_dump --no-owner --no-privileges --dbname='postgresql://USER:PASSWORD@HOST/DB' > database.sql
```

The source scripts are in `sql/`: `schema.sql`, `view.sql` and `seed.sql`. No
triggers are used.

## Sample data and query parameters

The seed has 12 users, 6 authors, 8 reviewers, 3 conferences, 5 tracks, 6 sessions,
12 papers, 14 versions and 15 completed reviews. The other row counts are in the
Part 2 output. Users 1-4 are authors only, 5-6 have both roles and 7-12 are reviewers
only. Reviewer 12 has no reviews. Paper 1 has versions 1 and 3.

| Task | Bound parameters / intended result                                                      |
| ---- | --------------------------------------------------------------------------------------- |
| 3.1  | email=arman.armanov@example.com, phone=+77773414141; one user                           |
| 3.2  | city=Astana; conferences 1 and 3 gain 7 days, conference 2 gains 3                      |
| 4.1  | status=withdrawn, email=amina.aminova@example.com; papers 5 and 9 plus their children   |
| 4.2  | city=Astana; empty sessions 4 and 6 deleted; Almaty's empty session 5 kept              |
| 5.1  | status=accepted; papers 1, 2, 7, 12, one row per paper                                  |
| 5.2  | phrase=%machine learning%; papers 1, 3, 5, 11 with varied letter case                   |
| 5.3  | paper_id=1; versions 3, then 1                                                          |
| 5.4  | conference_id=1, expertise=Databases, years=3; reviewers 5, 6, 7                        |
| 6.1  | All tracks; tracks 4 and 5 have zero papers and authors                                 |
| 6.2  | All reviewers; reviewer 12 has count 0 and NULL average                                 |
| 6.3  | All conferences; conference 3 has zero papers and NULL review average                   |
| 6.4  | All 8 reviewers in denominator; counts 4,3,3,2,1,1,1,0; mean 1.875; IDs 5,6,7,8 qualify |
| 7    | Acceptance rates: conference 1 = 75.00%, conference 2 = 50.00%, conference 3 = NULL     |
| 8    | Scheduled accepted papers in sort order: 1, 12, 7; accepted paper 2 has no session      |

Notes on the aggregate queries:

- 6.1 uses `COUNT(DISTINCT ...)` because joining the authors repeats paper rows.
- 6.3 counts distinct papers but averages over review rows, so a paper with several
  reviews is counted once while each of its reviews counts in the average.
- 6.4 counts reviews per reviewer with a LEFT JOIN, so reviewers with zero reviews are
  part of the average.
- In Task 7 the denominator counts only accepted and rejected papers, and `NULLIF`
  returns NULL when a conference has neither.

All filtering, joins, aggregation and sorting are done in SQL.

## Schema and keys

Table and column names are the lower-case names from Appendix A. Generated IDs use
`INTEGER GENERATED BY DEFAULT AS IDENTITY`; the seed inserts explicit IDs and then
resets the sequences. Dates use DATE, session times TIME, upload times TIMESTAMPTZ,
flags BOOLEAN, scores/experience/positions/version numbers INTEGER, and text values
TEXT. Every column is NOT NULL except author.orcid, paper.session_id,
paper_version.change_note and review.confidential_comments.

| Relation | Primary key | Foreign keys / additional keys |
| --- | --- | --- |
| app_user | user_id | email UNIQUE |
| author | author_id | author_id -> app_user.user_id |
| author_research_area | (author_id, area_label) | author_id -> author.author_id |
| reviewer | reviewer_id | reviewer_id -> app_user.user_id |
| reviewer_expertise | (reviewer_id, area_label) | reviewer_id -> reviewer.reviewer_id |
| conference | conference_id | No additional unique key: acronyms can repeat across editions |
| conference_host | (conference_id, host_name) | conference_id -> conference.conference_id |
| conference_reviewer | (conference_id, reviewer_id) | conference_id -> conference; reviewer_id -> reviewer |
| track | track_id | conference_id -> conference; coordinator_id -> reviewer; (conference_id, coordinator_id) -> conference_reviewer |
| conference_session | session_id | conference_id -> conference; chair_id -> reviewer; (conference_id, chair_id) -> conference_reviewer |
| paper | paper_id | track_id -> track; session_id -> conference_session |
| paper_keyword | (paper_id, keyword) | paper_id -> paper |
| paper_author | (paper_id, author_id) | paper_id -> paper; author_id -> author; UNIQUE (paper_id, author_position) |
| paper_version | (paper_id, version_no) | paper_id -> paper |
| review | review_id | paper_id -> paper; reviewer_id -> reviewer; UNIQUE (paper_id, reviewer_id) |

Where only a table is named, the foreign key references its primary key. The partial
unique index `one_corresponding_author` also allows at most one row per paper_id with
is_corresponding = true.

## Database constraints and required checks

CHECK constraints enforce the five paper statuses, integer scores from 1 to 5,
accept/reject recommendations, positive author positions and version numbers,
nonnegative reviewing experience, conference end_date >= start_date, and session
end_time > start_time. Required values are NOT NULL, including review comments,
score, recommendation and submission date. Email, author position within a paper,
and one review per reviewer and paper are unique in the database.

The two required application checks are in `service.py` and run on every create and
update:

- **Self-review:** a review is rejected if its reviewer is an author of the paper. This
  is checked when a review is created or replaced and when a paper's authors are
  replaced.
- **Session assignment:** a paper in a session must be accepted, and its track and
  session must belong to the same conference. This is checked when a paper is created
  or updated (including status, track and session changes). Changing a session's
  conference is rejected if it would make any of its assigned papers invalid.

Conferences and tracks are read-only in the web application, so their conference
cannot change there. A rejected change returns an error and leaves the old data in
place.

## Optional business rules and assumptions

- Every user is an author, a reviewer or both: enforced when a user is created or
  updated. Removing a role that is still in use is blocked by foreign keys.
- Authors have at least one research area and reviewers at least one expertise label:
  enforced on user create/update. Duplicate or blank labels are rejected.
- Every paper has at least one author, keyword and version: enforced on paper
  create/update.
- Exactly one corresponding author per paper: enforced by the application. The partial
  unique index also stops a second corresponding author in direct SQL.
- Track coordinators and session chairs belong to the conference's reviewer pool:
  enforced by composite foreign keys, in addition to their foreign keys to reviewer.
- Every conference has at least one host, track and pool reviewer: true in the seed
  data but not enforced, because conferences cannot be edited through the web app.
- A session date must fall within its conference's dates: enforced on session
  create/update.
- Version numbers may have gaps. The current version is the highest version_no and is
  computed when needed. The acceptance rate is also computed, not stored.
- Reviews may stay on a paper that is later withdrawn. Only completed reviews are
  stored; there is no draft status or review-assignment table.
- Author positions must be distinct positive integers but need not be consecutive.
  ORCIDs, conference acronyms, track names and room labels do not have to be unique.
- Submission and review deadlines are stored as dates only. Late submissions, review
  assignment, expertise matching, deadline order and overlapping sessions are not
  restricted, since Assignment 1 does not require it.
- The web application stores emails in lower case. The database UNIQUE constraint is
  case-sensitive, so the lower-casing is what prevents two emails that differ only in
  case.
- There is no login and no real file upload; neither is required. file_location
  stores a path, and the seed's PDF files do not actually exist.
- No triggers are used. The cross-table checks are done in the application, as the
  assignment allows, and are not protected against concurrent edits.

## Deletion actions

Deleting a paper cascades to its authorship, keyword, version and review rows, since
they have no meaning without the paper. Deleting a user cascades to their author and
reviewer profiles and labels, but if the user is referenced by an authorship, review,
reviewer pool, track or session, the deletion is rejected. An unused user can be
deleted. Removing a role that is in use is rejected the same way.

Deleting a conference cascades only to its hosts and reviewer pool rows; a conference
that still has tracks or sessions cannot be deleted. No cascade removes users or
reviewers. The other foreign keys use the default NO ACTION, so a referenced track,
session, author or reviewer cannot be deleted while it is in use. To delete a session
that has papers, unassign its papers first. The two DELETE tasks in Part 2 rely on
these actions, and foreign keys are never disabled.

## Changes from the Assignment 1 diagrams

The total, overlapping USER specialization becomes AUTHOR and REVIEWER tables that
share the user's primary key. Multivalued attributes become separate child tables
rather than independent label entities. The position and corresponding-author
attributes of AUTHORED_BY move to PAPER_AUTHOR. The weak entity PaperVersion keeps
the key (paper_id, version_no), and the optional session relationship becomes the
nullable PAPER.session_id. Attribute names follow Appendix A. In my UML diagram the
review score was Real; it is now INTEGER 1-5 because Assignment 3 requires that. I
also added the composite reviewer-pool foreign keys and the partial unique index on
the corresponding author. They add integrity checks without changing the model.

## Tests and evidence

The tests drop and rebuild the assignment tables, so run them only on a disposable
database:

```bash
pip install -r requirements-dev.txt
export DATABASE_URL='postgresql+psycopg://YOUR_USER:YOUR_PASSWORD@localhost:5432/conference_test'
export ASSIGNMENT_TEST_DATABASE=1
python -m pytest -q
```

The 34 tests check the exact query results, both update branches, both deletions and
their cascades, CRUD for users, papers, reviews and sessions, self-review rejection in
both directions, the session assignment checks, rejected deletion of referenced
records, the database constraints, and rollback when a nested insert fails.

With the API running on a freshly seeded database, `python demo.py --url
http://localhost:8000` sends real HTTP requests that create, read, update and delete
a user, session, paper and review, and triggers the expected rejections. It deletes
the records it created at the end.

Saved results:

- `evidence/part2-output.txt`: output of `run_part2.py` (Tasks 1 to 8).
- `evidence/test-results.txt`: the pytest run (34 passed).
- `evidence/api-demo-output.txt` and `evidence/api-demo.json`: the 30 HTTP requests
  made by `demo.py` and their responses.
- `evidence/restore-results.txt`: `database.sql` restored into a second empty
  database, followed by the query and CRUD checks run against it.

## Deployment

The application runs on Render, built from the `Dockerfile`, with `DATABASE_URL` set
as a secret to the pooled Neon connection string. The Neon database was initialized
once with `manage.py` and is not reset when the web service restarts. Setup details
are in [docs/DEPLOYMENT.md](docs/DEPLOYMENT.md). `neon.ts`, `package.json` and
`package-lock.json` are configuration files for the Neon command-line tool; the
application itself does not use Node.js.

## Documentation references

The model comes from Assignment 1 and my EER/UML diagrams. Lecture 6 (SQL DDL parts 1
and 2) covers the keys, foreign keys, CHECK, NOT NULL and deletion actions. Lecture 8
(Complex SQL part 1) covers GROUP BY, HAVING, subqueries and views, which are used in
the Part 2 aggregates, the nested reviewer-count query and the view. Lecture 9 (FDs
and normalization part 1) is the basis for keeping values atomic and moving
multivalued attributes into separate tables.

Library documentation used:
[SQLAlchemy transactions and connections](https://docs.sqlalchemy.org/en/20/core/connections.html),
[FastAPI request bodies](https://fastapi.tiangolo.com/tutorial/body/),
[PostgreSQL constraints](https://www.postgresql.org/docs/14/ddl-constraints.html) and
[Neon connection pooling](https://neon.com/docs/connect/connection-pooling).
