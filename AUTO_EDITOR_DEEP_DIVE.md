# ViralFlow — Auto-Editor & Video Coach: Deep Dive

How the AI actually decides what to cut, what effects to add, how the Coach scores your video, and what happens when you don't like the edit.

---

## Auto-Editor — How Decisions Are Made

### Inputs

Three things go in:
1. **Raw footage** (.mp4) — filmed on phone, dropped into `data/inbox/`
2. **Trending sound** (.mp3) — downloaded by Sound Scout, dropped into `data/sounds/`
3. **Template** (YAML) — `fit-check.yaml` or `lip-sync.yaml` — declares the creative DNA for that content type

### Analysis Phase (What AI Actually Sees)

Three AI/analytical models run in parallel on the raw footage:

#### 1. Qwen3 VL 32B — Vision Analysis

Extracts **8 key frames** from the raw footage (not 3 — Auto-Editor needs more temporal resolution than Video Spy):
- 0s, 1.5s, 3s, midpoint, -3s, -1.5s, final frame
- Plus **1 beat-drop frame** — detected by librosa, shows the exact frame where the beat hits

Qwen3 VL is prompted with a structured critique prompt. It returns JSON (constrained schema, not free text — prevents hallucination).

**What Qwen3 VL looks for:**

| Element | Detection Method | Output |
|---------|---------------|--------|
| Hook moment | Is the subject already moving/expressing in frame 0? Is there dead air (standing still)? | `has_dead_air: true/false`, `dead_air_seconds: 0.8` |
| Outfit reveal | Visual change between frames (clothing, pose, camera angle) | `reveal_frame: 3.2`, `reveal_type: "spin"` |
| Expression peaks | Facial expression intensity comparison across frames | `expression_peak_frames: [1.5, 4.2]` |
| Text safe zones | Are there existing text overlays? Are they in bottom 25%? | `existing_text: false`, `safe_zone_violation: true` |
| Dead air / slow walk | Frames where subject is barely moving between timestamps | `dead_segments: [{start: 8.0, end: 12.0, reason: "slow walk"}]` |
| Lighting consistency | Color temperature / exposure shift between frames | `lighting_shift: true`, `recommend_lock_wb: true` |
| Background clutter | Visual noise, distracting objects | `background_clutter: false` |

#### 2. faster-whisper — Speech Transcription

Transcribes any spoken words in the raw footage.

| Output | Use |
|--------|-----|
| Word-level timestamps (.srt) | Caption burn-in, speech-aware cuts |
| Speaker confidence | Filter out accidental background speech |
| Language detection | Auto-pick caption font (CJK vs Latin) |

If no speech detected → skips caption generation, uses music-sync editing only.

#### 3. librosa — Audio Analysis (on the trending sound)

Analyzes the sound file, not the raw footage audio.

| Output | Use |
|--------|-----|
| BPM | Sets base tempo for all beat-sync effects |
| Beat onsets (frame-level) | Exact timestamps for zoom pulses, transition triggers |
| Beat drops | High-energy moments — hook must land here |
| Downbeats vs upbeats | Determines where cuts feel "natural" |
| Tempo changes | Some sped-up sounds have variable BPM |

**Example librosa output:**
```python
{
  "bpm": 142.3,
  "beat_frames": [0.0, 0.42, 0.84, 1.26, ...],  # ~ every 0.42s at 142 BPM
  "beat_drops": [2.94, 8.12],  # high-energy moments
  "downbeat_frames": [0.0, 1.68, 3.36, ...]
}
```

---

### Decision Engine — How Cuts/Effects/Transitions Are Chosen

The Auto-Editor does NOT randomly apply effects. It follows a **priority-ranked decision tree** based on the template + AI analysis + audio data.

#### Step 1: Silence / Dead Air Removal (Always First)

