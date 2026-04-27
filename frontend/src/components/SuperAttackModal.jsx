import React from 'react';
import CardView from './CardView';

export default function SuperAttackModal({ state, onPick }) {
  const psa = state.pending_super_attack;
  if (!psa) return null;
  const targets = psa.available_targets || [];
  // Find own attacking frontline for context
  const human = state.players[0];
  const ownFront = human.frontlines.find(f => f.id === psa.source_frontline_id);

  return (
    <div className="end-overlay" data-testid="super-attack-modal">
      <div className="end-card" style={{ maxWidth: 720 }}>
        <div className="text-xs font-mono uppercase tracking-widest text-yellow-300 mb-2">Süper Saldırı — 21 Birlik</div>
        <h2 className="font-display text-2xl text-[var(--text)] mb-1">Hedef cepheyi seç</h2>
        <div className="text-[var(--text-muted)] text-sm mb-5">SaldıranSal cepheni ordusu yok edilecek; rakip cephe tamamen yıkılacak.</div>

        {ownFront && (
          <div className="mb-4 p-3 rounded-md border border-yellow-500/40 bg-yellow-500/5">
            <div className="text-xs uppercase font-mono text-yellow-300 mb-2">Saldıran Cephe</div>
            <div className="flex items-end gap-0">
              <CardView card={ownFront.commander} size="sm" />
              {ownFront.army.map((c, i) => (
                <div key={c.id} style={{ marginLeft: i === 0 ? -10 : -38 }}><CardView card={c} size="sm" /></div>
              ))}
            </div>
          </div>
        )}

        <div className="text-xs uppercase font-mono text-[var(--text-muted)] mb-2">Olası Hedefler ({targets.length})</div>
        <div className="grid grid-cols-1 sm:grid-cols-2 gap-2 max-h-[300px] overflow-y-auto">
          {targets.map((t, i) => {
            const opp = state.players[t.target_player_id];
            const oppFront = opp?.frontlines.find(f => f.id === t.target_frontline_id);
            if (!oppFront) return null;
            return (
              <button
                key={i}
                data-testid={`super-target-${i}`}
                onClick={() => onPick(t.target_player_id, t.target_frontline_id)}
                className="text-left p-3 rounded-md border border-[var(--panel-border)] hover:border-[var(--danger)] hover:bg-[rgba(163,58,43,0.08)] transition-colors"
              >
                <div className="flex items-center justify-between mb-2">
                  <div className="font-display">{opp.name}</div>
                  <div className="font-mono text-[var(--brass)] text-sm">{t.defender_total}/21{t.defender_has_joker_commander ? ' (Joker)' : ''}</div>
                </div>
                <div className="flex items-end gap-0">
                  <CardView card={oppFront.commander} size="tiny" />
                  {oppFront.army.slice(0, 5).map((c, k) => (
                    <div key={c.id} style={{ marginLeft: k === 0 ? -8 : -22 }}><CardView card={c} size="tiny" /></div>
                  ))}
                </div>
              </button>
            );
          })}
        </div>
      </div>
    </div>
  );
}
