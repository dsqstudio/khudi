---
name: hub-dataviz
description: >-
  Use when building or extending a local static web view (such as brain/tools/
  dashboards or Khudi Hub views): answers-first layout, tables before charts,
  phone-first responsive design with zero horizontal scroll, deterministic
  read-only JSON exporters, vendored assets only, and AA contrast.
---
# Hub Data Views (Tables First, Answers First)

A local web page is a **read-only view**. It reads small JSON or Markdown files produced by a canonical store or deterministic exporter, never mutates state, and never calls out to external CDNs.

## 1. Layout & Information Order ("Answers First")
- Start from the questions the user actually asks each week, one section per question, ordered by frequency.
- **Answer inside each section:** every section opens with a computed verdict or number (`p.hl-answer` with time period), followed immediately by the table or chart that proves it. Never add a duplicate summary-card strip above the detail.
- **Nothing appears twice.** Every number traces back to a source file and period, with a clear "Last updated" timestamp in the user's local timezone.
- **Tables first:** add a chart only when a trend over time is the point. Straight lines (`tension: 0`) for series; start count axes at zero; disable animations under `prefers-reduced-motion`.
- **Phone-first, zero horizontal scroll:** design for ~390px mobile, ~820px tablet, and ~1280px desktop. Never rely on `overflow-x: auto`. Stack table rows into cards under 600px (`.hl-table` with `td[data-label]`), hide secondary fields inside `<details>` (never modals), and collapse long lists past the top 5 or 12 behind `<details class="hl-all">show all N</details>`.

## 2. Deterministic Exporters (stdlib Python)
- **Read-only on sources:** open SQLite databases with `file:<path>?mode=ro` (or a snapshot).
- **Deterministic output:** sort keys and lists, omit "generated now" timestamps, and compute relative windows ("last 14 days") in the browser from ISO dates so files change only when data changes.
- **Quiet on no-op:** compare against existing output, write via temp file + `os.replace` only on change, and support `--check`.
- **Privacy at the exporter, not the page:** drop emails, phone numbers, card digits, and do-not-contact entries before writing JSON.

## 3. Themes, Assets, & Verification
- **Zero CDN / zero build:** vendor all fonts, styles, and scripts locally with their licences (`SIL OFL`, `MIT`, etc.). Escape every rendered string.
- **Theme tokens only:** use CSS custom properties (`--px-ink`, `--px-mute`, `--px-card`, `--px-soft`, `--px-line`, `--px-pink`, `--px-orange`, `--px-ok`, `--px-bad`) so Pixel, Mint, and Paper themes work across both light and dark modes.
- **Verify:** `scrollWidth == clientWidth` at 390px, 820px, and 1280px (with `<details>` open and closed), zero console errors, zero external network requests, and AA contrast >= 4.5:1.
