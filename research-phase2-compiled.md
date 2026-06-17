# ViralFlow Research — Viral Discovery, Qwen3 VL Classification, CapCut Trends, DB Architecture

Compiled from 4 research agents. May 22, 2026.

---

## 1. TikTok Viral Video Discovery (Programmatic)

### Best Methods

| Method | Tool | Pros | Cons |
|--------|------|------|------|
| Creative Center API | `techgokdeniz/tiktok-creative-center-api` | Official data, 71 countries, sort by views | Reverse-engineered, could break |
| Playwright + XHR intercept | Custom | Gets hashtag feeds, real engagement | Heavy anti-bot, needs proxies |
| yt-dlp | yt-dlp (Jan 2026+) | Reliable download + metadata | Not for discovery, just download |
| Managed service | Apify, Crawlkit | Hands-off | Paid, not local |

### Anti-Bot Reality (2026)

TikTok is one of the most heavily defended platforms:

| Layer | What They Do | How We Beat It |
|-------|-------------|----------------|
| Custom JS VM | Dynamic signatures (`_signature`, `X-Bogus`) tied to device + timestamp | Playwright (real browser execution) |
| Proof-of-Work | Computational hash challenges | Let browser handle it |
| Device Fingerprinting | 40+ signals: Canvas, WebGL, fonts, audio, screen | Stealth plugins + consistency |
| TLS Fingerprinting | Detects OpenSSL vs BoringSSL | `curl_cffi` or `tls-client` |
| Behavioral Biometrics | Mouse trajectories, scroll velocity, click timing | Randomized delays (3-10s), human-like curves |
| IP Reputation | Blocks datacenter IPs | Residential/mobile proxies |

**Volume limits (residential IP):**
- ~200 requests/day per IP
- 10 IPs = ~14K requests/week
- Add 3-10 second randomized delays between actions

### Recommendation

**Phase 1:** Manual URL collection + batch Video Spy (no scraping needed)
**Phase 2:** Use reverse-engineered Creative Center API for trending discovery, Playwright only for deep hashtag scraping

---

## 2. Qwen3 VL 32B — Video Classification & Analysis

### Genre Classification Accuracy

| Task | Accuracy | Notes |
|------|----------|-------|
| Fit-check vs lip-sync vs other (3-8 frames) | **75-85%+** | With good prompting + rubric |
| Video QA (VideoMME) | 76.6% | Best open-source |
| Temporal event localization | Strong | Interleaved-MRoPE encoding, second-level alignment |

### Aesthetic Matching

