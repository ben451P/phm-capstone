-- Rerunnable version of the supplied grants/policies script.
-- Run as the Supabase database owner, after 01_schema.sql.
BEGIN;
GRANT USAGE ON SCHEMA public TO anon, authenticated;
DO $$
DECLARE table_name TEXT; policy RECORD; expected_name TEXT; expected_qual TEXT;
BEGIN
  FOREACH table_name IN ARRAY ARRAY['semester','member','course','section','enrollment'] LOOP
    EXECUTE format('ALTER TABLE public.%I ENABLE ROW LEVEL SECURITY', table_name);
    -- Reconcile old grants, including the supplied unrestricted authenticated writes.
    EXECUTE format('REVOKE ALL ON TABLE public.%I FROM PUBLIC, anon, authenticated', table_name);
    -- Remove old column-level grants too: table REVOKE alone does not remove them.
    FOR policy IN SELECT a.attname FROM pg_attribute a WHERE a.attrelid = to_regclass(format('public.%I',table_name)) AND a.attnum > 0 AND NOT a.attisdropped LOOP
      EXECUTE format('REVOKE ALL (%I) ON public.%I FROM PUBLIC, anon, authenticated', policy.attname, table_name);
    END LOOP;
    EXECUTE format('GRANT SELECT ON TABLE public.%I TO anon, authenticated', table_name);
    expected_name := 'Public access to ' || table_name;
    expected_qual := CASE WHEN table_name = 'member' THEN 'directory_visible' ELSE 'true' END;
    -- Keep the correct policy untouched; remove conflicting permissive/restrictive policies.
    FOR policy IN SELECT * FROM pg_policies WHERE schemaname='public' AND tablename=table_name LOOP
      IF policy.policyname <> expected_name OR policy.cmd <> 'SELECT' OR policy.permissive <> 'PERMISSIVE'
         OR policy.roles <> ARRAY['anon','authenticated']::name[] OR policy.qual IS DISTINCT FROM expected_qual THEN
        EXECUTE format('DROP POLICY %I ON public.%I', policy.policyname, table_name);
      END IF;
    END LOOP;
    IF NOT EXISTS(SELECT 1 FROM pg_policies WHERE schemaname='public' AND tablename=table_name AND policyname=expected_name) THEN
      EXECUTE format('CREATE POLICY %I ON public.%I FOR SELECT TO anon, authenticated USING (%s)', expected_name, table_name, expected_qual);
    END IF;
  END LOOP;
END $$;
-- Reset sequence grants; designated ingestion users receive access below.
DO $$ DECLARE sequence_name TEXT; target RECORD;
BEGIN
  FOR target IN SELECT * FROM (VALUES ('member','unique_id'),('course','course_id'),('section','section_id')) AS identifiers(table_name,column_name) LOOP
    sequence_name := pg_get_serial_sequence(format('public.%I',target.table_name),target.column_name);
    IF sequence_name IS NOT NULL THEN
      EXECUTE format('REVOKE ALL ON SEQUENCE %s FROM PUBLIC, anon, authenticated',sequence_name);
    END IF;
  END LOOP;
END $$;
-- Google authenticates identity; no account-linking table or claim step is required.
CREATE OR REPLACE FUNCTION public.directory_google_user() RETURNS boolean
LANGUAGE sql STABLE SET search_path = '' AS $$
  SELECT auth.uid() IS NOT NULL AND coalesce(auth.jwt()->'app_metadata'->>'provider' = 'google', false);
$$;
CREATE OR REPLACE FUNCTION public.directory_profile()
RETURNS TABLE(first_name text,last_name text,email text,phone_number text,visible boolean)
LANGUAGE sql STABLE SECURITY DEFINER SET search_path = '' AS $$
  SELECT m.first_name::text,m.last_name::text,m.email::text,m.phone_number::text,m.directory_visible
  FROM public.member m JOIN auth.users u ON lower(trim(m.email))=lower(trim(u.email))
  WHERE u.id=auth.uid() AND u.email_confirmed_at IS NOT NULL AND public.directory_google_user();
$$;
CREATE OR REPLACE FUNCTION public.directory_set_visibility(show_contact boolean) RETURNS void
LANGUAGE plpgsql SECURITY DEFINER SET search_path = '' AS $$
DECLARE target_id bigint; matches integer;
BEGIN
  IF NOT public.directory_google_user() THEN RAISE EXCEPTION 'Sign in with Google first.'; END IF;
  IF show_contact IS NULL THEN RAISE EXCEPTION 'Choose a visibility setting.'; END IF;
  SELECT count(*),min(m.unique_id) INTO matches,target_id
  FROM public.member m JOIN auth.users u ON lower(trim(m.email))=lower(trim(u.email))
  WHERE u.id=auth.uid() AND u.email_confirmed_at IS NOT NULL;
  IF matches <> 1 THEN RAISE EXCEPTION 'Your Google email must match exactly one member record. Ask an administrator to correct your membership email.'; END IF;
  UPDATE public.member SET directory_visible=show_contact WHERE unique_id=target_id;
