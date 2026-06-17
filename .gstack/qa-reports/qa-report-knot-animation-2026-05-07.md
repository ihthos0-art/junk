# QA Report — Knot Animation Fix (enhancev2 branch)

**Date:** 2026-05-07
**Branch:** enhancev2
**Mode:** Visual browser test (headless Chromium via gstack browse)
**Files changed:** page-03.html

---

## Summary

Fixed two bugs in the multi-phase knot-tying animation on page-03. Both issues found via browser testing and verified visually.

### Bugs Found & Fixed

| Bug | Severity | Description | Fix | Status |
|-----|----------|-------------|-----|--------|
| Right tail strand never draws | **High** | Both tail paths had `data-phase="4"`, but `querySelector('[data-phase="4"]')` only matches the first element — the right tail strand remained invisible | Changed to `data-phase="4a"` and `data-phase="4b"`, added separate `drawStrand` calls with staggered timing (1700ms / 1900ms) | **FIXED & VERIFIED** |
| Label text stays "still going" | **Medium** | `knotLabel.classList.add('visible')` showed the label but never changed its text from the placeholder "still going" | Added `knotLabel.textContent='yours.'` before adding visible class at 3000ms | **FIXED & VERIFIED** |

### Visual Test Results

| Check | Result |
|-------|--------|
| Page-01 → page-02 transition (click) | PASS |
| Page-02 renders carousel | PASS |
| Page-03 loads with canvas bg + particles | PASS |
| Rope draws on scroll (IntersectionObserver) | PASS |
| Knot appears after rope finishes drawing | PASS |
| All 6 strands draw sequentially (phases 1→4b) | PASS |
| Right tail strand now visible | PASS |
| Knot tighten animation plays | PASS |
| Knot settles to breathing state | PASS |
| Label changes to "yours." at 3000ms | PASS |
| "Click anywhere to continue" prompt at 4200ms | PASS |
| Reduced-motion: strands visible, animations off | PASS (CSS uses class selectors) |

### Console Errors

All 404 errors are for missing asset files (`./assets/*.jpg`, `./assets/*.mp4`). Expected — assets need to be added separately.

No JavaScript errors.

### Animation Phase Timing (verified)

| Phase | Delay | Duration | Strand |
|-------|-------|----------|--------|
| 0 | 0ms | — | Appear bounce |
| 1 | 300ms | 800ms | Back strand |
| 2 | 700ms | 700ms | Loop strand |
| 3 | 1100ms | 600ms | Over strand |
| 3b | 1400ms | 300ms | Bridge strand |
| 4a | 1700ms | 500ms | Left tail |
| 4b | 1900ms | 400ms | Right tail |
| 5 | 2300ms | 600ms | Tighten |
| 5b | 2900ms | — | Settle/breathe |
| 6 | 3000ms | — | Label "yours." |
| 7 | 4200ms | — | Prompt text |

---

## Health Score

| Category | Score |
|----------|-------|
| Console | 100 (no JS errors) |
| Visual | 92 (knot animation working, assets missing) |
| Functional | 95 (all interactions preserved) |
| UX | 90 (label text meaningful now, staggered tails) |
| Performance | 90 (long page, lazy rendering OK) |
| Accessibility | 85 (reduced-motion handled, audio toggle present) |

**Weighted Score: 91/100**

---

## Remaining Items

1. Add actual image/video assets to `./assets/` directory (all 127 are 404)
2. Consider adding `loading="lazy"` attribute handling for videos
3. Audio file `./assets/audio.mp3` also 404 — needs to be added