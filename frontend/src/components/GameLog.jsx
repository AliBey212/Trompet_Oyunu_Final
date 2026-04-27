import React, { useEffect, useRef } from 'react';

function formatLog(entry, players) {
  const pName = (id) => (id !== undefined && id !== null && players[id]) ? players[id].name : `#${id}`;
  const card = (c) => c ? (c.suit === 'joker' ? 'Joker' : c.rank) : '';
  switch (entry.event) {
    case 'game_start':
      return <span><strong>Oyun başladı.</strong> 4 komutan sahaya çıktı.</span>;
    case 'draw':
      return <span><strong>{pName(entry.player_id)}</strong> {entry.pile === 'left_deck' ? 'sol' : entry.pile === 'right_deck' ? 'sağ' : 'sürgün'} desteden kart çekti.</span>;
    case 'place_commander':
      return <span><strong>{pName(entry.player_id)}</strong> yeni cephe açtı ({card(entry.card)} {entry.card?.faction === 'red' ? 'Kız' : 'Sh'}).</span>;
    case 'place_army':
      return <span><strong>{pName(entry.player_id)}</strong> orduya {card(entry.card)} ekledi (toplam {entry.total}).</span>;
    case 'banish':
      return <span><strong>{pName(entry.player_id)}</strong> {card(entry.card)} kartını sürgüne gönderdi.</span>;
    case 'weak_attack':
      return <span className="evt-attack"><strong>{pName(entry.attacker_id)} → {pName(entry.defender_id)}</strong> zayıf saldırı! Cephe yok edildi ({entry.lost_count} kart).</span>;
    case 'super_attack':
      return <span className="evt-super_attack"><strong>{pName(entry.attacker_id)} → {pName(entry.defender_id)}</strong> SÜPER SALDIRI! Tam yok ettim.</span>;
    case 'super_attack_pending':
      return <span className="evt-super_attack"><strong>{pName(entry.player_id)}</strong> 21 birlik kurdu — hedef seçiyor.</span>;
    case 'defender_redraw':
      return <span><em>{pName(entry.player_id)} {entry.count} kart çekti.</em></span>;
    case 'game_over':
      return <span><strong>Oyun bitti.</strong> Kazanan: {pName(entry.winner_id)} · {entry.reason === 'empty_hand' ? 'el boş' : 'trompet çekildi'}</span>;
    default:
      return <span>{entry.event}</span>;
  }
}

export default function GameLog({ log, players, compact = false, testIdSuffix = '' }) {
  const scrollRef = useRef(null);
  useEffect(() => {
    if (scrollRef.current) scrollRef.current.scrollTop = scrollRef.current.scrollHeight;
  }, [log]);
  return (
    <div className={`panel-brass p-3 ${compact ? 'battle-log-fixed-compact' : 'battle-log-fixed'} flex flex-col`} data-testid={`game-log${testIdSuffix ? '-' + testIdSuffix : ''}`}>
      <div className="text-xs font-mono uppercase tracking-widest text-[var(--text-muted)] mb-2 flex-shrink-0">Savaş Günlüğü</div>
      <div ref={scrollRef} className="log-scroll flex-1 pr-1">
        {log && log.length > 0 ? log.slice(-60).map((entry, i) => (
          <div key={i} className={`log-entry evt-${entry.event}`}>{formatLog(entry, players)}</div>
        )) : (
          <div className="text-[var(--text-faint)] text-xs">Henüz hareket yok.</div>
        )}
      </div>
    </div>
  );
}
