// Settings: whose voice ADA has, and recording a real one.
let voiceList, sending;

function listVoices() {
  if (!voiceList || !known) return;
  const chosen = $('settings').elements.speaker?.value || known.speaker;
  const some = [...voiceList.voices[$('language').value], ...(voiceList.own === 'ready' ? [{ id: 'own', name: 'Recorded voice' }] : [])];
  $('voice-list').replaceChildren(...some.map(({ id, name }) => {
    const label = make('label', ''), text = make('span', name);
    if (id === 'own') text.append(' ', make('small', 'AI voice', { className: 'tag' }));
    label.append(make('input', '', { type: 'radio', name: 'speaker', value: id }), text);
    const play = make('button', '▶', { type: 'button', className: 'quiet', title: `Listen to ${name}` });
    play.setAttribute('aria-label', play.title);
    play.onclick = () => listen(id);
    const one = make('div', '', { className: 'voice' });
    one.append(label, play);
    return one;
  }));
  $('settings').elements.speaker.value = some.some(({ id }) => id === chosen) ? chosen : some[0].id;
  $('own-open').hidden = !!voiceList.own;
  $('own-delete').hidden = !voiceList.own;
}
$('language').addEventListener('change', listVoices);

async function listen(speaker) {
  const buttons = $('voice-list').querySelectorAll('button');
  buttons.forEach((button) => { button.disabled = true; });
  $('voice-said').textContent = '';
  try {
    $('voice-said').textContent = (await call('POST', 'voice/preview', { language: $('language').value, speaker })).trouble;
  } catch (error) { $('voice-said').textContent = error.message; }
  buttons.forEach((button) => { button.disabled = false; });
}

async function showVoices() {
  if ($('settings-page').hidden) return;
  try {
    voiceList = await call('GET', 'voices');
    listVoices();
    if (voiceList.own === 'unfinished') $('voice-said').textContent = 'ADA doesn\'t know if Sarvam made your last recorded voice. Press Delete to be sure that it is gone.';
    $('own-part').hidden = !voiceList.own && !await call('GET', 'voice/access');   // without access there is nothing to offer
  } catch { /* ADA is closing. The other voices stay */ }
}

// --- Recording. ADA's own part listens, and no file can be chosen ---

$('own-open').onclick = () => {
  $('own-sentence').textContent = voiceList.sentence;
  $('own-passage').textContent = voiceList.passage;
  $('own-agree').checked = false;
  $('own-record').disabled = true;
  $('own-state').textContent = $('own-error').textContent = '';
  $('own').showModal();
};
$('own-agree').onchange = () => { $('own-record').disabled = !$('own-agree').checked; };
$('own-record').onclick = async () => {
  const end = Date.now() + voiceList.seconds * 1000;
  const left = () => { $('own-state').textContent = `● Recording. Press Send when you have read all of it. ${Math.max(0, Math.ceil((end - Date.now()) / 1000))} s left`; };
  const timer = setInterval(() => sending || left(), 500);
  sending = false;
  left();
  $('own-error').textContent = '';
  $('own-record').hidden = $('own-agree').disabled = true;
  $('own-send').hidden = false;
  $('own-send').focus();
  try {
    await call('POST', 'voice/record', { consent: true });
    await showVoices();
    $('settings').elements.speaker.value = 'own';
    $('settings').requestSubmit();
    $('own').close();
    $('voice-said').textContent = 'ADA speaks with the recorded voice now. Press ▶ beside it to listen.';
  } catch (error) {
    $('own-error').textContent = error.message;
    showVoices();
  }
  clearInterval(timer);
  $('own-state').textContent = '';
  $('own-record').hidden = $('own-agree').disabled = $('own-close').disabled = $('own-send').disabled = false;
  $('own-send').hidden = true;
};
const stopOwn = (send) => call('POST', 'voice/stop', { send }).catch(() => {});
$('own-send').onclick = () => {
  sending = true;
  $('own-send').disabled = $('own-close').disabled = true;
  $('own-state').textContent = 'Sarvam is making the voice. This can take a minute...';
  stopOwn(true);
};
$('own-close').onclick = () => $('own').close();
$('own').oncancel = (e) => { if (sending && !$('own-send').hidden) e.preventDefault(); };
$('own').onclose = () => { if (!sending && !$('own-send').hidden) stopOwn(false); };
$('own-delete').onclick = async () => {
  $('own-delete').disabled = true;
  $('voice-said').textContent = 'Deleting it at Sarvam...';
  try {
    await call('DELETE', 'voice');
    $('voice-said').textContent = 'The recorded voice is deleted, here and at Sarvam.';
    await showVoices();
    $('settings').requestSubmit();
  } catch (error) { $('voice-said').textContent = error.message; }
  $('own-delete').disabled = false;
};

showVoices();
