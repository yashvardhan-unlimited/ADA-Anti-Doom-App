// The Tasks tab with everything in one list, and the week of the timetable.

const SHOWN = { tasks: '', week: '' };
const REPEATS = { daily: 'Every day', weekdays: 'Monday to Friday', weekly: 'Every week' };
const shortDay = (t) => new Date(t * 1000).toLocaleDateString('en-GB', { weekday: 'short', day: 'numeric', month: 'short' });
const upper = (text) => text && text[0].toUpperCase() + text.slice(1);

/** Get something and draw it, but only if it changed. Keeps the keyboard focus where it was. */
async function follow(name, path, draw) {
  let found;
  try {
    found = await call('GET', path);
  } catch {
    return;   // show() already says that ADA isn't running
  }
  const key = JSON.stringify(found) + (name === 'week' ? Math.floor(Date.now() / 60000) : '');   // the line for now moves
  if (key === SHOWN[name] || dragged) return;
  SHOWN[name] = key;
  const focused = document.activeElement?.dataset?.key;
  draw(found);
  if (focused) [...document.querySelectorAll('[data-key]')].find((el) => el.dataset.key === focused && el.offsetParent)?.focus();
}

// --- All tasks ---

function dayTitle(day, today) {
  return day === today ? 'Today' : day === dayAfter(today, 1) ? 'Tomorrow' : longDay(day);
}

function taskItem(row) {
  const item = make('li', '', { className: row.status });
  const done = row.status === 'done';
  const tick = make('input', '', { type: 'checkbox', className: 'circle', checked: done, title: done ? 'Not done yet' : 'Mark complete' });
  tick.setAttribute('aria-label', `${row.title} done`);
  tick.dataset.key = row.task + ' circle';
  tick.onchange = () => change('POST', `tasks/${row.task}/${tick.checked ? 'finish' : 'reopen'}`, undefined, 300);

  const open = make('button', '', { type: 'button', className: 'task-open' });
  open.dataset.key = row.task + ' open';
  open.onclick = () => openDetails(row);
  open.append(make('strong', row.title));
  if (row.form.notes) open.append(make('small', row.form.notes, { className: 'notes' }));
  const facts = make('small', '', { className: 'facts' });
  const fact = (icon, text, className = '') => {
    const one = make('span', '', { className });
    one.append(make('i', icon, { ariaHidden: 'true' }), text);
    facts.append(one);
  };
  if (done) fact('\uE73E', row.finished ? `Completed ${shortDay(row.finished)}, ${clock(row.finished)}` : 'Completed');
  else if (row.start) {
    const old = row.group === 'needs' && isoDay(new Date(row.start * 1000)) !== PLAN.today ? shortDay(row.start) + ', ' : '';
    fact('\uE823', old + clock(row.start) + (row.end ? ` to ${clock(row.end)}` : ''));
  } else if (row.minutes) fact('\uE823', span(row.minutes));
  if (row.due && !done) fact('\uE787', upper(row.due), row.form.due.slice(0, 10) <= PLAN.today ? 'soon' : '');
  if (REPEATS[row.form.repeat]) fact('\uE8EE', REPEATS[row.form.repeat]);
  if (row.form.alarm && !done) fact('\uEA8F', 'Alarm');
  if (row.priority !== 'medium' && !done) fact('\uE7C1', PRIORITIES[row.priority] + ' priority', row.priority);
  open.append(facts);
  if (row.note && !done) open.append(make('small', row.note, { className: 'why' }));

  item.append(tick, open);
  if (!done && row.status !== 'upcoming') item.append(make('span', STATUS[row.status], { className: 'tag ' + row.status }));
  const box = asks(row);
  if (box) item.append(box);
  if (row.link) item.append(make('a', 'Open link', { href: row.link, target: '_blank', rel: 'noopener' }));
  return item;
}

function drawTasks({ today, tasks }) {
  PLAN.today = today;
  const groups = {};
  for (const row of tasks) (groups[row.group] ||= []).push(row);
  const { needs = [], done = [], ...days } = groups;
  const part = (title, rows) => {
    const list = make('ul', '', { className: 'tasks' });
    list.append(...rows.map(taskItem));
    return [make('h3', title), list];
  };
  $('task-groups').replaceChildren(...(needs.length ? part('Needs you', needs) : []),
    ...Object.keys(days).sort().flatMap((day) => part(dayTitle(day, today), days[day])));
  $('no-tasks').hidden = tasks.length > 0;

  const did = done.filter((row) => row.finished && isoDay(new Date(row.finished * 1000)) === today).length;
  const left = needs.length + (days[today] || []).length;
  $('tasks-title').textContent = longDay(today);
  $('progress').hidden = !(did + left);
  $('progress').max = did + left || 1;
  $('progress').value = did;
  $('progress-text').textContent = did + left ? `${did} of ${did + left} done today` : 'Nothing planned for today';
  $('finished-part').hidden = !done.length;
  $('finished-title').textContent = `Completed (${done.length})`;
  $('finished').replaceChildren(...done.map(taskItem));
}
const showTasks = () => follow('tasks', 'tasks', drawTasks);

