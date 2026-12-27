// My ADA: the online copy that the Windows app keeps (backend/sync.py), on any device.
// Everything goes through the database function ada_sync, which only ever shows me my own rows.
const $ = id => document.getElementById(id);
const make = (tag, className, ...children) => {
  const el = Object.assign(document.createElement(tag), { className });
  el.append(...children.filter(child => child !== '' && child != null));
  return el;
};
const LOOK = 10000, ONLINE = 150;  // milliseconds between two looks; seconds since a laptop's last word
const PLANNED = 'planned', CHECK = 'check', MISSED = 'missed', DONE = 'done';

let project, token = '', ends = 0, since = 0, epoch = null, busy = false, making = false;
let items = new Map();  // "task/ab12...": {kind, id, data, rev}
let last = null;        // what Undo puts back

// --- Signing in ---

// Only this tab remembers me, unless I ticked "Stay signed in".
const kept = {
  get: () => sessionStorage.getItem('ada') || localStorage.getItem('ada'),
  set(refresh, stay = Boolean(localStorage.getItem('ada'))) { kept.clear(); (stay ? localStorage : sessionStorage).setItem('ada', refresh); },
  clear() { sessionStorage.removeItem('ada'); localStorage.removeItem('ada'); },
};
class Trouble extends Error {}
class SignedOut extends Trouble {}

async function post(path, body, bearer) {
  let answer;
  try {
    answer = await fetch(project.url + path, { method: 'POST', body: JSON.stringify(body), signal: AbortSignal.timeout(15000), credentials: 'omit',
      headers: { apikey: project.key, 'Content-Type': 'application/json', ...(bearer && { Authorization: `Bearer ${bearer}` }) } });
  } catch { throw new Trouble('No connection just now. Check your internet.'); }
  return { status: answer.status, ok: answer.ok, found: await answer.json().catch(() => null) };
}
const WHY = {
  weak_password: 'That password is too easy. Take at least 8 characters.', user_already_exists: 'There is an account with this email already. Sign in instead.',
  email_exists: 'There is an account with this email already. Sign in instead.', signup_disabled: 'New accounts are closed at the moment.',
  email_address_invalid: "That email address doesn't work.", over_email_send_rate_limit: 'Too many new accounts just now. Try again in an hour.',
  email_address_not_authorized: 'New accounts are closed at the moment.',
  invalid_credentials: 'Wrong email or password.', email_not_confirmed: 'Open the link in the email from Supabase first.', over_request_rate_limit: 'Too many tries. Wait a few minutes.',
};
function take({ access_token, refresh_token, expires_in }, stay) {
  token = access_token;
  ends = Date.now() + (expires_in - 60) * 1000;
  kept.set(refresh_token, stay);
}
async function enter(email, password, stay) {
  let answer = making && await post('/auth/v1/signup', { email, password });
  if (answer?.ok && !answer.found?.access_token) throw new Trouble('Almost there: open the link in the email you get now, then sign in here. No email? You may have an account already.');
  if (!answer || answer.ok) answer = await post('/auth/v1/token?grant_type=password', { email, password });
  if (!answer.ok) throw new Trouble(WHY[answer.found?.error_code || answer.found?.code] || (making ? "That didn't work. Check the email address and the password." : 'Wrong email or password.'));
  take(answer.found, stay);
}
/** Each sign-in key works only once, so two tabs mustn't use the same one. */
const renew = () => {
  const job = async () => {
    const refresh = kept.get();
    if (!refresh) throw new SignedOut('Please sign in again.');
    const answer = await post('/auth/v1/token?grant_type=refresh_token', { refresh_token: refresh });
    if ([400, 401, 403].includes(answer.status)) throw new SignedOut('Please sign in again.');
    if (!answer.ok) throw new Trouble('The database is busy. Trying again soon.');
    take(answer.found);
  };
  return navigator.locks ? navigator.locks.request('ada-sign-in', job) : job();
};
async function ask(name, body) {
  if (!token || Date.now() > ends) await renew();
  let answer = await post(`/rest/v1/rpc/${name}`, body, token);
  if (answer.status === 401) { await renew(); answer = await post(`/rest/v1/rpc/${name}`, body, token); }
  if (answer.status === 401) throw new SignedOut('Please sign in again.');
  if (answer.found?.code === '53400') throw new Trouble('All places for this demo are taken. ADA still works on your laptop without an account.');
  if (!answer.ok) throw new Trouble(answer.status >= 500 ? 'The database is busy. Trying again soon.' : "The database didn't accept that.");
  return answer.found;
}
/** Who am I? The token says it. Only for showing: the database checks for itself. */
const email = () => { try { return JSON.parse(atob(token.split('.')[1].replace(/-/g, '+').replace(/_/g, '/'))).email || ''; } catch { return ''; } };

