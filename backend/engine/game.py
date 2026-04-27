"""Game logic for Trompet: rules, action validation, state mutation, end conditions."""
from __future__ import annotations

import random
import uuid
from typing import List, Optional, Dict, Any, Tuple

from .models import (
    Card, Frontline, Player, GameState, Action, ActionType, MoveResult,
    Faction, Suit, Rank, build_full_deck, WEAK_ATTACK_CHAIN,
)


MAX_FRONTLINES = 3
HAND_SIZE = 10
MAX_FRONTLINE_TOTAL = 21


def new_game(seed: Optional[int] = None, player_names: Optional[List[str]] = None,
             human_idx: int = 0) -> GameState:
    """Initialize a new 4-player game."""
    rng = random.Random(seed)
    cards, trompet = build_full_deck()
    rng.shuffle(cards)

    if player_names is None:
        player_names = ["Sen", "Bot Komutan", "Bot Stratejist", "Bot Mareşal"]
    assert len(player_names) == 4

    players = []
    for i, name in enumerate(player_names):
        is_bot = (i != human_idx)
        p = Player(id=i, name=name, hand=[], frontlines=[], is_bot=is_bot)
        players.append(p)

    # Deal 10 cards to each
    idx = 0
    for _ in range(HAND_SIZE):
        for p in players:
            p.hand.append(cards[idx]); idx += 1
    # Remaining 14 -> 7 left + 7 right
    remaining = cards[idx:]
    assert len(remaining) == 14
    left_deck = remaining[:7]
    right_deck = remaining[7:]

    state = GameState(
        players=players,
        left_deck=left_deck,
        right_deck=right_deck,
        exile_pile=[],
        trompet_card=trompet,
        current_player_idx=0,
        seed=seed,
    )
    state.log.append({"event": "game_start", "message": "Oyun başladı. 4 komutan sahaya çıktı."})
    return state


# ----------------------------------------------------------------
# Helpers
# ----------------------------------------------------------------

def _find_card_in_hand(player: Player, card_id: str) -> Optional[Card]:
    for c in player.hand:
        if c.id == card_id:
            return c
    return None


def _find_frontline(player: Player, fid: str) -> Optional[Frontline]:
    for f in player.frontlines:
        if f.id == fid:
            return f
    return None


def _find_player(state: GameState, pid: int) -> Optional[Player]:
    for p in state.players:
        if p.id == pid:
            return p
    return None


def _log(state: GameState, event: str, **kwargs):
    entry = {"event": event, "turn": state.turn_count, **kwargs}
    state.log.append(entry)


# ----------------------------------------------------------------
# Validation
# ----------------------------------------------------------------

