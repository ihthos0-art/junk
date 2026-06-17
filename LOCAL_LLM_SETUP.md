# ViralFlow — Local LLM Setup (Qwen3-VL-32B)

Complete guide to running Qwen3-VL-32B locally for ViralFlow vision tasks. Covers MTP, Q8/FP16, speculative decoding, and project integration.

---

## Prerequisites

- **Ollama** installed (`curl -fsSL https://ollama.com/install.sh | sh`)
- **llama.cpp** built with CUDA/Metal support (optional, for direct GGUF use)
- **128GB unified memory** (Strix Halo / Apple Silicon)
- **Python 3.10+**

---

## 1. Download the Model

### Via Ollama (Recommended)

```bash
# Default Q4_K_M (~20GB) — fastest download, lowest quality
ollama pull qwen3-vl:32b

# Q8_0 (~35GB) — recommended balance for 128GB systems
ollama pull qwen3-vl:32b-q8_0

# FP16 (~66GB) — highest quality, uses half your memory
ollama pull qwen3-vl:32b-fp16
```

### Via HuggingFace (For llama.cpp Direct)

```bash
pip install huggingface-hub

# Q8_0
huggingface-cli download Qwen/Qwen3-VL-32B-Instruct-GGUF \
  --include "*Q8_0*.gguf" --local-dir ./models/qwen3-vl-32b-q8

# FP16
huggingface-cli download Qwen/Qwen3-VL-32B-Instruct-GGUF \
  --include "*fp16*.gguf" --local-dir ./models/qwen3-vl-32b-fp16
```

### Model Files

| Quant | Size | Memory at Load | Best For |
|-------|------|----------------|----------|
| Q4_K_M | ~20 GB | ~24 GB | Quick tests, multiple models loaded |
| Q8_0 | ~35 GB | ~40 GB | **Production default** — best speed/quality ratio |
| FP16 | ~66 GB | ~72 GB | Quality-critical tasks, benchmarking |

---

## 2. MTP (Multi-Token Prediction)

Qwen3-VL-32B has **built-in MTP** — predicts multiple future tokens in a single forward pass. Speeds up generation 1.3-1.8x depending on prompt.

### In Ollama

MTP is **automatic** when loading Qwen3 models. No config needed.
Verify it's active:
```bash
ollama run qwen3-vl:32b-q8_0
# In the REPL: /set verbose
# Watch for "draft acceptance rate" in output
```

### In llama.cpp (Direct GGUF)

```bash
./llama-cli \
  -m models/qwen3-vl-32b-q8_0/qwen3-vl-32b-instruct-q8_0.gguf \
  --mmproj models/qwen3-vl-32b-q8_0/mmproj-qwen3-vl-32b-f16.gguf \
  -ngl 999 \
  --flash-attn \
  -p "Describe this image" --image input.jpg
```

MTP weights are embedded in the Qwen3 GGUF. llama.cpp auto-detects and uses them.

---

## 3. Speculative Decoding (Extra Speed Hack)

Speculative decoding uses a **small draft model** to predict tokens ahead. The large model verifies them in parallel. Adds 20-40% speedup on top of MTP.

### Draft Model Options

| Draft Model | Size | Speedup | Best For |
|-------------|------|---------|----------|
| **Qwen3-VL-30B-A3B** (MoE) | ~18GB Q4 | 1.2-1.4x | Same architecture, best compatibility |
| **Llama 3.2 Vision 11B** | ~7GB Q4 | 1.1-1.3x | Lighter, good for FP16 main model |
| **Qwen2-VL-7B** | ~5GB Q4 | 1.1-1.2x | Fastest, lowest overhead |

### Setup with llama.cpp

```bash
# Download draft model
ollama pull qwen3-vl:30b-a3b-q4_0
# Or from HF: huggingface-cli download Qwen/Qwen3-VL-30B-A3B-Instruct-GGUF

# Run with speculative decoding
./llama-cli \
  -m models/qwen3-vl-32b-q8_0.gguf \
  --mmproj models/mmproj-qwen3-vl-32b-f16.gguf \
  -md models/qwen3-vl-30b-a3b-q4_0.gguf \
  -ngl 999 \
  --flash-attn \
  -p "Your prompt" --image frame.jpg
```

Flags explained:
- `-md` — draft model path
- `--draft 4` — draft 4 tokens ahead (default: 5)
- `--draft-min 3` — minimum draft tokens to accept

### Setup with Ollama (Modelfile)

Create `Modelfile.speculative`:
```dockerfile
FROM qwen3-vl:32b-q8_0

PARAMETER speculative true
PARAMETER draft_model qwen3-vl:30b-a3b-q4_0
PARAMETER draft_tokens 4
```

