# ViralFlow — PRD (Product Requirements Document)

**What it is:** A local, fully free AI-powered workflow that helps a TikTok creator
(lip syncs + fit checks) go viral consistently — by finding trends, analyzing viral
videos with a vision model, and coaching your own content before you post.

**Powered by:** Python, Playwright, yt-dlp, Ollama Pro (Qwen3 VL 32B + Kimi K2.5/K2.6), n8n (optional).
**Cost:** $0 beyond existing Ollama Pro subscription. Everything runs locally.

---

## How the Full Workflow Works (Big Picture)

```
Morning Brief
    │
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
You film your video

        ▼
Module 5: Video Coach
    └── Upload your video
    └── AI watches it and critiques it
    └── Returns: hook score, length fix, energy feedback, what to reshoot

        ▼
Post at the time Post Timer recommended
Repeat 3–5x per week
```

---

## Module 1 — Trend Radar

**Purpose:** Find what hashtags, topics, and caption styles are trending TODAY in
your niche (fashion, lipsync, fit check) so every video you post is timed correctly.

**How it works:**
1. Playwright opens TikTok Creative Center (no login needed)
2. Scrapes top trending hashtags filtered by your region and niche
3. Also scrapes Tokchart for hashtag view counts and momentum direction
4. Claude reads the raw data and outputs a ranked, ready-to-use brief

**Output (example):**
```
TODAY'S TREND BRIEF — 21 May 2026

Top Hashtags for Fit Check:
  1. #fitcheckvibes      — 42M views today, RISING ▲
  2. #OOTD               — 310M total, STABLE →
  3. #outfitinspo        — 18M views today, RISING ▲

Caption Templates (Claude-generated, ready to copy):
  • "pov: you said it was too much but i wore it anyway 🫦 #fitcheck #OOTD"
  • "rate this fit 1–10 👇 #fitcheckvibes #outfitinspo"
  • "the girls that get it, get it 🤍 #OOTD #fitcheck"
```

**File:** `workflow/trend_radar.py`
**Tools:** Playwright (scraping), Kimi K2.5/K2.6 via Ollama Pro (ranking + caption writing)

---

## Module 2 — Sound Scout

**Purpose:** Find trending TikTok sounds that are **rising but not yet saturated** —
the sweet spot for maximum algorithm push. Matched to your content type.

**How it works:**
1. Playwright opens Tokchart and TikTok Creative Center sounds tab
2. Scrapes sound name, current views, weekly growth rate
3. Claude filters for: rising sounds, sounds that match lipsync/fit check energy,
   sounds not yet overused
4. Returns a ranked list with a recommendation for each

**Output (example):**
```
TODAY'S SOUND BRIEF — 21 May 2026

Best for Lip Sync:
  1. "Espresso - Sabrina Carpenter (sped up)"
     Views: 2.1M this week | Trend: RISING FAST ▲▲ | Use it TODAY
  2. "Von Dutch - Charli xcx"
     Views: 890K this week | Trend: RISING ▲ | Good for 2–3 more days

Best for Fit Check:
  1. "Girl of the Year - bbno$"
     Views: 1.4M this week | Trend: RISING ▲▲ | Perfect fit check energy
  2. "MONTAGEM DA GLOCK (phonk)"
     Views: 620K this week | Trend: RISING ▲ | High energy reveal

AVOID (already peaked):
  - "Big Dawgs - Hanumankind"  |  Trend: DECLINING ▼
```

**File:** `workflow/sound_scout.py`
**Tools:** Playwright (scraping Tokchart + TikTok Creative Center), Kimi K2.5/K2.6 via Ollama Pro (filtering + ranking)

---

## Module 3 — Post Timer

**Purpose:** Find the exact times YOUR niche audience is most active so your videos
get pushed to the most people right after posting.

**How it works:**
1. Playwright scrapes timestamps of the top 20 most-viewed videos this week
   in hashtags: #fitcheck, #lipsync, #OOTD
2. Extracts when each video was posted (time + day)
3. Claude finds the pattern — which day/time combos appear most in top viral videos
4. Generates a weekly posting calendar for you