function leave(why = '') {
  kept.clear();
  token = ''; items = new Map(); since = 0; epoch = null; last = null;
  $('mine').hidden = true; $('sign').hidden = false;
  $('days').replaceChildren(); $('goals').replaceChildren(); $('laptops').replaceChildren(); tell('');
  $('error').textContent = why;
}

// --- Reading and changing ---

/** One look at the database, together with my change if there is one. Returns whether that was saved. */
async function look(change) {
  const answer = await ask('ada_sync', { since, known: epoch, changes: change ? [change] : [] });
  if (answer.gone) { items = new Map(); since = 0; epoch = null; return look(); }  // the online copy was deleted
  epoch = answer.epoch;
  for (const row of [...answer.rows, ...(change && answer.saved.length ? [{ ...change, rev: answer.saved[0].rev }] : [])]) {
    items.set(`${row.kind}/${row.id}`, row);
    since = Math.max(since, row.rev);
  }
  return answer.saved.length > 0;
}
async function refresh() {
  if (busy || document.hidden || $('mine').hidden) return;
  busy = true;
  try { await look(); $('trouble').textContent = ''; show(); } catch (error) { failed(error); } finally { busy = false; }
}
function failed(error) {
  if (error instanceof SignedOut) leave(error.message);
  else if (error instanceof Trouble) $('trouble').textContent = error.message;
  else throw error;
}
/** Saves one row. A laptop may have been faster: then its version stays, and I see it. */
async function save(kind, id, data, words, undo = true) {
  while (busy) await new Promise(done => setTimeout(done, 50));
  busy = true;
  document.body.classList.add('saving');
  const old = items.get(`${kind}/${id}`);
  try {
    const saved = await look({ kind, id, data, changed_at: Date.now() / 1000, rev: old?.rev ?? 0 });
    last = saved && undo ? { kind, id, data: old?.data ?? null } : null;
    tell(saved ? words : 'Your laptop changed this at the same moment. Here is the newest version.');
    show();
    return saved;
  } catch (error) { failed(error); return false; } finally { busy = false; document.body.classList.remove('saving'); }
}
function tell(words) { $('said-text').textContent = words; $('undo').hidden = !last; }

const newId = () => [...crypto.getRandomValues(new Uint8Array(6))].map(n => n.toString(16).padStart(2, '0')).join('');
const two = n => String(n).padStart(2, '0');
const isoDay = date => `${date.getFullYear()}-${two(date.getMonth() + 1)}-${two(date.getDate())}`;
const dayOf = seconds => isoDay(new Date(seconds * 1000));
const noon = day => new Date(`${day}T12:00`);
const clock = seconds => new Date(seconds * 1000).toLocaleTimeString([], { hour: 'numeric', minute: '2-digit' });
const long = minutes => [Math.floor(minutes / 60) && `${Math.floor(minutes / 60)} h`, (minutes % 60 || !minutes) && `${Math.round(minutes % 60)} min`].filter(Boolean).join(' ');
const nameOf = day => {
  const today = new Date(), next = new Date(today.getFullYear(), today.getMonth(), today.getDate() + 1);
  return day === isoDay(today) ? 'Today' : day === isoDay(next) ? 'Tomorrow' : noon(day).toLocaleDateString([], { weekday: 'long', day: 'numeric', month: 'long' });
};
const all = kind => [...items.values()].filter(row => row.kind === kind && row.data);

