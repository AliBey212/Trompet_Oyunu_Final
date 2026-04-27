"""Engine-level rule compliance tests for Trompet (iteration 5).

Verifies three rule fixes deterministically by constructing synthetic
GameState objects and calling internal engine functions directly:

  RULE 3  Weak attack: defender frontline survives (commander stays, army wiped)
          when defender HAD at least one army card.
  RULE 3  Edge: defender with commander-only -> frontline destroyed.
  RULE 8  Banish refused on commander-only frontline.
  RULE 10 Trompet/game-end requires exile pile to also be empty.

Plus engine integrity smoke: 30 random bot-vs-bot games complete with a winner.
"""
import os
import sys
import random
import uuid
import pytest

# Make /app/backend importable
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from engine.models import (
    GameState, Player, Frontline, Card, Action, ActionType, Suit, Rank, Faction,
)
from engine.game import (
    apply_action, enumerate_legal_actions, _resolve_weak_attack, _banish,
    _check_win_conditions, new_game,
)
from engine import TrompetGame, MctsBot


# ---------- helpers to build synthetic state ----------

def C(rank, faction="red", suit=None):
    """Quick card factory."""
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


def make_state(left=None, right=None, exile=None, players=None):
    trompet = C("TROMPET", faction="neutral", suit=Suit.TROMPET.value)
    if players is None:
        players = [
            Player(id=0, name="P0", hand=[C("2")], frontlines=[], is_bot=False),
            Player(id=1, name="P1", hand=[C("3")], frontlines=[], is_bot=True),
        ]
    return GameState(
        players=players,
        left_deck=left or [],
        right_deck=right or [],
        exile_pile=exile or [],
        trompet_card=trompet,
        current_player_idx=0,
        seed=1,
    )


# ====================================================================
# RULE 3 — WEAK ATTACK keeps defender commander/frontline alive
# ====================================================================

def test_weak_attack_preserves_defender_commander_when_army_present():
    # Attacker (P0): commander A + army 5. Total combat=5.
    a_cmd = C("A", "red")
    a_army = C("5", "red")
    a_front = Frontline(id="af1", commander=a_cmd, army=[a_army])
    # Defender (P1): commander J (A->J chain) + army 2. Total=2 (<5).
    d_cmd = C("J", "black")
    d_army = C("2", "black")
    d_front = Frontline(id="df1", commander=d_cmd, army=[d_army])
    p0 = Player(id=0, name="P0", hand=[], frontlines=[a_front], is_bot=False)
    p1 = Player(id=1, name="P1", hand=[], frontlines=[d_front], is_bot=True)
    st = make_state(players=[p0, p1])

    ok, reason = _resolve_weak_attack(st, 0, "af1", 1, "df1")
    assert ok, f"weak attack failed: {reason}"

    # Defender frontline must SURVIVE (commander still there, army wiped).
    assert len(p1.frontlines) == 1, "Defender frontline destroyed but should survive"
    assert p1.frontlines[0].id == "df1"
    assert p1.frontlines[0].commander.rank == "J"
    assert p1.frontlines[0].army == [], "Defender army should be wiped"
    # Attacker lost only newest army card.
    assert p0.frontlines[0].army == []
    assert p0.frontlines[0].commander.rank == "A"

    # Last log entry should record weak_attack with defender_destroyed=False & lost_count=1
    last = [e for e in st.log if e.get("event") == "weak_attack"][-1]
    assert last["lost_count"] == 1
    assert last["defender_destroyed"] is False


def test_weak_attack_destroys_commander_only_frontline():
    a_cmd = C("A", "red")
    a_army = C("2", "red")
    a_front = Frontline(id="af1", commander=a_cmd, army=[a_army])
    # Defender: commander only — no army.
    d_cmd = C("J", "black")
    d_front = Frontline(id="df1", commander=d_cmd, army=[])
    p0 = Player(id=0, name="P0", hand=[], frontlines=[a_front], is_bot=False)
    p1 = Player(id=1, name="P1", hand=[], frontlines=[d_front], is_bot=True)
    st = make_state(players=[p0, p1])

    ok, reason = _resolve_weak_attack(st, 0, "af1", 1, "df1")
    assert ok, f"weak attack failed: {reason}"
    # Defender frontline DESTROYED.
    assert len(p1.frontlines) == 0
    last = [e for e in st.log if e.get("event") == "weak_attack"][-1]
    assert last["lost_count"] == 1
    assert last["defender_destroyed"] is True


