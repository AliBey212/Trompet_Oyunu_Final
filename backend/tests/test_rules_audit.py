"""Comprehensive rule audit tests for Trompet — covers all 11 rules from the
official compliance prompt. Each test maps to a specific rule clause.
"""
import os
import sys
import uuid
import random
import pytest

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from engine.models import (
    GameState, Player, Frontline, Card, Action, ActionType,
    Suit, Rank, Faction, build_full_deck, WEAK_ATTACK_CHAIN,
)
from engine.game import (
    apply_action, enumerate_legal_actions, can_weak_attack,
    can_add_army_to_frontline, _resolve_weak_attack, execute_super_attack,
    _check_and_handle_super_attack, _draw_from_pile, new_game,
)


# ---------- helpers ----------
def C(rank, faction="red", suit=None):
    if suit is None:
        if rank in ("A", "J", "K", "Q"):
            suit = Suit.COMMANDER.value
        elif rank == "JOKER":
            suit = Suit.JOKER.value
        elif rank == "TROMPET":
            suit = Suit.TROMPET.value
        else:
            suit = Suit.ARMY.value
    return Card(id=str(uuid.uuid4()), rank=rank, faction=faction, suit=suit)


def make_state(left=None, right=None, exile=None, players=None, current=0):
    trompet = C("TROMPET", faction="neutral", suit=Suit.TROMPET.value)
    if players is None:
        players = [
            Player(id=0, name="P0", hand=[], frontlines=[], is_bot=False),
            Player(id=1, name="P1", hand=[], frontlines=[], is_bot=True),
        ]
    return GameState(
        players=players, left_deck=left or [], right_deck=right or [],
        exile_pile=exile or [], trompet_card=trompet,
        current_player_idx=current, seed=1,
    )


# ====================================================================
# RULE 1 — CARD SYSTEM (55 cards: 52 standard + 2 Joker + 1 Trompet)
# ====================================================================
def test_rule1_total_55_cards():
    cards, trompet = build_full_deck()
    assert len(cards) + 1 == 55, f"Expected 55 total cards, got {len(cards) + 1}"
    assert trompet.rank == "TROMPET"


def test_rule1_card_composition():
    cards, _ = build_full_deck()
    commanders = [c for c in cards if c.suit == Suit.COMMANDER.value]
    armies = [c for c in cards if c.suit == Suit.ARMY.value]
    jokers = [c for c in cards if c.suit == Suit.JOKER.value]
    # 4 ranks × 2 colors × 2 copies = 16 commanders
    assert len(commanders) == 16
    # 9 ranks × 2 colors × 2 copies = 36 army
    assert len(armies) == 36
    # 2 jokers (one per color)
    assert len(jokers) == 2
    # 1 red joker, 1 black joker
    assert len([j for j in jokers if j.faction == "red"]) == 1
    assert len([j for j in jokers if j.faction == "black"]) == 1


def test_rule1_initial_dealing():
    state = new_game(seed=42)
    # 4 oyuncu × 10 kart
    for p in state.players:
        assert len(p.hand) == 10
    # 7 sol + 7 sağ
    assert len(state.left_deck) == 7
    assert len(state.right_deck) == 7
    # Trompet ortada
    assert state.trompet_card.rank == "TROMPET"
    # Sürgün boş başlar
    assert state.exile_pile == []


# ====================================================================
# RULE 2 — COMMANDER ATTACK CHAIN (A→J→K→Q→A)
# ====================================================================
@pytest.mark.parametrize("attacker,defender,allowed", [
    ("A", "J", True), ("J", "K", True), ("K", "Q", True), ("Q", "A", True),
    # Reverse / wrong combinations should be blocked
    ("A", "K", False), ("A", "Q", False), ("A", "A", False),
    ("J", "A", False), ("J", "Q", False), ("J", "J", False),
    ("K", "A", False), ("K", "J", False), ("K", "K", False),
    ("Q", "J", False), ("Q", "K", False), ("Q", "Q", False),
])
def test_rule2_attack_chain(attacker, defender, allowed):
    a_front = Frontline(id="a1", commander=C(attacker, "red"), army=[C("10", "red")])
    d_front = Frontline(id="d1", commander=C(defender, "black"), army=[C("2", "black")])
    ok, reason = can_weak_attack(a_front, d_front)
    if allowed:
        assert ok, f"{attacker}->{defender} blocked but should be allowed: {reason}"
    else:
        assert not ok, f"{attacker}->{defender} allowed but should be blocked"


