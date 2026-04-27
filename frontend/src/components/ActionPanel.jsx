import React from 'react';

export default function ActionPanel({ state, legalActions, isHumanTurn, selectedCardId, attackSourceId, onCancel, onPlaceCommander }) {
  // Find the selected card object
  const human = state.players[0];
  const selectedCard = selectedCardId ? human.hand.find(c => c.id === selectedCardId) : null;

  const acts = (legalActions || []).filter(a => a.card_id === selectedCardId);
  const placeCmd = acts.find(a => a.type === 'place_commander');
  const armyTargetCount = acts.filter(a => a.type === 'place_army').length;

  return (
    <div className="panel-brass p-4" data-testid="action-panel">
      <div className="text-xs font-mono uppercase tracking-widest text-[var(--text-muted)] mb-2">Komuta Paneli</div>

      {!isHumanTurn && !state.pending_super_attack && (
        <div className="text-sm text-[var(--text-faint)]">
          Botlar hamlesini düşünüyor…
        </div>
      )}

      {isHumanTurn && !selectedCardId && !attackSourceId && (
        <div className="text-sm text-[var(--text-muted)] space-y-2">
          <div>Sıra sende, Komutan.</div>
          <ul className="list-disc pl-5 text-xs space-y-1">
            <li>Bir kart seç → cephe aç / orduyu hizala</li>
            <li>Destelerden çek (sol / sağ / sürgün)</li>
            <li>Kendi cephene tıkla → zayıf saldırı</li>
            <li>Cephe altındaki <em>Sürgün</em> ile son kartı çıkar</li>
          </ul>
          <div className="text-[11px] text-[var(--text-faint)]">Birlik 21'e ulaşırsa <strong className="text-yellow-300">Süper Saldırı</strong> zorunlu olur.</div>
        </div>
      )}

      {selectedCardId && selectedCard && (
        <div className="space-y-3">
          <div className="text-sm">
            Seçili: <strong className={selectedCard.faction === 'red' ? 'text-red-300' : 'text-gray-300'}>
              {selectedCard.suit === 'joker' ? 'Joker' : selectedCard.rank} {selectedCard.faction === 'red' ? 'Kırmızı' : 'Siyah'}
            </strong>
          </div>
          <div className="text-xs text-[var(--text-muted)] space-y-1">
            {placeCmd && <div>• Yeni cephe açabilirsin (komutan).</div>}
            {armyTargetCount > 0 && <div>• {armyTargetCount} cepheye ordu olarak yerleştirilebilir. <strong className="text-[var(--brass)]">Cephe slotuna tıkla</strong>.</div>}
            {!placeCmd && armyTargetCount === 0 && <div>Bu kart şu an oynanamıyor.</div>}
          </div>
          <div className="flex gap-2">
            {placeCmd && (
              <button data-testid="btn-place-commander" onClick={() => onPlaceCommander(selectedCardId)} className="btn-brass text-sm">
                Cephe Aç
              </button>
            )}
            <button onClick={onCancel} className="btn-ghost text-sm" data-testid="btn-cancel-selection">İptal</button>
          </div>
        </div>
      )}

      {attackSourceId && (
        <div className="space-y-2">
          <div className="text-sm text-yellow-300">Saldırı modu</div>
          <div className="text-xs text-[var(--text-muted)]">Hedef cepheye tıkla. Zayıf saldırı zinciri: A→J→K→Q→A.</div>
          <button onClick={onCancel} className="btn-ghost text-sm" data-testid="btn-cancel-attack">İptal</button>
        </div>
      )}
    </div>
  );
}