# ====================================================================
# RULE 8 — BANISH refuses commander-only frontlines
# ====================================================================

def test_banish_rejected_on_commander_only_frontline():
    cmd_only = Frontline(id="f1", commander=C("K"), army=[])
    p0 = Player(id=0, name="P0", hand=[], frontlines=[cmd_only], is_bot=False)
    st = make_state(players=[p0, Player(id=1, name="P1", hand=[], frontlines=[])])

    ok, reason = _banish(st, p0, "f1")
    assert ok is False
    assert "Komutan" in reason or "komutan" in reason.lower()
    # Frontline must NOT be removed and exile pile unchanged.
    assert len(p0.frontlines) == 1
    assert p0.frontlines[0].id == "f1"
    assert st.exile_pile == []


def test_banish_works_on_frontline_with_army():
    army = C("4")
    fl = Frontline(id="f1", commander=C("K"), army=[army])
    p0 = Player(id=0, name="P0", hand=[], frontlines=[fl], is_bot=False)
    st = make_state(players=[p0, Player(id=1, name="P1", hand=[], frontlines=[])])

    ok, reason = _banish(st, p0, "f1")
    assert ok is True, reason
    assert p0.frontlines[0].army == []
    assert len(st.exile_pile) == 1
    assert st.exile_pile[0].rank == "4"


def test_enumerate_legal_actions_excludes_banish_for_commander_only():
    cmd_only = Frontline(id="fA", commander=C("K"), army=[])
    with_army = Frontline(id="fB", commander=C("Q"), army=[C("3")])
    p0 = Player(id=0, name="P0", hand=[], frontlines=[cmd_only, with_army], is_bot=False)
    st = make_state(players=[p0, Player(id=1, name="P1", hand=[], frontlines=[])])

    actions = enumerate_legal_actions(st, 0)
    banish_sources = [a.source_frontline_id for a in actions
                      if a.type == ActionType.BANISH.value]
    assert "fA" not in banish_sources
    assert "fB" in banish_sources


# ====================================================================
# RULE 10 — TROMPET game-end requires exile pile to also be empty
# ====================================================================

def test_trompet_does_not_end_when_exile_has_cards():
    p0 = Player(id=0, name="P0", hand=[C("2")], frontlines=[], is_bot=False)
    p1 = Player(id=1, name="P1", hand=[C("3")], frontlines=[], is_bot=True)
    # Reserve decks empty, but exile has at least one card.
    st = make_state(left=[], right=[], exile=[C("5")], players=[p0, p1])

    _check_win_conditions(st)
    assert st.is_over is False, "Game should NOT end while exile pile has cards"


def test_trompet_ends_when_all_three_piles_empty():
    p0 = Player(id=0, name="P0", hand=[C("2")], frontlines=[], is_bot=False)
    p1 = Player(id=1, name="P1", hand=[C("3")], frontlines=[], is_bot=True)
    st = make_state(left=[], right=[], exile=[], players=[p0, p1])

    _check_win_conditions(st)
    assert st.is_over is True
    assert st.win_reason == "Trompet çekildi"
    assert st.winner_id in (0, 1)


# ====================================================================
# ENGINE INTEGRITY — bot-vs-bot smoke (30 games)
# ====================================================================

@pytest.mark.parametrize("seed", list(range(30)))
def test_bot_vs_bot_games_complete(seed):
    game = TrompetGame(seed=seed, human_idx=-1,
                       player_names=["B0", "B1", "B2", "B3"])
    bot = MctsBot(rollout_samples=4, rng=random.Random(seed))
    safety = 2000
    while not game.state.is_over and safety > 0:
        if game.state.pending_super_attack:
            pid = game.state.pending_super_attack["player_id"]
        else:
            pid = game.state.current_player_idx
        action = bot.choose_action(game.state, pid)
        if action is None:
            break
        game.apply(action)
        safety -= 1
    assert safety > 0, f"Game seed={seed} did not finish in 2000 steps"
    assert game.state.is_over is True
    assert game.state.winner_id in (0, 1, 2, 3)
