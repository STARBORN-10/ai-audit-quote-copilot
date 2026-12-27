// The opening of the start page. Thousands of dots show an old website, rebuild it as a new one, then turn into a price.
// Plain WebGL2, no libraries, no downloads. Pauses off screen and stands still when the visitor prefers less motion.
const W = 560, H = 400;
const YELLOW = '#ffd761', WHITE = '#f3faf8', MINT = '#7fd1c7', TEAL = '#2f8f8b', GREY = '#7f9794', RED = '#ff8f70';

const box = (c, x, y, w, h, r = 5) => { c.beginPath(); c.roundRect(x, y, w, h, r); c.fill(); };
const line = (c, x, y, w, h, r = 8, t = 2.4) => { c.lineWidth = t; c.beginPath(); c.roundRect(x, y, w, h, r); c.stroke(); };
const tilt = (c, x, y, a, draw) => { c.save(); c.translate(x, y); c.rotate(a); draw(); c.restore(); };

// Each shape is a list of [depth, colour, drawing]. Depth lets the parts sit in front of each other.
const SHAPES = [
  [ // the old website: crooked, crowded, with three faults marked
    [-30, GREY, c => line(c, 40, 34, 480, 336)],
    [-10, GREY, c => { tilt(c, 60, 66, -.05, () => box(c, 0, 0, 190, 14, 2)); tilt(c, 300, 52, .07, () => { for (let i = 0; i < 6; i++) box(c, i * 34, 0, 26, 9, 2); }); }],
    [6, GREY, c => { tilt(c, 66, 122, .06, () => { box(c, 0, 0, 150, 11, 2); box(c, 0, 20, 176, 11, 2); box(c, 0, 40, 98, 11, 2); box(c, 0, 60, 160, 11, 2); box(c, 0, 80, 130, 11, 2); }); }],
    [28, TEAL, c => tilt(c, 292, 112, -.09, () => box(c, 0, 0, 178, 118, 2))],
    [44, GREY, c => { tilt(c, 74, 262, .1, () => box(c, 0, 0, 92, 74, 2)); tilt(c, 196, 284, -.13, () => box(c, 0, 0, 80, 62, 2)); tilt(c, 330, 262, .05, () => box(c, 0, 0, 118, 80, 2)); }],
    [80, RED, c => { for (const [x, y] of [[268, 92], [174, 246], [474, 268]]) { c.beginPath(); c.arc(x, y, 15, 0, 7); c.fill(); } }],
  ],
  [ // the new website: a calm page in a browser window
    [-22, MINT, c => { line(c, 30, 26, 500, 348, 14); box(c, 32, 58, 496, 2.4, 0); }],
    [-18, MINT, c => { for (let i = 0; i < 3; i++) { c.beginPath(); c.arc(52 + i * 17, 43, 4.6, 0, 7); c.fill(); } line(c, 116, 34, 300, 17, 8, 1.8); }],
    [14, WHITE, c => { box(c, 62, 98, 178, 25, 4); box(c, 62, 133, 142, 25, 4); box(c, 62, 168, 164, 25, 4); }],
    [2, MINT, c => { box(c, 62, 210, 150, 6, 3); box(c, 62, 223, 122, 6, 3); }],
    [14, YELLOW, c => box(c, 62, 246, 108, 31, 15)],
    [-4, TEAL, c => { c.beginPath(); c.roundRect(286, 88, 212, 192, 14); c.moveTo(434, 152); c.arc(405, 152, 29, 0, 7, true); c.fill('evenodd'); }],
    [4, YELLOW, c => { c.beginPath(); c.arc(405, 152, 25, 0, 7); c.fill(); }],
    [34, MINT, c => { c.beginPath(); c.moveTo(290, 276); c.lineTo(352, 196); c.lineTo(398, 246); c.lineTo(430, 214); c.lineTo(494, 276); c.closePath(); c.fill(); }],
    [20, WHITE, c => { for (let i = 0; i < 4; i++) line(c, 62 + i * 112, 306, 98, 48, 7); }],
  ],
  [ // the price
    [0, YELLOW, c => { c.font = '700 400px Hind, "Noto Sans", "Segoe UI", sans-serif'; c.textAlign = 'center'; c.textBaseline = 'alphabetic'; const m = c.measureText('₹'); c.fillText('₹', W / 2, H / 2 + (m.actualBoundingBoxAscent - m.actualBoundingBoxDescent) / 2); }],
  ],
];