```python
if analysis["has_dead_air"] and analysis["dead_air_seconds"] > 0.5:
    # Template fit-check.yaml says: max_dead_air: 0.5s
    edl.append({
        "start": 0.0,
        "end": analysis["dead_air_seconds"],
        "action": "cut",
        "reason": "dead air - standing still"
    })
```

Every template has a `max_dead_air` threshold. Fit-checks: 0.5s. Lip-syncs: 0.3s (they need tighter timing).

#### Step 2: Hook Alignment (Priority: CRITICAL)

The hook is everything. If Qwen3 VL detected dead air at the start, the first cut is mandatory.

```python
# Beat drop is at 2.94s (from librosa)
# Reveal happens at 3.4s (from Qwen3 VL)
# Drift = 0.46s → NEEDS FIX

if abs(reveal_frame - beat_drop) > 0.2:
    trim_amount = reveal_frame - beat_drop
    edl.append({
        "start": 0.0,
        "end": trim_amount,
        "action": "cut",
        "reason": f"trim {trim_amount}s to align reveal with beat drop"
    })
```

**Rule:** The most visually interesting moment (reveal, expression peak, outfit change) must land within ±0.2s of a beat drop or downbeat.

#### Step 3: Dead Segment Removal (Middle of Video)

Qwen3 VL flagged `dead_segments: [{start: 8.0, end: 12.0, reason: "slow walk"}]`.

```python
for segment in analysis["dead_segments"]:
    if segment["duration"] > 2.0:
        # Option A: Cut entirely
        edl.append({"start": segment["start"], "end": segment["end"], "action": "cut"})
        
        # Option B: Speed ramp (if segment adds context but is too slow)
        # Lip-sync template says: speed_ramp_max = 1.5x
        # Fit-check template says: speed_ramp_max = 1.3x
        if template["speed_ramp_max"]:
            edl.append({
                "start": segment["start"],
                "end": segment["end"],
                "action": f"speed_{template['speed_ramp_max']}x",
                "reason": "maintain retention — dead segment sped up"
            })
```

**Decision logic:**
- If segment is pure dead air (no visual info) → **cut**
- If segment has some value but is slow → **speed ramp**
- If segment is a second angle / outfit detail → **keep**, but trim if >2s

#### Step 4: Text Overlay Placement

```python
if not analysis["existing_text"]:
    # Template defines: hook_text position, font, duration
    edl.append({
        "type": "text_overlay",
        "text": template["default_hook_text"],  # e.g. "wait for the drop..."
        "position": template["hook_text_position"],  # [center, upper_third]
        "font": template["font"],
        "color": "#FFFFFF",
        "stroke": "#000000",
        "size": 40,
        "start": 0.0,  # appears at the very beginning
        "end": 3.0,    # stays for 3 seconds (hook window)
        "reason": "curiosity gap — stops the scroll"
    })
```

**Rule:** Text must be in **upper third**. Bottom 25% is reserved for TikTok's native UI (likes, comments, share buttons). If Qwen3 VL detects text in the danger zone, Auto-Editor moves it.

#### Step 5: Beat-Sync Effects

```python
for beat_drop in audio["beat_drops"]:
    # Is there a visual event near this beat?
    nearby_events = [e for e in visual_events if abs(e["frame"] - beat_drop) < 0.3]
    
    if nearby_events:
        # Visual + audio align → ZOOM PULSE to emphasize
        edl.append({
            "start": beat_drop - 0.05,
            "end": beat_drop + 0.25,
            "action": "zoom_pulse",
            "magnitude": template["beat_zoom_magnitude"],  # fit-check: 1.15x
            "reason": f"beat drop at {beat_drop}s — zoom pulse on {nearby_events[0]['type']}"
        })
    else:
        # No visual event → subtle zoom or nothing
        if template["subtle_zoom_on_all_beats"]:
            edl.append({
                "start": beat_drop,
                "end": beat_drop + 0.15,
                "action": "zoom_pulse",
                "magnitude": 1.05,
                "reason": "subtle pulse on beat"
            })
```

