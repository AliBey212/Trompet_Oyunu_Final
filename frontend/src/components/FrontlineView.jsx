import React from 'react';
import { motion, AnimatePresence } from 'framer-motion';
import CardView from './CardView';

export default function FrontlineView({
  frontline, owner, isOwn = false, isAttackSource = false, isAttackTarget = false,
  isPlaceTarget = false, isSuperReady = false, canBanish = false, canBeAttackSource = false,
  onClick, onBanish, compact = false,
}) {
  if (!frontline) return null;
  const total = frontline.total_combat;
  const slotClass = [
    'frontline-slot has-cards',
    isPlaceTarget ? 'target' : '',
    isAttackTarget ? 'target-attack' : '',
    isAttackSource ? 'target' : '',
    isSuperReady ? 'super-ready' : '',
  ].filter(Boolean).join(' ');

  return (
    <motion.div
      layout
      initial={{ opacity: 0, scale: 0.96 }}
      animate={{ opacity: 1, scale: 1 }}
      transition={{ duration: 0.25 }}
      className={slotClass}
      onClick={onClick}
      data-testid={`frontline-${owner?.id ?? 'x'}-${frontline.id}`}
      style={{ cursor: (isPlaceTarget || isAttackSource || isAttackTarget || canBeAttackSource) ? 'pointer' : 'default' }}
    >
      <div className="flex items-center justify-between mb-1">
        <div className="text-[11px] font-mono uppercase tracking-widest text-[var(--text-muted)]">
          {frontline.has_joker_commander ? 'Joker Komutan' : `${frontline.commander.faction === 'red' ? 'Kız' : 'Sh'} ${frontline.commander.rank} Komutan`}
        </div>
        <motion.div
          key={total}
          initial={{ scale: 1.5, color: '#f0c75e' }}
          animate={{ scale: 1, color: isSuperReady ? '#fde047' : 'var(--brass)' }}
          transition={{ duration: 0.3 }}
          className="text-xs font-mono font-semibold"
        >
          {total}/21
        </motion.div>
      </div>

      <div className="flex items-end gap-0">
        <motion.div layout
          initial={{ opacity: 0, y: -30, rotateY: 180, scale: 0.6 }}
          animate={{ opacity: 1, y: 0, rotateY: 0, scale: 1 }}
          transition={{ duration: 0.45, ease: [0.2, 0.8, 0.2, 1] }}
        >
          <CardView card={frontline.commander} size={compact ? 'sm' : 'md'} />
        </motion.div>
        {frontline.army.length > 0 && (
          <div className="flex items-end" style={{ marginLeft: -28 }}>
            <AnimatePresence initial={false}>
              {frontline.army.map((c, i) => (
                <motion.div
                  key={c.id}
                  layout
                  initial={{ opacity: 0, y: -40, scale: 0.7, rotate: -12 }}
                  animate={{ opacity: 1, y: 0, scale: 1, rotate: 0 }}
                  exit={{ opacity: 0, y: 30, scale: 0.6, transition: { duration: 0.25 } }}
                  transition={{ type: 'spring', stiffness: 220, damping: 22, mass: 0.7 }}
                  style={{ marginLeft: i === 0 ? 0 : (compact ? -38 : -52) }}
                >
                  <CardView card={c} size={compact ? 'sm' : 'md'} />
                </motion.div>
              ))}
            </AnimatePresence>
          </div>
        )}
      </div>

      {isOwn && (
        <div className="mt-2 flex items-center justify-between gap-2">
          <div className="text-[10px] font-mono text-[var(--text-faint)] uppercase">
            {frontline.army.length} ordu
          </div>
          {canBanish && (
            <button
              data-testid={`btn-banish-${frontline.id}`}
              onClick={(e) => { e.stopPropagation(); onBanish?.(); }}
              className="btn-ghost text-[11px] py-1 px-2"
              title="Son kartı sürgüne gönder"
            >
              Sürgün
            </button>
          )}
        </div>
      )}
    </motion.div>
  );
}
