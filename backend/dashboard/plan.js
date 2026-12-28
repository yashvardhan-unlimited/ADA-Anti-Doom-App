// The sheet: one day of the timetable, its empty lines, and the form for one task.

const PLAN = { day: null, today: null, shown: '', editing: false, week: false };
const TYPES = { moment: 'Start', session: 'Event', deadline: 'Deadline' };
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
  const [due_day, due_time] = (values.due || '').split('T');
  for (const [name, value] of Object.entries({ ...values, due_day, due_time })) {
    if (field[name]) field[name].value = name === 'minutes' ? span(value) : value ?? '';
  }
  field.reminder.checked = values.kind === 'moment';
  field.alarm.checked = Boolean(values.alarm);
  field.day.value ||= PLAN.today || isoDay(new Date());
  const follow = () => {
    const reminder = field.reminder.checked;
    for (const part of form.querySelectorAll('[data-for=work]')) part.hidden = reminder;
    const weekly = field.repeat.value === 'weekly' && field.day.value
      ? `Every ${new Date(field.day.value + 'T12:00').toLocaleDateString('en', { weekday: 'long' })}. ` : '';
    form.querySelector('.hint').textContent = weekly + (reminder ? '' : field.start.value ? 'ADA keeps this start time.'
      : field.due_day.value ? 'No start time: ADA plans the work in your free time before the deadline.' : 'No start time: ADA finds a free one.');
  };
  form.querySelector('details').open = Boolean(values.link || values.not_before);
  form.oninput = (e) => { e.target.closest('label')?.classList.remove('wanted'); follow(); };
  follow();
  form.onsubmit = (e) => e.preventDefault();

  /** What to send, or null after marking what is still missing. */
  form.read = () => {
    const reminder = field.reminder.checked;
    const minutes = minutesOf(field.minutes.value);
    const wanted = { title: !field.title.value.trim(), day: !field.day.value, start: reminder && !field.start.value,
      due_day: !reminder && field.due_time.value && !field.due_day.value, minutes: !reminder && !minutes };
    for (const [name, empty] of Object.entries(wanted)) field[name].closest('label').classList.toggle('wanted', Boolean(empty));
    const first = Object.keys(wanted).find((name) => wanted[name]);
    if (first) { field[first].focus(); return null; }
    const due = !reminder && field.due_day.value ? `${field.due_day.value}T${field.due_time.value || '23:59'}` : '';
    // Work with a deadline and no start time is split up. A session that had a start before stays in one piece.
    const kind = reminder ? 'moment' : due && !field.start.value ? (values.due && values.kind) || 'deadline' : 'session';
    return { title: field.title.value, kind, day: field.day.value, start: field.start.value, due,
      minutes: reminder ? null : minutes, priority: field.priority.value, link: field.link.value, notes: field.notes.value,
      not_before: reminder ? '' : field.not_before.value, repeat: field.repeat.value, alarm: field.alarm.checked, then: Boolean(form.follows) };
  };
  return form;
}

// --- Tasks that ADA found in my words ---

function addDrafts(list) {
  for (const values of list) {
    const box = make('div', '', { className: 'draft' });
    const form = taskForm(values);
    form.follows = values.then;
    if (values.passed) form.prepend(make('p', values.passed, { className: 'passed' }));
    const remove = make('button', 'Remove', { type: 'button', className: 'link' });
    remove.onclick = () => { if (box.nextSibling) box.nextSibling.form.follows = false; box.remove(); showDrafts(); };
    box.append(form, remove);
    box.form = form;
    $('draft-list').append(box);
  }
  showDrafts();
}

function showDrafts() {
  const count = $('draft-list').children.length;
  $('drafts').hidden = !count;
  $('add-drafts').textContent = count === 1 ? 'Save' : `Save ${count} tasks`;
}

function clearDrafts() {
  $('draft-list').replaceChildren();
  showDrafts();
}