def can_add_army_to_frontline(front: Frontline, army_card: Card) -> Tuple[bool, str]:
    """Return (ok, reason)."""
    if front.commander is None:
        return False, "Cephede komutan yok."
    if not army_card.can_be_army():
        return False, "Bu kart ordu olarak kullanılamaz."
    # Color match: same faction as commander
    if army_card.faction != front.commander.faction:
        return False, "Renk uyuşmuyor (komutanla aynı renk olmalı)."
    # If joker army being added
    if army_card.is_joker:
        # Joker army must have at least one same-color non-joker army card already? No.
        # Per rules: joker-as-army only when commander is same-color. Already checked.
        # Compute simulated total with joker_min after insertion at end.
        new_army = front.army + [army_card]
        # joker takes min value at end => 2 (no card after)
        # Compute total with joker as min
        total_with_min = 0
        # Build temporary frontline-like to use joker_min logic
        for i, c in enumerate(new_army):
            if c.is_joker:
                # min = previous card value or 2
                prev = new_army[i - 1].army_value if i > 0 else 2
                total_with_min += prev
            else:
                total_with_min += c.army_value
        if total_with_min > MAX_FRONTLINE_TOTAL:
            return False, "Bu kart eklenirse toplam 21'i aşar."
        return True, ""
    # Regular army card
    # Must be >= last non-joker army value (ascending)
    if front.army:
        # Find last "effective" comparison value (last card's value or joker min/max)
        last = front.army[-1]
        if last.is_joker:
            # Last is joker; new card must satisfy joker_max >= ... actually for ascending,
            # we need new value >= the last placed card's effective lower bound.
            # Simplification: new value must be >= joker_min (so joker can fit), and >= last numeric if any.
            # Per rules, when card is added, joker range is recomputed.
            # Easier: simulate insertion and check joker range still valid + total<=21 with joker_min.
            pass
        else:
            if army_card.army_value < last.army_value:
                return False, "Ordu kartı en az son kartla eşit veya büyük olmalı."
    # Simulate insertion and verify total_for_add <=21
    new_army = front.army + [army_card]
    total_with_min = 0
    valid_joker_in_seq = True
    for i, c in enumerate(new_army):
        if c.is_joker:
            prev = new_army[i - 1].army_value if i > 0 and not new_army[i - 1].is_joker else 2
            nxt = new_army[i + 1].army_value if i < len(new_army) - 1 and not new_army[i + 1].is_joker else 10
            if prev > nxt:
                valid_joker_in_seq = False
                break
            total_with_min += prev
        else:
            total_with_min += c.army_value
    if not valid_joker_in_seq:
        return False, "Joker bu konumda geçerli bir değer alamaz."
    if total_with_min > MAX_FRONTLINE_TOTAL:
        return False, "Bu kart eklenirse toplam 21'i aşar."
    return True, ""


def can_weak_attack(attacker: Frontline, defender: Frontline) -> Tuple[bool, str]:
    if not attacker.has_army:
        return False, "Saldıran cephede ordu yok."
    if attacker.has_joker_commander:
        return False, "Joker komutan zayıf saldırı yapamaz."
    if defender.has_joker_commander:
        return False, "Joker komutana zayıf saldırı yapılamaz."
    # Chain: attacker rank can attack which defender rank
    expected_target = WEAK_ATTACK_CHAIN.get(attacker.commander.rank)
    if expected_target is None:
        return False, "Saldıran komutan zayıf saldırı yapamaz."
    if defender.commander.rank != expected_target:
        return False, f"{attacker.commander.rank} sadece {expected_target} komutanına zayıf saldırı yapabilir."
    # Strength comparison
    if attacker.total_value_for_combat() <= defender.total_value_for_combat():
        return False, "Saldıran cephe gücü, savunan cepheden büyük olmalı."
    return True, ""


# ----------------------------------------------------------------
# Action handlers
# ----------------------------------------------------------------

def _draw_from_pile(state: GameState, player: Player, pile_name: str) -> Tuple[bool, str]:
    pile = getattr(state, pile_name)
    if pile_name == "exile_pile":
        if not pile:
            return False, "Sürgün destesi boş."
        card = pile.pop()
    else:
        if not pile:
            return False, "Bu deste boş."
        card = pile.pop(0)  # top = first index
    player.hand.append(card)
    _log(state, "draw", player_id=player.id, pile=pile_name, card_id=card.id, card=card.to_dict())
    return True, ""


def _place_commander(state: GameState, player: Player, card_id: str) -> Tuple[bool, str]:
    card = _find_card_in_hand(player, card_id)
    if not card:
        return False, "Kart elde değil."
    if not card.can_be_commander():
        return False, "Bu kart komutan olarak kullanılamaz."
    if len(player.frontlines) >= MAX_FRONTLINES:
        return False, "Zaten 3 cephe açıldı."
    player.hand.remove(card)
    front = Frontline(id=str(uuid.uuid4()), commander=card, army=[])
    player.frontlines.append(front)
    _log(state, "place_commander", player_id=player.id, frontline_id=front.id, card=card.to_dict())
    return True, ""


def _place_army(state: GameState, player: Player, card_id: str, target_fid: str) -> Tuple[bool, str]:
    card = _find_card_in_hand(player, card_id)
    if not card:
        return False, "Kart elde değil."
    front = _find_frontline(player, target_fid)
    if not front:
        return False, "Hedef cephe bulunamadı."
    ok, reason = can_add_army_to_frontline(front, card)
    if not ok:
        return False, reason
    player.hand.remove(card)
    front.army.append(card)
    _log(state, "place_army", player_id=player.id, frontline_id=front.id, card=card.to_dict(),
         total=front.total_value_for_combat())
    return True, ""


