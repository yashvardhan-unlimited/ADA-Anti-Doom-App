// Runs on every YouTube page. Watches the URL, counts scrolls with rules.js, and enforces the lock.
(() => {
  const R = globalThis.AdaRules;
  const UI = globalThis.AdaUI;
  const TAB_KEY = 'ada-current';

  let ready = false;   // true once storage has been read
  let state;           // scroll count and lock, shared by all tabs through chrome.storage.local
  let task;
  let covered = false;

  // The Short this tab may show. null = not in Shorts, '' = came in through the bare feed.
  // Kept in sessionStorage so that reloading a blocked Short doesn't unblock it.
  let current = performance.getEntriesByType('navigation')[0]?.type === 'reload'
    ? sessionStorage.getItem(TAB_KEY)
    : null;

  function setCurrent(id) {
    current = id;
    if (id === null) sessionStorage.removeItem(TAB_KEY);
    else sessionStorage.setItem(TAB_KEY, id);
  }

  const isLocked = () => R.isLocked(state, Date.now());
  const startTask = () => { pauseAll(); chrome.runtime.sendMessage({ type: 'start-task' }); };

  function unlockText() {
    const time = new Date(state.lockedUntil).toLocaleTimeString([], { hour: 'numeric', minute: '2-digit' });
    return `The Shorts feed opens again at ${time}.`;
  }

  function showCard() {
    const left = R.scrollsLeft(state, Date.now());
    if (isLocked()) UI.showCard('Feed locked', unlockText(), task?.title, startTask);
    else UI.showCard('ADA here', `You have ${left} ${left === 1 ? 'scroll' : 'scrolls'} left.`, task?.title, startTask);
  }

  // Compare the URL with the Short this tab may show. Safe to call at any time, any number of times.
  function check() {
    if (!ready) return;
    const id = R.shortId(location.pathname);

    if (id === null) {
      if (current !== null) { setCurrent(null); UI.hideCard(); }
    } else if (id === '') {
      if (current === null) setCurrent('');
    } else if (id !== current && !(isLocked() && current !== null)) {
      const wasLocked = isLocked();
      const entering = !current;
      state = R.move(state, current, id, Date.now());
      chrome.storage.local.set({ shorts: state });
      setCurrent(id);
      if (entering || isLocked() !== wasLocked) showCard();
    }

    setCovered(Boolean(id) && id !== current);
  }

  function setCovered(on) {
    if (on) pauseAll();
    if (on === covered) return;
    covered = on;
    if (!on) return UI.hideCover();
    const buttons = [['Start task', startTask]];
    if (current) buttons.push(['Back to my Short', () => location.assign('/shorts/' + current)]);
    UI.showCover('Feed locked', unlockText(), task?.title, buttons);
  }

  function pauseAll() {
    for (const video of document.querySelectorAll('video')) video.pause();
  }

  // --- Block every way of moving to another Short while locked ---

  const FEED_BUTTONS = '#navigation-button-up, #navigation-button-down';
  const PANELS = 'ytd-engagement-panel-section-list-renderer';   // comments and description still scroll
  const TEXT_FIELDS = 'input, textarea, [contenteditable]:not([contenteditable="false"])';
  const FEED_KEYS = ['ArrowUp', 'ArrowDown', 'PageUp', 'PageDown'];

  const movesFeed = {
    wheel: (e) => !e.ctrlKey && e.target.closest('ytd-shorts') && !e.target.closest(PANELS),
    touchmove: (e) => e.target.closest('ytd-shorts') && !e.target.closest(PANELS),
    keydown: (e) => FEED_KEYS.includes(e.key) && !e.target.closest(TEXT_FIELDS),
    click: (e) => e.target.closest(FEED_BUTTONS),
  };

  for (const [type, moves] of Object.entries(movesFeed)) {
    window.addEventListener(type, (e) => {
      if (!(e.target instanceof Element) || R.shortId(location.pathname) === null) return;
      if (!isLocked() || !moves(e)) return;
      e.preventDefault();
      e.stopImmediatePropagation();
    }, { capture: true, passive: false });
  }

  document.addEventListener('play', (e) => { if (covered) e.target.pause(); }, true);

  // --- Notice page changes. YouTube never reloads, so listen to its events and the URL ---

  document.addEventListener('yt-navigate-finish', check);
  window.navigation?.addEventListener('currententrychange', check);
  setInterval(check, 1000);   // safety net, and removes the cover when the lock ends

  chrome.storage.onChanged.addListener((changes) => {
    if (changes.shorts) state = changes.shorts.newValue;
    if (changes.task) task = changes.task.newValue;
    check();
  });

  chrome.storage.local.get(['shorts', 'task']).then((saved) => {
    state = saved.shorts;
    task = saved.task;
    ready = true;
    check();
  });
})();
