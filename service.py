from sqlalchemy import text

class Invalid(ValueError):
    pass

class Missing(LookupError):
    pass

KEYS = {'app_user':'user_id', 'paper':'paper_id', 'review':'review_id',
        'conference_session':'session_id'}

def rows(conn, sql, params=None):
    return [dict(x) for x in conn.execute(text(sql), params or {}).mappings()]

def require(conn, table, identity):
    key = KEYS[table]
    result = rows(conn, f'SELECT * FROM {table} WHERE {key}=:id', {'id': identity})
    if not result:
        raise Missing(f'{table} {identity} does not exist.')
    return result[0]

def store(conn, table, values, identity=None):
    key = KEYS[table]
    columns = ','.join(values)
    if identity is None:
        sql = f"INSERT INTO {table} ({columns}) VALUES ({','.join(':'+x for x in values)}) RETURNING {key}"
        return conn.scalar(text(sql), values)
    require(conn, table, identity)
    sql = f"UPDATE {table} SET {','.join(x+'=:'+x for x in values)} WHERE {key}=:identity"
    conn.execute(text(sql), {**values, 'identity': identity})
    return identity

def unique(values, label):
    if len(values) != len(set(values)):
        raise Invalid(f'{label} must be unique.')

def user_detail(conn, identity):
    result = require(conn, 'app_user', identity)
    author = rows(conn, 'SELECT orcid FROM author WHERE author_id=:id', {'id':identity})
    reviewer = rows(conn, 'SELECT years_experience FROM reviewer WHERE reviewer_id=:id', {'id':identity})
    result['author'] = author[0] if author else None
    if author:
        result['author']['research_areas'] = [x['area_label'] for x in rows(conn,
            'SELECT area_label FROM author_research_area WHERE author_id=:id ORDER BY area_label', {'id':identity})]
    result['reviewer'] = reviewer[0] if reviewer else None
    if reviewer:
        result['reviewer']['expertise'] = [x['area_label'] for x in rows(conn,
            'SELECT area_label FROM reviewer_expertise WHERE reviewer_id=:id ORDER BY area_label', {'id':identity})]
    return result

def save_user(conn, body, identity=None):
    if body.author is None and body.reviewer is None:
        raise Invalid('Every user must have an author or reviewer role, or both.')
    if body.author:
        unique(body.author.research_areas, 'Research-area labels')
    if body.reviewer:
        unique(body.reviewer.expertise, 'Expertise labels')
    values = body.model_dump(exclude={'author','reviewer'})
    identity = store(conn, 'app_user', values, identity)
    params = {'id':identity}
    if body.author:
        conn.execute(text('INSERT INTO author(author_id,orcid) VALUES (:id,:orcid) '
                          'ON CONFLICT (author_id) DO UPDATE SET orcid=EXCLUDED.orcid'),
                     {**params, 'orcid':body.author.orcid})
        conn.execute(text('DELETE FROM author_research_area WHERE author_id=:id'), params)
        for area in body.author.research_areas:
            conn.execute(text('INSERT INTO author_research_area VALUES (:id,:area)'), {**params,'area':area})
    else:
        conn.execute(text('DELETE FROM author WHERE author_id=:id'), params)
    if body.reviewer:
        conn.execute(text('INSERT INTO reviewer VALUES (:id,:years) ON CONFLICT (reviewer_id) '
                          'DO UPDATE SET years_experience=EXCLUDED.years_experience'),
                     {**params,'years':body.reviewer.years_experience})
        conn.execute(text('DELETE FROM reviewer_expertise WHERE reviewer_id=:id'), params)
        for area in body.reviewer.expertise:
            conn.execute(text('INSERT INTO reviewer_expertise VALUES (:id,:area)'), {**params,'area':area})
    else:
        conn.execute(text('DELETE FROM reviewer WHERE reviewer_id=:id'), params)
    return user_detail(conn, identity)

def paper_detail(conn, identity):
    result = require(conn, 'paper', identity)
    result['authors'] = rows(conn, 'SELECT author_id,author_position,is_corresponding FROM paper_author '
                           'WHERE paper_id=:id ORDER BY author_position', {'id':identity})
    result['keywords'] = [x['keyword'] for x in rows(conn, 'SELECT keyword FROM paper_keyword '
                         'WHERE paper_id=:id ORDER BY keyword', {'id':identity})]
    result['versions'] = rows(conn, 'SELECT version_no,file_location,uploaded_at,change_note FROM paper_version '
                            'WHERE paper_id=:id ORDER BY version_no DESC', {'id':identity})
    result['current_version_no'] = result['versions'][0]['version_no'] if result['versions'] else None
    return result

