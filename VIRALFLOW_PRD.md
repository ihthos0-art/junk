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
Module 4b: Viral Pattern Discovery (Weekly)
    └── Batch-collects 3-10 viral videos in your niche
    └── Qwen3 VL classifies: fit-check? lip-sync? aesthetic match?
    └── Writes patterns to viral_patterns.db
    └── Updates Coach benchmarks automatically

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
5. **NEW:** Sound file download — `yt-dlp` extracts the trending sound as `.mp3` so Auto-Editor has the actual audio file for beat-sync editing. Saves to `data/sounds/YYYY-MM-DD_soundname.mp3`.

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

**Purpose:** Find the best times to post based on when viral videos in your niche were uploaded, combined with platform-wide heuristics.

**How it works:**
1. Playwright scrapes TikTok Creative Center analytics (requires free TikTok creator account) for peak audience activity windows in your region and niche
2. Credentials stored in **OS keyring** (not in config files). Session auto-refreshes every 24 hours.
3. Cross-references with Tokchart viral video timestamps (day-level precision from relative timestamps)
4. Claude combines Creative Center analytics + Tokchart day-level trends into ranked posting windows
5. Generates a weekly posting calendar for you

**Important:** TikTok public pages only show relative timestamps ("2h ago", "3d ago"). Precise hour-minute data requires Creative Center login OR third-party analytics. The output uses Creative Center as the primary source and Tokchart for cross-validation.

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
**Persistence:** Writes structured records (duration, hook_type, sound_sync_offset, has_text_overlay, length_verdict) to `data/viral_patterns.db` for Video Coach to query.

---

## Module 4b — Viral Pattern Discovery (Batch + Auto)

**Purpose:** Feed Video Coach with fresh viral benchmarks every week. Instead of pasting URLs one at a time, the system discovers and analyzes viral videos in your niche automatically.

**Phase 1 (Now): Semi-Automated Batch Mode**

1. You find 3-5 viral videos in your niche (scroll TikTok, note URLs)
2. Paste URLs into `workflow/batch_video_spy.py`
3. System downloads + analyzes all 5 in one run
4. Writes structured records to `data/viral_patterns.db`
5. Generates weekly report: "8 new patterns added. Top trend: zoom_pulse on beat drop."

**Phase 2 (Future): Automated Discovery**

