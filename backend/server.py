"""FastAPI backend for Trompet card game.

Stateless game endpoints:
  POST /api/game/new         -> create a new game; returns initial state
  POST /api/game/move        -> apply a player action; returns new state + result
  POST /api/game/bot-turn    -> run bot turns until human's turn / game end
  POST /api/stats/save       -> save game outcome
  GET  /api/stats/leaderboard -> list of stats summaries
"""
from fastapi import FastAPI, APIRouter, HTTPException
from dotenv import load_dotenv
from starlette.middleware.cors import CORSMiddleware
from motor.motor_asyncio import AsyncIOMotorClient
import os
import logging
import random
from pathlib import Path
from pydantic import BaseModel, Field, ConfigDict
from typing import List, Optional, Dict, Any
import uuid
from datetime import datetime, timezone

from engine import TrompetGame, MctsBot
from engine.models import GameState, Action
from engine.game import apply_action, enumerate_legal_actions


ROOT_DIR = Path(__file__).parent
load_dotenv(ROOT_DIR / '.env')

mongo_url = os.environ['MONGO_URL']
client = AsyncIOMotorClient(mongo_url)
db = client[os.environ.get('DB_NAME', 'trompet')]

app = FastAPI(title="Trompet Game API")
api_router = APIRouter(prefix="/api")

# ---------------------------------------------------------------
# Models for IO
# ---------------------------------------------------------------

class NewGameRequest(BaseModel):
    seed: Optional[int] = None
    player_name: Optional[str] = "Oyuncu"


class MoveRequest(BaseModel):
    state: Dict[str, Any]
    action: Dict[str, Any]


class BotTurnRequest(BaseModel):
    state: Dict[str, Any]
    max_steps: int = 30


class StatsSaveRequest(BaseModel):
    winner_id: int
    winner_is_human: bool
    win_reason: str
    turns: int
    final_scores: Dict[str, int] = {}
    seed: Optional[int] = None
    player_name: Optional[str] = "Oyuncu"


class GameStateResponse(BaseModel):
    state: Dict[str, Any]
    legal_actions: List[Dict[str, Any]] = []
    success: bool = True
    reason: str = ""
    events_this_run: List[Dict[str, Any]] = []


# ---------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------

def _build_legal_actions(state: GameState) -> List[Dict[str, Any]]:
    """Return legal actions only for the current human player (id=0).
    If a super-attack is pending and pending player is human, return targets.
    """
    if state.is_over:
        return []
    cur = state.current_player()
    if cur.id != 0 and not (state.pending_super_attack and state.pending_super_attack["player_id"] == 0):
        return []
    pid = 0
    actions = enumerate_legal_actions(state, pid)
    return [a.to_dict() for a in actions]


def _state_response(state: GameState, success: bool = True, reason: str = "",
                    events_this_run: Optional[List[Dict[str, Any]]] = None) -> Dict[str, Any]:
    return {
        "state": state.to_dict(),
        "legal_actions": _build_legal_actions(state),
        "success": success,
        "reason": reason,
        "events_this_run": events_this_run or [],
    }


# ---------------------------------------------------------------
# Routes
# ---------------------------------------------------------------

@api_router.get("/")
async def root():
    return {"message": "Trompet API", "version": "1.0"}


@api_router.post("/game/new")
async def new_game(req: NewGameRequest):
    seed = req.seed if req.seed is not None else random.randint(0, 1_000_000)
    name = (req.player_name or "Oyuncu").strip()[:20] or "Oyuncu"
    names = [name, "Bot Şahin", "Bot Yıldırım", "Bot Mareşal"]
    game = TrompetGame(seed=seed, human_idx=0, player_names=names)
    return _state_response(game.state)


@api_router.post("/game/move")
async def make_move(req: MoveRequest):
    try:
        state = GameState.from_dict(req.state)
    except Exception as e:
        raise HTTPException(status_code=400, detail=f"Invalid state: {e}")
    try:
        action = Action.from_dict(req.action)
    except Exception as e:
        raise HTTPException(status_code=400, detail=f"Invalid action: {e}")
    res = apply_action(state, action)
    return _state_response(state, success=res.success, reason=res.reason)


