// friends.sql in a real Postgres (PGlite), with the same open default rights as Supabase. A friend, a stranger and a blocked person try things.
// It needs `npm install --no-save @electric-sql/pglite@0.6.4`. Without that it is skipped, except on GitHub.
import test from 'node:test';
import assert from 'node:assert/strict';
import fs from 'node:fs';

let PGlite;
try { ({ PGlite } = await import(process.env.PGLITE || '@electric-sql/pglite')); } catch (error) { if (process.env.CI) throw error; }
const options = { skip: !PGlite && 'PGlite is not installed' };
const read = (name) => fs.readFileSync(new URL(`../backend/dashboard/${name}.sql`, import.meta.url), 'utf8');
const TABLES = ['profiles', 'links', 'blocks', 'parts', 'days', 'hidden', 'tries'].map((name) => `public.ada_${name}`);
const IST = 330;

/** The database as Supabase has it after the three files. Only the clock is a pretend one, so that a test can change the day. */
async function setUp() {
  const db = new PGlite();
  await db.exec(`create role anon nologin; create role authenticated nologin; create schema auth;
    create table auth.users (id uuid primary key default gen_random_uuid(), email text unique);
    create function auth.uid() returns uuid language sql stable as $$ select nullif(current_setting('request.sub', true), '')::uuid $$;
    grant usage on schema auth, public to anon, authenticated; grant execute on function auth.uid() to anon, authenticated;
    alter default privileges in schema public grant all on tables to anon, authenticated;
    alter default privileges in schema public grant all on sequences to anon, authenticated;
    alter default privileges in schema public grant all on functions to anon, authenticated;
    create table public.test_clock (at timestamptz); insert into public.test_clock values ('2026-12-30T06:00Z');
    create function public.test_now() returns timestamptz language sql stable security definer as $$ select at from public.test_clock $$;`);
  await db.exec(read('sync')); await db.exec(read('accounts'));
  await db.exec(read('friends').replaceAll('now()', 'public.test_now()'));
  return db;
}
let first;
let last;   // only one is open besides the first, or the memory runs out
test.after(async () => { await last?.close(); await (await first)?.close(); });
async function room(names = ['me', 'friend', 'stranger', 'blocked']) {
  await last?.close();
  const db = last = await (await (first ??= setUp())).clone(), ids = {};
  /** Asks as this person. Gives the rows, or the error code. */
  const ask = async (who, query, values = [], role = who ? 'authenticated' : 'anon') => {
    try {
      return await db.transaction(async (t) => {
        await t.query(`select set_config('request.sub', $1, true)`, [ids[who] || '']);
        await t.exec(`set local role ${role}`);
        return (await t.query(query, values)).rows;
      });
    } catch (error) { if (process.env.SHOW) console.log(error.code, error.message); return error.code; }
  };
  const call = async (who, name, ...values) => {
    const rows = await ask(who, `select public.ada_friends${name && '_' + name}(${values.map((_, n) => `$${n + 1}`)}) as x`, values.map((v) => (typeof v === 'object' ? JSON.stringify(v) : v)));
    return typeof rows === 'string' ? rows : rows[0].x;
  };
  const add = async (name) => {
    ids[name] = (await db.query('insert into auth.users (email) values ($1) returning id', [`${name}@example.com`])).rows[0].id;
    await ask(name, `select public.ada_sync(0, null, '[]')`);
  };
  for (const name of names) { await add(name); await call(name, 'set', name, true, IST); }
  const look = (who, ahead = IST) => call(who, '', ahead);
  const request = async (who, whom) => call(who, 'ask', (await look(whom)).code);
  const answer = async (who, name, what, list) => call(who, 'answer', (await look(who))[list].find((one) => one.name === name).id, what);
  const befriend = async (a, b) => { await request(a, b); await answer(b, a, 'accept', 'asks'); };
  const at = (time) => db.query('update public.test_clock set at = $1', [time]);
  const report = (who, days, laptop = 'aaaaaa', ahead = IST) => call(who, 'report', laptop, days, ahead);
  return { db, ids, ask, call, add, look, request, answer, befriend, at, report };
}
/** Minutes [from, to) of a day, as ADA sends them. */
const day = (date, minutes = 0, tasks = 0, scrolls = 0, from = 600) => {
  const bits = Array.from({ length: 1440 }, (_, n) => (n >= from && n < from + minutes ? '1' : '0')).join('');
  return { day: date, studied: bits.match(/.{4}/g).map((four) => parseInt(four, 2).toString(16)).join(''), tasks, scrolls };
};
const names = (found) => found.board.map((one) => one.name).sort();

