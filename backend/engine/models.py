"""Data models for the Trompet card game.

Deck composition (55 cards total):
  - 52 standard cards = 13 ranks (A,J,K,Q,2-10) x 2 colors (Red/Black) x 2 copies
  - 2 Jokers (Red + Black)
  - 1 Trompet card (special, set aside in center)

Commander ranks: A, J, K, Q
Army ranks: 2-10 (value = number)
Weak-attack chain: A->J->K->Q->A
"""
from __future__ import annotations

import uuid
from dataclasses import dataclass, field
from enum import Enum
from typing import List, Optional, Dict, Any


class Faction(str, Enum):
    """Card color / faction."""
    RED = "red"
    BLACK = "black"
    NEUTRAL = "neutral"  # only for Trompet card


class Suit(str, Enum):
    """Card type classification."""
    COMMANDER = "commander"  # A, J, K, Q
    ARMY = "army"            # 2-10
    JOKER = "joker"
    TROMPET = "trompet"


class Rank(str, Enum):
    A = "A"
    J = "J"
    K = "K"
    Q = "Q"
    JOKER = "JOKER"
    TROMPET = "TROMPET"
    R2 = "2"
    R3 = "3"
    R4 = "4"
    R5 = "5"
    R6 = "6"
    R7 = "7"
    R8 = "8"
    R9 = "9"
    R10 = "10"


# Weak-attack chain: each commander rank can attack the next.
# A -> J, J -> K, K -> Q, Q -> A
WEAK_ATTACK_CHAIN: Dict[str, str] = {
    Rank.A.value: Rank.J.value,
    Rank.J.value: Rank.K.value,
    Rank.K.value: Rank.Q.value,
    Rank.Q.value: Rank.A.value,
}

ARMY_VALUES = {Rank.R2: 2, Rank.R3: 3, Rank.R4: 4, Rank.R5: 5, Rank.R6: 6,
               Rank.R7: 7, Rank.R8: 8, Rank.R9: 9, Rank.R10: 10}


@dataclass
class Card:
    id: str
    rank: str          # "A", "J", "K", "Q", "2".."10", "JOKER", "TROMPET"
    faction: str       # "red", "black", "neutral"
    suit: str          # "commander", "army", "joker", "trompet"

    @property
    def is_commander(self) -> bool:
        return self.suit == Suit.COMMANDER.value

    @property
    def is_army(self) -> bool:
        return self.suit == Suit.ARMY.value

    @property
    def is_joker(self) -> bool:
        return self.suit == Suit.JOKER.value

    @property
    def is_trompet(self) -> bool:
        return self.suit == Suit.TROMPET.value

    @property
    def army_value(self) -> int:
        """Static army value. Joker returns 0 here (must use frontline computation)."""
        if self.is_army:
            return int(self.rank)
        return 0

    def can_be_commander(self) -> bool:
        return self.is_commander or self.is_joker

    def can_be_army(self) -> bool:
        return self.is_army or self.is_joker

    @property
    def image_filename(self) -> str:
        """Map to filenames in /app/frontend/public/cards/."""
        prefix = "Red" if self.faction == Faction.RED.value else "Black" if self.faction == Faction.BLACK.value else ""
        if self.is_trompet:
            return "Trompet_Karti.jpeg"
        if self.is_joker:
            return f"{prefix}_Joker.jpeg"
        if self.is_commander:
            return f"{prefix}_{self.rank}_Commander.jpeg"
        if self.is_army:
            return f"{prefix}_{self.rank}_Army.jpeg"
        return "back.jpeg"

    def to_dict(self) -> Dict[str, Any]:
        return {
            "id": self.id,
            "rank": self.rank,
            "faction": self.faction,
            "suit": self.suit,
            "image": self.image_filename,
        }

    @classmethod
    def from_dict(cls, d: Dict[str, Any]) -> "Card":
        return cls(id=d["id"], rank=d["rank"], faction=d["faction"], suit=d["suit"])


