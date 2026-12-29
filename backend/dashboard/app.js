// What every page shares, study sessions, videos and Settings. All tasks and the week: tasks.js. The day: plan.js. Goals: goals.js.
const $ = (id) => document.getElementById(id);

/** Ask ADA for something. Throws an Error with words I can read if it doesn't work. */
async function call(method, path, body) {
  let r;
  try {
    r = await fetch('/api/' + path, {
      method, body: body instanceof Blob ? body : body && JSON.stringify(body),
      headers: { 'X-ADA-Client': 'dashboard', 'Content-Type': body instanceof Blob ? body.type : 'application/json' } });
  } catch {
    throw new Error('ADA is not running. Start it again.');
  }
  const answer = await r.json().catch(() => null);
  if (!r.ok) throw new Error(typeof answer?.detail === 'string' ? answer.detail : 'Something went wrong in ADA.');
  return answer;
}

let alertTimer;
function oops(error) {
  $('alert').textContent = error.message;
  $('alert').hidden = false;
  clearTimeout(alertTimer);
  alertTimer = setTimeout(() => { $('alert').hidden = true; }, 8000);
}

// --- Tabs ---

const tabs = [...document.querySelectorAll('[role=tab]')];
function openTab(tab, focus) {
  for (const t of tabs) {
    t.setAttribute('aria-selected', t === tab);
    t.tabIndex = t === tab ? 0 : -1;
    $(t.getAttribute('aria-controls')).hidden = t !== tab;
  }
  window.refresh?.();   // these aren't there yet while the page loads
  window.showAlarms?.();
  window.showScreen?.();
  window.showHealth?.();
  window.showVoices?.();
  window.lookSync?.();
  window.lookFriends?.();
  history.replaceState(null, '', '#/' + tab.id.slice(4));   // with a /, or the browser scrolls to that section
  if (focus) tab.focus();
}
tabs.forEach((tab, n) => {
  tab.onclick = () => openTab(tab);
  tab.onkeydown = (e) => {
    const step = { ArrowRight: 1, ArrowDown: 1, ArrowLeft: -1, ArrowUp: -1 }[e.key];
    if (step) openTab(tabs[(n + step + tabs.length) % tabs.length], true);
  };
});
openTab($('tab-' + location.hash.slice(2)) || tabs[0]);
for (const tile of document.querySelectorAll('[data-tab]')) tile.onclick = () => openTab($(tile.dataset.tab), true);

// --- Videos and focus ---

const LABELS = { study: 'Study', aside: 'Study, but not for this task', distraction: 'Distraction', unsure: 'Not sure' };
let videosShown;

function showVideos(videos) {
  if (JSON.stringify(videos) === videosShown) return;   // don't rebuild a button while it is being pressed
  videosShown = JSON.stringify(videos);
  $('no-videos').hidden = videos.length > 0;
  $('videos').replaceChildren(...videos.map((v) => {
    const item = document.createElement('li');
    const text = document.createElement('span');
    const label = document.createElement('small');
    label.textContent = LABELS[v.label];
    label.className = 'tag ' + v.label;
    text.append(v.title, label);
    const study = v.label !== 'study';
    const button = document.createElement('button');
    button.textContent = study ? 'Mark as study' : 'Mark as distraction';
    button.onclick = () => call('PUT', 'videos/' + v.id, { study }).then(show, oops);
    item.append(text, button);
    return item;
  }));
}

const make = (tag, text, props = {}) => Object.assign(document.createElement(tag), { textContent: text, ...props });
const clock = (t) => new Date(t * 1000).toLocaleTimeString('en-US', { hour: 'numeric', minute: '2-digit' });
const NAMES = { code: 'VS Code', chrome: 'Chrome', msedge: 'Edge', brave: 'Brave', explorer: 'File Explorer', ada: 'ADA', winword: 'Word',
  excel: 'Excel', powerpnt: 'PowerPoint', windowsterminal: 'Terminal', whatsapp: 'WhatsApp', 'whatsapp.root': 'WhatsApp' };