- **Can do it** via few-shot prompting: "Here are 3 frames of my aesthetic. Rate how closely this new video matches"
- **Accuracy:** Reliable relative ranking (which video matches better), treat absolute scores as directional
- **Bug:** Multi-turn conversation bug (#181) — repeats first response. Workaround: fresh conversation per video or batch all into single prompt
- **Alternatives for strict aesthetic scoring:** ArtiMuse (InternVL-3), AesR1 (Qwen2.5-VL-7B with RL)

### Editing Pattern Extraction

- **Transitions:** Strong evidence. TransVLM research shows Qwen3-VL can classify transitions from frame windows (cuts, dissolves, fades, wipes)
- **Text overlay style:** Can describe font, placement, animation from frames (OCR covers 32 languages)
- **Color grading:** Can describe palette, contrast, tone. Precise LUT parameters need custom prompting
- **Effects:** General detection plausible, specific filter ID (e.g., "Gaussian blur 8px") is beyond validated research

### Token Costs (Ollama Pro)

**Per video analysis:**
- 3 frames: ~588 visual tokens + prompt (~200) + output (~200) = ~1,000 tokens
- 8 frames: ~1,568 visual tokens (with temporal merge: ~784) + prompt/output = ~1,500 tokens
- **10 videos/week: ~15,000 tokens/week** (way under Pro limits)

**Ollama Pro:** $20/month, GPU-time based, 50x Free tier. 10 videos/week is trivial.

### Model Comparison

| Model | Video QA | Aesthetic | Transitions | Best For |
|-------|----------|-----------|-------------|----------|
| **Qwen3-VL-32B** | 76.6% VideoMME | Good (raw) | SOTA backbone | **Best all-rounder** |
| Qwen3-VL-235B | 79.2% | Good | Same | Maximum accuracy, 143GB |
| InternVL2.5-78B | 72.1% | ArtiMuse built on it | Good | Split performance |
| LLaVA-OneVision-7B | ~65% | Baseline | Baseline | Lightweight only |

**Verdict:** Qwen3-VL-32B is production-viable. Use it as primary. Supplement with ArtiMuse/AesR1 only if aesthetic scoring needs to be expert-level.

---

## 3. CapCut Template Trends (2026)

### Trend Speed

- **Monthly anchors:** Seasonal aesthetics, album drops, cultural moments
- **Weekly waves:** Specific formats spike and saturate in 7-14 days
- **Optimal window:** Replicate within 24-48 hours of trend peak
- **Remix culture:** Week 1 = invention, Week 2 = iteration, Week 3 = parody

### Top Sources

| Source | What You Get | Effort |
|--------|-------------|--------|
| **r/CapCut** (189K members) | Template requests, trend breakdowns, hidden gems | Low |
| **Discord ReelMasters Academy** (33K) | Exclusive drops, critique channels, early access | Medium |
| **HeyOrca Weekly Trends** | Specific audio/template pairings, updated weekly | Low |
| **CapCut "For You" feed** | Algorithm surfaces trending templates for you | Zero |
| **#capcuttemplate** (14.4B views) | Real-time discovery of what's actively used | Low |

### Auto-Detection Tools

| Tool | Technique | Detects |
|------|-----------|---------|
| TikTok-Analyzer (GitHub) | OpenCV + Whisper + NLP | Face/object, speech, sentiment, audio |
| TikTok Agent (GitHub) | PyTorch + OpenCV motion scoring | Visual interest, motion energy, hook moments |
| TransVLM | Qwen3-VL + optical flow | Shot transitions (cuts, dissolves, fades) |
| pyCapCut | JSON parser | Programmatic template manipulation |

### Recommendation

**Manual research workflow (30 min/week):**
1. Check HeyOrca trends Monday morning
2. Browse r/CapCut for 10 min
3. Note 2-3 templates to try
4. System auto-detects patterns from your viral videos via TransVLM/Qwen3-VL

**Auto-detection pipeline:**
1. Download viral video
2. Extract frames
3. Qwen3-VL detects transitions, text style, effects
4. Write to `viral_patterns.db` (transition_type, editing_style)
5. Monthly review suggests template updates

---

## 4. Viral Pattern Database Architecture

### Schema Recommendation

**SQLite for MVP** (what we use now):
- Simple, file-based, zero setup
- Good for 10K-100K records
- Fast enough for Coach queries

**PostgreSQL + pgvector for scale** (future migration):
- Hybrid SQL + vector search
- Supports embeddings for similarity matching
- Handles 100K+ records easily

### Key Tables

```sql
-- Core patterns (what we have now, extended)
viral_patterns (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    source_url TEXT NOT NULL,
    views INTEGER,
    likes INTEGER,
    duration REAL,
    hook_type TEXT,          -- "curiosity_gap", "visual_reveal", "mid_action", "controversial_take"
    hook_strength TEXT,      -- "weak", "average", "strong"
    transition_type TEXT,    -- "xfade", "jump_cut", "zoom_pulse", "smoothleft"
    editing_style TEXT,      -- "minimal", "high_energy", "cinematic", "raw"
    aesthetic_tags TEXT,     -- JSON array: ["Y2K", "feminine"]
    sound_name TEXT,
    sound_sync_offset REAL,
    has_text_overlay BOOLEAN,
    text_content TEXT,
    text_style TEXT,         -- "curiosity_gap", "controversial", "pov", "question"
    length_verdict TEXT,
    content_type TEXT,       -- "fit-check", "lip-sync", "other"
    match_confidence REAL,   -- 0-100
    scraped_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- For future pgvector migration:
-- content_embeddings (video_id, visual_embedding vector(512), audio_embedding vector(512), ...)
-- viral_tiers (video_id, virality_score, growth_curve_type)
```

### Pattern Drift Strategy

| Age | Weight | Reason |
|-----|--------|--------|
| 0-7 days | Full (1.0) | Hot trends |
| 7-30 days | Decay λ=0.05/day | Moderate relevance |
| 30-90 days | Decay λ=0.15/day | Fading relevance |
| 90+ days | Archived | Historical reference only |

**Formula:** `weight = exp(-λ * age_days)`

**Why keep old data?**
- Detects cyclical trends (e.g., "this aesthetic resurges every 3 months")
- Netflix Prize research: modeling temporal dynamics beats discarding old data

### Statistically Significant Benchmarks

- **50-100 distinct patterns** (combinations of hook + transition + text + aesthetic)
- **200-500 videos per pattern** for stable metrics
- **30-day rolling window** with exponential decay
- Queries Coach needs:
  ```sql
  SELECT AVG(duration), AVG(sound_sync_offset), 
         COUNT(CASE WHEN has_text_overlay THEN 1 END) * 100.0 / COUNT(*) as text_rate,
         mode(transition_type) as common_transition
  FROM viral_patterns
  WHERE content_type = 'fit-check'
    AND scraped_at >= date('now', '-30 days')
    AND match_confidence >= 70
  ```

### Two-Stage Query (Future)

```
Stage 1: Metadata filter (SQL)
  WHERE content_type='fit-check' AND scraped_at >= -30 days

Stage 2: Vector similarity (pgvector)
  ORDER BY fused_embedding <=> query_embedding

Stage 3: Re-rank
  Apply engagement weights + temporal decay
```

---

## 5. How Auto-Editor Makes Creative Decisions

### Three Inputs

1. **Template (YAML)** — the toolbox: available transitions, effects, fonts, safe zones
2. **Qwen3 VL analysis of YOUR footage** — picks which tool to use based on visual events
3. **librosa audio analysis** — finds beats, drops, sync points

### Decision Tree (Priority Order)

| Step | Condition | Action | Source |
|------|-----------|--------|--------|
| 1 | Dead air > template threshold | Cut | Qwen3 VL detects standing still |
| 2 | Reveal frame vs beat drop drift > 0.2s | Trim to align | Qwen3 VL + librosa |
| 3 | Dead segment > 2s, no visual info | Cut or speed ramp | Qwen3 VL detects slow walk |
| 4 | No text overlay detected | Add hook text (upper third) | Template default + Kimi text gen |
| 5 | Visual event + beat drop align | Zoom pulse (1.15x) | Qwen3 VL + librosa |
| 6 | Outfit reveal detected | xfade transition | Qwen3 VL + template mapping |
| 7 | Expression peak detected | jump_cut transition | Qwen3 VL + template mapping |
| 8 | Speech detected | Burn captions (word-by-word) | faster-whisper + template style |
| 9 | Beat drop with no visual event | Subtle zoom (1.05x) or nothing | librosa + template setting |

### Text Generation (Kimi K2.5)

- Input: trending sound name, niche keywords, top 3 viral hooks from DB
- Output: curiosity-gap text like "she said this was too much but i wore it anyway"
- Not from template — template only defines font/position/style

---

## 6. How Video Coach Gets Benchmarks

### Data Source

`viral_patterns.db` — populated by Video Spy + Viral Pattern Discovery

### Query Pattern

```sql
SELECT 
    AVG(duration) as avg_duration,
    AVG(sound_sync_offset) as avg_sync_drift,
    COUNT(CASE WHEN has_text_overlay THEN 1 END) * 100.0 / COUNT(*) as text_rate,
    mode(transition_type) as common_transition,
    mode(hook_type) as common_hook
FROM viral_patterns
WHERE content_type = 'fit-check'
  AND scraped_at >= date('now', '-30 days')
  AND match_confidence >= 70
```

### Scoring Rubric

| Category | Weak (1-3) | OK (4-6) | Good (7-8) | Viral (9-10) |
|----------|-----------|----------|------------|--------------|
| Hook | Standing still >1s | Some movement | Strong eye contact | Mid-action + scroll-stop text |
| Duration | <6s or >20s | 16-20s | 10-15s | 7-12s sweet spot |
| Sound Sync | Drift >0.5s | Drift 0.2-0.5s | Drift <0.2s | Perfect on-beat |
| Text | Missing | Weak copy | Good curiosity gap | Strong copy + perfect placement |
| Energy | Bored | Moderate | High, matches sound | Contagious |

**Weighted overall:** Hook (2x), Duration (1.5x), Sound Sync (2x), others 1x.

| Score | Verdict |
|-------|---------|
| <5 | DO NOT POST |
| 5-6 | NEEDS WORK |
| 7-8 | GOOD |
| 9-10 | POST |

---

## 7. Re-Edit Loop

**Config:**
```python
AUTO_POST = False
COACH_AUTO_REEDIT = True
COACH_MAX_REEDITS = 2
MIN_SCORE_TO_POST = 6.5
```

**What can be auto-fixed:**
- Cut dead air: **Yes**
- Cut dead segment: **Yes**
- Speed ramp: **Yes**
- Move text position: **Yes**
- Add missing text: **Yes**
- Fix beat sync drift: **Yes**
- Change transition: **Yes**
- Re-film (bad lighting): **No** → human must re-shoot

**Safety limits:**
- Max 2 re-edits
- Score must improve by ≥0.5 each time
- If max reached and still <7 → human decides

---

## 8. Approval Gates

Nothing auto-posts. Three checkpoints:

| # | Checkpoint | Your Action |
|---|-----------|-------------|
| 1 | Auto-Editor output | Review 30-60s. Approve, regenerate, or reject |
| 2 | Coach score | Approve (≥7), auto-fix, or manual edit |
| 3 | Final post | **YOU click POST. System never auto-posts.** |

---

## Sources

- [Qwen3-VL Technical Report](https://www.aifasthub.com/papers/2511.21631)
- [TransVLM Paper](https://arxiv.org/html/2604.27975)
- [TikTok Anti-Bot: Castle.io](https://blog.castle.io/what-tiktoks-virtual-machine-tells-us-about-modern-bot-defenses/)
- [TikTok Scraping Guide 2026](https://alterlab.io/blog/how-to-scrape-tiktok-complete-guide-for-2026)
- [CapCut Trends HeyOrca](https://www.heyorca.com/blog/capcut-trends-and-templates)
- [pgvector HN](https://news.ycombinator.com/item?id=34966045)
- [Collaborative Filtering with Temporal Dynamics (Koren 2010)](https://cacm.acm.org/research/collaborative-filtering-with-temporal-dynamics/)
- [MicroLens Benchmark](https://arxiv.org/pdf/2309.15379)
- [yt-dlp TikTok Fix](https://github.com/yt-dlp/yt-dlp/issues/15672)
- [tiktok-creative-center-api](https://github.com/techgokdeniz/tiktok-creative-center-api)
- [TikTok-Analyzer](https://github.com/kariemoorman/tiktok-analyzer)
- [pyCapCut](https://github.com/GuanYixuan/pyCapCut)
- [ArtiMuse](https://github.com/thunderbolt215/ArtiMuse)
- [AesR1](https://github.com/ssssmark/AesR1)

---

*Compiled: May 22, 2026*
