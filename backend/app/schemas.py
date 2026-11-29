"""Every JSON shape the API returns or accepts. The frontend's TypeScript types mirror these."""
from typing import Literal

from pydantic import BaseModel, Field


class Record(BaseModel):
    wins: int
    losses: int
    ties: int


class TeamOdds(BaseModel):
    """One row of the season dashboard."""
    team: str                       # abbreviation, e.g. "SEA"
    name: str                       # "Seattle Seahawks"
    conference: Literal["AFC", "NFC"]
    division: str                   # "NFC West"
    elo: float
    record: Record                  # games already played
    exp_wins: float
    win_dist: list[float]           # P(finishing with 0..17 wins); length 18
    p_division: float
    p_playoffs: float
    p_top_seed: float               # the 1 seed (first-round bye)
    p_conference: float             # wins the conference title (reaches the Super Bowl)
    p_super_bowl: float             # wins the Super Bowl
    qb: str | None = None           # projected starting quarterback
    qb_headshot: str | None = None  # URL of his photo
    qb_adj: float = 0.0             # Elo points the QB adds to (or takes from) the team's rating


class SeasonResponse(BaseModel):
    """GET /api/season (also the response of POST /api/whatif)."""
    season: int
    n_sims: int
    generated_at: str               # ISO timestamp
    games_played: int
    games_total: int
    teams: list[TeamOdds]
    trade_effects: list["TradeEffect"] = []     # only on what-if responses that include trades
    trade_deltas: dict[str, float] = {}         # team -> net Elo change from the trades


class GameView(BaseModel):
    """One game on a team's schedule, from that team's point of view."""
    game_id: str
    week: int
    opponent: str
    home: bool                      # False = road game (or neutral site, see `neutral`)
    neutral: bool
    played: bool
    p_win: float | None             # win probability for unplayed games
    result: Literal["W", "L", "T"] | None
    team_score: int | None
    opp_score: int | None
    kickoff: str | None = None      # UTC ISO time, e.g. "2026-11-29T18:00:00Z" (None in files written before it existed)


class TeamDetail(BaseModel):
    """GET /api/teams/{abbr}."""
    season: int
    odds: TeamOdds
    seed_dist: list[float]          # P(finishing as seed 1..7); the rest is "missed playoffs"
    p_divisional_round: float
    p_conference_round: float
    games: list[GameView]


class SeedProb(BaseModel):
    team: str
    prob: float


class SeedSlot(BaseModel):
    seed: int                       # 1..7
    teams: list[SeedProb]           # who could hold this seed, most likely first (prob >= 1%)


class BracketConference(BaseModel):
    conference: Literal["AFC", "NFC"]
    slots: list[SeedSlot]


class TeamAdvancement(BaseModel):
    """Chance of surviving each playoff round."""
    team: str
    conference: Literal["AFC", "NFC"]
    p_playoffs: float
    p_divisional_round: float       # reaches round 2 (includes the 1-seed bye)
    p_conference_round: float
    p_super_bowl_round: float
    p_champion: float


class BracketResponse(BaseModel):
    """GET /api/bracket."""
    season: int
    n_sims: int
    conferences: list[BracketConference]
    advancement: list[TeamAdvancement]


class GameOverride(BaseModel):
    game_id: str
    home_win: bool


class Trade(BaseModel):
    """Move one player from one team to another."""
    player_id: str
    from_team: str
    to_team: str


class TradeEffect(BaseModel):
    """What one trade did to the two teams' ratings (Elo points), so the page can show it."""
    player_id: str
    name: str
    position: str
    from_team: str
    to_team: str
    value: float                     # his estimated Elo value (a quarterback's is what he adds over a backup)


class TradeCandidate(BaseModel):
    """A player who can be traded, with his estimated Elo value to his team."""
    id: str
    name: str
    position: str
    headshot: str | None
    jersey: int | None
    value: float                     # Elo points his team would lose without him
    epa: float | None = None         # season EPA so far
    epa_per_game: float | None = None
    note: str                        # one line on what the number is based on


