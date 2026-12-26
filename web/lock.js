// The simulation of the lock. It counts the pretend Shorts that go by in the box, and nothing else.
const phone = $('phone'), shorts = [...phone.querySelectorAll('article')];
const LIMIT = 3;
let seen = 0;  // how many scrolls are used

function draw() {
  const left = LIMIT - seen;
  [...$('dots').children].forEach((dot, n) => dot.classList.toggle('used', n < seen));
  $('left-text').textContent = left ? `${left} ${left === 1 ? 'scroll' : 'scrolls'} left` : 'Feed locked for an hour. You may finish this Short.';
  phone.classList.toggle('open', left > 0);  // the locked page is only there once the scrolls are used up
  $('again').hidden = seen === 0;
}

const here = () => Math.round(phone.scrollTop / phone.clientHeight);

phone.addEventListener('scroll', () => {
  const at = here();
  if (at > seen && seen < LIMIT) {
    seen = Math.min(at, LIMIT);
    draw();
  }
  if (at === shorts.length - 1 && !$('next').disabled) {
    $('task').textContent = nextTask ? `Next: ${nextTask}` : 'Your next task would be here. Make a plan first.';
    $('left-text').textContent = 'Feed locked for an hour.';
    $('next').disabled = true;
  }
}, { passive: true });

$('next').onclick = () => phone.scrollTo({ top: (here() + 1) * phone.clientHeight, behavior: 'smooth' });
$('back').onclick = () => (plan ? $('news') : $('try')).scrollIntoView({ block: 'start' });
$('again').onclick = () => {
  seen = 0;
  $('next').disabled = false;
  phone.scrollTo({ top: 0, behavior: 'instant' });
  draw();
};
draw();