// The same as Planner.finish() and Planner.drop() in the app
const finished = ({ task, blocks }) => {
  const open = blocks.filter(b => b.state === PLANNED || b.state === CHECK), waiting = open.length ? open : blocks.filter(b => b.state === MISSED).slice(-1);
  return { task: { ...task, state: DONE, missed: false, asking: false, finished: Math.round(Date.now() / 1000) },
    blocks: blocks.filter(b => !waiting.includes(b) || b === waiting[0]).map(b => (b === waiting[0] ? { ...b, state: DONE } : b)) };
};
const dropped = ({ task, blocks }) => ({ task: { ...task, state: 'dropped', missed: false, asking: false, reason: 'Dropped by you' }, blocks: blocks.filter(b => b.state === DONE) });

// --- Showing ---

function button(words, label, job, quiet = true) {
  const el = make('button', quiet ? 'quiet' : '', words);
  el.type = 'button';
  el.setAttribute('aria-label', label);
  el.onclick = async () => { el.disabled = true; await job(); el.disabled = false; };
  return el;
}

function laptop({ data }, n, count) {
  const now = Date.now() / 1000, on = now - data.at < ONLINE, today = data.day === isoDay(new Date()), locked = data.locked_until > now;
  const fact = (value, name) => make('div', '', make('dt', '', name), make('dd', '', value));
  return make('article', `laptop${on ? ' on' : ''}`,
    make('h2', '', count > 1 ? `Laptop ${n + 1}` : 'My laptop'),
    make('p', 'soft', on ? 'ADA is on' : `ADA was last on ${today ? '' : `${nameOf(dayOf(data.at))}, `}${clock(data.at)}`),
    make('p', `lock${locked ? ' locked' : ''}`, locked ? `Feed locked until ${clock(data.locked_until)}` : on ? `${data.left} of ${data.limit} scrolls left` : 'Feed open when last seen'),
    today ? make('dl', '', fact(long(data.study), data.studying && on ? 'Study today, and on it now' : 'Study today'), data.screen == null ? '' : fact(long(data.screen), 'Screen time today'),
      data.span ? fact(data.span < 90 ? `${data.span} s` : long(Math.round(data.span / 60)), 'Attention span') : '') : '');
}

function rows() {
  const now = Date.now() / 1000, today = isoDay(new Date()), found = [];
  for (const { id, data } of all('task')) {
    const { task, blocks } = data;
    if (task.state === 'dropped' || task.deleted) continue;
    const open = blocks.filter(b => b.state === PLANNED || b.state === CHECK), done = blocks.filter(b => b.state === DONE);
    if (task.state === DONE) {
      const at = done.at(-1)?.start ?? task.finished;
      if (at && dayOf(at) === today) found.push({ id, data, start: at, end: done.at(-1)?.end, day: today, done: true, note: '' });
    } else if (open.length) {
      for (const b of open) {
        const late = b.end <= now && (task.kind !== 'moment' || b.start < now - 3600);
        found.push({ id, data, start: b.start, end: b.end, day: late || dayOf(b.start) < today ? today : dayOf(b.start), now: b.start <= now && now < b.end, note: late ? 'Did you finish this?' : b.moved ? task.reason : '' });
      }
    } else if (task.state === 'open') {
      const day = task.start ? dayOf(task.start) : task.day;
      found.push({ id, data, start: task.start, end: task.start && task.start + task.minutes * 60, day: day < today ? today : day,
        note: task.asking ? 'Moved too often. Decide in the app, or finish it here.' : task.start ? '' : 'No time yet. ADA finds one when a laptop is on.' });
    } else if (task.day === today) found.push({ id, data, start: blocks.at(-1)?.start, day: today, note: 'Missed' });
  }
  return found.sort((a, b) => a.day.localeCompare(b.day) || Boolean(a.done) - Boolean(b.done) || (a.start ?? Infinity) - (b.start ?? Infinity));
}

