# ViralFlow — Tech Stack

Tools, libraries, open-source projects, and technical notes.

---

## Core Stack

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
| Pydantic | Data validation + inter-module contracts | Free |
| SQLite | Local database (viral patterns + performance log) | Free |
| Gradio | Simple drag-and-drop UIs for Video Coach + Auto-Editor | Free |
| ffmpeg-python | Python wrapper for FFmpeg filter graphs | Free |
| capcut-cli | Optional: CapCut draft generation for polish | Free (MIT) |
| keyring + cryptography | Credential storage (OS keyring) + cookie jar encryption | Free |
| pytest + pytest-playwright | Testing framework + browser mock fixtures | Free |
| asyncio | Async job queue for non-blocking UI | Built-in |
| Ollama Pro | Run all AI models (Qwen3 VL, Kimi K2.5) | Already subscribed |
| cron / Task Scheduler | Run daily brief + weekly pattern refresh | Free (built-in OS) |
| curl_cffi | TLS fingerprint impersonation for scraping | Free |
| tiktok-creative-center-api | Reverse-engineered Creative Center endpoints | Free |

---

## Existing Open Source Projects We Use

Rather than building everything from scratch, we use and adapt these proven projects:

### TikTokAutoUploader — haziq-exe (Updated April 2026)
- GitHub: https://github.com/haziq-exe/TikTokAutoUploader
- Replaces Module 6 (posting/scheduling) entirely
- Handles: uploading videos, adding real TikTok sounds (search by name or from favourites), clickable hashtags, scheduling up to 10 days out
- Auto-solves TikTok captchas
- Playwright-based, actively maintained

### PyTok — networkdynamics
- GitHub: https://github.com/networkdynamics/pytok
- Playwright-based TikTok scraper
- We borrow its scraping patterns for Modules 1, 2, 3
- Handles hashtag feeds, video metadata, sound data

### tiktok-creative-center-api — techgokdeniz
- GitHub: https://github.com/techgokdeniz/tiktok-creative-center-api
- Reverse-engineered Creative Center endpoints for programmatic trend discovery
- Trending videos, hashtags, songs, creators — sortable by views
- Covers 71 countries
- Used by: Viral Pattern Discovery (Phase 2)

### TikTok-Analyzer — kariemoorman
- GitHub: https://github.com/kariemoorman/tiktok-analyzer
- OpenCV + Whisper + NLP for viral video analysis
- Detects: face/object, speech-to-text, sentiment, audio pitch/prosody
- Used by: Viral Pattern Discovery (auto-detection pipeline)

### pyCapCut — GuanYixuan
- GitHub: https://github.com/GuanYixuan/pyCapCut
- Programmatic CapCut draft manipulation
- Parse templates, batch process, export programmatically
- Used by: CapCut bridge + template learning

### ~~TikTok-Api — davidteather~~ (REMOVED — uses raw HTTP, blocked immediately per our own research)

---

## Important Technical Notes (From Research)

**TikTok blocks scrapers fast**
- Single IP gets blocked within minutes
- Anti-bot measures update every 4–8 weeks
- Solution: add randomised delays in all scrapers, use Playwright (not raw HTTP)

**Scrape Tokchart for sounds, not TikTok directly**
- Since TikTok's dispute with Universal Music Group, audio metadata from TikTok often returns empty fields
- Tokchart is more reliable for sound trend data

**Anti-bot strategy (beyond random delays)**
- Stealth Playwright plugins (stealth.min.js) to mask automation fingerprints
- Session persistence: reuse browser context + cookies between runs
- Proxy rotation support in `config.py` for future scaling
- Graceful degradation: if selector not found, log HTML snapshot and fall back to cached data

**Browser-based only**
- All scraping must use Playwright — static HTTP requests get blocked immediately
- PyTok and TikTokAutoUploader both handle this correctly
