# Viral Content Workflow

Free tools and strategy to analyze viral TikTok/Reels, understand what works, and post your own content.

**This workflow is built for:** personal account, girl posting lip syncs + fit checks, goal is more views and going viral.

---

## How the TikTok Algorithm Works in 2026 (Know This First)

- You need **70%+ video completion rate** to go viral — people must watch most of your video
- The **first 3 seconds** decide everything — if they don't stop scrolling, it's over
- TikTok pushes a video to a small batch first, and if it performs well (watches, likes, shares, saves) it pushes to a bigger batch
- **Saves and shares** are the most powerful signals — they tell TikTok your content is worth keeping/spreading
- Post **3–5 times a week** consistently — the algorithm learns your style and rewards consistency
- Best days: **Tuesday–Thursday**, afternoon/evening
- Replying to comments fast after posting boosts your video in the first hour

---

## Step 1 — Find Trending Sounds

Do this **before filming** — build your video around the sound, not the other way around.

**TikTok Creative Center** — no account needed
- Shows top trending sounds, hashtags, creators right now
- Filter by region, niche, time period
- Most accurate because it IS TikTok
- https://ads.tiktok.com/business/creativecenter/inspiration/popular/hashtag/pc/en

**Tokchart** — no account needed
- Top trending audio today, fastest rising sounds, monthly charts
- Look for sounds that are **rising fast but not yet saturated** — get on them early
- https://tokchart.com

**In the TikTok app (free, no tools needed)**
- Search your niche keyword → tap Sounds tab → scroll sounds labeled "Popular"
- Search "viral sound" → tap Sounds tab → use what's trending this week

---

## Step 2 — Find Viral Videos in Your Niche

Search these on TikTok and filter by Most Viewed:
- `#fitcheck` `#outfitcheck` `#OOTD` `#fitcheckvibes`
- `lipsync` `lip sync` `lipsync trend`
- Look at accounts with similar vibes to yours and check their most viewed videos

Note the top 5–10 videos. These are what you'll reverse-engineer.

---

## Step 3 — Analyze Viral Videos

For each viral video you find, answer:
- What happens in the **first 2 seconds**? (this is the hook)
- What **sound** is used?
- What **hashtags** are in the caption?
- How **long** is the video?
- What is the video **actually doing** — transition, reveal, reaction, vibe?
- Why would someone **watch it again or save it**?

**Wallo.io TikTok Analyzer** — free, no account
- Paste any TikTok URL and get a full breakdown automatically
- https://www.wallo.io/tiktok-analyzer

**Toklytics** — free Chrome extension, no login
- Shows engagement rate + viral score on any profile as you browse
- https://chromewebstore.google.com/detail/toklytics-free-tiktok-ana/iknecpfjibbceneaacpmgkgffoniadoi

**Claude (already free)**
- Paste the caption, hashtags, or describe what the video does
- Ask: "why does this video go viral and how do I make my own version?"

---

## Step 4 — Track Trending Hashtags

**Hootsuite Trending Hashtags** — free, no account
- https://www.hootsuite.com/trending-hashtags

**Core hashtags for your niche (use 3–5 per video, mix big + small):**

Fit check:
- `#fitcheck` `#outfitcheck` `#OOTD` `#outfitinspo` `#fashiontiktok`
- `#fitcheckvibes` `#ootdglow` `#streetwear` `#fashioninspo`

Lip sync:
- `#lipsync` `#lipsyncing` `#lipsynchallenge`
- Add the sound name as a hashtag if it's trending

General reach:
- `#fyp` `#foryoupage` `#viral`
- Don't overuse #fyp alone — pair it with niche-specific tags

---

## Step 5 — How to Film Each Content Type

### Lip Sync Videos — What Makes Them Go Viral

- **Match the energy of the sound exactly** — your face, expressions, and movement must fit the vibe of the audio
- **Exaggerate your expressions** — the camera compresses everything, overdo it
- **Hook in the first second:** start mid-expression or mid-action, not standing still waiting for the sound to start
- **Look directly at the camera** — eye contact creates connection and stops the scroll
- **Add on-screen text** that teases what's about to happen (creates curiosity = people watch to the end)
- Keep it **under 15 seconds** unless the sound naturally demands longer
- **Rewatchability trick:** end the video exactly when the best part of the sound hits so people loop it

### Fit Check Videos — What Makes Them Go Viral

- **The reveal is everything** — start with a before/casual shot, then cut to the full fit
- Use **transition hooks**: movement-based cuts (spin, step forward, hand covers lens) synced to the beat drop
- **Show the full outfit head to toe** — don't cut off shoes
- **Add text overlay** with something that builds curiosity: "rate my fit", "was this too much?", "she said I was overdressed"
- **Film in good lighting** — natural light, or ring light facing you, not behind you
- **Short videos win**: 7–15 seconds is the sweet spot for fit checks
- **Sound choice matters more than the outfit** — a fit check on a trending sound gets 10x the push

