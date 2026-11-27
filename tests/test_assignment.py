import os
import sys
from copy import deepcopy
from pathlib import Path
import pytest
from fastapi.testclient import TestClient
from sqlalchemy import text
from sqlalchemy.exc import IntegrityError
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
if os.environ.get('ASSIGNMENT_TEST_DATABASE') != '1':
    raise RuntimeError('Set ASSIGNMENT_TEST_DATABASE=1 with a dedicated test DATABASE_URL.')
from app import app, engine
from manage import initialize
from queries import QUERIES, PARAMS
client = TestClient(app)

@pytest.fixture(autouse=True)
def seed():
    initialize(engine, reset=True)
    yield

@pytest.fixture(scope='session', autouse=True)
def restore_at_end():
    yield
    initialize(engine, reset=True)

def query(task):
    with engine.connect() as conn:
        return [dict(r) for r in conn.execute(text(QUERIES[task]), PARAMS.get(task, {})).mappings()]

def payload(route, identity):
    data = client.get(f'/{route}/{identity}').json()
    for field in ('user_id','paper_id' if route=='papers' else '', 'session_id' if route=='sessions' else '', 'current_version_no'):
        data.pop(field,None)
    return data

def review_input(paper=2, reviewer=8):
    return dict(paper_id=paper, reviewer_id=reviewer, overall_score=4,
                recommendation='accept', comments_for_authors='Useful evaluation.',
                confidential_comments=None, review_submission_date='2026-11-15')

def test_all_retrievals_and_expected_edge_cases():
    for task in ('5.1','5.2','5.3','5.4','6.1','6.2','6.3','6.4','7','8'):
        assert query(task), task
    assert [r['paper_id'] for r in query('5.1')] == [1,2,7,12]
    assert [r['paper_id'] for r in query('5.2')] == [1,3,5,11]
    assert [r['version_no'] for r in query('5.3')] == [3,1]
    assert [r['reviewer_id'] for r in query('5.4')] == [5,6,7]
    assert [(r['paper_count'],r['author_count']) for r in query('6.1')] == [(5,5),(4,5),(3,3),(0,0),(0,0)]
    reviewers = query('6.2')
    assert [r['review_count'] for r in reviewers] == [4,3,3,2,1,1,1,0]
    assert reviewers[-1]['average_overall_score'] is None
    conf = query('6.3')
    assert [(r['paper_count'],r['accepted_count']) for r in conf] == [(9,3),(3,1),(0,0)]
    assert float(conf[0]['average_overall_score']) == pytest.approx(41/12)
    assert float(conf[1]['average_overall_score']) == pytest.approx(8/3)
    assert conf[2]['average_overall_score'] is None
    assert [r['reviewer_id'] for r in query('6.4')] == [5,6,7,8]
    assert all(float(r['overall_average']) == 1.875 for r in query('6.4'))
    assert [r['acceptance_rate'] for r in query('7')] == [75,50,None]
    assert [r['paper_id'] for r in query('8')] == [1,12,7]

def test_mutations_and_rollback():
    for task,expected in [('3.1',1),('3.2',3),('4.1',2),('4.2',2)]:
        with engine.connect() as conn:
            tx=conn.begin()
            values=conn.execute(text(QUERIES[task]),PARAMS[task]).mappings().all()
            assert len(values)==expected
            if task=='3.1':
                assert values[0]['phone_number']=='+77773414141'
            if task=='3.2':
                assert [str(v['review_deadline']) for v in sorted(values,key=lambda r:r['conference_id'])]==['2026-11-27','2026-11-25','2027-02-22']
            if task=='4.1':
                assert {v['paper_id'] for v in values}=={5,9}
                for table in ('paper_author','paper_keyword','paper_version','review'):
                    assert conn.scalar(text(f'SELECT COUNT(*) FROM {table} WHERE paper_id IN (5,9)'))==0
                assert conn.scalar(text('SELECT COUNT(*) FROM app_user'))==12
            if task=='4.2':
                assert {v['session_id'] for v in values}=={4,6}
                assert conn.scalar(text('SELECT COUNT(*) FROM conference'))==3
            tx.rollback()
            assert conn.scalar(text('SELECT COUNT(*) FROM paper'))==12

def test_user_crud_with_profiles():
    data=dict(given_name='Demo',surname='Student',email='demo@example.com',affiliation='NU',country='Kazakhstan',phone_number='+77000000000',author={'orcid':None,'research_areas':['Databases']},reviewer={'years_experience':3,'expertise':['Databases','Systems']})
    response=client.post('/users',json=data)
    assert response.status_code==201,response.text
    identity=response.json()['user_id']
    assert client.get(f'/users/{identity}').json()['reviewer']['years_experience']==3
    data['phone_number']='+77773414141'
    data['author']['research_areas']=['Networks']
    data['reviewer']=None
    response=client.put(f'/users/{identity}',json=data)
    assert response.status_code==200,response.text
    assert response.json()['author']['research_areas']==['Networks']
    assert response.json()['reviewer'] is None
    assert client.delete(f'/users/{identity}').status_code==200
    assert client.get(f'/users/{identity}').status_code==404