test('the setup text also runs with the real clock, and twice does no harm', options, async () => {
  const r = await room([]);
  assert.equal(await r.db.exec(read('friends')).then(() => 'fine', (e) => e.code), '42P07');   // "exists already", and nothing changed
  await r.db.exec('rollback');
  const other = new PGlite();
  await other.exec(`create role anon; create role authenticated; create schema auth; create table auth.users (id uuid primary key); create function auth.uid() returns uuid language sql as 'select null::uuid'`);
  for (const name of ['sync', 'accounts', 'friends']) await other.exec(read(name));
  await other.close();
});

test('nobody reaches a table or a helper directly', options, async () => {
  const r = await room();
  await r.befriend('me', 'friend');
  await r.report('me', [day('2026-12-30', 60, 1, 3)]);
  for (const who of ['friend', 'stranger', '']) {
    for (const table of TABLES) {
      assert.equal(await r.ask(who, `select * from ${table}`), '42501', `${who} reads ${table}`);
      assert.equal(await r.ask(who, `delete from ${table}`), '42501', `${who} deletes ${table}`);
    }
    assert.equal(await r.ask(who, `update public.ada_days set minutes = 1`), '42501');
    assert.equal(await r.ask(who, `insert into public.ada_days values ($1, '2026-12-30', 999, 9, 0)`, [r.ids.me]), '42501');
    for (const helper of [`ada_points(1, 1, 1)`, `ada_date(0)`, `ada_monday('2026-12-30')`, `ada_is_hidden('${r.ids.me}', '2026-12-30')`, `ada_new_code()`, `ada_friends_tidy()`, `ada_friends_line('${r.ids.me}', '2026-12-28')`]) {
      assert.equal(await r.ask(who, `select public.${helper}`), '42501', `${who || 'signed out'} calls ${helper}`);
    }
  }
  const open = await r.db.query(`select relname from pg_class where relnamespace = 'public'::regnamespace and relname like 'ada%' and relkind = 'r' and not relrowsecurity`);
  assert.deepEqual(open.rows, []);
});

test('signed out: nothing works, with either role', options, async () => {
  const r = await room([]);
  const calls = [['', 0], ['set', 'Yash', true, 0], ['off'], ['code'], ['hide', true, 0], ['ask', 'ABCDEFGHJK'], ['answer', '00000000-0000-0000-0000-000000000000', 'accept'], ['report', 'aaaaaa', [], 0], ['tell', 0]];
  for (const [name, ...values] of calls) assert.equal(await r.call('', name, ...values), '42501', name);
  for (const role of ['authenticated', 'anon']) assert.equal(await r.ask('', 'select public.ada_friends(0)', [], role), '42501');
});

test('friends need an ADA account that syncs, and a proper name', options, async () => {
  const r = await room(['me']);
  r.ids.new = (await r.db.query(`insert into auth.users (email) values ('new@example.com') returning id`)).rows[0].id;
  assert.equal(await r.call('new', 'set', 'New', true, 0), '23503');
  for (const bad of ['a', '', 'x'.repeat(21), 'me@example.com', 'a\u202eb', 'a\nb', 'a\u200bb']) assert.equal(await r.call('me', 'set', bad, true, 0), '23514', JSON.stringify(bad));
  for (const good of ['Yash', 'यश गुप्ता', 'ക്ഷ\u200d', 'Asha 🚀']) assert.equal(await r.call('me', 'set', good, true, 0), '');
});

