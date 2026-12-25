// The Plan tab: quick add, the timetable, and the form for one task.

const PLAN = { day: null, today: null, shown: '', editing: false, open: null };
const KINDS = { moment: 'Moment', session: 'Session', deadline: 'Deadline' };
const PRIORITIES = { high: 'High', medium: 'Medium', low: 'Low' };
const STATUS = { upcoming: 'Upcoming', now: '▶ Now', done: '✓ Done', missed: '✕ Missed', moved: '↷ Moved', check: '? Check this',
  asking: '? Did you finish?', decide: '? You decide', no_room: '! No room' };

const span = (minutes) => minutes ? [Math.floor(minutes / 60) && `${Math.floor(minutes / 60)}h`, minutes % 60 && `${minutes % 60}m`]
  .filter(Boolean).join(' ') : '';
const hhmm = (t) => { const d = new Date(t * 1000); return `${String(d.getHours()).padStart(2, '0')}:${String(d.getMinutes()).padStart(2, '0')}`; };
const isoDay = (d) => `${d.getFullYear()}-${String(d.getMonth() + 1).padStart(2, '0')}-${String(d.getDate()).padStart(2, '0')}`;
const dayAfter = (day, n) => { const d = new Date(day + 'T12:00'); d.setDate(d.getDate() + n); return isoDay(d); };

/** "1h 30m", "1:30", "1.5h", "90", "45 min" -> minutes, or null if it isn't a length */
function minutesOf(text) {
  text = text.trim().toLowerCase();
  let m;
  if ((m = text.match(/^(\d+)\s*(m|min|mins|minutes?)?$/))) return Number(m[1]);
  if ((m = text.match(/^(\d+):([0-5]\d)$/))) return m[1] * 60 + Number(m[2]);
  if ((m = text.match(/^(\d+(?:\.\d+)?)\s*(?:h|hr|hrs|hours?)(?:\s*(\d+)\s*(?:m|min|mins|minutes?)?)?$/))) {
    return Math.round(m[1] * 60) + Number(m[2] || 0);
  }
  return null;
}

// --- The form for one task, used for drafts and for details ---

function taskForm(values) {
  const form = $('task-form').content.firstElementChild.cloneNode(true);
  const field = form.elements;
  for (const [name, value] of Object.entries(values)) {
    if (field[name]) field[name].value = name === 'minutes' ? span(value) : value ?? '';
  }
  field.day.value ||= PLAN.day || isoDay(new Date());
  const follow = () => {
    const kind = field.kind.value;
    for (const part of form.querySelectorAll('[data-for]')) part.hidden = !part.dataset.for.split(' ').includes(kind);
    field.start.closest('label').querySelector('[data-label]').textContent = kind === 'moment' ? 'Time' : 'Start, if fixed';
    field.minutes.closest('label').querySelector('[data-label]').textContent = kind === 'deadline' ? 'Work needed' : 'Length';
  };
  field.kind.onchange = follow;
  form.oninput = (e) => e.target.closest('label')?.classList.remove('wanted');
  follow();
  form.onsubmit = (e) => e.preventDefault();

  /** What to send, or null after marking what is still missing. */
  form.read = () => {
    const kind = field.kind.value;
    const wanted = { moment: ['title', 'day', 'start'], session: ['title', 'day', 'minutes'], deadline: ['title', 'due', 'minutes'] }[kind];
    const minutes = minutesOf(field.minutes.value);
    let first = null;
    for (const name of ['title', 'day', 'start', 'due', 'minutes']) {
      const empty = wanted.includes(name) && (name === 'minutes' ? !minutes : !field[name].value.trim());
      field[name].closest('label').classList.toggle('wanted', empty);
      if (empty) first ||= field[name];
    }
    if (first) { first.focus(); return null; }
    const on = (name) => (field[name].closest('[data-for]').hidden ? '' : field[name].value);
    return { title: field.title.value, kind, day: field.day.value || PLAN.today, start: on('start'), due: on('due'),
      minutes: kind === 'moment' ? null : minutes, priority: field.priority.value, link: field.link.value,
      notes: field.notes.value, not_before: on('not_before'), repeat: on('repeat') || 'never' };
  };
  return form;
}