// --- The week ---

const HOUR = 46;   // pixels
let dragged = null;

const showWeek = () => follow('week', 'week' + (PLAN.day ? '?day=' + PLAN.day : ''), drawWeek);

function drawWeek({ days, today }) {
  const hour = (t, day) => (t - new Date(day + 'T00:00') / 1000) / 3600;   // may be over 24, after midnight
  const ends = days.flatMap((d) => [...d.free, ...d.rows.flatMap((r) => [r.start, r.end || r.start + 1800])].map((t) => hour(t, d.day)));
  const from = Math.max(0, Math.floor(Math.min(...ends)));
  const to = Math.ceil(Math.max(...ends));
  const name = (h) => new Date(2026, 0, 1, h).toLocaleTimeString('en-US', { hour: 'numeric' });

  const hours = make('div', '', { className: 'hours' });
  for (let h = from; h < to; h += 1) hours.append(make('span', name(h)));
  const heads = days.map(({ day }) => {
    const head = make('button', new Date(day + 'T12:00').toLocaleDateString('en-GB', { weekday: 'short' }) + ' ', { type: 'button', className: day === today ? 'head today' : 'head', title: 'Show this day' });
    head.append(make('b', String(Number(day.slice(8)))));
    head.dataset.key = day + ' head';
    head.onclick = () => goTo(day);
    return head;
  });

  const columns = days.map(({ day, free, rows }) => {
    const column = make('div', '', { className: 'column' });
    column.style.height = `${(to - from) * HOUR}px`;
    const place = (el, start, end, least = 0) => {
      el.style.top = `${(hour(start, day) - from) * HOUR}px`;
      el.style.height = `${Math.max((end - start) / 3600 * HOUR - 2, least)}px`;
      column.append(el);
    };
    place(make('div', '', { className: 'free-time' }), ...free);
    /** The day and time at this height, on a quarter of an hour */
    const timeAt = (y, step) => {
      const minutes = Math.max(0, Math.round((from * 60 + y / HOUR * 60) / step) * step);
      return { day, start: `${String(Math.floor(minutes / 60) % 24).padStart(2, '0')}:${String(minutes % 60).padStart(2, '0')}` };
    };
    let busyUntil = 0;
    for (const row of rows) {
      const event = make('button', '', { type: 'button', className: `event ${row.kind} ${row.status}` });
      event.append(make('strong', row.title), ' ', make('small', clock(row.start)));
      event.title = `${row.title}, ${clock(row.start)}${row.end ? ` to ${clock(row.end)}` : ''}${row.due ? `, ${row.due}` : ''}`;
      event.dataset.key = `${row.block} event`;
      event.onclick = () => openDetails(row);
      // ponytail: two at the same time share the column. A third one covers the second.
      if (row.start < busyUntil) event.classList.add('beside');
      busyUntil = Math.max(busyUntil, row.end || row.start + 1500);
      if (row.kind !== 'deadline' && ['upcoming', 'moved'].includes(row.status)) {
        event.draggable = true;
        event.ondragstart = (e) => {
          dragged = { row, grip: e.offsetY };
          e.dataTransfer.setData('text/ada', row.task);
          e.dataTransfer.effectAllowed = 'move';
        };
        event.ondragend = () => { dragged = null; };
      }
      place(event, row.start, row.end || row.start, 20);
    }
    if (day === today) {
      const line = make('div', '', { className: 'now-line' });
      const at = Date.now() / 1000;
      if (hour(at, day) >= from && hour(at, day) <= to) place(line, at, at, 2);
    }
    const y = (e) => e.clientY - column.getBoundingClientRect().top;
    column.onclick = (e) => {
      if (e.target.closest('.event')) return;
      newTask({ title: $('quick-text').value.trim().slice(0, 120), ...timeAt(y(e) - HOUR / 4, 30) });
    };
    column.ondragover = (e) => { if (dragged) e.preventDefault(); };
    column.ondrop = (e) => {
      if (!dragged) return;
      e.preventDefault();
      const { row, grip } = dragged;
      dragged = null;
      editRow(row, timeAt(y(e) - grip, 15));
    };
    return column;
  });

  const first = !$('week').children.length;
  const { scrollTop, scrollLeft } = $('week');
  $('week').replaceChildren(make('div', '', { className: 'head' }), ...heads, hours, ...columns);
  $('week').scrollTop = first ? Math.max(0, (hour(Date.now() / 1000, today) - from - 2) * HOUR) : scrollTop;
  $('week').scrollLeft = first ? columns[days.findIndex(({ day }) => day === today)]?.offsetLeft - 150 : scrollLeft;   // a small window can't show all seven
  const [a, b] = [days[0].day, days[6].day].map((day) => new Date(day + 'T12:00').toLocaleDateString('en-GB', { day: 'numeric', month: 'long' }));
  if (PLAN.week) $('day-name').textContent = `${days[0].day.slice(0, 7) === days[6].day.slice(0, 7) ? parseInt(a, 10) : a} to ${b}`;
}

refresh();
setInterval(refresh, 1000);
