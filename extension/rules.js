// ADA's scroll rules. Pure functions: no Chrome calls and no clock, so they can be tested with Node.
// Loaded as a plain script by content.js, background.js and popup.html, and with require() in tests.
//
// state = { scrolls, windowStart, lockedUntil, seen }   (times in milliseconds)
globalThis.AdaRules = (() => {
  const LIMIT = 3;
  const WINDOW_MS = 60 * 60 * 1000;
  const LOCK_MS = 60 * 60 * 1000;
  const EMPTY = { scrolls: 0, windowStart: null, lockedUntil: null, seen: [] };

  // The state as it stands now: empty again once the lock or the window has run out.
  function fresh(state, now) {
    if (!state || state.windowStart === null) return EMPTY;
    const end = state.lockedUntil ?? state.windowStart + WINDOW_MS;
    return now < end ? state : EMPTY;
  }

  const isLocked = (state, now) => fresh(state, now).lockedUntil !== null;

  const scrollsLeft = (state, now) => LIMIT - fresh(state, now).scrolls;

  // I moved from Short `from` to Short `to`. `from` is null (or '') if I didn't come from another Short.
  function move(state, from, to, now) {
    const s = fresh(state, now);
    if (s.lockedUntil !== null || s.seen.includes(to)) return s;
    if (!from) return s.windowStart === null ? s : { ...s, seen: [...s.seen, to] };

    const scrolls = s.scrolls + 1;
    return {
      scrolls,
      windowStart: s.windowStart ?? now,
      lockedUntil: scrolls >= LIMIT ? now + LOCK_MS : null,
      seen: [...new Set([...s.seen, from, to])],
    };
  }

  // '/shorts/abc' -> 'abc', '/shorts' (the bare feed) -> '', any other page -> null
  function shortId(pathname) {
    const match = pathname.match(/^\/shorts(?:\/([\w-]*))?\/?$/);
    return match ? match[1] || '' : null;
  }

  // A safe http(s) link, or '' if the text isn't one.
  function cleanLink(text) {
    const link = (text || '').trim();
    for (const candidate of [link, 'https://' + link]) {
      try {
        const url = new URL(candidate);
        return /^https?:$/.test(url.protocol) ? url.href : '';
      } catch { /* not a full link, try the next one */ }
    }
    return '';
  }

  return { LIMIT, isLocked, scrollsLeft, move, shortId, cleanLink, fresh };
})();

if (typeof module !== 'undefined') module.exports = globalThis.AdaRules;