// --- Quick add ---

function addDrafts(list) {
  for (const values of list) {
    const box = make('div', '', { className: 'draft' });
    const form = taskForm(values);
    const remove = make('button', 'Remove', { type: 'button', className: 'link' });
    remove.onclick = () => { box.remove(); showDrafts(); };
    box.append(form, remove);
    box.form = form;
    $('draft-list').append(box);
  }
  showDrafts();
}

function showDrafts() {
  const count = $('draft-list').children.length;
  $('drafts').hidden = !count;
  $('add-drafts').textContent = count === 1 ? 'Add' : `Add ${count} tasks`;
}

function clearDrafts() {
  $('draft-list').replaceChildren();
  showDrafts();
}

// --- Speaking a plan ---

const MOST_SECONDS = 28;   // Sarvam takes clips of up to 30 seconds
let recorder = null;

$('speak').onclick = async () => {
  if (recorder) { recorder.stop(); return; }
  let stream;
  try {
    stream = await navigator.mediaDevices.getUserMedia({ audio: true });
  } catch {
    $('quick-state').textContent = 'ADA needs the microphone for this. Allow it in the browser, or type your plan.';
    return;
  }
  const parts = [];
  let left = MOST_SECONDS;
  recorder = new MediaRecorder(stream);
  recorder.ondataavailable = (e) => parts.push(e.data);
  const tellTime = () => { $('quick-state').textContent = `Listening... ${left} s left. Press Stop when you're done.`; };
  const timer = setInterval(() => { left -= 1; tellTime(); if (left <= 0) recorder?.stop(); }, 1000);
  recorder.onstop = async () => {
    clearInterval(timer);
    stream.getTracks().forEach((track) => track.stop());
    const type = recorder.mimeType;
    recorder = null;
    $('speak').textContent = '🎤 Speak';
    $('speak').disabled = true;
    $('quick-state').textContent = 'Writing down what you said...';
    try {
      const { text } = await call('POST', 'hear', new Blob(parts, { type }));
      $('quick-text').value = [$('quick-text').value.trim(), text].filter(Boolean).join(' ');
      $('quick-state').textContent = text ? 'Change anything that is wrong, then press Plan it.' : 'I heard no words. Try again.';
      $('quick-text').focus();
    } catch (error) {
      $('quick-state').textContent = `${error.message} You can type your plan instead.`;
    } finally {
      $('speak').disabled = false;
    }
  };
  recorder.start();
  $('speak').textContent = '■ Stop';
  tellTime();
};

$('by-hand').onclick = () => {
  addDrafts([{ title: $('quick-text').value.trim().slice(0, 120) }]);
  $('draft-list').lastChild.form.elements.title.focus();
};
$('cancel-drafts').onclick = clearDrafts;
$('add-drafts').onclick = async () => {
  const tasks = [...$('draft-list').children].map((box) => box.form.read());
  if (tasks.includes(null)) return;
  $('add-drafts').disabled = true;   // a second click would add them twice
  try {
    await call('POST', 'tasks', { tasks });
    clearDrafts();
    $('quick-text').value = '';
    $('quick-state').textContent = '';
    await showPlan();
  } catch (error) {
    oops(error);
  } finally {
    $('add-drafts').disabled = false;
  }
};

$('quick').onsubmit = async (e) => {
  e.preventDefault();
  const text = $('quick-text').value.trim();
  if (!text) { $('quick-text').focus(); return; }
  $('understand').disabled = true;
  $('quick-state').textContent = 'Reading your plan...';
  try {
    const { tasks } = await call('POST', 'understand', { text });
    $('quick-state').textContent = tasks.length ? '' : 'I found no task in that. Try other words, or add it by hand.';
    addDrafts(tasks);
    if (tasks.length) {
      $('add-drafts').focus({ preventScroll: true });
      $('drafts').scrollIntoView({ block: 'nearest' });
    }
  } catch (error) {
    $('quick-state').textContent = `${error.message} You can fill it in by hand.`;
    addDrafts([{ title: text.slice(0, 120) }]);
  } finally {
    $('understand').disabled = false;
  }
};
$('quick-text').onkeydown = (e) => { if (e.key === 'Enter' && !e.shiftKey) { e.preventDefault(); $('quick').requestSubmit(); } };

