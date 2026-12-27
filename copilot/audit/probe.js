// Runs inside the audited page and returns plain measurements. It changes nothing on the page.
() => {
  const visible = (el) => {
    const r = el.getBoundingClientRect(), s = getComputedStyle(el);
    return r.width > 0 && r.height > 0 && s.visibility !== 'hidden' && s.display !== 'none' && parseFloat(s.opacity) > 0.05;
  };
  const text = (el) => (el.innerText || el.textContent || '').replace(/\s+/g, ' ').trim();
  const all = (q) => [...document.querySelectorAll(q)];
  const meta = (q) => document.querySelector(q)?.getAttribute('content')?.trim() || null;
  const parse = (c) => { const m = c.match(/^rgba?\(([^)]+)\)/); if (!m) return null; const p = m[1].split(/[ ,\/]+/).map(Number); return p.length < 4 ? [...p, 1] : p; };
  const lum = (c) => { const f = c.slice(0, 3).map(v => { v /= 255; return v <= 0.03928 ? v / 12.92 : ((v + 0.055) / 1.055) ** 2.4; }); return 0.2126 * f[0] + 0.7152 * f[1] + 0.0722 * f[2]; };
  // Solid background behind an element, or null when an image, gradient or transparency makes it unknowable.
  const backdrop = (el) => {
    for (let n = el; n; n = n.parentElement) {
      const s = getComputedStyle(n);
      if (s.backgroundImage !== 'none') return null;
      const c = parse(s.backgroundColor);
      if (!c) return null;
      if (c[3] === 1) return c;
      if (c[3] > 0) return null;
      if (s.position === 'fixed' || s.position === 'absolute') return null;
    }
    return [255, 255, 255, 1];
  };
  const width = innerWidth, height = innerHeight;
  const leaves = all('body *').filter(el => [...el.childNodes].some(n => n.nodeType === 3 && n.textContent.trim().length > 1) && visible(el) && !['SCRIPT', 'STYLE', 'NOSCRIPT'].includes(el.tagName));
  let contrastChecked = 0; const lowContrast = [], faint = [], tiny = []; let smallText = 0;
  for (const el of leaves) {
    const s = getComputedStyle(el), size = parseFloat(s.fontSize);
    if (size < 12) { smallText++; tiny.push(el); }
    const fg = parse(s.color), bg = backdrop(el);
    if (!fg || fg[3] < 1 || !bg) continue;
    contrastChecked++;
    const [a, b] = [lum(fg), lum(bg)].sort((x, y) => y - x), ratio = (a + 0.05) / (b + 0.05);
    const large = size >= 24 || (size >= 18.66 && parseInt(s.fontWeight) >= 700);
    if (ratio < (large ? 3 : 4.5)) { lowContrast.push({ text: text(el).slice(0, 50), ratio: +ratio.toFixed(2) }); faint.push(el); }
  }
  const plain = (el) => { const c = el.cloneNode(true); c.querySelectorAll('[class*=material-symbols],[class*=material-icons],svg,style,script').forEach(n => n.remove()); return (c.textContent || '').replace(/\s+/g, ' ').trim(); };
  const name = (el) => (el.getAttribute('aria-label') || el.getAttribute('title') || plain(el) || el.querySelector('img[alt]')?.alt || (el.getAttribute('aria-labelledby') ? 'x' : '') || el.value || '').trim();
  const actions = all('a[href], button, input[type=submit], [role=button]').filter(visible);
  const inline = (el) => el.tagName === 'A' && getComputedStyle(el).display === 'inline' && el.parentElement && text(el.parentElement).length > text(el).length + 12;
  const smallTargets = actions.filter(el => { const r = el.getBoundingClientRect(); return (r.width < 24 || r.height < 24) && !inline(el); });
  const cta = /\b(contact|enquir|inquir|quote|book|buy|shop|order|call|get started|start|demo|appointment|whatsapp|sign ?up|join|apply|request|donate|consult)/i;
  const heroActions = actions.filter(el => { const r = el.getBoundingClientRect(); return r.top >= 0 && r.bottom <= height && cta.test(name(el) + ' ' + (el.getAttribute('href') || '')); });
  const images = all('img').filter(visible);
  const oversized = images.filter(i => i.naturalWidth > 400 && i.naturalWidth > 2 * i.getBoundingClientRect().width * devicePixelRatio);
  const fields = all('input:not([type=hidden]):not([type=submit]):not([type=button]), textarea, select').filter(visible);
  const unlabelled = fields.filter(f => !(f.labels?.length || f.getAttribute('aria-label') || f.getAttribute('aria-labelledby') || f.title));
  // Where problems sit on the first screen, as percentages, so the app can mark them on the screenshot.
  const place = (els) => els.map(el => el.getBoundingClientRect()).filter(r => r.width > 0 && r.top >= 0 && r.left >= 0 && r.top < height && r.left < width).slice(0, 4)
    .map(r => ({ x: +(100 * r.left / width).toFixed(2), y: +(100 * r.top / height).toFixed(2), w: +(100 * Math.min(r.width, width - r.left) / width).toFixed(2), h: +(100 * Math.min(r.height, height - r.top) / height).toFixed(2) }));
  const boxes = { smallTargets: place(smallTargets), lowContrast: place(faint), smallText: place(tiny), missingAlt: place(images.filter(i => !i.hasAttribute('alt'))),
    oversized: place(oversized), unlabelled: place(unlabelled), unnamed: place(actions.filter(el => !name(el))) };
  const links = all('a[href]').map(a => a.getAttribute('href') || '');
  const body = text(document.body);
  return {
    boxes, width, height, url: location.href, title: document.title.trim() || null, description: meta('meta[name=description i]'),
    canonical: document.querySelector('link[rel=canonical]')?.href || null, robots: meta('meta[name=robots i]'), viewport: meta('meta[name=viewport i]'),
    lang: document.documentElement.lang || null, ogImage: meta('meta[property="og:image"]'),
    h1: all('h1').map(text).filter(Boolean).slice(0, 5), h2: all('h2').map(text).filter(Boolean).slice(0, 12),
    structuredData: all('script[type="application/ld+json"]').length, scrollWidth: document.documentElement.scrollWidth,
    images: images.length, missingAlt: images.filter(i => !i.hasAttribute('alt')).length, oversized: oversized.length,
    fields: fields.length, unlabelled: unlabelled.length, actions: actions.length, unnamed: actions.filter(el => !name(el)).length,
    smallTargets: smallTargets.length, smallTargetSamples: smallTargets.slice(0, 4).map(el => name(el).slice(0, 40)).filter(Boolean),
    textBlocks: leaves.length, smallText, contrastChecked, lowContrast: lowContrast.length, lowContrastSamples: lowContrast.slice(0, 5),
    heroActions: [...new Set(heroActions.map(el => name(el).slice(0, 40)).filter(Boolean))].slice(0, 4),
    phone: links.some(h => h.startsWith('tel:')), email: links.some(h => h.startsWith('mailto:')),
    whatsapp: links.some(h => /wa\.me|whatsapp\.com|whatsapp:/i.test(h)), contactLink: links.some(h => /contact|enquir|inquir/i.test(h)),
    form: all('form').some(f => f.querySelector('textarea, input[type=email], input[type=tel]')),
    privacy: links.some(h => /privacy/i.test(h)), trust: /testimonial|reviews?\b|our clients|case stud|trusted by|years of experience|certified|rated/i.test(body),
    words: body.split(/\s+/).length, text: body.slice(0, 6000),
  };
}