**Decision:** Zoom pulses are expensive attention grabs. Only use them where visual + audio align. Otherwise subtle 1.05x pulse or nothing.

#### Step 6: Transition Selection

Template defines available transitions. Auto-Editor picks based on context:

| Context | Transition Chosen | Why |
|---------|-------------------|-----|
| Outfit reveal (big visual change) | `xfade` (0.3s) or `smoothleft` | Softens the cut, lets viewer absorb the reveal |
| Expression peak (lip-sync) | `jump_cut` | Keeps energy high, no softness |
| Beat drop with spin | `circlecrop` or `zoom` | Matches the circular motion |
| Generic segment boundary | `fade` (0.2s) | Safe default |

```python
if event["type"] == "outfit_reveal":
    transition = template["transitions"]["outfit_reveal"]  # e.g. "xfade"
elif event["type"] == "expression_peak":
    transition = template["transitions"]["expression_peak"]  # e.g. "jump_cut"
else:
    transition = "fade"
```

#### Step 7: Caption Burn-In

```python
if whisper_transcript:
    # Generate SRT with word-level timestamps
    srt = generate_word_srt(whisper_transcript)
    
    edl.append({
        "type": "captions",
        "source": srt,
        "style": template["captions"]["style"],  # "tiktok_brainrot"
        "word_by_word": template["captions"]["word_by_word"],
        "font": template["captions"]["font"],
        "color": "#FFFFFF",
        "stroke": "#000000",
        "position": ["center", "lower_safe_zone"],  # NOT bottom 25%
        "reason": "burned-in captions — 85% watch without sound"
    })
```

**Rule:** Captions are mandatory. Style "tiktok_brainrot" = word-by-word karaoke-style reveal synced to speech.

#### Step 8: Audio Mix

```python
edl.append({
    "type": "audio_mix",
    "duck_during_speech": template["audio"]["duck_during_speech"],
    "normalize": template["audio"]["normalize"],  # -14 LUFS
    "trim_to_beat_drop": template["audio"]["trim_to_beat_drop"],
    "reason": "duck BGM during speech, normalize loudness"
})
```

---

### EDL Validation (Before FFmpeg)

The EDL JSON goes through a validator that checks:

| Check | Failure Action |
|-------|---------------|
| Total duration 7-15s? | If <7s: add warning. If >15s: flag for human review (not auto-cut, might be intentional). |
| Text in upper third? | If bottom 25% detected → reject, re-position. |
| Contrast ratio > 4.5:1? | If text on bright bg without stroke → add black stroke. |
| No overlapping cuts? | If two cuts overlap → merge or shift. |
| Beat sync drift < 0.2s? | If >0.2s → flag, don't auto-approve. |
| File size estimate < 50MB? | If FFmpeg output would be >50MB for a 15s video → lower CRF. |

If validation fails → Auto-Editor regenerates EDL with relaxed constraints (e.g. skips AI cuts, uses template defaults).

---

## Video Coach — How Analysis Works

### Inputs

1. **Your edited video** (.mp4) — output from Auto-Editor or your manual edit
2. **Viral patterns DB** (`data/viral_patterns.db`) — structured data from Video Spy analyses of viral videos in your niche
3. **Your config** — content type (fit-check vs lip-sync), niche keywords

### Analysis Phase

#### Frame Extraction (8 frames, same as Auto-Editor)

| Frame | Timing | Why |
|-------|--------|-----|
| 1 | 0s | Hook — first impression |
| 2 | 1.5s | Hook continuation |
| 3 | 3s | End of hook window |
| 4 | Midpoint | Body content quality |
| 5 | -3s | Closing momentum |
| 6 | -1.5s | Pre-ending |
| 7 | Final | Last frame strength |
| 8 | Beat drop | Exact sync moment |

#### Qwen3 VL Critique Prompt

Qwen3 VL receives the 8 frames + viral patterns context + a structured prompt:

