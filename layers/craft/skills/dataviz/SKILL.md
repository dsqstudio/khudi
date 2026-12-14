---
name: dataviz
description: >-
  Use when building or checking a local page, dashboard, or chart. Puts the
  computed answer first, shows unknowns as a dash and never as 0, keeps
  private data private, and checks it in a real browser at phone, tablet, and
  desktop width, in both themes, with readable contrast.
---
# Pages that answer a question

A local static web page is a **read-only instrument**. It reads small JSON or Markdown files produced by a deterministic exporter, never mutates state, and makes zero external network requests.

The `hl-*` classes and `--px-*` colours below come from Khudi's own pages, in `khudilib/ui/theme/` of the Khudi source. A page of your own can load only its own files, so copy the styles you use next to it, or define the same names yourself. The rules hold either way.

## 1. Layout & Computed `hl-answer` Discipline

1. **One section per recurring user question**, ordered by frequency of need.
2. **Computed `hl-answer` opens every section:** start each section with one crisp verdict or computed figure inside `<p class="hl-answer">…</p>` naming the exact time period and local `"Last updated"` timestamp, followed immediately by the table or chart that proves it.
3. **Nothing appears twice:** never place a redundant summary-card strip above sections that already answer the same questions.
4. **Tables first, charts second:** use a chart only when a trend over time is the point. Use straight lines (`tension: 0`), start count axes at `0`, and disable animations under `prefers-reduced-motion`.

## 2. Fail-Closed Privacy & Honest Unknowns

- **Strip privacy in the exporter, never in client JS:** drop emails, phone numbers, card/account digits, and do-not-contact (DNC) records *before* writing JSON (`no raw leaking`). Open SQLite sources read-only (`file:<path>?mode=ro` or a validated snapshot).
- **Render unknowns as `—` (with reason), never `0`:** if a metric is unmeasured, unverified, or missing source coverage, render `—` plus a clear muted reason (for example `"not yet verified"`), **never** `0` or `"zero gaps"`.
- **Deterministic exporters:** sort keys and lists, omit `"generated now"` wall-clock noise so unchanged data yields identical bytes, compute relative windows (`"last 14 days"`) in the browser from ISO dates, write atomically via temp file + `os.replace` only on change (`quiet on no-op`), and support `--check`.

## 3. Phone-First Responsive Layout (Zero `overflow-x: auto`)

- **Never hide wide tables behind `overflow-x: auto`:** horizontal table scrolling silently truncates columns and hides missing/error states.
- **Stack rows into cards below `600px`:** convert wide tables into mobile cards using `.hl-table` and `td[data-label]` so every column label and value stays visible cleanly.
- **Progressive disclosure via `<details>`:** keep secondary metadata inside inline `<details>` (never modals), and collapse long lists past the top 5 or 12 behind `<details class="hl-all"><summary>show all N</summary>…</details>`.
- **Wrap long strings safely:** apply `overflow-wrap: anywhere` and `pre-wrap` on markdown/code containers so long IDs or URLs never blow out viewport width.

## 4. Zero CDN, Theme Tokens & Contrast `>= 4.5:1`

- **Zero external requests:** vendor all fonts, styles, and scripts locally with their licences (`SIL OFL`, `MIT`, etc.). Escape every rendered string cleanly.
- **Theme tokens only:** bind all colours to CSS custom properties (`--px-ink`, `--px-mute`, `--px-card`, `--px-soft`, `--px-line`, `--px-pink`, `--px-pink-t`, `--px-ok`, `--px-bad`) so the page works in both a dark and a light theme.
- **Contrast bar:** verify foreground-to-background contrast is **`>= 4.5:1`** (WCAG AA) for all body text, muted labels, status badges, and links across both dark and light themes.

## 5. Browser Verification Checklist (Playwright)

Before declaring any Hub or static dashboard change done, run headless Playwright against the **real served view**:
1. **Three viewports:** inspect `390px` (mobile), `820px` (tablet), and `1280px` (desktop), asserting `document.documentElement.scrollWidth <= document.documentElement.clientWidth` at every width.
2. **2-theme open-`<details>` check:** switch between a dark and a light theme, expand `<details>` blocks (including `.hl-all` and `.hl-sub`), and re-check `scrollWidth <= clientWidth`, readable wrapping, and `>= 4.5:1` contrast with `<details>` open.
3. **Zero runtime errors or external calls:** assert `0` console errors, `0` uncaught page errors, `0` failed local asset requests, and `0` third-party network calls.
