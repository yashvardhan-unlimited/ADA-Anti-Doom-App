// The Alarms page, and the bar that shows while one rings.

const DAYS = ['Mon', 'Tue', 'Wed', 'Thu', 'Fri', 'Sat', 'Sun'];
const time12 = (hm) => new Date(`2026-01-01T${hm}`).toLocaleTimeString('en-US', { hour: 'numeric', minute: '2-digit' });
let alarmsShown;

function daysText(days) {
  const all = days.join('');
  return { '': 'Once', '0123456': 'Every day', '01234': 'Monday to Friday', '56': 'Saturday and Sunday' }[all] ?? days.map((n) => DAYS[n]).join(', ');
}

/** "in 9 h 5 min" */
const until = (t) => { const seconds = t - Date.now() / 1000; return seconds < 60 ? 'in less than a minute' : seconds > 86400 ? `on ${shortDay(t)}` : `in ${length(seconds)}`; };

const alarmChange = (method, path, body) => call(method, 'alarms' + path, body).then(() => { show(); return showAlarms(); });

async function showAlarms() {
  if ($('alarms-page').hidden) return;
  const answer = await call('GET', 'alarms').catch(() => null);   // show() already says that ADA isn't running
  if (!answer) return;
  const key = JSON.stringify(answer) + Math.floor(Date.now() / 60000);   // "in 5 min" changes by itself
  if (key === alarmsShown) return;
  alarmsShown = key;
  $('no-alarms').hidden = answer.alarms.length > 0;
  const focused = document.activeElement?.dataset?.key;
  $('alarms').replaceChildren(...answer.alarms.map((alarm) => {
    const item = make('li', '', { className: alarm.on ? '' : 'off' });
    const open = make('button', '', { type: 'button', className: 'alarm-open', title: 'Change this alarm' });
    open.dataset.key = alarm.id + ' open';
    open.append(make('strong', time12(alarm.time)), make('span', alarm.label || 'Alarm'),
      make('small', daysText(alarm.days) + (alarm.on ? `, ${until(alarm.next)}` : ', off')));
    open.onclick = () => openAlarm(alarm);
    const box = make('label', '', { className: 'tick' });
    const on = make('input', '', { type: 'checkbox', checked: alarm.on });
    on.setAttribute('aria-label', `${time12(alarm.time)} ${alarm.label}`);
    on.dataset.key = alarm.id + ' on';
    on.onchange = () => alarmChange('POST', `/${alarm.id}/switch`, { on: on.checked }).catch(oops);
    box.append(on);
    item.append(open, box);
    return item;
  }));
  if (focused) [...document.querySelectorAll('#alarms [data-key]')].find((el) => el.dataset.key === focused)?.focus();
}

for (let n = 1; n <= 10; n += 1) $('alarm-sound').append(make('option', `Alarm ${n}`, { value: n }));

function openAlarm(alarm) {
  const boxes = [...$('alarm-form').querySelectorAll('[name=day]')];
  $('alarm-title').textContent = alarm ? 'Change alarm' : 'New alarm';
  $('alarm-time').value = alarm?.time || '07:00';
  $('alarm-label').value = alarm?.label || '';
  $('alarm-sound').value = alarm?.sound || 1;
  for (const box of boxes) box.checked = Boolean(alarm?.days.includes(Number(box.value)));
  $('alarm-delete').hidden = !alarm;
  $('alarm-error').textContent = '';
  const send = (method, path, body) => alarmChange(method, path, body).then(() => $('alarm').close(), (error) => { $('alarm-error').textContent = error.message; });
  $('alarm-delete').onclick = () => send('DELETE', '/' + alarm.id);
  $('alarm-form').onsubmit = async (e) => {
    e.preventDefault();
    if (!$('alarm-time').value) { $('alarm-error').textContent = 'Choose a time.'; return; }
    $('alarm-save').disabled = true;   // a second press would add it twice
    await send(alarm ? 'PUT' : 'POST', alarm ? '/' + alarm.id : '', { time: $('alarm-time').value, label: $('alarm-label').value,
      sound: Number($('alarm-sound').value), days: boxes.filter((box) => box.checked).map((box) => Number(box.value)) });
    $('alarm-save').disabled = false;
  };
  $('alarm').showModal();
  $('alarm-time').focus();
}
$('new-alarm').onclick = () => openAlarm();
$('alarm-close').onclick = () => $('alarm').close();
$('alarm-try').onclick = () => call('POST', 'alarms/try', { sound: Number($('alarm-sound').value) }).catch((error) => { $('alarm-error').textContent = error.message; });
$('alarm-startup-on').onclick = () => setStartup(true).then(() => { $('startup').checked = true; return show(); }, oops);

/** Once per second, with what ADA says about itself. */
function showRinging(s) {
  const [first] = s.ringing;
  $('ringing').hidden = !first;
  if (first) {
    $('ringing-time').textContent = clock(first.at);
    $('ringing-label').textContent = first.label || 'Alarm';
    $('ringing-stop').onclick = () => alarmChange('POST', `/${first.id}/stop`).catch(oops);
    $('ringing-snooze').onclick = () => alarmChange('POST', `/${first.id}/snooze`).catch(oops);
  }
  $('alarm-startup').hidden = s.startup;
  $('tile-alarm').textContent = !s.alarm ? 'None' : s.alarm.next - Date.now() / 1000 < 86400 ? time12(s.alarm.time)
    : `${shortDay(s.alarm.next).split(/[ ,]/)[0]} ${time12(s.alarm.time)}`;
}
showAlarms();
setInterval(showAlarms, 2000);
