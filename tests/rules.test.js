const test = require('node:test');
const assert = require('node:assert');
const R = require('../extension/rules.js');

const MIN = 60 * 1000;
const T0 = 1_800_000_000_000;

// Plays a list of [from, to, minutesAfterT0] moves and returns the final state.
const play = (moves, state) =>
  moves.reduce((s, [from, to, min]) => R.move(s, from, to, T0 + min * MIN), state);

const THREE = [[null, 'a', 0], ['a', 'b', 1], ['b', 'c', 2], ['c', 'd', 3]];

test('the first Short is free', () => {
  assert.equal(R.scrollsLeft(play([[null, 'a', 0]]), T0), 3);
});

test('moving to a new Short uses one scroll', () => {
  assert.equal(R.scrollsLeft(play([[null, 'a', 0], ['a', 'b', 1]]), T0 + MIN), 2);
});

test('going back to a Short already seen is free', () => {
  const s = play([[null, 'a', 0], ['a', 'b', 1], ['b', 'a', 2], ['a', 'b', 3]]);
  assert.equal(R.scrollsLeft(s, T0 + 3 * MIN), 2);
});

test('a Short opened directly during the window counts as seen', () => {
  const s = play([[null, 'a', 0], ['a', 'b', 1], [null, 'x', 2], ['x', 'b', 3], ['b', 'x', 4]]);
  assert.equal(R.scrollsLeft(s, T0 + 4 * MIN), 2);
});

test('a Short already open in another tab when the window starts counts as seen', () => {
  const s = play([[null, 'x', 0], ['a', 'b', 1], ['x', 'y', 2], ['y', 'x', 3]]);
  assert.equal(R.scrollsLeft(s, T0 + 3 * MIN), 1);
});

test('two scrolls do not lock, the third does', () => {
  assert.equal(R.isLocked(play(THREE.slice(0, 3)), T0 + 2 * MIN), false);
  assert.equal(R.isLocked(play(THREE), T0 + 3 * MIN), true);
  assert.equal(R.scrollsLeft(play(THREE), T0 + 3 * MIN), 0);
});

test('the lock lasts 60 minutes from the third scroll, then everything resets', () => {
  const s = play(THREE);
  assert.equal(R.isLocked(s, T0 + 63 * MIN - 1), true);
  assert.equal(R.isLocked(s, T0 + 63 * MIN), false);
  assert.equal(R.scrollsLeft(s, T0 + 63 * MIN), 3);
});

test('a late third scroll still gives a full 60-minute lock', () => {
  const s = play([[null, 'a', 0], ['a', 'b', 0], ['b', 'c', 1], ['c', 'd', 59]]);
  assert.equal(R.isLocked(s, T0 + 118 * MIN), true);
  assert.equal(R.isLocked(s, T0 + 119 * MIN), false);
});

test('the window starts at the first scroll, not when the first Short opens', () => {
  const s = play([[null, 'a', 0], ['a', 'b', 50]]);
  assert.equal(R.scrollsLeft(s, T0 + 109 * MIN), 2);
  assert.equal(R.scrollsLeft(s, T0 + 110 * MIN), 3);
});

test('after the window ends, an old Short counts as new again', () => {
  const s = play([[null, 'a', 0], ['a', 'b', 0], [null, 'c', 61], ['c', 'a', 62]]);
  assert.equal(R.scrollsLeft(s, T0 + 62 * MIN), 2);
});

test('opening a Short directly while locked does not change the lock', () => {
  const s = play([[null, 'z', 30]], play(THREE));
  assert.equal(s.lockedUntil, T0 + 63 * MIN);
});

test('entering through the Shorts feed button is free', () => {
  assert.equal(R.scrollsLeft(play([['', 'a', 0]]), T0), 3);
});

test('move does not change the state it was given', () => {
  const s = play(THREE.slice(0, 2));
  const before = JSON.stringify(s);
  R.move(s, 'b', 'c', T0 + 2 * MIN);
  assert.equal(JSON.stringify(s), before);
});

test('shortId reads the ID, the bare feed, and ignores other pages', () => {
  assert.equal(R.shortId('/shorts/abc_-123'), 'abc_-123');
  assert.equal(R.shortId('/shorts/abc/'), 'abc');
  assert.equal(R.shortId('/shorts'), '');
  assert.equal(R.shortId('/shorts/'), '');
  assert.equal(R.shortId('/watch'), null);
  assert.equal(R.shortId('/@someone/shorts'), null);
  assert.equal(R.shortId('/shortsfan'), null);
});

test('cleanLink accepts web links only', () => {
  assert.equal(R.cleanLink('https://github.com/x'), 'https://github.com/x');
  assert.equal(R.cleanLink('  github.com/x '), 'https://github.com/x');
  assert.equal(R.cleanLink(''), '');
  assert.equal(R.cleanLink(undefined), '');
  assert.equal(R.cleanLink('javascript:alert(1)'), '');
  assert.equal(R.cleanLink('file:///C:/x'), '');
  assert.equal(R.cleanLink('not a link'), '');
});