# ====================================================================
# RULE 3 — WEAK ATTACK MECHANISM
# ====================================================================
def test_rule3_attacker_must_have_army():
    a = Frontline(id="a1", commander=C("A", "red"), army=[])
    d = Frontline(id="d1", commander=C("J", "black"), army=[C("2", "black")])
    ok, _ = can_weak_attack(a, d)
    assert not ok, "Attacker without army shouldn't attack"


def test_rule3_attacker_strength_must_exceed_defender():
    # Equal strength → blocked
    a = Frontline(id="a1", commander=C("A", "red"), army=[C("5", "red")])
    d = Frontline(id="d1", commander=C("J", "black"), army=[C("5", "black")])
    ok, _ = can_weak_attack(a, d)
    assert not ok, "Equal strength weak attack must be blocked"
    # Greater → allowed
    a2 = Frontline(id="a2", commander=C("A", "red"), army=[C("5", "red"), C("6", "red")])
    ok2, _ = can_weak_attack(a2, d)
    assert ok2


def test_rule3_attacker_loses_only_last_army_card():
    # Attacker has 3 army cards
    a_front = Frontline(id="a1", commander=C("A", "red"),
                        army=[C("3", "red"), C("5", "red"), C("8", "red")])
    d_front = Frontline(id="d1", commander=C("J", "black"), army=[C("2", "black")])
    p0 = Player(id=0, name="P0", hand=[], frontlines=[a_front])
    p1 = Player(id=1, name="P1", hand=[], frontlines=[d_front])
    st = make_state(left=[C("4")], right=[], players=[p0, p1])
    exile_before = len(st.exile_pile)
    ok, _ = _resolve_weak_attack(st, 0, "a1", 1, "d1")
    assert ok
    # Attacker keeps first 2 army cards, loses last (8)
    assert len(p0.frontlines[0].army) == 2
    assert [c.rank for c in p0.frontlines[0].army] == ["3", "5"]
    # RULE 3: lost card LEAVES THE GAME (not added to exile pile)
    assert len(st.exile_pile) == exile_before, "Saldıranın kayıp kartı sürgüne gitmemeli (oyundan çıkar)"
    # Defender drew from left_deck, NOT from exile (since attacker's "8" doesn't exist in any pile)
    assert all(c.rank != "8" for c in p1.hand), "Saldıranın kayıp kartı oyundan çıktığı için savunan o kartı çekemez"


def test_rule3_defender_loses_all_army_commander_stays():
    a_front = Frontline(id="a1", commander=C("A", "red"), army=[C("10", "red")])
    d_front = Frontline(id="d1", commander=C("J", "black"),
                        army=[C("2", "black"), C("3", "black")])
    p0 = Player(id=0, name="P0", hand=[], frontlines=[a_front])
    p1 = Player(id=1, name="P1", hand=[], frontlines=[d_front])
    st = make_state(left=[C("4"), C("5")], players=[p0, p1])
    ok, _ = _resolve_weak_attack(st, 0, "a1", 1, "d1")
    assert ok
    # Defender frontline survives, commander stays, army wiped
    assert len(p1.frontlines) == 1
    assert p1.frontlines[0].commander.rank == "J"
    assert p1.frontlines[0].army == []


def test_rule3_defender_draws_immediately():
    a_front = Frontline(id="a1", commander=C("A", "red"), army=[C("10", "red")])
    d_front = Frontline(id="d1", commander=C("J", "black"),
                        army=[C("2", "black"), C("3", "black"), C("4", "black")])
    p0 = Player(id=0, name="P0", hand=[], frontlines=[a_front])
    p1 = Player(id=1, name="P1", hand=[], frontlines=[d_front])
    st = make_state(left=[C("5"), C("6"), C("7")], players=[p0, p1])
    hand_before = len(p1.hand)
    _resolve_weak_attack(st, 0, "a1", 1, "d1")
    # Defender lost 3 → should immediately draw 3
    assert len(p1.hand) == hand_before + 3


