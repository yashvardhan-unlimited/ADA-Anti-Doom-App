// Goals for the week and the month, and things to keep in mind. They stand under the timetable.

const LISTS = { week: 'For example: finish 40 DSA problems', month: 'For example: submit the hackathon project', mind: 'For example: lab file is with Rohan' };
const dayName = (day) => new Date(day + 'T12:00').toLocaleDateString('en-GB', { day: 'numeric', month: 'long' });

for (const [kind, example] of Object.entries(LISTS)) {
  const part = make('section', '', { id: 'goals-' + kind });
  const head = make('div', '', { className: 'goals-head' });
  head.append(make('h3', ''), make('small', ''));
  const add = make('button', '', { type: 'button', className: 'ghost add-goal' });
  add.append(make('i', '\uE710', { ariaHidden: 'true' }), 'Add line');
  add.onclick = () => {
    const field = make('input', '', { maxLength: 200, placeholder: example, autocomplete: 'off', ariaLabel: 'New line' });
    const save = async () => {
      const text = field.value.trim();
      if (!text) return;
      field.value = '';   // ready for the next one, and leaving won't save it again
      try {
        await call('POST', 'goals', { kind, text, day: kind === 'mind' ? PLAN.today : PLAN.day });
      } catch (error) {
        field.value = text;
        oops(error);
      }
      await showGoals();
    };
    const close = () => { if (field.isConnected) field.replaceWith(add); };
    field.onkeydown = (e) => {
      if (e.key === 'Enter') { e.preventDefault(); save(); }
      if (e.key === 'Escape') { field.value = ''; close(); add.focus(); }
    };
    field.onblur = () => { if (document.hasFocus()) save().then(() => { if (!field.value) close(); }); };
    add.replaceWith(field);
    field.focus();
  };
  part.append(head, make('ul', ''), add);
  $('goals').append(part);
}

/** What the list is called, and how many days are left if it's the week or month I'm in. */
function goalsHead(kind) {
  if (kind === 'mind') return ['Keep in mind', null];
  const day = new Date(PLAN.day + 'T12:00');
  const today = new Date(PLAN.today + 'T12:00');
  if (kind === 'month') {
    const last = new Date(today.getFullYear(), today.getMonth() + 1, 0).getDate();
    return PLAN.day.slice(0, 7) === PLAN.today.slice(0, 7) ? ["This month's goals", last - today.getDate()]
      : [`Goals for ${day.toLocaleDateString('en-GB', { month: 'long' })}`, null];
  }
  const monday = (d) => dayAfter(isoDay(d), -((d.getDay() + 6) % 7));
  return monday(day) === monday(today) ? ["This week's goals", (7 - today.getDay()) % 7] : [`Goals for the week of ${dayName(monday(day))}`, null];
}

function goalItem(kind, goal) {
  const item = make('li', '', { className: goal.done ? 'done' : '' });
  const tick = make('input', '', { type: 'checkbox', className: 'circle', checked: goal.done, ariaLabel: `${goal.text} done` });
  tick.dataset.key = goal.id + ' circle';
  tick.onchange = () => change('PUT', 'goals/' + goal.id, { done: tick.checked });
  const remove = () => change('DELETE', 'goals/' + goal.id);
  const text = make('span', '');
  text.append(cell({ task: goal.id }, 'text', goal.text, () => make('input', '', { value: goal.text, maxLength: 200 }),
    (value) => (value.trim() ? change('PUT', 'goals/' + goal.id, { text: value }) : remove()), 'Goal'));
  if (goal.since && !goal.done) text.append(make('small', `Still open from ${dayName(goal.since)}`, { className: 'late' }));
  const button = (icon, title, action) => {
    const one = make('button', '', { type: 'button', className: 'ghost', title, ariaLabel: `${title}: ${goal.text}` });
    one.append(make('i', icon, { ariaHidden: 'true' }));
    one.dataset.key = `${goal.id} ${title}`;
    one.onclick = action;
    return one;
  };
  item.append(tick, text);
  if (kind !== 'mind' && !goal.done) {
    item.append(button('\uE7C1', 'Make a plan for it', () => planFor(goal.text)));
    item.append(button('\uE787', 'Put it in the timetable', () => {
      if (PLAN.week || PLAN.day < PLAN.today) goTo(PLAN.today);
      addLine(goal.text.slice(0, 120));
    }));
  }
  item.append(button('\uE711', 'Delete', remove));
  return item;
}

function drawGoals(lists) {
  for (const [kind, goals] of Object.entries(lists)) {
    const part = $('goals-' + kind);
    const [title, left] = goalsHead(kind);
    part.querySelector('h3').textContent = title;
    const done = goals.filter((goal) => goal.done).length;
    part.querySelector('.goals-head small').textContent = [kind !== 'mind' && goals.length ? `${done} of ${goals.length} done` : '',
      left === null ? '' : left ? `${left} ${left === 1 ? 'day' : 'days'} left` : 'Ends today'].filter(Boolean).join(', ');
    part.querySelector('ul').replaceChildren(...goals.map((goal) => goalItem(kind, goal)));
  }
}
function showGoals() { return PLAN.day ? follow('goals', 'goals?day=' + PLAN.day, drawGoals) : null; }
