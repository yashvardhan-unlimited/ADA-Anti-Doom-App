// The Bot page: what ADA's robot looks like and how it moves. Every change is saved at once.
const MOODS = {
  'When you': { typing: 'Type', focused: 'Type for 10 minutes', stopped: 'Stop typing', music: 'Play music', typing_music: 'Type with music', reading: 'Read a PDF',
    lesson: 'Watch a study video', film: 'Watch a film', film_late: 'Watch a film too long', game: 'Play a game', game_late: 'Play too long',
    suspicious: 'Open Shorts', scrolling: 'Scroll Shorts', switching: 'Switch apps a lot', yawning: 'Do nothing for 2 minutes', asleep: 'Do nothing for 5 minutes',
    back: 'Come back', happy: 'Finish a task', flag: 'Finish a High priority task', proud: 'Study for 25 minutes', plug: 'Plug in', low: 'Run low on battery',
    night: 'Stay up late', bounce: 'Click it', dangling: 'Drag it', dizzy: 'Shake it', stroked: 'Stroke it', hunt: 'Tease it with the mouse' },
  'By itself': { watching: 'Watching you', speaking: 'Speaking', thinking: 'Thinking', look: 'Looking around', wave: 'Waving', stretch: 'Stretching', dance: 'Dancing' },
};
const LOOK = ['body', 'trim', 'pattern', 'glow', 'eyes', 'hat', 'extra', 'mask'], COLOURS = ['body', 'trim'];
const PARTS = [...LOOK, 'size', 'moves'];
const calm = matchMedia('(prefers-reduced-motion: reduce)');
const bot = $('bot');
let robot, drawn, changedAt = 0, film = [], mood = 'watching', frame = 0, skins;

function chosen() {
  const parts = PARTS.map((part) => {
    const value = bot.elements[part].value || robot[part];
    return [part, value === 'own' ? $('own-' + part).value : part === 'size' ? Number(value) : value];
  });
  return { show: $('robot-show').checked, name: $('robot-name').value, ...Object.fromEntries(parts) };
}

async function drawRobot() {
  const mine = drawn = robot, asked = mood;
  try {
    const found = await call('POST', 'robot/film?mood=' + asked, mine);
    if (mine === drawn && asked === mood) film = found;   // or a slow answer to an earlier choice would come back over this one
  } catch (error) { oops(error); }
}

async function showSkins() {
  skins = [];   // asked for only once
  try { skins = await call('GET', 'robot/skins'); } catch (error) { skins = undefined; return oops(error); }
  $('skins').replaceChildren(...skins.map((skin) => {
    const button = make('button', '', { type: 'button', onclick: () => setRobot({ ...robot, ...skin.design }) });
    button.append(make('img', '', { src: skin.picture, alt: '', width: 112, height: 119 }), make('span', skin.name));
    return button;
  }));
  markSkin();
}
const markSkin = () => skins?.forEach((skin, n) => $('skins').children[n]?.setAttribute('aria-pressed', LOOK.every((part) => skin.design[part] === robot[part])));

function nextFrame() {
  if ($('bot-page').hidden || document.hidden || !robot) return;
  if (!skins) showSkins();
  if (robot !== drawn) drawRobot();
  if (!film.length) return;
  if (calm.matches) frame = 0;
  $('robot-picture').src = film[frame++ % film.length];
}
setInterval(nextFrame, 100);

function fillRobot(now) {
  robot = now;
  $('robot-show').checked = now.show;
  $('robot-name').value = now.name;
  for (const part of PARTS) {
    const own = COLOURS.includes(part) && now[part].startsWith('#');
    if (own) $('own-' + part).value = now[part];
    bot.elements[part].value = own ? 'own' : now[part];
  }
  if (document.activeElement !== $('size-number')) $('size-number').value = now.size;
  nameRobot();
  markSkin();
}

/** The robot as ADA has it. Its own panel can hide it, so this comes with every look at ADA. */
function showRobot(now, startup) {
  $('robot-startup').checked = startup;
  if (JSON.stringify(now) === JSON.stringify(robot) || document.activeElement === $('robot-name')) return;
  if (Date.now() - changedAt < 1500) return;   // this answer may be older than my last choice
  fillRobot(now);
}
const nameRobot = () => { $('robot-called').textContent = $('robot-name').value.trim() || 'ADA'; };

function setRobot(now) {
  const before = robot;
  fillRobot(now);
  changedAt = Date.now();
  call('PUT', 'robot', now).then(() => saved('robot-saved', 'Saved'), (error) => { changedAt = 0; fillRobot(before); saved('robot-saved', error.message); });
}

bot.onsubmit = (e) => e.preventDefault();
bot.onkeydown = (e) => { if (e.key === 'Enter' && e.target.matches('#robot-name, #size-number')) e.target.blur(); };   // done typing
$('robot-name').oninput = nameRobot;
// Some fields stand in other boxes of the page, so this listens to the whole page
$('bot-page').onchange = (e) => {
  if (e.target.form !== bot) return;
  if (e.target.type === 'color') bot.elements[e.target.id.slice(4)].value = 'own';
  setRobot(chosen());
};
let sizing;
/** While I slide or type, the robot follows a moment later. */
$('size').oninput = $('size-number').oninput = (e) => {
  if (!e.target.value || !e.target.checkValidity()) return;
  $('size').value = e.target.value;
  if (e.target === $('size')) $('size-number').value = e.target.value;
  clearTimeout(sizing);
  sizing = setTimeout(() => setRobot(chosen()), 120);
};
$('size').onchange = (e) => e.stopPropagation();   // oninput has it already
$('size-number').onchange = (e) => {   // 300 becomes 250, and nothing becomes what it was
  e.stopPropagation();
  const { value, min, max } = e.target;
  e.target.value = value ? Math.max(min, Math.min(max, Math.round(value))) : robot.size;
  $('size').value = e.target.value;
  setRobot(chosen());
};
$('robot-startup').onchange = () => {
  setStartup($('robot-startup').checked).then(() => { $('startup').checked = $('robot-startup').checked; }, oops);
};
$('robot-home').onclick = () => call('DELETE', 'robot/place').then(() => saved('robot-saved', 'It is back in its corner'), oops);
$('skin-surprise').onclick = () => {
  const others = (skins || []).filter((skin, n) => $('skins').children[n].getAttribute('aria-pressed') !== 'true');
  if (others.length) setRobot({ ...robot, ...others[Math.floor(Math.random() * others.length)].design });
};

$('robot-mood').append(...Object.entries(MOODS).map(([title, group]) => {
  const part = make('optgroup', '', { label: title });
  part.append(...Object.entries(group).map(([name, text]) => make('option', text, { value: name })));
  return part;
}));
$('robot-mood').value = mood;
$('robot-mood').onchange = (e) => { [mood, frame, drawn] = [e.target.value, 0, undefined]; };
