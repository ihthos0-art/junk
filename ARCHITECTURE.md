# ViralFlow — Architecture

Database schema, file storage, error handling, security, and testing strategy.

---

## Database Schema

### `viral_patterns.db` (SQLite)

```sql
CREATE TABLE viral_patterns (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    source_url TEXT NOT NULL,
    views INTEGER,
    likes INTEGER,
    duration REAL,
    hook_type TEXT,          -- "curiosity_gap", "visual_reveal", "mid_action", "controversial_take"
    hook_strength TEXT,      -- "weak", "average", "strong"
    transition_type TEXT,    -- "xfade", "jump_cut", "zoom_pulse", "smoothleft", "circlecrop"
    editing_style TEXT,      -- "minimal", "high_energy", "cinematic", "raw"
    aesthetic_tags TEXT,     -- JSON array: ["Y2K", "feminine", "streetwear"]
    sound_name TEXT,
    sound_sync_offset REAL,  -- seconds from start where key sync moment lands
    has_text_overlay BOOLEAN,
    text_content TEXT,
    text_style TEXT,         -- "curiosity_gap", "controversial", "pov", "question"
    length_verdict TEXT,     -- "too_short", "perfect", "too_long"
    content_type TEXT,       -- "fit-check", "lip-sync", "other"
    match_confidence REAL,   -- 0-100, niche match score from Qwen3 VL
    scraped_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE INDEX idx_content_type ON viral_patterns(content_type);
CREATE INDEX idx_hook_strength ON viral_patterns(hook_strength);
CREATE INDEX idx_scraped_at ON viral_patterns(scraped_at);
CREATE INDEX idx_transition_type ON viral_patterns(transition_type);
CREATE INDEX idx_editing_style ON viral_patterns(editing_style);
```

### `performance_log.db` (SQLite)

```sql
CREATE TABLE performance_log (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    video_id TEXT NOT NULL,
    brief_date DATE,         -- which Daily Brief was used
    sound_used TEXT,
    hashtags_used TEXT,      -- JSON array
    post_time TIMESTAMP,
    followed_brief BOOLEAN,  -- did creator follow recommendation?
    views INTEGER,
    likes INTEGER,
    shares INTEGER,
    saves INTEGER,
    comments INTEGER,
    fyp_percentage REAL,     -- traffic source breakdown
    completion_rate REAL,
    posted_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE INDEX idx_brief_date ON performance_log(brief_date);
CREATE INDEX idx_followed_brief ON performance_log(followed_brief);
```

### Cache Layer (`data/cache/`)

- File-based cache: `cache/YYYY-MM-DD_module_name.json`
- Deduplication key: URL + day
- TTL: 24 hours for trend data, 7 days for viral patterns
- Eviction: LRU, max 100 files per module

---

## File Storage & Naming Conventions

```
data/
├── inbox/                    # Raw footage from phone/camera
│   └── 2025-05-21_fitcheck_01_raw.mp4
├── sounds/                   # Downloaded trending sounds
│   └── 2025-05-21_espresso_sped_up.mp3
├── editing/                  # Auto-Editor working files
│   ├── 2025-05-21_fitcheck_01/
│   │   ├── edl.json
│   │   ├── rough_cut.mp4
│   │   └── final_render.mp4
│   └── failed/               # Failed renders for debugging
├── output/                   # Human-reviewed, ready-to-post
│   └── 2025-05-21_fitcheck_01_ready.mp4
├── cache/
│   ├── 2025-05-21_trend_radar.json
│   ├── 2025-05-21_sound_scout.json
│   └── 2025-05-21_post_timer.json
└── video_states.jsonl        # Append-only state log
```

**Naming convention:**
`{YYYY-MM-DD}_{content_type}_{sequence}_{state}.{ext}`

---

## Error Handling & Resilience

### Retry Policy