// --- Speaking a plan ---

function speaking(on) {
  $('speak-text').textContent = on ? 'Stop' : 'Speak';
  $('speak').firstChild.textContent = on ? '\uE71A' : '\uE720';
  $('speak').classList.toggle('live', on);
}
const MOST_SECONDS = 28;   // Sarvam takes clips of up to 30 seconds
let recorder = null;

window.stopListening = () => recorder?.stop();
$('speak').onclick = async () => {
  if (recorder) { recorder.stop(); return; }
  let stream;
  try {
    stream = await navigator.mediaDevices.getUserMedia({ audio: true });
  } catch {
    $('quick-state').textContent = 'ADA needs the microphone for this. Allow it when Windows asks, or type your plan.';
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
    speaking(false);
    $('speak').disabled = true;
    $('quick-state').textContent = 'Writing down what you said...';
    try {
      const { text } = await call('POST', 'hear', new Blob(parts, { type }));
      $('quick-text').value = [$('quick-text').value.trim(), text].filter(Boolean).join(' ');
      $('quick-state').textContent = text ? 'Change anything that is wrong, then press Fill the table.' : 'I heard no words. Try again.';
      $('quick-text').focus();
    } catch (error) {
      $('quick-state').textContent = `${error.message} You can type your plan instead.`;
    } finally {
      $('speak').disabled = false;
    }
  };
  recorder.start();
  speaking(true);
  tellTime();
};

$('cancel-drafts').onclick = () => { clearDrafts(); $('quick-state').textContent = ''; };
$('add-drafts').onclick = async () => {
  const tasks = [...$('draft-list').children].map((box) => box.form.read());
  if (tasks.includes(null)) return;
  $('add-drafts').disabled = true;   // a second click would add them twice
  try {
    await call('POST', 'tasks', { tasks });
    clearDrafts();
    $('quick-text').value = '';
    $('quick-state').textContent = '';
    await refresh();
  } catch (error) {
    oops(error);
  } finally {
    $('add-drafts').disabled = false;
  }
};

// --- My classes, from a photo or PDF ---

$('photo').onclick = () => {
  $('photo-part').hidden = !$('photo-part').hidden;
  $('photo').setAttribute('aria-expanded', !$('photo-part').hidden);
};
$('photo-choose').onclick = () => $('photo-file').click();
$('photo-file').onchange = async () => {
  const [file] = $('photo-file').files;
  $('photo-file').value = '';   // so that the same file can be chosen again
  if (!file) return;
  $('photo-choose').disabled = true;
  $('quick-state').textContent = 'Sarvam is reading your timetable. This can take a minute...';
  try {
    const { tasks } = await call('POST', 'timetable', file);
    $('quick-state').textContent = tasks.length ? 'Check the days and times with your timetable. Each class repeats every week.'
      : 'I found no classes in that. Is the whole table in the picture, and sharp?';
    if (tasks.length) $('photo').click();
    addDrafts(tasks);
    if (tasks.length) $('drafts').scrollIntoView({ block: 'nearest' });
  } catch (error) {
    $('quick-state').textContent = `${error.message} You can add your classes as lines and repeat them every week.`;
  } finally {
    $('photo-choose').disabled = false;
  }
};

