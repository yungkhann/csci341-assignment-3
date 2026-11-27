from fastapi import FastAPI, Query
from fastapi.responses import HTMLResponse, JSONResponse
from sqlalchemy import text
from sqlalchemy.exc import IntegrityError
from db import make_engine
from models import UserInput, PaperInput, ReviewInput, SessionInput
import service as svc

engine = make_engine()
app = FastAPI(title='Conference & Paper Review Manager', version='1.0.0',
              description='CSCI 341 Assignment 3. Use Try it out in each endpoint. PUT replaces the complete resource, including nested profiles or paper children. No authentication is required for this fictional academic demo.')

@app.exception_handler(svc.Invalid)
async def invalid_handler(request, exc):
    return JSONResponse(status_code=422, content={'detail':str(exc)})

@app.exception_handler(svc.Missing)
async def missing_handler(request, exc):
    return JSONResponse(status_code=404, content={'detail':str(exc)})

@app.exception_handler(IntegrityError)
async def integrity_handler(request, exc):
    diag = getattr(exc.orig, 'diag', None)
    name = getattr(diag, 'constraint_name', None)
    code = getattr(exc.orig, 'sqlstate', '')
    messages = {'23503':'Referenced record is missing or still in use.',
                '23505':'A unique value or relationship already exists.',
                '23514':'A database value check failed.',
                '23502':'A required value is missing.'}
    return JSONResponse(status_code=409, content={'detail':messages.get(code,'Database integrity constraint failed.'),
                                                 'constraint':name})

@app.get('/', response_class=HTMLResponse, include_in_schema=False)
def home():
    return '''<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1"><title>Conference Manager</title>
    <style>body{font:18px/1.6 system-ui;max-width:760px;margin:8vh auto;padding:24px;color:#142d45}a{color:#155db1}h1{line-height:1.2}li{margin:12px 0}code{background:#edf2f6;padding:3px}</style>
    <h1>Conference &amp; Paper Review Manager</h1><p>Research conferences, papers, reviews and presentation sessions.</p>
    <p><a href="/docs">Open the interactive administrative interface</a></p>
    <ul><li>Users: manage author and reviewer profiles and their labels.</li>
    <li>Papers: manage authors, keywords, versions and session assignments.</li>
    <li>Reviews and sessions: create, inspect, replace and delete records.</li></ul>
    <p>Expand an operation and select <strong>Try it out</strong>. GET an existing record before editing it. PUT requires the full resource. IDs are assigned automatically.</p>
    <p>Supporting data: <a href="/reference">conferences, tracks and reviewer pools</a>.<br>Schedule: <a href="/schedule">accepted papers with sessions</a>.</p></html>'''

@app.get('/health', tags=['System'])
def health():
    with engine.connect() as conn:
        conn.execute(text('SELECT 1'))
    return {'status':'ok','database':'postgresql'}

@app.get('/reference', tags=['Supporting data'])
def reference():
    tables = ('conference','conference_host','track','conference_reviewer','author',
              'author_research_area','reviewer','reviewer_expertise')
    with engine.connect() as conn:
        return {t:svc.rows(conn,f'SELECT * FROM {t} ORDER BY 1,2') for t in tables}

@app.get('/schedule', tags=['Supporting data'])
def schedule():
    with engine.connect() as conn:
        return svc.rows(conn, 'SELECT * FROM accepted_paper_schedule ORDER BY conference_id,session_date,start_time,session_id,paper_id')

@app.get('/users', tags=['Users'])
def users(limit: int = Query(100,ge=1,le=500), offset: int = Query(0,ge=0)):
    with engine.connect() as conn:
        return svc.rows(conn,'SELECT * FROM app_user ORDER BY user_id LIMIT :limit OFFSET :offset',locals_params(limit,offset))

@app.get('/users/{identity}', tags=['Users'])
def user(identity: int):
    with engine.connect() as conn:
        return svc.user_detail(conn, identity)

@app.post('/users', tags=['Users'], status_code=201)
def create_user(body: UserInput):
    with engine.begin() as conn:
        return svc.save_user(conn, body)

@app.put('/users/{identity}', tags=['Users'])
def update_user(identity: int, body: UserInput):
    with engine.begin() as conn:
        return svc.save_user(conn, body, identity)

@app.delete('/users/{identity}', tags=['Users'])
def delete_user(identity: int):
    with engine.begin() as conn:
        return svc.delete(conn,'app_user',identity)

@app.get('/papers', tags=['Papers'])
def papers(limit: int = Query(100,ge=1,le=500), offset: int = Query(0,ge=0)):
    with engine.connect() as conn:
        return svc.rows(conn,'SELECT * FROM paper ORDER BY paper_id LIMIT :limit OFFSET :offset',locals_params(limit,offset))

@app.get('/papers/{identity}', tags=['Papers'])
def paper(identity: int):
    with engine.connect() as conn:
        return svc.paper_detail(conn,identity)

@app.post('/papers', tags=['Papers'], status_code=201)
def create_paper(body: PaperInput):
    with engine.begin() as conn:
        return svc.save_paper(conn,body)

@app.put('/papers/{identity}', tags=['Papers'])
def update_paper(identity: int, body: PaperInput):
    with engine.begin() as conn:
        return svc.save_paper(conn,body,identity)

@app.delete('/papers/{identity}', tags=['Papers'])
def delete_paper(identity: int):
    with engine.begin() as conn:
        return svc.delete(conn,'paper',identity)

@app.get('/reviews', tags=['Reviews'])
def reviews(limit: int = Query(100,ge=1,le=500), offset: int = Query(0,ge=0)):
    with engine.connect() as conn:
        return svc.rows(conn,'SELECT * FROM review ORDER BY review_id LIMIT :limit OFFSET :offset',locals_params(limit,offset))

@app.get('/reviews/{identity}', tags=['Reviews'])
def review(identity: int):
    with engine.connect() as conn:
        return svc.require(conn,'review',identity)

@app.post('/reviews', tags=['Reviews'], status_code=201)
def create_review(body: ReviewInput):
    with engine.begin() as conn:
        return svc.save_review(conn,body)

@app.put('/reviews/{identity}', tags=['Reviews'])
def update_review(identity: int, body: ReviewInput):
    with engine.begin() as conn:
        return svc.save_review(conn,body,identity)

@app.delete('/reviews/{identity}', tags=['Reviews'])
def delete_review(identity: int):
    with engine.begin() as conn:
        return svc.delete(conn,'review',identity)

@app.get('/sessions', tags=['Sessions'])
def sessions(limit: int = Query(100,ge=1,le=500), offset: int = Query(0,ge=0)):
    with engine.connect() as conn:
        return svc.rows(conn,'SELECT * FROM conference_session ORDER BY session_id LIMIT :limit OFFSET :offset',locals_params(limit,offset))

@app.get('/sessions/{identity}', tags=['Sessions'])
def session(identity: int):
    with engine.connect() as conn:
        return svc.require(conn,'conference_session',identity)

@app.post('/sessions', tags=['Sessions'], status_code=201)
def create_session(body: SessionInput):
    with engine.begin() as conn:
        return svc.save_session(conn,body)

@app.put('/sessions/{identity}', tags=['Sessions'])
def update_session(identity: int, body: SessionInput):
    with engine.begin() as conn:
        return svc.save_session(conn,body,identity)

@app.delete('/sessions/{identity}', tags=['Sessions'])
def delete_session(identity: int):
    with engine.begin() as conn:
        return svc.delete(conn,'conference_session',identity)


def locals_params(limit,offset):
    return {'limit':limit,'offset':offset}
