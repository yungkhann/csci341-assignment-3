INSERT INTO app_user(user_id,given_name,surname,email,affiliation,country,phone_number) VALUES
(1,'Arman','Armanov','arman.armanov@example.com','Nazarbayev University','Kazakhstan','+77010000001'),
(2,'Amina','Aminova','amina.aminova@example.com','Nazarbayev University','Kazakhstan','+77010000002'),
(3,'Dana','Serik','dana.serik@example.com','Astana IT University','Kazakhstan','+77010000003'),
(4,'Ilyas','Omar','ilyas.omar@example.com','Al-Farabi University','Kazakhstan','+77010000004'),
(5,'Sara','Kim','sara.kim@example.com','KAIST','South Korea','+82010000005'),
(6,'Timur','Lee','timur.lee@example.com','Nazarbayev University','Kazakhstan','+77010000006'),
(7,'Mira','Chen','mira.chen@example.com','NUS','Singapore','+65010000007'),
(8,'Oleg','Petrov','oleg.petrov@example.com','Charles University','Czechia','+42010000008'),
(9,'Lina','Park','lina.park@example.com','KAIST','South Korea','+82010000009'),
(10,'Noah','Smith','noah.smith@example.com','Edinburgh University','UK','+44010000010'),
(11,'Aida','Sultan','aida.sultan@example.com','Astana IT University','Kazakhstan','+77010000011'),
(12,'Erik','Jones','erik.jones@example.com','Edinburgh University','UK','+44010000012');
INSERT INTO author VALUES (1,NULL),(2,'0000-0002-0000-0002'),(3,NULL),(4,NULL),(5,NULL),(6,NULL);
INSERT INTO author_research_area VALUES
(1,'Databases'),(1,'Machine Learning'),(2,'Databases'),(3,'Artificial Intelligence'),
(4,'Networks'),(5,'Databases'),(6,'Systems');
INSERT INTO reviewer VALUES (5,5),(6,3),(7,8),(8,4),(9,2),(10,6),(11,1),(12,0);
INSERT INTO reviewer_expertise VALUES
(5,'Databases'),(5,'Machine Learning'),(6,'Databases'),(7,'Databases'),(7,'Systems'),
(8,'Networks'),(9,'Databases'),(10,'Artificial Intelligence'),(11,'Systems'),(12,'Databases');
INSERT INTO conference VALUES
(1,'Central Asian Database Conference','CADC26','Research on data management','Astana','Kazakhstan','2026-12-10','2026-12-12','2026-10-01','2026-11-20'),
(2,'Applied Computing Symposium','ACS26','Applied computing research','Almaty','Kazakhstan','2026-12-15','2026-12-16','2026-10-05','2026-11-22'),
(3,'Future Data Forum','FDF27','Upcoming edition with no papers','Astana','Kazakhstan','2027-03-10','2027-03-11','2027-01-15','2027-02-15');
INSERT INTO conference_host VALUES
(1,'Nazarbayev University'),(1,'Astana IT University'),(2,'Al-Farabi University'),(3,'Nazarbayev University');
INSERT INTO conference_reviewer VALUES
(1,5),(1,6),(1,7),(1,8),(1,9),(1,10),(1,11),(1,12),
(2,5),(2,6),(2,7),(2,8),(2,11),(3,7),(3,12);
INSERT INTO track VALUES
(1,1,'Data Management','Relational and distributed data','Databases',7),
(2,1,'Intelligent Data','Learning over data','Artificial Intelligence',5),
(3,2,'Computing Systems','Systems and networks','Systems',6),
(4,2,'Emerging Topics','Empty track in a populated conference','Systems',11),
(5,3,'Future Databases','Track in a conference without papers','Databases',7);
INSERT INTO conference_session VALUES
(1,1,'Database Systems','2026-12-10','09:00','10:30','A101',7),
(2,1,'Learning and Data','2026-12-11','11:00','12:30','A102',5),
(3,2,'Scalable Systems','2026-12-15','09:00','10:30','B201',6),
(4,1,'Empty Astana Session','2026-12-12','14:00','15:00','A103',8),
(5,2,'Empty Almaty Session','2026-12-16','14:00','15:00','B202',7),
(6,3,'Future Session','2027-03-10','10:00','11:00','C301',7);
INSERT INTO paper VALUES
(1,1,'Learning Query Plans','Machine Learning improves query planning.','2026-09-20','accepted',1),
(2,1,'Reliable Transactions','An analysis of transaction isolation.','2026-09-21','accepted',NULL),
(3,2,'Fair Data Models','We investigate machine learning fairness.','2026-09-22','under review',NULL),
(4,1,'Compact Indexes','Compression for relational indexes.','2026-09-23','rejected',NULL),
(5,2,'Withdrawn Learning Study','A withdrawn MACHINE LEARNING study.','2026-09-24','withdrawn',NULL),
(6,3,'Network Telemetry','Efficient network monitoring.','2026-09-25','submitted',NULL),
(7,3,'Distributed Checkpoints','Fault tolerance in computing systems.','2026-09-26','accepted',3),
(8,3,'Cache Coordination','A coordination protocol for caches.','2026-09-27','rejected',NULL),
(9,1,'Withdrawn Data Catalog','A withdrawn data discovery paper.','2026-09-28','withdrawn',NULL),
(10,1,'Graph Storage','Graph layouts for persistent storage.','2026-09-29','under review',NULL),
(11,2,'Adaptive Classification','Classification with Machine Learning.','2026-09-30','submitted',NULL),
(12,2,'Interpretable Predictions','Transparent predictive models.','2026-09-30','accepted',2);
INSERT INTO paper_author VALUES
(1,1,1,TRUE),(1,5,2,FALSE),(2,2,1,TRUE),(2,1,2,FALSE),
(3,3,1,TRUE),(4,4,1,TRUE),(5,2,1,TRUE),(6,5,1,TRUE),
(7,6,1,TRUE),(8,1,1,TRUE),(8,6,2,FALSE),(9,2,1,TRUE),(9,3,2,FALSE),
(10,3,1,TRUE),(10,4,2,FALSE),(11,4,1,TRUE),(12,5,1,TRUE),(12,6,2,FALSE);
INSERT INTO paper_keyword VALUES
(1,'query optimization'),(1,'machine learning'),(2,'transactions'),(3,'fairness'),
(4,'indexing'),(5,'learning'),(6,'networks'),(7,'distributed systems'),(8,'caching'),
(9,'catalogs'),(10,'graphs'),(11,'classification'),(12,'explainability');
INSERT INTO paper_version(paper_id,version_no,file_location,uploaded_at,change_note)
SELECT paper_id,1,'papers/' || paper_id || '/v1.pdf',
       submission_date::timestamp AT TIME ZONE 'Asia/Almaty','Initial submission'
