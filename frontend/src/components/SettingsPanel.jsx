import React, { useState, useEffect } from 'react';
import { getAudioSettings, setSfxVolume, setMusicVolume, setMuted, sfx, startMusic, stopMusic } from '../audio';

export default function SettingsPanel({ open, onClose }) {
  const [s, setS] = useState(getAudioSettings());

  useEffect(() => {
    if (open) setS(getAudioSettings());
  }, [open]);

  if (!open) return null;

  const update = (patch) => {
    const next = { ...s, ...patch };
    setS(next);
    if ('sfx' in patch) setSfxVolume(patch.sfx);
    if ('music' in patch) setMusicVolume(patch.music);
    if ('muted' in patch) {
      setMuted(patch.muted);
      if (patch.muted) stopMusic(); else startMusic();
    }
  };

  return (
    <div className="end-overlay" onClick={onClose} data-testid="settings-panel">
      <div className="end-card" onClick={(e) => e.stopPropagation()} style={{ maxWidth: 460 }}>
        <div className="text-xs font-mono uppercase tracking-widest text-[var(--brass)] mb-2">Ayarlar</div>
        <h2 className="font-display text-2xl text-[var(--text)] mb-5">Ses</h2>

        <div className="space-y-4 text-left">
          <label className="block">
            <div className="flex justify-between text-sm mb-1">
              <span className="text-[var(--text-muted)]">Arka Plan Müziği</span>
              <span className="font-mono text-[var(--brass)]">{Math.round(s.music * 100)}%</span>
            </div>
            <input
              data-testid="slider-music"
              type="range" min="0" max="1" step="0.01" value={s.music}
              onChange={(e) => update({ music: parseFloat(e.target.value) })}
              className="w-full accent-[var(--brass)]"
            />
          </label>

          <label className="block">
            <div className="flex justify-between text-sm mb-1">
              <span className="text-[var(--text-muted)]">Ses Efektleri</span>
              <span className="font-mono text-[var(--brass)]">{Math.round(s.sfx * 100)}%</span>
            </div>
            <input
              data-testid="slider-sfx"
              type="range" min="0" max="1" step="0.01" value={s.sfx}
              onChange={(e) => update({ sfx: parseFloat(e.target.value) })}
              onMouseUp={() => sfx.buttonClick()}
              className="w-full accent-[var(--brass)]"
            />
          </label>

          <label className="flex items-center gap-3 cursor-pointer pt-2">
            <input
              data-testid="toggle-mute"
              type="checkbox" checked={s.muted}
              onChange={(e) => update({ muted: e.target.checked })}
              className="w-5 h-5 accent-[var(--brass)]"
            />
            <span className="text-sm text-[var(--text)]">Tüm Sesleri Sustur</span>
          </label>
        </div>

        <div className="mt-7 flex justify-end">
          <button onClick={() => { sfx.buttonClick(); onClose(); }} className="btn-brass" data-testid="btn-close-settings">
            Tamam
          </button>
        </div>
      </div>
    </div>
  );
}
