const $ = (id) => document.getElementById(id);
const R = globalThis.AdaRules;

async function showStatus() {
  const { shorts } = await chrome.storage.local.get('shorts');
  const now = Date.now();
  if (R.isLocked(shorts, now)) {
    const seconds = Math.ceil((shorts.lockedUntil - now) / 1000);
    $('count').textContent = 'Feed locked';
    $('detail').textContent =
      `Unlocks in ${Math.floor(seconds / 60)}:${String(seconds % 60).padStart(2, '0')}`;
  } else {
    const left = R.scrollsLeft(shorts, now);
    $('count').textContent = `${left} ${left === 1 ? 'scroll' : 'scrolls'} left`;
    $('detail').textContent = 'After that, Shorts lock for 60 minutes.';
  }
}

$('form').addEventListener('submit', async (e) => {
  e.preventDefault();
  const link = R.cleanLink($('link').value);
  if ($('link').value.trim() && !link) {
    $('saved').textContent = "That link doesn't look right.";
    return;
  }
  await chrome.storage.local.set({ task: { title: $('title').value.trim(), link } });
  $('link').value = link;
  $('saved').textContent = 'Saved';
});

chrome.storage.local.get('task').then(({ task }) => {
  $('title').value = task?.title || '';
  $('link').value = task?.link || '';
});

showStatus();
setInterval(showStatus, 1000);
