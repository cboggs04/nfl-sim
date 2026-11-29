"use client";

import Image from "next/image";
import Link from "next/link";
import { useEffect, useState } from "react";
import { LiveDot } from "@/components/LiveSchedule";
import { pct } from "@/components/ProbCell";
import StoryView from "@/components/StoryView";
import { combine } from "@/components/scoreParts";
import TeamLogo from "@/components/TeamLogo";
import { getNews } from "@/lib/api";
import { setFavoriteTeam, useFavoriteTeam } from "@/lib/favorite";
import { teamInfo } from "@/lib/teams";
import { kickoffShort } from "@/lib/time";
import type { NewsArticle, NewsResponse, ScoreGame, TeamOdds } from "@/lib/types";
import { liveStatus, useLive } from "@/lib/useLive";

const NEWS_REFRESH = 5 * 60_000; // the API caches each team's feed for 5 minutes
const DIVISIONS = ["AFC East", "AFC North", "AFC South", "AFC West", "NFC East", "NFC North", "NFC South", "NFC West"];
const nickname = (abbr: string) => teamInfo(abbr).name.split(" ").pop() ?? abbr;
const rec = (o: TeamOdds) => `${o.record.wins}-${o.record.losses}${o.record.ties ? `-${o.record.ties}` : ""}`;

/** "My team": pick a favorite team (remembered in this browser), then see its odds, next game and live news feed. */
export default function MyTeam({ teams, games }: { teams: TeamOdds[]; games: ScoreGame[] }) {
  const favorite = useFavoriteTeam();
  const [picking, setPicking] = useState(false);
  const odds = Object.fromEntries(teams.map((t) => [t.team, t]));

  if (favorite === undefined) return <div className="h-64 animate-pulse rounded-lg bg-panel-2" aria-label="Loading" />;
  const team = favorite && odds[favorite] ? favorite : null;
  if (!team || picking) {
    return (
      <TeamPicker
        teams={teams}
        current={team}
        onPick={(t) => {
          setFavoriteTeam(t);
          setPicking(false);
          window.scrollTo({ top: 0 });
        }}
        onCancel={team ? () => setPicking(false) : undefined}
      />
    );
  }
  return <Hub key={team} team={odds[team]} games={games} onChange={() => setPicking(true)} />;
}

// ---------- picking a team ----------

function TeamPicker({ teams, current, onPick, onCancel }: { teams: TeamOdds[]; current: string | null; onPick: (t: string) => void; onCancel?: () => void }) {
  return (
    <section aria-label="Pick your team">
      <div className="mb-4 flex flex-wrap items-end justify-between gap-2">
        <div>
          <h2 className="font-display text-3xl text-strong">Pick your team</h2>
          <p className="text-sm text-muted">We&apos;ll remember it on this device. You can change it any time.</p>
        </div>
        {onCancel && (
          <button onClick={onCancel} className="text-sm font-semibold text-accent-ink hover:underline">
            Cancel
          </button>
        )}
      </div>
      <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
        {DIVISIONS.map((div) => (
          <div key={div} className="panel-flat p-3">
            <h3 className="mb-2 text-xs font-semibold tracking-widest text-muted uppercase">{div}</h3>
            <ul className="grid grid-cols-2 gap-1.5 sm:grid-cols-1">
              {teams
                .filter((t) => t.division === div)
                .sort((a, b) => a.name.localeCompare(b.name))
                .map((t) => (
                  <li key={t.team}>
                    <button
                      onClick={() => onPick(t.team)}
                      aria-pressed={current === t.team}
                      className={`flex w-full items-center gap-2.5 rounded-md px-2 py-1.5 text-left text-sm font-semibold hover:bg-hover ${
                        current === t.team ? "bg-accent/12 text-accent-ink ring-1 ring-accent/40" : "text-strong"
                      }`}
                    >
                      <TeamLogo abbr={t.team} size={28} />
                      <span className="truncate">
                        <span className="sm:hidden">{nickname(t.team)}</span>
                        <span className="hidden sm:inline">{t.name}</span>
                      </span>
                    </button>
                  </li>
                ))}
            </ul>
          </div>
        ))}
      </div>
    </section>
  );
}

// ---------- the team's hub ----------

function Stat({ label, value }: { label: string; value: string }) {
  return (
    <div className="bg-black/30 px-3 py-2 text-center">
      <div className="font-display text-2xl text-white tabular-nums sm:text-3xl">{value}</div>
      <div className="text-[11px] font-semibold tracking-wider text-white/75 uppercase">{label}</div>
    </div>
  );
}