/** "code.exe" -> "VS Code", "obs64.exe" -> "Obs64". A website keeps its name. */
function appName(key) {
  const name = key.replace(/\.exe$/, '');
  return NAMES[name] || (key.endsWith('.exe') || key.includes(' ') ? name[0].toUpperCase() + name.slice(1) : name);
}
function length(seconds) {
  if (seconds === null) return 'None yet';
  if (seconds < 60) return `${Math.round(seconds)} s`;
  const minutes = Math.round(seconds / 60);
  return minutes < 60 ? `${minutes} min` : `${Math.floor(minutes / 60)} h${minutes % 60 ? ` ${minutes % 60} min` : ''}`;
}

const STATES = { studying: 'Studying', practising: 'Practising', distracted: 'Distracted',
  break: 'Break', away: 'Away', unsorted: 'Not sorted' };
const APP_TYPES = { study: 'Study', work: 'Work', social: 'Social', chat: 'Chat', music: 'Music', games: 'Games', movies: 'Movies', other: 'Other' };
const TIP = 'Point at a bar to see what it was.';

function showTimeline(segments) {
  $('timeline').hidden = !segments.length;
  if (!segments.length || $('lanes').matches(':hover, :focus-within')) return;   // don't move bars under the pointer
  const start = segments[0].start;
  const total = segments[segments.length - 1].end - start || 1;
  const describe = (s) => `${STATES[s.state]}${s.what ? `, ${appName(s.what)}` : ''}: ` +
    `${clock(s.start)}, ${length(s.end - s.start)}`;
  $('lanes').replaceChildren(...Object.keys(STATES).filter((k) => segments.some((s) => s.state === k)).map((k) => {
    const lane = make('div', '', { className: 'lane' });
    const track = make('div', '', { className: 'track' });
    for (const s of segments.filter((s) => s.state === k)) {
      const bar = make('i', '', { tabIndex: 0 });
      bar.setAttribute('role', 'img');
      bar.setAttribute('aria-label', describe(s));
      bar.style.cssText = `left:${(s.start - start) / total * 100}%;width:${(s.end - s.start) / total * 100}%;background:var(--${k})`;
      bar.onpointerenter = bar.onfocus = () => { $('tip').textContent = describe(s); };
      bar.onpointerleave = bar.onblur = () => { $('tip').textContent = TIP; };
      track.append(bar);
    }
    lane.append(make('span', STATES[k]), track);
    return lane;
  }));
  $('from').textContent = clock(start);
  $('to').textContent = clock(start + total);
  $('tip').textContent = TIP;
  $('rows').replaceChildren(...segments.map((s) => {
    const row = document.createElement('tr');
    row.append(make('td', clock(s.start)), make('td', STATES[s.state]),
      make('td', appName(s.what)), make('td', length(s.end - s.start)));
    return row;
  }));
}

let sessionOn = false;
async function showToday() {
  let t;
  try {
    t = await call('GET', 'today');
  } catch {
    return;   // show() already says that ADA isn't running
  }
  sessionOn = t.session;
  $('session').textContent = sessionOn ? 'Stop studying' : 'Start studying';
  $('state').textContent = sessionOn ? (STATES[t.state] || 'Starting...') : 'Not studying';
  $('state-detail').textContent = t.effective ? `${length(t.effective)} of effective study today` : 'No study time yet today';
  $('now').classList.toggle('on', sessionOn);
  $('numbers').hidden = !t.timeline.length;
  const numbers = [['Effective study', t.effective ? length(t.effective) : 'None yet'],
    ['Average streak', length(t.attention_span)], ['Longest streak', length(t.longest)],
    ['Recovery time', length(t.recovery)],
    ['Biggest distraction', t.biggest_distraction ? appName(t.biggest_distraction) : 'None yet']];
  $('numbers').replaceChildren(...numbers.map(([name, value]) => {
    const pair = document.createElement('div');
    pair.append(make('dt', name), make('dd', value));
    return pair;
  }));
  $('no-focus').hidden = t.timeline.length > 0;
  showTimeline(t.timeline.length ? t.timeline[t.timeline.length - 1] : []);
}

$('talk').onclick = () => call('POST', 'talk').catch(oops);   // she listens on her own card
$('session').onclick = () => call('POST', 'session', { on: !sessionOn }).then(showToday, oops);

// --- The top of the page ---

