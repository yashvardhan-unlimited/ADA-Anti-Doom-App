// What ADA draws on the YouTube page: a small card for 5 seconds, and a cover for blocked Shorts.
// It lives in a shadow root so YouTube's styles and ADA's don't affect each other.
globalThis.AdaUI = (() => {
  const CARD_MS = 5000;
  const CSS = `
    * { box-sizing: border-box; font-family: Roboto, "Segoe UI", Arial, sans-serif; }
    .card { position: fixed; top: 76px; left: 50%; transform: translateX(-50%); width: 380px;
      max-width: calc(100vw - 32px); }
    /* The cover starts below YouTube's top bar, so search still works. */
    .cover { position: fixed; inset: 56px 0 0 0; display: grid; place-items: center; background: #0b120f; }
    .box { padding: 20px 22px; border: 1px solid #8b9b93; border-radius: 16px 2px; corner-shape: bevel; background: #141d19; color: #eff4f1;
      box-shadow: 0 8px 32px rgb(0 0 0 / .5); }
    .cover .box { width: 420px; max-width: calc(100vw - 32px); }
    h2 { margin: 0 0 6px; font-size: 18px; font-weight: 600; }
    p { margin: 0 0 16px; font-size: 14px; line-height: 1.5; color: #abb9b2; overflow-wrap: anywhere; }
    b { color: #eff4f1; }
    button { margin-right: 8px; padding: 9px 14px; border: 0; border-radius: 9px 2px; corner-shape: bevel; font-size: 14px;
      font-weight: 600; cursor: pointer; background: #2b3833; color: #eff4f1; }
    button.main { background: linear-gradient(#168350, #0a5933); color: #fff; }
    button:focus-visible { outline: 3px solid #fff; outline-offset: 2px; }`;

  let root, card, cover, cardTimer;

  function make(tag, props = {}, ...children) {
    const el = Object.assign(document.createElement(tag), props);
    el.append(...children);
    return el;
  }

  function show(className, title, detail, taskTitle, buttons) {
    if (!root) {
      const host = make('div', { id: 'ada-root' });
      host.style.cssText = 'position: fixed; z-index: 2147483647;';
      root = host.attachShadow({ mode: 'open' });
      root.adoptedStyleSheets = [new CSSStyleSheet()];
      root.adoptedStyleSheets[0].replaceSync(CSS);
      document.documentElement.append(host);
    }
    const next = taskTitle
      ? ['Next: ', make('b', { textContent: taskTitle })]
      : ["No task set. Add one from ADA's toolbar button."];
    const box = make('div', { className: 'box' },
      make('h2', { textContent: title }),
      make('p', {}, detail, make('br'), ...next),
      ...buttons.map(([label, onclick], i) =>
        make('button', { textContent: label, onclick, className: i === 0 ? 'main' : '' })));
    const el = make('div', { className }, box);
    el.setAttribute('role', 'dialog');
    el.setAttribute('aria-label', title);
    root.append(el);
    return el;
  }

  function hideCard() {
    clearTimeout(cardTimer);
    card?.remove();
    card = null;
  }

  function showCard(title, detail, taskTitle, onStart) {
    hideCard();
    card = show('card', title, detail, taskTitle, [['Start task', onStart], ['I need this video', hideCard]]);
    cardTimer = setTimeout(hideCard, CARD_MS);
  }

  function hideCover() {
    cover?.remove();
    cover = null;
  }

  function showCover(title, detail, taskTitle, buttons) {
    if (cover) return;
    hideCard();
    cover = show('cover', title, detail, taskTitle, buttons);
  }

  return { showCard, hideCard, showCover, hideCover };
})();
