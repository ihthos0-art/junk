# ViralFlow — Module Specifications

All 7 modules that make up the ViralFlow system.

---

## Module 1 — Trend Radar

**Purpose:** Find what hashtags, topics, and caption styles are trending TODAY in your niche (fashion, lipsync, fit check) so every video you post is timed correctly.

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

**Purpose:** Find trending TikTok sounds that are **rising but not yet saturated** — the sweet spot for maximum algorithm push. Matched to your content type.

**How it works:**
1. Playwright opens Tokchart and TikTok Creative Center sounds tab
2. Scrapes sound name, current views, weekly growth rate
3. Claude filters for: rising sounds, sounds that match lipsync/fit check energy, sounds not yet overused
4. Returns a ranked list with a recommendation for each
5. **Sound file download** — `yt-dlp` extracts the trending sound as `.mp3` so Auto-Editor has the actual audio file for beat-sync editing. Saves to `data/sounds/YYYY-MM-DD_soundname.mp3`.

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

**Purpose:** You paste a viral TikTok URL. The AI downloads it, watches every frame, and tells you exactly what the video is doing and how to make your own version of it.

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

## Module 4b — Viral Pattern Discovery

**Purpose:** Feed Video Coach with fresh viral benchmarks every week. Discovers and analyzes viral videos in your niche automatically.

**Phase 1 (Now): Semi-Automated**
1. You find 3-5 viral URLs, paste into batch script
2. System downloads + analyzes all 5 in one run
3. Qwen3 VL classifies: content type, aesthetic match, worth analyzing
4. Writes to `viral_patterns.db`

**Phase 2 (Future): Automated**
1. Playwright scrolls hashtag feeds (#fitcheck, #lipsync)
2. Collects URLs with >100K views, posted in last 7 days
3. Downloads candidates to `data/viral_temp/`
4. Qwen3 VL pre-filters by content type + aesthetic
5. Full Video Spy analysis on matches
6. Purges temp videos, keeps frames + data

**Niche Matching:**
Qwen3 VL uses your reference videos + config keywords to classify matches:
```python
CONTENT_TYPE = "fit-check"
AESTHETIC_KEYWORDS = ["Y2K", "feminine", "soft glam"]
REFERENCE_VIDEOS = ["data/reference/my_best_fitcheck_01.mp4"]
```

**Quota math:** 10 videos/week × 3 frames × 4,000 tokens = 120K tokens/week. Sustainable on Ollama Pro.

**File:** `workflow/batch_video_spy.py` (Phase 1), `workflow/viral_discovery.py` (Phase 2)
**Tools:** G-Stack Browse / Playwright (Phase 2), yt-dlp, Qwen3 VL
**Schedule:** Weekly cron (Monday 9 AM)

---

## Module 5 — Video Coach (Critique Your Video)

**Purpose:** You upload your own video before posting. The AI watches it and gives you specific, actionable feedback so you don't post something that won't perform.

**How it works:**
1. You provide path to your video file (or upload via simple local UI)
2. Extracts **8 key frames** (0s, 1.5s, 3s, midpoint, -3s, -1.5s, final, plus 1 beat-drop frame detected by librosa) — enough temporal resolution to evaluate transitions, text placement, and beat sync
3. Qwen3 VL 32B analyzes YOUR video in critique mode via Ollama Pro
4. Compared against patterns found from viral videos in your niche
5. **Editing quality assessment** — transition timing, text safe zones, color consistency, caption readability, beat sync precision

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

**Purpose:** You film raw footage on Tuesday. The AI edits it into a TikTok-ready video automatically — cutting, syncing to the beat, adding text overlays, captions, and transitions. What used to take 1–2 hours per video now takes 5–10 minutes of machine time + 30–60 seconds of human review.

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
    |
    ├── Qwen3 VL ──▶  identifies hook, reveal, dead air, text placement
    ├── Whisper ────▶  transcribes speech → SRT with word-level timestamps
    └── librosa ────▶  detects beat drops, BPM, onsets
    |
    ▼
AI Orchestrator (Python)
    ├── Generates EDL JSON
    ├── Selects template (fit-check.yaml or lip-sync.yaml)
    └── Validates safe zones, contrast, length
    |
    ▼
FFmpeg + ffmpeg-python
    ├── Execute cuts (silence removal, dead-air trim)
    ├── Beat-sync transitions (xfade, zoom pulse on drop)
    ├── Text overlay (drawtext with TikTok-safe zones)
    ├── Caption burn-in (SRT → subtitles filter, bold sans-serif, black outline)
    ├── Audio mix (duck BGM during speech, normalize loudness -14 LUFS)
    └── Render 1080×1920, 30fps, H.264
    |
    ▼
Optional: capcut-cli ──▶  CapCut draft for polish (motion tracking, beauty filters)
    |
    ▼
Human Review (30–60 seconds)
    ├── Glance at first 3 seconds (hook OK?)
    ├── Check text safe zones (not in bottom 25%)
    └── Approve / Regenerate with tweaks
    |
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
