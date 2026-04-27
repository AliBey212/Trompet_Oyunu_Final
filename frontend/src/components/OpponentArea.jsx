import React from 'react';
import { motion } from 'framer-motion';
import CardView from './CardView';
import FrontlineView from './FrontlineView';

export default function OpponentArea({ player, isCurrentTurn, isThinking, onFrontlineClick, attackTargetIds }) {
  const slots = [0, 1, 2].map(i => player.frontlines[i] || null);
  return (
    <motion.div
      layout
      animate={isCurrentTurn ? { boxShadow: '0 0 0 2px rgba(176,141,60,0.6)' } : { boxShadow: '0 0 0 0 rgba(176,141,60,0)' }}
      transition={{ duration: 0.25 }}
      className={`opponent-card ${isCurrentTurn ? 'active' : ''}`}
      data-testid={`opponent-${player.id}`}
    >
      <div className="flex items-center justify-between mb-2">
        <div className="flex items-center gap-2">
          <div className="w-2.5 h-2.5 rounded-full" style={{ background: isCurrentTurn ? 'var(--brass)' : 'var(--steel)' }} />
          <div className="font-display text-base text-[var(--text)]">{player.name}</div>
          {isThinking && (
            <motion.div
              animate={{ rotate: 360 }}
              transition={{ repeat: Infinity, duration: 1.4, ease: 'linear' }}
              className="ml-2 w-3 h-3 rounded-full border-2 border-[var(--brass)] border-t-transparent"
              data-testid={`thinking-${player.id}`}
              title="düşünüyor"
            />
          )}
          {isThinking && (
            <span className="text-[10px] uppercase tracking-widest font-mono text-[var(--brass)]">düşünüyor…</span>
          )}
        </div>
        <div className="flex items-center gap-1 text-[var(--text-muted)] text-xs font-mono">
          <span>{player.hand_count}</span>
          <span className="opacity-50">kart</span>
        </div>
      </div>

      {/* Mini hand stack */}
      <div className="flex items-center gap-0 mb-3 h-[44px]">
        {Array.from({ length: Math.min(player.hand_count, 8) }).map((_, i) => (
          <motion.div
            key={i}
            initial={{ opacity: 0, x: -10 }}
            animate={{ opacity: 1, x: 0 }}
            transition={{ delay: i * 0.04, duration: 0.25 }}
            style={{ marginLeft: i === 0 ? 0 : -28 }}
          >
            <CardView faceDown size="tiny" />
          </motion.div>
        ))}
        {player.hand_count > 8 && <div className="text-[10px] text-[var(--text-faint)] ml-2">+{player.hand_count - 8}</div>}
      </div>

      <div className="grid grid-cols-3 gap-2">
        {slots.map((f, idx) => f ? (
          <FrontlineView
            key={f.id}
            frontline={f}
            owner={player}
            compact
            isAttackTarget={attackTargetIds && attackTargetIds.has(f.id)}
            isSuperReady={f.can_super}
            onClick={() => onFrontlineClick && onFrontlineClick(f)}
          />
        ) : (
          <div key={idx} className="frontline-slot empty flex items-center justify-center text-[10px] uppercase tracking-widest font-mono text-[var(--text-faint)] min-h-[100px]">
            Boş
          </div>
        ))}
      </div>
    </motion.div>
  );
}
