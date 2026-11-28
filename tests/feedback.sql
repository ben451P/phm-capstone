-- Run after tests/directory.sql in its disposable local database.
\set ON_ERROR_STOP on
SET ROLE anon;
DO $$ BEGIN
 PERFORM * FROM feedback_list(1);
 BEGIN PERFORM feedback_save(1,5,'An anonymous visitor cannot write a review.'); RAISE EXCEPTION 'Anonymous write allowed'; EXCEPTION WHEN insufficient_privilege THEN NULL; END;
END $$;
RESET ROLE;
SET ROLE authenticated;
-- This account has no member record or enrollment.
SELECT set_config('request.jwt.claim.sub','00000000-0000-0000-0000-000000000003',false);
SELECT set_config('request.jwt.claims','{"app_metadata":{"provider":"google"}}',false);
SELECT feedback_save(1,5,'Google sign-in is enough to share my experience.');
SELECT feedback_save(1,4,'Updated review from an account without enrollment.');
DO $$ BEGIN
 IF (SELECT count(*) FROM feedback_list(1)) <> 1 OR (SELECT rating FROM feedback_list(1)) <> 4 THEN RAISE EXCEPTION 'Upsert failed'; END IF;
 BEGIN PERFORM feedback_save(1,6,'An invalid rating must not be stored by the database.'); RAISE EXCEPTION SQLSTATE 'ZX001' USING MESSAGE='Invalid rating accepted'; EXCEPTION WHEN SQLSTATE 'P0001' THEN NULL; END;
END $$;
SELECT set_config('request.jwt.claim.sub','00000000-0000-0000-0000-000000000002',false);
DO $$ BEGIN
 IF (SELECT is_mine FROM feedback_list(1)) THEN RAISE EXCEPTION 'Wrong owner'; END IF;
 BEGIN PERFORM feedback_delete(1); RAISE EXCEPTION SQLSTATE 'ZX001' USING MESSAGE='Deleted other author review'; EXCEPTION WHEN SQLSTATE 'P0001' THEN NULL; END;
END $$;
SELECT set_config('request.jwt.claims','{"app_metadata":{"provider":"email"}}',false);
DO $$ BEGIN
 BEGIN PERFORM feedback_save(1,5,'Password login should not satisfy Google authentication.'); RAISE EXCEPTION SQLSTATE 'ZX001' USING MESSAGE='Non-Google write allowed'; EXCEPTION WHEN SQLSTATE 'P0001' THEN NULL; END;
END $$;
RESET ROLE;
\ir ../supabase_scripts/01_schema.sql
\ir ../supabase_scripts/02_permissions.sql
SELECT set_config('request.jwt.claim.sub','',false);
SET ROLE anon;
DO $$ BEGIN
 IF (SELECT count(*) FROM feedback_list(1)) <> 1 THEN RAISE EXCEPTION 'Public read or rerun preservation failed'; END IF;
 IF (SELECT is_mine FROM feedback_list(1)) THEN RAISE EXCEPTION 'Anonymous ownership'; END IF;
END $$;
RESET ROLE;
SET ROLE authenticated;
SELECT set_config('request.jwt.claim.sub','00000000-0000-0000-0000-000000000003',false);
SELECT set_config('request.jwt.claims','{"app_metadata":{"provider":"google"}}',false);
SELECT feedback_delete(1);
DO $$ BEGIN IF EXISTS(SELECT 1 FROM feedback_list(1)) THEN RAISE EXCEPTION 'Delete failed'; END IF; END $$;
RESET ROLE;