// --- The timetable ---

/** Save something about the timetable, then show it. */
const change = (method, path, body) => call(method, path, body).then(showPlan, (error) => { oops(error); PLAN.shown = ''; return showPlan(); });

/** A cell that turns into a field when I press it. save(value) sends it. */
function cell(row, name, text, field, save, label) {
  const button = make('button', text || 'Set', { type: 'button', className: 'cell' });
  button.dataset.key = `${row.block || row.task} ${name}`;
  button.setAttribute('aria-label', `${label}: ${text || 'not set'}. Change it`);
  button.onclick = () => {
    PLAN.editing = true;
    const input = field();
    const before = input.value;
    let over = false;
    const finish = (keep) => {
      if (over) return;
      over = true;
      PLAN.editing = false;
      input.replaceWith(button);
      button.focus();
      if (keep && input.value !== before) save(input.value);
    };
    input.setAttribute('aria-label', label);
    input.onblur = () => finish(true);
    input.onkeydown = (e) => {
      if (e.key === 'Enter') { e.preventDefault(); finish(true); }   // or Enter would also press the button again
      if (e.key === 'Escape') finish(false);
    };
    if (input.tagName === 'SELECT') input.onchange = () => finish(true);
    button.replaceWith(input);
    input.focus();
    input.select?.();
  };
  return button;
}

const input = (type, value) => () => make('input', '', { type, value });
const td = (...inside) => { const cell = document.createElement('td'); cell.append(...inside.filter((x) => x !== null && x !== '')); return cell; };

function editRow(row, changes) {
  return change('PUT', 'tasks/' + row.task, { ...row.form, ...changes });
}

function saveLength(row, text) {
  const minutes = minutesOf(text);
  if (!minutes) return oops(new Error('Write a length such as 45m or 1h 30m.'));
  return editRow(row, { minutes });
}

function saveFinish(row, value) {
  if (!value) return;
  const [h, m] = value.split(':').map(Number);
  const start = new Date(row.start * 1000);
  const minutes = (h * 60 + m - start.getHours() * 60 - start.getMinutes() + 1440) % 1440;
  if (!minutes) return oops(new Error('The finish has to be after the start.'));
  return editRow(row, { minutes });
}

function statusCell(row) {
  const cell = td(make('span', STATUS[row.status], { className: 'tag ' + row.status }));
  cell.className = 'status';
  const asks = {
    asking: [['Yes', 'yes'], ['Still working', 'more'], ['No', 'no']], check: [['Finished', 'yes'], ['Not finished', 'no']],
    decide: [['Do it now', 'now'], ['Make it smaller', 'smaller'], ['Drop it', 'drop']],
  }[row.status];
  if (asks) {
    const box = make('div', '', { className: 'asks' });
    for (const [text, value] of asks) {
      const button = make('button', text, { type: 'button' });
      button.dataset.key = `${row.block || row.task} ask ${value}`;
      button.onclick = () => (row.status === 'decide' ? change('POST', `tasks/${row.task}/decide`, { choice: value })
        : change('POST', `blocks/${row.block}/answer`, { answer: value }));
      box.append(button);
    }
    cell.append(box);
  }
  return cell;
}

function changesCell(row) {
  const cell = td();
  cell.className = 'changes';
  const add = (text, label, action) => {
    const button = make('button', text, { type: 'button', title: label });
    button.setAttribute('aria-label', `${label}: ${row.title}`);
    button.dataset.key = `${row.block || row.task} ${label}`;
    button.onclick = action;
    cell.append(button);
  };
  if (canMove(row)) {
    const move = (up) => change('POST', `tasks/${row.task}/place`, { day: PLAN.day, up });
    add('↑', 'Move up', () => move(true));
    add('↓', 'Move down', () => move(false));
  }
  add('⋯', 'Details', () => openDetails(row));
  return cell;
}

