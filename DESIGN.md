---
version: alpha
name: ViralFlow
description: Dark-mode UI for TikTok creators editing at night. Built for ViralFlow — AI-powered content growth system.
colors:
  primary: "#FF0050"
  secondary: "#25F4EE"
  surface: "#0F0F0F"
  surfaceElevated: "#1C1C1E"
  textPrimary: "#FFFFFF"
  textSecondary: "#A1A1A6"
  border: "#2C2C2E"
  success: "#34C759"
  warning: "#FF9F0A"
  danger: "#FF453A"
  info: "#0A84FF"
typography:
  display:
    fontFamily: "Inter"
    fontSize: "32px"
    fontWeight: 700
    lineHeight: 1.2
    letterSpacing: "-0.02em"
  headline:
    fontFamily: "Inter"
    fontSize: "24px"
    fontWeight: 600
    lineHeight: 1.3
    letterSpacing: "-0.01em"
  body:
    fontFamily: "Inter"
    fontSize: "16px"
    fontWeight: 400
    lineHeight: 1.5
    letterSpacing: "0"
  label:
    fontFamily: "Inter"
    fontSize: "12px"
    fontWeight: 500
    lineHeight: 1.4
    letterSpacing: "0.02em"
  caption:
    fontFamily: "Inter"
    fontSize: "11px"
    fontWeight: 400
    lineHeight: 1.4
    letterSpacing: "0.01em"
  mono:
    fontFamily: "JetBrains Mono"
    fontSize: "13px"
    fontWeight: 400
    lineHeight: 1.6
    letterSpacing: "0"
rounded:
  xs: "4px"
  sm: "8px"
  md: "12px"
  lg: "16px"
  xl: "24px"
  full: "9999px"
spacing:
  xs: "4px"
  sm: "8px"
  md: "16px"
  lg: "24px"
  xl: "32px"
  xxl: "48px"
  xxxl: "64px"
components:
  button-primary:
    backgroundColor: "{colors.primary}"
    textColor: "{colors.textPrimary}"
    typography: "{typography.label}"
    rounded: "{rounded.md}"
    padding: "12px 24px"
  button-primary-hover:
    backgroundColor: "#E60047"
    textColor: "{colors.textPrimary}"
  button-secondary:
    backgroundColor: "{colors.surfaceElevated}"
    textColor: "{colors.textPrimary}"
    typography: "{typography.label}"
    rounded: "{rounded.md}"
    padding: "12px 24px"
    border: "1px solid {colors.border}"
  card:
    backgroundColor: "{colors.surfaceElevated}"
    rounded: "{rounded.md}"
    padding: "{spacing.lg}"
    border: "1px solid {colors.border}"
  input:
    backgroundColor: "{colors.surface}"
    textColor: "{colors.textPrimary}"
    typography: "{typography.body}"
    rounded: "{rounded.sm}"
    padding: "10px 14px"
    border: "1px solid {colors.border}"
  progress-bar:
    backgroundColor: "{colors.border}"
    fillColor: "{colors.secondary}"
    rounded: "{rounded.full}"
    height: "4px"
  status-badge-raw:
    backgroundColor: "#3A3A3C"
    textColor: "{colors.textSecondary}"
    rounded: "{rounded.full}"
    padding: "4px 12px"
    typography: "{typography.caption}"
  status-badge-editing:
    backgroundColor: "rgba(37, 244, 238, 0.15)"
    textColor: "{colors.secondary}"
    rounded: "{rounded.full}"
    padding: "4px 12px"
  status-badge-approved:
    backgroundColor: "rgba(52, 199, 89, 0.15)"
    textColor: "{colors.success}"
    rounded: "{rounded.full}"
    padding: "4px 12px"
  status-badge-failed:
    backgroundColor: "rgba(255, 69, 58, 0.15)"
    textColor: "{colors.danger}"
    rounded: "{rounded.full}"
    padding: "4px 12px"
---

## Overview

ViralFlow is a local AI-powered TikTok growth system. The UI is used primarily at night by creators batch-editing content. Dark mode is the default and only theme — light mode is intentionally omitted to reduce eye strain during late-night editing sessions.

The visual identity borrows from TikTok's own palette (pink + cyan) so the tool feels native to the platform it serves. Clean, minimal surfaces keep attention on video thumbnails and analytics charts.

## Colors

**Primary — `#FF0050` (TikTok Pink)**
- CTAs, primary buttons, active states, key highlights
- Used sparingly — only for actions that move the workflow forward