function row(one) {
  const { task } = one.data, title = task.title;
  const due = task.due && !one.done ? `Due ${nameOf(dayOf(task.due))}, ${clock(task.due)}` : '';
  const time = !one.start ? 'Any time' : one.end > one.start ? `${clock(one.start)} to ${clock(one.end)}` : clock(one.start);
  return make('li', one.done ? 'done' : one.now ? 'now' : '',
    make('time', '', time),
    make('div', '', make('strong', '', title), one.now ? make('small', 'why', 'Now') : '', one.note ? make('small', '', one.note) : '', due ? make('small', '', due) : '', task.notes ? make('small', '', task.notes) : ''),
    one.done ? '' : make('div', 'line', button('Done', `Done: ${title}`, () => save('task', one.id, finished(items.get(`task/${one.id}`).data), `${title} done.`), false),
      button('Drop', `Drop ${title}`, () => save('task', one.id, dropped(items.get(`task/${one.id}`).data), `${title} dropped.`))));
}

const MONDAY = day => { const d = noon(day); d.setDate(d.getDate() - (d.getDay() + 6) % 7); return isoDay(d); };
const period = (kind, day) => (kind === 'week' ? MONDAY(day) : day.slice(0, 7));

function goalList(kind, name) {
  const today = isoDay(new Date());
  // As in goals.py: what is still open comes along, and what is done stays until its week or month is over
  const shown = all('goal').map(one => one.data).filter(goal => goal.kind === kind && (!goal.done || (kind === 'mind' ? goal.done === today : period(kind, goal.done) === period(kind, today))) && (kind === 'mind' || period(kind, goal.day) <= period(kind, today)));
  const list = make('ul', 'goals', ...shown.map(goal => {
    const tick = Object.assign(document.createElement('input'), { type: 'checkbox', checked: Boolean(goal.done) });
    tick.onchange = async () => { tick.disabled = true; if (!await save('goal', goal.id, { ...goal, done: tick.checked ? today : '' }, tick.checked ? `${goal.text}: done.` : `${goal.text}: open again.`)) show(); };
    return make('li', '', make('label', `tick${goal.done ? ' done' : ''}`, tick, make('span', '', goal.text)));
  }));
  return make('div', '', make('h3', '', name), shown.length ? list : make('p', 'soft', 'Nothing here yet.'));
}

function show() {
  // The page is drawn again every few seconds. The keyboard stays where it was
  const at = document.activeElement?.getAttribute('aria-label');
  $('who').textContent = email();
  $('day').textContent = new Date().toLocaleDateString([], { weekday: 'long', day: 'numeric', month: 'long' });
  const laptops = [...items.values()].filter(one => one.kind === 'setting' && one.id.startsWith('day_') && one.data && Date.now() / 1000 - one.data.at < 7 * 86400).sort((a, b) => a.id.localeCompare(b.id));
  $('laptops').replaceChildren(...(laptops.length ? laptops.map((one, n) => laptop(one, n, laptops.length))
    : [make('p', 'soft', 'To see your lock, study time and screen time here, open ADA on your laptop, go to Account and tick "Show today\'s numbers on the website".')]));
  const days = Map.groupBy ? Map.groupBy(rows(), one => one.day) : rows().reduce((map, one) => map.set(one.day, [...(map.get(one.day) ?? []), one]), new Map());
  $('days').replaceChildren(...(days.size ? [...days].flatMap(([day, list]) => [make('h3', 'day', nameOf(day)), make('ul', '', ...list.map(row))]) : [make('p', 'soft', 'Nothing planned. Add your first task above.')]));
  $('goals').replaceChildren(goalList('week', 'This week'), goalList('month', 'This month'), goalList('mind', 'Keep in mind'));
  if (at) [...document.querySelectorAll('[aria-label]')].find(el => el.getAttribute('aria-label') === at)?.focus();
}