FROM paper;
INSERT INTO paper_version VALUES
(1,3,'papers/1/v3.pdf','2026-09-29 12:00:00+05','Revised experiments, gap allowed'),
(2,2,'papers/2/v2.pdf','2026-09-30 13:30:00+05','Clarified proofs');
INSERT INTO review VALUES
(1,2,5,5,'accept','Clear transaction analysis.',NULL,'2026-11-01'),
(2,3,5,3,'reject','Discuss fairness limitations.',NULL,'2026-11-02'),
(3,4,5,2,'reject','Limited evaluation.',NULL,'2026-11-03'),
(4,8,5,2,'reject','Compare stronger baselines.',NULL,'2026-11-04'),
(5,1,6,5,'accept','Strong planning results.',NULL,'2026-11-01'),
(6,2,6,4,'accept','Sound methodology.',NULL,'2026-11-02'),
(7,9,6,3,'reject','Clarify catalog maintenance.','Review completed before withdrawal.','2026-11-03'),
(8,1,7,4,'accept','Useful optimization.',NULL,'2026-11-02'),
(9,4,7,2,'reject','Insufficient evidence.',NULL,'2026-11-03'),
(10,10,7,4,'accept','Promising graph layout.',NULL,'2026-11-04'),
(11,3,8,3,'reject','More datasets needed.',NULL,'2026-11-03'),
(12,7,8,5,'accept','Robust checkpointing.',NULL,'2026-11-04'),
(13,5,9,2,'reject','Evaluation needs revision.','Review completed before withdrawal.','2026-11-03'),
(14,12,10,4,'accept','Clear explanations.',NULL,'2026-11-04'),
(15,8,11,1,'reject','Protocol is underspecified.',NULL,'2026-11-05');
SELECT setval(pg_get_serial_sequence('app_user','user_id'),(SELECT MAX(user_id) FROM app_user));
SELECT setval(pg_get_serial_sequence('conference','conference_id'),(SELECT MAX(conference_id) FROM conference));
SELECT setval(pg_get_serial_sequence('track','track_id'),(SELECT MAX(track_id) FROM track));
SELECT setval(pg_get_serial_sequence('conference_session','session_id'),(SELECT MAX(session_id) FROM conference_session));
SELECT setval(pg_get_serial_sequence('paper','paper_id'),(SELECT MAX(paper_id) FROM paper));
SELECT setval(pg_get_serial_sequence('review','review_id'),(SELECT MAX(review_id) FROM review));