function Hub({ team, games, onChange }: { team: TeamOdds; games: ScoreGame[]; onChange: () => void }) {
  const info = teamInfo(team.team);
  const mine = games.filter((g) => g.home === team.team || g.away === team.team).sort((a, b) => a.week - b.week);
  const next = mine.find((g) => !g.played) ?? null;
  const last = [...mine].reverse().find((g) => g.played) ?? null;

  return (
    <>
      <header
        className="panel relative overflow-hidden"
        style={{ backgroundColor: "var(--card-end)", backgroundImage: `linear-gradient(120deg, ${info.primary}ee 0%, ${info.primary}66 50%, var(--card-end) 100%)` }}
      >
        <div className="relative flex flex-col gap-5 p-5 sm:flex-row sm:items-center sm:justify-between sm:p-7">
          <div className="flex items-center gap-4">
            <TeamLogo abbr={team.team} size={88} />
            <div>
              <div className="text-xs font-semibold tracking-[0.25em] text-white/80 uppercase">{team.division}</div>
              <h2 className="font-display text-4xl leading-none text-white [text-shadow:0_3px_14px_rgba(0,0,0,.5)] sm:text-5xl">{team.name}</h2>
              <div className="mt-2 flex flex-wrap items-center gap-2">
                <span className="font-display bg-black/45 px-3 py-0.5 text-2xl text-white tabular-nums">{rec(team)}</span>
                <Link href={`/teams/${team.team}`} className="bg-white px-3 py-1 text-sm font-semibold text-black hover:bg-white/90">
                  Team page →
                </Link>
                <button onClick={onChange} className="bg-black/35 px-3 py-1 text-sm font-semibold text-white ring-1 ring-white/30 hover:bg-black/50">
                  Change team
                </button>
              </div>
            </div>
          </div>
          <div className="grid grid-cols-3 gap-1.5">
            <Stat label="Playoffs" value={pct(team.p_playoffs)} />
            <Stat label="Division" value={pct(team.p_division)} />
            <Stat label="Super Bowl" value={pct(team.p_super_bowl)} />
          </div>
        </div>
      </header>

      <div className="mt-6 grid gap-6 lg:grid-cols-3">
        <div className="flex min-w-0 flex-col gap-4 lg:order-2">
          {next && <GameCard title="Next game" game={next} team={team.team} />}
          {last && <GameCard title="Last game" game={last} team={team.team} />}
        </div>
        <div className="min-w-0 lg:order-1 lg:col-span-2">
          <NewsFeed team={team.team} />
        </div>
      </div>
    </>
  );
}

function GameCard({ title, game, team }: { title: string; game: ScoreGame; team: string }) {
  const live = useLive([game.played ? null : game.kickoff], !game.played);
  const s = combine(game, live.games[game.game_id]);
  const home = game.home === team;
  const opp = home ? game.away : game.home;
  const us = home ? s.homeScore : s.awayScore;
  const them = home ? s.awayScore : s.homeScore;
  const pUs = home ? s.pHome : 1 - s.pHome;
  const result = s.status === "final" && us != null && them != null ? (us > them ? "W" : us < them ? "L" : "T") : null;
  return (
    <Link href={`/scores/${game.game_id}`} className={`panel block p-4 hover:bg-hover ${s.status === "live" ? "ring-1 ring-bad/40" : ""}`}>
      <div className="flex items-center justify-between text-xs font-semibold tracking-widest text-muted uppercase">
        <span>{s.status === "live" ? "Live now" : title}</span>
        <span>Week {game.week}</span>
      </div>
      <div className="mt-3 flex items-center gap-3">
        <span className="w-5 text-center text-sm text-muted">{home || game.neutral ? "vs" : "@"}</span>
        <TeamLogo abbr={opp} size={40} />
        <div className="min-w-0 flex-1">
          <div className="truncate font-semibold text-strong">{teamInfo(opp).name}</div>
          <div className="text-xs text-muted">
            {s.status === "live" && s.feed ? (
              <span className="inline-flex items-center gap-1.5 font-semibold text-bad-ink">
                <LiveDot /> {liveStatus(s.feed)}
              </span>
            ) : s.status === "final" ? (
              "Final"
            ) : game.kickoff ? (
              kickoffShort(game.kickoff)
            ) : (
              "Time TBD"
            )}
          </div>
        </div>
        {s.status === "upcoming" ? (
          <div className="text-right">
            <div className="font-display text-3xl text-strong tabular-nums">{pct(pUs)}</div>
            <div className="text-[11px] text-muted">to win</div>
          </div>
        ) : (
          <div className="flex items-center gap-2">
            {result && (
              <span className={`font-display inline-flex h-8 w-8 items-center justify-center rounded text-lg text-white ${result === "W" ? "bg-good" : result === "L" ? "bg-bad" : "bg-zinc-500"}`}>
                {result}
              </span>
            )}
            <span className="font-display text-3xl whitespace-nowrap text-strong tabular-nums">
              {us}–{them}
            </span>
          </div>
        )}
      </div>
    </Link>
  );
}

