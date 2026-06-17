# ViralFlow — AI Model Stack

Which models power each module, how to run them, and quota fallback strategy.

---

## Vision Models (Video Spy + Video Coach)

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

## Full Model Table

| Model | Used For | Mode |
|-------|---------|------|
| **Qwen3 VL 32B** | Video Spy, Video Coach (vision) | Local or Cloud |
| **Kimi K2.5 / K2.6** | Trend Radar, Sound Scout, Post Timer, captions | Cloud (text only — fast, low quota) |
| **Gemma 4 31B** | Test candidate — native video, official Ollama | Local or Cloud |
| **Llama 4 Scout** | Backup vision if Qwen3 VL hits cloud limits | Cloud |
| **Llama 3.2 Vision 90B** | Secondary vision backup | Cloud |
| **Llama 3.2 Vision 11B** | Quick/light frame descriptions only | Local or Cloud |
| ~~Granite 3.2 Vision~~ | ~~Skip~~ | Enterprise PDF model — wrong use case |

## Vision Model Comparison (128GB Unified Memory)

Research across all open-source VLMs shows **no 50-100B parameter model beats Qwen3-VL-32B on video benchmarks while fitting in 128GB unified memory**.

| Model | VideoMME | MLVU | MVBench | Q4 Size | Q8 Size | Fits 128GB? |
|-------|----------|------|---------|---------|---------|-------------|
| **Qwen3-VL-32B** | **76.6** | **82.1** | 72.8 | ~20 GB | ~35 GB | Yes, even F16 |
| InternVL3-78B | 72.7 | 79.5 | **78.7** | ~47 GB | ~84 GB | Q4 yes, Q8 maybe |
| Qwen2.5-VL-72B | 73.3 | 74.6 | 70.4 | ~49 GB | ~79 GB | Q4 yes |
| Llama 4 Scout | 62.8 | 67.4 | — | ~65 GB | ~115 GB | Q4/Q5 yes |
| Gemma 4 31B | ? | ? | ? | ~18 GB | ~35 GB | Yes |
| Qwen3-VL-235B MoE | **79.2** | **84.3** | **76.5** | ~143 GB | — | **No** |

**Key findings:**
- Qwen3-VL-32B punches far above its weight — beats 78B models on general video understanding
- InternVL3-78B wins on MVBench (temporal reasoning) but loses on VideoMME/MLVU
- Llama 4 Scout fits easily but trails badly on video benchmarks
- Gemma 4 31B is untested on video benchmarks — worth a side-by-side test
- Qwen3-VL-235B MoE is the next real step up, but needs 192GB+

## Qwen3 VL Capabilities (From Research)

| Task | Accuracy | Frames Needed |
|------|----------|---------------|
| Video type classification (fit-check vs lip-sync) | **75-85%+** | 3-8 frames |
| Aesthetic matching (reference-based) | Reliable ranking | 2-3 reference + 3 target |
| Transition detection (cuts, fades, wipes) | Strong | 3-8 frames |
| Text overlay style detection | Good | 2-3 frames |
| Color grading / palette description | Directional | 2-3 frames |

**Token costs:** 10 videos/week × ~2,000 tokens = ~20,000 tokens/week. Trivial on Ollama Pro.

**Bug workaround:** Multi-turn conversation bug (#181) — use fresh conversation per video or batch all into single prompt.

**Alternatives for expert aesthetic scoring:** ArtiMuse (InternVL-3) or AesR1 (Qwen2.5-VL-7B with RL)

## Quota Fallback Automation

- Track daily Qwen3 VL usage in `data/quota_log.json`
- If cloud quota exhausted: fallback chain:
  1. `Gemma 4 31B` (local — if tested and approved)
  2. `Llama 4 Scout` (cloud)
  3. `Llama 3.2 Vision 11B` (local)
- Alert user when switching, with estimated quality drop

## Testing Gemma 4 31B

Pull and benchmark against Qwen3-VL-32B on actual TikTok frames:
```bash
ollama pull gemma4:31b
# Run side-by-side on 5 viral videos + 5 test videos
# Compare: video type classification, aesthetic matching, transition detection
```
If scores match or beat Qwen3-VL-32B, promote to primary or alternate.
