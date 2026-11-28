-- Run after directory.sql, only in that disposable fixture database.
\set ON_ERROR_STOP on
\ir ../supabase/migrations/002_class_feedback.sql
insert into semester values ('Future',current_date + 100);
insert into course values (2,'CS 225','Data Structures','Future');
insert into section values (3,2,'AL1','Lecture','Hall');
insert into enrollment values (1,3);
set role anon;
do $$ begin
 begin perform * from public.feedback_list(1); raise exception 'Anonymous read allowed'; exception when insufficient_privilege then null; end;
end $$;
reset role;
set role authenticated;
select set_config('request.jwt.claim.sub','00000000-0000-0000-0000-000000000001',false);
select public.feedback_save(1,5,'A useful course with clear weekly exercises.');
select public.feedback_save(1,4,'Updated review with practical weekly exercises.');
do $$ begin
 if (select count(*) from public.feedback_list(1)) <> 1 then raise exception 'Duplicate reviews'; end if;
 if (select rating from public.feedback_list(1)) <> 4 then raise exception 'Update failed'; end if;
 begin perform public.feedback_save(2,5,'This course has not yet finished this semester.'); raise exception sqlstate 'ZX001' using message='Future course allowed'; exception when sqlstate 'P0001' then null; end;
 begin perform public.feedback_save(1,6,'A rating outside the allowed range should fail.'); raise exception sqlstate 'ZX001' using message='Invalid rating accepted'; exception when sqlstate 'P0001' then null; end;
 begin perform public.feedback_save(1,5,'Short'); raise exception sqlstate 'ZX001' using message='Short review accepted'; exception when sqlstate 'P0001' then null; end;
end $$;
select set_config('request.jwt.claim.sub','00000000-0000-0000-0000-000000000002',false);
do $$ begin
 if (select is_mine from public.feedback_list(1)) then raise exception 'Incorrect owner'; end if;
 begin perform public.feedback_delete(1); raise exception sqlstate 'ZX001' using message='Deleted another member review'; exception when sqlstate 'P0001' then null; end;
end $$;
select public.feedback_save(1,3,'A second member can also share their experience.');
select public.feedback_delete(1);
select set_config('request.jwt.claim.sub','00000000-0000-0000-0000-000000000003',false);
do $$ begin
 begin perform public.feedback_save(1,5,'An unlinked member should not be able to review.'); raise exception sqlstate 'ZX001' using message='Unlinked review accepted'; exception when sqlstate 'P0001' then null; end;
 begin perform * from public.feedback_list(1); raise exception sqlstate 'ZX001' using message='Unlinked read allowed'; exception when sqlstate 'P0001' then null; end;
end $$;
reset role;
insert into auth.users values ('00000000-0000-0000-0000-000000000006','no-enrollment@example.com',now());
insert into member values (6,'No','Enrollment','no-enrollment@example.com',null);
set role authenticated;
select set_config('request.jwt.claim.sub','00000000-0000-0000-0000-000000000006',false);
select public.directory_claim();
do $$ begin
 begin perform public.feedback_save(1,5,'No enrollment should prevent submitting a review.'); raise exception sqlstate 'ZX001' using message='No-enrollment review accepted'; exception when sqlstate 'P0001' then null; end;
end $$;
select set_config('request.jwt.claim.sub','00000000-0000-0000-0000-000000000001',false);
select public.feedback_delete(1);
do $$ begin if exists(select 1 from public.feedback_list(1)) then raise exception 'Delete failed'; end if; end $$;
reset role;
