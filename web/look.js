// Dark, like the app, or Classic. It stands in the head, so the page never flashes in the other look.
{
  const page = document.documentElement;
  const wear = classic => {
    page.classList.toggle('classic', classic);
    document.querySelector('meta[name=theme-color]').content = classic ? '#0b120f' : '#18191b';
  };
  let classic = false;
  try { classic = localStorage.getItem('ada-look') === 'classic'; } catch { /* a browser that keeps nothing */ }
  wear(classic);

  document.addEventListener('DOMContentLoaded', () => {
    const button = document.getElementById('look');
    const name = () => {
      button.textContent = classic ? 'Dark' : 'Classic';
      button.setAttribute('aria-label', `${button.textContent} look`);
    };
    button.onclick = () => {
      wear(classic = !classic);
      name();
      try { localStorage.setItem('ada-look', classic ? 'classic' : 'dark'); } catch { /* then only until the page closes */ }
    };
    name();
    button.hidden = false;
  });
}