// ---------- news ----------

function timeAgo(iso: string | null, now: number) {
  if (!iso) return "";
  const m = Math.max(0, Math.round((now - Date.parse(iso)) / 60_000));
  if (m < 1) return "just now";
  if (m < 60) return `${m}m ago`;
  const h = Math.round(m / 60);
  if (h < 24) return `${h}h ago`;
  const d = Math.round(h / 24);
  return d === 1 ? "yesterday" : `${d} days ago`;
}

const KIND_LABEL: Record<NewsArticle["kind"], string | null> = { story: null, video: "Video", recap: "Recap", preview: "Preview" };

function NewsFeed({ team }: { team: string }) {
  const [news, setNews] = useState<NewsResponse | null>(null);
  const [failed, setFailed] = useState(false);
  const [showLeague, setShowLeague] = useState(false);
  const [showAll, setShowAll] = useState(false);
  const [filter, setFilter] = useState<"all" | "espn" | "site" | "other">("all");
  const [open, setOpen] = useState<NewsArticle | null>(null);
  const [now, setNow] = useState(() => Date.now());

  useEffect(() => {
    let stopped = false;
    let timer: ReturnType<typeof setTimeout> | undefined;
    async function load() {
      if (document.hidden) return; // picked up again on visibilitychange
      try {
        const res = await getNews(team);
        if (stopped) return;
        setNews(res);
        setFailed(!res.available);
      } catch {
        if (!stopped) setFailed(true);
      }
      if (!stopped) {
        setNow(Date.now());
        clearTimeout(timer);
        timer = setTimeout(load, NEWS_REFRESH);
      }
    }
    const onVisible = () => {
      if (!document.hidden) load();
    };
    document.addEventListener("visibilitychange", onVisible);
    load();
    return () => {
      stopped = true;
      clearTimeout(timer);
      document.removeEventListener("visibilitychange", onVisible);
    };
  }, [team]);

  const nick = nickname(team);
  const site = news?.sources[1]?.name ?? "team site"; // the team's own site ("commanders.com")
  const group = (a: NewsArticle) => (a.source === "ESPN" ? "espn" : a.source === site ? "site" : "other");
  const allMine = news?.articles.filter((a) => a.team_story) ?? [];
  const counts = { all: allMine.length, espn: 0, site: 0, other: 0 };
  for (const a of allMine) counts[group(a)]++;
  const filtered = filter === "all" ? allMine : allMine.filter((a) => group(a) === filter);
  const mine = showAll ? filtered : filtered.slice(0, 20);
  const league = news?.articles.filter((a) => !a.team_story) ?? [];
  const down = news?.sources.filter((x) => !x.ok).map((x) => x.name) ?? [];
  const outlets = [...new Set(allMine.map((a) => a.source))];
  const filters: { key: typeof filter; label: string }[] = [
    { key: "all", label: "All" },
    { key: "espn", label: "ESPN" },
    { key: "site", label: site },
    { key: "other", label: "Other outlets" },
  ];

  return (
    <section aria-labelledby="news-heading">
      <div className="mb-3 flex flex-wrap items-end justify-between gap-2">
        <h2 id="news-heading" className="font-display text-3xl text-strong">
          {nick} news
        </h2>
        {news?.fetched_at && <span className="text-xs text-muted">Updated {timeAgo(news.fetched_at, now)} · refreshes every 5 minutes</span>}
      </div>

      {!news && !failed && (
        <div className="flex flex-col gap-3" aria-label="Loading news">
          {[0, 1, 2, 3].map((i) => (
            <div key={i} className="h-24 animate-pulse rounded-lg bg-panel-2" />
          ))}
        </div>
      )}
      {news && allMine.length > 0 && (
        <div className="mb-3 flex flex-wrap gap-1.5" role="group" aria-label="Filter by source">
          {filters
            .filter((f) => f.key === "all" || counts[f.key] > 0)
            .map((f) => (
              <button
                key={f.key}
                onClick={() => {
                  setFilter(f.key);
                  setShowAll(false);
                }}
                aria-pressed={filter === f.key}
                className={`rounded-full px-3 py-1 text-xs font-semibold ring-1 ${
                  filter === f.key ? "bg-accent text-on-accent ring-accent" : "bg-panel text-muted ring-line hover:text-strong"
                }`}
              >
                {f.label} <span className="opacity-70">{counts[f.key]}</span>
              </button>
            ))}
        </div>
      )}
      {down.length > 0 && news?.available && <p className="mb-3 text-xs text-muted">Not responding right now: {down.join(", ")}. Showing the other sources.</p>}

      {failed && !mine.length && <p className="panel-flat p-4 text-sm text-muted">The news feed isn&apos;t available right now. It comes from ESPN; try again in a few minutes.</p>}
      {news && !failed && !mine.length && <p className="panel-flat p-4 text-sm text-muted">No recent {nick} stories.</p>}

      {mine.length > 0 && (
        <ul className="flex flex-col gap-3">
          {mine.map((a) => (
            <li key={a.id}>
              <ArticleCard a={a} now={now} onOpen={() => setOpen(a)} />
            </li>
          ))}
        </ul>
      )}
      {filtered.length > 20 && (
        <button onClick={() => setShowAll(!showAll)} className="mt-3 text-sm font-semibold text-accent-ink hover:underline">
          {showAll ? "Show fewer" : `Show ${filtered.length - 20} more stories`}
        </button>
      )}

      {league.length > 0 && (
        <div className="mt-8">
          <h3 className="mb-2 border-b border-line pb-1.5 text-xs font-semibold tracking-widest text-muted uppercase">Around the league</h3>
          <ul className="divide-y divide-line/60">
            {(showLeague ? league : league.slice(0, 5)).map((a) => (
              <li key={a.id}>
                <button onClick={() => setOpen(a)} className="flex w-full items-baseline justify-between gap-3 py-2.5 text-left hover:text-accent-ink">
                  <span className="text-sm font-semibold text-strong">{a.headline}</span>
                  <span className="shrink-0 text-xs text-muted">
                    {a.source} · {timeAgo(a.published, now)}
                  </span>
                </button>
              </li>
            ))}
          </ul>
          {league.length > 5 && (
            <button onClick={() => setShowLeague(!showLeague)} className="mt-2 text-sm font-semibold text-accent-ink hover:underline">
              {showLeague ? "Show fewer" : `Show ${league.length - 5} more`}
            </button>
          )}
        </div>
      )}

      {open && <StoryView article={open} team={team} timeAgo={timeAgo(open.published, now)} onClose={() => setOpen(null)} />}

      <p className="mt-6 text-xs text-muted">
        Merged from ESPN, {site} and Google News{outlets.length > 3 ? ` (${outlets.length} outlets right now, including ${outlets.filter((o) => o !== "ESPN" && o !== site).slice(0, 4).join(", ")})` : ""}. The same story from several outlets shows once. Tap a story to read it here: AI summaries are written by Claude from the outlet&apos;s story, and the full story shows from the outlet when it allows that (otherwise it opens on its site).
      </p>
    </section>
  );
}

