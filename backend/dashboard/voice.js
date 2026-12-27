// The Voices page: whose voice ADA has, and recording more of them.
let voiceList, editing;

const LISTEN = 'button[data-listen]';

/** One tile: choose it, listen to it and, if I recorded it, change it. */
function voiceTile({ id, name, ready = true }, mine) {
  const tile = make('div', '', { className: 'voice' }), label = make('label', ''), row = make('div', '');
  const letter = make('b', [...name][0].toUpperCase());
  letter.setAttribute('aria-hidden', 'true');
  label.append(make('input', '', { type: 'radio', name: 'speaker', value: id, disabled: !ready, onchange: () => chooseVoice(id) }), letter, make('span', name));
  if (mine) label.append(make('small', ready ? 'AI voice' : 'Not finished. Delete it to be sure that it is gone', { className: 'tag' }));
  if (ready) {
    const play = make('button', '▶', { type: 'button', className: 'quiet', title: `Listen to ${name}`, onclick: () => listen(id) });
    play.dataset.listen = id;
    row.append(play);
  }
  if (mine) row.append(make('button', 'Change', { type: 'button', className: 'quiet', title: `Change ${name}`, onclick: () => editVoice({ id, name }) }));
  for (const button of row.children) button.setAttribute('aria-label', button.title);
  tile.append(label, row);
  return tile;
}

let voicesShown;
function listVoices() {
  if (!voiceList || !known) return;
  const all = voiceList.voices[known.language], picked = all.find(({ id }) => id === known.speaker);
  const recorded = voiceList.own.some(({ id, ready }) => ready && id === known.speaker);
  const wanted = picked ? picked.man : known.gender === 'man', some = all.filter(({ man }) => man === wanted);
  const hers = some.length ? some : all, man = recorded ? wanted : hers[0].man;
  $('how').elements.gender.value = man ? 'man' : 'woman';
  $('how').elements.emotion.value = known.emotion;
  $('voice-language').value = known.language;
  if (document.activeElement !== $('pace')) $('pace').value = known.pace;
  showPace();
  const onlyMen = all.every((voice) => voice.man);
  for (const input of $('how').elements.gender) input.disabled = onlyMen && !recorded;
  $('gender-note').textContent = onlyMen && !recorded ? 'Sarvam has only men for this language.'
    : `In Hindi, for example, ADA says “bol ${man ? 'raha' : 'rahi'} hoon”.`;
  const usable = [...hers, ...voiceList.own.filter(({ ready }) => ready)];
  const chosen = usable.some(({ id }) => id === known.speaker) ? known.speaker : hers[0].id;
  const now = JSON.stringify([hers, voiceList.own]);
  if (now !== voicesShown) {   // don't rebuild a button while it is being pressed
    voicesShown = now;
    $('voice-list').replaceChildren(...hers.map((voice) => voiceTile(voice)));
    $('my-voices').replaceChildren(...voiceList.own.map((voice) => voiceTile(voice, true)));
  }
  for (const input of $('voices-page').querySelectorAll('input[name=speaker]')) input.checked = input.value === chosen;
}

/** One of Sarvam's also says if ADA is a man, for the next language. In Punjabi there is no choice, so that says nothing. */
function chooseVoice(speaker) {
  const all = voiceList.voices[known.language], hers = all.find(({ id }) => id === speaker);
  return keepVoice({ speaker, ...(hers && all.some(({ man }) => !man) ? { gender: hers.man ? 'man' : 'woman' } : {}) });
}
let keeping = Promise.resolve();   // one change after the other, or a quick second one would bring the first one back
const keepVoice = (changes) => (keeping = keeping.then(() => putVoice(changes)));
async function putVoice(changes) {
  try {
    const mine = { ...(await call('GET', 'status')).settings, ...changes };   // everything else stays as it is now
    await call('PUT', 'settings', mine);
    known = mine;
    if (changes.language) $('language').value = changes.language;   // or saving Settings would bring the old one back
    show();
  } catch (error) { $('voice-said').textContent = error.message; }
  listVoices();
}

function showPace() { $('pace-now').textContent = `${Number($('pace').value).toFixed(2)}×`; }
$('pace').oninput = showPace;
$('voice-language').append(...$('language').cloneNode(true).children);
$('how').onsubmit = (e) => e.preventDefault();
$('how').onchange = ({ target }) => {
  if (target.name === 'pace') return keepVoice({ pace: Number(target.value) });
  const mine = known.speaker.startsWith('own:');   // a recorded voice stays, and only its words change
  return keepVoice({ [target.name]: target.value, ...(target.name === 'gender' && !mine ? { speaker: '' } : {}) });
};

async function listen(speaker) {
  const lock = (on) => $('voices-page').querySelectorAll(LISTEN).forEach((button) => { button.disabled = on; });
  lock(true);
  $('voice-said').textContent = '';
  try {
    $('voice-said').textContent = (await call('POST', 'voice/preview', { language: known.language, speaker })).trouble;
  } catch (error) { $('voice-said').textContent = error.message; }
  lock(false);
}

