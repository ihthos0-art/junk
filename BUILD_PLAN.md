# ViralFlow — Build Plan

What to build, what to use, and in what order.

---

## Files to Build

```
workflow/
├── core/
│   ├── scraper.py           # Shared Playwright context + stealth config + retry logic
│   ├── llm_client.py        # Unified Ollama API wrapper (text + image support)
│   ├── cache.py             # SQLite/JSON cache layer — deduplication, dated snapshots
│   └── config.py            # Pydantic settings (region, niche, model mode, proxy)
├── modules/
│   ├── trend_radar.py       # Module 1 — hashtags + captions
│   ├── sound_scout.py       # Module 2 — sounds from Tokchart
│   ├── post_timer.py        # Module 3 — post timing (Creative Center + Tokchart)
│   ├── video_spy.py         # Module 4 — download + frame extract + vision analysis
│   ├── batch_video_spy.py   # Module 4b Phase 1 — batch URL analysis for viral patterns
│   ├── viral_discovery.py   # Module 4b Phase 2 — auto-discover viral videos via Playwright
│   ├── video_coach.py       # Module 5 — critique your video against viral patterns
│   ├── auto_editor.py       # Module 6 — AI-driven hands-free video editing
│   ├── edl_engine.py        # EDL JSON validator + FFmpeg filter graph generator
│   └── capcut_bridge.py     # Optional: FFmpeg rough cut → capcut-cli draft
├── templates/
│   ├── fit-check.yaml       # Auto-Editor template for fit-checks
│   └── lip-sync.yaml        # Auto-Editor template for lip-syncs
├── ui/
│   ├── video_coach_ui.py    # Gradio drag-and-drop interface (~30 lines)
│   └── auto_editor_ui.py    # Gradio: drag raw footage + sound, pick template, click "Edit"
├── data/
│   ├── viral_patterns.db    # Structured viral video patterns (Video Spy writes, Video Coach reads)
│   ├── cache/               # Dated scrape snapshots, deduplicated by URL + day
│   ├── inbox/               # Raw footage drops here (filmed on phone, synced via ADB or cloud)
│   ├── editing/             # Auto-Editor working files (EDL JSON, rough cuts, temp renders)
│   ├── output/              # Final TikTok-ready videos ready for review + upload
│   └── sounds/              # Downloaded trending sounds (.mp3) for Auto-Editor beat sync
├── tests/                   # pytest suite — unit + integration + mock strategies
│   ├── test_core/
│   ├── test_modules/
│   └── conftest.py          # Shared fixtures (mock Ollama, mock Playwright, temp dirs)
├── results_logger.py        # Track which brief/sound/time was used + post-performance feedback
├── state_machine.py         # Video lifecycle state manager (raw → editing → review → posted)
├── daily_brief.sh           # Orchestrator — runs Modules 1+2+3, outputs daily_brief.md
├── requirements.txt         # Python dependencies
└── DESIGN.md                # Visual identity spec for ViralFlow UI (Google Stitch format)
```

**TikTokAutoUploader** is installed separately as a pip package — not inside this folder.

---

## What You Build vs What You Use

| Module | Approach | Effort |
|--------|---------|--------|
| Trend Radar | Build — adapt PyTok scraping patterns | Medium-High (lazy-loading, regional filters) |
| Sound Scout | Build — scrape Tokchart with Playwright | Low |
| Post Timer | Build — Creative Center analytics + Tokchart cross-validation | High (data source problem) |
| Video Spy | Build from scratch — yt-dlp + ffmpeg + Qwen3 VL | High |
| Video Coach | Build from scratch — same pipeline + structured DB query | Low-Medium (reuses Video Spy, adds DB + UI) |
| Auto-Editor | Build from scratch — FFmpeg + AI analysis + template system + optional CapCut bridge | High (biggest time saver in the stack) |
| Posting/Scheduling | **Use TikTokAutoUploader directly** | Zero — already built |
| Shared Infrastructure | scraper.py, llm_client.py, cache.py, config.py, models.py | Medium (write once, used by all) |
| State Machine | Build — video lifecycle tracker + async job queue | Low (simple JSONL + asyncio) |
| Testing | Build — pytest suite with mocks for all external deps | Medium (prevents regressions) |

---

## What You Configure Once

In `config.py` you set:
- Your region (e.g. UK, US)
- Your content type (lipsync, fit check)
- Your niche keywords (fashion, outfit, style)
- Your preferred posting days
- `VISION_MODE` = `"local"` or `"cloud"`
- Optional: proxy settings for scraper rotation

**Login requirements:**
- **No login:** Trend Radar (Creative Center trending page), Sound Scout (Tokchart), Video Spy (public TikTok URL + yt-dlp)
- **Free TikTok creator account required:** Post Timer (Creative Center analytics for precise time windows). Credentials stored in **OS keyring** (`keyring` library), never in plaintext files.
- **Ollama Pro account required:** All AI model usage (already subscribed)

Everything else is automatic.

---

## Build Order

1. `requirements.txt` + `config.py` + `core/` package — foundation + shared infrastructure
2. Install TikTokAutoUploader — **validate sound search works with Tokchart-derived names** (critical blocker if it fails)
3. Module 2: Sound Scout — scrape Tokchart (simplest scraper, good warm-up)
4. Module 1: Trend Radar — hashtags + Kimi K2.5 caption generation
5. Module 3: Post Timer — Creative Center analytics + Tokchart cross-validation
6. `daily_brief.sh` — ties Modules 1+2+3 together, auto-runs via cron
7. Module 4: Video Spy — yt-dlp + ffmpeg + Qwen3 VL (most complex, highest value)
8. Module 4b: Viral Pattern Discovery — batch URL analysis (Phase 1). Auto-discovery (Phase 2, later)
9. Module 5: Video Coach — reuses Video Spy pipeline + `viral_patterns.db` + Gradio UI
10. Module 6: Auto-Editor — FFmpeg + AI analysis + template system + optional CapCut bridge (biggest time saver)
11. `state_machine.py` + `tests/` + data dirs (`inbox/`, `editing/`, `output/`, `sounds/`) — foundational infrastructure for file lifecycle, async jobs, and validation
12. `results_logger.py` — feedback loop to validate if briefs actually improve performance