for (const example of $('examples').querySelectorAll('button')) {
  example.onclick = () => { $('quick-text').value = example.textContent; $('quick-text').focus(); };
}
$('quick').onsubmit = async (e) => {
  e.preventDefault();
  const text = $('quick-text').value.trim();
  if (!text) { $('quick-text').focus(); return; }
  $('understand').disabled = true;
  $('quick-state').textContent = 'Reading your plan...';
  try {
    const { tasks, by } = await call('POST', 'understand', { text, day: PLAN.day > PLAN.today ? PLAN.day : null });
    $('quick-state').textContent = tasks.length ? `${by} filled in the table. Check it first.` : 'I found no task in that. Try other words, or add a line yourself.';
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

/** Show what is on screen as it is now: the day also has the line about the last change. */
function refresh() {
  return Promise.all([showPlan().then(() => !$('plan').hidden && window.showGoals?.()),   // the goals need its day
    !$('tasks-page').hidden && showTasks(), !$('plan').hidden && PLAN.week && showWeek()]);
}

/** Save something about a task, then show it. wait: ms to look at the tick before the row moves away. */
const change = (method, path, body, wait = 0) => call(method, path, body).then(() => new Promise((done) => { setTimeout(done, wait); })).then(refresh, (error) => { oops(error); PLAN.shown = SHOWN.tasks = SHOWN.week = SHOWN.goals = ''; return refresh(); });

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
      if (e.key === 'Enter' && !e.shiftKey) { e.preventDefault(); finish(true); }   // or Enter would also press the button again
      if (e.key === 'Escape') finish(false);
    };
    if (input.tagName === 'SELECT') input.onchange = () => finish(true);
    button.replaceWith(input);
    input.focus();
    input.select?.();
  };
  return button;
}

const choice = (options, value) => () => {
  const select = document.createElement('select');
  for (const [name, text] of Object.entries(options)) select.append(make('option', text, { value: name }));
  select.value = value;
  return select;
};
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

/** A Start needs a time, a Deadline needs a date, and an Event can do without. */
function saveType(row, kind) {
  const minutes = row.form.minutes || 60;
  if (kind === 'moment') return editRow(row, { kind, start: row.form.start || (row.start ? hhmm(row.start) : '09:00'), due: '', not_before: '', minutes: null });
  if (kind === 'deadline') return editRow(row, { kind, start: '', due: row.form.due || `${PLAN.day}T23:59`, minutes });
  return editRow(row, { kind, due: '', minutes });
}

/** Work with a deadline and no start of its own is split up. Without a deadline it's one piece again. */
function saveDue(row, due) {
  const kind = !due ? 'session' : row.form.start || row.form.due ? row.kind : 'deadline';
  return editRow(row, { due, kind });
}

function saveFinish(row, value) {
  if (!value) return;
  const [h, m] = value.split(':').map(Number);
  const start = new Date(row.start * 1000);
  const minutes = (h * 60 + m - start.getHours() * 60 - start.getMinutes() + 1440) % 1440;
  if (!minutes) return oops(new Error('The finish has to be after the start.'));
  return editRow(row, { minutes });
}

/** Buttons for what ADA wants to know about this task, or null. */
function asks(row) {
  const answers = {
    asking: [['Yes', 'yes'], ['Still working', 'more'], ['No', 'no']], check: [['Finished', 'yes'], ['Not finished', 'no']],
    decide: [['Do it now', 'now'], ['Make it smaller', 'smaller'], ['Drop it', 'drop']],
  }[row.status];
  if (!answers) return null;
  const box = make('div', '', { className: 'asks' });
  for (const [text, value] of answers) {
    const button = make('button', text, { type: 'button' });
    button.dataset.key = `${row.block || row.task} ask ${value}`;
    button.onclick = () => (row.status === 'decide' ? change('POST', `tasks/${row.task}/decide`, { choice: value })
      : change('POST', `blocks/${row.block}/answer`, { answer: value }));
    box.append(button);
  }
  return box;
}

/** Delete a task. Undo brings it back, so only a repeating one asks first: this one, or the later ones too? */
function deleteTask(row) {
  if (!row.form || row.form.repeat === 'never') return change('DELETE', 'tasks/' + row.task);
  const dialog = $('delete');
  $('delete-title').textContent = `Delete ${row.title}?`;
  $('delete-one').onclick = () => { dialog.close(); change('DELETE', 'tasks/' + row.task); };
  $('delete-all').onclick = () => { dialog.close(); change('DELETE', `tasks/${row.task}?coming=true`); };
  $('delete-no').onclick = () => dialog.close();
  return dialog.showModal();
}

