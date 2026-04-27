/**
 * Audio engine: procedural SFX via Web Audio API + HTML5 Audio for background music.
 * Zero external sound assets; all SFX synthesized at runtime.
 */

let audioCtx = null;
function ctx() {
  if (typeof window === 'undefined') return null;
  if (!audioCtx) {
    try {
      audioCtx = new (window.AudioContext || window.webkitAudioContext)();
    } catch (e) {
      return null;
    }
  }
  // Resume if suspended (autoplay policy)
  if (audioCtx.state === 'suspended') audioCtx.resume().catch(() => {});
  return audioCtx;
}

// Persistent settings
const LS_KEY = 'trompet_audio';
function loadSettings() {
  try {
    const raw = localStorage.getItem(LS_KEY);
    if (raw) return { sfx: 0.7, music: 0.5, muted: false, ...JSON.parse(raw) };
  } catch {}
  return { sfx: 0.7, music: 0.5, muted: false };
}
let settings = loadSettings();
function saveSettings() {
  try { localStorage.setItem(LS_KEY, JSON.stringify(settings)); } catch {}
}
export function getAudioSettings() { return { ...settings }; }
export function setSfxVolume(v) { settings.sfx = Math.max(0, Math.min(1, v)); saveSettings(); }
export function setMusicVolume(v) {
  settings.music = Math.max(0, Math.min(1, v));
  if (musicEl) musicEl.volume = effectiveMusicVol();
  saveSettings();
}
export function setMuted(m) {
  settings.muted = !!m; saveSettings();
  if (musicEl) musicEl.volume = effectiveMusicVol();
}
function effectiveMusicVol() { return settings.muted ? 0 : settings.music; }
function effectiveSfxVol() { return settings.muted ? 0 : settings.sfx; }

// ---------- Synthesized SFX ----------
function envelope(gain, t0, attack, decay, sustainLevel, sustainDur, release, peak = 1) {
  // Clamp negative durations to 0 to avoid Web Audio RangeError
  attack = Math.max(0, attack);
  decay = Math.max(0, decay);
  sustainDur = Math.max(0, sustainDur);
  release = Math.max(0, release);
  gain.gain.cancelScheduledValues(t0);
  gain.gain.setValueAtTime(0, t0);
  gain.gain.linearRampToValueAtTime(peak, t0 + attack);
  gain.gain.linearRampToValueAtTime(sustainLevel * peak, t0 + attack + decay);
  gain.gain.setValueAtTime(sustainLevel * peak, t0 + attack + decay + sustainDur);
  gain.gain.linearRampToValueAtTime(0, t0 + attack + decay + sustainDur + release);
}

function playTone({ type = 'sine', freq = 440, freqEnd, dur = 0.2, attack = 0.005, decay = 0.04, sustain = 0.4, release = 0.08, vol = 0.3 }) {
  const c = ctx(); if (!c) return;
  const osc = c.createOscillator();
  const g = c.createGain();
  osc.type = type;
  osc.frequency.setValueAtTime(freq, c.currentTime);
  if (freqEnd) osc.frequency.exponentialRampToValueAtTime(Math.max(1, freqEnd), c.currentTime + dur);
  osc.connect(g); g.connect(c.destination);
  const sustainDur = Math.max(0, dur - attack - decay - release);
  envelope(g, c.currentTime, attack, decay, sustain, sustainDur, release, vol * effectiveSfxVol());
  osc.start(c.currentTime);
  osc.stop(c.currentTime + dur + 0.05);
}

function playNoise({ dur = 0.2, attack = 0.005, decay = 0.05, sustain = 0.3, release = 0.1, vol = 0.25, filterFreq = 2000, filterQ = 1, filterEndFreq, filterType = 'bandpass' }) {
  const c = ctx(); if (!c) return;
  const len = Math.max(1, Math.floor(c.sampleRate * dur));
  const buffer = c.createBuffer(1, len, c.sampleRate);
  const data = buffer.getChannelData(0);
  for (let i = 0; i < len; i++) data[i] = (Math.random() * 2 - 1);
  const src = c.createBufferSource();
  src.buffer = buffer;
  const filter = c.createBiquadFilter();
  filter.type = filterType;
  filter.frequency.setValueAtTime(filterFreq, c.currentTime);
  filter.Q.value = filterQ;
  if (filterEndFreq) filter.frequency.exponentialRampToValueAtTime(Math.max(1, filterEndFreq), c.currentTime + dur);
  const g = c.createGain();
  src.connect(filter); filter.connect(g); g.connect(c.destination);
  const sustainDur = Math.max(0, dur - attack - decay - release);
  envelope(g, c.currentTime, attack, decay, sustain, sustainDur, release, vol * effectiveSfxVol());
  src.start(c.currentTime);
  src.stop(c.currentTime + dur + 0.05);
}

