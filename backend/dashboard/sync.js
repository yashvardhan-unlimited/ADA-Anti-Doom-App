// The Account page: sign in, and the same tasks on every laptop and on the website. See sync.py.
let isNew = false;

function showSync(found) {
  $('sync-off').hidden = found.on;
  $('sync-on').hidden = !found.on;
  if (!found.ready) $('sync-own').open = true;   // this ADA knows no project for accounts, so mine has to be filled in
  const last = found.last && new Date(found.last * 1000).toLocaleTimeString([], { hour: 'numeric', minute: '2-digit' });
  $('sync-who').textContent = found.email;
  $('sync-state').textContent = `Signed in. ${last ? `Last look at ${last}.` : ''} ${found.waiting ? `Waiting to be sent: ${found.waiting}.` : ''}`;
  $('sync-share').checked = found.share;
  $('sync-trouble').textContent = found.trouble;
}
async function lookSync() {
  if ($('account-page').hidden || document.hidden) return;
  try { showSync(await call('GET', 'sync')); } catch { /* ADA is closing. show() says so */ }
}
/** Presses a button once, and shows what came of it. */
async function doSync(job, done) {
  const buttons = document.querySelectorAll('#sync button, #sync-share');
  buttons.forEach((button) => { button.disabled = true; });
  $('sync-said').textContent = 'One moment...';
  try { await job(); $('sync-said').textContent = done; } catch (error) { $('sync-said').textContent = error.message; }
  buttons.forEach((button) => { button.disabled = false; });
  lookSync();
}
function choose(making) {
  isNew = making;
  $('sync-in').setAttribute('aria-pressed', !making);
  $('sync-new').setAttribute('aria-pressed', making);
  $('sync-new-note').hidden = !making;
  $('sync-go').textContent = making ? 'Create account' : 'Sign in';
  $('sync-password').autocomplete = making ? 'new-password' : 'current-password';
  $('sync-password').minLength = making ? 8 : 0;
  $('sync-said').textContent = '';
}

$('sync-in').onclick = () => choose(false);
$('sync-new').onclick = () => choose(true);
$('sync-off').onsubmit = (e) => {
  e.preventDefault();
  const what = Object.fromEntries(['url', 'key', 'email', 'password'].map((name) => [name, $(`sync-${name}`).value]));
  doSync(async () => {
    showSync(await call('PUT', 'sync', { ...what, new: isNew }));
    $('sync-password').value = '';
    choose(false);
  }, 'You are signed in. Do the same on your other laptop.');
};
$('sync-copy').onclick = () => doSync(async () => navigator.clipboard.writeText(await (await fetch('/sync.sql')).text()), 'Copied. Paste it into the SQL Editor of your Supabase project and press Run.');
$('sync-share').onchange = () => { const on = $('sync-share').checked; doSync(() => call('PUT', 'sync/share', { on }), on ? 'The website shows them now.' : 'Off, and deleted from the website.'); };
$('sync-now').onclick = () => doSync(() => call('POST', 'sync'), 'Done.');
$('sync-stop').onclick = () => doSync(() => call('DELETE', 'sync'), 'Signed out. Everything on this laptop and online stays as it is.');
$('sync-delete').onclick = () => $('sync-sure').showModal();
$('sync-no').onclick = () => $('sync-sure').close();
$('sync-yes').onclick = () => { $('sync-sure').close(); doSync(() => call('DELETE', 'sync/online'), 'The online copy is deleted, and you are signed out. Your laptops keep their own data.'); };
setInterval(lookSync, 5000);
lookSync();
