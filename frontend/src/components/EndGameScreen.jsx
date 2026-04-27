import React from 'react';
import { motion } from 'framer-motion';
import { sfx } from '../audio';

function Confetti({ count = 60 }) {
  const colors = ['#B08D3C', '#f0c75e', '#E9DFC8', '#8E2B2B', '#2F7D5A'];
  return (
    <div className="absolute inset-0 pointer-events-none overflow-hidden">
      {Array.from({ length: count }).map((_, i) => {
        const left = Math.random() * 100;
        const delay = Math.random() * 0.6;
        const dur = 2.4 + Math.random() * 1.6;
        const size = 6 + Math.random() * 8;
        const rot = Math.random() * 360;
        const color = colors[i % colors.length];
        return (
          <motion.div
            key={i}
            initial={{ y: -40, x: 0, rotate: 0, opacity: 1 }}
            animate={{ y: 700, rotate: rot + 540, opacity: 0 }}
            transition={{ duration: dur, delay, ease: 'easeIn' }}
            style={{
              position: 'absolute', left: `${left}%`, top: '-30px',
              width: size, height: size * 0.6, background: color, borderRadius: 2,
              boxShadow: `0 1px 2px rgba(0,0,0,0.3)`,
            }}
          />
        );
      })}
    </div>
  );
}

export default function EndGameScreen({ state, onPlayAgain, onMenu, playerName }) {
  const winner = state.players[state.winner_id];
  const isHumanWin = state.winner_id === 0;
  const scores = state.final_scores || {};
  const winnerLabel = isHumanWin ? (playerName || winner.name) : winner.name;

  return (
    <motion.div
      className="end-overlay"
      initial={{ opacity: 0 }} animate={{ opacity: 1 }}
      transition={{ duration: 0.4 }}
      data-testid="end-game-screen"
    >
      {isHumanWin && <Confetti count={80} />}
      <motion.div
        initial={{ scale: 0.85, y: 20, opacity: 0 }}
        animate={{ scale: 1, y: 0, opacity: 1 }}
        transition={{ duration: 0.5, ease: [0.2, 0.8, 0.2, 1] }}
        className="end-card"
      >
        <motion.div
          initial={{ y: -8, opacity: 0 }} animate={{ y: 0, opacity: 1 }}
          transition={{ delay: 0.15 }}
          className="text-xs font-mono uppercase tracking-widest text-[var(--brass)] mb-2"
        >
          {isHumanWin ? 'Zafer' : 'Yenilgi'}
        </motion.div>
        <motion.h1
          initial={{ scale: 0.7, opacity: 0 }} animate={{ scale: 1, opacity: 1 }}
          transition={{ type: 'spring', stiffness: 240, damping: 18, delay: 0.18 }}
          className="font-display text-4xl md:text-5xl mb-2"
          style={{ color: isHumanWin ? '#f0c75e' : '#d96a55' }}
          data-testid="end-winner-message"
        >
          {`${winnerLabel} kazandı!`}
        </motion.h1>
        <div className="text-[var(--text-muted)] mb-6">
          {state.win_reason} · {state.turn_count} tur
        </div>

        <div className="text-xs uppercase tracking-widest font-mono text-[var(--text-muted)] mb-2">Cephe Toplamları</div>
        <div className="grid grid-cols-2 gap-2 mb-6 text-sm">
          {state.players.map((p, idx) => (
            <motion.div
              key={p.id}
              initial={{ opacity: 0, x: idx % 2 === 0 ? -10 : 10 }}
              animate={{ opacity: 1, x: 0 }}
              transition={{ delay: 0.25 + idx * 0.07 }}
              className={`p-3 rounded-md border ${p.id === state.winner_id ? 'border-[var(--brass)] bg-[rgba(176,141,60,0.08)]' : 'border-[var(--panel-border)] bg-[var(--surface)]'}`}
            >
              <div className="font-display">{p.name}{p.id === state.winner_id ? ' ★' : ''}</div>
              <div className="font-mono text-[var(--brass)] text-lg">{scores[p.id] ?? scores[String(p.id)] ?? 0}</div>
              <div className="text-[10px] text-[var(--text-faint)] uppercase tracking-widest">birlik</div>
            </motion.div>
          ))}
        </div>

        <div className="flex gap-3 justify-center">
          <motion.button
            whileHover={{ scale: 1.04 }} whileTap={{ scale: 0.97 }}
            data-testid="btn-play-again"
            onClick={() => { sfx.buttonClick(); onPlayAgain(); }}
            className="btn-brass"
          >
            Yeniden Oyna
          </motion.button>
          <motion.button
            whileHover={{ scale: 1.04 }} whileTap={{ scale: 0.97 }}
            data-testid="btn-menu-from-end"
            onClick={() => { sfx.buttonClick(); onMenu(); }}
            className="btn-ghost"
          >
            Ana Menü
          </motion.button>
        </div>
      </motion.div>
    </motion.div>
  );
}
