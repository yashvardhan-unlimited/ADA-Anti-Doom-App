// Goal plans: a goal becomes weeks of exact tasks. ADA asks, I check every line, and only then it goes into the timetable.

const ROAD = { asked: '', until: '', turn: 0, topics: [], open: new Set() };
const SYLLABUS_MOST = 8000;
const roadMinutes = (topics) => topics.reduce((sum, topic) => sum + (Number(topic.minutes) || 0), 0);

/** From my lists of goals. */
function planFor(goal) {
  openTab($('tab-roads'));
  $('road-goal').value = goal;
  closeRoad();
  $('road-form').requestSubmit();
}

function closeRoad() {
  ROAD.turn += 1;   // an answer that is still on its way comes too late
  ROAD.asked = '';
  ROAD.topics = [];
  $('road-asks').hidden = $('road-draft').hidden = true;
  $('road-form').hidden = $('road-next').hidden = false;
  $('road-make').disabled = $('road-next').disabled = $('road-use').disabled = false;
  $('road-state').textContent = '';
}

async function askRoad(goal) {
  const found = await call('POST', 'roadmaps/questions', { goal });
  ROAD.asked = goal;
  ROAD.until = found.until;
  for (const part of document.querySelectorAll('[data-ask]')) part.hidden = !found.ask.includes(part.dataset.ask);
  $('road-until').min = dayAfter(PLAN.today, 1);
  $('road-until').max = dayAfter(PLAN.today, 182);
  $('road-until').value = found.until || dayAfter(PLAN.today, 30);
  $('road-asks').hidden = false;
  $('road-next').hidden = true;
  $('road-state').textContent = found.until ? `Finish by ${dayName(found.until)}.` : '';
  document.querySelector('[data-ask]:not([hidden]) input').focus();
}

async function makeRoad(goal, turn) {
  const videos = !document.querySelector('[data-ask=videos]').hidden;
  const syllabus = $('road-syllabus').value.trim();
  if (videos && !($('road-videos').value && $('road-length').value)) throw new Error("Write how many videos there are, and how long one is. ADA doesn't guess that.");
  if (syllabus.length > SYLLABUS_MOST) throw new Error(`The syllabus has ${syllabus.length} characters, and ${SYLLABUS_MOST} is the most. Paste one part of it.`);
  if (!$('road-minutes').value || !$('road-until').value) throw new Error('Write the minutes for each day and the last day.');
  $('road-state').textContent = 'Sarvam 105B is writing your plan. A long one takes a while.';
  const found = await call('POST', 'roadmaps/draft', { goal, know: $('road-know').value, minutes: Number($('road-minutes').value), until: $('road-until').value, syllabus,
    ...(videos && { videos: Number($('road-videos').value), video_minutes: Number($('road-length').value) }) });
  if (turn !== ROAD.turn) return;
  ROAD.topics = found.topics;
  ROAD.until = $('road-until').value;
  $('road-name').value = found.name;
  $('road-state').textContent = '';
  $('road-late').hidden = $('road-form').hidden = true;
  $('road-draft').hidden = false;
  drawDraft();
  $('road-draft').scrollIntoView({ block: 'start' });
}

$('road-form').onsubmit = async (e) => {
  e.preventDefault();
  const goal = $('road-goal').value.trim();
  const button = $('road-asks').hidden ? $('road-next') : $('road-make');
  if (!goal || button.disabled) return;
  const turn = ROAD.turn;
  button.disabled = true;
  try {
    await (goal === ROAD.asked ? makeRoad(goal, turn) : askRoad(goal));
  } catch (error) {
    if (turn === ROAD.turn) $('road-state').textContent = error.message;
  }
  if (turn === ROAD.turn) button.disabled = false;
};
$('road-goal').onkeydown = (e) => { if (e.key === 'Enter' && !e.shiftKey) { e.preventDefault(); $('road-form').requestSubmit(); } };
$('road-stop').onclick = $('road-drop').onclick = () => { closeRoad(); $('road-goal').focus(); };

const weeksOf = (topics) => [...new Set(topics.map((topic) => topic.week))].map((week) => [week, topics.filter((topic) => topic.week === week)]);

/** What the plan adds up to, also while I type. */
function sumDraft() {
  $('road-sum').textContent = `${ROAD.topics.length} tasks, ${span(roadMinutes(ROAD.topics))} in all. ${$('road-minutes').value} minutes a day until ${dayName(ROAD.until)}.`;
  for (const [week, topics] of weeksOf(ROAD.topics)) $('road-week-' + week).textContent = span(roadMinutes(topics));
  $('road-use').disabled = !ROAD.topics.length;
}

