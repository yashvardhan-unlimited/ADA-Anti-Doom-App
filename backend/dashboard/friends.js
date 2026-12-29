// The Friends page. What it shows comes from friends.py, and the points from friends.sql.
let friendsShown;
const many = (count, one, more) => `${count} ${count === 1 ? one : more}`;

/** One person: the name, this week's points, and the five numbers that friends see. */
function friendLine(one, isMe) {
  const item = make('li', '', { className: isMe ? 'me' : '' });
  const points = make('span', one.week.points, { className: 'points' });
  points.append(make('small', one.week.points === 1 ? 'point this week' : 'points this week'));
  const numbers = (when, n) => `${when}: ${length(n.minutes * 60).replace(/^0 s$/, '0 min')} of study, ${many(n.tasks, 'task', 'tasks')} finished, ${many(n.scrolls, 'scroll', 'scrolls')}`;
  item.append(make('strong', isMe ? `${one.name} (you)` : one.name), points, make('span', numbers('Today', one.today)), make('span', numbers('This week', one.week)));
  if (one.streak) item.append(make('span', `Streak: ${many(one.streak, 'day', 'days in a row')}`));
  return item;
}
/** A list of names with buttons. */
function friendRows(id, people, buttons) {
  $(id).replaceChildren(...people.map((one) => {
    const item = make('li', '');
    item.append(make('span', one.name), ...buttons.map(([text, what, said, style]) => {
      const button = make('button', text, { type: 'button', className: style || 'quiet', ariaLabel: `${text}: ${one.name}` });
      button.onclick = () => doFriends(() => call('POST', `friends/${one.id}`, { what }), said);
      return button;
    }));
    return item;
  }));
}

function showFriends(all) {
  $('friends-trouble').textContent = all.trouble;
  if (JSON.stringify(all) === friendsShown) return;   // don't rebuild a button while it is being pressed
  friendsShown = JSON.stringify(all);
  const { found, preview } = all, on = Boolean(found?.on);
  $('friends-off').hidden = on;
  $('friends-on').hidden = !on;
  if (!on) {
    $('friends-preview').replaceChildren(friendLine({ ...preview, name: $('friends-new-name').value.trim() || 'Your name' }, false));
    $('friends-account').hidden = all.signed_in;
    $('friends-start').hidden = !all.signed_in || !found;   // not before ADA knows that it is off
    return;
  }
  $('friends-hidden').hidden = !found.hidden;
  $('friends-visible').hidden = $('friends-hide').hidden = found.hidden;
  if (!found.hidden) {
    const everyone = [...found.board.map((one) => [one, false]), [found.me, true]].sort(([a], [b]) => b.week.points - a.week.points || a.name.localeCompare(b.name));
    $('friends-board').replaceChildren(...everyone.map(([one, isMe]) => friendLine(one, isMe)));
    $('friends-alone').hidden = found.board.length > 0;
    const monday = new Date(`${found.today}T12:00`);
    monday.setDate(monday.getDate() - (monday.getDay() + 6) % 7);
    const last = Object.entries(found.days).filter(([day]) => new Date(`${day}T12:00`) < monday).map(([, n]) => n.points);
    $('friends-last').textContent = last.length ? `Your own last week: ${many(last.reduce((a, b) => a + b, 0), 'point', 'points')}. Only you see this.` : '';
  }
  $('friends-code').textContent = `${found.code.slice(0, 5)}-${found.code.slice(5)}`;
  $('friends-asks-part').hidden = !found.asks.length;
  friendRows('friends-asks', found.asks, [['Accept', 'accept', 'You are friends now.', ' '], ['No, thanks', 'no', 'Removed. They get no message.'], ['Block', 'block', 'Blocked. They get no message.', 'quiet danger']]);
  $('friends-count').textContent = found.friends.length ? `Your friends: ${found.friends.length} of 20` : 'No friends yet';
  friendRows('friends-list', found.friends, [['Remove', 'remove', 'Removed. You no longer see each other.'], ['Block', 'block', 'Blocked. You no longer see each other.', 'quiet danger']]);
  $('friends-blocked-part').hidden = !found.blocked.length;
  friendRows('friends-blocked', found.blocked, [['Unblock', 'unblock', 'They can send you a request again.']]);
  if (document.activeElement !== $('friends-name')) $('friends-name').value = found.name;
  $('friends-messages').checked = found.messages;
}
async function lookFriends() {
  if ($('friends-page').hidden || document.hidden) return;
  try { showFriends(await call('GET', 'friends')); } catch { /* ADA is closing. show() says so */ }
}
/** Presses a button once, and shows what came of it. */
async function doFriends(job, done) {
  const buttons = document.querySelectorAll('#friends-page button, #friends-messages');
  buttons.forEach((button) => { button.disabled = true; });
  $('friends-said').textContent = 'One moment...';
  try { showFriends(await job()); $('friends-said').textContent = done; } catch (error) { $('friends-said').textContent = error.message; friendsShown = ''; }
  buttons.forEach((button) => { button.disabled = false; });
  lookFriends();
}
const saveFriendsMe = (name, messages) => call('PUT', 'friends', { name, messages });

$('friends-new-name').oninput = () => { $('friends-preview').querySelector('strong').textContent = $('friends-new-name').value.trim() || 'Your name'; };
$('friends-start').onsubmit = (e) => { e.preventDefault(); doFriends(() => saveFriendsMe($('friends-new-name').value, true), 'Friends is on. Send your code to a friend.'); };
$('friends-me').onsubmit = (e) => { e.preventDefault(); $('friends-name').blur(); doFriends(() => saveFriendsMe($('friends-name').value, $('friends-messages').checked), 'Saved.'); };
$('friends-messages').onchange = () => { const on = $('friends-messages').checked; doFriends(() => saveFriendsMe(JSON.parse(friendsShown).found.name, on), on ? 'The robot may say something.' : 'The robot says nothing about friends any more.'); };
$('friends-add').onsubmit = (e) => {
  e.preventDefault();
  doFriends(async () => { const all = await call('POST', 'friends/ask', { code: $('friends-code-in').value }); $('friends-code-in').value = ''; return all; }, 'If this code is right, your request was sent.');
};
$('friends-copy').onclick = () => navigator.clipboard.writeText($('friends-code').textContent).then(() => { $('friends-said').textContent = 'Copied.'; }, () => { $('friends-said').textContent = 'Please mark the code and copy it by hand.'; });
$('friends-renew').onclick = () => doFriends(() => call('POST', 'friends/code'), 'This is your new code. The old one no longer works.');
$('friends-hide').onclick = () => doFriends(() => call('PUT', 'friends/hide', { on: true }), 'You are hidden.');
$('friends-show').onclick = () => doFriends(() => call('PUT', 'friends/hide', { on: false }), 'You are on the board again.');
$('friends-stop').onclick = () => $('friends-sure').showModal();
$('friends-no').onclick = () => $('friends-sure').close();
$('friends-yes').onclick = () => { $('friends-sure').close(); doFriends(() => call('DELETE', 'friends'), 'Friends is off, and everything of it is deleted online.'); };
setInterval(lookFriends, 5000);
lookFriends();