test('a request counts only after the other person accepts', options, async () => {
  const r = await room();
  await r.report('friend', [day('2026-12-30', 60)]);
  assert.deepEqual(await r.request('me', 'friend'), { wait: false });
  const mine = await r.look('me');
  assert.deepEqual([mine.board, mine.friends, mine.asks], [[], [], []]);                       // not even that the request exists
  assert.deepEqual((await r.look('friend')).asks.map((one) => one.name), ['me']);
  const { id } = (await r.look('friend')).asks[0];
  for (const who of ['me', 'stranger']) {                                                      // nobody accepts for someone else, not even with the id
    for (const what of ['accept', 'no', 'remove', 'block']) await r.call(who, 'answer', id, what);
  }
  assert.equal((await r.look('friend')).asks.length, 1);
  assert.equal((await r.look('me')).friends.length, 0);
  await r.answer('friend', 'me', 'accept', 'asks');
  assert.deepEqual(names(await r.look('me')), ['friend']);
  await r.request('stranger', 'friend');
  await r.answer('friend', 'stranger', 'no', 'asks');
  assert.deepEqual((await r.look('friend')).asks, []);
  assert.deepEqual((await r.look('stranger')).friends, []);
});

test('a friend sees the five numbers and nothing else', options, async () => {
  const r = await room();
  await r.befriend('me', 'friend');
  await r.report('me', [day('2026-12-29', 30, 0, 4), day('2026-12-30', 60, 2, 12)]);           // the 29th is before I turned it on
  const [line] = (await r.look('friend')).board;
  const { id, ...seen } = line;
  assert.deepEqual(seen, { name: 'me', streak: 1, today: { minutes: 60, tasks: 2, scrolls: 12 }, week: { minutes: 60, tasks: 2, scrolls: 12, points: 96 } });
  const all = JSON.stringify(await r.look('friend'));
  for (const secret of [r.ids.me, r.ids.friend, 'example.com', 'aaaaaa', (await r.look('me')).code]) assert.ok(!all.includes(secret), secret);
});

test('a stranger learns nothing: not from codes, ids or names', options, async () => {
  const r = await room();
  await r.befriend('me', 'friend');
  await r.report('me', [day('2026-12-30', 60)]);
  const right = await r.request('stranger', 'me'), wrong = await r.call('stranger', 'ask', 'ZZZZZZZZZZ');
  assert.deepEqual(right, wrong);
  await r.answer('me', 'stranger', 'block', 'asks');
  assert.deepEqual(await r.request('stranger', 'me'), wrong);                                   // blocked sounds the same too
  const link = (await r.look('friend')).friends[0].id;
  for (const what of ['accept', 'no', 'remove', 'block', 'unblock']) {
    assert.deepEqual(await r.call('stranger', 'answer', link, what), await r.call('stranger', 'answer', '00000000-0000-0000-0000-000000000000', what));
  }
  assert.deepEqual(names(await r.look('friend')), ['me']);                                      // and none of it did anything
  const { on, board, friends, asks, blocked } = await r.look('stranger');
  assert.deepEqual({ on, board, friends, asks, blocked }, { on: true, board: [], friends: [], asks: [], blocked: [] });
});

test('nobody can report for someone else', options, async () => {
  const r = await room();
  await r.befriend('me', 'friend');
  await r.report('me', [day('2026-12-30', 60)]);
  await r.report('friend', [day('2026-12-30', 10, 0, 500)]);                                    // the same laptop id on purpose
  assert.deepEqual((await r.look('friend')).board[0].today, { minutes: 60, tasks: 0, scrolls: 0 });
  assert.equal((await r.look('friend')).me.today.minutes, 10);
});

test('remove works at once, for both', options, async () => {
  const r = await room();
  await r.befriend('me', 'friend');
  for (const who of ['me', 'friend']) await r.report(who, [day('2026-12-30', 60)]);
  await r.answer('me', 'friend', 'remove', 'friends');
  for (const who of ['me', 'friend']) assert.deepEqual([(await r.look(who)).board, (await r.look(who)).friends], [[], []]);
  await r.request('friend', 'me');
  assert.equal((await r.look('me')).asks.length, 1);                                            // removed isn't blocked
});