**Output (example):**
```
YOUR POSTING CALENDAR — Week of 21 May 2026

Best windows (based on viral video analysis in your niche):
  Tuesday    7:00 PM – 8:00 PM   ⭐⭐⭐ highest
  Wednesday  6:30 PM – 7:30 PM   ⭐⭐⭐ highest
  Thursday   7:00 PM – 9:00 PM   ⭐⭐⭐ highest
  Friday     5:00 PM – 7:00 PM   ⭐⭐
  Sunday     8:00 PM – 9:30 PM   ⭐⭐

Recommended schedule this week:
  Wed 21 May  →  post at 7:00 PM
  Thu 22 May  →  post at 7:30 PM
  Sat 24 May  →  post at 8:00 PM
```

**File:** `workflow/post_timer.py`
**Tools:** Playwright (scraping viral video timestamps), Kimi K2.5/K2.6 via Ollama Pro (pattern analysis)

---

## Module 4 — Video Spy (Vision Analysis)

**Purpose:** You paste a viral TikTok URL. The AI downloads it, watches every frame,
and tells you exactly what the video is doing and how to make your own version of it.

**How it works:**
1. `yt-dlp` downloads the video from the TikTok URL (free, open source)
2. Python extracts **3 key frames only** (0s, midpoint, final frame) — keeps Ollama Pro usage efficient
3. Qwen3 VL 32B via Ollama Pro receives the frames — best model for dynamic video + text overlay understanding
4. Returns a fully structured breakdown

**Usage note:** 3 frames ≈ ~4,000 image tokens per analysis. Keeps daily usage manageable on Pro plan.
Backup model if Qwen3 VL hits limits: **Llama 4 Scout** (natively multimodal, next best option).

**Output (example):**
```
VIDEO SPY REPORT
Source: [tiktok.com/...]
Views: 4.2M  |  Likes: 890K  |  Duration: 11s

HOOK ANALYSIS (first 3 seconds):
  Frame 0–1s: Creator already mid-expression, eyes wide, pointing at outfit
  Frame 1–2s: Quick spin to show full fit, beat drop hits exactly on spin
  Frame 2–3s: Text overlay fades in: "she said this was too much 😭"
  Hook type: Curiosity gap + visual reveal
  Hook strength: STRONG ✅

VIDEO STRUCTURE:
  0–3s  : Hook (outfit reveal + text)
  3–8s  : Main content (slow walk, second angle)
  8–11s : Ending freeze on best angle
  Length verdict: 11 seconds — PERFECT for fit check

SOUND:
  Sound: "Girl of the Year - bbno$"
  Key sync moment: spin lands exactly on the beat drop at 1.8s
  Why it works: upbeat energy matches the confidence of the outfit

WHAT MAKES IT VIRAL:
  ✅ Curiosity gap in text ("she said this was too much")
  ✅ Full outfit shown clearly
  ✅ Beat-synced transition
  ✅ Under 15 seconds (easy to rewatch)
  ✅ Ends on a strong frame

HOW TO MAKE YOUR VERSION:
  1. Start already in the outfit, mid-movement — do NOT start standing still
  2. Pick a sound with a beat drop around 1.5–2s in
  3. Time your spin/reveal to land exactly on that beat drop
  4. Add text overlay: write something that makes people curious or want to comment
  5. Keep it 10–12 seconds
  6. Film near a window (natural light, not ring light — softer look)
  7. Film at 7:00 PM tonight (see Post Timer)
```

**File:** `workflow/video_spy.py`
**Tools:** yt-dlp (download), Python (frame extraction), Qwen3 VL 32B via Ollama Pro (vision analysis)

---

## Module 5 — Video Coach (Critique Your Video)

**Purpose:** You upload your own video before posting. The AI watches it and gives
you specific, actionable feedback so you don't post something that won't perform.

**How it works:**
1. You provide path to your video file (or upload via simple local UI)
2. Same 3-frame extraction pipeline as Video Spy (usage efficient)
3. Qwen3 VL 32B analyzes YOUR video in critique mode via Ollama Pro
4. Compared against patterns found from viral videos in your niche