async function open() {
  await look();
  $('sign').hidden = true; $('mine').hidden = false;
  $('date').value = $('date').min = isoDay(new Date());
  show();
}

// --- Buttons ---

function choose(isNew) {
  making = isNew;
  $('in').setAttribute('aria-pressed', !isNew); $('new').setAttribute('aria-pressed', isNew);
  $('new-note').hidden = !isNew;
  $('go').textContent = isNew ? 'Create account' : 'Sign in';
  $('password').autocomplete = isNew ? 'new-password' : 'current-password';
  $('password').minLength = isNew ? 8 : 0;
  $('error').textContent = '';
}
$('in').onclick = () => choose(false);
$('new').onclick = () => choose(true);
$('form').onsubmit = async event => {
  event.preventDefault();
  $('go').disabled = true; $('error').textContent = ''; $('busy').textContent = 'One moment...';
  try {
    await enter($('email').value.trim(), $('password').value, $('stay').checked);
    await open();
    $('password').value = '';
    choose(false);
  } catch (error) {
    if (!(error instanceof Trouble)) throw error;
    leave(error.message);
  } finally { $('go').disabled = false; $('busy').textContent = ''; }
};
$('out').onclick = async () => {
  const old = token;
  leave();
  if (old) await post('/auth/v1/logout?scope=local', {}, old).catch(() => {});  // only here. The laptops stay signed in
};
$('add').onsubmit = async event => {
  event.preventDefault();
  const title = $('title').value.trim().replace(/\s+/g, ' '), day = $('date').value, minutes = +$('minutes').value;
  const start = $('start').value ? new Date(`${day}T${$('start').value}`).getTime() / 1000 : null;
  last = null;
  if (!title) return tell('Give the task a name.');
  if (day < isoDay(new Date()) || start && start + minutes * 60 <= Date.now() / 1000) return tell('That time has passed. Choose a later one.');
  const task = { title, kind: 'session', day, minutes, start, due: null, priority: $('priority').value, link: '', notes: '', not_before: null, repeat: 'never', series: '', origin: '',
    state: 'open', short: null, moves: 0, reason: '', missed: false, asking: false, finished: null, deleted: false, alarm: false, id: newId() };
  $('add').querySelector('button').disabled = true;
  if (await save('task', task.id, { task, blocks: [] }, `${title} added.`)) { $('title').value = ''; $('start').value = ''; $('title').focus(); }
  $('add').querySelector('button').disabled = false;
};
$('add-goal').onsubmit = async event => {
  event.preventDefault();
  const text = $('goal').value.trim().replace(/\s+/g, ' '), id = newId();
  if (text && await save('goal', id, { id, kind: $('goal-kind').value, text, day: isoDay(new Date()), done: '' }, `${text} added.`)) $('goal').value = '';
};
$('undo').onclick = () => { const { kind, id, data } = last; save(kind, id, data, 'Undone.', false); };
$('wipe').onclick = () => $('sure').showModal();
$('wipe-no').onclick = () => $('sure').close();
$('wipe-yes').onclick = async () => {
  $('sure').close();
  try {
    await ask('ada_delete', {});  // the laptops notice this, and keep their own copy
    await ask('ada_leave', {});
    leave('Your account is deleted.');
  } catch (error) { failed(error); }
};
document.addEventListener('visibilitychange', refresh);
setInterval(refresh, LOOK);

(async () => {
  if (window.top !== window.self) return;  // not inside another website
  try { project = await (await fetch('account.json')).json(); } catch { project = {}; }
  if (!project.url) { $('sign').hidden = false; $('go').disabled = true; $('error').textContent = "Accounts aren't open yet. ADA works on your laptop without one."; return; }
  if (!kept.get()) { $('sign').hidden = false; return; }
  try { await open(); } catch (error) {
    if (!(error instanceof Trouble)) throw error;
    if (error instanceof SignedOut) leave(error.message);
    else { $('mine').hidden = false; $('trouble').textContent = error.message; }  // refresh() tries again
  }
})();