# ====================================================================
# RULE 4 — SUPER ATTACK
# ====================================================================
def test_rule4_super_auto_triggers_at_21():
    # Attacker frontline reaches 21 after placing army card
    state = new_game(seed=10)
    p = state.players[0]
    # Manually craft a 21-front
    a_front = Frontline(id="a1", commander=C("A", "red"),
                        army=[C("10", "red"), C("9", "red")])  # total 19 + 2 = 21? need exact 21
    a_front.army = [C("10", "red"), C("10", "red")]  # invalid in real game, but for total test
    a_front.army = [C("3", "red"), C("8", "red"), C("10", "red")]  # total 21
    p.frontlines = [a_front]
    # Add a defender so super has a target
    state.players[1].frontlines = [Frontline(id="d1", commander=C("J", "black"), army=[])]
    res = _check_and_handle_super_attack(state, p)
    assert state.pending_super_attack is not None
    assert state.pending_super_attack["player_id"] == 0


def test_rule4_super_can_target_joker_commander():
    a_front = Frontline(id="a1", commander=C("A", "red"),
                        army=[C("3", "red"), C("8", "red"), C("10", "red")])  # 21
    # Defender has joker commander (immune to weak attack but vulnerable to super)
    d_front = Frontline(id="d1", commander=C("JOKER", "black",
                                              suit=Suit.JOKER.value), army=[])
    p0 = Player(id=0, name="P0", hand=[], frontlines=[a_front])
    p1 = Player(id=1, name="P1", hand=[], frontlines=[d_front])
    st = make_state(players=[p0, p1])
    ok, _ = execute_super_attack(st, 0, "a1", 1, "d1")
    assert ok, "Super attack should target joker commander"
    assert len(p1.frontlines) == 0


def test_rule4_super_destroys_defender_frontline_completely():
    a_front = Frontline(id="a1", commander=C("A", "red"),
                        army=[C("3", "red"), C("8", "red"), C("10", "red")])  # 21
    d_front = Frontline(id="d1", commander=C("J", "black"),
                        army=[C("4", "black"), C("5", "black")])
    p0 = Player(id=0, name="P0", hand=[], frontlines=[a_front])
    p1 = Player(id=1, name="P1", hand=[], frontlines=[d_front])
    st = make_state(left=[C("2"), C("3"), C("4")], players=[p0, p1])
    exile_before = len(st.exile_pile)
    ok, _ = execute_super_attack(st, 0, "a1", 1, "d1")
    assert ok
    # Defender frontline destroyed entirely
    assert len(p1.frontlines) == 0
    # Attacker keeps commander, loses ALL army
    assert len(p0.frontlines) == 1
    assert p0.frontlines[0].commander.rank == "A"
    assert p0.frontlines[0].army == []
    # RULE 4 KRITIK: Saldıranın ordusu SÜRGÜNE GİTMEZ - oyundan çıkar
    assert len(st.exile_pile) == exile_before, \
        "Süper saldırıda saldıranın ordusu sürgüne gitmemeli (oyundan çıkar/yok olur)"


