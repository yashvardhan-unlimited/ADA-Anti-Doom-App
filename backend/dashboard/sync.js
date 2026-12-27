// Settings, "My other laptops": the same tasks on each of them, through a Supabase project of my own. See sync.py.
let laptops;

function showSync(found) {
  laptops = found;
  $('sync-off').hidden = found.on;
  $('sync-on').hidden = !found.on;
  const last = found.last && new Date(found.last * 1000).toLocaleTimeString([], { hour: 'numeric', minute: '2-digit' });
  $('sync-state').textContent = found.on ? `Connected as ${found.email}. ${last ? `Last look at ${last}.` : ''} ${found.waiting ? `Waiting to be sent: ${found.waiting}.` : ''}` : '';
  $('sync-trouble').textContent = found.trouble;
}
async function lookSync() {
  if ($('settings-page').hidden || document.hidden) return;
  try { showSync(await call('GET', 'sync')); } catch { /* ADA is closing. show() says so */ }
}
/** Presses a button once, and shows what came of it. */
async function doSync(job, done) {
  const buttons = document.querySelectorAll('#sync button');
  buttons.forEach((button) => { button.disabled = true; });
  $('sync-said').textContent = 'One moment...';
  try { await job(); $('sync-said').textContent = done; } catch (error) { $('sync-said').textContent = error.message; }
  buttons.forEach((button) => { button.disabled = false; });
  lookSync();
}

$('sync-off').onsubmit = (e) => {
  e.preventDefault();
  const what = Object.fromEntries(['url', 'key', 'email', 'password'].map((name) => [name, $(`sync-${name}`).value]));
  doSync(async () => {
    showSync(await call('PUT', 'sync', what));
    $('sync-password').value = '';
  }, 'Connected. Do the same on your other laptop.');
};
$('sync-copy').onclick = () => doSync(async () => navigator.clipboard.writeText(await (await fetch('/sync.sql')).text()), 'Copied. Paste it into the SQL Editor of your Supabase project and press Run.');
$('sync-now').onclick = () => doSync(() => call('POST', 'sync'), 'Done.');
$('sync-stop').onclick = () => doSync(() => call('DELETE', 'sync'), 'Off. Everything on this laptop and online stays as it is.');
$('sync-delete').onclick = () => $('sync-sure').showModal();
$('sync-no').onclick = () => $('sync-sure').close();
$('sync-yes').onclick = () => { $('sync-sure').close(); doSync(() => call('DELETE', 'sync/online'), 'The online copy is deleted, and sync is off. Your laptops keep their own data.'); };
$('tab-settings').addEventListener('click', lookSync);
setInterval(lookSync, 5000);
lookSync();
