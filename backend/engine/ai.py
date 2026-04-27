"""MCTS-style heuristic bot ported from Unity SimpleMcts.cs (Normal difficulty).

Not a true tree search; uses sampled scoring of legal moves with light
randomness — same approach as the original simplified MCTS in the C# project.
"""
from __future__ import annotations

import random
from typing import List, Optional

from .models import GameState, Action, ActionType
from .game import enumerate_legal_actions, _find_player, _find_frontline, can_weak_attack


class MctsBot:
    """Normal-difficulty bot."""
    def __init__(self, rollout_samples: int = 12, rng: Optional[random.Random] = None):
        self.rollout_samples = rollout_samples
        self.rng = rng or random.Random()

    def choose_action(self, state: GameState, player_id: int) -> Optional[Action]:
        moves = enumerate_legal_actions(state, player_id)
        if not moves:
            return None
        if len(moves) == 1:
            return moves[0]
        best_move = moves[0]
        best_score = float("-inf")
        for m in moves:
            total = 0.0
            for _ in range(self.rollout_samples):
                total += self._evaluate(m, state, player_id)
            avg = total / self.rollout_samples
            if avg > best_score:
                best_score = avg
                best_move = m
        return best_move

    # ----------------------------------------------------------------
    def _evaluate(self, move: Action, state: GameState, player_id: int) -> float:
        player = _find_player(state, player_id)
        if player is None:
            return 0.0
        score = self._base_score(move, state, player_id)
        # Hand-empty incentive
        score -= len(player.hand) * 0.4
        # Best-front-units bonus (small)
        best_front_units = 0
        for f in player.frontlines:
            best_front_units = max(best_front_units, f.total_value_for_combat())
        score += best_front_units * 0.06
        # Defensive bias when threatened (rough heuristic: opponent has 18+ frontline)
        threatened = False
        for opp in state.players:
            if opp.id == player_id:
                continue
            for f in opp.frontlines:
                if f.total_value_for_combat() >= 18 and f.has_army:
                    threatened = True
                    break
        if threatened and move.type == ActionType.PLACE_ARMY.value:
            score += 3.0
        # Slight randomness
        score += self.rng.random() * 0.05
        return score

    def _base_score(self, move: Action, state: GameState, player_id: int) -> float:
        player = _find_player(state, player_id)
        if move.type == ActionType.WEAK_ATTACK.value:
            return self._score_attack(move, state, player_id)
        if move.type == ActionType.PLACE_ARMY.value:
            return self._score_place_army(move, player)
        if move.type == ActionType.PLACE_COMMANDER.value:
            return self._score_place_commander(player)
        if move.type == ActionType.DRAW_EXILE.value:
            return 4.0  # known cards
        if move.type in (ActionType.DRAW_LEFT.value, ActionType.DRAW_RIGHT.value):
            return 3.0
        if move.type == ActionType.BANISH.value:
            # Useful only when stuck; low base
            return 1.0
        if move.type == "super_attack_target":
            # Aggressive: prefer wiping highest-value enemy
            return 20.0
        return 0.0

    def _score_attack(self, move: Action, state: GameState, player_id: int) -> float:
        score = 10.0
        opp = _find_player(state, move.target_player_id)
        if opp is not None:
            if len(opp.hand) <= 3:
                score += 5.0
            if len(opp.hand) <= 1:
                score += 4.0
            tgt_front = _find_frontline(opp, move.target_frontline_id) if move.target_frontline_id else None
            if tgt_front:
                score += len(tgt_front.army) * 0.5
        # Source frontline near 21 -> super-step
        player = _find_player(state, player_id)
        src = _find_frontline(player, move.source_frontline_id) if (player and move.source_frontline_id) else None
        if src and src.total_value_for_combat() >= 18:
            score += 2.0
        return score

    def _score_place_army(self, move: Action, player) -> float:
        score = 8.0
        front = _find_frontline(player, move.target_frontline_id) if move.target_frontline_id else None
        if front:
            v = front.total_value_for_combat()
            if v >= 18:
                score += 6.0
            elif v >= 15:
                score += 4.0
            elif v >= 10:
                score += 2.0
            if front.has_joker_commander:
                score -= 1.0
        return score

    def _score_place_commander(self, player) -> float:
        n = len(player.frontlines)
        return {0: 9.0, 1: 6.0, 2: 4.0}.get(n, 1.0)
