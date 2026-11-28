-- Empty disposable local PostgreSQL database only, never production.
\set ON_ERROR_STOP on
DO $$ BEGIN
 IF NOT EXISTS(SELECT 1 FROM pg_roles WHERE rolname='anon') THEN CREATE ROLE anon; END IF;
 IF NOT EXISTS(SELECT 1 FROM pg_roles WHERE rolname='authenticated') THEN CREATE ROLE authenticated; END IF;
END $$;
CREATE SCHEMA auth;
CREATE TABLE auth.users(id uuid PRIMARY KEY,email text,email_confirmed_at timestamptz);
CREATE FUNCTION auth.uid() RETURNS uuid LANGUAGE sql STABLE AS $$ SELECT nullif(current_setting('request.jwt.claim.sub',true),'')::uuid $$;
CREATE FUNCTION auth.jwt() RETURNS jsonb LANGUAGE sql STABLE AS $$ SELECT coalesce(nullif(current_setting('request.jwt.claims',true),''),'{}')::jsonb $$;
GRANT USAGE ON SCHEMA auth TO anon,authenticated;
\ir ../supabase_scripts/01_schema.sql
INSERT INTO auth.users VALUES ('00000000-0000-0000-0000-000000000001','one@example.com',now()),('00000000-0000-0000-0000-000000000002','two@example.com',now()),('00000000-0000-0000-0000-000000000003','outside@example.com',now());
INSERT INTO member(first_name,last_name,email) VALUES ('One','Member','one@example.com'),('Two','Member','two@example.com');
INSERT INTO semester VALUES ('Fall 2026',2026,'fall','2026-08-20','2026-12-20');
INSERT INTO course(course_code,course_name,semester_id) VALUES ('CS 124','Computer Science','Fall 2026');
INSERT INTO section(course_id,section_name,type,location) VALUES(1,'AL1','Lecture','Hall');
INSERT INTO enrollment(member_id,section_id) VALUES(1,1),(2,1);
-- Simulate old permissive write policies and column grants from previous deployments.
GRANT ALL ON member TO anon,authenticated;
GRANT UPDATE(directory_visible) ON member TO authenticated;
ALTER TABLE member ENABLE ROW LEVEL SECURITY;
CREATE POLICY old_everything ON member FOR ALL TO authenticated USING(true) WITH CHECK(true);
CREATE POLICY old_restrictive ON member AS RESTRICTIVE FOR SELECT TO anon USING(false);
\ir ../supabase_scripts/02_permissions.sql
CREATE TEMP TABLE policy_ids AS SELECT oid FROM pg_policy WHERE polrelid='public.member'::regclass;
\ir ../supabase_scripts/01_schema.sql
\ir ../supabase_scripts/02_permissions.sql
DO $$ BEGIN
 IF (SELECT count(*) FROM member) <> 2 THEN RAISE EXCEPTION 'Rerun lost records'; END IF;
 IF NOT EXISTS(SELECT 1 FROM policy_ids p JOIN pg_policy q ON q.oid=p.oid) THEN RAISE EXCEPTION 'Correct policy was unnecessarily replaced'; END IF;
END $$;
SET ROLE anon;
DO $$ BEGIN
 IF (SELECT count(*) FROM member WHERE first_name='One') <> 1 THEN RAISE EXCEPTION 'Public direct lookup failed'; END IF;
 IF (SELECT count(*) FROM directory_members(1)) <> 2 THEN RAISE EXCEPTION 'Public roster failed'; END IF;
 BEGIN PERFORM directory_set_visibility(false); RAISE EXCEPTION 'Anonymous write allowed'; EXCEPTION WHEN insufficient_privilege THEN NULL; END;
END $$;
RESET ROLE;
SET ROLE authenticated;
SELECT set_config('request.jwt.claim.sub','00000000-0000-0000-0000-000000000001',false);
SELECT set_config('request.jwt.claims','{"app_metadata":{"provider":"email"}}',false);
DO $$ BEGIN
 BEGIN PERFORM directory_set_visibility(false); RAISE EXCEPTION SQLSTATE 'ZX001' USING MESSAGE='Non-Google write allowed'; EXCEPTION WHEN SQLSTATE 'P0001' THEN NULL; END;
END $$;
SELECT set_config('request.jwt.claims','{"app_metadata":{"provider":"google"}}',false);
SELECT directory_set_visibility(false);
DO $$ BEGIN
 IF (SELECT visible FROM directory_profile()) THEN RAISE EXCEPTION 'Own profile did not reflect opt-out'; END IF;
 BEGIN UPDATE member SET directory_visible=true; RAISE EXCEPTION 'Direct update allowed'; EXCEPTION WHEN insufficient_privilege THEN NULL; END;
END $$;
RESET ROLE;
\ir ../supabase_scripts/01_schema.sql
\ir ../supabase_scripts/02_permissions.sql
SET ROLE anon;
DO $$ BEGIN
 IF (SELECT count(*) FROM member) <> 1 OR (SELECT count(*) FROM directory_members(1)) <> 1 THEN RAISE EXCEPTION 'Opt-out not enforced after rerun'; END IF;
END $$;
RESET ROLE;
SET ROLE authenticated;
SELECT set_config('request.jwt.claim.sub','00000000-0000-0000-0000-000000000003',false);
DO $$ BEGIN
 BEGIN PERFORM directory_set_visibility(false); RAISE EXCEPTION SQLSTATE 'ZX001' USING MESSAGE='Unmatched account changed member'; EXCEPTION WHEN SQLSTATE 'P0001' THEN NULL; END;
END $$;
SELECT set_config('request.jwt.claim.sub','00000000-0000-0000-0000-000000000001',false);
SELECT directory_set_visibility(true);
RESET ROLE;
