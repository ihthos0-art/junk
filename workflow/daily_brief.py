"""Daily Brief Orchestrator for ViralFlow.

Runs TrendRadar, SoundScout, and PostTimer concurrently every morning,
combines their outputs into a single markdown brief, and persists structured
data to the cache for later consumption by ``results_logger.py``.

Usage::

    from workflow.daily_brief import DailyBriefOrchestrator
    import asyncio

    orchestrator = DailyBriefOrchestrator()
    path = asyncio.run(orchestrator.run())
    print(f"Brief written to {path}")
"""

from __future__ import annotations

import asyncio
import json
import logging
from datetime import date, datetime, timezone
from pathlib import Path
from typing import Any

from workflow.config import CONFIG
from workflow.modules.post_timer import PostTimer
from workflow.modules.sound_scout import SoundScout
from workflow.modules.trend_radar import TrendRadar

logger = logging.getLogger("viralflow.daily_brief")

_CACHE_NAMESPACE = "daily_brief"
_CACHE_TTL_HOURS = 48


class DailyBriefOrchestrator:
    """Orchestrate the three ViralFlow modules and compile a unified daily brief.

    Parameters
    ----------
    output_dir : Path, optional
        Directory where ``YYYY-MM-DD_daily_brief.md`` is written.
        Defaults to :attr:`workflow.config.CONFIG.cache_dir`.
    """

    def __init__(self, output_dir: Path | None = None) -> None:
        self.output_dir = output_dir or CONFIG.cache_dir
        self.trend_radar = TrendRadar()
        self.sound_scout = SoundScout()
        self.post_timer = PostTimer()

    # ------------------------------------------------------------------ #
    # Public API
    # ------------------------------------------------------------------ #

    async def run(self) -> Path:
        """Execute the full daily-brief pipeline.

        1. Runs TrendRadar, SoundScout, and PostTimer concurrently.
        2. Generates a TL;DR and actionable next-steps.
        3. Writes a markdown brief to ``data/cache/YYYY-MM-DD_daily_brief.md``.
        4. Caches structured JSON for ``results_logger.py``.

        Returns
        -------
        Path to the generated markdown brief.
        """
        logger.info("Starting Daily Brief pipeline")
        trends, sounds, timer = await self._run_modules_concurrently()

        tldr = self._generate_tldr(trends, sounds, timer)
        action_items = self._generate_action_items(trends, sounds, timer)
        brief_md = self._assemble_brief(tldr, trends, sounds, timer, action_items)
        brief_path = self._write_brief(brief_md)
        self._cache_structured(trends, sounds, timer)

        logger.info("Daily Brief complete: %s", brief_path)
        return brief_path

    # ------------------------------------------------------------------ #
    # Concurrency
    # ------------------------------------------------------------------ #

    async def _run_modules_concurrently(self) -> tuple[dict[str, Any], dict[str, Any], dict[str, Any]]:
        """Launch all three modules via ``asyncio.gather``.

        Returns
        -------
        Tuple of (trend_radar_result, sound_scout_result, post_timer_result).
        Each element is the dict returned by that module's ``run()`` method.
        """
        logger.info("Launching TrendRadar, SoundScout, PostTimer concurrently")
        results = await asyncio.gather(
            self.trend_radar.run(),
            self.sound_scout.run(),
            self.post_timer.run(),
            return_exceptions=True,
        )

        trends: dict[str, Any]
        sounds: dict[str, Any]
        timer: dict[str, Any]

        # Unpack with graceful degradation — if a module throws, log it and
        # return a minimal dict so the brief can still be assembled.
        trends = self._unwrap_or_fallback(results[0], "trend_radar")
        sounds = self._unwrap_or_fallback(results[1], "sound_scout")
        timer = self._unwrap_or_fallback(results[2], "post_timer")

        return trends, sounds, timer

    @staticmethod
    def _unwrap_or_fallback(result: Any, module_name: str) -> dict[str, Any]:
        """Return *result* if it's a dict, otherwise log the exception and return a stub."""
        if isinstance(result, Exception):
            logger.error("%s failed: %s", module_name, result)
            return {"markdown": f"*{module_name} unavailable — see logs*", "_error": str(result)}
        if isinstance(result, dict):
            return result
        logger.warning("Unexpected result type from %s: %s", module_name, type(result))
        return {"markdown": f"*{module_name} returned unexpected data*"}

    # ------------------------------------------------------------------ #
    # TL;DR Generation
    # ------------------------------------------------------------------ #

    def _generate_tldr(self, trends: dict[str, Any], sounds: dict[str, Any], timer: dict[str, Any]) -> str:
        """Create a one-sentence weather-like summary of today's opportunity.

        Parameters
        ----------
        trends, sounds, timer:
            Raw module outputs.

        Returns
        -------
            A short, emoji-rich string such as
            "🔥 Hot trend cycle. #fitcheckvibes rising fast. Post at 7:00 PM tonight."
        """
        # Extract top hashtag momentum
        hashtags = trends.get("hashtags", [])
        top_hashtag = hashtags[0] if hashtags else {}
        top_name = top_hashtag.get("name", "")
        momentum = str(top_hashtag.get("momentum", "STABLE")).upper()

        # Extract top sound trend
        sound_list = sounds.get("sounds", [])
        top_sound = sound_list[0] if sound_list else {}
        sound_trend = str(top_sound.get("trend", "STABLE")).upper()

        # Extract best posting window
        windows = timer.get("windows", [])
        best_window = windows[0] if windows else {}
        best_day = best_window.get("day", "today")
        best_start = best_window.get("start", "evening")

        # Determine hotness
        hot_signals = 0
        if momentum in ("RISING", "RISING FAST"):
            hot_signals += 1
        if sound_trend in ("RISING", "RISING FAST"):
            hot_signals += 1
        if best_window.get("stars", 0) >= 2:
            hot_signals += 1

        if hot_signals >= 2:
            weather = "🔥 Hot trend cycle"
        elif hot_signals == 1:
            weather = "🌤️ Moderate trend cycle"
        else:
            weather = "📉 Slow trend cycle"

        parts: list[str] = [weather]
        if top_name:
            parts.append(f"{top_name} {momentum.lower().replace('rising fast', 'rising fast').replace('rising', 'rising')}.")
        if best_window:
            parts.append(f"Post at {best_start} {best_day.lower()}.")

        return " ".join(parts)

    # ------------------------------------------------------------------ #
    # Action Items
    # ------------------------------------------------------------------ #

    def _generate_action_items(self, trends: dict[str, Any], sounds: dict[str, Any], timer: dict[str, Any]) -> str:
        """Build the "TODAY'S ACTION ITEMS" markdown section.

        Parameters
        ----------
        trends, sounds, timer:
            Raw module outputs.

        Returns
        -------
            Bulleted markdown list of concrete next steps.
        """
        lines: list[str] = []

        # Film recommendation — top sound
        sound_list = sounds.get("sounds", [])
        top_sound = sound_list[0] if sound_list else {}
        if top_sound:
            sound_name = top_sound.get("name", "a trending sound")
            artist = top_sound.get("artist")
            display = f'"{sound_name}"' + (f" - {artist}" if artist else "")
            lines.append(f'- **Film:** Use {display} for lip sync')
        else:
            lines.append("- **Film:** Check SoundScout — no strong sound picks today")

        # Post recommendation — best window
        windows = timer.get("windows", [])
        best_window = windows[0] if windows else {}
        if best_window:
            day = best_window.get("day", "today")
            start = best_window.get("start", "7:00 PM")
            lines.append(f"- **Post:** {day} {start} (optimal window)")
        else:
            lines.append("- **Post:** Default to Tuesday–Thursday 6:00–9:00 PM")

        # Hashtag recommendation — top 3 hashtags
        hashtags = trends.get("hashtags", [])
        top_tags = [h["name"] for h in hashtags[:3] if h.get("name")]
        if top_tags:
            lines.append(f"- **Hashtags:** {' '.join(top_tags)}")
        else:
            lines.append("- **Hashtags:** #fitcheckvibes #OOTD #outfitinspo")

        return "\n".join(lines)

    # ------------------------------------------------------------------ #
    # Brief Assembly
    # ------------------------------------------------------------------ #

    def _assemble_brief(
        self,
        tldr: str,
        trends: dict[str, Any],
        sounds: dict[str, Any],
        timer: dict[str, Any],
        action_items: str,
    ) -> str:
        """Stitch together the final markdown document.

        Returns
        -------
            Complete markdown string ready to write to disk.
        """
        today_str = datetime.now(timezone.utc).strftime("%d %B %Y")

        lines: list[str] = [
            f"# DAILY BRIEF — {today_str}",
            "",
            "## TL;DR",
            tldr,
            "",
            "## Trend Radar",
            trends.get("markdown", "*Trend Radar data unavailable.*"),
            "",
            "---",
            "",
            "## Sound Scout",
            sounds.get("markdown", "*Sound Scout data unavailable.*"),
            "",
            "---",
            "",
            "## Post Timer",
            timer.get("markdown", "*Post Timer data unavailable.*"),
            "",
            "---",
            "",
            "## TODAY'S ACTION ITEMS",
            action_items,
            "",
            f"---\n*Generated {datetime.now(timezone.utc).isoformat()} UTC | ViralFlow Daily Brief*",
        ]

        return "\n".join(lines)

    # ------------------------------------------------------------------ #
    # Persistence
    # ------------------------------------------------------------------ #

    def _write_brief(self, content: str) -> Path:
        """Write the markdown brief to ``data/cache/YYYY-MM-DD_daily_brief.md``.

        Parameters
        ----------
        content:
            Markdown string from :meth:`_assemble_brief`.

        Returns
        -------
            Absolute path to the written file.
        """
        today = date.today().isoformat()
        path = self.output_dir / f"{today}_daily_brief.md"
        path.write_text(content, encoding="utf-8")
        logger.info("Markdown brief written to %s", path)
        return path.resolve()

    def _cache_structured(self, trends: dict[str, Any], sounds: dict[str, Any], timer: dict[str, Any]) -> None:
        """Save a structured JSON snapshot to the cache for ``results_logger.py``.

        The snapshot contains the raw module outputs (minus large markdown
        strings to keep size reasonable) plus metadata.
        """
        today = date.today().isoformat()
        snapshot: dict[str, Any] = {
            "date": today,
            "generated_at": datetime.now(timezone.utc).isoformat(),
            "region": CONFIG.region,
            "content_type": CONFIG.content_type,
            "trend_radar": {
                "hashtags": trends.get("hashtags", []),
                "captions": trends.get("captions", []),
            },
            "sound_scout": {
                "sounds": sounds.get("sounds", []),
                "downloaded_path": sounds.get("downloaded_path"),
            },
            "post_timer": {
                "windows": timer.get("windows", []),
                "sources": timer.get("sources", []),
            },
        }

        cache_path = self.output_dir / f"{today}_daily_brief.json"
        try:
            cache_path.write_text(json.dumps(snapshot, indent=2, default=str), encoding="utf-8")
            logger.info("Structured cache written to %s", cache_path)
        except Exception as exc:
            logger.warning("Failed to write structured cache: %s", exc)


# --------------------------------------------------------------------------- #
# CLI entry point
# --------------------------------------------------------------------------- #

if __name__ == "__main__":
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
    )

    async def _main() -> None:
        orchestrator = DailyBriefOrchestrator()
        path = await orchestrator.run()
        print(f"Daily brief written to: {path}")

    asyncio.run(_main())