**Output (example):**
```
VIDEO COACH REPORT
Your file: my_fitcheck_21may.mp4
Duration: 18 seconds

HOOK (first 3 seconds): ⚠️ WEAK
  Issue: You start standing still for 1.2 seconds before moving
  Fix: Cut the first 1.2 seconds — start on the movement, not before it

LENGTH: ⚠️ TOO LONG
  Your video: 18 seconds
  Viral benchmark for fit checks: 10–13 seconds
  Fix: Cut the section from 12s–16s (the second slow-motion walk)
       It adds no new information and kills completion rate

ENERGY / EXPRESSIONS: ✅ GOOD
  Your expressions match the sound energy well
  Eye contact with camera is strong throughout — keep this

SOUND SYNC: ⚠️ NEEDS FIX
  Beat drop hits at 2.1s but your reveal happens at 3.4s
  Fix: Trim 1.3 seconds from the start so the reveal lands on the beat

TEXT OVERLAY: ❌ MISSING
  No text overlay detected
  Fix: Add a curiosity-gap caption — example: "would you wear this?"
       Place it at 0.5s so it's visible during the hook

OVERALL SCORE: 6/10
READY TO POST: No — fix hook, length, and add text overlay first
ESTIMATED IMPACT OF FIXES: could increase completion rate by ~30%
```

**File:** `workflow/video_coach.py`
**Tools:** Python (frame extraction), Qwen3 VL 32B via Ollama Pro (vision critique)

---

## Daily Brief Orchestrator

**Purpose:** One command runs Modules 1–3 every morning and delivers a single
combined brief so you know exactly what to do today.

```bash
./workflow/daily_brief.sh
```

Runs: Trend Radar + Sound Scout + Post Timer → outputs one `daily_brief.md` file

Can be scheduled with cron (Linux/Mac) or Task Scheduler (Windows) to run
automatically every morning at 9 AM.

**File:** `workflow/daily_brief.sh`

---

## AI Model Stack

### Vision Models (Video Spy + Video Coach)

**Qwen3 VL 32B** is the primary vision model — runs two ways depending on speed needs:

| Mode | How | Speed | Cost |
|------|-----|-------|------|
| **Local** | `ollama pull qwen3-vl:32b` — runs on your 128GB unified memory at Q8 GGUF + MTP | Slower (~34–36 GB used, ~86 GB free) | Free forever |
| **Cloud** | Ollama Pro — same model, runs on cloud GPUs | Faster | Uses Pro quota |

Use **local** when you're not in a rush (overnight analysis, batch runs).
Use **cloud** when you need results quickly (filming today, need feedback now).

Config in `config.py` lets you switch with one line:
```python
VISION_MODE = "local"   # or "cloud"
```

### Full Model Table

| Model | Used For | Mode |
|-------|---------|------|
| **Qwen3 VL 32B** | Video Spy, Video Coach (vision) | Local or Cloud |
| **Kimi K2.5 / K2.6** | Trend Radar, Sound Scout, Post Timer, captions | Cloud (text only — fast, low quota) |
| **Llama 4 Scout** | Backup vision if Qwen3 VL hits cloud limits | Cloud |
| **Llama 3.2 Vision 90B** | Secondary vision backup | Cloud |
| **Llama 3.2 Vision 11B** | Quick/light frame descriptions only | Local or Cloud |
| ~~Granite 3.2 Vision~~ | ~~Skip~~ | Enterprise PDF model — wrong use case |

---

## Tech Stack

| Tool | Purpose | Cost |
|------|---------|------|
| Python 3 | Core scripting | Free |
| Playwright | Scrape TikTok Creative Center, Tokchart | Free |
| PyTok (networkdynamics/pytok) | Playwright-based TikTok scraper — borrow for Modules 1, 2, 3 | Free |
| TikTokAutoUploader (haziq-exe) | Posting + scheduling with real sounds + hashtags | Free |
| yt-dlp | Download TikTok videos for analysis | Free |
| ffmpeg / opencv-python | Extract frames from videos | Free |
| Ollama Pro | Run all AI models (Qwen3 VL, Kimi K2.5) | Already subscribed |
| cron / Task Scheduler | Run daily brief automatically | Free (built-in OS) |

