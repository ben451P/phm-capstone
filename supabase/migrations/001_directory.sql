-- Review against your actual schema before applying. Expected existing tables:
-- member(unique_id integer/bigint, first_name, last_name, email, phone_number),
-- course(course_id, course_code, course_name, semester_id),
-- section(section_id, course_id, section_name, type, location),
-- enrollment(member_id, section_id), semester(unique_id, end_date).
begin;
create schema if not exists directory_private;
revoke all on schema directory_private from public, anon, authenticated;
create table directory_private.accounts (
  user_id uuid primary key references auth.users(id) on delete cascade,
  member_id bigint unique not null references public.member(unique_id) on delete cascade,
  visible boolean not null default true
);
-- Visibility is independent of ingestion, so contact imports cannot reset it.
alter table directory_private.accounts enable row level security;
revoke all on directory_private.accounts from public, anon, authenticated;
-- Prevent REST queries from bypassing the section-only functions below.
-- Existing ingestion using an authenticated user must move to a server-only service key.
revoke all on public.member, public.enrollment, public.course, public.section, public.semester from anon, authenticated;
alter table public.member enable row level security;
alter table public.enrollment enable row level security;
alter table public.course enable row level security;
alter table public.section enable row level security;
alter table public.semester enable row level security;

create function public.directory_claim() returns void language plpgsql security definer set search_path = '' as $$
declare matching_id bigint; matches integer;
begin
  if auth.uid() is null then raise exception 'Sign in first.'; end if;
  if exists(select 1 from directory_private.accounts where user_id = auth.uid()) then return; end if;
  select count(*), min(m.unique_id) into matches, matching_id
    from public.member m join auth.users u on lower(trim(m.email)) = lower(trim(u.email))
    where u.id = auth.uid() and u.email_confirmed_at is not null;
  if matches <> 1 then raise exception 'Membership could not be linked. Ask an administrator to verify your membership email.'; end if;
  insert into directory_private.accounts(user_id, member_id) values(auth.uid(), matching_id);
end $$;
create function public.directory_profile() returns table(first_name text, last_name text, email text, phone_number text, visible boolean)
language sql stable security definer set search_path = '' as $$
  select m.first_name::text, m.last_name::text, m.email::text, m.phone_number::text, a.visible
  from directory_private.accounts a join public.member m on m.unique_id = a.member_id where a.user_id = auth.uid();
$$;
create function public.directory_set_visibility(show_contact boolean) returns void
language plpgsql security definer set search_path = '' as $$
begin
  if show_contact is null then raise exception 'Choose a visibility setting.'; end if;
  update directory_private.accounts set visible = show_contact where user_id = auth.uid();
  if not found then raise exception 'Identify your membership first in My privacy.'; end if;
end $$;
create function public.directory_search(search_text text, term_text text default '', section_text text default '', kind_text text default '')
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
create function public.directory_members(selected_section bigint)
returns table(first_name text, last_name text, email text, phone_number text)
language plpgsql stable security definer set search_path = '' as $$
begin
  if not exists(select 1 from directory_private.accounts where user_id = auth.uid()) then
    raise exception 'Open My privacy and identify your membership before viewing contact information.';
  end if;
  return query select m.first_name::text, m.last_name::text, m.email::text, m.phone_number::text
  from public.member m
  where exists(select 1 from public.enrollment e where e.member_id = m.unique_id and e.section_id = selected_section)
  and not exists(select 1 from directory_private.accounts a where a.member_id = m.unique_id and not a.visible)
  order by m.last_name, m.first_name, m.unique_id;
end $$;
revoke all on function public.directory_claim(), public.directory_profile(), public.directory_set_visibility(boolean), public.directory_members(bigint), public.directory_search(text,text,text,text) from public, anon, authenticated;
grant execute on function public.directory_search(text,text,text,text) to anon, authenticated;
grant execute on function public.directory_claim(), public.directory_profile(), public.directory_set_visibility(boolean), public.directory_members(bigint) to authenticated;
commit;