END $$;
create or replace function public.directory_search(search_text text, term_text text default '', section_text text default '', kind_text text default '')
returns table(section_id bigint, course_id bigint, course_code text, course_name text, semester_id text, section_name text, type text, location text)
language sql stable security definer set search_path = '' as $$
  select s.section_id::bigint, c.course_id::bigint, c.course_code::text, c.course_name::text, c.semester_id::text, s.section_name::text, s.type::text, s.location::text
  from public.course c join public.section s on s.course_id = c.course_id
  where length(trim(search_text)) between 2 and 100
  and (strpos(lower(c.course_code), lower(trim(search_text))) > 0 or strpos(lower(c.course_name), lower(trim(search_text))) > 0)
  and strpos(lower(c.semester_id), lower(trim(term_text))) > 0
  and strpos(lower(s.section_name), lower(trim(section_text))) > 0
  and (kind_text = '' or lower(s.type) = lower(kind_text)
    or (kind_text = 'Laboratory' and lower(s.type) in ('lab', 'laboratory')))
  order by c.semester_id desc, c.course_code, s.section_name, s.section_id limit 50;
$$;
CREATE OR REPLACE FUNCTION public.directory_members(selected_section bigint)
RETURNS TABLE(first_name text,last_name text,email text,phone_number text)
LANGUAGE sql STABLE SECURITY INVOKER SET search_path = '' AS $$
  SELECT m.first_name::text,m.last_name::text,m.email::text,m.phone_number::text
  FROM public.member m WHERE m.directory_visible
  AND EXISTS(SELECT 1 FROM public.enrollment e WHERE e.member_id=m.unique_id AND e.section_id=selected_section)
  ORDER BY m.last_name,m.first_name,m.unique_id;
$$;
-- Retire the old membership-claim entry point if it was previously installed.
DO $$ BEGIN
  IF to_regprocedure('public.directory_claim()') IS NOT NULL THEN
    REVOKE ALL ON FUNCTION public.directory_claim() FROM PUBLIC,anon,authenticated;
  END IF;
END $$;
REVOKE ALL ON FUNCTION public.directory_google_user(),public.directory_profile(),public.directory_set_visibility(boolean),public.directory_search(text,text,text,text),public.directory_members(bigint) FROM PUBLIC,anon,authenticated;
GRANT EXECUTE ON FUNCTION public.directory_search(text,text,text,text),public.directory_members(bigint) TO anon,authenticated;
GRANT EXECUTE ON FUNCTION public.directory_google_user(),public.directory_profile(),public.directory_set_visibility(boolean) TO authenticated;

-- Public review display; Google-only author-controlled writes.
REVOKE ALL ON SCHEMA directory_private FROM PUBLIC,anon,authenticated;
ALTER TABLE directory_private.feedback ENABLE ROW LEVEL SECURITY;
REVOKE ALL ON directory_private.feedback FROM PUBLIC,anon,authenticated;
-- Return shape and parameter names changed; replace these entry points transactionally.
DROP FUNCTION IF EXISTS public.feedback_list(bigint,integer);
DROP FUNCTION IF EXISTS public.feedback_save(bigint,integer,text);
DROP FUNCTION IF EXISTS public.feedback_delete(bigint);
CREATE FUNCTION public.feedback_list(selected_course bigint,page_offset integer DEFAULT 0)
RETURNS TABLE(id bigint,rating integer,body text,updated_at timestamptz,is_mine boolean,section_id integer,section_name text,instructor text)
LANGUAGE sql STABLE SECURITY DEFINER SET search_path = '' AS $$
  SELECT f.id,f.rating,f.body,f.updated_at,coalesce(f.author_id=auth.uid(),false),f.section_id,s.section_name::text,s.instructor
  FROM directory_private.feedback f LEFT JOIN public.section s ON s.section_id=f.section_id
  WHERE f.course_id=selected_course
  ORDER BY f.updated_at DESC,f.id DESC LIMIT 20 OFFSET greatest(0,page_offset);
$$;
CREATE OR REPLACE FUNCTION public.feedback_stats(selected_course bigint)
RETURNS TABLE(instructor text,review_count bigint,average_rating numeric)
LANGUAGE sql STABLE SECURITY DEFINER SET search_path = '' AS $$
  SELECT s.instructor,count(f.id),round(avg(f.rating),2)
  FROM public.section s LEFT JOIN directory_private.feedback f ON f.section_id=s.section_id
  WHERE s.course_id=selected_course AND nullif(trim(s.instructor),'') IS NOT NULL
  GROUP BY s.instructor ORDER BY s.instructor;
