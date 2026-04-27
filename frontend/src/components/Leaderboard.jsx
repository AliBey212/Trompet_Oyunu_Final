import React, { useState, useEffect } from 'react';
import { useNavigate } from 'react-router-dom';
import { getLeaderboard } from '../api';
import { sfx } from '../audio';

export default function Leaderboard() {
  const navigate = useNavigate();
  const [data, setData] = useState({ leaderboard: [], recent: [] });
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    (async () => {
      try {
        const d = await getLeaderboard();
        setData(d);
      } finally { setLoading(false); }
    })();
  }, []);

  return (
    <div className="battlefield-bg min-h-screen py-10 px-4">
      <div className="max-w-4xl mx-auto panel-brass p-8" data-testid="leaderboard-screen">
        <div className="flex items-center justify-between mb-6">
          <button onClick={() => { sfx.buttonClick(); navigate('/'); }} className="btn-ghost">← Menü</button>
          <h1 className="font-display text-3xl text-[var(--brass)]">Liderlik Tablosu</h1>
          <div className="w-10" />
        </div>

        {loading ? (
          <div className="text-[var(--text-muted)]">Yükleniyor…</div>
        ) : (
          <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
            <div>
              <div className="text-xs font-mono uppercase tracking-widest text-[var(--text-muted)] mb-2">En İyi Komutanlar</div>
              {data.leaderboard.length === 0 ? (
                <div className="text-[var(--text-faint)] text-sm">Henüz oyun verisi yok.</div>
              ) : (
                <div className="divide-y divide-[var(--panel-border)] border border-[var(--panel-border)] rounded-md">
                  {data.leaderboard.map((row, i) => (
                    <div key={i} className="flex items-center justify-between p-3 text-sm">
                      <div className="flex items-center gap-3">
                        <div className="font-display text-[var(--brass)] w-6 text-right">{i + 1}</div>
                        <div className="font-display">{row.player_name}</div>
                      </div>
                      <div className="flex items-center gap-4 font-mono text-xs">
                        <div><span className="text-[var(--text-faint)]">G:</span> <strong>{row.games}</strong></div>
                        <div><span className="text-[var(--text-faint)]">Z:</span> <strong className="text-yellow-300">{row.wins}</strong></div>
                        <div><span className="text-[var(--text-faint)]">%</span> <strong>{row.win_rate}</strong></div>
                        <div><span className="text-[var(--text-faint)]">Tur:</span> <strong>{row.avg_turns}</strong></div>
                      </div>
                    </div>
                  ))}
                </div>
              )}
            </div>
            <div>
              <div className="text-xs font-mono uppercase tracking-widest text-[var(--text-muted)] mb-2">Son Oyunlar</div>
              {data.recent.length === 0 ? (
                <div className="text-[var(--text-faint)] text-sm">Henüz oyun yok.</div>
              ) : (
                <div className="space-y-1">
                  {data.recent.map((g, i) => (
                    <div key={i} className="flex items-center justify-between p-2 border border-[var(--panel-border)] rounded text-xs">
                      <div>
                        <span className={`font-display ${g.winner_is_human ? 'text-yellow-300' : 'text-[var(--text)]'}`}>
                          {g.winner_is_human ? '★ Zafer' : 'Yenilgi'}
                        </span>
                        <span className="text-[var(--text-faint)] ml-2">· {g.win_reason} · {g.turns} tur</span>
                      </div>
                      <div className="font-mono text-[var(--text-faint)]">{(g.player_name || '').slice(0, 12)}</div>
                    </div>
                  ))}
                </div>
              )}
            </div>
          </div>
        )}
      </div>
    </div>
  );
}
