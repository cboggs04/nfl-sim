"use client";

import { useSyncExternalStore } from "react";

// The viewer's favorite team, remembered in this browser (a per-device preference, like the theme).
// Storage can be unavailable (private mode, blocked site data): then it simply isn't remembered.

const KEY = "favoriteTeam";
const EVENT = "favorite-team-change";

function read(): string | null {
  try {
    return window.localStorage.getItem(KEY);
  } catch {
    return memory;
  }
}

let memory: string | null = null; // used when localStorage throws, so the choice still works for this visit

export function setFavoriteTeam(abbr: string | null) {
  memory = abbr;
  try {
    if (abbr) window.localStorage.setItem(KEY, abbr);
    else window.localStorage.removeItem(KEY);
  } catch {
    /* not remembered across visits, but `memory` keeps it for now */
  }
  window.dispatchEvent(new Event(EVENT));
}

function subscribe(onChange: () => void) {
  window.addEventListener(EVENT, onChange);
  window.addEventListener("storage", onChange); // another tab changed it
  return () => {
    window.removeEventListener(EVENT, onChange);
    window.removeEventListener("storage", onChange);
  };
}

/** The favorite team's abbreviation, or null. `undefined` while rendering on the server (not known yet). */
export function useFavoriteTeam(): string | null | undefined {
  return useSyncExternalStore(subscribe, read, () => undefined);
}