test('block works at once and stays, also if the other person starts again', options, async () => {
  const r = await room();
  await r.befriend('me', 'blocked');
  await r.report('me', [day('2026-12-30', 60)]);
  await r.answer('me', 'blocked', 'block', 'friends');
  assert.deepEqual([(await r.look('blocked')).board, (await r.look('blocked')).friends, (await r.look('blocked')).blocked], [[], [], []]);
  await r.request('blocked', 'me');
  await r.call('blocked', 'off');
  await r.call('blocked', 'set', 'someone new', true, IST);
  await r.request('blocked', 'me');
  await r.request('me', 'blocked');
  assert.deepEqual([(await r.look('me')).asks, (await r.look('blocked')).asks], [[], []]);
  assert.deepEqual((await r.look('me')).blocked.map((one) => one.name), ['blocked']);           // the name that I knew, not the new one
  await r.call('blocked', 'answer', (await r.look('me')).blocked[0].id, 'unblock');             // only I can take it back
  assert.equal((await r.look('me')).blocked.length, 1);
  await r.answer('me', 'blocked', 'unblock', 'blocked');
  await r.request('blocked', 'me');
  assert.deepEqual((await r.look('me')).asks.map((one) => one.name), ['someone new']);
});

test('a request that was open before the block can not be accepted any more', options, async () => {
  const r = await room();
  await r.request('blocked', 'me');
  const { id } = (await r.look('me')).asks[0];
  await r.answer('me', 'blocked', 'block', 'asks');
  await r.call('me', 'answer', id, 'accept');
  assert.deepEqual((await r.look('me')).friends, []);
});

test('at most 20 friends, for both sides', options, async () => {
  const many = Array.from({ length: 21 }, (_, n) => `p${n}`);
  const r = await room(['me', ...many]);
  for (const name of many.slice(0, 20)) await r.befriend(name, 'me');
  assert.equal((await r.look('me')).friends.length, 20);
  await r.request('p20', 'me');
  assert.deepEqual(await r.answer('me', 'p20', 'accept', 'asks'), { full: true });
  await r.request('me', 'p20');                                                                 // already asked: nothing changes
  assert.deepEqual((await r.look('p20')).asks, []);
  await r.answer('me', 'p20', 'no', 'asks');
  await r.request('me', 'p20');
  assert.deepEqual(await r.answer('p20', 'me', 'accept', 'asks'), { full: true });              // I'm full, so p20 can't accept me either
  await r.answer('me', 'p3', 'remove', 'friends');
  assert.deepEqual(await r.answer('p20', 'me', 'accept', 'asks'), { full: false });
  assert.equal((await r.look('me')).friends.length, 20);
});

test('10 codes an hour, right or wrong, and starting again does not help', options, async () => {
  const r = await room();
  for (let n = 0; n < 9; n++) assert.deepEqual(await r.call('stranger', 'ask', `ZZZZZZZZZ${n}`), { wait: false });
  assert.deepEqual(await r.request('stranger', 'friend'), { wait: false });
  assert.deepEqual(await r.request('stranger', 'me'), { wait: true });
  await r.call('stranger', 'off'); await r.call('stranger', 'set', 'again', true, IST);
  assert.deepEqual(await r.request('stranger', 'me'), { wait: true });
  assert.deepEqual((await r.look('me')).asks, []);
  await r.at('2026-12-30T07:01Z');
  assert.deepEqual(await r.request('stranger', 'me'), { wait: false });
  assert.equal((await r.look('me')).asks.length, 1);
});

test('a new code: the old one stops working at once', options, async () => {
  const r = await room();
  const { code } = await r.look('me');
  assert.match(code, /^[2-9A-HJ-NP-Z]{10}$/);
  await r.call('me', 'code');
  assert.notEqual((await r.look('me')).code, code);
  assert.deepEqual(await r.call('stranger', 'ask', code), { wait: false });
  assert.deepEqual((await r.look('me')).asks, []);
  const codes = (await r.db.query('select public.ada_new_code() as c from generate_series(1, 2000)')).rows.map((one) => one.c);
  assert.equal(new Set(codes).size, 2000);
  assert.equal(new Set(codes.join('')).size, 32);
});