function deleteButton(row) {
  const button = make('button', '', { type: 'button', className: 'delete', title: 'Delete', ariaLabel: `Delete: ${row.title}` });
  button.append(make('i', '\uE74D', { ariaHidden: 'true' }));
  button.dataset.key = `${row.block || row.task} Delete`;
  button.onclick = () => deleteTask(row);
  return button;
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
  cell.append(deleteButton(row));
  return cell;
}

const canMove = (row) => !row.fixed && ['upcoming', 'moved'].includes(row.status) && row.start * 1000 > Date.now();

function taskRow(row, number) {
  const line = document.createElement('tr');
  const over = ['done', 'missed'].includes(row.status);
  line.className = row.status === 'now' ? 'now-row' : over ? 'gone' : '';
  const locked = row.status === 'done' || (row.status === 'moved' && !canMove(row));
  const deadline = row.kind === 'deadline';

  const tick = make('input', '', { type: 'checkbox', className: 'circle', checked: row.status === 'done', disabled: !row.block });
  tick.setAttribute('aria-label', `${row.title} done`);
  tick.dataset.key = row.block + ' tick';
  tick.onchange = () => change('POST', `blocks/${row.block}/done`, { done: tick.checked }, 300);

  const title = td(cell(row, 'title', row.title, input('text', row.title), (value) => editRow(row, { title: value }), 'Task'));
  title.className = 'title';
  if (!['upcoming', 'done'].includes(row.status) && !(row.status === 'moved' && row.note)) title.append(make('span', STATUS[row.status], { className: 'tag ' + row.status }));
  if (row.note) title.append(make('small', row.note, { className: row.status === 'no_room' ? '' : 'why' }));
  title.append(asks(row) || '');

  const plain = (text) => td(text || '');
  const start = locked || deadline ? plain(row.start && clock(row.start))
    : td(cell(row, 'start', row.start ? clock(row.start) : '', input('time', row.start ? hhmm(row.start) : ''), (value) => editRow(row, { start: value }), 'Start'));
  if (!row.fixed && row.start && !locked) start.firstChild.classList?.add('chosen');
  if (row.start) start.title = row.fixed ? 'You chose this time, so it stays.' : 'ADA chose this time.';
  const finish = locked || deadline || !row.end ? plain(row.end && clock(row.end))
    : td(cell(row, 'finish', clock(row.end), input('time', hhmm(row.end)), (value) => saveFinish(row, value), 'Finish'));
  const size = locked || row.kind === 'moment' ? plain(span(row.minutes))
    : td(cell(row, 'length', span(row.minutes), input('text', span(row.form.minutes)), (value) => saveLength(row, value), deadline ? 'Work needed in all' : 'Length'));
  const [until, left] = row.due.replace(/^due /, '').split(', ');
  const due = row.kind === 'moment' ? null
    : cell(row, 'deadline', upper(until) || '–', input('datetime-local', row.form.due), (value) => saveDue(row, value), 'Deadline');
  if (!until) due?.classList.add('chosen');
  if (left) due.append(make('small', left));
  const notes = cell(row, 'notes', row.form.notes || '–', () => make('textarea', '', { value: row.form.notes, rows: 3, maxLength: 2000 }), (value) => editRow(row, { notes: value }), 'Notes');
  if (!row.form.notes) notes.classList.add('chosen');

  const importance = cell(row, 'priority', PRIORITIES[row.priority], choice(PRIORITIES, row.priority), (value) => editRow(row, { priority: value }), 'Priority');
  if (row.priority !== 'high') importance.classList.add('chosen');
  const type = locked ? plain(TYPES[row.kind]) : td(cell(row, 'type', TYPES[row.kind], choice(TYPES, row.kind), (value) => saveType(row, value), 'Type'));
  type.className = 'type ' + row.kind;
  line.append(td(String(number ?? '')), td(tick), title, type, start, finish, size, td(due),
    td(importance), td(notes), changesCell(row));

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

// --- An empty line, to type a new task into ---

const inMinutes = (time) => time.split(':').reduce((h, m) => h * 60 + Number(m));
const asTime = (minutes) => [Math.floor(minutes / 60) % 24, minutes % 60].map((n) => String(n).padStart(2, '0')).join(':');

const NOT_FOR = { moment: ['finish', 'length', 'due_day', 'due_time'], session: [], deadline: ['start', 'finish'] };   // cells a type has no use for

/** While I type the task, ADA fills in its type and time. What I fill in myself always stays. */
function addLine(title = '') {
  const open = $('fresh').querySelector('tr');
  if (open && !title) { open.querySelector('input').focus(); return; }
  const line = make('tr', '');
  const text = (label, placeholder, maxLength) => make('input', '', { ariaLabel: label, placeholder, maxLength, autocomplete: 'off' });
  const field = { title: text('Task', 'New task', 120), kind: choice(TYPES, 'session')(), start: make('input', '', { type: 'time', ariaLabel: 'Start' }),
    finish: make('input', '', { type: 'time', ariaLabel: 'Finish' }), length: text('Length', '1h', 20),
    due_day: make('input', '', { type: 'date', ariaLabel: 'Deadline date' }), due_time: make('input', '', { type: 'time', ariaLabel: 'Deadline time', hidden: true }),
    priority: choice(PRIORITIES, 'medium')(), notes: text('Notes', 'Notes', 2000) };
  field.kind.ariaLabel = 'Type';
  field.priority.ariaLabel = 'Priority';
  field.title.value = title;
  const hint = make('small', '', { className: 'why', role: 'status' });
  const mine = new Set();   // the fields I filled in
  let found = null;         // ADA's last guess
  let last = { work: Promise.resolve() };
  let timer = 0;
  const name = () => field.title.value.trim();
  const typed = () => name() || ['start', 'finish', 'length', 'due_day', 'notes'].some((part) => mine.has(part) && field[part].value.trim());

  const put = (part, value) => {
    if (mine.has(part)) return;
    field[part].value = value;
    field[part].classList.toggle('guess', Boolean(value));
  };
  const agree = () => {   // start, finish and length always agree, and only the cells of this type are open
    const minutes = minutesOf(field.length.value);
    if (field.start.value && minutes && field.kind.value === 'session') {
      field.finish.value = asTime(inMinutes(field.start.value) + minutes);
      field.finish.classList.toggle('guess', !mine.has('start') && !mine.has('length'));
    }
    for (const part of ['start', 'finish', 'length', 'due_day', 'due_time']) {
      const off = NOT_FOR[field.kind.value].includes(part);
      if (off) { field[part].value = ''; mine.delete(part); }
      field[part].disabled = off && field[part] !== document.activeElement;   // or the line would lose the focus
    }
    field.due_time.hidden = !field.due_day.value;
  };
  const explain = () => {
    const { kind, start, due_day } = field;
    const passed = found && !found.said.includes('day') && clock(new Date(`${found.day}T${start.value || '00:00'}`) / 1000);
    hint.textContent = !name() ? '' : found?.passed && !mine.has('start') && !mine.has('due_time') ? found.passed : kind.value === 'moment' && !start.value ? 'What time? Fill in Start.'
      : kind.value === 'deadline' && !due_day.value ? 'By when? Fill in Deadline.'
        : kind.value === 'session' && !start.value && found?.needs === 'start' ? 'What time? Leave Start empty and ADA finds a free hour.'
          : start.value && found && found.day !== PLAN.day
            ? `${found.day === dayAfter(PLAN.today, 1) ? 'Tomorrow' : longDay(found.day)}${passed ? `, because ${passed} has passed` : ''}.` : '';
    if (found?.by && !mine.has('kind')) hint.textContent += ` Type chosen by ${found.by}.`;
  };
  const look = async (body, key) => {
    let got;
    if (body.ask) hint.textContent = 'ADA is thinking...';
    try { got = await call('POST', 'guess', body); } catch { return; }   // the line works without a guess
    if (last.key !== key || !line.isConnected) return;
    found = { ...got, from: body.title };
    put('kind', got.kind);
    put('start', got.start);
    put('length', got.start || got.minutes !== 60 ? span(got.minutes) : '');
    if (!mine.has('length') && !got.start) put('finish', '');
    if (!mine.has('due_day')) {
      const [day = '', time = ''] = got.due.split('T');
      put('due_day', day);
      put('due_time', time);
    }
    agree();
    explain();
  };
  /** ask: Sarvam 105B too, if ADA doesn't know the words. The same line is never looked up twice. */
  const guess = (ask = false) => {
    clearTimeout(timer);
    const own = (part) => (mine.has(part) ? field[part].value : '');
    const body = { title: name(), day: PLAN.day, kind: own('kind'), start: own('start'), due: Boolean(own('due_day')),
      minutes: minutesOf(own('length')) || (own('finish') && 60) || '' };
    const key = JSON.stringify(body);
    if (last.key !== key) last = { key, work: look(body, key) };
    const now = last;
    if (ask && !now.asked) {
      now.asked = true;
      now.work = now.work.then(() => (now === last && name() && found && !found.sure ? look({ ...body, ask }, key) : null));
    }
    return now.work;
  };

  const read = () => {
    const kind = field.kind.value;
    const minutes = kind === 'moment' ? null : field.length.value.trim() ? minutesOf(field.length.value) : 60;
    const start = field.start.value || (field.finish.value && minutes ? asTime(inMinutes(field.finish.value) - minutes + 1440) : '');
    const due = field.due_day.value && `${field.due_day.value}T${field.due_time.value || '23:59'}`;
    return { title: found?.from === name() ? found.title : name(), kind, day: found && (start || found.said.includes('day')) ? found.day : PLAN.day,
      start, due, minutes, priority: field.priority.value, notes: field.notes.value, repeat: 'never' };
  };
  /** Marks a cell that I have to fill in. go: I pressed Enter, so go there. */
  const want = (part, go, wrong = true) => {
    field[part].classList.toggle('wrong', wrong);
    line.busy = false;
    if (go) field[part].focus();
  };
  /** next: open another line afterwards, as in a sheet */
  const save = async (next) => {
    if (line.busy) return;
    line.busy = true;   // or leaving the line would save it a second time
    if (!name()) { want('title', next); return; }
    if (field.length.value.trim() && !minutesOf(field.length.value)) {
      want('length', next);
      oops(new Error('Write a length such as 45m or 1h 30m.'));
      return;
    }
    await guess(true);
    if (!line.isConnected) return;   // Escape
    const task = read();
    if (task.kind === 'moment' && !task.start) { want('start', next); return; }
    if (task.kind === 'deadline' && !task.due) { want('due_day', next); return; }
    if (next && task.kind === 'session' && !task.start && found?.needs === 'start' && !line.told) {   // only once: ADA can find a time
      line.told = true;
      want('start', next, false);
      return;
    }
    try {
      await call('POST', 'tasks', { tasks: [task] });
    } catch (error) {
      oops(error);
      line.busy = false;
      return;
    }
    line.remove();
    await refresh();
    if (next) addLine();
  };
  line.oninput = ({ target }) => {
    const part = Object.keys(field).find((key) => field[key] === target);
    if (part !== 'title') mine.add(part);
    target.classList.remove('wrong', 'guess');
    if (part === 'finish' && field.start.value && target.value) {
      mine.add('length');
      field.length.value = span((inMinutes(target.value) - inMinutes(field.start.value) + 1440) % 1440);
      field.length.classList.remove('guess', 'wrong');
    } else if (part !== 'title' && part !== 'notes') agree();
    explain();
    clearTimeout(timer);
    timer = setTimeout(guess, 150);
  };
  field.title.onblur = () => name() && guess(true);
  line.onkeydown = (e) => {
    if (e.key === 'Enter' && e.target.tagName !== 'BUTTON') { e.preventDefault(); save(true); }
    if (e.key === 'Escape') { line.remove(); $('add-line').focus(); }
  };
  line.addEventListener('focusout', () => setTimeout(() => {   // still here if only the window lost the focus, or a calendar opened
    if (!line.isConnected || line.contains(document.activeElement)) return;
    if (typed()) save(false);
    else line.remove();
  }));
  const more = make('button', '⋯', { type: 'button', title: 'Repeat, alarm, link and more', ariaLabel: 'Repeat, alarm, link and more' });
  more.onclick = async () => {
    line.busy = true;
    await guess();
    const values = read();
    line.remove();
    newTask({ ...values, minutes: values.minutes || 60 });
  };
  const changes = td(more);
  changes.className = 'changes';
  line.append(td(), td(), td(field.title, hint), td(field.kind), td(field.start), td(field.finish), td(field.length), td(field.due_day, field.due_time), td(field.priority), td(field.notes), changes);
  $('fresh').append(line);
  field.title.focus();
  if (title) guess();
}
$('add-line').onclick = () => addLine();
$('plan-tomorrow').onclick = () => { goTo(dayAfter(PLAN.today, 1)); $('quick-text').focus(); };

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
  $('todo').replaceChildren(...plan.rows.filter((row) => !row.free).map((row) => taskRow(row, ++number)));
  $('add-part').hidden = $('planning').hidden = plan.day < plan.today;
  $('plan').classList.toggle('blank', !plan.rows.some((row) => !row.free) && !plan.done.length);   // then the box for my whole day is the main thing
  const free = plan.rows.filter((row) => row.free).map((row) => `${clock(row.start)} to ${clock(row.end)}`);
  $('free-text').textContent = free.length ? `Free: ${free.slice(0, 2).join(', ')}${free.length > 2 ? `, and ${free.length - 2} more` : ''}` : 'No free time left';
  $('late').hidden = plan.day !== plan.today || free.length > 0;
  $('quick-for').textContent = plan.day === plan.today ? '' : plan.day === dayAfter(plan.today, 1) ? 'for tomorrow' : `for ${longDay(plan.day)}`;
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
    item.append(text, button, deleteButton(task));
    return item;
  }));
  if (focused) [...document.querySelectorAll('[data-key]')].find((el) => el.dataset.key === focused)?.focus();

  $('warnings').replaceChildren(...plan.warnings.map((text) => make('li', text)));
  showMessage(plan);
  $('undo').hidden = !plan.message?.undo || plan.thinking;
  $('undo').onclick = () => change('POST', 'undo', { id: plan.message.undo });

  $('day').value = plan.day;
  showDay();
}