def test_rule4_super_attacker_army_does_not_go_to_exile():
    """KRİTİK: Süper saldırıda saldıranın ordu kartları oyundan çıkar, sürgüne GİTMEZ."""
    a_front = Frontline(id="a1", commander=C("K", "red"),
                        army=[C("3", "red"), C("8", "red"), C("10", "red")])  # 21
    d_front = Frontline(id="d1", commander=C("Q", "black"),
                        army=[C("5", "black"), C("6", "black")])
    p0 = Player(id=0, name="P0", hand=[], frontlines=[a_front])
    p1 = Player(id=1, name="P1", hand=[], frontlines=[d_front])
    # Sürgün boş başlasın
    st = make_state(left=[C("2"), C("4")], right=[C("7"), C("9")],
                    exile=[], players=[p0, p1])
    execute_super_attack(st, 0, "a1", 1, "d1")
    # Sürgün hala boş olmalı (saldıranın ordusu yok oldu, sürgüne gitmedi)
    assert st.exile_pile == [], f"Sürgün boş olmalı ama: {[c.rank for c in st.exile_pile]}"
    # Saldıran kartlarından (3, 8, 10) hiçbiri savunan eline geçmemeli (yok oldular)
    attacker_lost_ranks = {"3", "8", "10"}
    defender_hand_ranks = {c.rank for c in p1.hand}
    assert not (attacker_lost_ranks & defender_hand_ranks), \
        "Saldıranın yok olan kartları savunan eline geçmemeli"


def test_rule4_super_does_not_cost_turn():
    """After super attack target chosen, turn should NOT auto-advance."""
    state = new_game(seed=99)
    # Force a 21 frontline for player 0
    p = state.players[0]
    p.frontlines = [Frontline(id="a1", commander=C("A", "red"),
                              army=[C("3", "red"), C("8", "red"), C("10", "red")])]
    state.players[1].frontlines = [Frontline(id="d1", commander=C("J", "black"), army=[])]
    state.current_player_idx = 0
    # Trigger pending super
    _check_and_handle_super_attack(state, p)
    assert state.pending_super_attack is not None
    # Apply target action
    target_action = Action(
        type="super_attack_target", player_id=0,
        source_frontline_id="a1", target_frontline_id="d1", target_player_id=1,
    )
    apply_action(state, target_action)
    # Player 0's turn should still be active (super attack does not cost turn)
    assert state.current_player_idx == 0
    assert state.pending_super_attack is None


# ====================================================================
# RULE 5 — PLACE ARMY: color match, value progression, 21 limit
# ====================================================================
def test_rule5_color_must_match_commander():
    front = Frontline(id="f1", commander=C("A", "red"), army=[])
    wrong_color = C("5", "black")
    ok, reason = can_add_army_to_frontline(front, wrong_color)
    assert not ok and "renk" in reason.lower()


def test_rule5_first_army_card_any_value():
    front = Frontline(id="f1", commander=C("A", "red"), army=[])
    ok, _ = can_add_army_to_frontline(front, C("2", "red"))
    assert ok
    front2 = Frontline(id="f2", commander=C("A", "red"), army=[])
    ok2, _ = can_add_army_to_frontline(front2, C("10", "red"))
    assert ok2


def test_rule5_value_must_be_ascending():
    front = Frontline(id="f1", commander=C("A", "red"), army=[C("5", "red")])
    # Lower value -> blocked
    ok, _ = can_add_army_to_frontline(front, C("3", "red"))
    assert not ok
    # Equal value -> allowed
    ok2, _ = can_add_army_to_frontline(front, C("5", "red"))
    assert ok2
    # Higher value (within 21) -> allowed
    front2 = Frontline(id="f2", commander=C("A", "red"), army=[C("3", "red")])
    ok3, _ = can_add_army_to_frontline(front2, C("8", "red"))
    assert ok3


def test_rule5_total_cannot_exceed_21():
    # Existing total = 18, adding 5 → 23 > 21, blocked
    front = Frontline(id="f1", commander=C("A", "red"),
                      army=[C("8", "red"), C("10", "red")])  # total 18
    ok, _ = can_add_army_to_frontline(front, C("5", "red"))
    assert not ok
    # Existing total = 11 (3+8), adding 10 → 21, allowed (10 >= last 8, total = 21)
    front2 = Frontline(id="f2", commander=C("A", "red"),
                       army=[C("3", "red"), C("8", "red")])  # total 11
    ok2, _ = can_add_army_to_frontline(front2, C("10", "red"))
    assert ok2, "21'i tam tamamlayan kart eklenebilmeli"


