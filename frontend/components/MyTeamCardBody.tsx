"use client";

import TeamLogo from "@/components/TeamLogo";
import { useFavoriteTeam } from "@/lib/favorite";
import { teamInfo } from "@/lib/teams";

/** The inside of the home page's "My team" card: shows the viewer's favorite team once one is picked. */
export default function MyTeamCardBody({ icon }: { icon: React.ReactNode }) {
  const favorite = useFavoriteTeam();
  const nick = favorite ? (teamInfo(favorite).name.split(" ").pop() ?? favorite) : null;
  return (
    <>
      <span className="flex h-9 w-9 shrink-0 items-center justify-center rounded-md bg-accent/12 text-accent-ink ring-1 ring-accent/25 sm:mt-0.5">
        {favorite ? <TeamLogo abbr={favorite} size={30} /> : icon}
      </span>
      <span className="min-w-0">
        <span className="font-display block text-xl leading-tight text-strong group-hover:text-accent-ink">My team</span>
        <span className="mt-0.5 hidden text-xs leading-snug text-muted sm:block">
          {nick ? `${nick} news, next game and odds, plus league news.` : "Pick your team for its news feed, next game and odds."}
        </span>
      </span>
    </>
  );
}
