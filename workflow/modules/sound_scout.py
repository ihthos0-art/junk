"""Sound Scout module for ViralFlow.

Finds trending TikTok sounds that are rising but not yet saturated,
matched to the user's content type (lip sync or fit check).

Scrapes Tokchart and TikTok Creative Center for cross-validated trend
data, ranks sounds by growth velocity and content-energy fit, downloads
the top pick as an MP3, and produces a daily markdown brief.

Usage::

    import asyncio
    from workflow.modules.sound_scout import SoundScout

    scout = SoundScout()
    brief = asyncio.run(scout.run())
    print(brief["markdown"])
"""

from __future__ import annotations

import asyncio
import json
import logging
import random
import re
import subprocess
from datetime import datetime
from pathlib import Path
from typing import Any

from workflow.config import CONFIG
from workflow.core.cache import CacheManager
from workflow.core.llm_client import LLMClient
from workflow.core.scraper import SharedScraper

logger = logging.getLogger("viralflow.sound_scout")

TOKCHART_URL = "https://tokchart.com/"
TIKTOK_CREATIVE_CENTER_SOUNDS_URL = (
    "https://ads.tiktok.com/business/creativecenter/music/pad/en"
)

# Content-type energy keywords mapped to heuristic scores
_CONTENT_TYPE_PROFILES: dict[str, dict[str, list[str]]] = {
    "lip_sync": {
        "boost": [
            "sped up",
            "slowed",
            "remix",
            "audio",
            "sound",
            "cover",
            "dance",
            "viral",
            "trending",
        ],
        "demote": [
            "ambient",
            "background",
            "lo-fi",
            "instrumental",
            "mixtape",
        ],
    },
    "fit_check": {
        "boost": [
            "walk",
            "runway",
            "confidence",
            "beat drop",
            "heavy",
            "bass",
            "hip hop",
            "rap",
            "drill",
            "phonk",
        ],
        "demote": [
            "ballad",
            "acoustic",
            "sleep",
            "soft",
            "piano",
        ],
    },
}


def _normalize_name(name: str) -> str:
    """Lowercase and strip punctuation for deduplication."""
    return re.sub(r"[^\w\s]", "", name.lower()).strip()


def _parse_views(view_str: str | None) -> int:
    """Convert a human-readable view string to an integer.

    Supports formats like ``2.1M``, ``840K``, ``1.2B``, ``450``.
    """
    if not view_str:
        return 0
    view_str = view_str.replace(",", "").replace(" ", "").lower()
    match = re.match(r"^(\d+(?:\.\d+)?)\s*([kmb]?)$", view_str)
    if not match:
        digits = re.sub(r"[^0-9]", "", view_str)
        return int(digits) if digits else 0
    num, suffix = match.groups()
    multipliers = {"k": 1_000, "m": 1_000_000, "b": 1_000_000_000}
    return int(float(num) * multipliers.get(suffix, 1))


def _trend_label(growth_pct: float) -> str:
    """Map a growth percentage to a human-readable trend label."""
    if growth_pct > 100:
        return "RISING FAST"
    if growth_pct > 30:
        return "RISING"
    if growth_pct < -20:
        return "DECLINING"
    if growth_pct < 0:
        return "SLOWING"
    return "STABLE"


def _trend_arrows(label: str) -> str:
    """Return Unicode arrows for a trend label."""
    return {
        "RISING FAST": "▲▲",
        "RISING": "▲",
        "STABLE": "→",
        "SLOWING": "▼",
        "DECLINING": "▼▼",
    }.get(label, "→")