@api_router.post("/game/bot-turn")
async def bot_turn(req: BotTurnRequest):
    """Run bot turns until: human's turn / game over / human super-attack pending.
    Returns updated state + events generated during this run.

    If max_steps == 1, executes ONLY one bot action (used by frontend to add
    per-step thinking delay between bots).
    """
    try:
        state = GameState.from_dict(req.state)
    except Exception as e:
        raise HTTPException(status_code=400, detail=f"Invalid state: {e}")
    bot = MctsBot(rollout_samples=8, rng=random.Random((state.seed or 0) + len(state.log)))
    log_start = len(state.log)
    steps = 0
    actor_id = None
    while steps < req.max_steps and not state.is_over:
        # If human's super attack pending, stop and let UI handle it
        if state.pending_super_attack and state.pending_super_attack["player_id"] == 0:
            break
        # Determine acting player
        if state.pending_super_attack:
            pid = state.pending_super_attack["player_id"]
        else:
            pid = state.current_player_idx
        if pid == 0 and not state.pending_super_attack:
            break  # human's turn
        action = bot.choose_action(state, pid)
        if action is None:
            break
        actor_id = pid
        apply_action(state, action)
        steps += 1
    events = state.log[log_start:]
    resp = _state_response(state, events_this_run=events)
    resp["last_actor_id"] = actor_id
    return resp


@api_router.post("/stats/save")
async def save_stats(req: StatsSaveRequest):
    doc = {
        "id": str(uuid.uuid4()),
        "winner_id": req.winner_id,
        "winner_is_human": req.winner_is_human,
        "win_reason": req.win_reason,
        "turns": req.turns,
        "final_scores": req.final_scores,
        "seed": req.seed,
        "player_name": req.player_name or "Oyuncu",
        "created_at": datetime.now(timezone.utc).isoformat(),
    }
    await db.trompet_stats.insert_one(doc)
    return {"ok": True, "id": doc["id"]}


@api_router.get("/stats/leaderboard")
async def leaderboard():
    """Return aggregated stats: per player_name games / wins / win_rate / avg_turns."""
    pipeline = [
        {"$group": {
            "_id": "$player_name",
            "games": {"$sum": 1},
            "wins": {"$sum": {"$cond": ["$winner_is_human", 1, 0]}},
            "avg_turns": {"$avg": "$turns"},
        }},
        {"$project": {
            "_id": 0,
            "player_name": "$_id",
            "games": 1,
            "wins": 1,
            "avg_turns": {"$round": ["$avg_turns", 1]},
            "win_rate": {"$round": [{"$multiply": [{"$divide": ["$wins", "$games"]}, 100]}, 1]},
        }},
        {"$sort": {"wins": -1, "games": -1}},
        {"$limit": 50},
    ]
    rows = await db.trompet_stats.aggregate(pipeline).to_list(length=50)
    # Recent games
    recent = await db.trompet_stats.find({}, {"_id": 0}).sort("created_at", -1).limit(15).to_list(length=15)
    return {"leaderboard": rows, "recent": recent}


@api_router.get("/stats/me")
async def my_stats(player_name: str = "Oyuncu"):
    cursor = db.trompet_stats.find({"player_name": player_name}, {"_id": 0}).sort("created_at", -1).limit(10)
    games = await cursor.to_list(length=10)
    total = await db.trompet_stats.count_documents({"player_name": player_name})
    wins = await db.trompet_stats.count_documents({"player_name": player_name, "winner_is_human": True})
    return {"games": games, "total": total, "wins": wins}


# Include router
app.include_router(api_router)

app.add_middleware(
    CORSMiddleware,
    allow_credentials=True,
    allow_origins=os.environ.get('CORS_ORIGINS', '*').split(','),
    allow_methods=["*"],
    allow_headers=["*"],
)

logging.basicConfig(level=logging.INFO,
                    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)


@app.on_event("shutdown")
async def shutdown_db_client():
    client.close()
