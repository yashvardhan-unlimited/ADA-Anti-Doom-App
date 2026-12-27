# One ADA on all devices: the plan

**A smaller version is built:** tasks, goals and settings on several laptops, each person with a Supabase project of their own. See [sync.md](sync.md). It has one table and signs in with email and password.

The rest of this page is **not built**. It is the bigger plan for sharing one account between the Windows app, the website and a later [Android app](android-plan.md). It uses [Supabase](https://supabase.com): a sign-in and a Postgres database, with a free plan.

The SQL below was run in a small local Postgres (PGlite) with 46 checks: strangers, signed-out visitors, old changes, wrong clocks, both delete buttons. It has **not** run in Supabase yet.

## The rules

1. **Off until I turn it on.** ADA works without an account, as today. After signing in there is one more switch, "Sync my timetable", with the lists below beside it.
2. **Local first.** Each device keeps everything itself and never waits for the internet. Sync runs in the background, and if it fails, nothing else notices.
3. **The newest change wins,** for each task, goal and setting. A deletion is a change too.
4. **No device can shorten a lock.** Here the later end wins, and not the newer change. Otherwise the phone could open the feed that the laptop has locked.
5. **A missed task is moved once,** by the first device that says so.

## What is synced, and what never is

| Synced | Never leaves the device |
|---|---|
| Tasks with their times, notes and links | Video titles, channels and ids |
| Goals and things to keep in mind | Names of apps and websites, also those in the Guard's own limits |
| Settings: name, language, free hours, scroll limit, lock length, look | The Sarvam key |
| The current task (its id, or the words typed for it) | Recordings, voice files, and the recorded voice's number |
| The time of each scroll, without what was seen. Deleted after 7 days | Window titles, study history in detail, the log |
| When the lock ends | Alarms and the robot: they belong to one device |
| Totals for each day: study time, scrolls, minutes for each of the 8 types such as "games" | |

**To say clearly before someone signs in:** the data is encrypted on its way and on Supabase's disks, but whoever runs the project (Yash) could read it in the dashboard. A task's name, notes and link can be private. Hiding them from Yash too would need end-to-end encryption with a password that nobody can reset. That is a later step.

## How it works

- **The sign-in is Google's,** in the normal browser. Supabase's own emails go only to members of the project, 2 an hour, so sign-in by email would need a mail service first.
- **On Windows,** ADA opens the browser with a PKCE sign-in and gets the answer at `http://127.0.0.1:8765/auth`. The refresh token goes into Windows Credential Manager, like the Sarvam key.
- **Each change goes into an outbox** on the device, in the same save as the change itself. So nothing is lost if ADA closes.
- **When:** 2 seconds after a change, once a minute while ADA is open, and after the laptop wakes up. After an error it waits longer each time, up to 15 minutes.
- **One round,** always in this order:
  1. Read `accounts`: my `epoch` and the newest number `rev`.
  2. If `epoch` is higher than the one I know, someone pressed "Delete my online data". Turn sync off here, keep the local data, and say so.
  3. Read every row with a `rev` above the last one I saw, and take it if it is newer than mine.
  4. Send the outbox as upserts. If a row doesn't come back, a newer one was there, and the next round fetches it.
- **`rev` is a counter that the database keeps for each person.** Clocks can be wrong, so they only decide which change is newer, never what was already read. A change from the future counts as "now".
- **A task and its places on the timetable are one row.** So a task can't come from one device and its time from another.

### Why a missed task isn't moved twice

Each device sees that a block was missed, and would rearrange it. Before that it adds a row to `moves` with the id of the missed block. That id is the same everywhere, and only the first row is accepted.

- **It was accepted:** rearrange, and send the result.
- **It wasn't:** another device did it. Do nothing and take its result.
- **No internet:** rearrange locally at once, because ADA must work offline. Later the row is sent first. If another device was faster, ADA puts its own move of that task back and takes theirs. A change that *I* made by hand after that is newer, so it stays.

If two devices put different tasks at the same time, the device that sees it runs ADA's normal rule for overlaps, with a row in `moves` for the later block.

## The database

Paste this into the SQL Editor once. It is one piece, so either all of it works or nothing changes.

```sql
begin;

-- 1. One row for each person. Only the database writes it.
create table public.accounts (
  user_id uuid primary key references auth.users on delete cascade,
  epoch   int    not null default 1,   -- goes up with "Delete my online data"
  rev     bigint not null default 0    -- goes up with every change
);

-- 2. The data. epoch, rev and changed_at are explained above.
create table public.tasks (            -- a task together with its places on the timetable
  user_id uuid not null default auth.uid() references auth.users on delete cascade,
  id text not null check (id ~ '^[0-9a-f]{12}$'),
  data jsonb check (pg_column_size(data) < 20000),   -- null once it is deleted
  deleted boolean not null default false,
  changed_at timestamptz not null, epoch int not null, rev bigint not null default 0,
  primary key (user_id, id));

create table public.goals (
  user_id uuid not null default auth.uid() references auth.users on delete cascade,
  id text not null check (id ~ '^[0-9a-f]{12}$'),
  data jsonb check (pg_column_size(data) < 4000),
  deleted boolean not null default false,
  changed_at timestamptz not null, epoch int not null, rev bigint not null default 0,
  primary key (user_id, id));

create table public.settings (         -- one row for each setting, so two devices can change different ones
  user_id uuid not null default auth.uid() references auth.users on delete cascade,
  id text not null check (id in ('name', 'language', 'voice', 'weekday', 'weekend', 'gap', 'scrolls', 'lock_minutes', 'theme', 'accent', 'current_task')),
  data jsonb check (pg_column_size(data) < 4000),
  deleted boolean not null default false,
  changed_at timestamptz not null, epoch int not null, rev bigint not null default 0,
  primary key (user_id, id));

create table public.scrolls (          -- only that I scrolled, never what I saw
  user_id uuid not null default auth.uid() references auth.users on delete cascade,
  id uuid not null, device uuid not null, at timestamptz not null,
  changed_at timestamptz not null, epoch int not null, rev bigint not null default 0,
  primary key (user_id, id));

create table public.locks (            -- one row: when the feed opens again, on every device
  user_id uuid primary key default auth.uid() references auth.users on delete cascade,
  until timestamptz not null,
  changed_at timestamptz not null, epoch int not null, rev bigint not null default 0);

create table public.days (             -- each device writes its own row, and the apps add them up
  user_id uuid not null default auth.uid() references auth.users on delete cascade,
  device uuid not null, day date not null,
  study_seconds int not null default 0 check (study_seconds between 0 and 90000),
  scrolls int not null default 0 check (scrolls >= 0),
  seconds_by_type jsonb not null default '{}',
  changed_at timestamptz not null, epoch int not null, rev bigint not null default 0,
  primary key (user_id, device, day),
  -- an app's name can't get in here, not even by mistake
  check (seconds_by_type - array['study', 'work', 'social', 'chat', 'music', 'games', 'movies', 'other'] = '{}'::jsonb));

create table public.moves (            -- who rearranged a missed block. The first device wins
  user_id uuid not null default auth.uid() references auth.users on delete cascade,
  block text not null check (block ~ '^[0-9a-f]{12}$'), device uuid not null,
  changed_at timestamptz not null, epoch int not null, rev bigint not null default 0,
  primary key (user_id, block));

-- 3. Every change goes through this: newest wins, and each one gets the next number.
create function public.before_change() returns trigger
language plpgsql security definer set search_path = '' as $$
declare mine public.accounts;
begin
  if new.user_id is distinct from auth.uid() then raise exception 'not yours' using errcode = '42501'; end if;
  insert into public.accounts (user_id) values (new.user_id) on conflict do nothing;
  select * into mine from public.accounts where user_id = new.user_id for update;  -- one change after the other
  if new.epoch <> mine.epoch then raise exception 'this data was deleted online' using errcode = 'P0001'; end if;
  new.changed_at := least(new.changed_at, now() + interval '1 minute');  -- a clock that is wrong can't win forever
  if tg_table_name = 'locks' then
    new.until := least(new.until, now() + interval '4 hours');
    if tg_op = 'UPDATE' then new.until := greatest(new.until, old.until); end if;  -- no device can shorten a lock
  elsif tg_op = 'UPDATE' and new.changed_at <= old.changed_at then
    return null;  -- the one that is here is newer
  end if;
  if tg_table_name = 'scrolls' then  -- the limit only needs the last hour
    delete from public.scrolls where user_id = new.user_id and at < now() - interval '7 days';
  end if;
  update public.accounts set rev = rev + 1 where user_id = new.user_id returning rev into new.rev;
  return new;
end $$;

-- 4. The same rules for every table: only my own rows, and only when I am signed in.
do $$
declare t text;
begin
  foreach t in array array['tasks', 'goals', 'settings', 'scrolls', 'locks', 'days', 'moves'] loop
    execute format('alter table public.%I enable row level security', t);
    execute format('revoke all on public.%I from anon, authenticated', t);
    execute format('create policy "my own rows: read" on public.%I for select to authenticated using ((select auth.uid()) = user_id)', t);
    execute format('create policy "my own rows: add" on public.%I for insert to authenticated with check ((select auth.uid()) = user_id)', t);
    execute format('grant select, insert on public.%I to authenticated', t);
    if t not in ('scrolls', 'moves') then  -- those two are only added, never changed
      execute format('create policy "my own rows: change" on public.%I for update to authenticated using ((select auth.uid()) = user_id) with check ((select auth.uid()) = user_id)', t);
      execute format('grant update on public.%I to authenticated', t);
    end if;
    execute format('create trigger before_change before insert or update on public.%I for each row execute function public.before_change()', t);
    execute format('create index on public.%I (user_id, rev)', t);
  end loop;
end $$;
alter table public.accounts enable row level security;
revoke all on public.accounts from anon, authenticated;
grant select on public.accounts to authenticated;
create policy "my own account" on public.accounts for select to authenticated using ((select auth.uid()) = user_id);

-- 5. The two delete buttons. They can only ever reach the person who is signed in.
create function public.delete_my_online_data() returns void
language plpgsql security definer set search_path = '' as $$
declare me uuid := auth.uid(); t text;
begin
  if me is null then raise exception 'sign in first' using errcode = '42501'; end if;
  insert into public.accounts (user_id) values (me) on conflict do nothing;
  update public.accounts set epoch = epoch + 1, rev = rev + 1 where user_id = me;
  foreach t in array array['tasks', 'goals', 'settings', 'scrolls', 'locks', 'days', 'moves'] loop
    execute format('delete from public.%I where user_id = $1', t) using me;
  end loop;
end $$;

create function public.delete_my_account() returns void
language plpgsql security definer set search_path = '' as $$
begin
  if auth.uid() is null then raise exception 'sign in first' using errcode = '42501'; end if;
  delete from auth.users where id = auth.uid();  -- every table above follows by itself
end $$;

revoke execute on function public.before_change(), public.delete_my_online_data(), public.delete_my_account() from public, anon, authenticated;
grant execute on function public.delete_my_online_data(), public.delete_my_account() to authenticated;

commit;
```

**What protects each table**

| | Signed out | Signed in |
|---|---|---|
| Read | nothing | only my own rows |
| Add and change | nothing | only my own rows |
| Delete directly | nothing | nothing. Deleting a task marks it, or an old device would bring it back |
| `accounts` | nothing | only read my own |

**"Delete my online data"** calls `delete_my_online_data()`. It empties all seven tables and raises `epoch`, so a phone that was off for a month can't send the old data again. The data on each device stays.

**"Delete my account"** calls `delete_my_account()`. The person and every row go. Devices keep their own data and sign out. A sign-in that is still open can last up to an hour, but it can't write anything, because the person is gone.

Both buttons ask once more, and say what stays on the device.

## Steps for Yash (about 40 minutes)

1. **Make the project.** Sign up at https://supabase.com, click **New project**, name `ada`, region **South Asia (Mumbai)**, plan **Free**. Keep the database password in a password manager. ADA never needs it.
2. **Close the door first.** In the project's **Data API** settings, turn **Automatically expose new tables** off. The SQL above opens exactly what is needed.
3. **Make the tables.** Open **SQL Editor**, paste the whole SQL, press **Run**. Then open **Advisors → Security**. It should show no table without row-level security.
4. **Google's part.** In the [Google Cloud console](https://console.cloud.google.com/auth/clients), make a project `ADA`, fill in the consent screen (only email and profile), and create an OAuth client of type **Web application**. As the redirect address, take the one that Supabase shows under **Authentication → Sign In / Providers → Google**.
5. **Connect them.** Paste the client ID and client secret there in Supabase, and nowhere else.
6. **Allowed addresses.** Under **Authentication → URL Configuration**, add `http://127.0.0.1:8765/auth` and the address of the website.
7. **Copy two things for the apps** from **Settings → API Keys**: the project's address and the **publishable** key (`sb_publishable_...`). Both may be public.
   **Never** copy the **secret** key (`sb_secret_...`) into ADA, GitHub or a chat. It ignores all the rules above. The older `anon` and `service_role` keys end in early 2027, so don't use them.
8. **Try it with two Google accounts.** Neither may see the other's tasks.

**Good to know:** a free project is paused after about a week without use, and you wake it in the dashboard. ADA goes on without it meanwhile.

## Building it later, in this order

1. `changed_at`, a mark for deleted rows and the outbox in ADA's own database, as upgrade 2 in `backend/store.py`. Useful tests: two stores and a pretend server.
2. Sign in and out, and the switch. Nothing is sent yet.
3. Tasks, goals and settings. Then the two delete buttons. **Before anything else is synced, both must work.**
4. `moves`, with a test where two devices miss the same task, online and offline.
5. Scrolls, lock and daily totals.
6. The website: the same sign-in. Without it, the page stays as it is and keeps nothing.
7. PRIVACY.md and the screen before signing in: the two lists above, word for word.

**Where this was checked:** Supabase's docs on [API keys](https://supabase.com/docs/guides/getting-started/api-keys), [grants](https://supabase.com/docs/guides/api/securing-your-api), [row-level security](https://supabase.com/docs/guides/database/postgres/row-level-security), [emails](https://supabase.com/docs/guides/auth/auth-smtp), [Google sign-in](https://supabase.com/docs/guides/auth/social-login/auth-google) and [pausing](https://supabase.com/docs/guides/platform/free-project-pausing), on 27 December 2026.