**Secondary — `#25F4EE` (TikTok Cyan)**
- Progress bars, links, secondary highlights, loading spinners
- Contrast against dark backgrounds for visibility without aggression

**Surface — `#0F0F0F` (Near-black)**
- Main background. Deep enough that white text is comfortable at 1am.

**Surface Elevated — `#1C1C1E`**
- Cards, panels, modals, input backgrounds. Separated from base surface via 1px border, not shadow.

**Text — `#FFFFFF` primary, `#A1A1A6` secondary**
- White for all primary content. Gray for timestamps, metadata, muted labels.

**Semantic — Success `#34C759`, Warning `#FF9F0A`, Danger `#FF453A`, Info `#0A84FF`**
- Status badges, alerts, validation states. All at reduced opacity backgrounds (15%) with solid text.

## Typography

**Inter** for all UI text — clean, legible at small sizes, modern.
**JetBrains Mono** for data, logs, EDL JSON previews, file paths — monospace alignment matters for technical readouts.

Scale is tight. Creators glance at this UI; they don't read paragraphs. Headlines are bold and short. Body text is reserved for reports and coach feedback only.

## Layout

**Base grid: 8px**
All spacing, padding, margins are multiples of 8. No 5px, no 13px.

**Container max-width: 1200px**
Centered. On ultrawide monitors, whitespace on sides prevents eye travel fatigue.

**Card-based layout**
Each module (Trend Radar, Sound Scout, etc.) renders as a card on the dashboard. Cards are uniform height in rows, scroll internally if content overflows.

**Z-index scale:**
- Base content: 0
- Elevated cards: 10
- Modals/dropdowns: 100
- Toast notifications: 1000

## Elevation & Depth

No drop shadows in dark mode — they don't read well on `#0F0F0F`. Elevation is communicated via:
- 1px border (`#2C2C2E`) for card separation
- Slightly lighter surface (`#1C1C1E` vs `#0F0F0F`) for lifted elements
- Color accents (pink/cyan) for interactive depth

## Shapes

Cards and panels: `12px` radius — soft but not bubbly.
Buttons: `12px` radius — matches cards for consistency.
Status badges and pills: `9999px` (fully rounded) — scan-friendly at small sizes.
Inputs: `8px` radius — slightly tighter than cards.

## Components

### Buttons
- **Primary:** Pink fill, white text, 12px radius, 12px/24px padding. Hover darkens to `#E60047`.
- **Secondary:** Dark elevated fill, white text, 1px border. Used for "Cancel", "Skip", "Later".
- Disabled state: 40% opacity, no pointer events.

### Cards
- Elevated surface, 12px radius, 24px padding, 1px border.
- Header: headline + optional status badge, separated by 16px margin.
- Body: scrollable if >400px content.
- Footer: action buttons, right-aligned.

### Inputs
- Dark surface, 1px border, 8px radius. Focus: border color transitions to cyan.
- File drop zones: dashed border, cyan on drag-over.

### Progress Bars
- 4px height, full radius. Background: `#2C2C2E`. Fill: cyan.
- Used for Auto-Editor render progress, Video Coach analysis.

### Status Badges
Color-coded by video lifecycle state:
- `raw` — gray pill
- `analyzing` / `editing` — cyan pill
- `review` — info blue pill
- `approved` — green pill
- `posted` — muted green pill
- `failed_*` — red pill

## Do's and Don'ts

**Do:**
- Keep all backgrounds at or below `#1C1C1E`. No gray `#333` cards.
- Use pink only for primary CTAs. Two pink buttons on one card is a bug.
- Maintain 4.5:1 contrast for all text. White on `#1C1C1E` passes easily.
- Animate transitions subtly (150ms ease) — no bounce, no spring.

**Don't:**
- Don't add a light mode. The target user edits at night.
- Don't use shadows for elevation in this dark palette.
- Don't use serif fonts anywhere.
- Don't stack more than 3 cards wide on desktop — content gets lost.

## Responsive Behavior

**Desktop (1200px+):** 3-column dashboard grid. Modules as cards.
**Tablet (768–1199px):** 2-column grid. Sidebar collapses to hamburger.
**Mobile (<768px):** Single column, full-width cards. Gradio UI adapts natively.

## Export

The `npx @google/design.md` CLI can export this spec to Tailwind CSS v3 config for Gradio custom theming.

```bash
npx @google/design.md export --format json-tailwind DESIGN.md
```