---

## Existing Open Source Projects We Use

Rather than building everything from scratch, we use and adapt these proven projects:

### TikTokAutoUploader — haziq-exe (Updated April 2026)
- GitHub: https://github.com/haziq-exe/TikTokAutoUploader
- Replaces Module 6 (posting/scheduling) entirely
- Handles: uploading videos, adding real TikTok sounds (search by name or from favourites),
  clickable hashtags, scheduling up to 10 days out
- Auto-solves TikTok captchas
- Playwright-based, actively maintained

### PyTok — networkdynamics
- GitHub: https://github.com/networkdynamics/pytok
- Playwright-based TikTok scraper
- We borrow its scraping patterns for Modules 1, 2, 3
- Handles hashtag feeds, video metadata, sound data

### TikTok-Api — davidteather
- GitHub: https://github.com/davidteather/TikTok-Api
- Unofficial Python API wrapper
- Fallback data source for trending content and hashtag feeds

---

## Important Technical Notes (From Research)

**TikTok blocks scrapers fast**
- Single IP gets blocked within minutes
- Anti-bot measures update every 4–8 weeks
- Solution: add randomised delays in all scrapers, use Playwright (not raw HTTP)

**Scrape Tokchart for sounds, not TikTok directly**
- Since TikTok's dispute with Universal Music Group, audio metadata from TikTok
  often returns empty fields
- Tokchart is more reliable for sound trend data

**Browser-based only**
- All scraping must use Playwright — static HTTP requests get blocked immediately
- PyTok and TikTokAutoUploader both handle this correctly

---

## Files to Build

```
workflow/
├── trend_radar.py           # Module 1 — hashtags + captions (borrows PyTok patterns)
├── sound_scout.py           # Module 2 — sounds from Tokchart (more reliable than TikTok direct)
├── post_timer.py            # Module 3 — post timing from viral video timestamps
├── video_spy.py             # Module 4 — built from scratch (yt-dlp + ffmpeg + Qwen3 VL)
├── video_coach.py           # Module 5 — built from scratch (same pipeline, critique mode)
├── daily_brief.sh           # Orchestrator — runs Modules 1+2+3, outputs daily_brief.md
├── requirements.txt         # Python dependencies
└── config.py                # Your niche settings (region, content type, keywords)
```

**TikTokAutoUploader** is installed separately as a pip package — not inside this folder.

---

## What You Build vs What You Use

| Module | Approach | Effort |
|--------|---------|--------|
| Trend Radar | Build — adapt PyTok scraping patterns | Medium |
| Sound Scout | Build — scrape Tokchart with Playwright | Low |
| Post Timer | Build — scrape video timestamps via Playwright | Medium |
| Video Spy | Build from scratch — yt-dlp + ffmpeg + Qwen3 VL | High |
| Video Coach | Build from scratch — same as Video Spy, critique mode | Low (reuses Video Spy) |
| Posting/Scheduling | **Use TikTokAutoUploader directly** | Zero — already built |

---

## What You Configure Once

In `config.py` you set:
- Your region (e.g. UK, US)
- Your content type (lipsync, fit check)
- Your niche keywords (fashion, outfit, style)
- Your preferred posting days

Everything else is automatic.

---

## Build Order

1. `requirements.txt` + `config.py` — foundation
2. Install TikTokAutoUploader — test it posts correctly first
3. Module 2: Sound Scout — scrape Tokchart (simplest scraper, good warm-up)
4. Module 1: Trend Radar — hashtags + Kimi K2.5 caption generation
5. Module 3: Post Timer — scrape viral video timestamps
6. Module 4: Video Spy — yt-dlp + ffmpeg + Qwen3 VL (most complex, highest value)
7. Module 5: Video Coach — reuses Video Spy pipeline in critique mode
8. `daily_brief.sh` — ties Modules 1+2+3 together, auto-runs via cron