def _banish(state: GameState, player: Player, source_fid: str) -> Tuple[bool, str]:
    front = _find_frontline(player, source_fid)
    if not front:
        return False, "Cephe bulunamadı."
    # Only the LAST (newest) army card may be banished. Commander cards CANNOT be banished.
    if not front.army:
        return False, "Komutan kartı sürgüne gönderilemez."
    card = front.army.pop()
    state.exile_pile.append(card)
    _log(state, "banish", player_id=player.id, frontline_id=source_fid, card=card.to_dict())
    return True, ""


def _resolve_weak_attack(state: GameState, attacker_pid: int, source_fid: str,
                        target_pid: int, target_fid: str) -> Tuple[bool, str]:
    attacker = _find_player(state, attacker_pid)
    defender = _find_player(state, target_pid)
    if not attacker or not defender:
        return False, "Oyuncu bulunamadı."
    if attacker.id == defender.id:
        return False, "Kendi cephene saldıramazsın."
    a_front = _find_frontline(attacker, source_fid)
    d_front = _find_frontline(defender, target_fid)
    if not a_front or not d_front:
        return False, "Cephe bulunamadı."
    ok, reason = can_weak_attack(a_front, d_front)
    if not ok:
        return False, reason
    # Capture indices and commander ranks BEFORE any removal
    attacker_front_idx = attacker.frontlines.index(a_front)
    defender_front_idx = defender.frontlines.index(d_front)
    attacker_commander_rank = a_front.commander.rank
    defender_commander_rank = d_front.commander.rank
    # Resolve weak attack (RULE 3):
    #   - Attacker loses ONLY the last (newest) army card -> REMOVED FROM GAME (NOT exile).
    #   - Defender loses ALL army cards -> REMOVED FROM GAME (commander stays, frontline survives).
    #   - If defender had no army cards, the commander itself is lost and the frontline is destroyed.
    #   - Lost cards LEAVE THE GAME entirely; they do NOT enter the exile pile.
    attacker_loss = a_front.army.pop()
    # NOTE: attacker_loss is intentionally NOT appended to exile_pile per official rules.
    defender_had_army = len(d_front.army) > 0
    if defender_had_army:
        lost_count = len(d_front.army)
        d_front.army = []  # army wiped, commander stays, frontline survives
        defender_destroyed = False
    else:
        lost_count = 1  # commander only
        defender.frontlines.remove(d_front)
        defender_destroyed = True
    _log(state, "weak_attack", attacker_id=attacker.id, defender_id=defender.id,
         attacker_front=source_fid, defender_front=target_fid, lost_count=lost_count,
         attacker_front_idx=attacker_front_idx, defender_front_idx=defender_front_idx,
         attacker_commander_rank=attacker_commander_rank,
         defender_commander_rank=defender_commander_rank,
         defender_destroyed=defender_destroyed,
         attacker_card_removed=attacker_loss.to_dict())
    # Defender immediately draws lost_count cards (player choice in real game; here auto-priority)
    _auto_draw_for_defender(state, defender, lost_count)
    return True, ""


def _auto_draw_for_defender(state: GameState, defender: Player, count: int):
    """Defender draws lost cards immediately. Priority: exile pile -> larger reserve pile -> other."""
    drawn = 0
    while drawn < count:
        if state.left_deck or state.right_deck or state.exile_pile:
            # prefer the largest pool
            if state.exile_pile:
                card = state.exile_pile.pop()
                defender.hand.append(card)
            elif len(state.left_deck) >= len(state.right_deck) and state.left_deck:
                card = state.left_deck.pop(0)
                defender.hand.append(card)
            elif state.right_deck:
                card = state.right_deck.pop(0)
                defender.hand.append(card)
            else:
                break
            drawn += 1
        else:
            break  # nothing to draw
    _log(state, "defender_redraw", player_id=defender.id, count=drawn)