def test_paper_crud_children_and_cascade():
    data=payload('papers',1)
    data.update(title='Demo paper',session_id=None,status='submitted')
    response=client.post('/papers',json=data)
    assert response.status_code==201,response.text
    identity=response.json()['paper_id']
    assert response.json()['current_version_no']==3
    data['versions'].append(dict(version_no=8,file_location='papers/demo/v8.pdf',uploaded_at='2026-11-20T12:00:00+05:00',change_note='Revision'))
    data.update(title='Revised demo paper',status='accepted',session_id=1)
    assert client.put(f'/papers/{identity}',json=data).json()['current_version_no']==8
    assert client.get(f'/papers/{identity}').json()['title']=='Revised demo paper'
    assert client.post('/reviews',json=review_input(identity,8)).status_code==201
    assert client.delete(f'/papers/{identity}').status_code==200
    with engine.connect() as conn:
        for table in ('paper_author','paper_keyword','paper_version','review'):
            assert conn.scalar(text(f'SELECT COUNT(*) FROM {table} WHERE paper_id=:id'),{'id':identity})==0

def test_review_crud():
    data=review_input()
    response=client.post('/reviews',json=data)
    assert response.status_code==201,response.text
    identity=response.json()['review_id']
    assert client.get(f'/reviews/{identity}').json()['overall_score']==4
    data.update(overall_score=5,comments_for_authors='Revised review.')
    assert client.put(f'/reviews/{identity}',json=data).json()['overall_score']==5
    assert client.delete(f'/reviews/{identity}').status_code==200
    assert client.get(f'/reviews/{identity}').status_code==404

def test_session_crud():
    data=payload('sessions',4)
    data['title']='Demo empty session'
    response=client.post('/sessions',json=data)
    assert response.status_code==201,response.text
    identity=response.json()['session_id']
    data['room_label']='A999'
    assert client.put(f'/sessions/{identity}',json=data).json()['room_label']=='A999'
    assert client.get(f'/sessions/{identity}').json()['title']=='Demo empty session'
    assert client.delete(f'/sessions/{identity}').status_code==200
    assert client.get(f'/sessions/{identity}').status_code==404

@pytest.mark.parametrize('method,path',[('post','/reviews'),('put','/reviews/1')])
def test_self_review_on_create_and_update(method,path):
    response=getattr(client,method)(path,json=review_input(1,5))
    assert response.status_code==422
    assert 'Self-review' in response.json()['detail']
    assert client.get('/reviews/1').json()['paper_id']==2

def test_author_change_cannot_create_self_review():
    data=payload('papers',1)
    data['authors'].append(dict(author_id=6,author_position=3,is_corresponding=False))
    response=client.put('/papers/1',json=data)
    assert response.status_code==422
    assert 'self-review' in response.json()['detail']
    assert len(client.get('/papers/1').json()['authors'])==2

@pytest.mark.parametrize('change',[dict(status='rejected'),dict(track_id=3),dict(session_id=3)])
def test_paper_change_cannot_invalidate_schedule(change):
    data=payload('papers',1)
    data.update(change)
    assert client.put('/papers/1',json=data).status_code==422
    result=client.get('/papers/1').json()
    assert (result['status'],result['track_id'],result['session_id'])==('accepted',1,1)

def test_invalid_assignment_and_session_conference_change():
    data=payload('papers',1)
    data.update(status='submitted',session_id=1)
    assert client.post('/papers',json=data).status_code==422
    session=payload('sessions',1)
    session.update(conference_id=2,session_date='2026-12-15',chair_id=6)
    response=client.put('/sessions/1',json=session)
    assert response.status_code==422
    assert 'invalidate assigned papers' in response.json()['detail']
    assert client.get('/sessions/1').json()['conference_id']==1

def test_atomic_rollback_when_nested_foreign_key_fails():
    before=client.get('/papers/1').json()
    data=payload('papers',1)
    data['title']='Must roll back'
    data['authors'][0]['author_id']=99999
    assert client.put('/papers/1',json=data).status_code==409
    assert client.get('/papers/1').json()==before

def test_uniqueness_and_referenced_deletion():
    assert client.post('/reviews',json=review_input(2,5)).status_code==409
    data=payload('users',1)
    assert client.post('/users',json=data).status_code==409
    assert client.delete('/sessions/1').status_code==409
    assert client.delete('/users/1').status_code==409
    assert client.get('/users/1').status_code==200
    data['author']=None
    assert client.put('/users/1',json=data).status_code==422