async function show() {
  let s;
  try {
    s = await call('GET', 'status');
  } catch {
    $('count').textContent = 'ADA is not running';
    $('detail').textContent = 'Start it again to see your day.';
    $('trouble').hidden = false;
    window.stopListening?.();   // the microphone mustn't stay on for an ADA that is gone
    $('trouble').textContent = 'ADA has stopped, so nothing is saved, no alarm rings and Shorts and Reels are open. Start ADA again. This page then goes on by itself.';
    return;
  }
  if (version && version !== s.version) location.reload();   // a newer ADA runs now
  version = s.version;
  if (theme !== s.theme) $('theme').href = 'theme.css?' + (theme = s.theme);
  showVideos(s.videos);
  showRinging(s);
  showRobot(s.robot, s.startup);
  showUpdate(s.update);
  showCalls(s);
  if (s.page) openTab($(`tab-${s.page}`));   // I asked the robot to open it
  $('demo').hidden = !s.demo;
  $('release').textContent = s.release;
  $('trouble').hidden = !s.trouble;
  $('trouble').textContent = s.trouble && `${s.trouble} Until then, ADA can't speak, check videos or plan from words.`;
  $('key-state').textContent = s.has_key
    ? 'ADA has a key. Save another one to replace it.'
    : "No key yet, so ADA's voice, video check and planning from text are off. Windows keeps the key for you, and ADA never shows it.";
  $('dots').replaceChildren(...Array.from({ length: s.scroll_limit > 10 ? 0 : s.scroll_limit }, (_, n) => make('b', '', { className: n < s.scrolls_left ? '' : 'used' })));
  $('count').parentElement.classList.toggle('locked', Boolean(s.locked_until));
  if (s.locked_until) {
    const seconds = Math.max(0, Math.ceil((s.locked_until - Date.now()) / 1000));
    $('count').textContent = 'Feed locked';
    $('detail').textContent = `Opens again in ${Math.floor(seconds / 60)}:${String(seconds % 60).padStart(2, '0')}`;
  } else {
    $('count').textContent = `${s.scrolls_left} ${s.scrolls_left === 1 ? 'scroll' : 'scrolls'} left`;
    $('detail').textContent = `Then Shorts and Reels lock for ${length(s.lock_minutes * 60)}`;
  }
  showTask(s.task);
  // "Next: Micrograd, tomorrow 10 AM". Until something starts, that is the headline.
  const waiting = s.next && !s.next.running && s.task.by !== 'me';
  const line = s.next ? `Next: ${s.next.title}, ${s.next.when}` : '';
  $('task').textContent = waiting ? line : s.task.title || 'No task yet';
  $('next').textContent = waiting ? '' : line;
  return s;
}

let version, theme;   // of the ADA that gave me this page, and what it wears
let taskNow = { title: '', link: '' };
function showTask(task) {
  if ($('task-detail').firstChild && JSON.stringify(task) === JSON.stringify(taskNow)) return;
  taskNow = task;
  const mine = task.by === 'me' && task.title;
  const other = make('button', mine ? 'Change' : task.title ? 'Work on something else' : 'Choose one', { type: 'button', className: 'link', id: 'work-on' });
  other.onclick = () => {
    $('other-task').value = mine ? task.title : '';
    $('other-link').value = mine ? task.link : '';
    $('other-error').textContent = '';
    $('other-back').hidden = !mine;
    $('other').showModal();
  };
  $('task-detail').replaceChildren(mine ? 'Until your next task starts. ' : '', other);
}
showTask({ title: '', link: '', by: 'plan' });

const setTask = (title, link) => call('PUT', 'task', { title, link }).then(() => { $('other').close(); show(); },
  (error) => { $('other-error').textContent = error.message; });
$('other-form').onsubmit = (e) => {
  e.preventDefault();
  if ($('other-task').value.trim()) setTask($('other-task').value, $('other-link').value);
  else $('other-error').textContent = 'What do you want to work on?';
};
$('other-back').onclick = () => setTask('', '');
$('other-close').onclick = () => $('other').close();

// --- Settings ---

const saved = (id, text) => { $(id).textContent = text; setTimeout(() => { $(id).textContent = ''; }, 5000); };

let known;   // the settings as ADA has them
const CHOICES = ['scrolls', 'lock_minutes'], LOOKS = ['theme', 'accent'];

