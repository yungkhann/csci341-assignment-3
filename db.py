import os
from pathlib import Path
from dotenv import load_dotenv
from sqlalchemy import create_engine, make_url, text

ROOT = Path(__file__).resolve().parent
load_dotenv(ROOT / '.env.local')
load_dotenv(ROOT / '.env')

def make_engine(direct=False):
    url = os.environ.get('DATABASE_URL')
    if not url:
        raise RuntimeError('Set DATABASE_URL to a dedicated PostgreSQL assignment database.')
    if url.startswith('postgres://'):
        url = 'postgresql+psycopg://' + url[len('postgres://'):]
    elif url.startswith('postgresql://'):
        url = 'postgresql+psycopg://' + url[len('postgresql://'):]
    if not url.startswith('postgresql+psycopg://'):
        raise RuntimeError('This project requires PostgreSQL with the psycopg driver.')
    url = make_url(url)
    if direct and url.host and '-pooler.' in url.host:
        url = url.set(host=url.host.replace('-pooler.', '.', 1))
    return create_engine(url, pool_pre_ping=True)

def execute_script(conn, path, show=False):
    for statement in path.read_text().split(';'):
        if statement.strip():
            if show:
                print(statement.strip() + ';')
            conn.execute(text(statement))
