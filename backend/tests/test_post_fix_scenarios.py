"""Extended stress + manual scenario tests after RULE 3 / RULE 4 fixes."""
import os
import sys
import random
import uuid
import pytest

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from engine.models import (
    GameState, Player, Frontline, Card, Action, ActionType, Suit,
)
from engine.game import (
    apply_action, _resolve_weak_attack, execute_super_attack, can_weak_attack,
    can_add_army_to_frontline,
)
from engine import TrompetGame, MctsBot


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


def make_state(left=None, right=None, exile=None, players=None):
    trompet = C("TROMPET", faction="neutral", suit=Suit.TROMPET.value)
    if players is None:
        players = [Player(id=i, name=f"P{i}", hand=[], frontlines=[]) for i in range(2)]
    return GameState(
        players=players, left_deck=left or [], right_deck=right or [],
        exile_pile=exile or [], trompet_card=trompet, current_player_idx=0, seed=1,
    )


# ====================================================================
# 100 seed stress test (post-fix)
# ====================================================================
@pytest.mark.parametrize("seed", list(range(100)))
def test_bot_vs_bot_100_seeds_complete(seed):
    """After RULE 3/4 fixes (cards leave game), verify bot-vs-bot games still
    complete normally without deadlocks within 2000 actions."""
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
    assert safety > 0, f"seed={seed} did not finish in 2000 steps"
    assert game.state.is_over is True
    assert game.state.winner_id in (0, 1, 2, 3)


# ====================================================================
# Manual Scenario 1 — Weak Attack: Attacker loses ONLY last card
# ====================================================================
def test_scenario1_weak_attack_attacker_loses_only_last_card():
    """
    Başlangıç:
    - A: Kırmızı A komutan + [3, 5, 7] ordu (toplam: 15)
    - B: Kırmızı J komutan + [2, 4] ordu (toplam: 6)
    Aksiyon: A → B zayıf saldırı.
    Beklenen:
    - A: Kırmızı A + [3, 5] ordu (7 kayboldu, ORDUDAN ÇIKTI)
    - B: Kırmızı J + [] ordu (2 kart çekti)
    - Sürgün boş kalır (lost cards leave the game)
    """
    a_front = Frontline(id="a1", commander=C("A", "red"),
                        army=[C("3", "red"), C("5", "red"), C("7", "red")])
    d_front = Frontline(id="d1", commander=C("J", "red"),
                        army=[C("2", "red"), C("4", "red")])
    p0 = Player(id=0, name="A", hand=[], frontlines=[a_front])
    p1 = Player(id=1, name="B", hand=[], frontlines=[d_front])
    st = make_state(left=[C("6"), C("8"), C("9")], exile=[], players=[p0, p1])

    ok, reason = _resolve_weak_attack(st, 0, "a1", 1, "d1")
    assert ok, reason

    # Saldıran A: komutan A + [3, 5]
    assert len(p0.frontlines) == 1
    assert p0.frontlines[0].commander.rank == "A"
    assert [c.rank for c in p0.frontlines[0].army] == ["3", "5"], "Saldıran sadece son kartı (7) kaybetmeli"

    # Savunan B: komutan J + [] (cephe yaşıyor, ordu süpürüldü)
    assert len(p1.frontlines) == 1
    assert p1.frontlines[0].commander.rank == "J"
    assert p1.frontlines[0].army == []

    # B 2 kart çekti
    assert len(p1.hand) == 2

    # Sürgün boş kalır - kayıp kartlar oyundan çıktı
    assert st.exile_pile == [], "Sürgün boş olmalı (kayıp kartlar yok oldu)"


