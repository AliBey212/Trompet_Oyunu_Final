import React, { useState, useEffect } from 'react';
import { useNavigate } from 'react-router-dom';
import { motion } from 'framer-motion';
import { sfx, startMusic } from '../audio';
import SettingsPanel from './SettingsPanel';

export default function MainMenu() {
  const navigate = useNavigate();
  const [playerName, setPlayerName] = useState(() => localStorage.getItem('trompet_name') || 'Oyuncu');
  const [showSettings, setShowSettings] = useState(false);

  useEffect(() => {
    startMusic();
  }, []);

  const handleStart = () => {
    sfx.buttonClick();
    const name = (playerName || 'Oyuncu').trim().slice(0, 20) || 'Oyuncu';
    localStorage.setItem('trompet_name', name);
    navigate('/game');
  };

  return (
    <div
      className="tavern-hero"
      data-testid="main-menu"
      style={{ backgroundImage: `url('${process.env.PUBLIC_URL || ''}/menu/main_bg.jpeg')` }}
    >
      {/* Vignette overlay for readability */}
      <div className="tavern-vignette" />

      {/* TROMPET title */}
      <motion.div
        initial={{ opacity: 0, y: -16, scale: 0.95 }}
        animate={{ opacity: 1, y: 0, scale: 1 }}
        transition={{ duration: 0.7, ease: [0.2, 0.8, 0.2, 1] }}
        className="tavern-logo-wrap"
      >
        <h1 className="tavern-title" data-testid="game-title">TROMPET</h1>
        <div className="tavern-tagline">Strateji · Komuta · Cephe</div>
      </motion.div>

      {/* Center buttons stack */}
      <motion.div
        initial={{ opacity: 0, y: 24 }}
        animate={{ opacity: 1, y: 0 }}
        transition={{ duration: 0.55, delay: 0.15 }}
        className="tavern-panel"
      >
        {/* Player name input */}
        <div className="tavern-input-wrap">
          <label className="tavern-label">Oyuncu Adın</label>
          <input
            data-testid="player-name-input"
            value={playerName}
            onChange={(e) => setPlayerName(e.target.value)}
            maxLength={20}
            className="tavern-input"
            placeholder="Oyuncu Adın"
            onKeyDown={(e) => e.key === 'Enter' && handleStart()}
          />
        </div>

        {/* Primary action — animated pulse */}
        <motion.button
          whileHover={{ scale: 1.04, y: -2 }}
          whileTap={{ scale: 0.97 }}
          onMouseEnter={() => sfx.buttonHover()}
          onClick={handleStart}
          data-testid="btn-start-game"
          className="tavern-btn primary"
        >
          <span className="tavern-btn-glyph">⚔</span>
          <span className="tavern-btn-text">Yeni Savaş Başlat</span>
          <span className="tavern-btn-glyph">⚔</span>
        </motion.button>

        {/* Secondary actions */}
        <div className="tavern-secondary-row">
          <motion.button
            whileHover={{ scale: 1.04 }} whileTap={{ scale: 0.97 }}
            onMouseEnter={() => sfx.buttonHover()}
            data-testid="btn-rules"
            onClick={() => { sfx.buttonClick(); navigate('/rules'); }}
            className="tavern-btn secondary"
          >
            <span className="tavern-btn-text">Kurallar</span>
          </motion.button>
          <motion.button
            whileHover={{ scale: 1.04 }} whileTap={{ scale: 0.97 }}
            onMouseEnter={() => sfx.buttonHover()}
            data-testid="btn-leaderboard"
            onClick={() => { sfx.buttonClick(); navigate('/leaderboard'); }}
            className="tavern-btn secondary"
          >
            <span className="tavern-btn-text">Liderlik</span>
          </motion.button>
          <motion.button
            whileHover={{ scale: 1.04 }} whileTap={{ scale: 0.97 }}
            onMouseEnter={() => sfx.buttonHover()}
            data-testid="btn-settings-menu"
            onClick={() => { sfx.buttonClick(); setShowSettings(true); }}
            className="tavern-btn secondary"
          >
            <span className="tavern-btn-text">Ayarlar</span>
          </motion.button>
        </div>

        <div className="tavern-footer">1 Oyuncu · 3 Bot · Normal Zorluk</div>
      </motion.div>

      <SettingsPanel open={showSettings} onClose={() => setShowSettings(false)} />
    </div>
  );
}