function drawDraft() {
  $('road-weeks').replaceChildren(...weeksOf(ROAD.topics).map(([week, topics]) => {
    const part = make('section', '', { className: 'road-week' });
    const head = make('h4', `Week ${week + 1} `);
    head.append(make('small', '', { id: 'road-week-' + week }));
    part.append(head, ...topics.map((topic) => {
      const line = make('div', '', { className: 'road-line' });
      const title = make('input', '', { value: topic.title, maxLength: 120, ariaLabel: `Task in week ${week + 1}` });
      title.oninput = () => { topic.title = title.value; };
      const minutes = make('input', '', { type: 'number', min: 5, max: 6000, step: 5, value: topic.minutes, ariaLabel: `Minutes for ${topic.title}` });
      minutes.oninput = () => { topic.minutes = Number(minutes.value); sumDraft(); };
      const remove = make('button', '', { type: 'button', className: 'ghost', title: 'Delete', ariaLabel: `Delete: ${topic.title}` });
      remove.append(make('i', '\uE711', { ariaHidden: 'true' }));
      remove.onclick = () => { ROAD.topics = ROAD.topics.filter((one) => one !== topic); drawDraft(); $('road-use').focus(); };
      line.append(title, minutes, make('span', 'min', { className: 'soft' }), remove);
      return line;
    }));
    return part;
  }));
  sumDraft();
}

async function useRoad() {
  if (ROAD.topics.some((topic) => !topic.title.trim() || !(topic.minutes >= 5)) || !$('road-name').value.trim()) {
    oops(new Error('Every line needs a name and at least 5 minutes, and the plan needs a short name.'));
    return;
  }
  $('road-use').disabled = $('road-late-use').disabled = true;
  try {
    const found = await call('POST', 'roadmaps', { goal: ROAD.asked, name: $('road-name').value, minutes: Number($('road-minutes').value), until: ROAD.until, topics: ROAD.topics });
    $('road-late').hidden = Boolean(found.id);
    if (found.id) {
      closeRoad();
      $('road-goal').value = $('road-syllabus').value = $('road-know').value = $('road-videos').value = $('road-length').value = '';
      ROAD.open.add(found.id);
      show();
      await showRoads();
    } else {
      $('road-late-text').textContent = found.text;
      $('road-late-use').hidden = !found.later;
      $('road-late-use').textContent = found.later ? `Finish by ${dayName(found.later)} instead` : '';
      $('road-late-use').onclick = () => { ROAD.until = found.later; sumDraft(); useRoad(); };
    }
  } catch (error) {
    oops(error);
  }
  $('road-use').disabled = $('road-late-use').disabled = false;
}
$('road-use').onclick = useRoad;

// --- The plans that I use ---

const roadChange = (method, id, body) => call(method, 'roadmaps/' + id, body).then(show).catch(oops).then(() => { SHOWN.roads = ''; return showRoads(); });

function roadCard(road) {
  const card = make('section', '', { className: 'panel road' });
  const head = make('h3', road.line, { id: 'road-' + road.id });
  const bar = make('progress', '', { max: road.of, value: road.done });
  bar.setAttribute('aria-labelledby', head.id);
  card.append(head, make('small', road.done === road.of ? 'You did it.' : `${road.minutes} minutes a day until ${dayName(road.until)}`), bar);
  if (road.note) {
    const note = make('div', '', { className: 'note' });
    note.append(make('span', road.note));
    if (road.later) {
      const later = make('button', `Finish by ${dayName(road.later)}`, { type: 'button' });
      later.onclick = () => { later.disabled = true; roadChange('PUT', road.id, { until: road.later }); };
      note.append(later);
    }
    card.append(note);
  }
  const all = make('details', '', { open: ROAD.open.has(road.id) });
  all.ontoggle = () => ROAD.open[all.open ? 'add' : 'delete'](road.id);
  all.append(make('summary', 'All weeks'));
  for (const [week, topics] of weeksOf(road.topics)) {
    const list = make('ul', '', { className: 'road-topics' });
    list.append(...topics.map((topic) => {
      const item = make('li', '', { className: topic.done ? 'done' : '' });
      const label = make('label', '');
      const tick = make('input', '', { type: 'checkbox', className: 'circle', checked: topic.done });
      tick.dataset.key = `${road.id} ${topic.id}`;
      tick.onchange = () => roadChange('PUT', road.id, { topic: topic.id, done: tick.checked });
      label.append(tick, make('span', topic.title), make('small', span(topic.minutes)));
      item.append(label);
      return item;
    }));
    all.append(make('h4', `Week ${week + 1}`), list);
  }
  const remove = make('button', 'Delete this plan', { type: 'button', className: 'quiet danger' });
  remove.onclick = () => {
    if (remove.dataset.sure) { remove.disabled = true; roadChange('DELETE', road.id); return; }
    remove.dataset.sure = 'yes';
    remove.textContent = 'Really delete it? Its open tasks go too';
  };
  all.append(remove);
  card.append(all);
  return card;
}

async function showRoads() {
  if (!$('roads-page').hidden) await follow('roads', 'roadmaps', (found) => $('roads').replaceChildren(...found.roads.map(roadCard)));
}
showRoads();