1. G-Stack Browse opens TikTok hashtag pages (#fitcheck, #lipsync, #OOTD)
2. Collects video URLs with >100K views posted in last 7 days
3. Downloads candidate videos to `data/viral_temp/`
4. Qwen3 VL pre-filters: "Is this a fit-check? Does it match our aesthetic?"
5. Passes matches to full Video Spy analysis
6. Purges temp videos, keeps only frames + structured data
7. Writes to `viral_patterns.db`

**Niche Matching — How It Knows Your Content Type**

Qwen3 VL classifies each video using a reference-based prompt:

```
You are a TikTok content classifier.
Reference videos (your best content):
[frame_1] [frame_2] [frame_3]

Analyze this viral video. Answer:
1. Content type: fit-check / lip-sync / other?
2. Aesthetic match: Y2K / feminine / streetwear / minimalist?
3. Match confidence: 0-100%
4. Worth analyzing for patterns: yes/no
```

**Config for classification:**
```python
# config.py
CONTENT_TYPE = "fit-check"  # or "lip-sync"
AESTHETIC_KEYWORDS = ["Y2K", "feminine", "soft glam"]
REFERENCE_VIDEOS = ["data/reference/my_best_fitcheck_01.mp4"]
MIN_VIEWS_FOR_ANALYSIS = 100000
MAX_VIDEOS_PER_WEEK = 10
```

**Why 10 videos/week:**
- 10 videos × 3 frames × ~4,000 tokens = ~120K image tokens/week
- Sustainable on Ollama Pro with daily quota
- Keeps Coach benchmarks statistically fresh (30-day rolling window = ~40 patterns)

**File:** `workflow/batch_video_spy.py` (Phase 1), `workflow/viral_discovery.py` (Phase 2)
**Tools:** G-Stack Browse / Playwright (Phase 2), yt-dlp, Qwen3 VL 32B
**Schedule:** Weekly cron job (Monday 9 AM)

---

## Module 5 — Video Coach (Critique Your Video)

**Purpose:** You upload your own video before posting. The AI watches it and gives
you specific, actionable feedback so you don't post something that won't perform.

**How it works:**
1. You provide path to your video file (or upload via simple local UI)
2. Extracts **8 key frames** (0s, 1.5s, 3s, midpoint, -3s, -1.5s, final, plus 1 beat-drop frame detected by librosa) — enough temporal resolution to evaluate transitions, text placement, and beat sync
3. Qwen3 VL 32B analyzes YOUR video in critique mode via Ollama Pro
4. Compared against patterns found from viral videos in your niche
5. **NEW:** Editing quality assessment — transition timing, text safe zones, color consistency, caption readability, beat sync precision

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

EDITING QUALITY: ⚠️ NEEDS FIX
  Transition timing: Reveal at 3.4s misses beat drop at 2.1s. Cut 1.3s from start.
  Text safe zones: Text in bottom 25% — partially covered by caption bar. Move to upper third.
  Color consistency: Lighting shifts between frames. Lock exposure/white balance while filming.
  Caption readability: Font too thin on bright background. Switch to bold sans-serif with black outline.
  Beat sync precision: Off by 1.3s. Use CapCut Auto Beat Sync or manual markers.

OVERALL SCORE: 6/10
READY TO POST: No — fix hook, length, text overlay, and editing first
ESTIMATED IMPACT OF FIXES: could increase completion rate by ~30%
```

**File:** `workflow/video_coach.py`
**Tools:** Python (frame extraction), Qwen3 VL 32B via Ollama Pro (vision critique), SQLite (`data/viral_patterns.db`)
**UI:** Simple Gradio interface (`workflow/video_coach_ui.py`) for drag-and-drop video upload and report display. ~30 lines.

---

## Module 6 — Auto-Editor (Hands-Free Video Editing)

**Purpose:** You film raw footage on Tuesday. The AI edits it into a TikTok-ready video
automatically — cutting, syncing to the beat, adding text overlays, captions, and
transitions. What used to take 1–2 hours per video now takes 5–10 minutes of machine
time + 30–60 seconds of human review.

**How it works:**
1. You provide raw footage (.mp4) + trending sound (.mp3) + content type (`fit-check` or `lip-sync`)
2. AI (Qwen3 VL 32B + faster-whisper + librosa) analyzes the footage:
   - **Vision:** Identifies hook moments, outfit reveals, expression peaks, dead air
   - **Audio:** Transcribes speech (if any), detects beat drops and onsets
   - **Beat sync:** Maps visual action points to audio beat markers
3. Generates an **Edit Decision List (EDL)** in JSON — timestamps + actions (keep, cut, speed, transition, text overlay)
4. **FFmpeg** executes the EDL: cuts, speed ramps, text overlays, transitions, caption burn-in
5. **Optional polish:** `capcut-cli` generates a CapCut draft for motion tracking, beauty filters, or complex keyframes (5–10 min manual step)
6. Output: `output/ready_*.mp4` in 1080×1920, 30fps, with burned-in captions

**The Pipeline:**
```
Raw footage + sound + template
    │
    ├── Qwen3 VL ──▶  identifies hook, reveal, dead air, text placement
    ├── Whisper ────▶  transcribes speech → SRT with word-level timestamps
    └── librosa ────▶  detects beat drops, BPM, onsets
    │
    ▼
AI Orchestrator (Python)
    ├── Generates EDL JSON
    ├── Selects template (fit-check.yaml or lip-sync.yaml)
    └── Validates safe zones, contrast, length
    │
    ▼
FFmpeg + ffmpeg-python
    ├── Execute cuts (silence removal, dead-air trim)
    ├── Beat-sync transitions (xfade, zoom pulse on drop)
    ├── Text overlay (drawtext with TikTok-safe zones)
    ├── Caption burn-in (SRT → subtitles filter, bold sans-serif, black outline)
    ├── Audio mix (duck BGM during speech, normalize loudness -14 LUFS)
    └── Render 1080×1920, 30fps, H.264
    │
    ▼
Optional: capcut-cli ──▶  CapCut draft for polish (motion tracking, beauty filters)
    │
    ▼
Human Review (30–60 seconds)
    ├── Glance at first 3 seconds (hook OK?)
    ├── Check text safe zones (not in bottom 25%)
    └── Approve / Regenerate with tweaks
    │
    ▼
output/ready_video.mp4 ──▶  TikTokAutoUploader
```

**Template System:**
Pre-defined YAML templates for each content type. Templates declare the editing "DNA" — FFmpeg handles 80%, templates specify the creative 20%.

**`templates/fit-check.yaml`**
```yaml
template: fit_check
resolution: [1080, 1920]
cuts:
  - type: silence_remove
    threshold: -35dB
    min_duration: 0.3s
  - type: trim_start
    max_dead_air: 0.5s  # start mid-action, not standing still
overlays:
  - type: hook_text
    text: "{{hook_text}}"  # e.g. "wait for the drop..."
    position: [center, upper_third]
    font: MontserratBold
    color: "#FFFFFF"
    stroke: "#000000"
    size: 40
    appear_at: 0.0s
    duration: 3.0s
effects:
  - type: beat_drop_zoom
    trigger: first_beat_drop
    magnitude: 1.15
    duration: 0.3s
transitions:
  - type: xfade
    name: smoothleft
    duration: 0.3s
    trigger: outfit_reveal
captions:
  style: tiktok_brainrot
  word_by_word: true
  font: MontserratBold
  color: "#FFFFFF"
  stroke: "#000000"
  position: [center, lower_safe_zone]
audio:
  duck_during_speech: true
  normalize: -14 LUFS
output:
  crf: 23
  maxrate: 4M
  fps: 30
```

**`templates/lip-sync.yaml`**
```yaml
template: lip_sync
resolution: [1080, 1920]
cuts:
  - type: silence_remove
    threshold: -35dB
    min_duration: 0.3s
overlays:
  - type: hook_text
    text: "{{hook_text}}"
    position: [center, upper_third]
    font: MontserratBold
    color: "#FFFFFF"
    stroke: "#000000"
    size: 40
    appear_at: 0.0s
    duration: 2.5s
effects:
  - type: lip_sync_accuracy_check
    alert_if_drift: "> 0.2s"
transitions:
  - type: jump_cut
    trigger: expression_peak
captions:
  style: tiktok_brainrot
  word_by_word: true
  font: MontserratBold
  color: "#FFFFFF"
  stroke: "#000000"
audio:
  trim_to_beat_drop: true
  normalize: -14 LUFS
output:
  crf: 23
  maxrate: 4M
  fps: 30
```

**Edit Decision List (EDL) JSON Format:**
Qwen3 VL outputs constrained EDL JSON — not raw FFmpeg commands (LLMs hallucinate CLI). A Python orchestrator translates EDL → FFmpeg filter graphs.

```json
{
  "edl": [
    {"start": 0.0, "end": 0.5, "action": "cut", "reason": "dead air - standing still"},
    {"start": 0.5, "end": 3.0, "action": "keep", "reason": "hook - direct eye contact + text overlay"},
    {"start": 3.0, "end": 3.3, "action": "zoom_pulse", "magnitude": 1.15, "reason": "beat drop at 3.0s"},
    {"start": 3.3, "end": 8.0, "action": "keep", "reason": "main content - outfit reveal"},
    {"start": 8.0, "end": 12.0, "action": "speed_1.5x", "reason": "slow walk - speed up to maintain retention"},
    {"start": 12.0, "end": 15.0, "action": "keep", "reason": "ending freeze on best angle"}
  ],
  "text_overlays": [
    {"text": "wait for the drop...", "x": "center", "y": "upper_third", "start": 0.0, "end": 3.0, "font": "MontserratBold", "size": 40}
  ],
  "captions": {
    "style": "tiktok_brainrot",
    "word_by_word": true,
    "burn_in": true
  }
}
```

**FFmpeg Capabilities Used:**
| Task | FFmpeg Filter |
|------|---------------|
| Cut / trim | `select`, `trim`, `concat` |
| Silence removal | `silencedetect` + `aselect` |
| Scene detection | PySceneDetect → FFmpeg `segment` |
| Transitions | `xfade` (30+ types: fade, wipe, slide, circlecrop) |
| Text overlay | `drawtext` with `enable='between(t,start,end)'` |
| Animated captions | `subtitles` filter (SRT/ASS with word-by-word karaoke) |
| Speed ramps | `setpts` (video), `atempo` (audio) |
| Beat-sync zoom | `zoompan` triggered by librosa onsets |
| Audio ducking | `sidechaincompress` during speech |
| Loudness normalization | `loudnorm` (EBU R128, target -14 LUFS) |

**CapCut CLI Integration (Optional Polish):**
`capcut-cli` (github.com/renezander030/capcut-cli, MIT) is a headless JSON manipulator for CapCut drafts.
- Use when FFmpeg can't do: motion tracking, beauty filters, complex keyframed animations
- Workflow: FFmpeg outputs rough cut → `capcut-cli` generates draft with effects → open in CapCut desktop → apply polish → export
- Time: 5–10 min vs 1–2 hours from scratch
- Ships as Claude Code skill — Cloud Code can invoke it natively

**Output (example):**
```
AUTO-EDITOR REPORT
Input: raw_fitcheck_21may.mp4 + sound_espresso_sped_up.mp3
Template: fit-check.yaml
Duration: 18s → 11s (cut 7s of dead air and slow walk)

EDL EXECUTED:
  Cut 0.0–0.5s: standing still (hook fix)
  Zoom pulse 3.0–3.3s: beat drop alignment
  Speed ramp 8.0–12.0s: 1.5x (removed slow walk)
  Text overlay: "wait for the drop..." at 0.0s, upper third
  Captions: burned-in, word-by-word, 40pt Montserrat Bold
  Audio: trimmed to beat drop, normalized -14 LUFS

SAFE ZONE CHECK:
  Text position: upper third ✅
  Bottom 25% clear: ✅
  Contrast ratio: 8.2:1 ✅

ESTIMATED COMPLETION RATE: 74% (up from ~45% on raw footage)
RENDER TIME: 4 minutes 12 seconds
READY TO POST: Yes (pending 30-second human review)
```

**Time Savings:**
| Metric | Manual | Auto-Editor |
|--------|--------|-------------|
| Per video (15–60s) | 1–2 hours | 5–10 min machine + 30–60s review |
| 3–5 videos/week | 6–15 hours | 30–90 minutes total |
| Annual | 300–750 hours | 25–75 hours |

**What Still Needs Human Touch:**
- Creative judgment (which hook to emphasize, emotional flow)
- B-roll selection (AI can suggest, human curates)
- Brand consistency check (fonts, colors, vibe)
- Final review glance (30–60 seconds)
- CapCut polish step (only if motion tracking/beauty filters needed)

**Files:**
- `workflow/auto_editor.py` — Main orchestrator (AI analysis → EDL → FFmpeg → output)
- `workflow/edl_engine.py` — EDL JSON validator + FFmpeg filter graph generator
- `workflow/templates/` — YAML templates (fit-check.yaml, lip-sync.yaml)
- `workflow/capcut_bridge.py` — Optional: FFmpeg rough cut → capcut-cli draft
- `workflow/ui/auto_editor_ui.py` — Gradio interface: drag raw footage + sound, pick template, click "Edit"

**Tools:** FFmpeg, Python (ffmpeg-python, faster-whisper, librosa, PySceneDetect), Qwen3 VL 32B via Ollama Pro, capcut-cli (optional), faster-whisper (transcription)

**Cost:** $0 — all tools open-source. CapCut Pro only needed for 4K export, premium effects, or watermark-free templates (not required for basic fit-checks/lip-syncs).

---

## Daily Brief Orchestrator

**Purpose:** One command runs Modules 1–3 every morning and delivers a single
combined brief so you know exactly what to do today.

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

Can be scheduled with cron (Linux/Mac) or Task Scheduler (Windows) to run
automatically every morning at 9 AM.

**Caching:** Each module checks `data/cache/` before scraping. If today's cached
result exists, it skips the scrape and uses the cache — saves bandwidth and reduces
anti-bot trigger risk.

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

**Quota fallback automation:**
- Track daily Qwen3 VL usage in `data/quota_log.json`
- If cloud quota exhausted: auto-switch to `Llama 4 Scout` (cloud backup) or `Llama 3.2 Vision 11B` (local)
- Alert user when switching, with estimated quality drop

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
| faster-whisper | Auto-transcription for captions | Free |
| librosa | Beat detection + audio analysis | Free |
| PySceneDetect | Scene boundary detection | Free |
| capcut-cli | Optional: CapCut draft generation for polish | Free (MIT) |
| keyring + cryptography | Credential storage (OS keyring) + cookie jar encryption | Free |
| pytest + pytest-playwright | Testing framework + browser mock fixtures | Free |
| asyncio | Async job queue for non-blocking UI | Built-in |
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

### ~~TikTok-Api — davidteather~~ (REMOVED — uses raw HTTP, blocked immediately per our own research)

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

**Anti-bot strategy (beyond random delays)**
- Stealth Playwright plugins (stealth.min.js) to mask automation fingerprints
- Session persistence: reuse browser context + cookies between runs
- Proxy rotation support in `config.py` for future scaling
- Graceful degradation: if selector not found, log HTML snapshot and fall back to cached data

**Browser-based only**
- All scraping must use Playwright — static HTTP requests get blocked immediately
- PyTok and TikTokAutoUploader both handle this correctly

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
| Viral Pattern Discovery | Build — batch URL analysis (Phase 1), Playwright discovery (Phase 2) | Medium-High |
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

## Results & Feedback Loop

**Purpose:** Validate if following the brief actually improves performance. No point optimizing if we can't measure.

**How it works:**
1. `results_logger.py` records every recommendation used (which brief, sound, time, hashtags)
2. After posting, you manually enter performance metrics (views, likes, shares, saves) or scrape them later
3. Data feeds back to refine Post Timer heuristics and Video Coach benchmarks

**Output:**
```
WEEKLY PERFORMANCE REPORT
Videos posted: 4
Followed ViralFlow brief: 3
Wing-it (no brief): 1

Avg views — with brief: 12,400
Avg views — without brief: 3,200

Best performing sound this week: "Girl of the Year - bbno$"
Best performing time: Wednesday 7:15 PM
Recommended adjustment: Post Timer weighting should favor Wednesday +20%
```

**File:** `workflow/results_logger.py`

---

## Data Refresh Strategy

Viral patterns go stale fast. The system refreshes data on three schedules.

### Daily (Automatic)

| Data | Source | Why Fresh? |
|------|--------|------------|
| Trending hashtags | TikTok Creative Center | Change daily |
| Rising sounds | Tokchart | Lifecycle is 7-14 days |
| Caption templates | Kimi K2.5 generation | Tied to daily trends |
| Cache | File-based JSON | TTL 24 hours |

**Runs:** Every morning at 9 AM via cron (`daily_brief.sh`)

### Weekly (Automatic)

| Data | Source | Why Fresh? |
|------|--------|------------|
| Viral video patterns | Batch Video Spy (Phase 1) / Viral Discovery (Phase 2) | Editing styles evolve monthly |
| Posting times | Creative Center + Tokchart cross-validation | Audience behavior shifts slowly |
| Coach benchmarks | `viral_patterns.db` query (last 30 days) | Need ~40 patterns for significance |

**Runs:** Monday 9 AM via cron (`refresh_patterns.sh`)

**Weekly quota math:**
- 10 videos × 3 frames × 4,000 tokens = 120,000 image tokens/week
- Qwen3 VL on Ollama Pro: ~500K-1M tokens/day quota → 120K is ~12-24% of daily quota
- Sustainable: run weekly batch on local mode (free, slower) or cloud mode (fast, uses quota)

### Monthly (Human Review + Auto-Suggest)

| Data | Source | Why Fresh? |
|------|--------|------------|
| YAML templates | Analysis of `viral_patterns.db` | New transitions/styles emerge |
| Aesthetic trends | Top patterns this month | Y2K → minimalist shifts |
| Reference videos | Your best-performing content | Your own style evolves |

**Runs:** First Monday of month

**Template review output:**
```
TEMPLATE REVIEW — June 2026

New patterns detected in viral videos:
- Transition: zoom_pulse_on_beat (used in 8/10 viral videos) → NOT in current template
- Hook style: "controversial take" (3x more viral than "curiosity gap")
- Duration shift: viral avg dropped from 11s → 9s

Suggested updates to fit-check.yaml:
  1. Add effect: zoom_pulse_on_beat
  2. Update default_hook_text style to "controversial take"
  3. Reduce target duration: 11s → 9s

[Accept All] [Review One by One] [Skip This Month]
```

**Human approves.** Templates never auto-update.

---

## Approval Gates — Human-in-the-Loop

Nothing auto-posts. Three mandatory checkpoints:

| Checkpoint | What You See | Your Action |
|------------|-------------|-------------|
| **1. Auto-Editor output** | Rough cut video + EDL report | Review 30-60s. Approve, regenerate, or reject |
| **2. Coach score** | Score 1-10 + specific fixes | Approve (score ≥7), auto-fix (if enabled), or manual edit |
| **3. Final post** | "Ready to post at 7:00 PM?" | **YOU click POST. System never auto-posts.** |

**Config:**
```python
# config.py
AUTO_POST = False           # NEVER auto-post
COACH_AUTO_REEDIT = True    # Auto-apply fixes, still needs human approve
COACH_MAX_REEDITS = 2       # Don't loop forever
MIN_SCORE_TO_POST = 6.5     # Below this, system blocks auto-post (you can override)
REQUIRED_APPROVALS = ["editor_review", "coach_score", "human_post"]
```

**Auto-re-edit loop:**
```
Coach: 6/10, fix: "Cut first 1.2s"
    ↓
System: "Auto-fixing..."
    ↓
Auto-Editor patches EDL → re-renders (2-3 min)
    ↓
Coach re-scores: 8/10
    ↓
UI: "Score improved. Approve to post?"
    ↓
YOU: [Approve] [Reject] [Edit More]
```

**Safety limits:**
- Max 2 re-edits per video
- Score must improve by ≥0.5 each re-edit
- If max reached and still <7 → human must decide

---

## Build Order

1. `requirements.txt` + `config.py` + `core/` package — foundation + shared infrastructure
2. Install TikTokAutoUploader — **validate sound search works with Tokchart-derived names** (critical blocker if it fails)
3. Module 2: Sound Scout — scrape Tokchart (simplest scraper, good warm-up)
4. Module 1: Trend Radar — hashtags + Kimi K2.5 caption generation
5. Module 3: Post Timer — Creative Center analytics + Tokchart cross-validation
6. `daily_brief.sh` — ties Modules 1+2+3 together, auto-runs via cron
7. Module 4: Video Spy — yt-dlp + ffmpeg + Qwen3 VL (most complex, highest value)
8. Module 4b: Viral Pattern Discovery — batch URL analysis (Phase 1) → auto-discovery (Phase 2)
9. Module 5: Video Coach — reuses Video Spy pipeline + `viral_patterns.db` + Gradio UI
10. Module 6: Auto-Editor — FFmpeg + AI analysis + template system + optional CapCut bridge (biggest time saver)
11. `state_machine.py` + `tests/` + data dirs (`inbox/`, `editing/`, `output/`, `sounds/`) — foundational infrastructure for file lifecycle, async jobs, and validation
12. `results_logger.py` — feedback loop to validate if briefs actually improve performance

---

## System Architecture

### Video Lifecycle State Machine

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

### Async Orchestration Layer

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

### Inter-Module Data Contracts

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

class ViralPattern(BaseModel):
    source_url: str
    views: int
    likes: int
    duration: float
    hook_type: str  # "curiosity_gap", "visual_reveal", "mid_action", "controversial_take"
    hook_strength: str  # "weak", "average", "strong"
    transition_type: str  # "xfade", "jump_cut", "zoom_pulse", "smoothleft"
    editing_style: str  # "minimal", "high_energy", "cinematic", "raw"
    aesthetic_tags: list[str]  # ["Y2K", "feminine", "streetwear"]
    sound_name: str
    sound_sync_offset: float
    has_text_overlay: bool
    text_content: str
    text_style: str  # "curiosity_gap", "controversial", "pov", "question"
    length_verdict: str  # "too_short", "perfect", "too_long"
    content_type: str  # "fit-check", "lip-sync", "other"
    match_confidence: float  # 0-100, how well it matches our niche
    scraped_at: datetime
```

All modules import `core/models.py`. No module passes raw dicts.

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

---

## Design System — ViralFlow UI

A `DESIGN.md` file lives in project root. AI coding agents (including Cloud Code) read it to generate consistent UI.

**Format:** Google Stitch DESIGN.md spec (YAML frontmatter + markdown rationale).

**Key choices:**
- **Dark mode default** — creators often edit at night; dark UI reduces eye strain
- **Accent:** `#FF0050` (TikTok pink) for CTAs, highlights, active states
- **Secondary:** `#25F4EE` (TikTok cyan) for progress bars, links
- **Surface:** `#0F0F0F` near-black for background, `#1C1C1E` for cards
- **Text:** `#FFFFFF` primary, `#A1A1A6` secondary/muted
- **Font:** Inter (sans-serif) for UI, JetBrains Mono for data/logs
- **Spacing:** 8px base grid (8, 16, 24, 32, 48, 64)
- **Cards:** 12px radius, 1px border `#2C2C2E`, subtle shadow
- **Status badges:** Color-coded by state (raw = gray, editing = cyan, approved = green, failed = red)

**Sections:** Overview, Colors, Typography, Layout, Components (buttons, cards, inputs, progress bars, status badges), Do's and Don'ts, Responsive Behavior.

**Export:** CLI can export to Tailwind CSS config for Gradio custom CSS.

---

## Gaps Resolved Summary

| # | Gap | Resolution in PRD |
|---|---|---|
| 1 | Auto-Editor missing from workflow | Added to Big Picture flowchart |
| 2 | No state machine | New "System Architecture" section with 8-state lifecycle |
| 3 | 3 frames insufficient for editing critique | Updated Video Coach to 8 frames |
| 4 | No sound file download | Added to Sound Scout: `yt-dlp` extracts `.mp3` to `data/sounds/` |
| 5 | Post Timer credential security | New "Security & Privacy" section: OS keyring + Fernet encryption |
| 6 | No async orchestration | New "Async Orchestration Layer" with asyncio queue |
| 7 | No error handling spec | New "Error Handling & Resilience" with retry table + circuit breaker |
| 8 | No database schema | New "Database Schema" section with SQL for both tables + indexes |
| 9 | No testing strategy | New "Testing Strategy" with directory structure + mock strategies |
| 10 | No file storage conventions | New "File Storage & Naming Conventions" with full tree |
| 11 | No inter-module API contracts | New Pydantic models in "System Architecture" |
| 12 | No data retention policy | New "Security & Privacy" section with retention rules |
| 13 | No session security spec | New "Security & Privacy" section with cookie jar encryption |
| 14 | No DESIGN.md | New "Design System" section + DESIGN.md file reference |
