-- Friends for ADA: a small board for people who accepted each other. Run this once, after sync.sql and accounts.sql:
-- paste all of it into Supabase's SQL Editor and press Run. Without it ADA works as before, and Friends says "not available yet".
--
-- Nobody can reach the tables directly. The functions only ever touch the rows of the person who is signed in, and give the
-- numbers of others only if both are friends. They never give an email address, a user id or a time of day.
begin;

-- Who turned Friends on. Deleting this row ("Turn Friends off") takes everything else of that person with it.
create table public.ada_profiles (
  user_id  uuid primary key references public.ada_people on delete cascade,
  name     text not null check (char_length(name) between 2 and 20 and name !~ '[@\u0001-\u001f\u007f-\u009f\u200b\u200e\u200f\u2028-\u202e\u2060-\u2069\ufeff]'),
  code     text not null unique,
  ahead    integer not null check (ahead between -840 and 840),  -- minutes between this person's clock and UTC, to know their date
  since    date not null,                                        -- nothing from before this day is taken
  messages boolean not null default true,                        -- may the robot say something about friends?
  told     date                                                  -- the last day on which it did
);

create table public.ada_links (
  id       uuid primary key default gen_random_uuid(),
  asker    uuid not null references public.ada_profiles on delete cascade,
  other    uuid not null references public.ada_profiles on delete cascade,
  accepted boolean not null default false,
  check (asker <> other)
);
create unique index on public.ada_links (least(asker, other), greatest(asker, other));
create index on public.ada_links (asker);
create index on public.ada_links (other);

-- A block stays when the blocked person turns Friends off and on again.
create table public.ada_blocks (
  id   uuid primary key default gen_random_uuid(),
  who  uuid not null references public.ada_profiles on delete cascade,
  whom uuid not null references public.ada_people on delete cascade,
  name text not null,
  unique (who, whom)
);
create index on public.ada_blocks (whom);

-- What each laptop counted, for 8 days. One bit for each minute of the day, so that a minute on two laptops counts once. Friends never get this.
create table public.ada_parts (
  user_id uuid not null references public.ada_profiles on delete cascade,
  day     date not null,
  laptop  text not null check (laptop ~ '^[0-9a-f]{6}$'),
  studied bit(1440) not null,
  tasks   integer not null check (tasks between 0 and 200),
  scrolls integer not null check (scrolls between 0 and 5000),
  primary key (user_id, day, laptop)
);
create index on public.ada_parts (day);

-- The totals, for 60 days.
create table public.ada_days (
  user_id uuid not null references public.ada_profiles on delete cascade,
  day     date not null,
  minutes integer not null,
  tasks   integer not null,
  scrolls integer not null,
  primary key (user_id, day)
);
create index on public.ada_days (day);

-- "Hide me this week". week is a Monday.
create table public.ada_hidden (
  user_id uuid not null references public.ada_profiles on delete cascade,
  week    date not null,
  primary key (user_id, week)
);

-- When someone tried a friend code. Kept for an hour, also after "Turn Friends off", or that would give 10 new tries.
create table public.ada_tries (
  user_id uuid not null references public.ada_people on delete cascade,
  at      timestamptz not null
);
create index on public.ada_tries (user_id);

alter table public.ada_profiles enable row level security;
alter table public.ada_links enable row level security;
alter table public.ada_blocks enable row level security;
alter table public.ada_parts enable row level security;
alter table public.ada_days enable row level security;
alter table public.ada_hidden enable row level security;
alter table public.ada_tries enable row level security;
revoke all on public.ada_profiles, public.ada_links, public.ada_blocks, public.ada_parts, public.ada_days, public.ada_hidden, public.ada_tries from public, anon, authenticated;

-- --- Helpers. Nobody can call these from outside ---

-- THE RULES for one day: 1 point for each minute, at most 360. 20 for each finished task, at most 5. Minus 2 for each scroll after the first 10. Never below 0.
create function public.ada_points(minutes integer, tasks integer, scrolls integer) returns integer
language sql immutable set search_path = '' as $$
  select greatest(0, least(minutes, 360) + 20 * least(tasks, 5) - 2 * greatest(scrolls - 10, 0))
$$;

create function public.ada_date(ahead integer) returns date
language sql stable set search_path = '' as $$
  select ((now() at time zone 'utc') + ahead * interval '1 minute')::date
$$;

create function public.ada_monday(day date) returns date
language sql immutable set search_path = '' as $$
  select day - (extract(isodow from day)::integer - 1)
$$;

create function public.ada_is_hidden(person uuid, day date) returns boolean
language sql stable set search_path = '' as $$
  select exists (select 1 from public.ada_hidden where user_id = person and week = public.ada_monday(day))
$$;

