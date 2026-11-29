// TypeScript mirror of backend/app/schemas.py. Keep the two in sync by hand.

export type Conference = "AFC" | "NFC";

export interface TeamRecord {
  wins: number;
  losses: number;
  ties: number;
}

export interface TeamOdds {
  team: string;
  name: string;
  conference: Conference;
  division: string;
  elo: number;
  record: TeamRecord;
  exp_wins: number;
  win_dist: number[]; // P(0..17 wins)
  p_division: number;
  p_playoffs: number;
  p_top_seed: number;
  p_conference: number;
  p_super_bowl: number;
  qb?: string | null; // projected starting quarterback
  qb_headshot?: string | null; // his photo
  qb_adj?: number; // Elo points the QB adds to (or takes from) the team rating
}

export interface SeasonResponse {
  season: number;
  n_sims: number;
  generated_at: string;
  games_played: number;
  games_total: number;
  teams: TeamOdds[];
  trade_effects?: TradeEffect[]; // on what-if responses that included trades
  trade_deltas?: Record<string, number>; // team -> net Elo change from the trades
}

export interface GameView {
  game_id: string;
  week: number;
  opponent: string;
  home: boolean;
  neutral: boolean;
  played: boolean;
  p_win: number | null; // only for games not yet played
  result: "W" | "L" | "T" | null;
  team_score: number | null;
  opp_score: number | null;
  kickoff?: string | null; // UTC ISO time
}

export interface TeamDetail {
  season: number;
  odds: TeamOdds;
  seed_dist: number[]; // P(seed 1..7); the remainder is "missed playoffs"
  p_divisional_round: number;
  p_conference_round: number;
  games: GameView[];
}

export interface SimGameResult {
  game_id: string;
  week: number;
  home: string;
  away: string;
  home_win: boolean;
  played: boolean; // true = real result, false = decided by this simulation
}

export interface SimStanding {
  team: string;
  wins: number;
  losses: number;
  ties: number;
}

export interface SimulatedSeason {
  games: SimGameResult[];
  standings: SimStanding[];
  seeds: Record<Conference, string[]>; // 7 teams per conference, in seed order
  division_winners: string[];
}

export interface PlayoffGameResponse {
  home: string;
  away: string;
  p_home: number;
  winner: string | null; // null when only the odds were requested
  home_score?: number | null; // simulated final score (when the game was played); the winner always has more
  away_score?: number | null;
}

export interface Trade {
  player_id: string;
  from_team: string;
  to_team: string;
}

export interface TradeEffect {
  player_id: string;
  name: string;
  position: string;
  from_team: string;
  to_team: string;
  value: number; // his estimated Elo value
}

export interface TradeCandidate {
  id: string;
  name: string;
  position: string;
  headshot: string | null;
  jersey: number | null;
  value: number; // estimated Elo value to his team
  epa: number | null; // season EPA so far (skill players)
  epa_per_game: number | null;
  note: string;
}

export interface WhatIfRequest {
  trades?: Trade[]; // players moved between teams
  rating_adjustments: Record<string, number>; // team -> Elo points added (negative = subtracted)
  game_overrides: { game_id: string; home_win: boolean }[]; // forced results for unplayed games
  n_sims: number;
}

export interface CalibrationBin {
  bin_low: number;
  bin_high: number;
  games: number;
  predicted: number; // average model P(home win) in this bucket
  actual: number; // share of those games the home team really won
}

export interface SeasonMetrics {
  season: number;
  games: number;
  brier: number;
  log_loss: number;
  accuracy: number;
}

export interface WinTotalError {
  season: number;
  mae: number; // average miss of preseason expected wins vs actual wins
  baseline_mae: number; // same, guessing the league average for every team
}

export interface ModelBacktest {
  config: Record<string, number>;
  games: number;
  brier: number;
  log_loss: number;
  accuracy: number;
  calibration: CalibrationBin[];
  by_season: SeasonMetrics[];
  win_total_error: WinTotalError[];
  hfa_by_season?: Record<string, number> | null; // home-field edge used each test season (rolling models)
}

export interface TuningResult {
  k: number;
  home_field: number;
  regression: number;
  train_brier: number;
}

export interface BacktestResponse {
  train_seasons: number[]; // [first, last]
  test_seasons: number[]; // [first, last]
  models: Record<string, ModelBacktest>;
  tuning_top10: TuningResult[];
  live?: { k: number; home_field: number; season_regression: number; qb?: Record<string, number> | null } | null;
}

export interface RosterPlayer {
  id: string;
  name: string;
  position: string; // QB RB WR TE OL DL LB DB K P LS
  jersey: number | null;
  status: string; // ACT, INA (inactive), RES (injured reserve)
  headshot: string | null;
  age: number | null;
  years_exp: number | null;
  gp: number; // games played so far
  proj_gp: number;
  avail: number; // chance he plays each remaining game
  avail_full?: number; // same, ignoring his injury status
  epa?: number | null; // skill players (QB RB WR TE): season EPA so far
  epa_per_game?: number | null;
  elo_value?: number | null; // Elo points he adds to his team versus a replacement
  stats: Record<string, number>; // season totals so far
  proj: Record<string, number>; // projected final totals
  rates: Record<string, number>; // per-game rates behind the projection
}

export interface TeamRoster {
  team: string;
  season: number;
  generated_at: string;
  team_games_played: number;
  games_remaining: number;
  columns: Record<string, string[]>; // stat keys to show, by position
  players: RosterPlayer[];
}

export interface SimTeamGame {
  game_id: string;
  week: number;
  opponent: string;
  home: boolean;
  neutral: boolean;
  p_win: number;
  win: boolean;
  played?: boolean; // full-season mode: this game has really been played...
  actual_win?: boolean | null; // ...and this is how it really went
}