def test_paper_children_and_corresponding_author_rules():
    original=payload('papers',1)
    for key in ('authors','keywords','versions'):
        data=deepcopy(original)
        data[key]=[]
        assert client.post('/papers',json=data).status_code==422
    data=deepcopy(original)
    data['authors'][0]['is_corresponding']=False
    assert client.post('/papers',json=data).status_code==422
    data=deepcopy(original)
    data['authors'][1]['author_position']=1
    assert client.post('/papers',json=data).status_code==422

@pytest.mark.parametrize('statement',[
 "UPDATE paper SET status='pending' WHERE paper_id=1",
 "UPDATE review SET overall_score=0 WHERE review_id=1",
 "UPDATE review SET overall_score=6 WHERE review_id=1",
 "UPDATE review SET recommendation='maybe' WHERE review_id=1",
 "UPDATE paper_author SET author_position=0 WHERE paper_id=1 AND author_id=1",
 "UPDATE paper_version SET version_no=0 WHERE paper_id=1 AND version_no=1",
 "UPDATE reviewer SET years_experience=-1 WHERE reviewer_id=5",
 "UPDATE conference SET end_date=start_date-1 WHERE conference_id=1",
 "UPDATE conference_session SET end_time=start_time WHERE session_id=1",
 "UPDATE paper_author SET author_position=1 WHERE paper_id=1 AND author_id=5",
 "UPDATE paper_author SET is_corresponding=TRUE WHERE paper_id=1 AND author_id=5",
 "UPDATE app_user SET email='arman.armanov@example.com' WHERE user_id=2",
 "UPDATE track SET coordinator_id=12 WHERE track_id=3",
 "UPDATE conference_session SET chair_id=12 WHERE session_id=3",
 "UPDATE paper SET track_id=99999 WHERE paper_id=1",
 "UPDATE review SET comments_for_authors=NULL WHERE review_id=1",
])
def test_database_constraints_without_application(statement):
    with pytest.raises(IntegrityError):
        with engine.begin() as conn:
            conn.execute(text(statement))

def test_sample_data_business_rules():
    checks=[
      'SELECT COUNT(*) FROM app_user u WHERE NOT EXISTS (SELECT 1 FROM author a WHERE a.author_id=u.user_id) AND NOT EXISTS (SELECT 1 FROM reviewer r WHERE r.reviewer_id=u.user_id)',
      'SELECT COUNT(*) FROM author a WHERE NOT EXISTS (SELECT 1 FROM author_research_area x WHERE x.author_id=a.author_id)',
      'SELECT COUNT(*) FROM reviewer r WHERE NOT EXISTS (SELECT 1 FROM reviewer_expertise x WHERE x.reviewer_id=r.reviewer_id)',
      'SELECT COUNT(*) FROM conference c WHERE NOT EXISTS (SELECT 1 FROM conference_host h WHERE h.conference_id=c.conference_id) OR NOT EXISTS (SELECT 1 FROM track t WHERE t.conference_id=c.conference_id) OR NOT EXISTS (SELECT 1 FROM conference_reviewer r WHERE r.conference_id=c.conference_id)',
      'SELECT COUNT(*) FROM paper p WHERE NOT EXISTS (SELECT 1 FROM paper_keyword k WHERE k.paper_id=p.paper_id) OR NOT EXISTS (SELECT 1 FROM paper_version v WHERE v.paper_id=p.paper_id) OR (SELECT COUNT(*) FROM paper_author a WHERE a.paper_id=p.paper_id AND a.is_corresponding)<>1',
      'SELECT COUNT(*) FROM review r JOIN paper_author a ON a.paper_id=r.paper_id AND a.author_id=r.reviewer_id',
      "SELECT COUNT(*) FROM paper p JOIN track t ON t.track_id=p.track_id JOIN conference_session s ON s.session_id=p.session_id WHERE p.status<>'accepted' OR t.conference_id<>s.conference_id",
    ]
    with engine.connect() as conn:
        for sql in checks:
            assert conn.scalar(text(sql))==0

def test_api_schema_and_supporting_reads():
    for path in ('/','/docs','/openapi.json','/reference','/schedule'):
        assert client.get(path).status_code==200
    assert client.get('/health').json()['database']=='postgresql'
    assert len(client.get('/reference').json()['conference'])==3
    assert len(client.get('/schedule').json())==3
    for route in ('users','papers','reviews','sessions'):
        assert client.get('/'+route).status_code==200
        assert client.get('/'+route+'?limit=0').status_code==422
        assert client.get('/'+route+'/99999').status_code==404