// Turn a drawing into N dots: x, y, depth and colour for each.
function dots(shape, n) {
  const cv = new OffscreenCanvas(W, H), c = cv.getContext('2d', { willReadFrequently: true });
  const layers = shape.map(([z, colour, draw]) => {
    c.clearRect(0, 0, W, H); c.fillStyle = c.strokeStyle = colour; draw(c);
    return [z, [1, 3, 5].map(i => parseInt(colour.slice(i, i + 2), 16) / 255), c.getImageData(0, 0, W, H).data];
  });
  let found = [], step = 5;
  while (step > .7) { // a finer grid until there are enough dots, so that edges stay straight
    found = [];
    for (const [z, rgb, px] of layers) for (let y = step / 2; y < H; y += step) for (let x = step / 2; x < W; x += step)
      if (px[(Math.floor(y) * W + Math.floor(x)) * 4 + 3] > 120) found.push([x, y, z, ...rgb]);
    if (found.length >= n) break; step *= .94;
  }
  for (let i = found.length - 1; i > 0; i--) { const j = Math.floor(Math.random() * (i + 1)); [found[i], found[j]] = [found[j], found[i]]; }
  const at = new Float32Array(n * 3), rgb = new Float32Array(n * 3);
  for (let i = 0; i < n; i++) { const p = found[i % found.length]; at.set([(p[0] - W / 2) / H, (H / 2 - p[1]) / H, p[2] / H], i * 3); rgb.set(p.slice(3), i * 3); }
  return { at, rgb };
}

const VERT = `#version 300 es
in vec3 a, b, ca, cb; in vec4 r;
uniform float k, time, dpr, size, still; uniform vec2 view, mid, turn, mouse; out vec4 colour;
void main() {
  bool dust = r.w > .93;
  float wait = (b.x + .7) * .26 + r.x * .22;                         // a wave from left to right
  float t = clamp((k * 1.5 - wait) / .9, 0., 1.); t = t * t * t * (t * (t * 6. - 15.) + 10.);
  float air = sin(t * 3.14159);
  vec3 p = mix(a, b, t);
  float turnBy = r.y * 6.283 + t * 3.;
  p += air * vec3(cos(turnBy) * .16, sin(turnBy) * .16 + (r.z - .5) * .3, .55 * (r.x - .3));
  p += (1. - air) * .0013 * vec3(sin(time * 1.3 + r.y * 40.), cos(time * 1.1 + r.x * 40.), 0.) * (1. - still);
  vec2 at = mid;
  if (dust) { p = vec3((r.x - .5) * 3.4, (r.y - .5) * 1.5, (r.z - .5) * 1.4); p.y += .03 * sin(time * .3 + r.x * 30.); p.x += .04 * cos(time * .2 + r.y * 30.); }
  float cy = cos(turn.x), sy = sin(turn.x), cx = cos(turn.y), sx = sin(turn.y);
  p.xz = mat2(cy, -sy, sy, cy) * p.xz; p.yz = mat2(cx, -sx, sx, cx) * p.yz;
  float depth = 2.6 / (2.6 - p.z);
  vec2 px = at + vec2(p.x, -p.y) * size * depth;
  vec2 away = px - mouse; float d = length(away), reach = size * .2;
  if (d < reach) px += away / max(d, 1.) * (reach - d) * .55 * (.4 + r.z);
  gl_Position = vec4(px / view * 2. - 1., 0., 1.); gl_Position.y *= -1.;
  float big = dust ? mix(1.2, r.z > .85 ? 7. : 3., r.z) : mix(1.9, 2.5, r.z) * (size / 430. * .55 + .5);
  gl_PointSize = big * dpr * depth;
  vec3 c = mix(ca, cb, t);
  colour = vec4(dust ? vec3(.5, .82, .78) : c, dust ? (r.z > .85 ? .16 : .34) : mix(.8, 1., r.y) * mix(1., .75, air));
}`;
const FRAG = `#version 300 es
precision mediump float; in vec4 colour; out vec4 o;
void main() { float d = length(gl_PointCoord - .5); float s = smoothstep(.5, .36, d); if (s < .01) discard; o = vec4(colour.rgb, 1.) * colour.a * s; }`;