create function public.ada_new_code() returns text
language sql volatile set search_path = '' as $$
  select string_agg(substr('23456789ABCDEFGHJKLMNPQRSTUVWXYZ', (get_byte(r.bytes, n) & 31) + 1, 1), '' order by n)
    from (select uuid_send(gen_random_uuid()) as bytes) r, unnest(array[0, 1, 2, 3, 4, 5, 10, 11, 12, 13]) n  -- the others aren't fully random
$$;

create function public.ada_friends_tidy() returns void
language sql volatile set search_path = '' as $$
  delete from public.ada_days where day < public.ada_date(0) - 60;
  delete from public.ada_parts where day < public.ada_date(0) - 8;
  delete from public.ada_hidden where week < public.ada_date(0) - 70;
  delete from public.ada_tries where at < now() - interval '1 hour';
$$;

-- One line of the board. The week is the one of the person who looks. "Today" is the date where the other person is.
create function public.ada_friends_line(person uuid, monday date) returns jsonb
language plpgsql stable set search_path = '' as $$
declare
  p public.ada_profiles; own date; d date; one public.ada_days; week jsonb; streak integer := 0;
begin
  select * into p from public.ada_profiles where user_id = person;
  own := public.ada_date(p.ahead);
  select jsonb_build_object('minutes', coalesce(sum(minutes), 0), 'tasks', coalesce(sum(tasks), 0), 'scrolls', coalesce(sum(scrolls), 0),
                            'points', coalesce(sum(public.ada_points(minutes, tasks, scrolls)), 0))
    into week from public.ada_days where user_id = person and day between monday and monday + 6;
  -- Days in a row with 25 minutes or a finished task. Today can still become one, and hidden weeks don't count at all.
  for n in 0..60 loop
    d := own - n;
    select * into one from public.ada_days where user_id = person and day = d;
    if one.minutes >= 25 or one.tasks >= 1 then streak := streak + 1;
    elsif n > 0 and not public.ada_is_hidden(person, d) then exit;
    end if;
  end loop;
  select * into one from public.ada_days where user_id = person and day = own;
  return jsonb_build_object('name', p.name, 'week', week, 'streak', least(streak, 60),
    'today', jsonb_build_object('minutes', coalesce(one.minutes, 0), 'tasks', coalesce(one.tasks, 0), 'scrolls', coalesce(one.scrolls, 0)));
end $$;

-- --- What ADA calls ---

-- Everything for my page. Friends who hide, or who have no numbers in these days, aren't on the board: it looks the same for both.
create function public.ada_friends(ahead integer) returns jsonb
language plpgsql security definer set search_path = '' as $$
declare
  me uuid := auth.uid(); p public.ada_profiles; own date; monday date; hides boolean; found jsonb;
begin
  if me is null then raise exception 'sign in first' using errcode = '42501'; end if;
  perform public.ada_friends_tidy();
  update public.ada_profiles x set ahead = ada_friends.ahead where x.user_id = me returning * into p;
  if p.user_id is null then return jsonb_build_object('on', false); end if;
  own := public.ada_date(p.ahead); monday := public.ada_monday(own); hides := public.ada_is_hidden(me, own);

  found := jsonb_build_object('on', true, 'name', p.name, 'code', p.code, 'messages', p.messages, 'since', p.since, 'today', own, 'hidden', hides,
    'friends', (select coalesce(jsonb_agg(jsonb_build_object('id', l.id, 'name', f.name) order by lower(f.name), l.id), '[]')
                  from public.ada_links l join public.ada_profiles f on f.user_id = case when l.asker = me then l.other else l.asker end
                 where me in (l.asker, l.other) and l.accepted),
    'asks', (select coalesce(jsonb_agg(jsonb_build_object('id', l.id, 'name', f.name) order by lower(f.name), l.id), '[]')
               from public.ada_links l join public.ada_profiles f on f.user_id = l.asker where l.other = me and not l.accepted),
    'blocked', (select coalesce(jsonb_agg(jsonb_build_object('id', b.id, 'name', b.name) order by lower(b.name), b.id), '[]')
                  from public.ada_blocks b where b.who = me));
  if hides then return found; end if;

  return found || jsonb_build_object(
    'me', public.ada_friends_line(me, monday),
    'board', (select coalesce(jsonb_agg(public.ada_friends_line(f.user_id, monday) || jsonb_build_object('id', l.id)), '[]')
                from public.ada_links l join public.ada_profiles f on f.user_id = case when l.asker = me then l.other else l.asker end
               where me in (l.asker, l.other) and l.accepted and not public.ada_is_hidden(f.user_id, public.ada_date(f.ahead))
                 and exists (select 1 from public.ada_days d where d.user_id = f.user_id
                              and (d.day between monday and monday + 6 or d.day = public.ada_date(f.ahead)))),
    'days', (select coalesce(jsonb_object_agg(d.day, jsonb_build_object('minutes', d.minutes, 'tasks', d.tasks, 'scrolls', d.scrolls,
                                                                        'points', public.ada_points(d.minutes, d.tasks, d.scrolls))), '{}')
               from public.ada_days d where d.user_id = me and d.day between monday - 7 and own));  -- only my own, to compare me with myself
