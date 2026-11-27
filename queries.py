QUERIES = {
'3.1': """UPDATE app_user SET phone_number = :phone
WHERE email = :email RETURNING user_id, email, phone_number""",
'3.2': """UPDATE conference
SET review_deadline = review_deadline + CASE WHEN city = :city THEN 7 ELSE 3 END
RETURNING conference_id, city, review_deadline""",
'4.1': """DELETE FROM paper p
WHERE p.status = :status AND EXISTS (
 SELECT 1 FROM paper_author pa JOIN app_user u ON u.user_id = pa.author_id
 WHERE pa.paper_id = p.paper_id AND pa.is_corresponding AND u.email = :email
) RETURNING p.paper_id, p.title""",
'4.2': """DELETE FROM conference_session s USING conference c
WHERE s.conference_id = c.conference_id AND c.city = :city
AND NOT EXISTS (SELECT 1 FROM paper p WHERE p.session_id = s.session_id)
RETURNING s.session_id, s.title""",
'5.1': """SELECT p.paper_id, p.title,
 u.given_name || ' ' || u.surname AS corresponding_author_full_name,
 u.email, t.name AS track_name, c.conference_id, c.acronym
FROM paper p JOIN paper_author pa ON pa.paper_id = p.paper_id AND pa.is_corresponding
JOIN app_user u ON u.user_id = pa.author_id
JOIN track t ON t.track_id = p.track_id
JOIN conference c ON c.conference_id = t.conference_id
WHERE p.status = :status ORDER BY p.paper_id""",
'5.2': """SELECT paper_id, title FROM paper
WHERE abstract ILIKE :phrase ORDER BY paper_id""",
'5.3': """SELECT version_no, file_location, uploaded_at FROM paper_version
WHERE paper_id = :paper_id ORDER BY version_no DESC""",
'5.4': """SELECT r.reviewer_id, u.given_name || ' ' || u.surname AS full_name, u.email
FROM reviewer r JOIN app_user u ON u.user_id = r.reviewer_id
JOIN conference_reviewer cr ON cr.reviewer_id = r.reviewer_id
WHERE cr.conference_id = :conference_id AND r.years_experience >= :years
AND EXISTS (SELECT 1 FROM reviewer_expertise e
            WHERE e.reviewer_id = r.reviewer_id AND e.area_label = :expertise)
ORDER BY r.reviewer_id""",
'6.1': """SELECT t.track_id, t.name, t.conference_id,
 COUNT(DISTINCT p.paper_id) AS paper_count, COUNT(DISTINCT pa.author_id) AS author_count
FROM track t LEFT JOIN paper p ON p.track_id = t.track_id
LEFT JOIN paper_author pa ON pa.paper_id = p.paper_id
GROUP BY t.track_id, t.name, t.conference_id ORDER BY t.track_id""",
'6.2': """SELECT r.reviewer_id, u.given_name || ' ' || u.surname AS full_name,
 COUNT(v.review_id) AS review_count, AVG(v.overall_score) AS average_overall_score
FROM reviewer r JOIN app_user u ON u.user_id = r.reviewer_id
LEFT JOIN review v ON v.reviewer_id = r.reviewer_id
GROUP BY r.reviewer_id, u.given_name, u.surname ORDER BY r.reviewer_id""",
'6.3': """SELECT c.conference_id, c.acronym,
 COUNT(DISTINCT p.paper_id) AS paper_count,
 COUNT(DISTINCT CASE WHEN p.status = 'accepted' THEN p.paper_id END) AS accepted_count,
 AVG(r.overall_score) AS average_overall_score
FROM conference c LEFT JOIN track t ON t.conference_id = c.conference_id
LEFT JOIN paper p ON p.track_id = t.track_id
LEFT JOIN review r ON r.paper_id = p.paper_id
GROUP BY c.conference_id, c.acronym ORDER BY c.conference_id""",
'6.4': """WITH reviewer_counts AS (
 SELECT r.reviewer_id, COUNT(v.review_id) AS review_count
 FROM reviewer r LEFT JOIN review v ON v.reviewer_id = r.reviewer_id
 GROUP BY r.reviewer_id
)
SELECT rc.reviewer_id, u.given_name || ' ' || u.surname AS full_name,
 rc.review_count, (SELECT AVG(review_count) FROM reviewer_counts) AS overall_average
FROM reviewer_counts rc JOIN app_user u ON u.user_id = rc.reviewer_id
WHERE rc.review_count > (SELECT AVG(review_count) FROM reviewer_counts)
ORDER BY rc.reviewer_id""",
'7': """SELECT c.conference_id, c.acronym,
 COUNT(CASE WHEN p.status = 'accepted' THEN 1 END) AS accepted_count,
 COUNT(CASE WHEN p.status = 'rejected' THEN 1 END) AS rejected_count,
 ROUND(100.0 * COUNT(CASE WHEN p.status = 'accepted' THEN 1 END) /
       NULLIF(COUNT(CASE WHEN p.status IN ('accepted','rejected') THEN 1 END),0),2)
       AS acceptance_rate
FROM conference c LEFT JOIN track t ON t.conference_id = c.conference_id
LEFT JOIN paper p ON p.track_id = t.track_id
GROUP BY c.conference_id, c.acronym ORDER BY c.conference_id""",
'8': """SELECT * FROM accepted_paper_schedule
ORDER BY conference_id, session_date, start_time, session_id, paper_id"""
}
PARAMS = {
'3.1': {'phone': '+77773414141', 'email': 'arman.armanov@example.com'},
'3.2': {'city': 'Astana'},
'4.1': {'status': 'withdrawn', 'email': 'amina.aminova@example.com'},
'4.2': {'city': 'Astana'},
'5.1': {'status': 'accepted'}, '5.2': {'phrase': '%machine learning%'},
'5.3': {'paper_id': 1},
'5.4': {'conference_id': 1, 'years': 3, 'expertise': 'Databases'}
}