$('settings').onsubmit = (e) => {
  e.preventDefault();
  const { elements } = $('settings');
  const mine = {
    ...known,   // also what the Voices page sets
    ...Object.fromEntries(CHOICES.map((name) => [name, Number(elements[name].value || known[name])])),
    ...Object.fromEntries(LOOKS.map((name) => [name, elements[name].value])), screen_time: $('screen-on').checked,
    updates: $('updates').checked, calls: Number($('calls').value),
    name: $('name').value, language: $('language').value, voice: $('voice').checked, gap: Number($('gap').value),
    weekday: [$('weekday-from').value, $('weekday-to').value], weekend: [$('weekend-from').value, $('weekend-to').value],
  };
  call('PUT', 'settings', mine).then(() => { known = mine; saved('settings-saved', 'Saved'); $('settings-save').disabled = true; show(); }, (error) => saved('settings-saved', error.message));
};
$('settings').oninput = (e) => {
  $('settings-save').disabled = false;
  if (['radio', 'checkbox'].includes(e.target.type)) $('settings').requestSubmit();   // nothing more to type, so save it now
};

$('key-form').onsubmit = (e) => {
  e.preventDefault();
  call('PUT', 'key', { key: $('key').value }).then(() => {
    $('key').value = '';
    saved('key-saved', 'Saved');
    show();
  }, (error) => saved('key-saved', error.message));
};

function fillSettings(s) {
  known = s;
  for (const name of [...CHOICES, ...LOOKS]) $('settings').elements[name].value = s[name];
  $('screen-on').checked = s.screen_time;
  $('updates').checked = s.updates;
  $('calls').value = s.calls;
  $('name').value = s.name;
  $('language').value = s.language;
  $('voice').checked = s.voice;
  window.listVoices?.();
  $('gap').value = s.gap;
  for (const days of ['weekday', 'weekend']) [$(days + '-from').value, $(days + '-to').value] = s[days];
  $('settings-save').disabled = true;
}

// --- First run, starting with Windows, and deleting everything ---

const setStartup = (on) => call('PUT', 'startup', { on });
$('startup').onchange = () => setStartup($('startup').checked).then(show, oops);

$('welcome').oncancel = (e) => e.preventDefault();   // Escape would skip what ADA looks at
$('welcome-form').onsubmit = async (e) => {
  e.preventDefault();
  try {
    if ($('welcome-key').value.trim()) await call('PUT', 'key', { key: $('welcome-key').value });
    if ($('welcome-startup').checked) await setStartup(true);
    await call('PUT', 'settings', { name: $('welcome-name').value, language: $('welcome-language').value });
    $('welcome-key').value = '';
    $('welcome').close();
    start();
    if (e.submitter?.id === 'welcome-account') openTab($('tab-account'), true); else $('add-line').focus();
  } catch (error) {
    $('welcome-error').textContent = error.message;
  }
};

// --- Export, import, updates, health and shortcuts ---

$('backup').onclick = async () => {
  try {
    const found = await call('GET', 'backup');
    const link = make('a', '', { href: URL.createObjectURL(new Blob([JSON.stringify(found)], { type: 'application/json' })), download: `ADA backup ${found.made.slice(0, 10)}.json` });
    link.click();
    setTimeout(() => URL.revokeObjectURL(link.href), 60000);
  } catch (error) { oops(error); }
};
let restoring;
$('restore').onclick = () => $('restore-file').click();
$('restore-file').onchange = async (e) => {
  const [file] = e.target.files;
  e.target.value = '';   // or the same file can't be chosen twice
  if (!file) return;
  try {
    restoring = JSON.parse(await file.text());
    if (restoring.program !== 'ADA') throw new Error();
  } catch { return oops(new Error("That file isn't a file from ADA.")); }
  $('restore-what').textContent = `${file.name}, made on ${restoring.made}, tasks in it: ${restoring.tables?.tasks?.length ?? 0}.`;
  $('restore-error').textContent = '';
  $('restore-sure').showModal();
};
$('restore-no').onclick = () => $('restore-sure').close();
$('restore-yes').onclick = () => call('POST', 'backup', restoring).then(() => location.reload(), (error) => { $('restore-error').textContent = error.message; });

$('update').onclick = async () => {
  $('update').disabled = true;
  $('update-found').hidden = false;
  $('update-found').textContent = 'Asking GitHub...';
  try {
    $('update-found').textContent = (await call('GET', 'update')).text;
    if ((await show())?.update) { $('update-title').tabIndex = -1; $('update-title').focus(); }
  } catch (error) { $('update-found').textContent = error.message; }
  $('update').disabled = false;
};