# ----------------------------------------------------------------
# Super attack auto-trigger
# ----------------------------------------------------------------

def _check_super_attack_trigger(state: GameState, player: Player) -> Optional[Frontline]:
    """Return the first frontline with total==21 that hasn't 'triggered' yet."""
    for f in player.frontlines:
        if f.can_super_attack():
            return f
    return None


def execute_super_attack(state: GameState, attacker_pid: int, source_fid: str,
                          target_pid: int, target_fid: str) -> Tuple[bool, str]:
    """Resolve a super attack chosen by player/bot."""
    attacker = _find_player(state, attacker_pid)
    defender = _find_player(state, target_pid)
    if not attacker or not defender or attacker.id == defender.id:
        return False, "Geçersiz saldırı."
    a_front = _find_frontline(attacker, source_fid)
    d_front = _find_frontline(defender, target_fid)
    if not a_front or not d_front:
        return False, "Cephe bulunamadı."
    if not a_front.can_super_attack():
        return False, "Süper saldırı koşulu yok (21 birlik gerekli)."
    # Capture indices and commander ranks BEFORE any removal
    attacker_front_idx = attacker.frontlines.index(a_front)
    defender_front_idx = defender.frontlines.index(d_front)
    attacker_commander_rank = a_front.commander.rank
    defender_commander_rank = d_front.commander.rank
    # Joker commander defender: only super attacks allowed -> super is ok.
    # Resolve (RULE 4):
    #   - Defender's frontline destroyed entirely (commander + army REMOVED FROM GAME).
    #   - Attacker loses ALL army cards -> REMOVED FROM GAME (commander stays).
    #   - Lost cards LEAVE THE GAME; they DO NOT enter the exile pile.
    lost_count = len(d_front.army) + 1
    # Defender loses everything (frontline removed; cards leave the game)
    defender.frontlines.remove(d_front)
    # Attacker loses all army cards -> REMOVED FROM GAME (NOT to exile pile)
    a_front.army = []
    _log(state, "super_attack", attacker_id=attacker.id, defender_id=defender.id,
         attacker_front=source_fid, defender_front=target_fid, lost_count=lost_count,
         attacker_front_idx=attacker_front_idx, defender_front_idx=defender_front_idx,
         attacker_commander_rank=attacker_commander_rank,
         defender_commander_rank=defender_commander_rank)
    _auto_draw_for_defender(state, defender, lost_count)
    state.pending_super_attack = None
    return True, ""


def get_super_attack_targets(state: GameState, attacker_pid: int) -> List[Dict[str, Any]]:
    """Return all valid (target_player_id, target_frontline_id) options for the super attack.
    Super attack can target ANY enemy frontline (including joker commanders).
    """
    out = []
    for p in state.players:
        if p.id == attacker_pid:
            continue
        for f in p.frontlines:
            out.append({"target_player_id": p.id, "target_frontline_id": f.id,
                        "defender_total": f.total_value_for_combat(),
                        "defender_has_joker_commander": f.has_joker_commander})
    return out


# ----------------------------------------------------------------
# Main public API: apply_action + advance_turn
# ----------------------------------------------------------------

def _check_and_handle_super_attack(state: GameState, player: Player) -> Optional[MoveResult]:
    """After an action, check if a super attack must trigger.
    Returns MoveResult(success=True, events=...) with pending_super_attack set,
    or None if nothing pending.
    """
    sf = _check_super_attack_trigger(state, player)
    if sf is None:
        return None
    targets = get_super_attack_targets(state, player.id)
    if not targets:
        # No enemies -> nothing to do; just leave it
        return None
    state.pending_super_attack = {
        "player_id": player.id,
        "source_frontline_id": sf.id,
        "available_targets": targets,
    }
    _log(state, "super_attack_pending", player_id=player.id, source_frontline_id=sf.id, targets_count=len(targets))
    return MoveResult(success=True, reason="Süper saldırı zorunlu", events=[{"type": "super_attack_pending"}])


