# Verification record

Run date: November 22, 2026 (Asia/Almaty).

- PostgreSQL 14.19, Python 3.14.6, SQLAlchemy 2.1.9, psycopg 3.3.9,
  FastAPI 0.165.0 and uvicorn 0.54.0.
- `test-results.txt`: 34 passing integration tests against real PostgreSQL.
  One upstream TestClient/httpx deprecation warning is non-failing.
- `part2-output.txt`: actual schema creation, seed insertion, all table row counts,
  and numbered tasks 3.1 through 8, including SQL, bound parameters, actual results,
  mutation before/after values, and independent transaction rollbacks.
- `api-demo-output.txt` and `api-demo.json`: 30 actual HTTP exchanges against a
  running uvicorn server. All four CRUD workflows completed; self-reviews, changes
  that invalidate assignments, and duplicate reviews were rejected. Temporary rows
  were removed and seeded resource values retained.
- `restore-results.txt`: the initial ZIP was extracted, its plain SQL dump restored
  with `psql -v ON_ERROR_STOP=1` into a second empty PostgreSQL database, and its
  extracted Python source executed without reseeding. Every retrieval and exact
  aggregate assertion passed, as did user/paper/review/session CRUD, seed business
  rules and supporting API endpoints. All 15 tables' seed contents matched their
  pre-demonstration snapshot after cleanup.
- Python compilation and ZIP integrity checks passed. The executive summary was
  rendered and visually checked; it is one A4 page.

Not verified: Docker image build on a container engine, external deployment,
persistence across a hosting-provider restart, browser rendering (browser access
host unavailable), a final video/Drive link, and individual team registration.

The final archive adds this verification record and the restoration transcript to
the tested source; the implementation, dependencies and SQL export are unchanged.