class WhatIfRequest(BaseModel):
    """POST /api/whatif: tweak the world, rerun a small live simulation."""
    rating_adjustments: dict[str, float] = {}   # team -> Elo points to add (negative = subtract)
    trades: list[Trade] = []
    game_overrides: list[GameOverride] = []     # force specific unplayed games
    n_sims: int = Field(2000, ge=200, le=5000)


class CalibrationBin(BaseModel):
    bin_low: float
    bin_high: float
    games: int
    predicted: float
    actual: float


class SeasonMetrics(BaseModel):
    season: int
    games: int
    brier: float
    log_loss: float
    accuracy: float


class WinTotalError(BaseModel):
    season: int
    mae: float                      # avg miss of preseason expected wins vs. actual wins
    baseline_mae: float             # same, if we guessed half the games for every team


class ModelBacktest(BaseModel):
    config: dict[str, float]
    games: int
    brier: float
    log_loss: float
    accuracy: float
    calibration: list[CalibrationBin]
    by_season: list[SeasonMetrics]
    win_total_error: list[WinTotalError]
    hfa_by_season: dict[str, float] | None = None   # home-field edge used in each test season (rolling models)


class TuningResult(BaseModel):
    k: float
    home_field: float
    regression: float
    train_brier: float


class LiveConfig(BaseModel):
    """The settings the live simulation uses (chosen by the backtest)."""
    k: float
    home_field: float
    season_regression: float
    qb: dict[str, float] | None = None


class BacktestResponse(BaseModel):
    """GET /api/backtest."""
    train_seasons: list[int]
    test_seasons: list[int]
    models: dict[str, ModelBacktest]
    tuning_top10: list[TuningResult]
    live: LiveConfig | None = None


# ---- Interactive simulation (live endpoints) ----

class SimGameResult(BaseModel):
    game_id: str
    week: int
    home: str
    away: str
    home_win: bool
    played: bool                    # True = real result, False = decided by this simulation


class SimStanding(BaseModel):
    team: str
    wins: int
    losses: int
    ties: int


class SimulatedSeason(BaseModel):
    """POST /api/sim/season: one randomly played-out season."""
    games: list[SimGameResult]
    standings: list[SimStanding]
    seeds: dict[str, list[str]]     # "AFC"/"NFC" -> 7 teams in seed order
    division_winners: list[str]


class PlayoffGameRequest(BaseModel):
    """POST /api/sim/game: roll one playoff game (or just ask for its odds with play=false)."""
    home: str
    away: str
    neutral: bool = False
    play: bool = True


class PlayoffGameResponse(BaseModel):
    home: str
    away: str
    p_home: float
    winner: str | None              # None when play=false
    home_score: int | None = None   # simulated final score (play=true only); the winner always has more
    away_score: int | None = None


# ---- Saved simulation inputs (written by precompute, read by live endpoints) ----

class StateGame(BaseModel):
    game_id: str
    week: int
    home_team: str
    away_team: str
    neutral: bool
    result: int | None              # home margin if played, else None


class SimState(BaseModel):
    season: int
    config: dict[str, float]        # Elo settings: k, home_field, season_regression
    ratings: dict[str, float]
    games: list[StateGame]


# ---- Rosters and player stats ----

class RosterPlayer(BaseModel):
    id: str                          # nflverse (gsis) id
    name: str
    position: str                    # QB RB WR TE OL DL LB DB K P LS
    jersey: int | None
    status: str                      # ACT (active), INA (inactive this week), RES (injured reserve)
    headshot: str | None
    age: int | None
    years_exp: int | None
    gp: int                          # games played so far
    proj_gp: float                   # projected games played by the end of the regular season
    avail: float                     # chance he plays in each remaining game
    avail_full: float = 0.9          # same, ignoring his injury status (used to replay a whole season)
    stats: dict[str, float]          # season totals so far (keys depend on position, see TeamRoster.columns)
    proj: dict[str, float]           # projected final totals
    rates: dict[str, float]          # per-game rates behind the projection
    epa: float | None = None         # skill players (QB RB WR TE): season EPA so far (passing, or rushing + receiving)
    epa_per_game: float | None = None
    elo_value: float | None = None   # Elo points he adds to his team versus a replacement (QB: measured; others: estimated from production)