class SoundScout:
    """Scout trending TikTok sounds, rank them by content fit, and download audio.

    Parameters
    ----------
    None — all configuration is read from :data:`workflow.config.CONFIG`.
    """

    def __init__(self) -> None:
        self.cache = CacheManager()
        self.llm = LLMClient()
        self._today = datetime.now().strftime("%Y-%m-%d")

    # ------------------------------------------------------------------ #
    # Main orchestration
    # ------------------------------------------------------------------ #

    async def run(self) -> dict[str, Any]:
        """Execute the full sound-scout pipeline.

        1. Check cache (6-hour TTL).
        2. Scrape Tokchart and TikTok Creative Center.
        3. Merge, deduplicate, and rank sounds.
        4. Download the #1 sound as MP3.
        5. Generate and cache the markdown brief.

        Returns
        -------
        dict with keys ``sounds``, ``markdown``, ``downloaded_path``,
        ``timestamp``.
        """
        cache_key = f"sound_brief:{CONFIG.region}:{CONFIG.content_type}"
        cached = self.cache.get(cache_key, namespace="sounds")
        if cached is not None:
            logger.info("Returning cached sound brief (key=%s)", cache_key)
            return cached

        logger.info("Starting Sound Scout pipeline")

        # Scrape both sources concurrently
        tokchart_task = self.scrape_tokchart()
        creative_task = self.scrape_creative_center_sounds()
        tokchart_sounds, creative_sounds = await asyncio.gather(
            tokchart_task, creative_task
        )

        merged = self._merge_sources(tokchart_sounds, creative_sounds)
        if not merged:
            logger.warning("No sounds found from any source — returning empty brief")
            result: dict[str, Any] = {
                "sounds": [],
                "markdown": self._empty_brief(),
                "downloaded_path": None,
                "timestamp": datetime.now().isoformat(),
            }
            self.cache.set(cache_key, result, namespace="sounds", ttl_hours=6)
            return result

        ranked = self.rank_sounds(merged)
        brief_md = self.generate_brief(ranked)

        # Download the top overall sound (or top lip-sync/fit-check if split)
        downloaded: Path | None = None
        top_sound = self._pick_top_for_download(ranked)
        if top_sound and top_sound.get("url"):
            try:
                downloaded = await self.download_sound(
                    top_sound["name"], top_sound["url"]
                )
            except Exception as exc:
                logger.warning("Failed to download top sound: %s", exc)

        result = {
            "sounds": ranked,
            "markdown": brief_md,
            "downloaded_path": str(downloaded) if downloaded else None,
            "timestamp": datetime.now().isoformat(),
        }

        self.cache.set(cache_key, result, namespace="sounds", ttl_hours=6)
        logger.info("Sound Scout pipeline complete — %d sounds ranked", len(ranked))
        return result

    # ------------------------------------------------------------------ #
    # Scrapers
    # ------------------------------------------------------------------ #

    async def scrape_tokchart(self) -> list[dict[str, Any]]:
        """Scrape Tokchart for trending sounds.

        Returns
        -------
        List of dicts with keys ``name``, ``artist``, ``views_this_week``,
        ``posts``, ``trend``, ``url``.
        """
        logger.info("Scraping Tokchart: %s", TOKCHART_URL)
        sounds: list[dict[str, Any]] = []

        async with SharedScraper() as scraper:
            html = await scraper.fetch_with_retry(
                TOKCHART_URL, selector="table, .song-list, [class*='song']", retries=3
            )

            # Use Playwright page.evaluate for robust DOM extraction
            page = await scraper._context.new_page()
            try:
                await page.set_content(html, wait_until="domcontentloaded")
                data = await page.evaluate(
                    """
                    () => {
                        const results = [];
                        // Try multiple known selectors
                        const rows = document.querySelectorAll(
                            'table tbody tr, .song-item, [class*="song"], .trending-item'
                        );
                        rows.forEach(row => {
                            const titleEl = row.querySelector(
                                'td:nth-child(2), .title, h3, .song-name, [class*="title"]'
                            );
                            const postsEl = row.querySelector(
                                'td:nth-child(3), .posts, .views, [class*="post"], [class*="view"]'
                            );
                            const trendEl = row.querySelector(
                                'td:nth-child(4), .trend, [class*="trend"], [class*="growth"]'
                            );
                            if (titleEl) {
                                results.push({
                                    title: titleEl.innerText.trim(),
                                    posts: postsEl ? postsEl.innerText.trim() : null,
                                    trend: trendEl ? trendEl.innerText.trim() : null
                                });
                            }
                        });
                        return results;
                    }
                    """
                )
            finally:
                await page.close()

        for item in data:
            title = item.get("title") or ""
            if not title or len(title) < 2:
                continue

            # Attempt to split "Artist - Title" or "Title - Artist"
            artist: str | None = None
            name = title
            if " - " in title:
                parts = title.split(" - ", 1)
                # Heuristic: if second part is shorter, it's likely the artist first
                if len(parts[0]) < len(parts[1]):
                    artist, name = parts[0], parts[1]
                else:
                    name, artist = parts[0], parts[1]

            views_raw = item.get("posts") or ""
            views_int = _parse_views(views_raw)

            # Infer trend from raw text if possible
            trend_raw = (item.get("trend") or "").lower()
            growth = 50  # default moderate growth
            if any(x in trend_raw for x in ("up", "+", "rise", "hot", "fast")):
                growth = 150
            elif any(x in trend_raw for x in ("down", "-", "fall", "cold")):
                growth = -30

            sounds.append(
                {
                    "name": name.strip(),
                    "artist": artist.strip() if artist else None,
                    "views_this_week": views_raw,
                    "views_numeric": views_int,
                    "trend": _trend_label(growth),
                    "growth_pct": growth,
                    "posts_count": views_raw,
                    "source": "tokchart",
                    "url": None,
                }
            )

        logger.info("Tokchart: extracted %d sounds", len(sounds))
        return sounds

    async def scrape_creative_center_sounds(self) -> list[dict[str, Any]]:
        """Scrape TikTok Creative Center sounds tab for cross-validation.

        Returns
        -------
        List of dicts with keys ``name``, ``artist``, ``views_this_week``,
        ``posts``, ``trend``, ``url``.
        """
        logger.info("Scraping TikTok Creative Center sounds")
        sounds: list[dict[str, Any]] = []

        async with SharedScraper() as scraper:
            # Creative Center is heavy JS — wait for network idle and a known selector
            html = await scraper.fetch_with_retry(
                TIKTOK_CREATIVE_CENTER_SOUNDS_URL,
                selector="[class*='music'], [class*='sound'], [class*='trending']",
                retries=3,
            )

            page = await scraper._context.new_page()
            try:
                await page.set_content(html, wait_until="domcontentloaded")
                data = await page.evaluate(
                    """
                    () => {
                        const results = [];
                        const cards = document.querySelectorAll(
                            '[class*="music"], [class*="sound"], [class*="card"], [class*="item"]'
                        );
                        cards.forEach(card => {
                            const nameEl = card.querySelector(
                                'h3, h4, [class*="name"], [class*="title"]'
                            );
                            const statsEl = card.querySelector(
                                '[class*="stat"], [class*="count"], [class*="number"]'
                            );
                            const trendEl = card.querySelector(
                                '[class*="trend"], [class*="growth"], [class*="change"]'
                            );
                            if (nameEl) {
                                results.push({
                                    title: nameEl.innerText.trim(),
                                    stats: statsEl ? statsEl.innerText.trim() : null,
                                    trend: trendEl ? trendEl.innerText.trim() : null
                                });
                            }
                        });
                        return results;
                    }
                    """
                )
            finally:
                await page.close()

        for item in data:
            title = item.get("title") or ""
            if not title or len(title) < 2:
                continue

            artist: str | None = None
            name = title
            if " - " in title:
                parts = title.split(" - ", 1)
                if len(parts[0]) < len(parts[1]):
                    artist, name = parts[0], parts[1]
                else:
                    name, artist = parts[0], parts[1]

            stats_raw = item.get("stats") or ""
            views_int = _parse_views(stats_raw)

            trend_raw = (item.get("trend") or "").lower()
            growth = 40
            if any(x in trend_raw for x in ("up", "+", "rise", "hot")):
                growth = 120
            elif any(x in trend_raw for x in ("down", "-", "fall")):
                growth = -25

            sounds.append(
                {
                    "name": name.strip(),
                    "artist": artist.strip() if artist else None,
                    "views_this_week": stats_raw,
                    "views_numeric": views_int,
                    "trend": _trend_label(growth),
                    "growth_pct": growth,
                    "posts_count": stats_raw,
                    "source": "creative_center",
                    "url": None,
                }
            )

        logger.info("Creative Center: extracted %d sounds", len(sounds))
        return sounds

    # ------------------------------------------------------------------ #
    # Merge / dedupe
    # ------------------------------------------------------------------ #

    def _merge_sources(
        self, *sources: list[dict[str, Any]]
    ) -> list[dict[str, Any]]:
        """Merge multiple sound lists and deduplicate by normalized name.

        When a sound appears in multiple sources, numeric fields are averaged
        and the trend label is taken from the source with the highest growth.
        """
        by_name: dict[str, dict[str, Any]] = {}
        for source in sources:
            for sound in source:
                norm = _normalize_name(sound["name"])
                if not norm:
                    continue
                if norm not in by_name:
                    by_name[norm] = dict(sound)
                    by_name[norm]["_sources"] = 1
                else:
                    existing = by_name[norm]
                    existing["_sources"] += 1
                    existing["views_numeric"] = max(
                        existing["views_numeric"], sound["views_numeric"]
                    )
                    existing["growth_pct"] = max(
                        existing["growth_pct"], sound["growth_pct"]
                    )
                    existing["views_this_week"] = (
                        sound["views_this_week"] or existing["views_this_week"]
                    )
                    # Take the more optimistic trend
                    existing["trend"] = _trend_label(existing["growth_pct"])

        return list(by_name.values())

    # ------------------------------------------------------------------ #
    # Ranking
    # ------------------------------------------------------------------ #

    def rank_sounds(self, sounds: list[dict[str, Any]]) -> list[dict[str, Any]]:
        """Rank sounds by trend velocity, saturation risk, and content fit.

        The algorithm works in three stages:

        1. **Heuristic pre-filter** — drop already-declining sounds and
           compute a content-fit heuristic based on keyword matching.
        2. **LLM refinement** — ask the configured text model to re-rank the
           top 15 candidates and assign ``content_fit`` scores.
        3. **Reconciliation** — merge LLM scores back, sort by composite score.

        Parameters
        ----------
        sounds:
            Deduplicated list from :meth:`_merge_sources`.

        Returns
        -------
            Ranked list (highest score first) with extra keys
            ``content_fit``, ``fit_reason``, ``composite_score``.
        """
        if not sounds:
            return []

        # Stage 1 — pre-filter and heuristic fit
        profiles = _CONTENT_TYPE_PROFILES
        content_type = CONFIG.content_type
        active_profiles = []
        if content_type in ("lip_sync", "both"):
            active_profiles.append("lip_sync")
        if content_type in ("fit_check", "both"):
            active_profiles.append("fit_check")

        candidates: list[dict[str, Any]] = []
        for sound in sounds:
            if sound.get("trend") == "DECLINING":
                continue  # skip saturated / declining sounds

            name_lower = sound["name"].lower()
            fit_score = 0.0
            for profile in active_profiles:
                for word in profiles[profile]["boost"]:
                    if word in name_lower:
                        fit_score += 1.5
                for word in profiles[profile]["demote"]:
                    if word in name_lower:
                        fit_score -= 1.0

            # Normalize fit score to roughly 0-10
            fit_score = max(0.0, min(10.0, fit_score + 3.0))

            sound = dict(sound)
            sound["_heuristic_fit"] = round(fit_score, 2)
            candidates.append(sound)

        if not candidates:
            return []

        # Sort by growth * heuristic fit for the LLM shortlist
        candidates.sort(
            key=lambda s: s["growth_pct"] * 0.5 + s["_heuristic_fit"] * 10,
            reverse=True,
        )
        shortlist = candidates[:15]

        # Stage 2 — LLM re-ranking
        llm_ranked = self._llm_rank(shortlist)

        # Stage 3 — reconcile and sort by composite score
        llm_by_name = {_normalize_name(r["name"]): r for r in llm_ranked}
        for sound in candidates:
            norm = _normalize_name(sound["name"])
            llm_entry = llm_by_name.get(norm)
            if llm_entry:
                sound["content_fit"] = llm_entry.get("content_fit", "Good")
                sound["fit_reason"] = llm_entry.get("reason", "")
                llm_score = {"Perfect": 10, "Good": 7, "Neutral": 4, "Poor": 1}.get(
                    sound["content_fit"], 5
                )
            else:
                sound["content_fit"] = "Good"
                sound["fit_reason"] = "Trending with moderate content fit"
                llm_score = 5

            # Composite: growth (0-200) * 0.3 + views log scale * 0.2 + fit * 5
            growth_component = min(sound["growth_pct"], 200) * 0.3
            views_component = min(sound["views_numeric"] / 1_000_000, 10) * 2
            sound["composite_score"] = round(
                growth_component + views_component + llm_score * 5, 2
            )

        candidates.sort(key=lambda s: s["composite_score"], reverse=True)
        return candidates

    def _llm_rank(
        self, sounds: list[dict[str, Any]]
    ) -> list[dict[str, str]]:
        """Ask the LLM to rank the shortlist and return structured fit data."""
        content_type = CONFIG.content_type
        type_desc = {
            "lip_sync": "lip-sync and dance videos",
            "fit_check": "fashion / fit-check / runway-style videos",
            "both": "lip-sync, dance, and fashion / fit-check videos",
        }.get(content_type, "TikTok videos")

        payload = [
            {
                "name": s["name"],
                "artist": s.get("artist"),
                "views": s["views_this_week"] or "unknown",
                "trend": s["trend"],
            }
            for s in sounds
        ]

        prompt = (
            f"You are a TikTok trend analyst. A creator makes {type_desc}.\n\n"
            "Given these trending sounds, rate each one for content fit.\n\n"
            f"{json.dumps(payload, indent=2, ensure_ascii=False)}\n\n"
            "Return ONLY a JSON array with one object per sound:\n"
            '[{"name": "...", "content_fit": "Perfect|Good|Neutral|Poor", '
            '"reason": "one sentence"}]\n'
            "No extra commentary."
        )

        system = "You are a concise TikTok trend analyst. Output valid JSON only."

        try:
            raw = self.llm.generate_text(prompt, system=system, temperature=0.3)
            # Extract JSON array
            match = re.search(r"\[.*\]", raw, re.DOTALL)
            if match:
                parsed = json.loads(match.group())
                if isinstance(parsed, list):
                    return parsed
        except Exception as exc:
            logger.warning("LLM ranking failed (%s) — falling back to heuristics", exc)

        # Fallback — return empty so heuristics take over
        return []

    # ------------------------------------------------------------------ #
    # Download
    # ------------------------------------------------------------------ #

    async def download_sound(self, sound_name: str, url: str | None) -> Path:
        """Download a trending sound as MP3 via yt-dlp.

        If *url* is not provided, yt-dlp searches YouTube for the sound name
        combined with the ``trending tiktok audio`` query suffix.

        Parameters
        ----------
        sound_name:
            Display name of the sound (used for filename sanitisation).
        url:
            Direct video URL, or ``None`` to trigger a search.

        Returns
        -------
        Absolute path to the saved ``.mp3`` file.

        Raises
        ------
        RuntimeError: If yt-dlp exits with a non-zero status.
        """
        safe_name = "".join(c if c.isalnum() or c in " ._-" else "_" for c in sound_name)
        safe_name = safe_name.strip().replace(" ", "_")

        # yt-dlp output template — must match exactly for post-download lookup
        out_template = str(CONFIG.sounds_dir / f"{self._today}_{safe_name}.%(ext)s")

        target = url if url else f"ytsearch1:{sound_name} trending tiktok audio"

        cmd = [
            "yt-dlp",
            "-x",                       # extract audio
            "--audio-format", "mp3",
            "--audio-quality", "0",     # best
            "--no-playlist",
            "--embed-thumbnail",        # nice metadata
            "-o", out_template,
            target,
        ]

        logger.info("Downloading sound: %s", sound_name)
        proc = await asyncio.create_subprocess_exec(
            *cmd,
            stdout=asyncio.subprocess.PIPE,
            stderr=asyncio.subprocess.PIPE,
        )
        stdout, stderr = await proc.communicate()

        if proc.returncode != 0:
            stderr_text = stderr.decode("utf-8", errors="replace")
            logger.error("yt-dlp failed: %s", stderr_text)
            raise RuntimeError(f"yt-dlp exited {proc.returncode}: {stderr_text[:500]}")

        # yt-dlp writes {stem}.mp3 (or .m4a then converts)
        mp3_path = CONFIG.sounds_dir / f"{self._today}_{safe_name}.mp3"
        if not mp3_path.exists():
            # Fallback: find any file with matching stem
            candidates = sorted(
                CONFIG.sounds_dir.glob(f"{self._today}_{safe_name}.*"),
                key=lambda p: p.stat().st_mtime,
                reverse=True,
            )
            if candidates:
                mp3_path = candidates[0]
            else:
                raise RuntimeError("yt-dlp succeeded but MP3 not found")

        logger.info("Downloaded sound to %s", mp3_path)
        return mp3_path.resolve()

    # ------------------------------------------------------------------ #
    # Brief generation
    # ------------------------------------------------------------------ #

    def generate_brief(self, ranked: list[dict[str, Any]]) -> str:
        """Generate the daily markdown sound brief.

        Parameters
        ----------
        ranked:
            Output from :meth:`rank_sounds`.

        Returns
        -------
        Markdown string matching the ViralFlow daily-brief format.
        """
        lines: list[str] = []
        today_str = datetime.now().strftime("%d %B %Y")
        lines.append(f"TODAY'S SOUND BRIEF — {today_str}")
        lines.append("")

        # Partition by content type
        content_type = CONFIG.content_type

        def _format_sound(sound: dict[str, Any], idx: int) -> str:
            name = sound["name"]
            artist = sound.get("artist")
            display = f'"{name}"' + (f" - {artist}" if artist else "")
            views = sound.get("views_this_week") or "unknown"
            trend = sound.get("trend", "STABLE")
            arrows = _trend_arrows(trend)
            reason = sound.get("fit_reason", "")
            return (
                f"  {idx}. {display}\n"
                f"     Views: {views} this week | Trend: {trend} {arrows}"
                + (f" | {reason}" if reason else "")
            )

        if content_type in ("lip_sync", "both"):
            lines.append("Best for Lip Sync:")
            lip_sync_hits = [
                s for s in ranked if s.get("content_fit") in ("Perfect", "Good")
            ][:5]
            if lip_sync_hits:
                for i, s in enumerate(lip_sync_hits, 1):
                    lines.append(_format_sound(s, i))
            else:
                lines.append("  (no strong lip-sync matches today)")
            lines.append("")

        if content_type in ("fit_check", "both"):
            lines.append("Best for Fit Check:")
            fit_hits = [
                s for s in ranked if s.get("content_fit") in ("Perfect", "Good")
            ][:5]
            if fit_hits:
                for i, s in enumerate(fit_hits, 1):
                    lines.append(_format_sound(s, i))
            else:
                lines.append("  (no strong fit-check matches today)")
            lines.append("")

        # Avoid section — already peaked / declining
        declining = [s for s in ranked if s.get("trend") == "DECLINING"][:5]
        if declining:
            lines.append("AVOID (already peaked):")
            for s in declining:
                name = s["name"]
                artist = s.get("artist")
                display = f'"{name}"' + (f" - {artist}" if artist else "")
                lines.append(
                    f"  - {display}  |  Trend: DECLINING {_trend_arrows('DECLINING')}"
                )
            lines.append("")

        return "\n".join(lines)

    def _empty_brief(self) -> str:
        today_str = datetime.now().strftime("%d %B %Y")
        return (
            f"TODAY'S SOUND BRIEF — {today_str}\n\n"
            "No trending sounds could be retrieved today.\n"
            "Check network / scraper health and retry.\n"
        )

    # ------------------------------------------------------------------ #
    # Helpers
    # ------------------------------------------------------------------ #

    def _pick_top_for_download(
        self, ranked: list[dict[str, Any]]
    ) -> dict[str, Any] | None:
        """Select the single best sound to download.

        Prefers the highest-ranked sound that has a URL or a clearly
        searchable name.
        """
        for sound in ranked:
            if sound.get("url") or sound.get("name"):
                return sound
        return None


# ---------------------------------------------------------------------- #
# CLI / Stand-alone entry point
# ---------------------------------------------------------------------- #

if __name__ == "__main__":
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
    )

    async def _main() -> None:
        scout = SoundScout()
        result = await scout.run()
        print(result["markdown"])
        if result["downloaded_path"]:
            print(f"\nDownloaded: {result['downloaded_path']}")

    asyncio.run(_main())