async function showVoices() {
  if ($('voices-page').hidden) return;
  try {
    let status;
    [voiceList, status] = await Promise.all([call('GET', 'voices'), call('GET', 'status')]);
    known = status.settings;   // I may have changed the language
    listVoices();
    const may = await call('GET', 'voice/access');   // without access there is nothing to offer
    $('own-open').hidden = !may;
    $('own-none').hidden = may;
    $('own-none').textContent = may ? '' : 'To record a voice, ADA needs the internet and a Sarvam key that may use Voice Cloning. You can add a key in Settings.';
  } catch { /* ADA is closing. The voices stay */ }
}
$('voice-talk').onclick = () => $('talk').click();

// --- Recording. ADA's own part listens, and no file can be chosen ---

// What the window shows: 'new', 'recording', 'ready' (I can listen to it and send it) or 'busy'
let ownStage;
function ownStep(stage) {
  ownStage = stage;
  const shown = { 'own-record': ['new'], 'own-done': ['recording'], 'own-send': ['ready', 'busy'], 'own-play': ['ready', 'busy'], 'own-again': ['ready', 'busy'] };
  for (const [id, stages] of Object.entries(shown)) $(id).hidden = !stages.includes(stage);
  for (const id of ['own-send', 'own-play', 'own-again', 'own-close']) $(id).disabled = stage === 'busy';
  $('own-agree').disabled = stage !== 'new';
  $('own-name').disabled = !['new', 'ready'].includes(stage);
  $('own-record').disabled = !$('own-agree').checked || !$('own-name').value.trim();
}
const ownSays = (state, error = '') => { $('own-state').textContent = state; $('own-error').textContent = error; };
const stopOwn = (keep) => call('POST', 'voice/stop', { keep }).catch(() => {});

$('own-open').onclick = () => {
  $('own-sentence').textContent = voiceList.sentence;
  $('own-passage').textContent = voiceList.passage;
  $('own-name').value = '';
  $('own-agree').checked = false;
  ownSays('');
  ownStep('new');
  $('own').showModal();
};
$('own-agree').onchange = $('own-name').oninput = () => ownStep(ownStage);
$('own-record').onclick = $('own-again').onclick = async () => {
  const end = Date.now() + voiceList.seconds * 1000;
  const left = () => ownSays(`● Recording. Press Done when you have read all of it. ${Math.max(0, Math.ceil((end - Date.now()) / 1000))} s left`);
  ownStep('recording');
  left();
  $('own-done').focus();
  const timer = setInterval(left, 500);
  try {
    const { seconds, advice } = await call('POST', 'voice/record', { consent: true, name: $('own-name').value.trim() });
    clearInterval(timer);
    ownStep('ready');
    ownSays(`Recorded ${Math.round(seconds)} s. Listen to it first. Does it sound clear? Then send it. Nothing is sent yet.`, advice);
    $('own-play').focus();
  } catch (error) {
    clearInterval(timer);
    ownStep('new');
    ownSays('', error.message);
  }
};
$('own-done').onclick = () => stopOwn(true);
$('own-play').onclick = async () => {
  ownStep('busy');
  try { await call('POST', 'voice/play'); } catch (error) { ownSays('', error.message); }
  ownStep('ready');
};
$('own-send').onclick = async () => {
  const name = $('own-name').value.trim(), had = voiceList.own.map(({ id }) => id);
  ownStep('busy');
  ownSays('Sarvam is making the voice. This can take a minute...');
  try {
    await call('POST', 'voice/make', { consent: true, name });
    await showVoices();
    await chooseVoice(voiceList.own.find(({ id }) => !had.includes(id)).id);
    ownStep('new');
    $('own').close();
    $('voice-said').textContent = `ADA speaks with “${name}” now. Press ▶ below it to listen.`;
  } catch (error) {
    ownStep('ready');
    ownSays('', error.message);
    showVoices();
  }
};
$('own-close').onclick = () => $('own').close();
$('own').oncancel = (e) => { if (ownStage === 'busy') e.preventDefault(); };
$('own').onclose = () => { if (ownStage !== 'new') stopOwn(false); };   // the recording is gone then

// --- Another name, or deleting it ---

function editVoice(voice) {
  editing = voice;
  $('voice-name').value = voice.name;
  $('voice-error').textContent = '';
  $('voice-edit').showModal();
}
/** Does it, closes the window and says what happened. An error stays in the window. */
async function changeVoice(method, body, done) {
  const buttons = $('voice-form').querySelectorAll('button');
  buttons.forEach((button) => { button.disabled = true; });
  $('voice-error').textContent = method === 'DELETE' ? 'Deleting it at Sarvam...' : '';
  try {
    await call(method, 'voice/' + editing.id, body);
    if (method === 'DELETE' && known.speaker === editing.id) await chooseVoice('');
    await showVoices();
    $('voice-edit').close();
    $('voice-said').textContent = done;
  } catch (error) { $('voice-error').textContent = error.message; }
  buttons.forEach((button) => { button.disabled = false; });
}
$('voice-form').onsubmit = (e) => {
  e.preventDefault();
  changeVoice('PUT', { name: $('voice-name').value }, '');
};
$('voice-delete').onclick = () => changeVoice('DELETE', undefined, `“${editing.name}” is deleted, here and at Sarvam.`);
$('voice-close').onclick = () => $('voice-edit').close();

showVoices();