class TeamRoster(BaseModel):
    """GET /api/teams/{abbr}/roster."""
    team: str
    season: int
    generated_at: str
    team_games_played: int
    games_remaining: int
    columns: dict[str, list[str]]    # stat keys to show, by position
    players: list[RosterPlayer]


class SimTeamRequest(BaseModel):
    team: str
    mode: Literal["rest", "full"] = "rest"   # rest: play out the remaining games; full: replay all games, ignoring results so far


class SimTeamGame(BaseModel):
    game_id: str
    week: int
    opponent: str
    home: bool
    neutral: bool
    p_win: float
    win: bool                        # this simulation's result
    played: bool = False             # full mode only: the game has really been played...
    actual_win: bool | None = None   # ...and this is how it really went (None if tied or unplayed)


class SimPlayerResult(BaseModel):
    id: str
    gp: int                          # games played in total, including simulated ones
    stats: dict[str, float]          # final totals: current + simulated rest of season


class SimTeamResult(BaseModel):
    """POST /api/sim/team: one simulated rest-of-season for a team and its players."""
    team: str
    games: list[SimTeamGame]
    players: list[SimPlayerResult]


# ---- League leaders and awards ----

class LeaderRow(BaseModel):
    id: str
    name: str
    team: str
    position: str
    headshot: str | None
    current: float                   # season total so far
    projected: float                 # projected final total
    p_lead: float                    # chance he finishes first in the league (from the simulations)


class AwardRow(BaseModel):
    id: str
    name: str
    team: str
    position: str
    headshot: str | None
    rookie: bool
    prob: float                      # chance he wins the award across the simulated seasons
    proj: dict[str, float]           # his projected final stat line


class LeadersResponse(BaseModel):
    """GET /api/leaders."""
    season: int
    generated_at: str
    n_sims: int
    leaders: dict[str, list[LeaderRow]]   # category -> top players by projected total
    awards: dict[str, list[AwardRow]]     # mvp, opoty, dpoty, oroy, droy -> most likely winners


class DriveEvent(BaseModel):
    """One drive of a played game (real play-by-play). `side` is the team the drive belongs to: the team with the ball, or
    the team that scored for a defensive touchdown or safety."""
    side: Literal["home", "away"]
    kind: Literal["TD", "FG", "MISSED_FG", "PUNT", "INT", "FUMBLE", "DOWNS", "SAFETY"]
    pts: int
    q: int                          # quarter, 5 = overtime
    how: Literal["pick", "fumble", "return"] | None = None   # how a defensive touchdown happened


class GameDrives(BaseModel):
    game_id: str
    drives: list[DriveEvent]


class TeamDrives(BaseModel):
    """GET /api/teams/{abbr}/drives: real drives for each of the team's played games that have them (others are left out)."""
    games: dict[str, list[DriveEvent]]


class ScoreGame(BaseModel):
    """One game on the scores page (GET /api/games)."""
    game_id: str
    week: int
    kickoff: str | None             # UTC ISO time
    home: str
    away: str
    neutral: bool
    played: bool
    home_score: int | None
    away_score: int | None
    overtime: bool
    p_home: float                   # model P(home wins): before kickoff for played games, current for the rest
    espn_id: str | None = None      # for matching live scores


class GamesResponse(BaseModel):
    """GET /api/games: the whole regular season, for the scores page."""
    season: int
    current_week: int               # first week that still has an unplayed game (the last week once all are played)
    games: list[ScoreGame]


class LiveGame(BaseModel):
    """A game in progress (or just finished / about to start) from the live scoreboard feed."""
    game_id: str | None             # our game id; None if it couldn't be matched
    espn_id: str
    home: str
    away: str
    state: Literal["pre", "in", "post"]
    home_score: int
    away_score: int
    period: int                     # 1-4, 5 = overtime
    clock: str
    detail: str                     # "Q3 4:12", "Halftime", "Final/OT"
    possession: str | None
    down_distance: str | None
    red_zone: bool
    p_home_pre: float | None        # model's pregame P(home wins)
    p_home_live: float | None       # in-game P(home wins), from engine/live.py
    home_record: str | None = None  # "8-2", as of now
    away_record: str | None = None
    broadcast: str | None = None
    venue: str | None = None
    home_lines: list[int] = []      # points by quarter (5th = overtime)
    away_lines: list[int] = []
    leaders: list["GameLeader"] = []


