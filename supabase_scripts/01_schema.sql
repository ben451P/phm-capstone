-- Rerunnable version of the supplied schema script. Run before 02_permissions.sql.
BEGIN;
DO $$ BEGIN
  IF to_regclass('public.semester') IS NULL AND to_regclass('public.semesters') IS NOT NULL THEN
    ALTER TABLE public.semesters RENAME TO semester;
  ELSIF to_regclass('public.semester') IS NOT NULL AND to_regclass('public.semesters') IS NOT NULL THEN
    RAISE EXCEPTION 'Both semester and semesters exist; resolve the ambiguity without deleting data.';
  END IF;
END $$;
CREATE TABLE IF NOT EXISTS public.semester (
  unique_id VARCHAR(20) PRIMARY KEY,
  year INTEGER NOT NULL,
  season TEXT NOT NULL,
  start_date DATE NOT NULL,
  end_date DATE NOT NULL
);
CREATE UNIQUE INDEX IF NOT EXISTS semester_year_season_unique ON public.semester(year, season);
-- Existing tables and rows are preserved. No DROP TABLE or CASCADE.
CREATE TABLE IF NOT EXISTS public.member (
  unique_id INTEGER GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
  first_name VARCHAR(100) NOT NULL,
  last_name VARCHAR(100) NOT NULL,
  grade_level VARCHAR(20),
  email VARCHAR(255) NOT NULL UNIQUE,
  phone_number VARCHAR(20)
);
CREATE TABLE IF NOT EXISTS public.course (
  course_id INTEGER GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
  course_code VARCHAR(20) NOT NULL,
  course_name VARCHAR(255) NOT NULL,
  semester_id VARCHAR(20) NOT NULL REFERENCES public.semester(unique_id),
  CONSTRAINT uq_course_code_semester UNIQUE(course_code, semester_id)
);
CREATE INDEX IF NOT EXISTS idx_course_semester ON public.course(semester_id);
CREATE TABLE IF NOT EXISTS public.section (
  section_id INTEGER GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
  course_id INTEGER NOT NULL REFERENCES public.course(course_id),
  section_name VARCHAR(20) NOT NULL,
  type VARCHAR(50) NOT NULL,
  location TEXT NOT NULL,
  CONSTRAINT uq_section_course_name UNIQUE(course_id, section_name)
);
CREATE TABLE IF NOT EXISTS public.enrollment (
  member_id INTEGER NOT NULL REFERENCES public.member(unique_id),
  section_id INTEGER NOT NULL REFERENCES public.section(section_id),
  last_updated TIMESTAMPTZ NOT NULL DEFAULT now(),
  PRIMARY KEY(member_id, section_id)
);
CREATE INDEX IF NOT EXISTS idx_enrollment_section ON public.enrollment(section_id);
-- Import old opt-outs exactly once if the previous proposal was already applied.
DO $$ BEGIN
  IF NOT EXISTS (SELECT 1 FROM information_schema.columns WHERE table_schema='public' AND table_name='member' AND column_name='directory_visible') THEN
    ALTER TABLE public.member ADD COLUMN directory_visible BOOLEAN NOT NULL DEFAULT true;
    IF to_regclass('directory_private.accounts') IS NOT NULL THEN
      UPDATE public.member m SET directory_visible = a.visible FROM directory_private.accounts a WHERE a.member_id = m.unique_id;
    END IF;
  END IF;
END $$;

-- Feedback branch only. Existing reviews are preserved if the earlier prototype ran.
CREATE SCHEMA IF NOT EXISTS directory_private;
CREATE TABLE IF NOT EXISTS directory_private.feedback (
  id BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
  author_id UUID REFERENCES auth.users(id) ON DELETE CASCADE,
  course_id BIGINT NOT NULL REFERENCES public.course(course_id) ON DELETE CASCADE,
  rating INTEGER NOT NULL CHECK(rating BETWEEN 1 AND 5),
  body TEXT NOT NULL CHECK(length(trim(body)) BETWEEN 20 AND 2000),
  updated_at TIMESTAMPTZ NOT NULL DEFAULT now()
);
ALTER TABLE directory_private.feedback ADD COLUMN IF NOT EXISTS author_id UUID REFERENCES auth.users(id) ON DELETE CASCADE;
DO $$ BEGIN
  IF EXISTS(SELECT 1 FROM information_schema.columns WHERE table_schema='directory_private' AND table_name='feedback' AND column_name='member_id') THEN
    IF to_regclass('directory_private.accounts') IS NOT NULL THEN
      UPDATE directory_private.feedback f SET author_id=a.user_id FROM directory_private.accounts a WHERE f.member_id=a.member_id AND f.author_id IS NULL;
    END IF;
    ALTER TABLE directory_private.feedback ALTER COLUMN member_id DROP NOT NULL;
  END IF;
END $$;

-- Keep old course-only reviews unassigned rather than guessing their section.
ALTER TABLE public.section ADD COLUMN IF NOT EXISTS instructor TEXT;
CREATE UNIQUE INDEX IF NOT EXISTS section_id_course_unique ON public.section(section_id,course_id);
ALTER TABLE directory_private.feedback ADD COLUMN IF NOT EXISTS section_id INTEGER;
DO $$ BEGIN
  IF NOT EXISTS(SELECT 1 FROM pg_constraint WHERE conrelid='directory_private.feedback'::regclass AND conname='feedback_section_course_fk') THEN
    ALTER TABLE directory_private.feedback ADD CONSTRAINT feedback_section_course_fk
      FOREIGN KEY(section_id,course_id) REFERENCES public.section(section_id,course_id) ON DELETE CASCADE;
  END IF;
END $$;
DROP INDEX IF EXISTS directory_private.feedback_author_course_unique;
CREATE UNIQUE INDEX IF NOT EXISTS feedback_author_section_unique ON directory_private.feedback(author_id,section_id);
CREATE UNIQUE INDEX IF NOT EXISTS feedback_legacy_author_course_unique ON directory_private.feedback(author_id,course_id) WHERE section_id IS NULL;
CREATE INDEX IF NOT EXISTS feedback_course_idx ON directory_private.feedback(course_id);
-- Only database administrators can designate an ingestion account.
CREATE TABLE IF NOT EXISTS directory_private.ingestion_accounts (
  user_id UUID PRIMARY KEY REFERENCES auth.users(id) ON DELETE CASCADE
);
ALTER TABLE directory_private.ingestion_accounts ENABLE ROW LEVEL SECURITY;
REVOKE ALL ON directory_private.ingestion_accounts FROM PUBLIC,anon,authenticated;
COMMIT;