# ====================================================================
# Manual Scenario 2 — Super Attack: Attacker army leaves the game
# ====================================================================
def test_scenario2_super_attack_attacker_army_leaves_game():
    """
    Başlangıç:
    - A: Kırmızı K komutan + [3, 8, 10] ordu (toplam: 21)
    - B: Siyah Q komutan + [5, 6] ordu
    - Sürgün: []
    Aksiyon: A → B süper saldırı.
    Beklenen:
    - A: Kırmızı K + [] (ordu YOK OLDU)
    - B: Cephe tamamen yok oldu (3 kart çekti)
    - Sürgün: [] (DEĞİŞMEDİ - kartlar SÜRGÜNE GİTMEDİ)
    """
    a_front = Frontline(id="a1", commander=C("K", "red"),
                        army=[C("3", "red"), C("8", "red"), C("10", "red")])
    d_front = Frontline(id="d1", commander=C("Q", "black"),
                        army=[C("5", "black"), C("6", "black")])
    p0 = Player(id=0, name="A", hand=[], frontlines=[a_front])
    p1 = Player(id=1, name="B", hand=[], frontlines=[d_front])
    st = make_state(left=[C("2"), C("4"), C("9")], right=[], exile=[],
                    players=[p0, p1])

    ok, reason = execute_super_attack(st, 0, "a1", 1, "d1")
    assert ok, reason

    # A komutanı korur, ordu yok
    assert len(p0.frontlines) == 1
    assert p0.frontlines[0].commander.rank == "K"
    assert p0.frontlines[0].army == []

    # B cephesi tamamen yok
    assert len(p1.frontlines) == 0

    # B 3 kart çekti (komutan + 2 ordu = 3)
    assert len(p1.hand) == 3

    # KRITIK: Sürgün hala boş - saldıranın ordu kartları SÜRGÜNE GİTMEDİ
    assert st.exile_pile == [], \
        f"Sürgün boş olmalı, ama: {[c.rank for c in st.exile_pile]}"

    # B'nin elinde A'nın yok olan kartlarından (3, 8, 10) hiçbiri olmamalı
    a_lost_ranks = {"3", "8", "10"}
    b_hand_ranks = {c.rank for c in p1.hand}
    assert not (a_lost_ranks & b_hand_ranks), \
        f"A'nın yok olan kartları B eline geçmemeli, ama: {b_hand_ranks & a_lost_ranks}"


# ====================================================================
# Manual Scenario 3 — Joker Commander cannot weak-attack
# ====================================================================
def test_scenario3_joker_commander_cannot_weak_attack():
    """Joker komutan zayıf saldırı yapamaz."""
    a_front = Frontline(id="a1",
                        commander=C("JOKER", "red", suit=Suit.JOKER.value),
                        army=[C("5", "red"), C("7", "red")])
    d_front = Frontline(id="d1", commander=C("A", "red"),
                        army=[C("2", "red")])
    ok, reason = can_weak_attack(a_front, d_front)
    assert not ok
    assert "joker" in reason.lower(), f"Hata mesajı joker'i belirtmeli: {reason}"


# ====================================================================
# Manual Scenario 4 — Joker Army value calculation
# ====================================================================
def test_scenario4_joker_army_combat_uses_max():
    """
    Cephe: K komutan + [3, Joker, 7]
    Joker aralığı: [3, 7] → joker = 7 (MAX)
    Saldırı/Savunma değeri: 3 + 7 + 7 = 17
    """
    front = Frontline(id="f1", commander=C("K", "red"),
                      army=[C("3", "red"),
                            C("JOKER", "red", suit=Suit.JOKER.value),
                            C("7", "red")])
    assert front.joker_min() == 3
    assert front.joker_max() == 7
    assert front.total_value_for_combat() == 17


def test_scenario4_joker_army_add_uses_min():
    """
    Cephe: K + [3, Joker, 7]
    Yeni 8 ekle → joker = 3 (MIN), kontrol: 3+3+7+8 = 21 ✅
    Yeni 9 ekle → joker = 3 (MIN), kontrol: 3+3+7+9 = 22 ❌
    """
    front = Frontline(id="f1", commander=C("K", "red"),
                      army=[C("3", "red"),
                            C("JOKER", "red", suit=Suit.JOKER.value),
                            C("7", "red")])
    ok8, _ = can_add_army_to_frontline(front, C("8", "red"))
    assert ok8, "8 eklenebilmeli (toplam 21)"
    ok9, reason = can_add_army_to_frontline(front, C("9", "red"))
    assert not ok9, f"9 eklenmemeli (toplam 22 > 21), ama izin verildi: {reason}"
