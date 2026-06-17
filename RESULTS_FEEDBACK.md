# ViralFlow — Results & Feedback Loop

Validate if following the brief actually improves performance. No point optimizing if we can't measure.

---

## How It Works

1. `results_logger.py` records every recommendation used (which brief, sound, time, hashtags)
2. After posting, you manually enter performance metrics (views, likes, shares, saves) or scrape them later
3. Data feeds back to refine Post Timer heuristics and Video Coach benchmarks

## Output (example)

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