| Failure Type | Retries | Backoff | Fallback |
|---|---|---|---|
| Scraper blocked | 3 | 5s, 15s, 60s | Use cached data from `data/cache/` |
| Ollama quota exhausted | 1 | Immediate | Auto-switch to backup model (Llama 4 Scout) |
| FFmpeg render failure | 2 | 10s, 30s | Output raw cut without effects; flag for manual fix |
| Invalid EDL JSON | 1 | Immediate | Use template defaults (skip AI cuts) |
| Network timeout | 3 | 5s, 15s, 60s | Log error, queue for retry in 1 hour |
| Disk full | 0 | N/A | Alert user, pause all rendering jobs |

### Circuit Breaker

- Scraper: if 3 consecutive failures, pause scraping for 4 hours, alert user
- AI model: if 5 consecutive quota errors, switch to local mode for 24 hours
- Auto-Editor: if 2 consecutive render failures, switch to "rough cut only" mode

### Graceful Degradation Rules

1. **Trend Radar fails** → Use yesterday's cached brief + generic hashtags from config
2. **Sound Scout fails** → Use last week's top sound + manual user override
3. **Auto-Editor fails** → Output raw footage with auto-captions only (no cuts/transitions)
4. **Video Coach fails** → Post without coaching (user assumes risk)
5. **TikTokAutoUploader fails** → Queue video for next scheduled time window

---

## Security & Privacy

### Credential Storage

- TikTok login (for Creative Center analytics): stored in **OS keyring** (`keyring` Python library), NOT in `config.py`
- `config.py` holds only non-sensitive settings (region, niche, posting days)
- Proxy credentials: also in OS keyring, referenced by alias in `config.py`
- Ollama Pro API key: in `~/.ollama/config` (standard location), never duplicated in this repo

### Session Security

- Playwright browser contexts are isolated per module
- Cookie jars stored in `data/cookies/` (SQLite format), encrypted at rest via Fernet key derived from OS keyring
- Sessions auto-refreshed before every scrape run
- Session TTL: 24 hours (TikTok forces re-auth after this)

### Data Retention

- Raw footage: deleted 30 days after posting (configurable in `config.py`)
- Viral patterns: kept indefinitely (small, valuable for coaching)
- Performance logs: kept indefinitely (for trend analysis)
- Cache: auto-evicted after 7 days
- Failed renders: kept 7 days for debugging, then purged

### Privacy Notes

- All processing is local — no video content leaves your machine except when uploaded to TikTok
- Downloaded TikTok videos are for personal analysis only
- No user tracking, analytics, or telemetry in the tool itself

---

## Testing Strategy

```
tests/
├── conftest.py               # Shared fixtures
├── test_core/
│   ├── test_scraper.py       # Mock Playwright with `pytest-playwright`
│   ├── test_llm_client.py    # Mock Ollama HTTP responses
│   ├── test_cache.py         # Temp dir fixtures
│   └── test_models.py        # Pydantic validation edge cases
├── test_modules/
│   ├── test_trend_radar.py   # Mock HTML → assert expected hashtags
│   ├── test_sound_scout.py   # Mock Tokchart → assert sound ranking
│   ├── test_video_spy.py     # Mock yt-dlp + mock Qwen3 VL frames → assert report fields
│   ├── test_video_coach.py   # Mock viral_patterns.db → assert critique output
│   └── test_auto_editor.py   # Mock EDL + mock FFmpeg → assert output file exists
├── test_integration/
│   └── test_full_pipeline.py # End-to-end: raw footage → ready video (uses real FFmpeg, mocks AI)
└── fixtures/
    ├── mock_tiktok_page.html
    ├── mock_tokchart_page.html
    ├── sample_viral_video.mp4
    └── sample_sound.mp3
```

### Mock Strategies

| External Dependency | Mock Approach |
|---|---|
| Playwright / browser | `pytest-playwright` + saved HTML fixtures |
| Ollama / Qwen3 VL | HTTP mock server on `localhost:11434` returning canned JSON |
| FFmpeg | Real binary (it's deterministic), but mock with `ffmpeg-python` stubs for speed |
| TikTokAutoUploader | Mock its CLI calls, assert correct args passed |
| yt-dlp | Mock download — copy sample video to expected path |

### Test Coverage Targets

- Core utilities: 90%+
- Module logic: 80%+
- Integration pipeline: 60%+ (E2E tests are expensive)