// --- What just happened. It has its own place beside the pages, so it never covers anything ---

const MESSAGE = { key: null, left: 0 };

function showMessage({ message, thinking }) {
  const text = thinking ? 'ADA is rearranging your day...' : (message?.text || '') + (message?.by ? ` Chosen by ${message.by}.` : '');
  const key = text + message?.undo;
  if (key !== MESSAGE.key) MESSAGE.left = text ? 10 : 0;
  MESSAGE.key = key;
  $('message-text').textContent = $('message-text').title = text;
  $('message').hidden = !text;
  $('message').classList.toggle('new', MESSAGE.left > 0);
}
/** After 10 seconds only a small line stays: "Last change: ... Undo" */
const shrinkMessage = () => { MESSAGE.left = 0; $('message').classList.remove('new'); };
$('message-close').onclick = shrinkMessage;
setInterval(() => { if (MESSAGE.left && !--MESSAGE.left) shrinkMessage(); }, 1000);

document.addEventListener('keydown', (e) => {
  if (!e.ctrlKey || e.shiftKey || e.altKey || document.querySelector('dialog[open]')) return;
  const key = e.key.toLowerCase();
  if (key === 'n') {
    e.preventDefault();
    if ($('plan').hidden) $('tab-plan').click();
    if (PLAN.week || PLAN.day < PLAN.today) goTo(PLAN.today);
    addLine();
  } else if (key === 'z' && !e.target.matches('input:not([type=checkbox]), textarea') && !$('undo').hidden) {
    e.preventDefault();
    $('undo').click();
  }
});