class GameLeader(BaseModel):
    category: Literal["PASS", "RUSH", "REC"]
    name: str
    team: str | None
    line: str                       # "21/27, 194 YDS, 3 TD, 1 INT"
    headshot: str | None = None


class LiveResponse(BaseModel):
    """GET /api/live."""
    source: Literal["espn", "demo", "unavailable"]
    fetched_at: str | None          # when the scoreboard was last fetched (UTC ISO)
    week: int | None
    games: list[LiveGame]


class TeamStatRow(BaseModel):
    label: str
    home: str | None
    away: str | None


class BoxRow(BaseModel):
    name: str
    id: str
    headshot: str | None
    stats: list[str]


class BoxCategory(BaseModel):
    key: str                        # "passing", "rushing", ...
    title: str
    labels: list[str]
    rows: list[BoxRow]
    totals: list[str] | None


class ScoringPlay(BaseModel):
    period: int
    clock: str
    clock_seconds: float
    team: str
    type: str                       # "TD", "FG", "SF", ...
    text: str
    home_score: int
    away_score: int


class WinProbPoint(BaseModel):
    t: float                        # game minutes elapsed (60 = end of regulation)
    p: float                        # model P(home wins)
    home: int
    away: int


class GameDetail(BaseModel):
    """GET /api/games/{game_id}/detail: the expanded game on the scores page (engine/gamedetail.py)."""
    game_id: str
    home: str
    away: str
    available: bool                 # False if the detail feed couldn't be reached (the rest is then empty)
    state: Literal["pre", "in", "post"] = "pre"
    period: int = 0
    clock: str = ""
    detail: str = ""
    home_lines: list[int] = []
    away_lines: list[int] = []
    home_score: int = 0
    away_score: int = 0
    team_stats: list[TeamStatRow] = []
    home_box: list[BoxCategory] = []
    away_box: list[BoxCategory] = []
    scoring: list[ScoringPlay] = []
    win_prob: list[WinProbPoint] = []
    venue: str | None = None
    attendance: int | None = None
    weather: str | None = None
    broadcast: str | None = None


class NewsArticle(BaseModel):
    """One story in a team's news feed (engine/news.py)."""
    id: str
    headline: str
    description: str | None
    published: str | None           # UTC ISO time
    url: str                        # the full story (on the outlet's site)
    source: str                     # outlet: "ESPN", "Commanders.com", "Hogs Haven", ...
    image: str | None
    kind: Literal["story", "video", "recap", "preview"]
    byline: str | None
    premium: bool                   # ESPN+ only (ESPN stories)
    teams: list[str]                # NFL teams the story is about
    team_story: bool                # about this team (not a league-wide piece)


class NewsSource(BaseModel):
    name: str                       # "ESPN", "Google News", "Commanders.com"
    ok: bool                        # answered on the last try


class NewsResponse(BaseModel):
    """GET /api/news?team=WAS: the team's news merged from several sources (engine/news.py)."""
    team: str
    available: bool                 # False if no source could be reached
    fetched_at: str | None
    sources: list[NewsSource] = []
    articles: list[NewsArticle]


class NewsStory(BaseModel):
    """GET /api/news/story?team=WAS&id=...: what the in-site story view needs beyond the feed entry."""
    id: str
    url: str
    source: str
    embeddable: bool                # the outlet lets its page be shown inside our site (X-Frame-Options / CSP)
    summary: str | None             # AI summary in our own words (engine/summary.py), labeled as such on the page
    summary_status: Literal["ok", "off", "unavailable", "google"]
    # ok: summary present; off: no API key configured; unavailable: page couldn't be read, not an article (video,
    # paywall), or the summarizer failed; google: a Google News link, whose real page we can't reach
    summary_model: str | None = None