# ====================================================================
# RULE 6 — JOKER COMMANDER
# ====================================================================
def test_rule6_joker_commander_only_accepts_same_color_army():
    front = Frontline(id="f1",
                      commander=C("JOKER", "red", suit=Suit.JOKER.value), army=[])
    # Wrong color
    ok, _ = can_add_army_to_frontline(front, C("5", "black"))
    assert not ok
    # Same color
    ok2, _ = can_add_army_to_frontline(front, C("5", "red"))
    assert ok2


def test_rule6_joker_commander_cannot_weak_attack():
    a_front = Frontline(id="a1",
                        commander=C("JOKER", "red", suit=Suit.JOKER.value),
                        army=[C("10", "red")])
    d_front = Frontline(id="d1", commander=C("J", "black"), army=[C("2", "black")])
    ok, _ = can_weak_attack(a_front, d_front)
    assert not ok


def test_rule6_joker_commander_cannot_be_weak_attacked():
    a_front = Frontline(id="a1", commander=C("A", "red"), army=[C("10", "red")])
    d_front = Frontline(id="d1",
                        commander=C("JOKER", "black", suit=Suit.JOKER.value),
                        army=[C("2", "black")])
    ok, _ = can_weak_attack(a_front, d_front)
    assert not ok


# ====================================================================
# RULE 7 — JOKER ARMY
# ====================================================================
def test_rule7_joker_army_must_match_commander_color():
    front = Frontline(id="f1", commander=C("A", "red"), army=[])
    bad_joker = C("JOKER", "black", suit=Suit.JOKER.value)
    ok, _ = can_add_army_to_frontline(front, bad_joker)
    assert not ok


def test_rule7_joker_combat_value_takes_max():
    """Combat value: existing=10, joker_min=10, joker_max=10 → joker=10."""
    front = Frontline(id="f1", commander=C("A", "red"),
                      army=[C("10", "red"),
                            C("JOKER", "red", suit=Suit.JOKER.value)])
    # Joker is last → min=10, max=10. Combat = 10 + 10 = 20.
    assert front.total_value_for_combat() == 20


def test_rule7_joker_combat_clipped_to_21():
    """If existing=11 and joker is at end (range 11..10 invalid),
    joker must take min within bounds for total <= 21."""
    # Build: 10 + 10 (joker) is impossible since prev=10, max=10 → joker=10, total 20.
    # Test: 9 + joker (last) → joker_min=9, joker_max=10. Total max = 19. Combat picks 19.
    front = Frontline(id="f1", commander=C("A", "red"),
                      army=[C("9", "red"), C("JOKER", "red", suit=Suit.JOKER.value)])
    assert front.total_value_for_combat() == 19


def test_rule7_joker_add_uses_min_value():
    """When checking add validity, joker uses MIN value for total computation."""
    # Existing 18 + joker (added at end) → joker_min = 10 (last card was 10? no)
    # Use 10 + joker → min = 10 → total_with_min = 20 (allowed, <= 21)
    front = Frontline(id="f1", commander=C("A", "red"), army=[C("10", "red")])
    joker = C("JOKER", "red", suit=Suit.JOKER.value)
    ok, _ = can_add_army_to_frontline(front, joker)
    assert ok  # 10 + 10 = 20 <= 21
    # 8 + 10 + joker → joker_min = 10 → total = 28 > 21, blocked? Wait: 8+10=18, +joker_min=10 = 28
    front2 = Frontline(id="f2", commander=C("A", "red"),
                       army=[C("8", "red"), C("10", "red")])
    ok2, _ = can_add_army_to_frontline(front2, joker)
    assert not ok2


# ====================================================================
# RULE 8 — BANISH (LIFO; commander cannot be banished)
# ====================================================================
def test_rule8_banish_only_last_army_card():
    state = new_game(seed=5)
    p = state.players[0]
    fl = Frontline(id="f1", commander=C("A", "red"),
                   army=[C("3", "red"), C("5", "red"), C("8", "red")])
    p.frontlines = [fl]
    state.current_player_idx = 0
    act = Action(type=ActionType.BANISH.value, player_id=0, source_frontline_id="f1")
    apply_action(state, act)
    # Last (8) goes to exile
    assert state.exile_pile[-1].rank == "8"
    # Front army has [3, 5]
    assert [c.rank for c in p.frontlines[0].army] == ["3", "5"]


