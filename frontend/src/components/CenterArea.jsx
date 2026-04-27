import React from 'react';
import CardView from './CardView';

export default function CenterArea({ state, isHumanTurn, onDraw, legalActions }) {
  const canDrawLeft = isHumanTurn && legalActions.some(a => a.type === 'draw_left');
  const canDrawRight = isHumanTurn && legalActions.some(a => a.type === 'draw_right');
  const canDrawExile = isHumanTurn && legalActions.some(a => a.type === 'draw_exile');
  const exileTop = state.exile_pile && state.exile_pile.length > 0 ? state.exile_pile[state.exile_pile.length - 1] : null;

  return (
    <div className="panel-brass p-4" data-testid="center-area">
      <div className="flex items-center justify-between mb-3">
        <div className="text-xs font-mono uppercase tracking-widest text-[var(--text-muted)]">Savaş Alanı</div>
        <div className="text-xs font-mono text-[var(--text-faint)]">Sol: {state.left_deck_count} · Sağ: {state.right_deck_count} · Sürgün: {state.exile_pile?.length || 0}</div>
      </div>
      <div className="flex items-center justify-center gap-6">
        {/* Left deck */}
        <div className="pile clickable" data-testid="pile-left" onClick={() => canDrawLeft && onDraw('draw_left')} style={{ opacity: canDrawLeft ? 1 : 0.55 }}>
          <div className="pile-stack">
            {state.left_deck_count > 0 ? (
              <>
                <CardView faceDown size="md" />
                {state.left_deck_count > 1 && <CardView faceDown size="md" />}
                {state.left_deck_count > 2 && <CardView faceDown size="md" />}
              </>
            ) : (
              <div className="trompet-card" style={{ background: 'transparent', border: '1px dashed rgba(176,141,60,0.3)' }} />
            )}
          </div>
          <div className="text-[11px] font-mono uppercase tracking-widest text-[var(--text-muted)]">Sol Deste · {state.left_deck_count}</div>
        </div>

        {/* Trompet center */}
        <div className="flex flex-col items-center gap-2" data-testid="trompet-center">
          <CardView card={state.trompet_card} size="lg" />
          <div className="text-[11px] font-mono uppercase tracking-widest text-[var(--brass)]">Trompet</div>
        </div>

        {/* Exile pile (on top of trompet) */}
        <div className="pile clickable" data-testid="pile-exile" onClick={() => canDrawExile && onDraw('draw_exile')} style={{ opacity: canDrawExile ? 1 : 0.55 }}>
          <div className="pile-stack">
            {exileTop ? (
              <CardView card={exileTop} size="md" />
            ) : (
              <div className="trompet-card" style={{ background: 'transparent', border: '1px dashed rgba(163,58,43,0.3)' }} />
            )}
          </div>
          <div className="text-[11px] font-mono uppercase tracking-widest text-[var(--text-muted)]">Sürgün · {state.exile_pile?.length || 0}</div>
        </div>

        {/* Right deck */}
        <div className="pile clickable" data-testid="pile-right" onClick={() => canDrawRight && onDraw('draw_right')} style={{ opacity: canDrawRight ? 1 : 0.55 }}>
          <div className="pile-stack">
            {state.right_deck_count > 0 ? (
              <>
                <CardView faceDown size="md" />
                {state.right_deck_count > 1 && <CardView faceDown size="md" />}
                {state.right_deck_count > 2 && <CardView faceDown size="md" />}
              </>
            ) : (
              <div className="trompet-card" style={{ background: 'transparent', border: '1px dashed rgba(176,141,60,0.3)' }} />
            )}
          </div>
          <div className="text-[11px] font-mono uppercase tracking-widest text-[var(--text-muted)]">Sağ Deste · {state.right_deck_count}</div>
        </div>
      </div>
    </div>
  );
}
