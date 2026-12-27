-- Run this once, after sync.sql and before other people may make accounts. Paste all of it into the SQL Editor and press Run.
-- It keeps the free database from filling up, and lets people delete their own account.
begin;

-- Everyone gets 3 MB, which is thousands of tasks. 120 people fit into Supabase's free 500 MB with room to spare.
create function public.ada_room() returns trigger
language plpgsql security definer set search_path = '' as $$
begin
  if tg_table_name = 'ada_people' then
    if (select count(*) from public.ada_people) > 120 then raise exception 'full' using errcode = '53400'; end if;
  elsif (select sum(pg_column_size(data)) from public.ada_items where user_id = new.user_id) > 3000000 then
    raise exception 'too much for one person' using errcode = '54000';
  end if;
  return null;
end $$;
create trigger ada_room after insert on public.ada_people for each row execute function public.ada_room();
create trigger ada_room after insert or update on public.ada_items for each row execute function public.ada_room();

-- Deletes the account of the person who is signed in. Their rows go with it.
create function public.ada_leave() returns void
language plpgsql security definer set search_path = '' as $$
begin
  if auth.uid() is null then raise exception 'sign in first' using errcode = '42501'; end if;
  delete from auth.users where id = auth.uid();
end $$;

revoke execute on function public.ada_room(), public.ada_leave() from public, anon, authenticated;
grant execute on function public.ada_leave() to authenticated;

commit;
