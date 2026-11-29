import LoadingSkeleton from "@/components/LoadingSkeleton";
import MyTeam from "@/components/MyTeam";
import PageHeader from "@/components/PageHeader";
import ResetOnLeave from "@/components/ResetOnLeave";
import { Suspense } from "react";
import { getGames, getSeason } from "@/lib/api";

export const metadata = { title: "My Team · NFL Season Simulator" };

async function Content() {
  const [season, games] = await Promise.all([getSeason().catch(() => null), getGames().catch(() => null)]);
  if (!season) {
    return <p className="mt-8 text-muted">Team data isn&apos;t available right now. The server may still be waking up: wait a few seconds and reload.</p>;
  }
  return <MyTeam teams={season.teams} games={games?.games ?? []} />;
}

export default function MyTeamPage() {
  return (
    <main className="mx-auto w-full max-w-7xl px-4 py-10 land:py-3 sm:px-6">
      <ResetOnLeave>
        <PageHeader
          title={
            <>
              My <span className="text-accent-ink">Team</span>
            </>
          }
          subtitle="Pick your favorite team for its live news feed, its next game and how the model rates its chances."
        />
        <Suspense fallback={<LoadingSkeleton />}>
          <Content />
        </Suspense>
      </ResetOnLeave>
    </main>
  );
}