function start(root) {
  const canvas = root.querySelector('canvas'), tabs = [...root.querySelectorAll('button')];
  const calm = matchMedia('(prefers-reduced-motion:reduce)').matches;
  const gl = canvas.getContext('webgl2', { alpha: true, antialias: false, premultipliedAlpha: true });
  if (!gl) { root.classList.add('flat'); return () => {}; }
  const small = innerWidth < 700, n = small ? 9000 : 20000, off = new AbortController(), on = (el, name, fn) => el && el.addEventListener(name, fn, { signal: off.signal, passive: true });

  const prog = gl.createProgram();
  for (const [type, src] of [[gl.VERTEX_SHADER, VERT], [gl.FRAGMENT_SHADER, FRAG]]) { const s = gl.createShader(type); gl.shaderSource(s, src); gl.compileShader(s); if (!gl.getShaderParameter(s, gl.COMPILE_STATUS)) console.error(gl.getShaderInfoLog(s)); gl.attachShader(prog, s); }
  gl.linkProgram(prog); gl.useProgram(prog); gl.enable(gl.BLEND); gl.blendFunc(gl.ONE, gl.ONE_MINUS_SRC_ALPHA);
  const u = name => gl.getUniformLocation(prog, name), U = Object.fromEntries(['k', 'time', 'dpr', 'size', 'still', 'view', 'mid', 'turn', 'mouse'].map(x => [x, u(x)]));
  const buffers = SHAPES.map(shape => { const d = dots(shape, n); return ['at', 'rgb'].map(key => { const b = gl.createBuffer(); gl.bindBuffer(gl.ARRAY_BUFFER, b); gl.bufferData(gl.ARRAY_BUFFER, d[key], gl.STATIC_DRAW); return b; }); });
  const cloud = new Float32Array(n * 3).map(() => (Math.random() - .5) * 1.7), cloudB = gl.createBuffer(); gl.bindBuffer(gl.ARRAY_BUFFER, cloudB); gl.bufferData(gl.ARRAY_BUFFER, cloud, gl.STATIC_DRAW);
  const seed = new Float32Array(n * 4).map(Math.random), seedB = gl.createBuffer(); gl.bindBuffer(gl.ARRAY_BUFFER, seedB); gl.bufferData(gl.ARRAY_BUFFER, seed, gl.STATIC_DRAW);
  const bind = (name, buffer, parts) => { const i = gl.getAttribLocation(prog, name); gl.bindBuffer(gl.ARRAY_BUFFER, buffer); gl.enableVertexAttribArray(i); gl.vertexAttribPointer(i, parts, gl.FLOAT, false, 0, 0); };
  bind('r', seedB, 4);

  let from = [cloudB, buffers[0][1]], to = 0, k = 0, held = 0, chosen = false, seen = true, last = performance.now(), frame, dpr = 1, mid = [0, 0], size = 1;
  const mouse = [-1e4, -1e4], turn = [0, 0], aim = [0, 0];
  const show = i => { if (i === to) return; if (k > .5) { from = buffers[to]; k = 0; } else if (from === buffers[i]) { from = buffers[to]; k = 1 - k; } else k = 0; to = i; held = 0; mark(); };
  const mark = () => tabs.forEach((t, i) => t.setAttribute('aria-pressed', i === to));
  const measure = () => {
    const box = canvas.getBoundingClientRect(), spot = root.querySelector('.spot').getBoundingClientRect(); dpr = Math.min(devicePixelRatio || 1, 2);
    const w = Math.round(box.width * dpr), h = Math.round(box.height * dpr); if (canvas.width !== w || canvas.height !== h) { canvas.width = w; canvas.height = h; }
    mid = [(spot.left - box.left + spot.width / 2) * dpr, (spot.top - box.top + spot.height / 2) * dpr]; size = Math.min(spot.height, spot.width * H / W) * dpr;
  };
  const draw = now => {
    const dt = Math.min(now - last, 60) / 1000; last = now; k = calm ? 1 : Math.min(1, k + dt / 1.9);
    if (k === 1 && !chosen && !calm && (held += dt) > (to === 1 ? 4.2 : 2.8)) show((to + 1) % SHAPES.length);
    for (const i of [0, 1]) turn[i] += (aim[i] - turn[i]) * (1 - Math.exp(-dt * 4));
    gl.viewport(0, 0, canvas.width, canvas.height); gl.clearColor(0, 0, 0, 0); gl.clear(gl.COLOR_BUFFER_BIT);
    bind('a', from[0], 3); bind('ca', from[1], 3); bind('b', buffers[to][0], 3); bind('cb', buffers[to][1], 3);
    gl.uniform1f(U.k, k); gl.uniform1f(U.time, calm ? 0 : now / 1000); gl.uniform1f(U.dpr, dpr); gl.uniform1f(U.size, size); gl.uniform1f(U.still, calm ? 1 : 0);
    gl.uniform2f(U.view, canvas.width, canvas.height); gl.uniform2f(U.mid, ...mid); gl.uniform2f(U.mouse, ...mouse);
    gl.uniform2f(U.turn, calm ? -.2 : turn[0] - .2 + Math.sin(now / 3400) * .09, calm ? .06 : turn[1] + .06);
    gl.drawArrays(gl.POINTS, 0, n);
    frame = seen && !calm ? requestAnimationFrame(draw) : 0;
  };
  const wake = () => { if (!frame) { last = performance.now(); frame = requestAnimationFrame(draw); } };
  const size_ = new ResizeObserver(() => { measure(); wake(); }); size_.observe(canvas);
  const eye = new IntersectionObserver(([e]) => { seen = e.isIntersecting; if (seen) wake(); }); eye.observe(canvas);
  on(window, 'pointermove', e => {
    if (e.pointerType !== 'mouse' || calm) return; const r = canvas.getBoundingClientRect();
    mouse[0] = (e.clientX - r.left) * dpr; mouse[1] = (e.clientY - r.top) * dpr;
    aim[0] = (e.clientX / innerWidth - .5) * .34; aim[1] = (e.clientY / innerHeight - .5) * .22;
  });
  const pick = i => { chosen = true; show(i); if (calm) wake(); };
  tabs.forEach((t, i) => on(t, 'click', () => pick(i)));
  // Pointing at a choice shows what it is about: a new website, or the old one.
  for (const [name, i] of [['new', 1], ['upgrade', 0]]) { const card = document.querySelector('.st-key-path_' + name); on(card, 'pointerenter', () => pick(i)); on(card, 'pointerleave', () => { chosen = false; held = 0; }); }
  if (calm) to = 1;
  mark(); measure(); wake();
  return () => { off.abort(); size_.disconnect(); eye.disconnect(); cancelAnimationFrame(frame); gl.getExtension('WEBGL_lose_context')?.loseContext(); };
}

export default function ({ parentElement }) {
  const root = parentElement.querySelector('.morph');
  if (root.stop) return root.stop; // Streamlit calls this again on every rerun
  let stop = () => {}, gone = false;
  Promise.race([document.fonts.load('700 40px Hind', '₹'), new Promise(r => setTimeout(r, 1200))]).finally(() => { if (!gone) stop = start(root); });
  return root.stop = () => { gone = true; root.stop = null; stop(); };
}