@dataclass
class Frontline:
    """A frontline = one commander + ordered army cards (ascending)."""
    id: str
    commander: Card
    army: List[Card] = field(default_factory=list)

    @property
    def has_joker_commander(self) -> bool:
        return self.commander.is_joker

    def get_joker_index(self) -> int:
        for i, c in enumerate(self.army):
            if c.is_joker:
                return i
        return -1

    def joker_min(self) -> int:
        idx = self.get_joker_index()
        if idx < 0:
            return 0
        return self.army[idx - 1].army_value if idx > 0 else 2

    def joker_max(self) -> int:
        idx = self.get_joker_index()
        if idx < 0:
            return 0
        return self.army[idx + 1].army_value if idx < len(self.army) - 1 else 10

    def total_value_for_combat(self) -> int:
        """Used for attack/defense: joker uses MAX value (clipped so total <=21).
        Per rules: joker takes the highest value possible without exceeding 21.
        """
        # First compute non-joker total
        non_joker_total = sum(c.army_value for c in self.army if not c.is_joker)
        idx = self.get_joker_index()
        if idx < 0:
            return non_joker_total
        jmin = self.joker_min()
        jmax = self.joker_max()
        # Pick the largest joker value in [jmin..jmax] such that total <=21
        for v in range(jmax, jmin - 1, -1):
            if non_joker_total + v <= 21:
                return non_joker_total + v
        # If even min exceeds 21 (shouldn't happen due to placement rules), use jmin
        return non_joker_total + jmin

    def total_value_for_add(self) -> int:
        """Used when checking if a new army card can be added: joker uses MIN value."""
        total = 0
        for c in self.army:
            if c.is_joker:
                total += self.joker_min()
            else:
                total += c.army_value
        return total

    def can_super_attack(self) -> bool:
        return self.total_value_for_combat() == 21

    @property
    def has_army(self) -> bool:
        return len(self.army) > 0

    def to_dict(self) -> Dict[str, Any]:
        return {
            "id": self.id,
            "commander": self.commander.to_dict(),
            "army": [c.to_dict() for c in self.army],
            "total_combat": self.total_value_for_combat(),
            "total_add": self.total_value_for_add(),
            "can_super": self.can_super_attack(),
            "has_joker_commander": self.has_joker_commander,
        }

    @classmethod
    def from_dict(cls, d: Dict[str, Any]) -> "Frontline":
        return cls(
            id=d["id"],
            commander=Card.from_dict(d["commander"]),
            army=[Card.from_dict(x) for x in d["army"]],
        )


@dataclass
class Player:
    id: int
    name: str
    hand: List[Card] = field(default_factory=list)
    frontlines: List[Frontline] = field(default_factory=list)
    is_bot: bool = True

    def to_dict(self, hide_hand: bool = False) -> Dict[str, Any]:
        return {
            "id": self.id,
            "name": self.name,
            "is_bot": self.is_bot,
            "hand": [c.to_dict() for c in self.hand] if not hide_hand else [{"hidden": True, "id": c.id} for c in self.hand],
            "hand_count": len(self.hand),
            "frontlines": [f.to_dict() for f in self.frontlines],
        }

    @classmethod
    def from_dict(cls, d: Dict[str, Any]) -> "Player":
        hand = []
        for c in d.get("hand", []):
            if isinstance(c, dict) and "rank" in c:
                hand.append(Card.from_dict(c))
        return cls(
            id=d["id"],
            name=d["name"],
            hand=hand,
            frontlines=[Frontline.from_dict(x) for x in d.get("frontlines", [])],
            is_bot=d.get("is_bot", True),
        )


class ActionType(str, Enum):
    DRAW_LEFT = "draw_left"
    DRAW_RIGHT = "draw_right"
    DRAW_EXILE = "draw_exile"
    PLACE_COMMANDER = "place_commander"   # opens new frontline
    PLACE_ARMY = "place_army"             # adds army to existing frontline
    BANISH = "banish"                     # send last card of own frontline to exile
    WEAK_ATTACK = "weak_attack"
    # SUPER_ATTACK auto-triggers; not a player-issued action in MVP


@dataclass
class Action:
    type: str
    player_id: int
    card_id: Optional[str] = None
    target_frontline_id: Optional[str] = None
    source_frontline_id: Optional[str] = None
    target_player_id: Optional[int] = None
    super_target_frontline_id: Optional[str] = None  # used when player is choosing super-attack target
    super_target_player_id: Optional[int] = None

    def to_dict(self) -> Dict[str, Any]:
        return {k: v for k, v in self.__dict__.items() if v is not None}

    @classmethod
    def from_dict(cls, d: Dict[str, Any]) -> "Action":
        return cls(
            type=d["type"],
            player_id=d["player_id"],
            card_id=d.get("card_id"),
            target_frontline_id=d.get("target_frontline_id"),
            source_frontline_id=d.get("source_frontline_id"),
            target_player_id=d.get("target_player_id"),
            super_target_frontline_id=d.get("super_target_frontline_id"),
            super_target_player_id=d.get("super_target_player_id"),
        )