let update;   // the newer version that is shown
function showUpdate(found) {
  $('update-badge').hidden = !found;
  if (JSON.stringify(found) === JSON.stringify(update)) return;
  update = found;
  $('update-new').hidden = !found;
  if (!found) return;
  $('update-title').textContent = `Update available: ADA ${found.version}`;
  $('update-news').textContent = found.news || 'The release has no notes.';
  $('update-page').href = found.link;
  $('update-get').hidden = !found.safe;
  $('update-get').textContent = found.ready ? 'Open the installer' : 'Download it';
  $('update-state').textContent = found.ready ? 'Downloaded and checked. Windows installs it when you open it, and your data stays.'
    : found.safe ? '' : 'ADA can\'t check this one by herself, so download it from the release page.';
}
$('update-get').onclick = async () => {
  $('update-get').disabled = true;
  if (!update.ready) $('update-state').textContent = 'Downloading. This can take a few minutes...';
  try { await call('POST', `update/${update.ready ? 'open' : 'download'}`); } catch (error) { $('update-state').textContent = error.message; }
  $('update-get').disabled = false;
  show();
};

function showCalls({ calls, settings }) {
  const total = Object.values(calls).reduce((sum, n) => sum + n, 0);
  const text = total ? `Today: ${total} of ${settings.calls}. ${Object.entries(calls).map(([name, n]) => `${name} ${n}`).join(', ')}.` : `None yet today, of ${settings.calls}.`;
  if ($('calls-today').textContent !== text) $('calls-today').textContent = text;
}

const HEALTH = { ok: '✓', off: '–', bad: '!' };
async function showHealth() {
  if ($('settings-page').hidden) return;
  try {
    $('health').replaceChildren(...(await call('GET', 'health')).map(({ name, state, text }) => {
      const pair = make('div', '', { className: state });
      const sign = make('b', HEALTH[state]);
      sign.setAttribute('aria-hidden', 'true');
      const title = make('dt', '');
      title.append(sign, name);
      pair.append(title, make('dd', text));
      return pair;
    }));
  } catch (error) { $('health').replaceChildren(make('dd', error.message)); }
}
$('health-again').onclick = showHealth;
$('report').onclick = () => call('GET', 'report').then(({ text }) => {
  $('report-text').value = text;
  $('report-copied').textContent = '';
  $('report-show').showModal();
  $('report-text').setSelectionRange(0, 0);
  $('report-text').scrollTop = 0;
}, oops);
$('report-copy').onclick = async () => {
  $('report-text').select();
  try { await navigator.clipboard.writeText($('report-text').value); } catch { document.execCommand('copy'); }
  saved('report-copied', 'Copied');
};
$('report-close').onclick = () => $('report-show').close();
$('folder').onclick = () => call('POST', 'folder').catch(oops);

$('keys-open').onclick = () => $('keys').showModal();
$('keys-close').onclick = () => $('keys').close();
document.addEventListener('keydown', (e) => {
  if (e.ctrlKey || document.querySelector('dialog[open]')) return;
  if (e.altKey && tabs[e.key - 1]) { e.preventDefault(); openTab(tabs[e.key - 1], true); }
  if (e.key === '?' && !e.altKey && !e.target.matches('input:not([type=checkbox], [type=radio], [type=range]), textarea, select')) { e.preventDefault(); $('keys').showModal(); }
});

$('forget').onclick = () => $('forget-sure').showModal();
$('forget-no').onclick = () => $('forget-sure').close();
$('forget-yes').onclick = () => call('POST', 'forget').then(({ left }) => {
  if (!left) return location.assign('/');
  $('forget-sure').close();
  $('left-text').textContent = left;
  $('left').showModal();
}, oops);
$('left').onclose = () => location.assign('/');
$('left-close').onclick = () => $('left').close();

function start() {
  show().then((s) => {
    if (!s) return;
    fillSettings(s.settings);
    $('startup').checked = s.startup;
    if (s.new && !$('welcome').open) $('welcome').showModal();
  });
}
addEventListener('DOMContentLoaded', () => {   // once the other files are here too: show() uses them
  start();
  setInterval(show, 1000);
  showToday();
  setInterval(showToday, 2000);
});
