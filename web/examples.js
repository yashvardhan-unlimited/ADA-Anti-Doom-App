// The examples for "Try it now". Their times are always still ahead in India: from 4 PM on they are about tomorrow.
function examples(now = Date.now()) {
  const today = new Date(now + 5.5 * 3600000).getUTCHours() < 16;
  return [
    today ? 'Aaj DSA padhna hai 2 ghante, phir gym 7 baje. Kal 5 baje tak lab report submit karni hai'
      : 'Kal DSA padhna hai 2 ghante, phir gym 7 baje. Parso 5 baje tak lab report submit karni hai',
    `${today ? 'Revise' : 'Tomorrow revise'} maths for 90 minutes, watch the OS lecture, dinner at 8:30 pm, call mom at 9:30 pm`,
  ];
}

if (typeof module !== 'undefined') module.exports = { examples };
else {
  const fill = () => document.querySelectorAll('[data-example]').forEach((el) => { el.textContent = examples()[el.dataset.example - 1]; });
  fill();
  setInterval(fill, 60000);   // the page may stay open past 4 PM
}