@dataclass
class MoveResult:
    success: bool
    reason: str = ""
    events: List[Dict[str, Any]] = field(default_factory=list)


@dataclass
class GameState:
    players: List[Player]
    left_deck: List[Card]
    right_deck: List[Card]
    exile_pile: List[Card]   # cards on top of trompet (face up); top = last
    trompet_card: Card
    current_player_idx: int = 0
    is_over: bool = False
    winner_id: Optional[int] = None
    win_reason: str = ""
    final_scores: Dict[int, int] = field(default_factory=dict)
    log: List[Dict[str, Any]] = field(default_factory=list)
    seed: Optional[int] = None
    pending_super_attack: Optional[Dict[str, Any]] = None  # if a super-attack is required, info here
    turn_count: int = 0

    def to_dict(self, viewer_id: Optional[int] = None) -> Dict[str, Any]:
        """Serialize state. If viewer_id given, hide other players' hands."""
        return {
            "players": [
                p.to_dict(hide_hand=(viewer_id is not None and p.id != viewer_id and p.is_bot))
                for p in self.players
            ],
            "left_deck_count": len(self.left_deck),
            "right_deck_count": len(self.right_deck),
            "left_deck": [c.to_dict() for c in self.left_deck],     # secret in normal play, but kept for AI/server
            "right_deck": [c.to_dict() for c in self.right_deck],
            "exile_pile": [c.to_dict() for c in self.exile_pile],
            "trompet_card": self.trompet_card.to_dict(),
            "current_player_idx": self.current_player_idx,
            "is_over": self.is_over,
            "winner_id": self.winner_id,
            "win_reason": self.win_reason,
            "final_scores": self.final_scores,
            "log": self.log[-60:],
            "seed": self.seed,
            "pending_super_attack": self.pending_super_attack,
            "turn_count": self.turn_count,
        }

    @classmethod
    def from_dict(cls, d: Dict[str, Any]) -> "GameState":
        return cls(
            players=[Player.from_dict(p) for p in d["players"]],
            left_deck=[Card.from_dict(c) for c in d.get("left_deck", [])],
            right_deck=[Card.from_dict(c) for c in d.get("right_deck", [])],
            exile_pile=[Card.from_dict(c) for c in d.get("exile_pile", [])],
            trompet_card=Card.from_dict(d["trompet_card"]),
            current_player_idx=d.get("current_player_idx", 0),
            is_over=d.get("is_over", False),
            winner_id=d.get("winner_id"),
            win_reason=d.get("win_reason", ""),
            final_scores=d.get("final_scores", {}),
            log=d.get("log", []),
            seed=d.get("seed"),
            pending_super_attack=d.get("pending_super_attack"),
            turn_count=d.get("turn_count", 0),
        )

    def current_player(self) -> Player:
        return self.players[self.current_player_idx]


def build_full_deck() -> tuple[List[Card], Card]:
    """Build the 55-card deck. Returns (54-card-shuffleable-list, trompet_card).
    The trompet card is returned separately and placed in the center.
    """
    cards: List[Card] = []
    commander_ranks = [Rank.A, Rank.J, Rank.K, Rank.Q]
    army_ranks = [Rank.R2, Rank.R3, Rank.R4, Rank.R5, Rank.R6, Rank.R7, Rank.R8, Rank.R9, Rank.R10]
    for faction in (Faction.RED, Faction.BLACK):
        # 2 copies of each commander rank
        for rank in commander_ranks:
            for _ in range(2):
                cards.append(Card(
                    id=str(uuid.uuid4()),
                    rank=rank.value,
                    faction=faction.value,
                    suit=Suit.COMMANDER.value,
                ))
        # 2 copies of each army rank
        for rank in army_ranks:
            for _ in range(2):
                cards.append(Card(
                    id=str(uuid.uuid4()),
                    rank=rank.value,
                    faction=faction.value,
                    suit=Suit.ARMY.value,
                ))
        # 1 joker per faction
        cards.append(Card(
            id=str(uuid.uuid4()),
            rank=Rank.JOKER.value,
            faction=faction.value,
            suit=Suit.JOKER.value,
        ))
    trompet = Card(
        id=str(uuid.uuid4()),
        rank=Rank.TROMPET.value,
        faction=Faction.NEUTRAL.value,
        suit=Suit.TROMPET.value,
    )
    assert len(cards) == 54, f"Expected 54 cards, got {len(cards)}"
    return cards, trompet
