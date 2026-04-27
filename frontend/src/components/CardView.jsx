import React from 'react';
import { motion } from 'framer-motion';

export default function CardView({ card, size = 'md', selectable = false, selected = false, disabled = false, onClick, faceDown = false, className = '', dataTestId, animateFlip = false }) {
  const sizeClass = size === 'lg' ? 'lg' : size === 'sm' ? 'sm' : size === 'tiny' ? 'tiny' : '';
  const factionClass = card?.faction === 'red' ? 'faction-red' : card?.faction === 'black' ? 'faction-black' : '';

  if (faceDown || (card && card.hidden)) {
    return (
      <div
        className={`trompet-card ${sizeClass} card-back ${className}`}
        data-testid={dataTestId}
      >
        <span style={{ fontFamily: 'Spectral, serif' }}>T</span>
      </div>
    );
  }

  if (!card) {
    return (
      <div className={`trompet-card ${sizeClass} card-back ${className}`} data-testid={dataTestId}>
        <span>?</span>
      </div>
    );
  }

  const filename = card.image || cardImageFilename(card);
  const inner = (
    <div
      className={`trompet-card ${sizeClass} ${factionClass} ${selectable ? 'selectable' : ''} ${selected ? 'selected' : ''} ${disabled ? 'disabled' : ''} ${className}`}
      onClick={selectable && !disabled ? onClick : undefined}
      data-testid={dataTestId}
      title={cardLabel(card)}
    >
      <img src={`/cards/${filename}`} alt={cardLabel(card)} draggable={false} />
    </div>
  );

  if (animateFlip) {
    return (
      <motion.div
        initial={{ rotateY: 180, scale: 0.85 }}
        animate={{ rotateY: 0, scale: 1 }}
        transition={{ duration: 0.5, ease: [0.2, 0.8, 0.2, 1] }}
        style={{ transformStyle: 'preserve-3d', perspective: 800 }}
      >
        {inner}
      </motion.div>
    );
  }
  return inner;
}

export function cardLabel(card) {
  if (!card) return '';
  if (card.suit === 'trompet') return 'Trompet Kartı';
  if (card.suit === 'joker') return `${card.faction === 'red' ? 'Kırmızı' : 'Siyah'} Joker`;
  if (card.suit === 'commander') return `${card.faction === 'red' ? 'Kırmızı' : 'Siyah'} ${card.rank} Komutan`;
  if (card.suit === 'army') return `${card.faction === 'red' ? 'Kırmızı' : 'Siyah'} ${card.rank} Ordu`;
  return '';
}

export function cardImageFilename(card) {
  if (!card) return 'back.jpeg';
  if (card.suit === 'trompet') return 'Trompet_Karti.jpeg';
  const prefix = card.faction === 'red' ? 'Red' : 'Black';
  if (card.suit === 'joker') return `${prefix}_Joker.jpeg`;
  if (card.suit === 'commander') return `${prefix}_${card.rank}_Commander.jpeg`;
  if (card.suit === 'army') return `${prefix}_${card.rank}_Army.jpeg`;
  return 'back.jpeg';
}