test('the score of a day', options, async () => {
  const r = await room([]);
  const points = async (...what) => (await r.db.query('select public.ada_points($1, $2, $3) as p', what)).rows[0].p;
  assert.equal(await points(100, 0, 0), 100);
  assert.equal(await points(361, 0, 0), 360);          // nobody wins by not sleeping
  assert.equal(await points(1440, 200, 0), 460);
  assert.equal(await points(0, 5, 0), 100);
  assert.equal(await points(0, 6, 0), 100);
  assert.equal(await points(50, 0, 10), 50);
  assert.equal(await points(50, 0, 11), 48);
  assert.equal(await points(10, 0, 400), 0);
});

test('the week adds up its days, so a bad day never eats a good one', options, async () => {
  const r = await room(['me']);
  await r.at('2026-12-28T06:00Z');
  await r.call('me', 'off'); await r.call('me', 'set', 'me', true, IST);
  await r.at('2026-12-30T06:00Z');
  await r.report('me', [day('2026-12-28', 400), day('2026-12-29', 10, 0, 300), day('2026-12-30', 30, 1)]);
  assert.deepEqual((await r.look('me')).me, { name: 'me', streak: 1, today: { minutes: 30, tasks: 1, scrolls: 0 }, week: { minutes: 440, tasks: 1, scrolls: 300, points: 410 } });
});

test('Monday starts a new week, and only I still see my last one', options, async () => {
  const r = await room();
  await r.befriend('me', 'friend');
  await r.report('me', [day('2026-12-30', 60, 1)]);
  await r.at('2027-01-03T18:29Z');                                                              // Sunday, 23:59 in India
  assert.equal((await r.look('friend')).board[0].week.points, 80);
  await r.at('2027-01-03T18:30Z');                                                              // Monday
  const mine = await r.look('me');
  assert.equal(mine.today, '2027-01-04');
  assert.equal(mine.me.week.points, 0);
  assert.deepEqual(mine.days, { '2026-12-30': { minutes: 60, tasks: 1, scrolls: 0, points: 80 } });
  assert.deepEqual((await r.look('friend')).board, []);
  assert.ok(!('days' in (await r.look('friend')).friends[0]));
});

test('time zones: everyone has their own date, and the week is that of the person who looks', options, async () => {
  const r = await room();
  await r.befriend('me', 'friend');
  await r.at('2027-01-01T06:00Z');
  const LA = -480;
  await r.look('friend', LA);
  await r.at('2027-01-04T03:00Z');                                                              // Monday 08:30 in India, Sunday 19:00 in Los Angeles
  await r.report('friend', [day('2027-01-03', 90)], 'bbbbbb', LA);
  await r.report('me', [day('2027-01-04', 20)]);
  assert.deepEqual((await r.look('me')).board.map((one) => [one.today.minutes, one.week.minutes]), [[90, 0]]);
  assert.deepEqual((await r.look('friend', LA)).board.map((one) => [one.today.minutes, one.week.minutes]), [[20, 0]]);
  await r.report('friend', [day('2027-01-04', 90)], 'bbbbbb', LA);                               // tomorrow, for them
  assert.equal((await r.look('friend', LA)).me.week.minutes, 90);
  for (const wrong of [900, -900]) assert.match(String(await r.look('friend', wrong)), /^23/);
});

test('two laptops: a minute counts once, tasks count once, scrolls add up', options, async () => {
  const r = await room(['me']);
  await r.report('me', [day('2026-12-30', 60, 3, 4, 600)], 'aaaaaa');
  await r.report('me', [day('2026-12-30', 60, 2, 5, 630)], 'bbbbbb');                           // 30 minutes at the same time
  assert.deepEqual((await r.look('me')).me.today, { minutes: 90, tasks: 3, scrolls: 9 });
  for (let n = 0; n < 3; n++) await r.report('me', [day('2026-12-30', 60, 3, 4, 600)], 'aaaaaa');  // the same again
  assert.deepEqual((await r.look('me')).me.today, { minutes: 90, tasks: 3, scrolls: 9 });
  await r.report('me', [day('2026-12-30', 10, 3, 4, 600)], 'aaaaaa');                           // I said that an app isn't for studying
  assert.equal((await r.look('me')).me.today.minutes, 70);
});

