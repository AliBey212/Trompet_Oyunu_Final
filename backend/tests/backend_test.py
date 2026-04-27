"""Backend tests for Trompet game API.
Tests:
- /api/game/new with player_name returns first player named accordingly
- /api/game/bot-turn with max_steps=1 advances exactly one bot action
"""
import os
import pytest
import requests

BASE_URL = os.environ.get('REACT_APP_BACKEND_URL', 'https://b047b39b-164b-44bc-818c-fd5776380909.preview.emergentagent.com').rstrip('/')


@pytest.fixture
def api():
    s = requests.Session()
    s.headers.update({"Content-Type": "application/json"})
    return s


# Test: /api/game/new - player_name reflected
def test_new_game_default_player_name(api):
    r = api.post(f"{BASE_URL}/api/game/new", json={"seed": 42})
    assert r.status_code == 200
    data = r.json()
    assert data["success"] is True
    state = data["state"]
    assert len(state["players"]) == 4
    assert state["players"][0]["name"] == "Oyuncu"
    assert state["players"][1]["name"] == "Bot Şahin"
    assert state["players"][2]["name"] == "Bot Yıldırım"
    assert state["players"][3]["name"] == "Bot Mareşal"


def test_new_game_custom_player_name(api):
    r = api.post(f"{BASE_URL}/api/game/new", json={"seed": 7, "player_name": "Mehmet"})
    assert r.status_code == 200
    data = r.json()
    state = data["state"]
    assert state["players"][0]["name"] == "Mehmet"


def test_new_game_strips_long_name(api):
    long_name = "A" * 50
    r = api.post(f"{BASE_URL}/api/game/new", json={"seed": 1, "player_name": long_name})
    assert r.status_code == 200
    state = r.json()["state"]
    assert len(state["players"][0]["name"]) <= 20


# Test: /api/game/bot-turn with max_steps=1 advances only one bot action
def test_bot_turn_single_step(api):
    # Create game
    r = api.post(f"{BASE_URL}/api/game/new", json={"seed": 123, "player_name": "Mehmet"})
    assert r.status_code == 200
    data = r.json()
    state = data["state"]
    legal = data["legal_actions"]
    assert state["current_player_idx"] == 0
    # Human plays one action so it becomes a bot's turn
    action = legal[0]
    r2 = api.post(f"{BASE_URL}/api/game/move", json={"state": state, "action": action})
    assert r2.status_code == 200
    d2 = r2.json()
    assert d2["success"] is True
    state2 = d2["state"]
    # If it's now a bot's turn, run a single-step bot turn
    if state2["current_player_idx"] != 0:
        log_before = len(state2["log"])
        r3 = api.post(f"{BASE_URL}/api/game/bot-turn", json={"state": state2, "max_steps": 1})
        assert r3.status_code == 200
        d3 = r3.json()
        state3 = d3["state"]
        # exactly one bot acted: events_this_run should reflect log added by 1 action
        assert "last_actor_id" in d3
        assert d3["last_actor_id"] in (1, 2, 3)
        # Number of log entries appended must be small (1 action's events).
        # Different actions emit different counts; ensure < 8 so it's clearly one move.
        new_events = len(state3["log"]) - log_before
        assert 1 <= new_events <= 8, f"Expected ~1 action's events, got {new_events}"


def test_bot_turn_full_run(api):
    # Verify max_steps default runs through all bots until human's turn or game over
    r = api.post(f"{BASE_URL}/api/game/new", json={"seed": 999, "player_name": "X"})
    state = r.json()["state"]
    legal = r.json()["legal_actions"]
    r2 = api.post(f"{BASE_URL}/api/game/move", json={"state": state, "action": legal[0]})
    state2 = r2.json()["state"]
    if state2["current_player_idx"] != 0 and not state2["is_over"]:
        r3 = api.post(f"{BASE_URL}/api/game/bot-turn", json={"state": state2, "max_steps": 30})
        assert r3.status_code == 200
        s3 = r3.json()["state"]
        # Should be back to human or game over
        assert s3["current_player_idx"] == 0 or s3["is_over"]