const canMove = (row) => !row.fixed && ['upcoming', 'moved'].includes(row.status) && row.start * 1000 > Date.now();

function taskRow(row, number) {
  const line = document.createElement('tr');
  const over = ['done', 'missed'].includes(row.status);
  line.className = row.status === 'now' ? 'now-row' : over ? 'gone' : '';
  const locked = row.status === 'done' || (row.status === 'moved' && !canMove(row));
  const deadline = row.kind === 'deadline';

  const tick = make('input', '', { type: 'checkbox', checked: row.status === 'done', disabled: !row.block });
  tick.setAttribute('aria-label', `${row.title} done`);
  tick.dataset.key = row.block + ' tick';
  tick.onchange = () => change('POST', `blocks/${row.block}/done`, { done: tick.checked });

  const title = td(cell(row, 'title', row.title, input('text', row.title), (value) => editRow(row, { title: value }), 'Task'));
  if (row.due) title.append(make('small', row.due[0].toUpperCase() + row.due.slice(1)));
  if (row.note) title.append(make('small', row.note, { className: row.status === 'no_room' ? '' : 'why' }));

  const plain = (text) => td(text || '');
  const start = locked || deadline ? plain(row.start && clock(row.start))
    : td(cell(row, 'start', row.start ? clock(row.start) : '', input('time', row.start ? hhmm(row.start) : ''), (value) => editRow(row, { start: value }), 'Start'));
  if (!row.fixed && row.start && !locked) start.firstChild.classList?.add('chosen');
  if (row.start) start.title = row.fixed ? 'You chose this time, so it stays.' : 'ADA chose this time.';
  const finish = locked || deadline || !row.end ? plain(row.end && clock(row.end))
    : td(cell(row, 'finish', clock(row.end), input('time', hhmm(row.end)), (value) => saveFinish(row, value), 'Finish'));
  const size = locked || row.kind === 'moment' ? plain(span(row.minutes))
    : td(cell(row, 'length', span(row.minutes), input('text', span(row.form.minutes)), (value) => saveLength(row, value), deadline ? 'Work needed in all' : 'Length'));
  const kind = make('button', KINDS[row.kind], { type: 'button', className: 'cell' });
  kind.dataset.key = `${row.block || row.task} kind`;
  kind.onclick = () => openDetails(row, 'kind');
  const priority = () => {
    const select = document.createElement('select');
    for (const [value, text] of Object.entries(PRIORITIES)) select.append(make('option', text, { value }));
    select.value = row.priority;
    return select;
  };

  line.append(td(String(number ?? '')), td(tick), title, td(kind), start, finish, size,
    td(cell(row, 'priority', PRIORITIES[row.priority], priority, (value) => editRow(row, { priority: value }), 'Priority')),
    statusCell(row), changesCell(row));

  if (canMove(row)) {
    line.draggable = true;
    line.ondragstart = (e) => { e.dataTransfer.setData('text/ada', row.task); e.dataTransfer.effectAllowed = 'move'; };
  }
  line.ondragover = (e) => { if (e.dataTransfer.types.includes('text/ada')) { e.preventDefault(); line.classList.add('over'); } };
  line.ondragleave = () => line.classList.remove('over');
  line.ondrop = (e) => {
    e.preventDefault();
    const task = e.dataTransfer.getData('text/ada');
    if (task && task !== row.task) change('POST', `tasks/${task}/place`, { day: PLAN.day, before: row.task });
  };
  return line;
}

function freeRow(row) {
  const line = make('tr', '', { className: 'free' });
  const cell = make('td', `Free: ${clock(row.start)} to ${clock(row.end)}, ${span(row.minutes)}`, { colSpan: 10 });
  line.append(cell);
  return line;
}