end $$;

-- Turns Friends on, or changes my name or the robot's messages.
create function public.ada_friends_set(name text, messages boolean, ahead integer) returns void
language plpgsql security definer set search_path = '' as $$
begin
  if auth.uid() is null then raise exception 'sign in first' using errcode = '42501'; end if;
  insert into public.ada_profiles as p (user_id, name, messages, ahead, code, since)
    values (auth.uid(), ada_friends_set.name, ada_friends_set.messages, ada_friends_set.ahead, public.ada_new_code(), public.ada_date(ada_friends_set.ahead))
    on conflict (user_id) do update set name = excluded.name, messages = excluded.messages, ahead = excluded.ahead;
end $$;

create function public.ada_friends_off() returns void
language plpgsql security definer set search_path = '' as $$
begin
  if auth.uid() is null then raise exception 'sign in first' using errcode = '42501'; end if;
  delete from public.ada_profiles where user_id = auth.uid();
end $$;

-- The old code stops working at once. My friends stay.
create function public.ada_friends_code() returns void
language plpgsql security definer set search_path = '' as $$
begin
  if auth.uid() is null then raise exception 'sign in first' using errcode = '42501'; end if;
  update public.ada_profiles set code = public.ada_new_code() where user_id = auth.uid();
end $$;

-- Hiding deletes this week's numbers. They come back from my laptops if I show myself again.
create function public.ada_friends_hide(hide boolean, ahead integer) returns void
language plpgsql security definer set search_path = '' as $$
declare
  me uuid := auth.uid(); monday date;
begin
  if me is null then raise exception 'sign in first' using errcode = '42501'; end if;
  update public.ada_profiles x set ahead = ada_friends_hide.ahead where x.user_id = me;  -- also keeps another laptop from reporting in between
  if not found then return; end if;
  monday := public.ada_monday(public.ada_date(ahead));
  if hide then
    insert into public.ada_hidden values (me, monday) on conflict do nothing;
    delete from public.ada_parts where user_id = me and day between monday and monday + 6;
    delete from public.ada_days where user_id = me and day between monday and monday + 6;
  else
    delete from public.ada_hidden where user_id = me and week = monday;
  end if;
end $$;

-- Sends a request to the person with this code. The answer never says if there is one: only if I have to wait after 10 tries in an hour.
create function public.ada_friends_ask(code text) returns jsonb
language plpgsql security definer set search_path = '' as $$
declare
  me uuid := auth.uid(); them uuid;
begin
  if me is null then raise exception 'sign in first' using errcode = '42501'; end if;
  perform 1 from public.ada_profiles where user_id = me for update;  -- my tries come one after the other
  if not found then raise exception 'friends is off'; end if;
  if (select count(*) from public.ada_tries where user_id = me and at > now() - interval '1 hour') >= 10 then return jsonb_build_object('wait', true); end if;
  insert into public.ada_tries values (me, now());
  select p.user_id into them from public.ada_profiles p where p.code = ada_friends_ask.code and p.user_id <> me;
  if them is not null
     and not exists (select 1 from public.ada_blocks where (who, whom) in ((me, them), (them, me)))
     and (select count(*) from public.ada_links where other = them and not accepted) < 20 then
    insert into public.ada_links (asker, other) values (me, them) on conflict do nothing;
  end if;
  return jsonb_build_object('wait', false);
end $$;

-- accept or no: a request to me. remove or block: a friend, block also a request to me. unblock: the id of a block.
-- An id that isn't mine does nothing and says nothing.
create function public.ada_friends_answer(id uuid, what text) returns jsonb
language plpgsql security definer set search_path = '' as $$
declare
  me uuid := auth.uid(); l public.ada_links; them uuid;
begin
  if me is null then raise exception 'sign in first' using errcode = '42501'; end if;
  if what = 'unblock' then
    delete from public.ada_blocks b where b.id = ada_friends_answer.id and b.who = me;
    return jsonb_build_object('full', false);
  end if;
  select * into l from public.ada_links x where x.id = ada_friends_answer.id and (x.other = me or x.asker = me and x.accepted);
  if l.id is null then return jsonb_build_object('full', false); end if;
  them := case when l.asker = me then l.other else l.asker end;
  perform 1 from public.ada_profiles where user_id in (me, them) order by user_id for update;  -- both, always in the same order

  if what = 'accept' and l.other = me and not l.accepted then
    if exists (select 1 from unnest(array[me, them]) one where
        (select count(*) from public.ada_links x where one in (x.asker, x.other) and x.accepted) >= 20) then return jsonb_build_object('full', true); end if;
    update public.ada_links x set accepted = true where x.id = l.id
      and not exists (select 1 from public.ada_blocks where (who, whom) in ((me, them), (them, me)));
  elsif what = 'no' and not l.accepted or what = 'remove' and l.accepted then
    delete from public.ada_links x where x.id = l.id;
  elsif what = 'block' then
    insert into public.ada_blocks (who, whom, name) select me, them, p.name from public.ada_profiles p where p.user_id = them on conflict do nothing;
    delete from public.ada_links x where them in (x.asker, x.other) and me in (x.asker, x.other);
  end if;
  return jsonb_build_object('full', false);