export interface SimTeamResult {
  team: string;
  games: SimTeamGame[];
  players: { id: string; gp: number; stats: Record<string, number> }[]; // final simulated totals
}

export interface LeaderRow {
  id: string;
  name: string;
  team: string;
  position: string;
  headshot: string | null;
  current: number; // season total so far
  projected: number; // projected final total
  p_lead: number; // chance he finishes first in the league
}

export interface AwardRow {
  id: string;
  name: string;
  team: string;
  position: string;
  headshot: string | null;
  rookie: boolean;
  prob: number; // chance he wins the award across the simulated seasons
  proj: Record<string, number>; // projected final stat line
}

export interface LeadersResponse {
  season: number;
  generated_at: string;
  n_sims: number;
  leaders: Record<string, LeaderRow[]>; // category -> top players by projected total
  awards: Record<string, AwardRow[]>; // mvp, opoty, dpoty, oroy, droy -> most likely winners
}

export interface SeedProb {
  team: string;
  prob: number;
}

export interface SeedSlot {
  seed: number; // 1-7
  teams: SeedProb[]; // most likely holders, best first
}

export interface BracketResponse {
  season: number;
  n_sims: number;
  conferences: { conference: Conference; slots: SeedSlot[] }[];
}

/** One drive of a played game (real play-by-play). `side` is the team the drive belongs to. */
export interface DriveEvent {
  side: "home" | "away";
  kind: "TD" | "FG" | "MISSED_FG" | "PUNT" | "INT" | "FUMBLE" | "DOWNS" | "SAFETY";
  pts: number;
  q: number; // quarter, 5 = overtime
  how?: "pick" | "fumble" | "return" | null;
}

export interface TeamDrives {
  games: Record<string, DriveEvent[]>;
}

/** One game on the scores page (GET /api/games). */
export interface ScoreGame {
  game_id: string;
  week: number;
  kickoff: string | null; // UTC ISO time
  home: string;
  away: string;
  neutral: boolean;
  played: boolean;
  home_score: number | null;
  away_score: number | null;
  overtime: boolean;
  p_home: number; // model P(home wins): pregame for played games, current for the rest
  espn_id?: string | null;
}

export interface GamesResponse {
  season: number;
  current_week: number;
  games: ScoreGame[];
}

/** A game from the live scoreboard (GET /api/live). */
export interface LiveGame {
  game_id: string | null;
  espn_id: string;
  home: string;
  away: string;
  state: "pre" | "in" | "post";
  home_score: number;
  away_score: number;
  period: number; // 5 = overtime
  clock: string;
  detail: string; // "Q3 4:12", "Halftime", "Final/OT"
  possession: string | null;
  down_distance: string | null;
  red_zone: boolean;
  p_home_pre: number | null;
  p_home_live: number | null;
  home_record?: string | null; // "8-2", as of now
  away_record?: string | null;
  broadcast?: string | null;
  venue?: string | null;
  home_lines?: number[]; // points by quarter (5th = overtime)
  away_lines?: number[];
  leaders?: GameLeader[];
}

export interface GameLeader {
  category: "PASS" | "RUSH" | "REC";
  name: string;
  team: string | null;
  line: string; // "21/27, 194 YDS, 3 TD, 1 INT"
  headshot: string | null;
}

export interface LiveResponse {
  source: "espn" | "demo" | "unavailable";
  fetched_at: string | null;
  week: number | null;
  games: LiveGame[];
}

export interface BoxCategory {
  key: string;
  title: string;
  labels: string[];
  rows: { name: string; id: string; headshot: string | null; stats: string[] }[];
  totals: string[] | null;
}

export interface ScoringPlay {
  period: number;
  clock: string;
  clock_seconds: number;
  team: string;
  type: string; // "TD", "FG", ...
  text: string;
  home_score: number;
  away_score: number;
}

/** GET /api/games/{game_id}/detail: the expanded game on the scores page. */
export interface GameDetail {
  game_id: string;
  home: string;
  away: string;
  available: boolean; // false if the detail feed couldn't be reached
  state: "pre" | "in" | "post";
  period: number;
  clock: string;
  detail: string;
  home_lines: number[];
  away_lines: number[];
  home_score: number;
  away_score: number;
  team_stats: { label: string; home: string | null; away: string | null }[];
  home_box: BoxCategory[];
  away_box: BoxCategory[];
  scoring: ScoringPlay[];
  win_prob: { t: number; p: number; home: number; away: number }[]; // t = game minutes, p = model P(home wins)
  venue: string | null;
  attendance: number | null;
  weather: string | null;
  broadcast: string | null;
}

/** One story in a team's news feed. */
export interface NewsArticle {
  id: string;
  headline: string;
  description: string | null;
  published: string | null; // UTC ISO
  url: string; // the full story, on the outlet's site
  source: string; // outlet: "ESPN", "commanders.com", "Hogs Haven", ...
  image: string | null;
  kind: "story" | "video" | "recap" | "preview";
  byline: string | null;
  premium: boolean; // ESPN+ only
  teams: string[];
  team_story: boolean; // about this team, not a league-wide piece
}

/** GET /api/news?team=WAS: merged from ESPN, Google News and the team's own site. */
export interface NewsResponse {
  team: string;
  available: boolean; // false if no source answered
  fetched_at: string | null;
  sources: { name: string; ok: boolean }[];
  articles: NewsArticle[];
}

/** GET /api/news/story: what the in-site story view needs beyond the feed entry. */
export interface NewsStory {
  id: string;
  url: string;
  source: string;
  embeddable: boolean; // the outlet lets its page be shown inside our site
  summary: string | null; // AI summary in our own words
  summary_status: "ok" | "off" | "unavailable" | "google";
  summary_model: string | null;
}