export const sfx = {
  cardDraw: () => playNoise({ dur: 0.32, filterType: 'bandpass', filterFreq: 1800, filterEndFreq: 600, filterQ: 1.5, vol: 0.32, sustain: 0.5 }),
  cardPlace: () => {
    playTone({ type: 'sine', freq: 220, freqEnd: 90, dur: 0.16, vol: 0.22 });
    playNoise({ dur: 0.18, filterType: 'lowpass', filterFreq: 800, vol: 0.18, sustain: 0.5 });
  },
  cardHover: () => playTone({ type: 'triangle', freq: 1200, freqEnd: 1500, dur: 0.06, vol: 0.07, attack: 0.003, decay: 0.01, sustain: 0.3, release: 0.04 }),
  cardFlip: () => playNoise({ dur: 0.24, filterType: 'bandpass', filterFreq: 800, filterEndFreq: 2400, filterQ: 1.2, vol: 0.18, sustain: 0.4 }),
  buttonClick: () => playTone({ type: 'square', freq: 880, freqEnd: 660, dur: 0.08, vol: 0.12, attack: 0.002, decay: 0.02, sustain: 0.4, release: 0.05 }),
  buttonHover: () => playTone({ type: 'sine', freq: 700, freqEnd: 900, dur: 0.05, vol: 0.06 }),
  turnChange: () => {
    playTone({ type: 'sine', freq: 660, dur: 0.12, vol: 0.18 });
    setTimeout(() => playTone({ type: 'sine', freq: 880, dur: 0.18, vol: 0.18 }), 90);
  },
  attack: () => {
    playNoise({ dur: 0.45, filterType: 'highpass', filterFreq: 200, filterEndFreq: 4000, vol: 0.4, sustain: 0.7, attack: 0.005, decay: 0.05, release: 0.2 });
    playTone({ type: 'sawtooth', freq: 220, freqEnd: 80, dur: 0.4, vol: 0.22 });
  },
  superAttack: () => {
    playTone({ type: 'sawtooth', freq: 440, freqEnd: 880, dur: 0.18, vol: 0.28 });
    setTimeout(() => playTone({ type: 'square', freq: 660, freqEnd: 220, dur: 0.5, vol: 0.32 }), 150);
    setTimeout(() => playNoise({ dur: 0.6, filterType: 'highpass', filterFreq: 800, vol: 0.4, sustain: 0.7 }), 100);
  },
  win: () => {
    const notes = [523, 659, 784, 1047]; // C5 E5 G5 C6 fanfare
    notes.forEach((f, i) => setTimeout(() => playTone({ type: 'triangle', freq: f, dur: 0.32, vol: 0.3, sustain: 0.6 }), i * 130));
  },
  lose: () => {
    const notes = [392, 311, 247, 196]; // descending
    notes.forEach((f, i) => setTimeout(() => playTone({ type: 'sine', freq: f, dur: 0.4, vol: 0.28, sustain: 0.5 }), i * 200));
  },
  banish: () => playNoise({ dur: 0.28, filterType: 'lowpass', filterFreq: 1200, filterEndFreq: 200, vol: 0.22, sustain: 0.5 }),
  illegal: () => {
    playTone({ type: 'square', freq: 220, dur: 0.1, vol: 0.18 });
    setTimeout(() => playTone({ type: 'square', freq: 180, dur: 0.12, vol: 0.18 }), 90);
  },
  botThink: () => playTone({ type: 'sine', freq: 380, freqEnd: 460, dur: 0.18, vol: 0.08, attack: 0.04, decay: 0.05, sustain: 0.5, release: 0.07 }),
};

// ---------- Background music ----------
let musicEl = null;
let musicStarted = false;

export function ensureMusic() {
  if (typeof window === 'undefined') return null;
  if (!musicEl) {
    musicEl = document.createElement('audio');
    musicEl.setAttribute('data-testid', 'bg-music');
    musicEl.setAttribute('preload', 'auto');
    // Attach <source> elements: ogg first (smaller), mp3 fallback
    const sOgg = document.createElement('source');
    sOgg.src = '/audio/background_music.ogg';
    sOgg.type = 'audio/ogg';
    const sMp3 = document.createElement('source');
    sMp3.src = '/audio/background_music.mp3';
    sMp3.type = 'audio/mpeg';
    musicEl.appendChild(sOgg);
    musicEl.appendChild(sMp3);
    musicEl.loop = true;
    musicEl.volume = effectiveMusicVol();
    musicEl.style.display = 'none';
    document.body.appendChild(musicEl);
  }
  return musicEl;
}

export function startMusic() {
  const a = ensureMusic();
  if (!a) return;
  a.volume = effectiveMusicVol();
  if (a.paused) {
    const p = a.play();
    if (p && p.catch) p.catch(() => {/* autoplay blocked; will retry on user gesture */});
  }
  musicStarted = true;
}

export function stopMusic() {
  if (musicEl) musicEl.pause();
}

export function fadeMusicTo(vol, duration = 600) {
  const a = ensureMusic();
  if (!a) return;
  const start = a.volume;
  const t0 = performance.now();
  function step(now) {
    const t = Math.min(1, (now - t0) / duration);
    a.volume = start + (vol - start) * t;
    if (t < 1) requestAnimationFrame(step);
  }
  requestAnimationFrame(step);
}

// Resume audio context on first user interaction (autoplay policy)
if (typeof window !== 'undefined') {
  const unlock = () => {
    const c = ctx();
    if (c && c.state === 'suspended') c.resume().catch(() => {});
    if (!musicStarted) startMusic();
    window.removeEventListener('pointerdown', unlock);
    window.removeEventListener('keydown', unlock);
    window.removeEventListener('touchstart', unlock);
  };
  window.addEventListener('pointerdown', unlock, { once: false });
  window.addEventListener('keydown', unlock, { once: false });
  window.addEventListener('touchstart', unlock, { once: false });
}