$$;
CREATE FUNCTION public.feedback_save(selected_section bigint,stars integer,review_text text) RETURNS void
LANGUAGE plpgsql SECURITY DEFINER SET search_path = '' AS $$
DECLARE target_course bigint;
BEGIN
  IF NOT public.directory_google_user() THEN RAISE EXCEPTION 'Sign in with Google to write feedback.'; END IF;
  IF stars IS NULL OR stars NOT BETWEEN 1 AND 5 OR review_text IS NULL OR length(trim(review_text)) NOT BETWEEN 20 AND 2000 THEN
    RAISE EXCEPTION 'Choose 1–5 stars and write 20–2000 characters.';
  END IF;
  SELECT course_id INTO target_course FROM public.section WHERE section_id=selected_section;
  IF target_course IS NULL THEN RAISE EXCEPTION 'Choose an existing section.'; END IF;
  INSERT INTO directory_private.feedback(author_id,course_id,section_id,rating,body)
  VALUES(auth.uid(),target_course,selected_section,stars,trim(review_text))
  ON CONFLICT(author_id,section_id) DO UPDATE SET rating=excluded.rating,body=excluded.body,updated_at=now();
  -- A new section review supersedes this author's old unassigned course review.
  DELETE FROM directory_private.feedback WHERE author_id=auth.uid() AND course_id=target_course AND section_id IS NULL;
END $$;
CREATE FUNCTION public.feedback_delete(selected_review bigint) RETURNS void
LANGUAGE plpgsql SECURITY DEFINER SET search_path = '' AS $$
BEGIN
  IF NOT public.directory_google_user() THEN RAISE EXCEPTION 'Sign in with Google to delete feedback.'; END IF;
  DELETE FROM directory_private.feedback WHERE author_id=auth.uid() AND id=selected_review;
  IF NOT FOUND THEN RAISE EXCEPTION 'You have no review to delete.'; END IF;
END $$;
DO $$ BEGIN
  IF to_regprocedure('public.feedback_eligible(bigint)') IS NOT NULL THEN
    REVOKE ALL ON FUNCTION public.feedback_eligible(bigint) FROM PUBLIC,anon,authenticated;
  END IF;
END $$;
REVOKE ALL ON FUNCTION public.feedback_list(bigint,integer),public.feedback_stats(bigint),public.feedback_save(bigint,integer,text),public.feedback_delete(bigint) FROM PUBLIC,anon,authenticated;
GRANT EXECUTE ON FUNCTION public.feedback_list(bigint,integer),public.feedback_stats(bigint) TO anon,authenticated;
GRANT EXECUTE ON FUNCTION public.feedback_save(bigint,integer,text),public.feedback_delete(bigint) TO authenticated;
-- Password-authenticated ingestion: allowlisted accounts only.
CREATE OR REPLACE FUNCTION public.directory_ingestion_user() RETURNS boolean
LANGUAGE sql STABLE SECURITY DEFINER SET search_path = '' AS $$
  SELECT EXISTS(SELECT 1 FROM directory_private.ingestion_accounts WHERE user_id=auth.uid());
$$;
REVOKE ALL ON FUNCTION public.directory_ingestion_user() FROM PUBLIC,anon,authenticated;
GRANT EXECUTE ON FUNCTION public.directory_ingestion_user() TO authenticated;
DO $$ DECLARE table_name text; sequence_name text; target record;
BEGIN
  FOREACH table_name IN ARRAY ARRAY['semester','member','course','section','enrollment'] LOOP
    EXECUTE format('GRANT INSERT, UPDATE ON TABLE public.%I TO authenticated',table_name);
    EXECUTE format('CREATE POLICY "Ingestion insert" ON public.%I FOR INSERT TO authenticated WITH CHECK (public.directory_ingestion_user())',table_name);
    EXECUTE format('CREATE POLICY "Ingestion update" ON public.%I FOR UPDATE TO authenticated USING (public.directory_ingestion_user()) WITH CHECK (public.directory_ingestion_user())',table_name);
  END LOOP;
  -- Ingestion must match hidden members too; public visibility remains unchanged.
  CREATE POLICY "Ingestion read members" ON public.member FOR SELECT TO authenticated USING (public.directory_ingestion_user());
  FOR target IN SELECT * FROM (VALUES ('member','unique_id'),('course','course_id'),('section','section_id')) AS identifiers(table_name,column_name) LOOP
    sequence_name := pg_get_serial_sequence(format('public.%I',target.table_name),target.column_name);
    IF sequence_name IS NOT NULL THEN
      EXECUTE format('GRANT USAGE ON SEQUENCE %s TO authenticated',sequence_name);
    END IF;
  END LOOP;
END $$;
COMMIT;