function ArticleCard({ a, now, onOpen }: { a: NewsArticle; now: number; onOpen: () => void }) {
  const [imgFailed, setImgFailed] = useState(false);
  const kind = KIND_LABEL[a.kind];
  return (
    <button onClick={onOpen} className="panel group flex w-full gap-3 overflow-hidden p-3 text-left hover:bg-hover sm:gap-4">
      {a.image && !imgFailed && (
        <Image
          src={a.image}
          alt=""
          width={192}
          height={108}
          unoptimized
          onError={() => setImgFailed(true)}
          className="h-[4.5rem] w-32 shrink-0 rounded object-cover sm:h-[6.75rem] sm:w-48"
        />
      )}
      <span className="min-w-0 flex-1">
        <span className="flex flex-wrap items-center gap-x-2 text-[11px] font-semibold tracking-wider text-muted uppercase">
          <span className="text-strong normal-case tracking-normal">{a.source}</span>
          {kind && <span className={a.kind === "video" ? "text-bad-ink" : "text-accent-ink"}>{a.kind === "video" ? "▶ " : ""}{kind}</span>}
          {a.premium && <span className="text-gold">ESPN+</span>}
          <span className="font-normal normal-case tracking-normal">{timeAgo(a.published, now)}</span>
        </span>
        <span className="mt-0.5 line-clamp-2 font-semibold text-strong group-hover:text-accent-ink sm:text-lg sm:leading-snug">{a.headline}</span>
        {a.description && <span className="mt-1 hidden text-sm text-muted sm:line-clamp-2">{a.description}</span>}
      </span>
    </button>
  );
}
