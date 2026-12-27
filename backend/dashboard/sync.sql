-- ADA's online copy, for one or more people. Paste all of it into Supabase's SQL Editor once and press Run.
-- Nobody can reach the tables directly. The two functions at the end only ever touch the rows of the person who is signed in.
begin;

create table public.ada_people (
  user_id uuid primary key references auth.users on delete cascade,
  epoch   uuid not null default gen_random_uuid()  -- another one after "Delete the online copy", so that old laptops notice it
);

create sequence public.ada_rev;

create table public.ada_items (
  user_id    uuid not null references auth.users on delete cascade,
  kind       text not null check (kind in ('task', 'goal', 'setting')),
  id         text not null check (id ~ '^[0-9a-z_]{1,40}$'),
  data       jsonb check (pg_column_size(data) < 100000),  -- null: deleted
  changed_at double precision not null,
  rev        bigint not null,                              -- goes up with every change
  primary key (user_id, kind, id)
);
create index on public.ada_items (user_id, rev);

alter table public.ada_people enable row level security;
alter table public.ada_items enable row level security;
revoke all on public.ada_people, public.ada_items from public, anon, authenticated;
revoke all on sequence public.ada_rev from public, anon, authenticated;

-- What is new since my last visit, and my own changes. A change counts only if I knew the newest version ("rev") of that row.
create function public.ada_sync(since bigint, known uuid, changes jsonb) returns jsonb
language plpgsql security definer set search_path = '' as $$
declare
  me uuid := auth.uid(); mine uuid; found jsonb; saved jsonb := '[]'; one jsonb; old bigint; new_rev bigint;
begin
  if me is null then raise exception 'sign in first' using errcode = '42501'; end if;
  if jsonb_typeof(changes) <> 'array' or jsonb_array_length(changes) > 500 then raise exception 'too much at once' using errcode = '22023'; end if;
  insert into public.ada_people (user_id) values (me) on conflict do nothing;
  select epoch into mine from public.ada_people where user_id = me for update;  -- my laptops come one after the other
  if known is not null and known <> mine then return jsonb_build_object('gone', true); end if;

  select coalesce(jsonb_agg(jsonb_build_object('kind', kind, 'id', id, 'data', data, 'changed_at', changed_at, 'rev', rev) order by rev), '[]')
    into found from public.ada_items where user_id = me and rev > since;

  for one in select * from jsonb_array_elements(changes) loop
    old := (select rev from public.ada_items where user_id = me and kind = one->>'kind' and id = one->>'id');
    if coalesce(old, 0) = (one->>'rev')::bigint then
      new_rev := nextval('public.ada_rev');
      insert into public.ada_items (user_id, kind, id, data, changed_at, rev)
        values (me, one->>'kind', one->>'id', nullif(one->'data', 'null'::jsonb), (one->>'changed_at')::double precision, new_rev)
        on conflict (user_id, kind, id) do update set data = excluded.data, changed_at = excluded.changed_at, rev = excluded.rev;
      saved := saved || jsonb_build_object('kind', one->>'kind', 'id', one->>'id', 'rev', new_rev);
    end if;
  end loop;
  if (select count(*) from public.ada_items where user_id = me) > 10000 then raise exception 'too many rows' using errcode = '54000'; end if;
  return jsonb_build_object('epoch', mine, 'rows', found, 'saved', saved);
end $$;

create function public.ada_delete() returns void
language plpgsql security definer set search_path = '' as $$
begin
  if auth.uid() is null then raise exception 'sign in first' using errcode = '42501'; end if;
  delete from public.ada_items where user_id = auth.uid();
  update public.ada_people set epoch = gen_random_uuid() where user_id = auth.uid();
end $$;

revoke execute on function public.ada_sync(bigint, uuid, jsonb), public.ada_delete() from public, anon;
grant execute on function public.ada_sync(bigint, uuid, jsonb), public.ada_delete() to authenticated;

commit;
