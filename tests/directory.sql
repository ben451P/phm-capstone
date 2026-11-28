-- Run only in an empty disposable local PostgreSQL database, never production.
\set ON_ERROR_STOP on
do $$ begin
 if not exists(select 1 from pg_roles where rolname = 'anon') then create role anon; end if;
 if not exists(select 1 from pg_roles where rolname = 'authenticated') then create role authenticated; end if;
end $$;
create schema auth;
create table auth.users(id uuid primary key, email text, email_confirmed_at timestamptz);
create function auth.uid() returns uuid language sql stable as $$ select nullif(current_setting('request.jwt.claim.sub', true),'')::uuid $$;
create table public.member(unique_id bigint primary key, first_name text, last_name text, email text, phone_number text);
create table public.semester(unique_id text primary key, end_date date);
create table public.course(course_id bigint primary key, course_code text, course_name text, semester_id text references semester(unique_id));
create table public.section(section_id bigint primary key, course_id bigint references course(course_id), section_name text, type text, location text);
create table public.enrollment(member_id bigint references member(unique_id), section_id bigint references section(section_id));
\ir ../supabase/migrations/001_directory.sql
insert into auth.users values ('00000000-0000-0000-0000-000000000001','one@example.com',now()), ('00000000-0000-0000-0000-000000000002','two@example.com',now()), ('00000000-0000-0000-0000-000000000003','stranger@example.com',now());
insert into member values (1,'One','Member','one@example.com','111'),(2,'Two','Member','two@example.com','222');
insert into semester values ('Fall 2025','2025-12-20');
insert into course values (1,'CS 124','Computer Science','Fall 2025');
insert into section values (1,1,'AL1','Lecture','Hall'),(2,1,'LAB','Laboratory','Lab');
insert into enrollment values(1,1),(2,1),(2,2);
set role anon;
do $$ begin
 if (select count(*) from public.directory_search('CS')) <> 2 then raise exception 'Search failed'; end if;
 begin perform * from public.member; raise exception 'Direct contacts exposed'; exception when insufficient_privilege then null; end;
 begin perform * from public.directory_members(1); raise exception 'Anonymous contacts exposed'; exception when insufficient_privilege then null; end;
end $$;
reset role;
set role authenticated;
select set_config('request.jwt.claim.sub','00000000-0000-0000-0000-000000000001',false);
select public.directory_claim();
do $$ begin if (select count(*) from public.directory_members(1)) <> 2 then raise exception 'Roster failed'; end if; end $$;
select set_config('request.jwt.claim.sub','00000000-0000-0000-0000-000000000002',false);
select public.directory_claim();
select public.directory_set_visibility(false);
select set_config('request.jwt.claim.sub','00000000-0000-0000-0000-000000000001',false);
do $$ begin
 if (select count(*) from public.directory_members(1)) <> 1 then raise exception 'Opt-out failed'; end if;
 if (select count(*) from public.directory_members(2)) <> 0 then raise exception 'Cross-section opt-out failed'; end if;
 if not (select visible from public.directory_profile()) then raise exception 'Changed other user visibility'; end if;
end $$;
select set_config('request.jwt.claim.sub','00000000-0000-0000-0000-000000000003',false);
do $$ begin
 begin perform public.directory_claim(); raise exception sqlstate 'ZX001' using message='Unlinked user claimed membership'; exception when sqlstate 'P0001' then null; end;
 begin perform * from public.directory_members(1); raise exception sqlstate 'ZX001' using message='Unlinked user read roster'; exception when sqlstate 'P0001' then null; end;
end $$;
reset role;
-- Duplicate membership emails must not be claimed by a new account.
insert into auth.users values ('00000000-0000-0000-0000-000000000004','duplicate@example.com',now());
insert into member values (4,'Duplicate','A','duplicate@example.com',null),(5,'Duplicate','B','duplicate@example.com',null);
set role authenticated;
select set_config('request.jwt.claim.sub','00000000-0000-0000-0000-000000000004',false);
do $$ begin
 begin perform public.directory_claim(); raise exception sqlstate 'ZX001' using message='Duplicate email claimed'; exception when sqlstate 'P0001' then null; end;
end $$;
reset role;
