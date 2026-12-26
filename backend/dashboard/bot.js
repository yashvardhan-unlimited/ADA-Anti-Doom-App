// The Bot page: what ADA's robot looks like and what it may do. Every change is saved at once.
const MOODS = { idle: 'Watching you', typing: 'Typing', talking: 'Speaking', happy: 'Happy', suspicious: 'Suspicious', sleeping: 'Asleep' };
const calm = matchMedia('(prefers-reduced-motion: reduce)');
const bot = $('bot');
let robot, drawn, changedAt = 0, pictures = {}, mood = 'idle', frame = 0;

const chosen = () => ({ show: $('robot-show').checked, name: $('robot-name').value,
  ...Object.fromEntries(['body', 'glow', 'eyes', 'hat', 'size'].map((part) => [part, bot.elements[part].value || robot[part]])) });

async function drawRobot() {
  const mine = drawn = robot;
  try {
    const found = await call('POST', 'robot/look', mine);
    if (mine === drawn) pictures = found;   // or a slow answer to an earlier choice would come back over this one
  } catch (error) { oops(error); }
}

function nextFrame() {
  if ($('bot-page').hidden || document.hidden || !robot) return;
  if (robot !== drawn) drawRobot();
  const found = pictures[mood];
  if (!found) return;
  if (calm.matches) frame = 0;
  $('robot-picture').src = found[frame++ % found.length];
  $('robot-picture').classList.toggle('jumps', mood === 'happy');
}
setInterval(nextFrame, 140);

/** The robot as ADA has it. Its own panel can hide it, so this comes with every look at ADA. */
function showRobot(now, startup) {
  $('robot-startup').checked = startup;
  if (JSON.stringify(now) === JSON.stringify(robot) || document.activeElement === $('robot-name')) return;
  if (Date.now() - changedAt < 1500) return;   // this answer may be older than my last choice
  robot = now;
  $('robot-show').checked = now.show;
  $('robot-name').value = now.name;
  for (const part of ['body', 'glow', 'eyes', 'hat', 'size']) bot.elements[part].value = now[part];
  nameRobot();
}
const nameRobot = () => { $('robot-called').textContent = $('robot-name').value.trim() || 'ADA'; };

bot.onsubmit = (e) => { e.preventDefault(); $('robot-name').blur(); };
$('robot-name').oninput = nameRobot;
bot.onchange = () => {
  const before = robot;
  robot = chosen();
  changedAt = Date.now();
  call('PUT', 'robot', robot).then(() => saved('robot-saved', 'Saved'), (error) => { robot = { ...before, name: '' }; saved('robot-saved', error.message); });
};
$('robot-startup').onchange = (e) => {
  e.stopPropagation();   // not part of the robot's own settings
  setStartup($('robot-startup').checked).then(() => { $('startup').checked = $('robot-startup').checked; }, oops);
};
$('robot-home').onclick = () => call('DELETE', 'robot/place').then(() => saved('robot-saved', 'It is back in its corner'), oops);

$('robot-moods').append(...Object.entries(MOODS).map(([name, text]) => {
  const button = make('button', text, { type: 'button', className: 'quiet' });
  button.setAttribute('aria-pressed', name === mood);
  button.onclick = () => {
    [mood, frame] = [name, 0];
    for (const other of $('robot-moods').children) other.setAttribute('aria-pressed', other === button);
    nextFrame();
  };
  return button;
}));