```
You are a TikTok growth expert analyzing a creator's video before posting.
Compare this video against viral benchmarks for [fit-check / lip-sync] content.

VIRAL BENCHMARKS from your niche:
- Avg hook strength: {avg_hook_strength} (from viral_patterns.db)
- Avg duration: {avg_duration}s
- Text overlay rate: {text_rate}% of viral videos have text
- Beat sync precision: {avg_sync_drift}s drift in viral videos

SCORE each category 1-10. Give ONE specific fix per issue.
```

#### Scoring Rubric (1-10 per category)

| Category | 1-3 (Weak) | 4-6 (OK) | 7-8 (Good) | 9-10 (Viral) |
|----------|-----------|----------|------------|-------------|
| **Hook** | Standing still >1s, no eye contact, no text | Some movement, text present but weak | Strong movement, eye contact, curiosity text | Mid-action start, direct eye contact, scroll-stopping text |
| **Duration** | <6s or >20s | 16-20s | 10-15s | 7-12s (sweet spot) |
| **Sound Sync** | Drift >0.5s | Drift 0.2-0.5s | Drift <0.2s | Perfect sync, visual lands exactly on beat |
| **Text Overlay** | Missing | Present but weak copy | Good curiosity gap | Strong copy + perfect placement |
| **Transitions** | Jarring cuts, no flow | Basic cuts, some flow | Smooth, beat-synced | Invisible cuts, energy maintained |
| **Captions** | Missing or unreadable | Present but basic | Styled, readable | Word-by-word karaoke, perfect timing |
| **Lighting** | Harsh shadows, exposure shifts | Adequate | Good natural light | Professional, consistent, flattering |
| **Energy** | Low energy, bored expression | Moderate | High energy, matches sound | Peak energy, contagious |

**Overall Score:** Average of all categories. Weighted: Hook (2x), Duration (1.5x), Sound Sync (2x), others 1x.

| Overall | Verdict |
|---------|---------|
| <5 | **DO NOT POST** — fix critical issues |
| 5-6 | **NEEDS WORK** — fix 2-3 issues |
| 7-8 | **GOOD** — minor tweaks optional |
| 9-10 | **POST** — strong chance of viral |

---

## The Re-Editing Loop — What Happens When Coach Says "Fix"

### Scenario: Coach Scores 6/10, Says "Cut First 1.2s"

**Two paths. You choose in config:**

#### Path A: Auto-Re-Edit (Recommended)

```python
# config.py
COACH_AUTO_REEDIT = True  # default
COACH_MAX_REEDITS = 2     # don't loop forever
```

1. Coach outputs fix: `"Cut first 1.2s — dead air before movement"`
2. System parses fix → maps to EDL action: `{"start": 0, "end": 1.2, "action": "cut"}`
3. Auto-Editor receives:
   - Original EDL
   - Coach's fix as override instruction
   - `reeedit_count += 1`
4. Auto-Editor patches EDL: applies cut, re-renders video (2-3 min)
5. New video goes back to Coach for re-score
6. If score ≥7 → approve. If <7 and reedit_count < max → loop again. If max reached → human decides.

**UI flow:**
```
[Auto-Editor output] → [Coach critique: 6/10, fix: cut 1.2s]
    ↓
User sees: "Coach found issues. Auto-fixing..."
    ↓
[Auto-Editor re-renders with fix applied]
    ↓
[Coach re-scores: 8/10]
    ↓
"Ready to post!"
```

#### Path B: Manual Fix (If You Prefer Control)

```python
# config.py
COACH_AUTO_REEDIT = False
```

1. Coach outputs fix: `"Cut first 1.2s"`
2. UI shows:
   - Original score: 6/10
   - Fix needed: `"Cut first 1.2s"`
   - Two buttons: `[Auto-Fix]` or `[I'll Edit Myself]`
