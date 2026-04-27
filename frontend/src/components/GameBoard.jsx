import React, { useState, useEffect, useCallback, useRef } from 'react';
import { useNavigate } from 'react-router-dom';
import { toast } from 'sonner';
import { motion, AnimatePresence } from 'framer-motion';
import CardView from './CardView';
import FrontlineView from './FrontlineView';
import OpponentArea from './OpponentArea';
import CenterArea from './CenterArea';
import ActionPanel from './ActionPanel';
import GameLog from './GameLog';
import EndGameScreen from './EndGameScreen';
import SuperAttackModal from './SuperAttackModal';
import SettingsPanel from './SettingsPanel';
import AttackNotification, { commanderLabel } from './AttackNotification';
import { newGame, makeMove, botTurn, saveStats } from '../api';
import { sfx, startMusic, fadeMusicTo } from '../audio';

const BOT_DELAY_MS = 1800; // 1.8 sn düşünme süresi
const NOTIF_DURATION_MS = 2800; // bekleme süresi (giriş+çıkış animasyonu hariç)

export default function GameBoard() {
  const navigate = useNavigate();
  const [state, setState] = useState(null);
  const [legalActions, setLegalActions] = useState([]);
  const [loading, setLoading] = useState(false);
  const [selectedCardId, setSelectedCardId] = useState(null);
  const [attackSourceId, setAttackSourceId] = useState(null);
  const [error, setError] = useState('');
  const [thinkingBotId, setThinkingBotId] = useState(null);
  const [showSettings, setShowSettings] = useState(false);
  const [attackNotifs, setAttackNotifs] = useState([]);
  const notifIdRef = useRef(0);
  const statsSavedRef = useRef(false);
  const botRunningRef = useRef(false);

  const playerName = localStorage.getItem('trompet_name') || 'Oyuncu';

  // Initial game start
  useEffect(() => {
    (async () => {
      setLoading(true);
      try {
        startMusic();
        const data = await newGame(playerName);
        setState(data.state);
        setLegalActions(data.legal_actions || []);
        sfx.turnChange();
      } catch (e) {
        setError('Oyun başlatılamadı: ' + (e.message || e));
      } finally {
        setLoading(false);
      }
    })();
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  // Save stats once when game ends
  useEffect(() => {
    if (!state || !state.is_over || statsSavedRef.current) return;
    statsSavedRef.current = true;
    if (state.winner_id === 0) sfx.win(); else sfx.lose();
    fadeMusicTo(0.15, 800);
    saveStats({
      winner_id: state.winner_id,
      winner_is_human: state.winner_id === 0,
      win_reason: state.win_reason,
      turns: state.turn_count,
      final_scores: Object.fromEntries(Object.entries(state.final_scores || {}).map(([k, v]) => [String(k), v])),
      seed: state.seed,
      player_name: playerName,
    }).catch(() => { });
  }, [state, playerName]);

  // Play sounds for events from server
  const playEventSounds = useCallback((events) => {
    if (!events) return;
    let delay = 0;
    events.forEach((ev) => {
      const myDelay = delay;
      switch (ev.event) {
        case 'draw':
          setTimeout(() => sfx.cardDraw(), myDelay);
          delay += 220;
          break;
        case 'place_commander':
          setTimeout(() => sfx.cardFlip(), myDelay);
          delay += 250;
          break;
        case 'place_army':
          setTimeout(() => sfx.cardPlace(), myDelay);
          delay += 220;
          break;
        case 'banish':
          setTimeout(() => sfx.banish(), myDelay);
          delay += 220;
          break;
        case 'weak_attack':
          setTimeout(() => sfx.attack(), myDelay);
          delay += 320;
          break;
        case 'super_attack':
          setTimeout(() => sfx.superAttack(), myDelay);
          delay += 480;
          break;
        case 'super_attack_pending':
          setTimeout(() => sfx.superAttack(), myDelay);
          delay += 240;
          break;
        default:
          break;
      }
    });
  }, []);

  // Push an attack notification onto the queue and schedule its removal
  const pushAttackNotif = useCallback((data) => {
    const id = ++notifIdRef.current;
    setAttackNotifs((prev) => [...prev, { ...data, id }]);
    setTimeout(() => {
      setAttackNotifs((prev) => prev.filter((n) => n.id !== id));
    }, NOTIF_DURATION_MS); // 2.8s display (animations overlap with the next item)
  }, []);

  // Build attack notifications from server events using the state captured BEFORE the move,
  // so that defender's commander/frontline are still resolvable for naming.
  const showAttackNotifsFromEvents = useCallback((events, prevState) => {
    if (!events || !prevState) return;
    let stagger = 0;
    events.forEach((ev) => {
      if (ev.event !== 'weak_attack' && ev.event !== 'super_attack') return;
      const attacker = prevState.players[ev.attacker_id];
      const defender = prevState.players[ev.defender_id];
      // Resolve commander ranks: prefer log fields, fall back to looking up frontlines in prevState
      let aRank = ev.attacker_commander_rank;
      let dRank = ev.defender_commander_rank;
      if (!aRank) {
        const af = (attacker?.frontlines || []).find((f) => f.id === ev.attacker_front);
        aRank = af?.commander?.rank;
      }
      if (!dRank) {
        const df = (defender?.frontlines || []).find((f) => f.id === ev.defender_front);
        dRank = df?.commander?.rank;
      }
      // Card-change perspective: from the human player's point of view
      // - human attacks a bot       => kazanıldı (win=true)
      // - bot attacks the human     => kaybedildi (win=false)
      // - bot vs. bot               => kazanıldı (win=true), reflects attacker's gain
      const isWin = ev.defender_id !== 0;
      const data = {
        kind: ev.event === 'super_attack' ? 'super' : 'weak',
        attacker: attacker?.name || 'Saldırgan',
        attackerCommander: commanderLabel(aRank),
        target: defender?.name || 'Hedef',
        targetCommander: commanderLabel(dRank),
        cardsChanged: ev.lost_count || 0,
        isWin,
      };
      setTimeout(() => pushAttackNotif(data), stagger);
      stagger += 350; // queue: stagger consecutive attacks
    });
  }, [pushAttackNotif]);

  // Run bot turns sequentially with 2.4s delay each (player visibility)
  // Each bot waits 2.4s individually before its move. The IIFE loops through
  // all consecutive bot turns without being cancelled by intermediate state
  // updates (which would otherwise skip the delay for bots after the first).
  const stateRef = useRef(state);
  useEffect(() => { stateRef.current = state; }, [state]);
  const unmountedRef = useRef(false);
  useEffect(() => {
    unmountedRef.current = false;
    return () => { unmountedRef.current = true; };
  }, []);

  useEffect(() => {
    if (!state || state.is_over) return;
    if (botRunningRef.current) return;
    const humanPending = state.pending_super_attack && state.pending_super_attack.player_id === 0;
    const isHumanTurn = state.current_player_idx === 0 && !state.pending_super_attack;
    if (humanPending) return;
    if (isHumanTurn) return;

    botRunningRef.current = true;
    (async () => {
      let curState = stateRef.current;
      try {
        while (!unmountedRef.current && curState && !curState.is_over) {
          const humanTurn = curState.current_player_idx === 0 && !curState.pending_super_attack;
          const humanSP = curState.pending_super_attack && curState.pending_super_attack.player_id === 0;
          if (humanTurn || humanSP) break;

          const actorId = curState.pending_super_attack
            ? curState.pending_super_attack.player_id
            : curState.current_player_idx;
          setThinkingBotId(actorId);
          sfx.botThink();

          // 2.4 sn bekle — HER BOT için ayrı ayrı
          await new Promise(r => setTimeout(r, BOT_DELAY_MS));
          if (unmountedRef.current) break;

          try {
            const prev = curState;
            const data = await botTurn(curState);
            if (unmountedRef.current) break;
            curState = data.state;
            stateRef.current = curState;
            setState(curState);
            setLegalActions(data.legal_actions || []);
            playEventSounds(data.events_this_run || []);
            showAttackNotifsFromEvents(data.events_this_run || [], prev);
          } catch (e) {
            setError('Bot hatası: ' + (e.message || e));
            break;
          }
        }
      } finally {
        if (!unmountedRef.current) setThinkingBotId(null);
        botRunningRef.current = false;
        if (!unmountedRef.current && curState && !curState.is_over &&
            curState.current_player_idx === 0 && !curState.pending_super_attack) {
          sfx.turnChange();
        }
      }
    })();
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [state]);

  const sendMove = useCallback(async (action) => {
    if (!state) return;
    try {
      setLoading(true);
      const prevState = state;
      const data = await makeMove(state, action);
      if (!data.success) {
        sfx.illegal();
        toast.error(data.reason || 'Geçersiz hamle');
        setLoading(false);
        return;
      }
      // Play SFX based on action
      switch (action.type) {
        case 'draw_left':
        case 'draw_right':
        case 'draw_exile':
          sfx.cardDraw(); break;
        case 'place_commander': sfx.cardFlip(); break;
        case 'place_army': sfx.cardPlace(); break;
        case 'banish': sfx.banish(); break;
        case 'weak_attack': sfx.attack(); break;
        case 'super_attack_target': sfx.superAttack(); break;
        default: break;
      }
      // Show attack notification for human-initiated attacks
      if (action.type === 'weak_attack') {
        const attacker = prevState.players[0];
        const defender = prevState.players[action.target_player_id];
        const aFront = (attacker?.frontlines || []).find(f => f.id === action.source_frontline_id);
        const dFront = (defender?.frontlines || []).find(f => f.id === action.target_frontline_id);
        const armyLen = dFront?.army?.length || 0;
        // Weak attack: defender loses ALL army (commander stays). If no army, loses commander instead.
        const lostCount = armyLen > 0 ? armyLen : 1;
        pushAttackNotif({
          kind: 'weak',
          attacker: attacker?.name || 'Saldırgan',
          attackerCommander: commanderLabel(aFront?.commander?.rank),
          target: defender?.name || 'Hedef',
          targetCommander: commanderLabel(dFront?.commander?.rank),
          cardsChanged: lostCount,
          isWin: action.target_player_id !== 0, // human is attacker → kazanıldı
        });
      } else if (action.type === 'super_attack_target') {
        const attacker = prevState.players[0];
        const defender = prevState.players[action.target_player_id];
        const sourceFid = prevState.pending_super_attack?.source_frontline_id;
        const aFront = sourceFid ? (attacker?.frontlines || []).find(f => f.id === sourceFid) : null;
        const dFront = (defender?.frontlines || []).find(f => f.id === action.target_frontline_id);
        const lostCount = (dFront?.army?.length || 0) + (dFront?.commander ? 1 : 0);
        pushAttackNotif({
          kind: 'super',
          attacker: attacker?.name || 'Saldırgan',
          attackerCommander: commanderLabel(aFront?.commander?.rank),
          target: defender?.name || 'Hedef',
          targetCommander: commanderLabel(dFront?.commander?.rank),
          cardsChanged: lostCount,
          isWin: action.target_player_id !== 0,
        });
      }
      setState(data.state);
      setLegalActions(data.legal_actions || []);
      setSelectedCardId(null);
      setAttackSourceId(null);
    } catch (e) {
      toast.error('Hata: ' + (e.message || e));
    } finally {
      setLoading(false);
    }
  }, [state, pushAttackNotif]);

  if (error) {
    return <div className="flex items-center justify-center min-h-screen text-red-300">{error}</div>;
  }
  if (!state) {
    return <div className="flex items-center justify-center min-h-screen text-[var(--text-muted)]">Cephe hazırlanıyor…</div>;
  }

  const human = state.players[0];
  const opponents = state.players.slice(1);
  const isHumanTurn = state.current_player_idx === 0 && !state.pending_super_attack;
  const humanSuperPending = state.pending_super_attack && state.pending_super_attack.player_id === 0;

  const playableCardIds = new Set(
    (legalActions || []).filter(a => a.card_id).map(a => a.card_id)
  );

  const actionsForSelected = (legalActions || []).filter(a => a.card_id === selectedCardId);
  const placeArmyTargets = new Set(
    actionsForSelected.filter(a => a.type === 'place_army').map(a => a.target_frontline_id)
  );

  const attackActions = (legalActions || []).filter(a => a.type === 'weak_attack');
  const attackableSourceIds = new Set(attackActions.map(a => a.source_frontline_id));
  const attackTargetsForSource = new Set(
    attackActions.filter(a => a.source_frontline_id === attackSourceId)
      .map(a => `${a.target_player_id}:${a.target_frontline_id}`)
  );

  const handleCardClick = (card) => {
    if (!isHumanTurn || humanSuperPending) return;
    if (!playableCardIds.has(card.id)) {
      sfx.illegal();
      toast.message('Bu kart şu an oynanamıyor.');
      return;
    }
    sfx.buttonClick();
    setAttackSourceId(null);
    setSelectedCardId(prev => prev === card.id ? null : card.id);
    const acts = (legalActions || []).filter(a => a.card_id === card.id);
    if (acts.length === 1 && acts[0].type === 'place_commander') {
      sendMove(acts[0]);
    }
  };

  const handleFrontlineSlotClick = (player, frontline) => {
    if (!isHumanTurn) return;
    if (selectedCardId && player.id === 0) {
      if (placeArmyTargets.has(frontline.id)) {
        sendMove({
          type: 'place_army', player_id: 0,
          card_id: selectedCardId, target_frontline_id: frontline.id,
        });
      } else {
        sfx.illegal();
        toast.message('Bu cepheye eklenemez.');
      }
      return;
    }
    if (player.id === 0 && !attackSourceId) {
      if (attackableSourceIds.has(frontline.id)) {
        sfx.buttonClick();
        setAttackSourceId(frontline.id);
        toast.info('Hedef seç: rakibin bir cephesine tıkla.');
      }
      return;
    }
    if (player.id !== 0 && attackSourceId) {
      const key = `${player.id}:${frontline.id}`;
      if (attackTargetsForSource.has(key)) {
        sendMove({
          type: 'weak_attack', player_id: 0,
          source_frontline_id: attackSourceId,
          target_player_id: player.id, target_frontline_id: frontline.id,
        });
      } else {
        sfx.illegal();
        toast.error('Bu cephe saldırılamaz.');
      }
      return;
    }
    if (player.id === 0 && attackSourceId === frontline.id) setAttackSourceId(null);
  };

  const handleBanish = (frontlineId) => {
    if (!isHumanTurn) return;
    sendMove({ type: 'banish', player_id: 0, source_frontline_id: frontlineId });
  };

  const handleDraw = (pile) => {
    if (!isHumanTurn) return;
    sendMove({ type: pile, player_id: 0 });
  };

  const handleSuperTarget = (target_player_id, target_frontline_id) => {
    sendMove({
      type: 'super_attack_target', player_id: 0,
      target_player_id, target_frontline_id,
    });
  };

  const handleNewGame = async () => {
    statsSavedRef.current = false;
    setLoading(true);
    try {
      sfx.buttonClick();
      fadeMusicTo(0.5, 600);
      const data = await newGame(playerName);
      setState(data.state);
      setLegalActions(data.legal_actions || []);
      setSelectedCardId(null);
      setAttackSourceId(null);
      sfx.turnChange();
    } finally { setLoading(false); }
  };

  const turnPlayer = state.players[state.current_player_idx];
  const inputBlocked = !isHumanTurn || loading;

  return (
    <div className="battlefield-bg min-h-screen text-[var(--text)]">
      <div className="board-main">
        {/* Top header */}
        <div className="flex items-center justify-between gap-4 px-2" data-testid="board-header">
          <div className="flex items-center gap-3">
            <button onClick={() => { sfx.buttonClick(); navigate('/'); }} className="btn-ghost" data-testid="btn-back-menu">← Menü</button>
            <div className="font-display text-xl tracking-wide text-[var(--brass)]">TROMPET</div>
            <div className="text-xs font-mono uppercase tracking-widest text-[var(--text-faint)]">Tur {state.turn_count}</div>
          </div>
          <div className="turn-indicator" data-testid="turn-indicator">
            <span className="dot" />
            <span>Sıra: <strong>{turnPlayer.name}</strong></span>
            {thinkingBotId !== null && <span className="text-xs font-mono text-[var(--text-faint)] ml-2">düşünüyor…</span>}
          </div>
          <div className="flex gap-2">
            <button onClick={() => { sfx.buttonClick(); setShowSettings(true); }} className="btn-ghost" data-testid="btn-settings" title="Ses ayarları">⚙</button>
            <button onClick={handleNewGame} className="btn-ghost" data-testid="btn-new-game">Yeniden Başla</button>
          </div>
        </div>

        {/* Opponents row */}
        <div className="opponents-row" data-testid="opponents-row">
          {opponents.map(opp => (
            <OpponentArea
              key={opp.id}
              player={opp}
              isCurrentTurn={opp.id === state.current_player_idx}
              isThinking={thinkingBotId === opp.id}
              onFrontlineClick={(f) => handleFrontlineSlotClick(opp, f)}
              attackTargetIds={attackSourceId ? new Set(
                attackActions.filter(a => a.source_frontline_id === attackSourceId && a.target_player_id === opp.id)
                  .map(a => a.target_frontline_id)
              ) : null}
            />
          ))}
        </div>

        <div className="board-grid">
          <div className="hidden lg:block">
            <GameLog log={state.log} players={state.players} />
          </div>

          <div className="flex flex-col items-stretch gap-4">
            <CenterArea
              state={state}
              isHumanTurn={isHumanTurn}
              onDraw={handleDraw}
              legalActions={legalActions}
            />
            <div className="grid grid-cols-3 gap-3" data-testid="player-frontlines">
              {[0, 1, 2].map(slotIdx => {
                const f = human.frontlines[slotIdx];
                if (!f) {
                  return (
                    <motion.div
                      key={slotIdx}
                      initial={{ opacity: 0, y: 8 }}
                      animate={{ opacity: 1, y: 0 }}
                      className="frontline-slot empty flex items-center justify-center text-[var(--text-faint)] text-xs uppercase tracking-widest font-mono"
                    >
                      Boş Cephe
                    </motion.div>
                  );
                }
                const isAttackSource = attackSourceId === f.id;
                const isAttackable = attackableSourceIds.has(f.id);
                const isSuperReady = f.can_super;
                const isPlaceTarget = selectedCardId && placeArmyTargets.has(f.id);
                return (
                  <FrontlineView
                    key={f.id}
                    frontline={f}
                    owner={human}
                    isOwn
                    isAttackSource={isAttackSource}
                    isPlaceTarget={isPlaceTarget}
                    isSuperReady={isSuperReady}
                    canBanish={isHumanTurn && f.army.length > 0}
                    canBeAttackSource={isHumanTurn && isAttackable && !attackSourceId && !selectedCardId}
                    onClick={() => handleFrontlineSlotClick(human, f)}
                    onBanish={() => handleBanish(f.id)}
                  />
                );
              })}
            </div>
          </div>

          <div className="flex flex-col gap-3">
            <ActionPanel
              state={state}
              legalActions={legalActions}
              isHumanTurn={isHumanTurn}
              selectedCardId={selectedCardId}
              attackSourceId={attackSourceId}
              onCancel={() => { sfx.buttonClick(); setSelectedCardId(null); setAttackSourceId(null); }}
              onPlaceCommander={(cardId) => sendMove({ type: 'place_commander', player_id: 0, card_id: cardId })}
            />
            <div className="lg:hidden">
              <GameLog log={state.log} players={state.players} compact testIdSuffix="mobile" />
            </div>
          </div>
        </div>

        {/* Player hand with framer-motion */}
        <div className="mt-1" data-testid="player-hand-area">
          <div className="flex items-center justify-between px-3 mb-1">
            <div className="text-xs uppercase tracking-widest font-mono text-[var(--text-muted)]">
              {human.name} · {human.hand.length} Kart
            </div>
            <div className="text-xs font-mono text-[var(--text-faint)]">
              {selectedCardId ? '→ Bir cephe slotu seç (ordu/komutan)' : isHumanTurn ? 'Bir kart seç veya destelerden çek' : 'Bot oynuyor…'}
            </div>
          </div>
          <div className="hand-fan" data-testid="player-hand">
            <AnimatePresence initial={false}>
              {(() => {
                // Basit yatay dizilim — kart sayısına göre dinamik spacing
                const n = human.hand.length;
                let marginRight; // arka arkaya yerleştirilen kartlar arası boşluk
                if (n <= 7)        marginRight = 14;   // geniş
                else if (n <= 12)  marginRight = 8;    // orta
                else if (n <= 16)  marginRight = -28;  // hafif overlap (~60px effective)
                else               marginRight = -44;  // sıkışık overlap
                return human.hand.map((card, idx) => (
                  <motion.div
                    key={card.id}
                    layout
                    className="hand-card-wrap"
                    initial={{ opacity: 0, y: 80, rotate: -6, scale: 0.6 }}
                    animate={{ opacity: 1, y: 0, rotate: 0, scale: 1 }}
                    exit={{ opacity: 0, y: -80, scale: 0.7, transition: { duration: 0.35 } }}
                    transition={{ type: 'spring', stiffness: 280, damping: 24, mass: 0.6 }}
                    whileHover={isHumanTurn && playableCardIds.has(card.id) ? { y: -22, scale: 1.08 } : {}}
                    style={{ marginRight: idx === n - 1 ? 0 : marginRight, zIndex: idx }}
                    onHoverStart={() => isHumanTurn && playableCardIds.has(card.id) && sfx.cardHover()}
                  >
                    <CardView
                      card={card}
                      size="md"
                      selectable={isHumanTurn && playableCardIds.has(card.id)}
                      selected={selectedCardId === card.id}
                      disabled={isHumanTurn && !playableCardIds.has(card.id)}
                      onClick={() => handleCardClick(card)}
                      dataTestId={`hand-card-${card.id}`}
                    />
                  </motion.div>
                ));
              })()}
            </AnimatePresence>
            {human.hand.length === 0 && (
              <div className="text-[var(--text-faint)] text-sm">El boş — koşula göre zafer mi?</div>
            )}
          </div>
        </div>
      </div>

      {/* Input blocker overlay during bot turns */}
      <AnimatePresence>
        {inputBlocked && !state.is_over && !humanSuperPending && (
          <motion.div
            initial={{ opacity: 0 }} animate={{ opacity: 1 }} exit={{ opacity: 0 }}
            transition={{ duration: 0.2 }}
            className="fixed inset-0 pointer-events-auto z-40"
            style={{ background: 'transparent' }}
            data-testid="input-blocker"
          />
        )}
      </AnimatePresence>

      {humanSuperPending && (
        <SuperAttackModal state={state} onPick={handleSuperTarget} />
      )}

      {state.is_over && (
        <EndGameScreen state={state} onPlayAgain={handleNewGame} onMenu={() => { sfx.buttonClick(); navigate('/'); }} playerName={playerName} />
      )}

      {/* Center-screen attack notifications */}
      <AttackNotification items={attackNotifs} />

      <SettingsPanel open={showSettings} onClose={() => setShowSettings(false)} />

      {loading && (
        <motion.div
          initial={{ opacity: 0, y: 10 }} animate={{ opacity: 1, y: 0 }}
          className="fixed bottom-4 right-4 notice text-xs"
        >
          Bekleyin…
        </motion.div>
      )}
    </div>
  );
}
