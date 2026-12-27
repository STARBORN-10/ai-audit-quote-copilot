// Type or speak. Typed words go to the form as they are. For speech, the browser's own speech recognition writes the words; the finished text goes to the form.
// Hinglish is heard as Hindi, then written in Roman letters by copilot/speech.py.
const Speech = window.SpeechRecognition || window.webkitSpeechRecognition;
const HEARS = { hinglish: 'hi-IN', hindi: 'hi-IN', english: 'en-IN' }, LONGEST = 120000, ADDED = 'Added below. Tap again to say more.';
const PROBLEMS = {
  'not-allowed': 'The microphone is blocked. Allow it from the icon beside the web address, then try again.',
  'service-not-allowed': 'The microphone is blocked in this browser. You can type below instead.',
  'audio-capture': 'No microphone was found. You can type below instead.',
  'network': 'The speech service could not be reached. Check your internet, or type below instead.',
  'no-speech': 'We could not hear anything. Tap the button and try again.',
  'language-not-supported': 'This browser cannot hear that language. Try another one, or type below.',
};

export default function ({ parentElement, setTriggerValue, data }) {
  const box = parentElement.querySelector('.voice');
  if (!box) return;
  box.send = said => setTriggerValue('said', said); // renewed each time the page redraws
  if (box.ready) { if (!data?.heard) box.reset(); return; }
  box.ready = true;
  const mic = box.querySelector('.mic'), label = mic.querySelector('span'), words = box.querySelector('.words'), tongues = [...box.querySelectorAll('[data-lang]')];
  const idle = label.textContent, say = (text, bad) => { words.textContent = text; words.classList.toggle('bad', !!bad); };
  const hint = words.textContent;
  const form = box.querySelector('.typed'), typed = form?.querySelector('textarea');
  let last = '';
  box.reset = () => { if (!ear && words.textContent === ADDED) say(hint); if (last) { if (!typed.value) typed.value = last; last = ''; } }; // after Undo
  let lang = 'hinglish', ear = null, text = '', problem = '', timer;

  tongues.forEach(b => b.addEventListener('click', () => { if (ear) return; lang = b.dataset.lang; tongues.forEach(x => x.setAttribute('aria-pressed', x === b)); }));
  const hand = () => { const wrote = typed.value.trim(); if (!wrote) return false; last = wrote; typed.value = ''; box.send({ text: wrote, typed: true }); return true; };
  form?.addEventListener('submit', e => { e.preventDefault(); if (!hand() && !last) typed.focus(); });
  typed?.addEventListener('change', hand); // also when the visitor moves on without pressing the button
  typed?.addEventListener('keydown', e => { if (e.key === 'Enter' && (e.ctrlKey || e.metaKey)) { e.preventDefault(); hand(); } });
  if (!Speech) { mic.disabled = true; say('Speaking works in Chrome, Edge and Safari. In this browser, please type below.'); return; }

  const listening = on => { box.classList.toggle('on', on); mic.setAttribute('aria-pressed', on); label.textContent = on ? 'Done speaking' : idle; tongues.forEach(b => { b.disabled = on; }); };

  mic.addEventListener('click', () => {
    if (ear) { ear.stop(); return; }
    text = ''; problem = '';
    ear = new Speech();
    ear.lang = HEARS[lang]; ear.interimResults = true;
    ear.continuous = !/Android/i.test(navigator.userAgent); // Android repeats words in continuous mode
    ear.onresult = e => { text = [...e.results].map(r => r[0].transcript.trim()).filter(Boolean).join(' '); say(text); words.scrollTop = words.scrollHeight; };
    ear.onerror = e => { if (e.error !== 'aborted') problem = PROBLEMS[e.error] || 'Listening stopped. Please try again, or type below.'; };
    ear.onend = () => {
      clearTimeout(timer); ear = null; listening(false);
      if (!box.isConnected) return;
      if (text) { say(ADDED); box.send({ text, lang }); } else say(problem || PROBLEMS['no-speech'], true);
    };
    try { ear.start(); listening(true); say('Listening. Speak now.'); timer = setTimeout(() => ear?.stop(), LONGEST); }
    catch { ear = null; listening(false); say(PROBLEMS['not-allowed'], true); }
  });
  // Leaving the screen switches the microphone off.
  const watch = setInterval(() => { if (!box.isConnected) { clearInterval(watch); ear?.abort(); } }, 500);
}