test('offline: a laptop can send the last 7 days later, and nothing older or in the future', options, async () => {
  const r = await room(['me']);
  await r.at('2027-01-08T06:00Z');
  await r.report('me', [day('2026-12-31', 50), day('2027-01-01', 60), day('2027-01-08', 5), day('2027-01-09', 70)]);
  const kept = (await r.db.query('select day::text, minutes from public.ada_days order by day')).rows;
  assert.deepEqual(kept, [{ day: '2027-01-01', minutes: 60 }, { day: '2027-01-08', minutes: 5 }]);
});

test('impossible numbers are refused, all or nothing', options, async () => {
  const r = await room(['me']);
  const good = day('2026-12-30', 60);
  for (const bad of [{ ...good, studied: 'f'.repeat(361) }, { ...good, studied: 'x'.repeat(360) }, { ...good, studied: null }, { ...good, tasks: -1 }, { ...good, tasks: 201 }, { ...good, scrolls: 5001 }, { ...good, scrolls: null }]) {
    assert.match(String(await r.report('me', [good, bad])), /^2/);
  }
  assert.match(String(await r.report('me', Array(9).fill(good))), /^2/);
  assert.match(String(await r.report('me', { a: 1 })), /^2/);
  assert.match(String(await r.report('me', [good], 'my laptop')), /^23/);
  assert.equal((await r.look('me')).me.today.minutes, 0);
  for (let n = 0; n < 10; n++) assert.equal(await r.report('me', [good], `00000${n}`), '');
  assert.equal(await r.report('me', [good], 'aaaaaa'), '54000');
});

test('hide me this week: at once, for both sides, until Monday', options, async () => {
  const r = await room();
  await r.at('2026-12-27T06:00Z');
  for (const who of ['me', 'friend']) { await r.call(who, 'off'); await r.call(who, 'set', who, true, IST); }
  await r.befriend('me', 'friend');
  for (const who of ['me', 'friend']) await r.report(who, [day('2026-12-27', 60)]);
  await r.at('2026-12-30T06:00Z');
  for (const who of ['me', 'friend']) await r.report(who, [day('2026-12-29', 60), day('2026-12-30', 60)]);
  await r.call('me', 'hide', true, IST);
  const mine = await r.look('me');
  assert.equal(mine.hidden, true);
  for (const part of ['board', 'me', 'days']) assert.ok(!(part in mine), part);
  assert.deepEqual((await r.look('friend')).board, []);
  assert.deepEqual((await r.db.query('select day::text from public.ada_days where user_id = $1', [r.ids.me])).rows, [{ day: '2026-12-27' }]);
  await r.report('me', [day('2026-12-30', 60)], 'bbbbbb');                                      // my other laptop doesn't know it yet
  assert.equal((await r.db.query(`select count(*)::int as n from public.ada_parts where user_id = $1 and day > '2026-12-27'`, [r.ids.me])).rows[0].n, 0);
  assert.equal(await r.call('me', 'tell', IST), false);
  await r.at('2027-01-04T06:00Z');
  await r.report('me', [day('2027-01-02', 60), day('2027-01-04', 30)]);                         // the hidden week stays hidden
  const next = await r.look('me');
  assert.deepEqual([next.hidden, next.me.streak, Object.keys(next.days)], [false, 2, ['2027-01-04']]);   // the 27th and the 4th: hiding doesn't break it
  assert.deepEqual(names(await r.look('friend')), ['me']);
});

test('hidden also counts where it is still Sunday for my friend', options, async () => {
  const r = await room();
  await r.befriend('me', 'friend');
  await r.at('2027-01-03T06:00Z');
  await r.report('me', [day('2027-01-03', 60)]);
  await r.at('2027-01-04T03:00Z');                                                              // Monday for me, Sunday in Los Angeles
  assert.deepEqual(names(await r.look('friend', -480)), ['me']);
  await r.call('me', 'hide', true, IST);
  assert.deepEqual((await r.look('friend', -480)).board, []);
});

test('show me again: the numbers come back from my laptops', options, async () => {
  const r = await room();
  await r.befriend('me', 'friend');
  await r.report('me', [day('2026-12-30', 60)]);
  await r.call('me', 'hide', true, IST);
  await r.call('me', 'hide', false, IST);
  assert.deepEqual((await r.look('friend')).board, []);
  await r.report('me', [day('2026-12-30', 60)]);
  assert.equal((await r.look('friend')).board[0].today.minutes, 60);
});

