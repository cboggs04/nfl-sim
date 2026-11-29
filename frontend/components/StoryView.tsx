"use client";

import Image from "next/image";
import { useEffect, useRef, useState } from "react";
import { getStory } from "@/lib/api";
import type { NewsArticle, NewsStory } from "@/lib/types";

/**
 * A news story opened on our site: headline, an AI summary written in our own words (labeled), and the outlet's
 * own page shown inside the site when the outlet allows it (otherwise a link to it). Closes with the X, Escape,
 * a click outside, or the browser's Back button.
 */
export default function StoryView({ article, team, timeAgo, onClose }: { article: NewsArticle; team: string; timeAgo: string; onClose: () => void }) {
  const [story, setStory] = useState<NewsStory | null>(null);
  const [failed, setFailed] = useState(false);
  const [imgFailed, setImgFailed] = useState(false);
  const closeRef = useRef<HTMLButtonElement>(null);
  const onCloseRef = useRef(onClose); // the parent passes a new function each render; the history setup below runs once
  useEffect(() => {
    onCloseRef.current = onClose;
  }, [onClose]);

  useEffect(() => {
    let stopped = false;
    getStory(team, article.id)
      .then((s) => !stopped && setStory(s))
      .catch(() => !stopped && setFailed(true));
    return () => {
      stopped = true;
    };
  }, [team, article.id]);

  // Back button closes the story (one history entry while it's open); Escape too. Lock the page scroll behind it.
  useEffect(() => {
    window.history.pushState({ story: article.id }, "");
    const onPop = () => onCloseRef.current();
    const onKey = (e: KeyboardEvent) => e.key === "Escape" && window.history.back();
    window.addEventListener("popstate", onPop);
    window.addEventListener("keydown", onKey);
    const overflow = document.body.style.overflow;
    document.body.style.overflow = "hidden";
    closeRef.current?.focus();
    return () => {
      window.removeEventListener("popstate", onPop);
      window.removeEventListener("keydown", onKey);
      document.body.style.overflow = overflow;
    };
  }, [article.id]);

  const close = () => window.history.back(); // pops our history entry, which calls onClose
  const loading = !story && !failed;
  const outlet = article.source;

  return (
    <div className="fixed inset-0 z-50 flex items-stretch justify-center bg-black/55 sm:items-center sm:p-6" onClick={close} role="presentation">
      <div
        role="dialog"
        aria-modal="true"
        aria-labelledby="story-title"
        onClick={(e) => e.stopPropagation()}
        className="flex h-full w-full max-w-4xl flex-col overflow-hidden bg-background shadow-2xl ring-1 ring-line sm:h-[92vh] sm:rounded-xl"
      >
        <div className="flex items-center justify-between gap-3 border-b border-line bg-panel px-4 py-2.5">
          <button ref={closeRef} onClick={close} className="inline-flex items-center gap-1.5 text-sm font-semibold text-muted hover:text-strong">
            <svg width="16" height="16" viewBox="0 0 20 20" fill="currentColor" aria-hidden>
              <path d="M12.7 5.3a1 1 0 0 1 0 1.4L9.4 10l3.3 3.3a1 1 0 1 1-1.4 1.4l-4-4a1 1 0 0 1 0-1.4l4-4a1 1 0 0 1 1.4 0z" />
            </svg>
            Back to news
          </button>
          <a href={article.url} target="_blank" rel="noopener noreferrer" className="truncate text-sm font-semibold text-accent-ink hover:underline">
            Open on {outlet} ↗
          </a>
        </div>

        <div className="flex-1 overflow-y-auto">
          <div className="mx-auto max-w-3xl px-4 py-5 sm:px-6">
            <div className="text-xs font-semibold tracking-wider text-muted uppercase">
              <span className="text-strong normal-case tracking-normal">{outlet}</span>
              {article.byline && <span className="normal-case tracking-normal"> · {article.byline}</span>}
              <span className="normal-case tracking-normal"> · {timeAgo}</span>
            </div>
            <h2 id="story-title" className="font-display mt-1 text-3xl leading-tight text-strong sm:text-4xl">
              {article.headline}
            </h2>

            <section className="mt-4 rounded-lg bg-accent/8 p-4 ring-1 ring-accent/25" aria-label="Summary">
              <div className="mb-1.5 flex items-center gap-2 text-xs font-semibold tracking-widest text-accent-ink uppercase">
                <svg width="14" height="14" viewBox="0 0 20 20" fill="currentColor" aria-hidden>
                  <path d="M10 1l1.8 5.2L17 8l-5.2 1.8L10 15l-1.8-5.2L3 8l5.2-1.8zM16 13l.9 2.1L19 16l-2.1.9L16 19l-.9-2.1L13 16l2.1-.9z" />
                </svg>
                {story?.summary ? "AI summary" : "Summary"}
              </div>
              {loading && (
                <div className="flex flex-col gap-2" aria-label="Writing summary">
                  <div className="h-3 w-full animate-pulse rounded bg-accent/15" />
                  <div className="h-3 w-11/12 animate-pulse rounded bg-accent/15" />
                  <div className="h-3 w-4/5 animate-pulse rounded bg-accent/15" />
                </div>
              )}
              {story?.summary ? (
                <>
                  <p className="leading-relaxed text-strong">{story.summary}</p>
                  <p className="mt-2 text-xs text-muted">
                    Written by AI from {outlet}&apos;s story, in its own words. It can get details wrong; the full story below is the source.
                  </p>
                </>
              ) : (
                !loading && (
                  <p className="leading-relaxed text-strong">
                    {article.description ??
                      (story?.summary_status === "google"
                        ? `This story is from ${outlet}, found through Google News. Open it below to read it.`
                        : `No summary for this one${article.kind === "video" ? " (it's a video)" : ""}. Open the full story below.`)}
                  </p>
                )
              )}
            </section>
          </div>

          {story?.embeddable ? (
            <section aria-label={`Full story on ${outlet}`} className="border-t border-line">
              <div className="mx-auto flex max-w-3xl items-center justify-between px-4 py-2 text-xs text-muted sm:px-6">
                <span>Full story, shown from {outlet}</span>
                <a href={article.url} target="_blank" rel="noopener noreferrer" className="font-semibold text-accent-ink hover:underline">
                  Open in a new tab ↗
                </a>
              </div>
              <iframe
                src={story.url}
                title={`${article.headline} (${outlet})`}
                className="h-[75vh] w-full border-0 bg-white"
                sandbox="allow-scripts allow-same-origin allow-popups allow-popups-to-escape-sandbox allow-forms"
                referrerPolicy="strict-origin-when-cross-origin"
                loading="lazy"
              />
            </section>
          ) : (
            <div className="mx-auto max-w-3xl px-4 pb-8 sm:px-6">
              {article.image && !imgFailed && (
                <Image src={article.image} alt="" width={768} height={432} unoptimized onError={() => setImgFailed(true)} className="mb-5 w-full rounded-lg object-cover" />
              )}
              {!loading && (
                <>
                  <a
                    href={article.url}
                    target="_blank"
                    rel="noopener noreferrer"
                    className="font-display inline-flex items-center gap-2 rounded-md bg-accent px-5 py-2.5 text-xl text-on-accent shadow-sm hover:opacity-90"
                  >
                    Read the full story on {outlet} ↗
                  </a>
                  {story && story.summary_status !== "google" && (
                    <p className="mt-2 text-xs text-muted">{outlet} doesn&apos;t allow its pages to be shown inside other sites, so it opens in a new tab.</p>
                  )}
                </>
              )}
            </div>
          )}
        </div>
      </div>
    </div>
  );
}
