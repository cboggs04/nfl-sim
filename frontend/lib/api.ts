// The ONLY place the frontend talks to the backend. Components import from here.
import type { BacktestResponse, GameDetail, GamesResponse, LiveResponse, NewsResponse, NewsStory, BracketResponse, LeadersResponse, SimTeamResult, TeamRoster, PlayoffGameResponse, SeasonResponse, SimulatedSeason, TeamDetail, TeamDrives, TradeCandidate, WhatIfRequest } from "./types";

const BASE = process.env.NEXT_PUBLIC_API_URL ?? "http://localhost:8000";
// Set NEXT_PUBLIC_USE_MOCK=1 to build the UI without the API running.
const USE_MOCK = process.env.NEXT_PUBLIC_USE_MOCK === "1";

async function get<T>(path: string): Promise<T> {
  const res = await fetch(`${BASE}${path}`, { cache: "no-store" });
  if (!res.ok) throw new Error(`API ${path} failed with status ${res.status}`);
  return res.json() as Promise<T>;
}

// Mock files are imported lazily so they never end up in the browser bundle.
export async function getSeason(): Promise<SeasonResponse> {
  if (USE_MOCK) return (await import("./mock/season.json")).default as unknown as SeasonResponse;
  return get<SeasonResponse>("/api/season");
}

/** Returns null if the team abbreviation doesn't exist. */
export async function getTeam(abbr: string): Promise<TeamDetail | null> {
  if (USE_MOCK) {
    const teams = (await import("./mock/teams.json")).default as unknown as Record<string, TeamDetail>;
    return teams[abbr.toUpperCase()] ?? null;
  }
  const res = await fetch(`${BASE}/api/teams/${encodeURIComponent(abbr)}`, { cache: "no-store" });
  if (res.status === 404) return null;
  if (!res.ok) throw new Error(`API /api/teams/${abbr} failed with status ${res.status}`);
  return res.json() as Promise<TeamDetail>;
}

/** How accurate the model has been on past seasons it was never tuned on. */
export async function getBacktest(): Promise<BacktestResponse> {
  if (USE_MOCK) throw new Error("The backtest page needs the API running (turn off NEXT_PUBLIC_USE_MOCK).");
  return get<BacktestResponse>("/api/backtest");
}

/** How likely each team is to land each playoff seed. Null in mock mode. */
export async function getBracket(): Promise<BracketResponse | null> {
  if (USE_MOCK) return null;
  return get<BracketResponse>("/api/bracket");
}

/** League stat leaders and projected award winners. Null in mock mode. */
export async function getLeaders(): Promise<LeadersResponse | null> {
  if (USE_MOCK) return null;
  return get<LeadersResponse>("/api/leaders");
}

/** Every player on a team with current and projected stats. Null if the team doesn't exist. */
export async function getRoster(abbr: string): Promise<TeamRoster | null> {
  if (USE_MOCK) return null;
  const res = await fetch(`${BASE}/api/teams/${encodeURIComponent(abbr)}/roster`, { cache: "no-store" });
  if (res.status === 404) return null;
  if (!res.ok) throw new Error(`API /api/teams/${abbr}/roster failed with status ${res.status}`);
  return res.json() as Promise<TeamRoster>;
}

/** Real drives for the team's played games (a game without data is simply left out). */
export async function getTeamDrives(abbr: string): Promise<TeamDrives> {
  if (USE_MOCK) return { games: {} };
  const res = await fetch(`${BASE}/api/teams/${encodeURIComponent(abbr)}/drives`, { cache: "no-store" });
  if (!res.ok) return { games: {} };
  return res.json() as Promise<TeamDrives>;
}

async function post<T>(path: string, body?: unknown): Promise<T> {
  if (USE_MOCK) throw new Error("This feature needs the API running (turn off NEXT_PUBLIC_USE_MOCK).");
  const res = await fetch(`${BASE}${path}`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: body === undefined ? undefined : JSON.stringify(body),
  });
  if (!res.ok) throw new Error(`API ${path} failed with status ${res.status}`);
  return res.json() as Promise<T>;
}

/** Randomly play out the rest of the regular season once; returns final records and playoff seeds. */
export const simulateSeason = () => post<SimulatedSeason>("/api/sim/season");

/** Roll one playoff game. With play=false it only returns the win probability. */
export const rollGame = (home: string, away: string, neutral: boolean, play = true) =>
  post<PlayoffGameResponse>("/api/sim/game", { home, away, neutral, play });

/** Re-run the season simulation with changed team ratings and/or forced game results (~1 second). */
/** A team's players who can be traded, with the Elo value the model puts on each. */
export async function getTradeCandidates(abbr: string): Promise<TradeCandidate[]> {
  if (USE_MOCK) return [];
  return get<TradeCandidate[]>(`/api/trade/${encodeURIComponent(abbr)}/players`);
}

export const runWhatIf = (req: WhatIfRequest) => post<SeasonResponse>("/api/whatif", req);

/** Simulate one team's season: its game results and every player's resulting stats. "rest" plays out the remaining games; "full" replays all of them, ignoring results so far. */
export const simulateTeam = (team: string, mode: "rest" | "full" = "rest") => post<SimTeamResult>("/api/sim/team", { team, mode });

/** Every regular-season game: results, kickoff times and the model's win probability (the scores page). */
export async function getGames(): Promise<GamesResponse> {
  if (USE_MOCK) throw new Error("The scores page needs the API running (turn off NEXT_PUBLIC_USE_MOCK).");
  return get<GamesResponse>("/api/games");
}

/** Games on the live scoreboard right now, with in-game win probability. demo=true: a made-up, sped-up week for presenting. Called from the browser. */
export async function getLive(demo = false, week?: number): Promise<LiveResponse> {
  if (USE_MOCK) return { source: "unavailable", fetched_at: null, week: null, games: [] };
  const q = new URLSearchParams();
  if (demo) q.set("demo", "1");
  if (week != null) q.set("week", String(week));
  return get<LiveResponse>(`/api/live${q.size ? `?${q}` : ""}`);
}

/** One game's line score, team stats, player box score, scoring plays and model win probability. Called from the browser. */
export async function getGameDetail(gameId: string): Promise<GameDetail> {
  if (USE_MOCK) throw new Error("Game details need the API running (turn off NEXT_PUBLIC_USE_MOCK).");
  return get<GameDetail>(`/api/games/${encodeURIComponent(gameId)}/detail`);
}

/** A team's latest news merged from ESPN, Google News and its own site, newest first. Called from the browser. */
export async function getNews(team: string): Promise<NewsResponse> {
  if (USE_MOCK) return { team, available: false, fetched_at: null, sources: [], articles: [] };
  return get<NewsResponse>(`/api/news?team=${encodeURIComponent(team)}`);
}

/** One feed story: can the outlet's page be embedded, plus an AI summary (written on first open, then cached). Browser only. */
export async function getStory(team: string, id: string): Promise<NewsStory> {
  if (USE_MOCK) throw new Error("Stories need the API running (turn off NEXT_PUBLIC_USE_MOCK).");
  return get<NewsStory>(`/api/news/story?team=${encodeURIComponent(team)}&id=${encodeURIComponent(id)}`);
}