def test_rule8_banish_costs_one_turn():
    state = new_game(seed=15)
    p = state.players[0]
    fl = Frontline(id="f1", commander=C("A", "red"), army=[C("3", "red")])
    p.frontlines = [fl]
    state.current_player_idx = 0
    turns_before = state.turn_count
    apply_action(state, Action(type=ActionType.BANISH.value, player_id=0,
                                source_frontline_id="f1"))
    # Turn advanced
    assert state.turn_count == turns_before + 1
    assert state.current_player_idx == 1


# ====================================================================
# RULE 9 — DRAW MECHANISM
# ====================================================================
def test_rule9_draw_left_takes_top():
    state = new_game(seed=20)
    p = state.players[0]
    state.current_player_idx = 0
    top_card_id = state.left_deck[0].id
    hand_before = len(p.hand)
    apply_action(state, Action(type=ActionType.DRAW_LEFT.value, player_id=0))
    assert len(p.hand) == hand_before + 1
    assert p.hand[-1].id == top_card_id


def test_rule9_draw_exile_takes_top_lifo():
    state = new_game(seed=22)
    state.exile_pile = [C("3"), C("7"), C("9")]
    p = state.players[0]
    state.current_player_idx = 0
    apply_action(state, Action(type=ActionType.DRAW_EXILE.value, player_id=0))
    # Top of exile (9) drawn
    assert p.hand[-1].rank == "9"
    assert len(state.exile_pile) == 2


def test_rule9_draw_costs_one_turn():
    state = new_game(seed=25)
    state.current_player_idx = 0
    turns_before = state.turn_count
    apply_action(state, Action(type=ActionType.DRAW_LEFT.value, player_id=0))
    assert state.turn_count == turns_before + 1


# ====================================================================
# RULE 10 — TROMPET / GAME END
# ====================================================================
def test_rule10_trompet_only_when_all_three_piles_empty():
    """Already covered by test_rules_compliance.py — re-assert here."""
    p0 = Player(id=0, name="P0", hand=[C("2")])
    p1 = Player(id=1, name="P1", hand=[C("3")])
    # Has exile cards → not over
    st = make_state(exile=[C("5")], players=[p0, p1])
    from engine.game import _check_win_conditions
    _check_win_conditions(st)
    assert not st.is_over


def test_rule10_winner_has_highest_total():
    p0 = Player(id=0, name="P0", hand=[C("2")],
                frontlines=[Frontline(id="f0", commander=C("A", "red"),
                                       army=[C("5", "red"), C("8", "red")])])  # total 13
    p1 = Player(id=1, name="P1", hand=[C("3")],
                frontlines=[Frontline(id="f1", commander=C("J", "black"),
                                       army=[C("9", "black"), C("10", "black")])])  # total 19
    st = make_state(players=[p0, p1])
    from engine.game import _check_win_conditions
    _check_win_conditions(st)
    assert st.is_over
    assert st.winner_id == 1, f"Winner should be P1 (higher total), got {st.winner_id}"


def test_rule10_empty_hand_wins():
    p0 = Player(id=0, name="P0", hand=[])  # empty
    p1 = Player(id=1, name="P1", hand=[C("3")])
    st = make_state(left=[C("4")], players=[p0, p1])
    from engine.game import _check_win_conditions
    _check_win_conditions(st)
    assert st.is_over
    assert st.winner_id == 0
    assert "boşalt" in st.win_reason.lower()


# ====================================================================
# RULE 11 — TURN SYSTEM
# ====================================================================
def test_rule11_each_action_advances_turn():
    state = new_game(seed=33)
    state.current_player_idx = 0
    actions_to_test = [
        Action(type=ActionType.DRAW_LEFT.value, player_id=0),
    ]
    for act in actions_to_test:
        before = state.current_player_idx
        apply_action(state, act)
        assert state.current_player_idx == (before + 1) % 4


def test_rule11_super_attack_target_does_not_advance_turn():
    """Already covered by test_rule4_super_does_not_cost_turn."""
    pass