def validate_assignment(conn, status, track_id, session_id):
    if session_id is None:
        return
    if status != 'accepted':
        raise Invalid('A paper assigned to a session must be accepted.')
    valid = conn.scalar(text('SELECT EXISTS (SELECT 1 FROM track t JOIN conference_session s '
                             'ON s.conference_id=t.conference_id WHERE t.track_id=:track AND s.session_id=:session)'),
                        {'track':track_id,'session':session_id})
    if not valid:
        raise Invalid('The paper track and session must belong to the same conference.')

def save_paper(conn, body, identity=None):
    authors = [a.author_id for a in body.authors]
    unique(authors, 'Paper authors')
    unique([a.author_position for a in body.authors], 'Author positions')
    unique(body.keywords, 'Paper keywords')
    unique([v.version_no for v in body.versions], 'Version numbers')
    if sum(a.is_corresponding for a in body.authors) != 1:
        raise Invalid('Exactly one author must be the corresponding author.')
    if identity is not None:
        require(conn, 'paper', identity)
        if conn.scalar(text('SELECT EXISTS (SELECT 1 FROM review WHERE paper_id=:id '
                            'AND reviewer_id=ANY(:authors))'), {'id':identity,'authors':authors}):
            raise Invalid('Changing authors would create a self-review.')
    validate_assignment(conn, body.status, body.track_id, body.session_id)
    values = body.model_dump(exclude={'authors','keywords','versions'})
    identity = store(conn, 'paper', values, identity)
    params = {'id':identity}
    for table in ('paper_author','paper_keyword','paper_version'):
        conn.execute(text(f'DELETE FROM {table} WHERE paper_id=:id'), params)
    for author in body.authors:
        conn.execute(text('INSERT INTO paper_author VALUES (:id,:author_id,:author_position,:is_corresponding)'),
                     {**params,**author.model_dump()})
    for keyword in body.keywords:
        conn.execute(text('INSERT INTO paper_keyword VALUES (:id,:keyword)'), {**params,'keyword':keyword})
    for version in body.versions:
        conn.execute(text('INSERT INTO paper_version VALUES (:id,:version_no,:file_location,:uploaded_at,:change_note)'),
                     {**params,**version.model_dump()})
    return paper_detail(conn, identity)

def save_review(conn, body, identity=None):
    if conn.scalar(text('SELECT EXISTS (SELECT 1 FROM paper_author WHERE paper_id=:paper '
                        'AND author_id=:reviewer)'), {'paper':body.paper_id,'reviewer':body.reviewer_id}):
        raise Invalid('Self-review rejected: the reviewer is an author of this paper.')
    identity = store(conn, 'review', body.model_dump(), identity)
    return require(conn, 'review', identity)

def save_session(conn, body, identity=None):
    if body.end_time <= body.start_time:
        raise Invalid('Session end time must be later than start time.')
    dates = rows(conn, 'SELECT start_date,end_date FROM conference WHERE conference_id=:id', {'id':body.conference_id})
    if not dates:
        raise Invalid('Conference does not exist.')
    if not dates[0]['start_date'] <= body.session_date <= dates[0]['end_date']:
        raise Invalid('Session date must be within conference dates.')
    if identity is not None:
        require(conn, 'conference_session', identity)
        if conn.scalar(text("SELECT EXISTS (SELECT 1 FROM paper p JOIN track t ON t.track_id=p.track_id "
                            "WHERE p.session_id=:id AND (p.status<>'accepted' OR t.conference_id<>:conference))"),
                       {'id':identity,'conference':body.conference_id}):
            raise Invalid('Session conference change would invalidate assigned papers.')
    identity = store(conn, 'conference_session', body.model_dump(), identity)
    return require(conn, 'conference_session', identity)

def delete(conn, table, identity):
    require(conn, table, identity)
    conn.execute(text(f'DELETE FROM {table} WHERE {KEYS[table]}=:id'), {'id':identity})
    return {'deleted_id':identity}
