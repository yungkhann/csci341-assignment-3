import argparse
import json
from pathlib import Path
import httpx


def run(base_url, output):
    client = httpx.Client(base_url=base_url, timeout=30)
    events = []
    def call(method, path, body=None, expected=200):
        response = client.request(method,path,json=body) if body is not None else client.request(method,path)
        event = {'method':method,'path':path,'request':body,'status':response.status_code,'response':response.json()}
        events.append(event)
        print(f'{method} {path} -> {response.status_code}')
        if response.status_code != expected:
            raise RuntimeError(json.dumps(event,indent=2))
        return event['response']
    def writable(data, *keys):
        return {k:v for k,v in data.items() if k not in keys}
    created = []
    try:
        call('GET','/health')
        call('GET','/reference')
        user = dict(given_name='Demo',surname='Presenter',email='demo.presenter@example.com',
                    affiliation='Nazarbayev University',country='Kazakhstan',phone_number='+77001234567',
                    author={'orcid':None,'research_areas':['Databases']},
                    reviewer={'years_experience':3,'expertise':['Databases']})
        result = call('POST','/users',user,201)
        uid = result['user_id']
        created.append(('users',uid))
        call('GET',f'/users/{uid}')
        user['phone_number']='+77773414141'
        call('PUT',f'/users/{uid}',user)
        session = dict(conference_id=1,title='Demonstration Session',session_date='2026-12-10',
                       start_time='15:00:00',end_time='16:00:00',room_label='Demo room',chair_id=7)
        sid = call('POST','/sessions',session,201)['session_id']
        created.append(('sessions',sid))
        call('GET',f'/sessions/{sid}')
        session['room_label']='Updated demo room'
        call('PUT',f'/sessions/{sid}',session)
        paper = dict(track_id=1,title='Demonstration Paper',abstract='A machine learning demo.',
                     submission_date='2026-09-30',status='accepted',session_id=sid,
                     authors=[dict(author_id=uid,author_position=1,is_corresponding=True)],
                     keywords=['Databases','machine learning'],
                     versions=[dict(version_no=1,file_location='papers/demo/v1.pdf',
                                    uploaded_at='2026-09-30T12:00:00+05:00',change_note=None)])
        pid = call('POST','/papers',paper,201)['paper_id']
        created.append(('papers',pid))
        call('GET',f'/papers/{pid}')
        paper['title']='Revised Demonstration Paper'
        paper['versions'].append(dict(version_no=3,file_location='papers/demo/v3.pdf',uploaded_at='2026-11-20T12:00:00+05:00',change_note='Updated evaluation'))
        call('PUT',f'/papers/{pid}',paper)
        review = dict(paper_id=pid,reviewer_id=8,overall_score=4,recommendation='accept',
                      comments_for_authors='Useful demonstration.',confidential_comments=None,review_submission_date='2026-11-20')
        rid = call('POST','/reviews',review,201)['review_id']
        created.append(('reviews',rid))
        call('GET',f'/reviews/{rid}')
        review['overall_score']=5
        call('PUT',f'/reviews/{rid}',review)
        call('POST','/reviews',{**review,'reviewer_id':uid},422)
        call('PUT',f'/papers/{pid}',{**paper,'status':'rejected'},422)
        call('PUT',f'/papers/{pid}',{**paper,'track_id':3},422)
        call('PUT',f'/sessions/{sid}',{**session,'conference_id':2,'session_date':'2026-12-15'},422)
        call('POST','/reviews',review,409)
        seed_paper = writable(call('GET','/papers/1'),'paper_id','current_version_no')
        seed_paper['authors'].append(dict(author_id=6,author_position=3,is_corresponding=False))
        call('PUT','/papers/1',seed_paper,422)
        call('GET','/schedule')
        for route,identity in reversed(created):
            call('DELETE',f'/{route}/{identity}')
            call('GET',f'/{route}/{identity}',expected=404)
        created.clear()
    finally:
        for route,identity in reversed(created):
            client.delete(f'/{route}/{identity}')
        client.close()
        Path(output).write_text(json.dumps(events,indent=2))
    print(f'Saved {len(events)} actual HTTP exchanges to {output}.')

if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('--url',default='http://127.0.0.1:8000')
    parser.add_argument('--output',default='evidence/api-demo.json')
    args=parser.parse_args()
    run(args.url,args.output)