def _check_win_conditions(state: GameState):
    """Check empty-hand or trompet draw triggers."""
    # 1. Empty hand wins
    for p in state.players:
        if len(p.hand) == 0 and not state.is_over:
            state.is_over = True
            state.winner_id = p.id
            state.win_reason = "Elini boşalttı"
            state.final_scores = _compute_final_scores(state)
            _log(state, "game_over", winner_id=p.id, reason="empty_hand")
            return
    # 2. Trompet draw — only triggers when ALL hidden piles AND exile pile are empty,
    #    so the only card left to draw is the trompet itself.
    if (not state.left_deck and not state.right_deck and not state.exile_pile
            and not state.is_over):
        # Trigger trompet draw -> compare frontline totals
        scores = _compute_final_scores(state)
        winner_id = max(scores, key=scores.get)
        state.is_over = True
        state.winner_id = winner_id
        state.win_reason = "Trompet çekildi"
        state.final_scores = scores
        _log(state, "game_over", winner_id=winner_id, reason="trompet_drawn", scores=scores)


def _compute_final_scores(state: GameState) -> Dict[int, int]:
    scores = {}
    for p in state.players:
        s = 0
        for f in p.frontlines:
            s += f.total_value_for_combat()
            # Add commander value? Per rules, only army totals matter. But for empty-hand-only win,
            # we still want a tiebreaker. We'll keep army totals.
        scores[p.id] = s
    return scores


def apply_action(state: GameState, action: Action) -> MoveResult:
    """Apply a player action, advancing turn if applicable."""
    if state.is_over:
        return MoveResult(False, "Oyun bitti.")

    # If a super attack is pending, ONLY a super-attack-target action is accepted
    if state.pending_super_attack is not None:
        psa = state.pending_super_attack
        if action.player_id != psa["player_id"]:
            return MoveResult(False, "Önce süper saldırıyı tamamlamalısın.")
        if not action.target_frontline_id or action.target_player_id is None:
            return MoveResult(False, "Süper saldırı hedefi seç.")
        ok, reason = execute_super_attack(
            state,
            attacker_pid=psa["player_id"],
            source_fid=psa["source_frontline_id"],
            target_pid=action.target_player_id,
            target_fid=action.target_frontline_id,
        )
        if not ok:
            return MoveResult(False, reason)
        # After super attack, check for chained super attack? (unlikely after attacker army is wiped)
        chained = _check_and_handle_super_attack(state, _find_player(state, psa["player_id"]))
        _check_win_conditions(state)
        # Super attack does NOT cost a turn -> player still acts
        return MoveResult(True, "Süper saldırı tamamlandı.")

    player = state.current_player()
    if action.player_id != player.id:
        return MoveResult(False, f"Sıra {player.name}'de.")

    success = False
    reason = ""
    if action.type == ActionType.DRAW_LEFT.value:
        success, reason = _draw_from_pile(state, player, "left_deck")
    elif action.type == ActionType.DRAW_RIGHT.value:
        success, reason = _draw_from_pile(state, player, "right_deck")
    elif action.type == ActionType.DRAW_EXILE.value:
        success, reason = _draw_from_pile(state, player, "exile_pile")
    elif action.type == ActionType.PLACE_COMMANDER.value:
        if not action.card_id:
            return MoveResult(False, "Kart belirtilmedi.")
        success, reason = _place_commander(state, player, action.card_id)
    elif action.type == ActionType.PLACE_ARMY.value:
        if not action.card_id or not action.target_frontline_id:
            return MoveResult(False, "Kart veya hedef cephe belirtilmedi.")
        success, reason = _place_army(state, player, action.card_id, action.target_frontline_id)
    elif action.type == ActionType.BANISH.value:
        if not action.source_frontline_id:
            return MoveResult(False, "Cephe belirtilmedi.")
        success, reason = _banish(state, player, action.source_frontline_id)
    elif action.type == ActionType.WEAK_ATTACK.value:
        if not all([action.source_frontline_id, action.target_frontline_id, action.target_player_id is not None]):
            return MoveResult(False, "Saldırı parametreleri eksik.")
        success, reason = _resolve_weak_attack(
            state, player.id, action.source_frontline_id,
            action.target_player_id, action.target_frontline_id
        )
    else:
        return MoveResult(False, f"Bilinmeyen aksiyon: {action.type}")

    if not success:
        return MoveResult(False, reason)

    # Check super attack auto-trigger
    super_pending = _check_and_handle_super_attack(state, player)

    # Check end conditions
    _check_win_conditions(state)

    if state.is_over:
        return MoveResult(True, "Oyun bitti.")

    # If super attack pending, do NOT advance turn
    if state.pending_super_attack is not None:
        return MoveResult(True, "Süper saldırı kuruldu, hedef seç.")

    # Advance turn
    state.turn_count += 1
    state.current_player_idx = (state.current_player_idx + 1) % len(state.players)
    return MoveResult(True, "")


