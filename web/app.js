// The plan box and the timetable. The plan lives in this tab only.
const $ = id => document.getElementById(id);
const make = (tag, className, ...children) => {
  const el = Object.assign(document.createElement(tag), { className });
  el.append(...children.filter(child => child !== ''));
  return el;
};
const india = options => new Intl.DateTimeFormat('en-IN', { timeZone: 'Asia/Kolkata', ...options });
const clockFormat = india({ hour: 'numeric', minute: '2-digit', hour12: true });
const dayFormat = india({ weekday: 'long', day: 'numeric', month: 'long' });
const clock = seconds => clockFormat.format(seconds * 1000).replace(':00', '').toUpperCase();
const lengthText = minutes => [Math.floor(minutes / 60) && `${Math.floor(minutes / 60)}h`, minutes % 60 && `${minutes % 60}m`].filter(Boolean).join(' ');

let plan = null;  // what ADA sent, to send along with the next request
let nextTask = '';  // for the simulation of the lock

async function ask(path, body, waiting) {
  $('error').hidden = true;
  $('busy').textContent = waiting;
  document.querySelectorAll('#make, #days button').forEach(button => { button.disabled = true; });
  try {
    const answer = await fetch(path, { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(body), signal: AbortSignal.timeout(60000) });
    const found = await answer.json();
    if (!answer.ok) throw new Error(typeof found.detail === 'string' ? found.detail : "ADA couldn't read that. Please write it another way.");
    return found;
  } catch (error) {
    const lost = error instanceof TypeError || error instanceof SyntaxError || error.name === 'TimeoutError';
    $('error').textContent = lost ? "ADA's server didn't answer. It may be waking up: please try again in a minute." : error.message;
    $('error').hidden = false;
    $('error').scrollIntoView({ block: 'center' });
    return null;
  } finally {
    $('busy').textContent = '';
    document.querySelectorAll('#make, #days button').forEach(button => { button.disabled = false; });
  }
}

function dayName(day, today) {
  const at = text => Date.parse(`${text}T12:00:00+05:30`);
  const away = Math.round((at(day) - at(today)) / 864e5);
  return `${{ 0: 'Today, ', 1: 'Tomorrow, ' }[away] ?? ''}${dayFormat.format(at(day))}`;
}

function rowOf(row) {
  const time = row.start === null ? 'No time' : row.end === null ? clock(row.start) : `${clock(row.start)} to ${clock(row.end)}`;
  const moved = row.note.startsWith('Moved');
  const live = row.block && ['upcoming', 'now', 'moved'].includes(row.status) && !(row.status === 'moved' && row.end < plan.now);
  const facts = [row.minutes && lengthText(row.minutes), row.priority !== 'medium' && `${row.priority} priority`, row.due,
    { done: 'Done', missed: 'Missed' }[row.status]].filter(Boolean).join(' · ');
  const note = row.status === 'decide' ? 'ADA moved it three times. In the app she would now ask: do it now, make it smaller, or drop it?' : row.note;
  const button = make('button', 'quiet', 'I missed this');
  button.type = 'button';
  button.setAttribute('aria-label', `I missed ${row.title}`);
  button.onclick = () => miss(row);
  const gone = row.status === 'moved' && !live;
  return make('li', gone ? 'gone' : live && moved ? 'moved' : row.status,
    make('time', '', time), make('span', '', make('strong', '', row.title), make('small', '', facts), note && !gone ? make('small', 'why', note) : ''), live ? button : '');
}

function show(found, news) {
  plan = found.plan;
  $('plan').hidden = false;
  $('news').replaceChildren(...news);
  $('clock').textContent = `${found.pretend ? 'Pretend it is' : 'It is'} ${clock(found.now)}, ${dayName(found.today, found.today).replace('Today, ', '')}`;
  $('days').replaceChildren(...found.days.flatMap(({ day, rows }) => [make('h4', 'day', dayName(day, found.today)), make('ul', '', ...rows.map(rowOf))]));
  $('notes').replaceChildren(...[...(found.assumed ?? []).map(text => `ADA assumed: ${text}`), ...(found.notes ?? []), ...found.dropped.map(text => `Dropped: ${text}`)].map(text => make('li', '', text)));
  const left = found.days.flatMap(({ rows }) => rows).filter(row => row.block && row.end !== null && row.end > found.now && ['upcoming', 'now', 'moved'].includes(row.status));
  nextTask = left[0]?.title ?? '';
  $('news').scrollIntoView({ block: 'start' });
  $('news').focus({ preventScroll: true });
}

const who = found => make('span', 'soft', found.rules || (found.by.startsWith('Sarvam') ? `${found.by} did this. ADA's rules checked it.` : "ADA's own rules did this."));

$('form').onsubmit = async event => {
  event.preventDefault();
  const found = await ask('api/plan', { text: $('text').value }, 'ADA is reading your plan…');
  if (found) show(found, [make('strong', '', 'Your timetable is ready. Now press "I missed this" on a task.'), who(found)]);
};

async function miss(row) {
  const found = await ask('api/missed', { plan, block: row.block }, 'ADA is looking for a new time…');
  if (found) show({ ...found, pretend: true }, [make('strong', '', found.text || `${row.title} missed.`), found.why ? make('span', '', `Why: ${found.why}. `) : '', who(found)].filter(Boolean));
}

$('examples').onclick = event => {
  if (event.target.tagName !== 'BUTTON') return;
  $('text').value = event.target.textContent;
  $('text').focus();
};