```bash
ollama create qwen3-vl-32b-spec -f Modelfile.speculative
ollama run qwen3-vl-32b-spec
```

---

## 4. Performance Tuning

### Flash Attention

Always enable. Cuts memory use 20-30% and speeds up long contexts.

**Ollama:** Automatic in recent versions. Verify:
```bash
OLLAMA_DEBUG=1 ollama run qwen3-vl:32b-q8_0 2>&1 | grep -i flash
```

**llama.cpp:** Add `--flash-attn` flag.

### GPU Layer Offloading

Offload as many layers as possible to GPU. On 128GB unified memory, aim for 80-100%.

**Ollama:**
```bash
# Set in environment (add to ~/.bashrc or service override)
export OLLAMA_GPU_OVERHEAD=1GB
ollama run qwen3-vl:32b-q8_0
```

**llama.cpp:**
```bash
-ngl 999  # offload all possible layers
```

### Context Size

Default is 4096. For video analysis with 8 frames, you need ~8K-16K.

**Ollama:**
```bash
ollama run qwen3-vl:32b-q8_0
/set parameter num_ctx 16384
```

**llama.cpp:**
```bash
-c 16384  # context size
```

### Batch Size

Higher batch = better throughput for multiple frames.

**llama.cpp:**
```bash
-b 512   # batch size (default 2048, can raise to 4096)
-ub 512  # ubatch size
```

---

## 5. Q8 vs FP16 — How to Choose

### Benchmark Protocol

Run this on 5 viral videos + 5 of your own videos:

```python
import time
from viralflow.vision import analyze_video

for video in test_videos:
    t0 = time.time()
    result = analyze_video(video, model="qwen3-vl:32b-q8_0")
    q8_time = time.time() - t0

    t0 = time.time()
    result = analyze_video(video, model="qwen3-vl:32b-fp16")
    f16_time = time.time() - t0

    print(f"{video}: Q8={q8_time:.1f}s, FP16={f16_time:.1f}s")
```

### Expected Results

| Metric | Q8_0 | FP16 | Notes |
|--------|------|------|-------|
| **Load time** | ~30s | ~60s | From cold start |
| **Tokens/sec** | 8-12 | 5-8 | With MTP + Flash Attn |
| **Video analysis (8 frames)** | 15-25s | 25-40s | End-to-end |
| **Quality** | 98-99% of FP16 | 100% | Quantization loss minimal |
| **Memory free after load** | ~88 GB | ~56 GB | Room for other models? |

### Recommendation

- **Daily use:** Q8_0 — fast enough, quality indistinguishable for TikTok analysis
- **Benchmarking / validation:** FP16 — establish ground truth
- **Running multiple models:** Q4_K_M main + Q8_0 backup

---

## 6. Project Integration

### Config (`config.py`)

```python
from pathlib import Path

# === Vision Model Config ===
VISION_MODEL = "qwen3-vl:32b-q8_0"      # Options: qwen3-vl:32b-fp16, qwen3-vl:32b-q4_0
VISION_MODE = "local"                    # "local" or "cloud"
OLLAMA_HOST = "http://localhost:11434"

# Performance tuning
NUM_CTX = 16384          # Context size for 8-frame video analysis
BATCH_SIZE = 512         # Higher = better throughput
FLASH_ATTN = True        # Always on if supported
GPU_LAYERS = 999         # Offload all to GPU

# Speculative decoding (optional speed boost)
SPECULATIVE = True
DRAFT_MODEL = "qwen3-vl:30b-a3b-q4_0"    # or None to disable
DRAFT_TOKENS = 4

# Fallback chain if model fails to load
VISION_FALLBACK_CHAIN = [
    "qwen3-vl:32b-q8_0",
    "qwen3-vl:32b-fp16",
    "qwen3-vl:32b-q4_0",
]
```

### Python Client (`viralflow/llm_client.py`)

