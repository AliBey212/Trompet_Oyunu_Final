import React from 'react';
import { motion, AnimatePresence } from 'framer-motion';

const FRONT_NAMES = ['Sol Cephe', 'Orta Cephe', 'Sağ Cephe'];

export function frontName(idx) {
  if (typeof idx !== 'number' || idx < 0) return 'Cephe';
  return FRONT_NAMES[idx] || `Cephe ${idx + 1}`;
}

export function commanderLabel(rank) {
  if (!rank) return 'Komutan';
  if (rank === 'JOKER') return 'Joker Komutanı';
  return `${rank} Komutanı`;
}

export default function AttackNotification({ items }) {
  // items: [{ id, attacker, attackerCommander, target, targetCommander, kind, cardsChanged, isWin }]
  return (
    <div className="attack-notif-stack" data-testid="attack-notif-stack">
      <AnimatePresence initial={false}>
        {items.map((it) => (
          <motion.div
            key={it.id}
            className={`attack-notif ${it.kind === 'super' ? 'super' : 'weak'}`}
            data-testid={`attack-notif-${it.kind}`}
            initial={{ opacity: 0, scale: 0.85 }}
            animate={{ opacity: 1, scale: 1 }}
            exit={{ opacity: 0, scale: 0.85 }}
            transition={{ duration: 0.3, ease: [0.2, 0.8, 0.2, 1] }}
          >
            <div className="attack-notif-kind">
              {it.kind === 'super' ? '⚡ Süper Saldırı' : '⚔ Saldırı'}
            </div>
            <div className="attack-notif-info">
              <span className="attack-notif-attacker">{it.attacker}</span>
              <span className="attack-notif-sep"> - </span>
              <span className="attack-notif-cmd">{it.attackerCommander}</span>
              <span className="attack-notif-arrow"> → </span>
              <span className="attack-notif-target">{it.target}</span>
              <span className="attack-notif-sep"> - </span>
              <span className="attack-notif-cmd">{it.targetCommander}</span>
            </div>
            <div
              className={`attack-notif-change ${it.isWin ? 'win' : 'lose'}`}
              data-testid={`attack-notif-change-${it.isWin ? 'win' : 'lose'}`}
            >
              Saldırı Sonrası: {it.cardsChanged} kart {it.isWin ? 'kazanıldı' : 'kaybedildi'}
            </div>
          </motion.div>
        ))}
      </AnimatePresence>
    </div>
  );
}