const longDay = (day) => new Date(day + 'T12:00').toLocaleDateString('en-GB', { weekday: 'long', day: 'numeric', month: 'long' });

/** The buttons above the timetable, and which of its two views is on. */
function showDay() {
  $('week-part').hidden = !PLAN.week;
  $('day-part').hidden = PLAN.week;
  $('week-view').setAttribute('aria-pressed', PLAN.week);
  $('day-view').setAttribute('aria-pressed', !PLAN.week);
  if (!PLAN.week) $('day-name').textContent = longDay(PLAN.day);   // drawWeek() names a week
}

function goTo(day, week = false) {
  PLAN.day = day;
  PLAN.week = week;
  PLAN.shown = SHOWN.week = SHOWN.goals = '';
  refresh();
}
$('week-view').onclick = () => goTo(PLAN.day, true);
$('day-view').onclick = () => goTo(PLAN.day);
$('day-today').onclick = () => goTo(PLAN.today, PLAN.week);
$('day-back').onclick = () => goTo(dayAfter(PLAN.day, PLAN.week ? -7 : -1), PLAN.week);
$('day-on').onclick = () => goTo(dayAfter(PLAN.day, PLAN.week ? 7 : 1), PLAN.week);
$('day').onchange = () => { if ($('day').value) goTo($('day').value, PLAN.week); };