test('the streak', options, async () => {
  const r = await room(['me']);
  await r.at('2027-01-06T06:00Z');
  const streak = async (...days) => { await r.report('me', days); return (await r.look('me')).me.streak; };
  assert.equal(await streak(day('2027-01-03', 25), day('2027-01-04', 0, 1), day('2027-01-05', 24)), 0);
  assert.equal(await streak(day('2027-01-05', 25)), 3);          // today can still become one
  assert.equal(await streak(day('2027-01-06', 10)), 3);
  assert.equal(await streak(day('2027-01-06', 25)), 4);
});

test('totals go after 60 days, minutes of the day after 8', options, async () => {
  const r = await room();
  await r.report('me', [day('2026-12-30', 60)]);
  const count = async (table) => (await r.db.query(`select count(*)::int as n from public.ada_${table}`)).rows[0].n;
  await r.at('2027-01-07T06:00Z'); await r.look('stranger');
  assert.deepEqual([await count('parts'), await count('days')], [1, 1]);
  await r.at('2027-01-08T06:00Z'); await r.look('stranger');                                    // anyone's ADA cleans up
  assert.deepEqual([await count('parts'), await count('days')], [0, 1]);
  await r.at('2027-02-28T06:00Z'); await r.look('stranger');
  assert.equal(await count('days'), 1);
  await r.at('2027-03-01T06:00Z'); await r.look('stranger');
  assert.equal(await count('days'), 0);
});

test('the robot speaks once a day, on one laptop, and not if I said no', options, async () => {
  const r = await room(['me']);
  assert.equal(await r.call('me', 'tell', IST), true);
  assert.equal(await r.call('me', 'tell', IST), false);
  await r.at('2026-12-30T18:30Z');
  assert.equal(await r.call('me', 'tell', IST), true);
  await r.call('me', 'set', 'me', false, IST);
  await r.at('2027-01-02T06:00Z');
  assert.equal(await r.call('me', 'tell', IST), false);
  assert.equal((await r.look('me')).messages, false);
});

test('off, "Delete the online copy" and deleting the account take everything', options, async () => {
  for (const leave of ['ada_friends_off', 'ada_delete', 'ada_leave']) {
    const r = await room();
    await r.befriend('me', 'friend'); await r.befriend('me', 'blocked'); await r.request('stranger', 'me');
    await r.answer('me', 'blocked', 'block', 'friends');
    await r.report('me', [day('2026-12-30', 60)]); await r.report('friend', [day('2026-12-30', 60)]);
    await r.ask('me', `select public.${leave}()`);
    const all = (await Promise.all(TABLES.slice(0, 6).map((table) => r.db.query(`select * from ${table}`)))).flatMap((found) => found.rows);
    assert.ok(!JSON.stringify(all).includes(r.ids.me), leave);
    assert.ok(all.length >= 4, 'the others keep theirs');
    assert.deepEqual([(await r.look('friend')).board, (await r.look('friend')).friends], [[], []]);
    assert.deepEqual(await r.look('me'), { on: false });
    assert.equal(await r.report('me', [day('2026-12-30', 60)]), '');                             // a second laptop that doesn't know it yet
    assert.deepEqual(await r.look('me'), { on: false });
    if (leave === 'ada_leave') assert.equal((await r.db.query('select count(*)::int as n from public.ada_tries where user_id = $1', [r.ids.me])).rows[0].n, 0);
    else assert.equal(typeof await r.ask('me', `select public.ada_sync(0, null, '[]')`), 'object');  // my timetable still syncs
  }
});

test('the timetable keeps syncing as before', options, async () => {
  const r = await room();
  const [saved] = await r.ask('me', `select public.ada_sync(0, null, '[{"kind":"goal","id":"a","data":{},"changed_at":1,"rev":0}]') as x`);
  assert.equal(saved.x.saved.length, 1);
  await r.call('me', 'off');
  assert.equal((await r.ask('me', `select public.ada_sync(0, null, '[]') as x`))[0].x.rows.length, 1);
  assert.equal((await r.ask('friend', `select public.ada_sync(0, null, '[]') as x`))[0].x.rows.length, 0);
});
