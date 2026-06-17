# ViralFlow — Project Summary

AI-powered TikTok growth system. Takes you from 200-300 views to 10K-100K+ consistently.

---

## What It Is

Local Python tool that runs on your machine. Finds trends, analyzes viral videos with AI vision, edits your raw footage automatically, and coaches you before you post. All free — uses Ollama Pro (already subscribed) + open-source tools.

**For:** Personal account, girl posting lip syncs + fit checks.

---

## How You Use It (Daily)

### Morning (2 min)
Run `./daily_brief.sh` → get a single file with:
- Today's trending hashtags + ready-to-copy captions
- Rising sounds matched to your niche (with lifecycle stage: use today / use this week / avoid)
- Best posting times today

### Film Day (Tuesday)
1. Pick a sound from the brief
2. Film 2-3 videos on your phone
3. Drop raw `.mp4` files into `data/inbox/`

### Edit Day (Wednesday) — Hands-Free
1. Auto-Editor scans your raw footage + trending sound
2. AI identifies hooks, dead air, beat drops
3. Generates Edit Decision List (EDL) → FFmpeg cuts, syncs, adds text + captions
4. Output: `data/output/ready_video.mp4` (5-10 min machine time)
5. Optional: 30-60 sec human review glance

### Coach Check (Before Posting)
1. Drop edited video into Video Coach UI
2. AI watches 8 key frames, critiques against viral patterns from your niche
3. Gets score + fixes: "Cut first 1.2s", "Text too low", "Beat sync off by 1.3s"
4. Fix or approve

### Post (Wednesday-Friday)
1. TikTokAutoUploader posts at the time Post Timer recommended
2. First hour: pin comment, reply to all comments, share link
3. Results Logger tracks which brief/sound/time you used

### Weekend
Check weekly performance report. See if brief-following beat wing-it. Plan next week's tests.

---

## Backend Architecture

| Layer | What Runs |
|-------|-----------|
| **Scrapers** | Playwright + stealth → TikTok Creative Center, Tokchart |
| **AI Models** | Qwen3 VL 32B (vision), Kimi K2.5 (text), local or cloud |
| **Video Pipeline** | yt-dlp → ffmpeg → faster-whisper + librosa → EDL JSON → FFmpeg render |
| **Storage** | SQLite (viral patterns + performance log), JSONL (state machine), file-based cache |
| **Security** | OS keyring for credentials, Fernet-encrypted cookies |
| **UI** | Gradio drag-and-drop (Video Coach + Auto-Editor), CLI for everything else |

---

## State Machine (Every Video)

```
raw → analyzing → editing → review → coaching → approved → posted → archived
```

Modules read/write states. Failed/rejected videos go to `data/editing/failed/` for retry.

---

## UI

- **Dark mode only** — creators edit at night
- **TikTok pink + cyan** accents feel native to the platform
- **Dashboard:** Cards per module (Trend Radar, Sound Scout, etc.)
- **Video Coach UI:** Drag video → get scored report in 60-120s
- **Auto-Editor UI:** Drag raw footage + sound → pick template → click Edit
- **Progress bars** for long tasks (render, analysis)
- **Status badges** color-coded by video state

---

## Exact Steps Per Video

| Step | Action | Time |
|------|--------|------|
| 1 | Get morning brief | 2 min |
| 2 | Pick sound + film | 15-30 min |
| 3 | Drop raw footage | 10 sec |
| 4 | Auto-Editor renders | 5-10 min (machine) |
| 5 | Human review glance | 30-60 sec |
| 6 | Video Coach critique | 1-2 min (machine) |
| 7 | Fix or approve | 0-5 min |
| 8 | Post via AutoUploader | 1 min |
| 9 | First-hour engagement | 60 min |
| 10 | Log results | 2 min |

**Total hands-on time per video:** ~20-40 min (was 1-2 hours manual editing)
**Weekly (3-5 videos):** ~2-3 hours total vs 6-15 hours manual

---

## Files You Touch

- `config.py` — set region, niche, content type once
- `daily_brief.sh` — run every morning
- `data/inbox/` — drop raw footage here
- `data/output/` — pick up finished videos here
- Gradio UIs — drag-and-drop for coach + editor

Everything else is automatic.

---

## Build Order (What We Code)

1. `config.py` + `core/` package (shared scraper, LLM client, cache)
2. Install TikTokAutoUploader — validate sound search works
3. Module 2: Sound Scout (simplest scraper — warm up)
4. Module 1: Trend Radar (hashtags + captions)
5. Module 3: Post Timer (best posting times)
6. `daily_brief.sh` — ties 1+2+3 together
7. Module 4: Video Spy (download + AI analyze viral videos)
8. Module 5: Video Coach (critique your video + Gradio UI)
9. Module 6: Auto-Editor (hands-free editing — biggest time saver)
10. `state_machine.py` + `tests/` + data dirs
11. `results_logger.py` — feedback loop

---

## Key Wins

- **Auto-Editor** saves 1-2 hours per video
- **Video Coach** catches problems before posting (weak hook, bad sync, missing text)
- **Daily Brief** removes guesswork — you know what to film
- **Results Logger** proves if the system actually works
- **Everything local** — no video leaves your machine except upload to TikTok

---

Ready to build.
