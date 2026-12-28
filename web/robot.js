// The robot on the home page: robot.png has one row of pictures for each button. scripts/make_robot.py draws it.
{
  const WIDE = 256, HIGH = 272;  // one picture, twice as large as in the file
  const { children: buttons } = document.getElementById('robot-does'), says = document.getElementById('robot-says');
  const picture = document.getElementById('robot-picture'), pause = document.getElementById('robot-pause');
  const calm = matchMedia('(prefers-reduced-motion: reduce)');
  let row = 0, frame = 0, still = calm.matches;

  // Nothing but the picture may change here: a new text ten times a second stops the smooth scrolling of the pretend Shorts
  const draw = () => { picture.style.backgroundPosition = `${-frame * WIDE}px ${-row * HIGH}px`; };
  const name = () => { pause.textContent = still ? 'Let it move' : 'Hold it still'; };

  [...buttons].forEach((button, n) => {
    button.onclick = () => {
      [...buttons].forEach(one => one.setAttribute('aria-pressed', one === button));
      row = n;
      frame = still ? Math.floor(button.dataset.frames * 0.8) : 0;  // near the end each picture shows what it is about
      says.textContent = picture.ariaLabel = button.dataset.says;
      draw();
    };
  });
  pause.onclick = () => { still = !still; name(); };
  pause.hidden = false;
  setInterval(() => {
    if (still || document.hidden) return;
    frame = (frame + 1) % buttons[row].dataset.frames;
    draw();
  }, 100);
  name();
  draw();
}
