# ViralFlow — Workflow

How the full system works end-to-end, from morning brief to posted video.

---

## Big Picture Flow

```
Morning Brief
    |
    ├── Module 1: Trend Radar  ──▶  today's hashtags + caption templates
    ├── Module 2: Sound Scout  ──▶  rising sounds for lipsync / fit check
    └── Module 3: Post Timer   ──▶  best times to post today

        ▼
Plan your video using the brief

        ▼
Module 4: Video Spy
    └── Paste a viral TikTok URL
    └── AI downloads + watches it
    └── Returns: hook breakdown, length, what to copy, step-by-step instructions

        ▼
Module 4b: Viral Pattern Discovery (Weekly, Auto)
    └── Discovers viral videos in your niche
    └── Classifies by content type + aesthetic match
    └── Writes patterns to viral_patterns.db
    └── Updates Coach benchmarks

        ▼
You film your video → drop raw footage into data/inbox/

        ▼
Module 6: Auto-Editor (hands-free editing)
    └── AI analyzes raw footage + sound
    └── Generates Edit Decision List (EDL)
    └── FFmpeg renders TikTok-ready video
    └── Optional: capcut-cli polish
    └── Output: data/output/ready_*.mp4

        ▼
Module 5: Video Coach
    └── Upload your edited video
    └── AI watches it and critiques it
    └── Returns: hook score, length fix, energy feedback, editing check

        ▼
Post at the time Post Timer recommended (via TikTokAutoUploader)
        ▼
Module 7: Results Logger
    └── Records which brief/sound/time was used
    └── Compares performance vs no-brief baseline
Repeat 3–5x per week
```

---

## Daily Brief Orchestrator

**Purpose:** One command runs Modules 1–3 every morning and delivers a single combined brief so you know exactly what to do today.

```bash
./workflow/daily_brief.sh
```

Runs: Trend Radar + Sound Scout + Post Timer → outputs one `daily_brief.md` file

**Daily Brief Output includes:**
- Today's trending hashtags + caption templates
- Rising sounds for your niche (with usage count and lifecycle phase)
- Best posting windows today
- **Content batching reminder:** "Film Day = Tuesday. Edit Day = Wednesday. Post Wed–Fri."
- **Duet opportunity:** 1 trending sound + 1 creator in 10K–100K range already using it

Can be scheduled with cron (Linux/Mac) or Task Scheduler (Windows) to run automatically every morning at 9 AM.

**Caching:** Each module checks `data/cache/` before scraping. If today's cached result exists, it skips the scrape and uses the cache — saves bandwidth and reduces anti-bot trigger risk.

**File:** `workflow/daily_brief.sh`

---

## Video Lifecycle State Machine

Every video moves through defined states. Modules read/write state transitions.

| State | Meaning | Next States |
|---|---|---|
| `raw` | Footage dropped in `data/inbox/` | `analyzing` |
| `analyzing` | Auto-Editor running AI analysis + EDL generation | `editing`, `failed_analysis` |
| `editing` | FFmpeg rendering + optional capcut-cli polish | `review`, `failed_render` |
| `review` | Human review (30–60s glance) | `coaching`, `rejected` |
| `coaching` | Video Coach critique against viral patterns | `approved`, `needs_fix` |
| `approved` | Ready to post. Linked to Daily Brief recommendation. | `posted` |
| `posted` | TikTokAutoUploader confirmed upload | `archived` |
| `archived` | Performance logged in results_logger | — |
| `failed_*` / `rejected` | Error or human rejection. Moves to `data/editing/failed/` | `raw` (retry) |

**State transitions are logged in `data/video_states.jsonl`** — append-only, one line per transition. Modules query current state before acting.

---

## Async Orchestration Layer

Long-running tasks must not block the UI.

**Architecture:** Simple asyncio job queue (no Celery/RQ needed for single-user tool).

| Task | Duration | Strategy |
|---|---|---|
| Trend Radar scrape | 30–60s | Background thread, cache result |
| Sound Scout scrape | 30–60s | Background thread, cache result |
| Video Spy analysis | 60–120s | Async task, progress via state machine |
| Auto-Editor render | 5–10 min | Async task, renders in `data/editing/` |
| Video Coach critique | 60–120s | Async task, returns report JSON |

**Implementation:** Python `asyncio` + `asyncio.Queue` for job queue. Gradio UIs poll state machine every 2s for status updates.

---

## Inter-Module Data Contracts

Shared Pydantic models ensure every module speaks the same language.

```python
# core/models.py
class VideoState(BaseModel):
    video_id: str  # UUID or filename hash
    state: Literal["raw", "analyzing", "editing", "review", "coaching", "approved", "posted", "archived"]
    content_type: Literal["fit-check", "lip-sync", "edit"]
    sound_file: Path | None
    raw_file: Path
    output_file: Path | None
    created_at: datetime
    updated_at: datetime

class TrendBrief(BaseModel):
    date: date
    hashtags: list[HashtagRank]
    captions: list[str]
    duet_opportunity: DuetOpportunity | None

class SoundBrief(BaseModel):
    date: date
    sounds: list[SoundRank]
    downloaded: dict[str, Path]  # name → local .mp3 path

class EDL(BaseModel):
    video_id: str
    cuts: list[CutAction]
    text_overlays: list[TextOverlay]
    captions: CaptionConfig
    template: str  # "fit-check" or "lip-sync"
```

All modules import `core/models.py`. No module passes raw dicts.

---

## Data Refresh Strategy

### Daily (Automatic)
- Trending hashtags, sounds, captions
- Runs: 9 AM via cron (`daily_brief.sh`)
- Cache TTL: 24 hours

### Weekly (Automatic)
- Viral patterns: 10 videos analyzed, written to `viral_patterns.db`
- Posting times: Creative Center + Tokchart cross-validation
- Coach benchmarks: queries DB (last 30 days, ~40 patterns)
- Runs: Monday 9 AM via cron (`refresh_patterns.sh`)
- Quota: 120K image tokens/week (10 videos × 3 frames × 4K tokens)

### Monthly (Human Review + Auto-Suggest)
- YAML templates: analysis of DB suggests updates
- Aesthetic trends: Y2K → minimalist shifts detected
- Reference videos: your best-performing content
- Runs: First Monday of month
- Human approves all template changes

---

## Approval Gates — Human-in-the-Loop

| Checkpoint | What You See | Your Action |
|------------|-------------|-------------|
| **1. Auto-Editor** | Rough cut + EDL report | Review 30-60s. Approve, regenerate, or reject |
| **2. Coach** | Score 1-10 + fixes | Approve (≥7), auto-fix, or manual edit |
| **3. Final Post** | "Ready to post at 7:00 PM?" | **YOU click POST. Never auto-posts.** |

**Config:**
```python
AUTO_POST = False
COACH_AUTO_REEDIT = True
COACH_MAX_REEDITS = 2
MIN_SCORE_TO_POST = 6.5
```

**Auto-re-edit loop:**
```
Coach: 6/10, fix: "Cut first 1.2s"
    ↓
Auto-Editor patches EDL → re-renders
    ↓
Coach: 8/10
    ↓
"Approve to post?" [Approve] [Edit More]
```
