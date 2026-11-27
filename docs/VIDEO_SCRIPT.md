# Presentation script (target 8-9 minutes)

Record after public deployment. Show the real URL and actual results, not a slide
claiming successful execution. Upload the final video to Drive with instructor/TA
access. Put its link in links.txt; exclude the video bytes from the Moodle ZIP.

## 0:00-0:30 - Introduction

"I am Ualikhan Yertayev, student ID 202313606. This is my individual CSCI 341
Assignment 3 implementation of the conference and paper review system. I use
PostgreSQL, SQLAlchemy and FastAPI's interactive administrative interface."

## 0:30-1:40 - Part 1: database creation and sample data

Show sql/schema.sql and docs/SCHEMA.md. Explain shared-PK author/reviewer subtypes,
label relations, composite paper-version identity, and authorship order. Highlight
unique email, paper-author positions, reviewer-paper uniqueness and required checks.
Show paper-version CASCADE and the optional corresponding-author unique index and
pool membership FKs.

On a disposable presentation DB, run `python run_part2.py --reset` and capture its
output. Show Task 1 and Task 2 table counts. Point out 12 users/papers, 14 versions,
15 completed reviews, the empty conference and tracks, zero-review reviewer, and
both-role users. Do not reset the production grading database during a demonstration.

## 1:40-4:00 - Part 2: numbered code and actual results

Show queries.py alongside evidence/part2-output.txt, or execute the runner live.

- 3.1: Arman's email identifies one user; phone changes to +77773414141.
- 3.2: one CASE UPDATE adds seven days in Astana and three elsewhere. Show all three
  before/after dates. Explain rollback before each independent next demonstration.
- 4.1: Amina's withdrawn papers 5 and 9 disappear together with dependent rows;
  users/tracks/conferences remain. 4.2 removes only empty Astana sessions 4 and 6.
- 5.1-5.4: accepted papers and corresponding authors; case-insensitive phrase;
  descending versions 3,1; qualified Databases reviewers 5,6,7 in conference 1.
- 6.1-6.3: LEFT JOIN retains empty tracks, reviewers and conferences. Distinct counts
  prevent author/review joins from inflating paper totals. AVG consumes actual reviews.
- 6.4: reviewer counts 4,3,3,2,1,1,1,0 give mean 1.875; reviewers 5,6,7,8 qualify.
- 7: accepted/(accepted+rejected), not all submissions; results 75.00, 50.00 and NULL.
- 8: show CREATE VIEW and ordered SELECT; paper 2 is accepted but unscheduled, so absent.

## 4:00-7:40 - Part 3: public web application and CRUD

Open the deployed `/docs` URL. Explain **Try it out** and show supporting IDs from
`/reference`. Use docs/examples JSON or the generated demo HTTP transcript as a guide.

1. Create a temporary user with both author and reviewer profiles. GET the user,
   replace the phone and research label with PUT, and show the updated record.
2. Create a temporary empty session in conference 1 with pool chair 7, date
   2026-12-10, and start/end 15:00/16:00. GET it and change its room using PUT.
3. Create an accepted paper in track 1, authored by the new user, scheduled into the
   new session, with a keyword and initial version. GET it. PUT a revised title and
   second version numbered 3; show highest version 3 as current.
4. Create a completed review of this paper by reviewer 8. GET it and PUT score 5.
5. Attempt a review by the new user: show the self-review rejection. Attempt to
   change paper 1's authors to add reviewer 6: show the reverse self-review rejection.
6. Attempt to mark the scheduled demo paper rejected, change it to track 3, or move
   its session to conference 2: show invalid assignment rejection and intact old values.
7. Attempt a duplicate review or score 6: show the error. Explain transaction rollback.
8. DELETE the temporary review, paper, session and user in that order. Show 404 after
   each deletion. The original seed records should remain unchanged.

`python demo.py --url https://YOUR-DEPLOYED-HOST` can execute this workflow over HTTP
and save every actual request/response. Use it only against the fictional demo data.

## 7:40-8:30 - Persistence, restoration and close

Show the persistent PostgreSQL service configuration without exposing secrets. Show
that a created temporary record survives a web-service restart, then clean it up.
Show database.sql, requirements.txt, README, test-results and the one-page summary.
Explain any remaining limitations truthfully. Verify the video and app URLs from
another account and keep the deployment available during grading.
