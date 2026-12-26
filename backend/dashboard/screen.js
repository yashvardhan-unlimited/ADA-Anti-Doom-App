// The Screen time page, and its two tiles on Today.

const FEW = 8;   // apps shown before "Show all"
const SCREEN = { day: null, shown: '', all: false };

/** Bars side by side. items: [{ seconds, name, under, press, chosen }] */
function drawBars(box, items) {
  const most = Math.max(...items.map((i) => i.seconds));
  const step = [300, 600, 900, 1800, 3600, 7200, 14400, 21600].find((s) => most <= s * 2) || 43200;   // two lines that are easy to read
  box.style.setProperty('--count', items.length);
  const lines = [2, 1].map((n) => { const line = make('span', length(step * n), { className: 'line-at' }); line.style.top = `${100 - n * 50}%`; return line; });
  const plot = make('div', '', { className: 'plot' });
  plot.append(...lines, ...items.map((item) => {
    const bar = make(item.press ? 'button' : 'div', '', { className: 'bar' + (item.chosen ? ' chosen' : '') });
    if (item.press) { bar.type = 'button'; bar.onclick = item.press; } else if (item.seconds) bar.tabIndex = 0;
    const text = `${item.name}: ${item.seconds ? length(item.seconds) : 'nothing'}`;
    if (!item.press) bar.setAttribute('role', 'img');
    bar.setAttribute('aria-label', text);
    bar.dataset.key = 'bar ' + item.name;
    bar.onpointerenter = bar.onfocus = () => { $('screen-tip').textContent = text; };
    const fill = make('i', '');
    fill.style.height = item.seconds ? `max(2px, ${item.seconds / step * 50}%)` : 0;
    bar.append(fill);
    return bar;
  }));
  const under = make('div', '', { className: 'under' });
  under.append(...items.map((item) => make('span', item.under)));
  box.replaceChildren(plot, under);
}

const hourName = (h) => new Date(2026, 0, 1, h).toLocaleTimeString('en-US', { hour: 'numeric' });

async function showScreen() {
  const onToday = !$('tasks-page').hidden;
  if (!onToday && $('screen-page').hidden) return;
  const day = onToday ? null : SCREEN.day;
  const s = await call('GET', 'screen' + (day ? '?day=' + day : '')).catch(() => null);   // show() already says that ADA isn't running
  if (!s) return;
  if (s.day === s.today) {
    $('tile-screen').textContent = !s.on ? 'Off' : s.total ? length(s.total) : 'None yet';
    $('tile-span').textContent = s.attention_span ? length(s.attention_span) : s.on ? 'None yet' : 'Off';
  }
  if (onToday || (day || s.today) !== s.day) return;
  const key = JSON.stringify([s, SCREEN.all]);
  if (key === SCREEN.shown || $('apps').contains(document.activeElement)) return;   // don't close a list I'm choosing from
  SCREEN.shown = key;

  const isToday = s.day === s.today;
  $('screen-day').textContent = isToday ? 'Screen time today' : longDay(s.day);
  $('screen-today').hidden = isToday;
  $('screen-off').hidden = s.on;
  const before = s.week[s.week.findIndex((d) => d.day === s.day) - 1]?.seconds;
  const numbers = [['Total', s.total ? length(s.total) : 'None yet'],
    ['Attention span', s.attention_span ? length(s.attention_span) : 'None yet', 'Average time on one app or website'],
    ['Longest stay', s.longest ? length(s.longest) : 'None yet', 'Without leaving it'],
    ['Switches', String(s.switches), 'From one app or website to another'],
    ['The day before', before ? length(before) : 'No data', before && s.total ? `${length(Math.abs(s.total - before))} ${s.total > before ? 'more' : 'less'} ${isToday ? 'today' : 'on this day'}` : '']];
  $('screen-numbers').replaceChildren(...numbers.map(([name, value, why]) => {
    const pair = make('div', '');
    pair.append(make('dt', name), make('dd', value));
    if (why) pair.append(make('dd', why, { className: 'why' }));
    return pair;
  }));

  const focused = document.activeElement?.dataset?.key;
  drawBars($('hours'), s.hours.map((seconds, h) => ({ seconds, name: `${hourName(h)} to ${hourName(h + 1)}`, under: h % 6 ? '' : hourName(h) })));
  drawBars($('days'), s.week.map((d) => ({ seconds: d.seconds, name: longDay(d.day), chosen: d.day === s.day,
    under: new Date(d.day + 'T12:00').toLocaleDateString('en-GB', { weekday: 'short' }),
    press: () => { SCREEN.day = d.day === s.today ? null : d.day; showScreen(); } })));
  if (focused) [...document.querySelectorAll('.bar')].find((el) => el.dataset.key === focused)?.focus();
  else $('screen-tip').textContent = 'Point at a bar to see its time. Press a day to open it.';

  $('apps-part').hidden = !s.apps.length;
  $('more-apps').hidden = s.apps.length <= FEW;
  $('more-apps').textContent = SCREEN.all ? 'Show fewer' : `Show all ${s.apps.length}`;
  $('apps').replaceChildren(...s.apps.slice(0, SCREEN.all ? undefined : FEW).map((app) => {
    const item = make('li', '');
    const name = make('span', appName(app.key));
    const meter = make('i', '', { className: 'meter' });
    meter.style.setProperty('--part', `${app.seconds / s.apps[0].seconds * 100}%`);
    name.append(meter);
    item.append(name, make('b', length(app.seconds)));
    if (app.group === 'neutral') return item;
    const select = make('select', '');
    select.setAttribute('aria-label', `What ${appName(app.key)} is for`);
    if (!app.group) select.append(make('option', 'Not sorted', { value: '' }));
    for (const [value, text] of Object.entries(GROUPS)) select.append(make('option', text, { value }));
    select.value = app.group || '';
    select.onchange = () => { select.blur(); call('PUT', 'groups', { key: app.key, group: select.value }).then(() => { showToday(); return showScreen(); }, oops); };
    item.append(select);
    return item;
  }));
}
$('more-apps').onclick = () => { SCREEN.all = !SCREEN.all; showScreen(); };
$('screen-today').onclick = () => { SCREEN.day = null; showScreen(); };
showScreen();
setInterval(showScreen, 5000);