end $$;

-- What one of my laptops counted: [{day, studied (360 hex digits, one bit for each minute), tasks, scrolls}]. It replaces what the same laptop sent before.
create function public.ada_friends_report(laptop text, days jsonb, ahead integer) returns void
language plpgsql security definer set search_path = '' as $$
declare
  me uuid := auth.uid(); p public.ada_profiles; own date; one jsonb; d date; taken date[] := '{}';
begin
  if me is null then raise exception 'sign in first' using errcode = '42501'; end if;
  if jsonb_typeof(days) <> 'array' or jsonb_array_length(days) > 8 then raise exception 'too much at once' using errcode = '22023'; end if;
  update public.ada_profiles x set ahead = ada_friends_report.ahead where x.user_id = me returning * into p;  -- my laptops come one after the other
  if p.user_id is null then return; end if;
  own := public.ada_date(p.ahead);
  for one in select * from jsonb_array_elements(days) loop
    d := (one->>'day')::date;
    if length(one->>'studied') <> 360 or one->>'studied' !~ '^[0-9a-f]+$' then raise exception 'not a day' using errcode = '22023'; end if;
    continue when d is null or d > own or d < own - 7 or d < p.since or public.ada_is_hidden(me, d);
    insert into public.ada_parts values (me, d, laptop, ('x' || (one->>'studied'))::bit(1440), (one->>'tasks')::integer, (one->>'scrolls')::integer)
      on conflict on constraint ada_parts_pkey do update set studied = excluded.studied, tasks = excluded.tasks, scrolls = excluded.scrolls;
    taken := taken || d;
  end loop;
  if (select max(n) from (select count(*) as n from public.ada_parts where user_id = me group by day) x) > 10 then raise exception 'too many laptops' using errcode = '54000'; end if;
  insert into public.ada_days
    select me, x.day, bit_count(bit_or(x.studied)), max(x.tasks), sum(x.scrolls) from public.ada_parts x where x.user_id = me and x.day = any(taken) group by x.day
    on conflict (user_id, day) do update set minutes = excluded.minutes, tasks = excluded.tasks, scrolls = excluded.scrolls;
end $$;

-- May the robot say something about friends now? True once a day, for all my laptops together.
create function public.ada_friends_tell(ahead integer) returns boolean
language plpgsql security definer set search_path = '' as $$
declare
  own date := public.ada_date(ahead);
begin
  if auth.uid() is null then raise exception 'sign in first' using errcode = '42501'; end if;
  update public.ada_profiles set told = own where user_id = auth.uid() and messages and (told is null or told < own) and not public.ada_is_hidden(user_id, own);
  return found;
end $$;

-- "Delete the online copy" now takes Friends with it. The rest is as in sync.sql.
create or replace function public.ada_delete() returns void
language plpgsql security definer set search_path = '' as $$
begin
  if auth.uid() is null then raise exception 'sign in first' using errcode = '42501'; end if;
  delete from public.ada_profiles where user_id = auth.uid();
  delete from public.ada_items where user_id = auth.uid();
  update public.ada_people set epoch = gen_random_uuid() where user_id = auth.uid();
end $$;

revoke execute on function public.ada_points(integer, integer, integer), public.ada_date(integer), public.ada_monday(date), public.ada_is_hidden(uuid, date),
  public.ada_new_code(), public.ada_friends_tidy(), public.ada_friends_line(uuid, date) from public, anon, authenticated;
revoke execute on function public.ada_friends(integer), public.ada_friends_set(text, boolean, integer), public.ada_friends_off(), public.ada_friends_code(),
  public.ada_friends_hide(boolean, integer), public.ada_friends_ask(text), public.ada_friends_answer(uuid, text), public.ada_friends_report(text, jsonb, integer),
  public.ada_friends_tell(integer) from public, anon;
grant execute on function public.ada_friends(integer), public.ada_friends_set(text, boolean, integer), public.ada_friends_off(), public.ada_friends_code(),
  public.ada_friends_hide(boolean, integer), public.ada_friends_ask(text), public.ada_friends_answer(uuid, text), public.ada_friends_report(text, jsonb, integer),
  public.ada_friends_tell(integer) to authenticated;

commit;
