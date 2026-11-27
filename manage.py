import argparse
from sqlalchemy import text
from db import ROOT, execute_script, make_engine

TABLES = ('app_user','author','author_research_area','reviewer','reviewer_expertise',
          'conference','conference_host','conference_reviewer','track','conference_session',
          'paper','paper_keyword','paper_author','paper_version','review')

def initialize(engine, reset=False, show=False):
    with engine.begin() as conn:
        if reset:
            statement = 'DROP TABLE IF EXISTS ' + ','.join(reversed(TABLES)) + ' CASCADE'
            if show:
                print(statement + ';')
            conn.execute(text(statement))
        print('\nTASK 1 - CREATE TABLES AND CONSTRAINTS')
        execute_script(conn, ROOT / 'sql/schema.sql', show)
        execute_script(conn, ROOT / 'sql/view.sql', show)
        print('Created 15 tables and accepted_paper_schedule view.')
        print('\nTASK 2 - INSERT SEED DATA')
        execute_script(conn, ROOT / 'sql/seed.sql', show)
        for table in TABLES:
            sql = f'SELECT COUNT(*) AS row_count FROM {table}'
            if show:
                print(sql + ';')
            print(f'{table}: {conn.scalar(text(sql))}')

if __name__ == '__main__':
    parser = argparse.ArgumentParser(description='Initialize a dedicated assignment database.')
    parser.add_argument('--reset', action='store_true', help='Drop and rebuild assignment tables, losing changes.')
    args = parser.parse_args()
    initialize(make_engine(direct=True), reset=args.reset, show=True)
