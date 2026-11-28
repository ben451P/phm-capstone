-- Run after directory.sql and feedback.sql in a disposable database.
\set ON_ERROR_STOP on
UPDATE section SET instructor='Professor A' WHERE section_id=1;
INSERT INTO section(course_id,section_name,type,location,instructor) VALUES
 (1,'AL2','Lecture','Hall','Professor A'),(1,'AL3','Lecture','Hall','Professor B');
-- Simulate a review created before section attribution existed.
INSERT INTO directory_private.feedback(author_id,course_id,rating,body)
VALUES('00000000-0000-0000-0000-000000000003',1,1,'A legacy review without a known section.');
\ir ../supabase_scripts/01_schema.sql
\ir ../supabase_scripts/02_permissions.sql
DO $$ BEGIN
 IF (SELECT count(*) FROM feedback_list(1) WHERE section_id IS NULL) <> 1 THEN RAISE EXCEPTION 'Legacy review lost'; END IF;
 IF EXISTS(SELECT 1 FROM feedback_stats(1) WHERE review_count <> 0) THEN RAISE EXCEPTION 'Legacy review attributed to instructor'; END IF;
END $$;
SET ROLE authenticated;
SELECT set_config('request.jwt.claim.sub','00000000-0000-0000-0000-000000000003',false);
SELECT set_config('request.jwt.claims','{"app_metadata":{"provider":"google"}}',false);
SELECT feedback_save(1,5,'First section was a useful learning experience.');
SELECT feedback_save(2,3,'Second section had different teaching support.');
DO $$ BEGIN
 IF (SELECT count(*) FROM feedback_list(1)) <> 2 THEN RAISE EXCEPTION 'Section uniqueness or legacy conversion failed'; END IF;
 IF (SELECT average_rating FROM feedback_stats(1) WHERE instructor='Professor A') <> 4 THEN RAISE EXCEPTION 'Instructor aggregation failed'; END IF;
 BEGIN PERFORM feedback_save(999999,4,'This section does not exist in the catalog.'); RAISE EXCEPTION SQLSTATE 'ZX001' USING MESSAGE='Invalid section accepted'; EXCEPTION WHEN SQLSTATE 'P0001' THEN NULL; END;
 BEGIN PERFORM * FROM directory_private.feedback; RAISE EXCEPTION 'Private storage exposed'; EXCEPTION WHEN insufficient_privilege THEN NULL; END;
END $$;
RESET ROLE;
-- Multiple reviews by the same author in different sections must survive reruns.
\ir ../supabase_scripts/01_schema.sql
\ir ../supabase_scripts/02_permissions.sql
DO $$ BEGIN
 IF (SELECT count(*) FROM feedback_list(1)) <> 2 THEN RAISE EXCEPTION 'Rerun lost section reviews'; END IF;
END $$;
INSERT INTO auth.users(id) SELECT md5('reviewer-' || n)::uuid FROM generate_series(1,25) n;
INSERT INTO directory_private.feedback(author_id,course_id,section_id,rating,body)
SELECT md5('reviewer-' || n)::uuid,1,3,2,'A review to verify full database aggregation.' FROM generate_series(1,25) n;
SET ROLE anon;
DO $$ BEGIN
 IF (SELECT count(*) FROM feedback_list(1)) <> 20 OR (SELECT count(*) FROM feedback_list(1,20)) <> 7 THEN RAISE EXCEPTION 'Pagination failed'; END IF;
 IF (SELECT review_count FROM feedback_stats(1) WHERE instructor='Professor B') <> 25 THEN RAISE EXCEPTION 'Stats only include one page'; END IF;
END $$;
RESET ROLE;