async function showPlan() {
  let plan;
  try {
    plan = await call('GET', 'plan' + (PLAN.day && PLAN.day !== PLAN.today ? '?day=' + PLAN.day : ''));
  } catch {
    return;   // show() already says that ADA isn't running
  }
  const { now, ...rest } = plan;
  if (PLAN.editing || JSON.stringify(rest) === PLAN.shown) return;
  PLAN.shown = JSON.stringify(rest);
  PLAN.day = plan.day;
  PLAN.today = plan.today;

  const focused = document.activeElement?.dataset?.key;
  let number = 0;
  $('todo').replaceChildren(...plan.rows.map((row) => (row.free ? freeRow(row) : taskRow(row, ++number))));
  $('table').hidden = !number;
  $('empty').hidden = number > 0 || plan.done.length > 0;
  $('done').replaceChildren(...plan.done.map((row) => taskRow(row)));
  $('done-part').hidden = !plan.done.length;
  $('done-title').textContent = `Completed (${plan.done.length})`;
  $('dropped-part').hidden = !plan.dropped.length;
  $('dropped-title').textContent = `Dropped (${plan.dropped.length})`;
  $('dropped').replaceChildren(...plan.dropped.map((task) => {
    const item = document.createElement('li');
    const text = make('span', task.title);
    if (task.reason) text.append(make('small', task.reason));
    const button = make('button', 'Restore', { type: 'button' });
    button.onclick = () => change('POST', `tasks/${task.task}/restore`);
    item.append(text, button);
    return item;
  }));
  if (focused) [...document.querySelectorAll('[data-key]')].find((el) => el.dataset.key === focused)?.focus();

  $('warnings').replaceChildren(...plan.warnings.map((text) => make('li', text)));
  $('message').hidden = !plan.message && !plan.thinking;
  $('message-text').textContent = plan.thinking ? 'ADA is rearranging your day...'
    : (plan.message?.text || '') + (plan.message?.by ? ` Chosen by ${plan.message.by}.` : '');
  $('undo').hidden = !plan.message?.undo || plan.thinking;
  $('undo').onclick = () => change('POST', 'undo', { id: plan.message.undo });

  $('day').value = plan.day;
  $('day-today').setAttribute('aria-pressed', plan.day === plan.today);
  $('day-tomorrow').setAttribute('aria-pressed', plan.day === dayAfter(plan.today, 1));
  $('day-name').textContent = new Date(plan.day + 'T12:00').toLocaleDateString([], { weekday: 'long', day: 'numeric', month: 'long' });
}

function goTo(day) {
  PLAN.day = day;
  PLAN.shown = '';
  showPlan();
}
$('day-today').onclick = () => goTo(PLAN.today);
$('day-tomorrow').onclick = () => goTo(dayAfter(PLAN.today, 1));
$('day').onchange = () => { if ($('day').value) goTo($('day').value); };

// --- Details of one task ---

function openDetails(row, focus = 'title') {
  const form = taskForm(row.form);
  const { link, notes, not_before, repeat } = row.form;
  form.querySelector('details').open = Boolean(link || notes || not_before || repeat !== 'never');
  $('details-form').replaceChildren(form);
  $('details-error').textContent = '';
  const fail = (error) => { $('details-error').textContent = error.message; };
  const act = (method, path, body) => call(method, path, body).then(() => { $('details').close(); return showPlan(); }, fail);
  const save = () => { const task = form.read(); if (task) act('PUT', 'tasks/' + row.task, task); };
  form.onsubmit = (e) => { e.preventDefault(); save(); };
  form.onkeydown = (e) => { if (e.key === 'Enter' && e.target.tagName === 'INPUT') { e.preventDefault(); save(); } };
  $('details-save').onclick = save;
  $('details-finish').hidden = row.kind !== 'deadline' || row.status === 'done';
  $('details-finish').onclick = () => act('POST', `tasks/${row.task}/finish`);
  $('details-drop').onclick = () => act('DELETE', 'tasks/' + row.task);
  $('details-drop-all').hidden = repeat === 'never';
  $('details-drop-all').onclick = () => act('DELETE', `tasks/${row.task}?coming=true`);
  $('details').showModal();
  form.elements[focus].focus();
}
$('details-close').onclick = () => $('details').close();

showPlan();
setInterval(showPlan, 1000);
