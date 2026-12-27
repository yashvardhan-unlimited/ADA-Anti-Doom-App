// Which version is the newest, and where its file is. GitHub answers, so this page never needs a change for a new release.
const $ = id => document.getElementById(id);
const REPO = 'yashvardhan-unlimited/ADA-Anti-Doom-App';

(async () => {
  try {
    const answer = await fetch(`https://api.github.com/repos/${REPO}/releases/latest`, { signal: AbortSignal.timeout(10000) });
    if (answer.status === 404) { $('release').textContent = 'The first version isn\'t published yet. Please come back soon.'; return; }
    if (!answer.ok) throw new Error();
    const release = await answer.json(), file = release.assets.find(one => one.name === 'ADA-Setup.exe');
    if (!file?.browser_download_url.startsWith(`https://github.com/${REPO}/releases/download/`)) { $('release').textContent = 'The newest version has no installer yet. Please come back soon.'; return; }
    const day = new Date(release.published_at).toLocaleDateString([], { day: 'numeric', month: 'long', year: 'numeric' });
    $('release').textContent = `Version ${release.tag_name.replace(/^\D+/, '')}, ${Math.round(file.size / 1e6)} MB, from ${day}`;
    $('get').href = file.browser_download_url;
    $('get').hidden = false;
    if (file.digest?.startsWith('sha256:')) { $('sha').textContent = file.digest.slice(7).toUpperCase(); $('check').hidden = false; }
  } catch {
    $('release').textContent = 'GitHub didn\'t answer just now. The link below still works.';
    $('get').hidden = false;
  }
})();
