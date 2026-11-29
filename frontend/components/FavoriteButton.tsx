"use client";

import Link from "next/link";
import { setFavoriteTeam, useFavoriteTeam } from "@/lib/favorite";

/** Team page header button: make this team "my team" (remembered in this browser), or open My team if it already is. */
export default function FavoriteButton({ team, name }: { team: string; name: string }) {
  const favorite = useFavoriteTeam();
  if (favorite === undefined) return null; // not known until the page is in the browser
  if (favorite === team) {
    return (
      <Link href="/my-team" className="font-display inline-flex items-center gap-1.5 bg-black/40 px-4 py-1 text-xl text-white ring-1 ring-white/40 hover:bg-black/55">
        <Star filled /> My team
      </Link>
    );
  }
  return (
    <button
      onClick={() => setFavoriteTeam(team)}
      className="font-display inline-flex items-center gap-1.5 bg-black/40 px-4 py-1 text-xl text-white ring-1 ring-white/40 hover:bg-black/55"
      title={`Make the ${name} your team: their news feed on My team`}
    >
      <Star /> Make my team
    </button>
  );
}

function Star({ filled = false }: { filled?: boolean }) {
  return (
    <svg width="16" height="16" viewBox="0 0 20 20" fill={filled ? "currentColor" : "none"} stroke="currentColor" strokeWidth="1.6" aria-hidden className={filled ? "text-gold" : ""}>
      <path d="M10 1.8l2.5 5.2 5.7.8-4.1 4 1 5.6L10 14.7l-5.1 2.7 1-5.6-4.1-4 5.7-.8z" strokeLinejoin="round" />
    </svg>
  );
}