3. If you click `[Auto-Fix]` → triggers Path A for this one fix
4. If you click `[I'll Edit Myself]` → opens CapCut (or your editor) with the rough cut. You apply the fix manually.
5. After manual edit, you re-upload to Coach for re-score.

### What Fixes Can Be Auto-Applied?

| Fix Type | Auto-Edit Possible? | How |
|----------|-------------------|-----|
| Cut dead air at start | **Yes** | EDL patch: trim start |
| Cut dead segment in middle | **Yes** | EDL patch: remove segment |
| Speed up slow segment | **Yes** | EDL patch: `speed_1.5x` |
| Move text to upper third | **Yes** | EDL patch: change y-position |
| Add missing text overlay | **Yes** | EDL patch: add text_overlay node |
| Fix beat sync drift | **Yes** | EDL patch: trim start by drift amount |
| Change transition type | **Yes** | EDL patch: swap transition name |
| Add stroke to thin text | **Yes** | EDL patch: add `stroke` property |
| Re-film (lighting bad, energy low) | **No** | Human must re-film. Coach flags this. |
| Complex keyframe animation | **No** | Needs CapCut. Coach suggests manual polish. |

### Re-Edit Safety Limits

```python
# Prevents infinite loops or over-editing
MAX_REEDITS = 2
MIN_SCORE_TO_POST = 6.5
SCORE_IMPROVEMENT_THRESHOLD = 0.5  # each re-edit must improve by at least 0.5

if reedit_count >= MAX_REEDITS:
    ui.show("Max re-edits reached. Human review required.")
    state = "needs_fix"  # human must decide

if new_score < old_score + SCORE_IMPROVEMENT_THRESHOLD:
    ui.show("Re-edit didn't help much. Try a different approach.")
```

---

## The Full Loop — One Video End-to-End

```
RAW FOOTAGE (Tuesday evening)
    ↓
[Auto-Editor]
- AI analyzes footage + sound
- Generates EDL
- Validates EDL (safe zones, length, sync)
- FFmpeg renders
- Output: rough_cut.mp4
    ↓
[Human Review] — 30-60 seconds
- Glance at first 3s
- Check text position
- Approve / Reject
    ↓
[Video Coach]
- Analyzes 8 frames against viral DB
- Scores: 6/10
- Fix: "Cut first 1.2s, text too low"
    ↓
Decision:
    ├── Auto-Re-Edit (config.COACH_AUTO_REEDIT=True)
    │   ├── Auto-Editor patches EDL
    │   ├── Re-renders (2-3 min)
    │   └── Back to Coach → 8/10 → APPROVED
    │
    └── Manual Fix (config.COACH_AUTO_REEDIT=False)
        ├── You open CapCut / FFmpeg
        ├── Apply fixes yourself
        └── Re-upload to Coach → APPROVED or loop
    ↓
[Approved] → posted at Post Timer time
[Rejected] → back to raw, re-film or abandon
```

---

## Key Design Decisions

1. **Why 8 frames for Coach but 3 for Video Spy?**
   - Video Spy analyzes OTHER people's videos — just needs to understand structure.
   - Coach analyzes YOUR video — needs temporal resolution to catch frame-level issues (sync drift, text position, transition timing).

2. **Why EDL JSON instead of raw FFmpeg commands?**
   - LLMs hallucinate CLI flags. JSON is structured, validatable, and human-readable.

3. **Why auto-re-edit instead of always manual?**
   - Most fixes are mechanical (trim, re-position text, speed ramp). Auto-applying saves 5-10 min per video. Complex fixes (lighting, re-film) still need human.

4. **Why max 2 re-edits?**
   - Diminishing returns after 2. If Coach still isn't happy, the issue is usually fundamental (lighting, performance, concept) — needs human, not more cuts.

5. **What if Coach and Auto-Editor disagree?**
   - Coach wins. It's the final gate before posting. Auto-Editor is a draft generator; Coach is the quality checker.

---

*This is how the machine actually thinks. Not magic — structured prompts, pattern matching, and validated JSON.*