// --- One task in a window of its own ---

/** row: a task that exists, or only { form } for a new one. */
function openDetails(row, focus = 'title') {
  const form = taskForm(row.form);
  $('details-title').textContent = row.task ? 'Edit task' : 'New task';
  $('details-form').replaceChildren(form);
  $('details-error').textContent = '';
  const fail = (error) => { $('details-error').textContent = error.message; };
  const act = (method, path, body) => call(method, path, body).then(() => { $('details').close(); return refresh(); }, fail);
  const save = async () => {
    const task = form.read();
    if (!task) return;
    $('details-save').disabled = true;   // a second press would add it twice
    await (row.task ? act('PUT', 'tasks/' + row.task, task) : act('POST', 'tasks', { tasks: [task] }));
    $('details-save').disabled = false;
  };
  form.onsubmit = (e) => { e.preventDefault(); save(); };
  form.onkeydown = (e) => {
    if (e.key === 'Enter' && e.target.tagName === 'INPUT') { e.preventDefault(); if (!$('details-save').disabled) save(); }
  };
  $('details-save').onclick = save;
  const done = row.status === 'done';
  for (const id of ['details-finish', 'details-delete']) $(id).hidden = !row.task;
  $('details-finish').textContent = done ? 'Not done yet' : 'Mark complete';
  $('details-finish').onclick = () => act('POST', `tasks/${row.task}/${done ? 'reopen' : 'finish'}`);
  $('details-delete').onclick = () => { $('details').close(); deleteTask(row); };
  $('details').showModal();
  form.elements[focus].focus();
}
$('details-close').onclick = () => $('details').close();

/** The form for a new task. A length is filled in, so a name and Enter are enough. */
function newTask(values) {
  const shown = !$('plan').hidden && !PLAN.week && PLAN.day > PLAN.today ? PLAN.day : PLAN.today;
  openDetails({ form: { kind: 'session', day: shown, minutes: 60, repeat: 'never', priority: 'medium', ...values } });
}
