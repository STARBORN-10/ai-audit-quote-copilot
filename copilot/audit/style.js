// Runs inside a website and returns how it looks and how big it is. It changes nothing on the page.
() => {
  const parse = (c) => { const m = (c || '').match(/rgba?\(([^)]+)\)/); if (!m) return null; const p = m[1].split(/[ ,\/]+/).map(Number); return p.length > 3 && p[3] < 0.6 ? null : p.slice(0, 3); };
  const hex = (p) => '#' + p.map(v => Math.round(v).toString(16).padStart(2, '0')).join('');
  const strong = (p) => Math.max(...p) - Math.min(...p) > 55;
  const all = (q) => [...document.querySelectorAll(q)];
  const text = (el) => (el?.innerText || '').replace(/\s+/g, ' ').trim();
  const meta = (q) => document.querySelector(q)?.getAttribute('content')?.trim() || null;
  const score = {}, add = (p, n) => { if (p && strong(p)) { const k = hex(p); score[k] = (score[k] || 0) + n; } };
  const screen = innerWidth * innerHeight, grounds = {};
  for (const el of all('body, body *').slice(0, 4000)) {
    const r = el.getBoundingClientRect(), s = getComputedStyle(el);
    if (r.width < 8 || r.height < 8 || r.top > innerHeight * 4 || s.visibility === 'hidden') continue;
    const area = Math.min(r.width * r.height / screen, 1.5), bg = parse(s.backgroundColor), action = el.matches('a, button, [role=button], input[type=submit]');
    if (bg) { add(bg, area + (action ? 0.35 : 0)); if (area > 0.3) grounds[hex(bg)] = (grounds[hex(bg)] || 0) + area; }
    const paint = s.backgroundImage.includes('gradient') ? s.backgroundImage.match(/rgba?\([^)]+\)/g) || [] : [];
    paint.slice(0, 2).forEach(c => add(parse(c), area * 0.8));
    if (/^H[1-3]$|^A$/.test(el.tagName)) add(parse(s.color), 0.04);
  }
  const page = parse(getComputedStyle(document.body).backgroundColor) || parse(getComputedStyle(document.documentElement).backgroundColor) || [255, 255, 255];
  const main = Object.entries(grounds).filter(([c]) => !strong(parse('rgb(' + [1, 3, 5].map(i => parseInt(c.slice(i, i + 2), 16)).join(',') + ')'))).sort((a, b) => b[1] - a[1])[0]?.[0] || hex(page);
  const heading = document.querySelector('h1, h2'), family = heading ? getComputedStyle(heading).fontFamily : getComputedStyle(document.body).fontFamily;
  const button = all('a, button').find(b => { const c = parse(getComputedStyle(b).backgroundColor); return c && strong(c) && b.getBoundingClientRect().height > 24; });
  const links = all('a[href]').map(a => { try { return new URL(a.href, location.href); } catch { return null; } }).filter(Boolean);
  const paths = new Set(links.filter(u => u.host === location.host && /^https?:$/.test(u.protocol) && !/\.(pdf|jpe?g|png|zip|webp|svg)$/i.test(u.pathname)).map(u => u.pathname.replace(/\/$/, '') || '/'));
  paths.add(location.pathname.replace(/\/$/, '') || '/');
  const words = text(document.body).slice(0, 20000), hrefs = links.map(u => u.pathname).join(' ');
  const plain = (t) => t && t.length > 1 && t.length <= 40 && !/^(home|homepage|welcome.*|index|untitled.*|menu|skip to .*|login)$/i.test(t);
  const siteName = [meta('meta[property="og:site_name"]'), ...document.title.split(/[|–—:·]| - /).map(t => t.trim()).reverse().filter(t => t.length < 25), ...all('[class*=logo], [class*=brand], header strong, header b, header a, header div, .top, #header').slice(0, 12).map(text), text(all('body *').find(el => !el.children.length && text(el)))]
    .find(plain) || location.host.replace(/^www\./, '').split('.')[0];
  return {
    host: location.host.replace(/^www\./, ''), siteName: siteName.slice(0, 40), background: main, accents: Object.entries(score).sort((a, b) => b[1] - a[1]).map(e => e[0]).slice(0, 5),
    font: family.split(',')[0].replace(/["']/g, '').trim().slice(0, 40), serif: /(^|[^-])serif/i.test(family.replace(/sans-serif/ig, '')), radius: button ? parseFloat(getComputedStyle(button).borderTopLeftRadius) || 0 : 0,
    pages: Math.min(paths.size, 200),
    has: { online_store: /add to (cart|bag)|\bcheckout\b/i.test(words) || /\/(cart|checkout|basket)\b/i.test(hrefs), cms_blog: /\/(blog|news|articles)\b/i.test(hrefs), booking: /book (an? )?(appointment|visit|table|slot|room)/i.test(words) },
  };
}