---

## Step 6 — Content Plan (Post 3–5x a Week)

Run this weekly cycle:

| Day | Action |
|-----|--------|
| Monday | Check TikTok Creative Center + Tokchart for new trending sounds |
| Monday | Find 2–3 viral videos in your niche, analyze with Wallo.io or Claude |
| Tuesday | Film 2–3 videos based on what you found |
| Wednesday | Post video 1 (best one first) |
| Thursday | Post video 2 |
| Friday | Post video 3 |
| Weekend | Reply to all comments, check what performed, note what to improve |

---

## Step 7 — After You Post (First Hour Matters Most)

- Reply to **every comment** within the first hour
- Ask a question in your caption to encourage comments (more comments = more push)
- Share to your Instagram Stories to drive cross-platform views
- Don't delete and repost — it resets all momentum

---

## Step 8 — Schedule and Post

**TikTokAutoUploader** (haziq-exe) — best option, updated April 2026
- Playwright-based Python tool specifically built for TikTok
- Upload videos with real TikTok sounds — search by name or pull from your favourites
- Adds proper clickable hashtags (not just text)
- Schedule uploads up to 10 days in advance
- Auto-solves TikTok captchas
- Install: `pip install tiktokautouploader`
- https://github.com/haziq-exe/TikTokAutoUploader

**BrightBean Studio** — open source, self-hosted, free forever
- Multi-platform (TikTok + Instagram + more)
- Good if you want a visual dashboard to manage posts
- https://github.com/brightbeanxyz/brightbean-studio

**Mixpost** — open source, self-hosted, free forever
- Schedule posts, track analytics
- https://mixpost.app

---

## AI-Powered Analysis Tools (ViralFlow Automation)

These are the tools powering the automated ViralFlow system being built (see VIRALFLOW_PRD.md).
Use these manually now, or let the automated system run them for you once built.

### For Scraping Trends + Sounds
**PyTok** — open source Playwright-based TikTok scraper
- Gets hashtag feeds, video metadata, sound data
- https://github.com/networkdynamics/pytok

**TikTok-Api (davidteather)** — unofficial Python API wrapper
- Trending content, hashtag feeds, video data
- https://github.com/davidteather/TikTok-Api

### For Video Analysis (Vision AI)
**Qwen3 VL 32B — two ways to run**
- Best vision model for dynamic video, expressions, text overlays, on-screen text
- Matches Gemini 2.5 Pro on visual benchmarks
- Used by Video Spy (analyze viral videos) and Video Coach (critique yours)
- **Local:** `ollama pull qwen3-vl:32b` — runs on 128GB unified memory at Q8 + MTP, free forever, slower
- **Cloud:** Ollama Pro — faster, uses quota
- Switch between them in `config.py` with one line (`VISION_MODE = "local"` or `"cloud"`)

**Kimi K2.5 / K2.6 via Ollama Pro**
- Used for all text tasks — generating captions, ranking hashtags, pattern analysis
- Text only, low quota usage, keeps Qwen3 VL quota for vision tasks

### Key Research Findings to Know
- **Tokchart is more reliable than TikTok direct for sound data** — TikTok's UMG dispute
  caused audio metadata fields to return empty. Tokchart scrapes independently.
- **Single IP scraping gets blocked within minutes** — the automated tools handle this
  with randomised delays and Playwright browser sessions
- **TikTok's anti-bot measures update every 4–8 weeks** — always use browser-based
  tools (Playwright), never raw HTTP requests

---

## Full Summary

| Step | What to do | Tool | Cost |
|------|-----------|------|------|
| Know the algorithm | Read the rules above | — | Free |
| Find trending sounds | Before filming, find rising sounds | TikTok Creative Center, Tokchart | Free |
| Find viral videos | Search niche hashtags, filter Most Viewed | TikTok app | Free |
| Analyze them | Break down hook, sound, hashtags, format | Wallo.io, Toklytics, Claude | Free |
| Track hashtags | Find what's trending this week | Hootsuite, TikTok Creative Center | Free |
| Film with purpose | Use the lip sync / fit check rules above | — | Free |
| Post consistently | 3–5x a week, Tues–Thurs best | — | Free |
| Engage fast | Reply to comments in first hour | — | Free |
| Schedule + post | Auto-upload with real sounds + hashtags | TikTokAutoUploader | Free |
| Automated analysis | Run ViralFlow scripts for daily brief | See VIRALFLOW_PRD.md | Free (Ollama Pro) |
