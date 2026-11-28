-- Optional prototype. Apply after 001_directory.sql.
begin;
create table directory_private.feedback (
  id bigint generated always as identity primary key,
  member_id bigint not null references public.member(unique_id) on delete cascade,
  course_id bigint not null references public.course(course_id) on delete cascade,
  rating integer not null check (rating between 1 and 5),
  body text not null check (length(trim(body)) between 20 and 2000),
  updated_at timestamptz not null default now(),
  unique(member_id, course_id)
);
alter table directory_private.feedback enable row level security;
revoke all on directory_private.feedback from public, anon, authenticated;
create function public.feedback_eligible(selected_course bigint) returns boolean
language sql stable security definer set search_path = '' as $$
  select exists(
    select 1 from directory_private.accounts a
    join public.enrollment e on e.member_id = a.member_id
    join public.section s on s.section_id = e.section_id
    join public.course c on c.course_id = s.course_id
    join public.semester t on t.unique_id = c.semester_id
    where a.user_id = auth.uid() and c.course_id = selected_course and t.end_date::date < current_date
  );
$$;
create function public.feedback_list(selected_course bigint, page_offset integer default 0)
returns table(id bigint, rating integer, body text, updated_at timestamptz, is_mine boolean)
language plpgsql stable security definer set search_path = '' as $$
begin
  if not exists(select 1 from directory_private.accounts where user_id = auth.uid()) then raise exception 'Identify your membership in My privacy to read feedback.'; end if;
  return query select f.id, f.rating, f.body, f.updated_at, f.member_id = a.member_id
    from directory_private.feedback f cross join directory_private.accounts a
    where f.course_id = selected_course and a.user_id = auth.uid()
    order by f.updated_at desc, f.id desc limit 20 offset greatest(0, page_offset);
end $$;
create function public.feedback_save(selected_course bigint, stars integer, review_text text) returns void
language plpgsql security definer set search_path = '' as $$
begin
  if not public.feedback_eligible(selected_course) then raise exception 'Feedback requires a linked membership and a recorded enrollment in a semester that has ended.'; end if;
  if stars is null or stars not between 1 and 5 or review_text is null or length(trim(review_text)) not between 20 and 2000 then raise exception 'Choose 1–5 stars and write 20–2000 characters.'; end if;
  insert into directory_private.feedback(member_id, course_id, rating, body)
    select member_id, selected_course, stars, trim(review_text) from directory_private.accounts where user_id = auth.uid()
    on conflict(member_id, course_id) do update set rating = excluded.rating, body = excluded.body, updated_at = now();
end $$;
create function public.feedback_delete(selected_course bigint) returns void
language plpgsql security definer set search_path = '' as $$
begin
  delete from directory_private.feedback f using directory_private.accounts a
  where f.member_id = a.member_id and a.user_id = auth.uid() and f.course_id = selected_course;
  if not found then raise exception 'You have no review to delete for this course.'; end if;
end $$;
revoke all on function public.feedback_eligible(bigint), public.feedback_list(bigint,integer), public.feedback_save(bigint,integer,text), public.feedback_delete(bigint) from public, anon, authenticated;
grant execute on function public.feedback_eligible(bigint), public.feedback_list(bigint,integer), public.feedback_save(bigint,integer,text), public.feedback_delete(bigint) to authenticated;
commit;
