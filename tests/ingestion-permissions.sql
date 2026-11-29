-- Run after directory.sql in a disposable database.
\set ON_ERROR_STOP on
INSERT INTO directory_private.ingestion_accounts VALUES ('00000000-0000-0000-0000-000000000003');
UPDATE member SET directory_visible=false WHERE unique_id=1;
\ir ../supabase_scripts/01_schema.sql
\ir ../supabase_scripts/02_permissions.sql
SET ROLE authenticated;
SELECT set_config('request.jwt.claims','{"app_metadata":{"provider":"email"}}',false);
SELECT set_config('request.jwt.claim.sub','00000000-0000-0000-0000-000000000003',false);
DO $$ BEGIN
 IF (SELECT count(*) FROM member) <> 2 THEN RAISE EXCEPTION 'Ingestion cannot read hidden members'; END IF;
END $$;
INSERT INTO semester VALUES ('Fall 2027',2027,'fall','2027-08-20','2027-12-20');
INSERT INTO course(course_code,course_name,semester_id) VALUES ('TEST 101','Ingested course','Fall 2027');
INSERT INTO section(course_id,section_name,type,location,instructor)
SELECT course_id,'A','Lecture','Room','Professor' FROM course WHERE course_code='TEST 101';
INSERT INTO member(first_name,last_name,email) VALUES ('Test','Ingestion','ingested@example.com');
INSERT INTO enrollment(member_id,section_id)
SELECT m.unique_id,s.section_id FROM member m CROSS JOIN section s WHERE m.email='ingested@example.com' AND s.section_name='A';
UPDATE course SET course_name='Updated course' WHERE course_code='TEST 101';
SELECT set_config('request.jwt.claim.sub','00000000-0000-0000-0000-000000000002',false);
DO $$ DECLARE affected integer; BEGIN
 BEGIN INSERT INTO course(course_code,course_name,semester_id) VALUES('BAD 1','Unauthorized','Fall 2027'); RAISE EXCEPTION 'Ordinary user wrote course'; EXCEPTION WHEN insufficient_privilege THEN NULL; END;
 UPDATE course SET course_name='Unauthorized update' WHERE course_code='TEST 101';
 GET DIAGNOSTICS affected=ROW_COUNT;
 IF affected <> 0 THEN RAISE EXCEPTION 'Ordinary user updated course'; END IF;
 BEGIN INSERT INTO directory_private.ingestion_accounts VALUES(auth.uid()); RAISE EXCEPTION 'Self authorization allowed'; EXCEPTION WHEN insufficient_privilege THEN NULL; END;
 IF EXISTS(SELECT 1 FROM member WHERE unique_id=1) THEN RAISE EXCEPTION 'Hidden member exposed'; END IF;
END $$;
RESET ROLE;