# ----------------------------------------------------------------
# Legal moves enumeration (used by AI + UI hints)
# ----------------------------------------------------------------

def enumerate_legal_actions(state: GameState, player_id: int) -> List[Action]:
    """All legal actions for the given player at this state (assuming it's their turn)."""
    actions: List[Action] = []
    player = _find_player(state, player_id)
    if player is None or state.is_over:
        return actions

    # If super attack pending, only target choices are 'legal' (caller handles separately).
    if state.pending_super_attack and state.pending_super_attack["player_id"] == player_id:
        psa = state.pending_super_attack
        for tgt in psa["available_targets"]:
            actions.append(Action(
                type="super_attack_target",
                player_id=player_id,
                source_frontline_id=psa["source_frontline_id"],
                target_frontline_id=tgt["target_frontline_id"],
                target_player_id=tgt["target_player_id"],
            ))
        return actions

    # Draws
    if state.left_deck:
        actions.append(Action(type=ActionType.DRAW_LEFT.value, player_id=player_id))
    if state.right_deck:
        actions.append(Action(type=ActionType.DRAW_RIGHT.value, player_id=player_id))
    if state.exile_pile:
        actions.append(Action(type=ActionType.DRAW_EXILE.value, player_id=player_id))

    # Place commander (any commander or joker)
    if len(player.frontlines) < MAX_FRONTLINES:
        for c in player.hand:
            if c.can_be_commander():
                actions.append(Action(type=ActionType.PLACE_COMMANDER.value,
                                      player_id=player_id, card_id=c.id))

    # Place army (test each army card vs each frontline)
    for c in player.hand:
        if c.can_be_army():
            for f in player.frontlines:
                ok, _ = can_add_army_to_frontline(f, c)
                if ok:
                    actions.append(Action(type=ActionType.PLACE_ARMY.value,
                                          player_id=player_id, card_id=c.id, target_frontline_id=f.id))

    # Banish (only frontlines with at least one army card — commander cannot be banished)
    for f in player.frontlines:
        if f.army:
            actions.append(Action(type=ActionType.BANISH.value,
                                  player_id=player_id, source_frontline_id=f.id))

    # Weak attacks
    for my_f in player.frontlines:
        if my_f.has_joker_commander or not my_f.has_army:
            continue
        for opp in state.players:
            if opp.id == player_id:
                continue
            for d_f in opp.frontlines:
                ok, _ = can_weak_attack(my_f, d_f)
                if ok:
                    actions.append(Action(
                        type=ActionType.WEAK_ATTACK.value,
                        player_id=player_id,
                        source_frontline_id=my_f.id,
                        target_frontline_id=d_f.id,
                        target_player_id=opp.id,
                    ))
    return actions


class TrompetGame:
    """Convenience wrapper around state + actions."""
    def __init__(self, seed: Optional[int] = None, human_idx: int = 0,
                 player_names: Optional[List[str]] = None):
        self.state = new_game(seed=seed, player_names=player_names, human_idx=human_idx)

    def apply(self, action: Action) -> MoveResult:
        return apply_action(self.state, action)

    def legal_actions(self, player_id: int) -> List[Action]:
        return enumerate_legal_actions(self.state, player_id)
