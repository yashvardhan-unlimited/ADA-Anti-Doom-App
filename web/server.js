// The planner's small free server. It sleeps when nobody visits, so the home page already wakes it. docs/deploy.md has the steps.
const SERVER = location.hostname === 'anti-doom-app.vercel.app' ? 'https://ada-try.onrender.com/' : '';

async function wake() {
  for (const until = Date.now() + 150000; Date.now() < until; await new Promise(done => setTimeout(done, 3000))) {
    try {
      if ((await fetch(`${SERVER}health`, { signal: AbortSignal.timeout(90000) })).ok) return true;
    } catch { /* still asleep */ }
  }
  return false;
}
let awake = wake();