```python
"""Unified LLM client for ViralFlow. Handles Ollama local + cloud fallback."""

import base64
import json
from pathlib import Path
from typing import Literal

import ollama
from pydantic import BaseModel

from config import VISION_MODEL, OLLAMA_HOST, NUM_CTX, VISION_FALLBACK_CHAIN


class FrameAnalysis(BaseModel):
    video_type: Literal["lip_sync", "fit_check", "transition", "vlog", "other"]
    aesthetic_score: int  # 1-10
    hook_quality: int     # 1-10
    text_overlay: str     # detected text on screen
    transition_type: Literal["cut", "fade", "wipe", "zoom", "none"]
    lighting_quality: Literal["poor", "fair", "good", "excellent"]
    confidence: float     # 0.0-1.0


class LLMClient:
    def __init__(self):
        self.client = ollama.Client(host=OLLAMA_HOST)
        self.model = VISION_MODEL
        self._verify_model()

    def _verify_model(self):
        """Ensure model is pulled. Auto-pull if missing."""
        try:
            self.client.show(self.model)
        except ollama.ResponseError:
            print(f"Model {self.model} not found. Pulling...")
            self.client.pull(self.model)

    def _encode_image(self, path: Path) -> str:
        with open(path, "rb") as f:
            return base64.b64encode(f.read()).decode()

    def analyze_frames(
        self,
        frame_paths: list[Path],
        prompt: str,
        system: str = "You are a TikTok video analysis expert.",
    ) -> FrameAnalysis:
        """Analyze 3-8 video frames with Qwen3-VL."""
        images = [self._encode_image(p) for p in frame_paths]

        messages = [
            {"role": "system", "content": system},
            {
                "role": "user",
                "content": prompt,
                "images": images,
            },
        ]

        response = self.client.chat(
            model=self.model,
            messages=messages,
            options={
                "num_ctx": NUM_CTX,
                "temperature": 0.3,   # Low temp for consistent analysis
                "num_predict": 1024,  # Max output tokens
            },
            format="json",  # Enforce JSON output
        )

        return FrameAnalysis.model_validate_json(response.message.content)

    def generate_caption(
        self,
        video_description: str,
        hashtags: list[str],
    ) -> str:
        """Text-only task — use Kimi K2.5 via Ollama Pro (cloud)."""
        # This routes to cloud text model, not local vision model
        pass  # See cloud_client.py
```

### Prompt Templates (`viralflow/prompts/vision.py`)

```python
VIDEO_TYPE_PROMPT = """Analyze these {n_frames} frames from a TikTok video.

Classify the video type and rate quality:
- video_type: "lip_sync", "fit_check", "transition", "vlog", or "other"
- aesthetic_score: 1-10 (visual appeal, lighting, composition)
- hook_quality: 1-10 (does the first frame stop the scroll?)
- text_overlay: any text visible on screen (transcribe exactly)
- transition_type: "cut", "fade", "wipe", "zoom", or "none"
- lighting_quality: "poor", "fair", "good", "excellent"
- confidence: 0.0-1.0

Return valid JSON only."""

VIRAL_PATTERN_PROMPT = """Compare these frames to the reference viral pattern.

Reference: {reference_description}
Match metrics:
- aesthetic_match: 1-10 (color palette, vibe, editing style)
- structure_match: 1-10 (hook placement, pacing, transitions)
- sound_sync: 1-10 (visuals match beat drops/lyrics)
- overall_confidence: 0.0-1.0

Return valid JSON only."""
```

### Error Handling

```python
# In llm_client.py — add to analyze_frames()

def analyze_frames_with_fallback(self, frame_paths, prompt):
    """Try primary model, fall back through chain on failure."""
    models = [self.model] + [m for m in VISION_FALLBACK_CHAIN if m != self.model]

    for model in models:
        try:
            return self._call_model(model, frame_paths, prompt)
        except Exception as e:
            print(f"Model {model} failed: {e}. Trying fallback...")
            continue

    raise RuntimeError("All vision models failed.")
```

---

## 7. Quick Start Commands

```bash
# 1. Install Ollama
curl -fsSL https://ollama.com/install.sh | sh

# 2. Pull model
ollama pull qwen3-vl:32b-q8_0

# 3. Verify it works
ollama run qwen3-vl:32b-q8_0
>>> Describe this image [upload test frame]

# 4. Test with project client
cd ~/ihthos0-art/Timeline
python -m viralflow.test_vision --frame data/test_frame.jpg

# 5. Benchmark Q8 vs FP16
python -m viralflow.bench_vision --quant q8
python -m viralflow.bench_vision --quant fp16
```

---

## 8. Troubleshooting

| Problem | Fix |
|---------|-----|
| "out of memory" on load | Switch to Q8 or Q4; close other apps; reduce `num_ctx` |
| Slow tokens/sec (<5) | Enable Flash Attention; increase GPU layers; check thermals |
| Model returns garbled text | Wrong `mmproj` file — must match model version |
| Ollama won't start | `sudo systemctl start ollama` or `ollama serve` |
| "connection refused" | Ollama not running — start with `ollama serve` |
| Frames not recognized | Ensure images are JPG/PNG, <5MB each |

---

## 9. Files

| File | Purpose |
|------|---------|
| `config.py` | Model selection, performance params, fallback chain |
| `viralflow/llm_client.py` | Unified Ollama client with JSON output |
| `viralflow/prompts/vision.py` | All vision prompts (type, pattern, critique) |
| `viralflow/test_vision.py` | Quick validation script |
| `viralflow/bench_vision.py` | Q8 vs FP16 benchmark |

---

*Last updated: 2026-05-22*
