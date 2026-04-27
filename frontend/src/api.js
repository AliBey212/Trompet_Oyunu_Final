import axios from 'axios';

const BACKEND_URL = process.env.REACT_APP_BACKEND_URL;
const API = `${BACKEND_URL}/api`;

export async function newGame(playerName, seed) {
  const { data } = await axios.post(`${API}/game/new`, { player_name: playerName, seed });
  return data;
}

export async function makeMove(state, action) {
  const { data } = await axios.post(`${API}/game/move`, { state, action });
  return data;
}

export async function botTurn(state, maxSteps = 1) {
  const { data } = await axios.post(`${API}/game/bot-turn`, { state, max_steps: maxSteps });
  return data;
}

export async function saveStats(payload) {
  const { data } = await axios.post(`${API}/stats/save`, payload);
  return data;
}

export async function getLeaderboard() {
  const { data } = await axios.get(`${API}/stats/leaderboard`);
  return data;
}
