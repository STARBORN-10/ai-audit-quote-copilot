// The two choices on the start page: tap a business to watch its homepage take shape, and drag to compare old and new.
// Without this script the cards still show one design and a half-and-half comparison.
const calm = matchMedia('(prefers-reduced-motion:reduce)').matches;

function start() {
  const off = new AbortController(), on = (name, fn) => document.addEventListener(name, fn, { signal: off.signal, passive: true });
  let now = 0, next = performance.now() + 6500, picked = false, held = false, frame, began = performance.now();
  const visible = el => { const r = el?.getBoundingClientRect(); return r && r.bottom > 80 && r.top < innerHeight - 80 && !document.hidden; };

  const show = i => {
    now = i;
    document.querySelectorAll('.try [data-n]').forEach(el => { const same = +el.dataset.n === i; el.tagName === 'BUTTON' ? el.setAttribute('aria-pressed', same) : el.classList.toggle('on', same); });
  };
  const slide = (box, x) => {
    x = Math.min(96, Math.max(4, x)); box.style.setProperty('--x', x + '%'); box.closest('.versus').dataset.side = x < 34 ? 'new' : x > 66 ? 'old' : 'both';
    const input = box.querySelector('input'); if (input && document.activeElement !== input) input.value = x;
  };

  on('click', e => { const b = e.target.closest?.('.try button[data-n]'); if (b) { picked = true; show(+b.dataset.n); } });
  on('input', e => { const box = e.target.closest?.('.compare'); if (box) { held = true; slide(box, +e.target.value); } });
  on('pointermove', e => { const box = e.pointerType === 'mouse' && e.target.closest?.('.compare'); if (box) { held = true; const r = box.getBoundingClientRect(); slide(box, (e.clientX - r.left) / r.width * 100); } });

  const tick = t => {
    frame = requestAnimationFrame(tick);
    const box = document.querySelector('.compare'), reel = document.querySelector('.try');
    if (!held && box && visible(box)) slide(box, 52 - 20 * Math.sin((t - began) / 1900)); // sways gently until someone takes over
    if (!picked && t > next) { next = t + 6500; if (visible(reel)) show((now + 1) % reel.querySelectorAll('button[data-n]').length); }
  };
  if (!calm) frame = requestAnimationFrame(tick);
  return () => { off.abort(); cancelAnimationFrame(frame); };
}

let stop;
export default function () {
  stop?.(); stop = start();
  return () => { stop?.(); stop = null; };
}
