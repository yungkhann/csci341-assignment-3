import argparse
import json
from sqlalchemy import text
from db import make_engine, execute_script, ROOT
from manage import initialize
from queries import QUERIES, PARAMS

BEFORE = {
'3.1': ("SELECT user_id,email,phone_number FROM app_user WHERE email=:email", PARAMS['3.1']),
'3.2': ('SELECT conference_id,city,review_deadline FROM conference ORDER BY conference_id', {}),
'4.1': ("""SELECT p.paper_id,p.title,p.status,
 (SELECT COUNT(*) FROM paper_author a WHERE a.paper_id=p.paper_id) AS authors,
 (SELECT COUNT(*) FROM paper_keyword k WHERE k.paper_id=p.paper_id) AS keywords,
 (SELECT COUNT(*) FROM paper_version v WHERE v.paper_id=p.paper_id) AS versions,
 (SELECT COUNT(*) FROM review r WHERE r.paper_id=p.paper_id) AS reviews
 FROM paper p ORDER BY p.paper_id""", {}),
'4.2': ("""SELECT s.session_id,s.title,c.city,COUNT(p.paper_id) AS assigned_papers
 FROM conference_session s JOIN conference c ON c.conference_id=s.conference_id
 LEFT JOIN paper p ON p.session_id=s.session_id
 GROUP BY s.session_id,s.title,c.city ORDER BY s.session_id""", {})
}

def display(conn, sql, params=None):
    print('SQL:\n' + sql + ';')
    print('Bound parameters: ' + json.dumps(params or {}, default=str))
    result = conn.execute(text(sql), params or {})
    if result.returns_rows:
        rows = [dict(row) for row in result.mappings()]
        print(json.dumps(rows, indent=2, default=str))
        print(f'Result rows: {len(rows)}')
        return rows
    print(f'Affected rows: {result.rowcount}')


def run(engine):
    for task, sql in QUERIES.items():
        print('\n' + '=' * 64 + '\nTASK ' + task)
        with engine.connect() as conn:
            tx = conn.begin()
            try:
                if task in BEFORE:
                    print('BEFORE:')
                    display(conn, *BEFORE[task])
                if task == '8':
                    print('TASK 8 - CREATE DATABASE VIEW')
                    execute_script(conn, ROOT / 'sql/view.sql', show=True)
                print('OPERATION:')
                display(conn, sql, PARAMS.get(task))
                if task in BEFORE:
                    print('AFTER:')
                    display(conn, *BEFORE[task])
                    if task == '4.1':
                        display(conn, """SELECT
 (SELECT COUNT(*) FROM app_user) AS users,
 (SELECT COUNT(*) FROM track) AS tracks,
 (SELECT COUNT(*) FROM conference) AS conferences,
 (SELECT COUNT(*) FROM paper_author WHERE paper_id IN (5,9)) AS remaining_authors,
 (SELECT COUNT(*) FROM paper_keyword WHERE paper_id IN (5,9)) AS remaining_keywords,
 (SELECT COUNT(*) FROM paper_version WHERE paper_id IN (5,9)) AS remaining_versions,
 (SELECT COUNT(*) FROM review WHERE paper_id IN (5,9)) AS remaining_reviews""")
            finally:
                tx.rollback()
            print('ROLLBACK: original seed rows preserved for the next task.')
    print('\nFINAL SEED CHECK:')
    with engine.connect() as conn:
        display(conn, 'SELECT (SELECT COUNT(*) FROM paper) AS papers, (SELECT COUNT(*) FROM review) AS reviews')

if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--reset', action='store_true', help='Rebuild the dedicated assignment database first.')
    args = parser.parse_args()
    engine = make_engine(direct=True)
    initialize(engine, reset=args.reset, show=True)
    run(engine)
