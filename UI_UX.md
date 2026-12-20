# UI_UX.md — SANKALPA Design System & Navigation Specification

> **Project:** SANKALPA (संकल्प) — Personal Discipline & Performance Intelligence System  
> **Design Language:** Obsidian Minimal — Dark-Only v1.0 (`OD-09`), Notion-Like Calm Precision  
> **Last Updated:** 2026-12-21  
> **Related Docs:** [SPEC.md](file:///home/anmol-gupta/Projects/SANKALPA/SPEC.md) · [SCORING.md](file:///home/anmol-gupta/Projects/SANKALPA/SCORING.md) · [ARCHITECTURE.md](file:///home/anmol-gupta/Projects/SANKALPA/ARCHITECTURE.md)

---

## 1. Design Vision & Core Principles

1. **Calm Discipline Over Dashboard Noise:** High signal-to-whitespace ratio; maximum 4–6 KPI tiles above the fold; zero flashing badges or aggressive gamification popups.
2. **Dark-First Obsidian Workspace:** Deep charcoal-slate canvas (`#0B0D10`) with crisp hairline borders (`#252D3A`) and subtle surface elevation—inspired by Notion Dark, Linear, and Raycast.
3. **10-Second Entry Guarantee:** Global Quick-Log palette (`Cmd/Ctrl + K` on desktop, Quick-Log FAB on mobile) allows logging water, habits, expenses, meals, or study sessions in `<= 3` interactions from anywhere.
4. **Honest Visuals:** Always display data coverage (`X/10 logged`) beside the Daily Performance Score; render missing data as calm neutral slate—never alarming red `0`s.
5. **Privacy by Default:** Private Vault (`M07`) is visually locked, blurred/redacted, and excluded from global search, dashboard cards, and browser tab titles.

---

## 2. Information Architecture & Navigation

### 2.1 Navigation Map (11 Routes)

```mermaid
flowchart TD
    Shell["SANKALPA App Shell\n(Sidebar / Bottom Nav + Cmd/Ctrl+K)"]

    subgraph Core["Core"]
        Dash["/  Dashboard\n(M01 Command Centre)"]
        Daily["/daily & /daily/:date\n(M09 Score + M10 Daily Reflection)"]
        Goals["/goals\n(M08 Goals & Planning)"]
        Analytics["/analytics\n(M09 Trends/Correlations + M10 Period Reviews)"]
    end

    subgraph Trackers["Trackers"]
        Study["/study\n(M02 Study & Work)"]
        Screen["/screen-time\n(M03 Digital Discipline)"]
        Nutrition["/nutrition\n(M04 Nutrition)"]
        Fitness["/fitness\n(M05 Fitness & Recovery)"]
        Finance["/finance\n(M06 Finance)"]
        Habits["/habits\n(M07 Habits & Private Vault)"]
    end

    subgraph System["System"]
        Settings["/settings\n(Targets, Sync, Vault, Backups & Export)"]
    end

    Shell --> Core
    Shell --> Trackers
    Shell --> System
```

### 2.2 Shell Chrome
- **Desktop Sidebar (`>= 1280px`):** Fixed `240px` width, collapsible to `64px` icon rail (`[` shortcut). Groups: **Core**, **Trackers**, **System**. Bottom footer houses Level/XP compact chip + Android sync status dot.
- **Top Bar (`56px` height):** Breadcrumb/page title, Date Switcher (`< Today >` on day-scoped views), Search/Quick-Log trigger (`⌘K`), Subtle Focus Timer pill (when active), Theme/Privacy lock button.
- **Mobile Bottom Nav (`< 768px`):** 4 primary tabs (`Home`, `Study`, `Habits`, `Analytics`) + centered **Quick-Log `+` FAB** opening a bottom action sheet + **`More` drawer** linking to remaining trackers (`Daily`, `Screen Time`, `Nutrition`, `Fitness`, `Finance`, `Goals`, `Settings`).

---

## 3. Page-by-Page Specifications (11 Routes)

### 3.1 `/` — Dashboard (Command Centre, M01)
- **Layout:** Clean 2-row bento grid (max-width `1280px`):
  - *Row 1 (Hero):* Daily Performance Score Ring (`0–100`) + Coverage Pill (`7/10 logged`) + mini 10-bar category spark strip | Today's Focus Goals (up to 5 pinned daily goals with inline check-off).
  - *Row 2 (KPI Strip, 6 compact cards):* Study min, Distracting min (+ last sync), Calories / Protein, Water mL, Today's spend vs daily allowance, Sleep duration.
  - *Row 3 (Action Row):* Quick-Log buttons (`+ Study`, `+ Water`, `+ Meal`, `+ Expense`, `+ Habit`, `Write Reflection`) + compact Level/XP/Streak pill.
- **Empty State:** First-run friendly card guiding user to log their first habit/session or configure targets in `/settings`.

### 3.2 `/daily` & `/daily/:date` — Daily Performance & Reflection (M09 + M10)
- **Layout:** Date navigator header (`< 2026-12-20 >`) with `Valid Day` / `In Progress` status badge + Formula version pill (`v1.0.0`).
- **Main Area (2-column desktop, stacked mobile):**
  - *Left:* Score Ring, Work Accuracy Index card, 14-day Consistency Index card, and **10 Category Score Cards** (`0–10` bar, objective vs subjective sub-split, `data_status` pill including a **visible `partial` badge** when partial per `OD-06`, expandable provenance drawer displaying `inputs_snapshot_json`).
  - *Right:* **Daily Reflection Editor (M10)** — mood/energy 1–5 toggles, wins, friction, structured Missed-Target Explanations (`category` + `reason_code` + note), Markdown journal, and `Complete Honesty Check` toggle.

### 3.3 `/study` — Study & Work Workspace (M02)
- **Layout:** Active Focus Timer banner (Pomodoro 25/5, Deep Work 50/10, Freeform) persisting across reloads.
- **Tabs:** `Overview & Timer` | `Sessions` | `Tasks & DSA` | `Revisions`.
- **Key Elements:** Subject breakdown stacked bar chart (Recharts), DSA accuracy ring (`clean` vs `hint` vs `unsolved`), overdue revision counter, inline quick-session backfill modal.

### 3.4 `/screen-time` — Digital Discipline (M03)
- **Layout:** Device sync health banner (`Pixel 7 · Synced 18m ago` or amber `Stale >24h` warning) + manual fallback quick-entry button.
- **Sections:** Distracting vs Neutral vs Productive summary cards; per-app daily usage bars vs `daily_limit_minutes` markers (Instagram, Snapchat, YouTube, Gaming, etc.); 7/30-day trend area chart; editable `Tracked Apps` classification table.

### 3.5 `/nutrition` — Nutrition Tracker (M04)
- **Layout:** Top macro progress bars (Calories `±10%` band indicator, Protein g, Carbs/Fat/Fiber compact row, Hydration mL with one-tap `+250ml` / `+500ml` / `+1L` buttons).
- **Sections:** Meal slots (`Breakfast`, `Lunch`, `Dinner`, `Snack`) with quality tags (`home_cooked`, `healthy_out`, `junk`); Saved Meal Templates rail for 2-tap repeat logging; 7-day calorie & protein trend.

### 3.6 `/fitness` — Fitness & Recovery (M05)
- **Layout:** Rest-Day toggle pill in header (`Mark Today as Rest Day` → `fitness_activity: rest_exempt`).
- **Sections:** Today's Workout card (with structured sets/reps/load logger), Sleep Record card (start/wake time picker, auto duration, quality & recovery 1–5), Body Metrics card (weight, steps, energy/soreness), 7-day rolling weight line chart & bedtime consistency chart.

### 3.7 `/finance` — Finance Tracker (M06)
- **Layout:** Header strip showing Today's Spend, Safe Daily Allowance, Month-to-Date Burn Rate progress bar (with 80% amber / 100% rose thresholds), and one-click `Confirm Zero-Spend Day` button.
- **Sections:** Ultra-fast expense entry row (`Amount`, `Category`, `Payment Method`, `need/want/impulse`), searchable transaction ledger, monthly category budgets manager, Recharts category breakdown & impulse trend.

### 3.8 `/habits` — Habit & Private Tracker (M07)
- **Tabs:** `Daily Habits` | `30-Day Matrix` | `Private Vault` *(hidden entirely when `hide_private_mode = true`)*.
- **Standard Habits:** One-tap completion checkboxes, `build`/`avoid` badges, Habit Strength % ring, current/best streak, archive toggle.
- **Private Vault UX (Strictly Isolated):**
  - **Locked State (default):** Neutral lock icon + passcode unlock modal (`Unlock Vault`). Zero entry counts, labels, or dates displayed.
  - **Unlocked State:** Neutral header (`Private Log`), visible countdown timer (`Auto-locks in 4:58` + instant `Lock Now` button), clean frequency/urge counter, days-since-event timer, private trigger breakdown chart, encrypted note list, independent `Export Vault` and `Wipe Vault` actions.
  - Blur/mask privacy overlay activates immediately on tab blur/visibility change (`document.hidden`).

### 3.9 `/goals` — Goals & Planning (M08)
- **Tabs:** `Daily (Today)` | `Weekly` | `Monthly` | `Long-Term` | `All / Overdue`.
- **Key Elements:** Expandable parent-child goal tree, priority chips (`P1`, `P2`, `P3`), progress bars with `+ Log Progress` popover, deadline countdown badges, gentle warning when `> 5` daily goals pinned, carry-over/defer modal with reason.

### 3.10 `/analytics` — Performance Intelligence & Reviews (M09 + M10)
- **Tabs:** `Trends` | `Comparisons` | `Correlations` | `Reviews (Weekly / Monthly)` | `Progress & XP`.
- **Visualizations (Recharts):**
  - 7/30/90-day Daily Score + Consistency Index line chart (gap-honest: breaks or dotted line on invalid/missing days).
  - 10-Axis Radar Chart comparing current period vs previous period.
  - 90-day discipline intensity heatmap calendar.
  - Correlation Explorer: dropdown X vs Y metrics displaying Pearson `r`, sample size `n`, scatter plot, and explicit `Insufficient data (n < 14)` guard + "Correlation ≠ causation" caption.
  - Weekly/Monthly Reflection tab with auto-populated quantitative period summaries.

### 3.11 `/settings` — System & Preferences
- **Sections (Left sub-nav or accordion):**
  - `Profile & Preferences` (display name, IANA timezone, currency, week start day).
  - `Scoring Targets` (**all personal targets editable** across all 10 categories — zero hardcoded thresholds per `OD-08`, missing-data policy defaulting to `normalize_active` per `OD-05`, active formula version viewer).
  - `Privacy & Vault` (enable/change Vault passcode, auto-lock timeout, `Hide Private Mode` toggle, opt-in Cat 10 restraint signal toggle [**OFF by default** per `OD-07`], independent Wipe Vault).
  - `Android Sync & Devices` (generate pairing QR/code, **Tailscale HTTPS** endpoint setup guide per `OD-03`, paired devices list, revoke token).
  - `Backups & Data` (create verified SQLite backup now, backup history list, JSON/CSV export, delete account).

---

## 4. Design System & Tailwind CSS v4 Tokens

Configured CSS-first in `frontend/src/styles/theme.css` using Tailwind CSS v4 `@theme` (no `tailwind.config.js`).

```css
@import "tailwindcss";

@theme {
  /* Obsidian Surfaces */
  --color-canvas: #0b0d10;
  --color-surface: #12161c;
  --color-surface-elevated: #181e27;
  --color-surface-hover: #1f2733;

  /* Borders & Hairlines */
  --color-border-subtle: #1f2631;
  --color-border-default: #252d3a;
  --color-border-strong: #364152;

  /* Text Hierarchy */
  --color-text-primary: #f3f5f8;
  --color-text-secondary: #9aa6b8;
  --color-text-muted: #6e7b8f;

  /* Brand & Interactive Accent */
  --color-accent: #6366f1;
  --color-accent-hover: #818cf8;
  --color-accent-soft: rgba(99, 102, 241, 0.14);

  /* Score Band & Semantic Tokens */
  --color-score-elite: #10b981;     /* 85 - 100 */
  --color-score-strong: #38bdf8;    /* 70 - 84 */
  --color-score-steady: #f59e0b;    /* 50 - 69 */
  --color-score-drift: #f43f5e;     /* < 50 */
  --color-score-missing: #475569;   /* missing / rest_exempt */

  --color-success: #22c55e;
  --color-warning: #f59e0b;
  --color-danger: #ef4444;
  --color-info: #38bdf8;

  /* Typography */
  --font-sans: "Inter", system-ui, -apple-system, sans-serif;
  --font-mono: "JetBrains Mono", ui-monospace, SFMono-Regular, monospace;

  /* Radii */
  --radius-sm: 6px;
  --radius-md: 10px;
  --radius-lg: 14px;
  --radius-full: 9999px;
}
```

> **Contrast & Theme Scope (`OD-09`):** `--color-text-primary` (`#F3F5F8`) on `#0B0D10` ≈ `17.5:1`; `--color-text-secondary` (`#9AA6B8`) on `#12161C` ≈ `7.1:1`; `--color-text-muted` (`#6E7B8F`) on `#0B0D10` ≈ `4.7:1` — passing **WCAG 2.1 AA (`>= 4.5:1`)** for body text. **Dark-only Obsidian is approved for v1.0**; CSS custom properties remain cleanly tokenized so an optional light theme can be added post-v1 without touching component code.

### Typography Scale
| Role | Font / Size / Weight | Usage |
| :--- | :--- | :--- |
| Page Title | `Inter`, `22px` / `600`, `-0.02em` | Route headings |
| Section Heading | `Inter`, `15px` / `600` | Card titles, tabs |
| Body / Control | `Inter`, `14px` / `400–500` | Standard UI text, forms |
| Caption / Label | `Inter`, `12px` / `500` | Metadata, pills, timestamps |
| Hero Score / KPI | `JetBrains Mono`, `32px` / `600`, `tabular-nums` | Score ring, timer, headline totals |
| Numeric Table Cell | `JetBrains Mono`, `13px` / `500`, `tabular-nums` | Currency, macros, minutes |

### Spacing & Motion
- **Grid:** `4px` base unit (`4, 8, 12, 16, 20, 24, 32, 48px`). Card padding `16px–20px`; page gutter `24px` desktop / `16px` mobile.
- **Elevation:** Flat hairline borders (`1px solid #252d3a`) instead of muddy dark drop shadows. Use subtle shadow **only** on floating modals/popovers (`Cmd+K`, dropdowns).
- **Motion:** Crisp `150ms–200ms ease-out` transitions for drawers, tabs, and bars. Strictly respect `@media (prefers-reduced-motion: reduce)`.

---

## 5. Core Reusable Component Inventory

| Component | Behavior & Spec |
| :--- | :--- |
| `ScoreRing` | SVG radial progress ring showing score (`0–100`), band color, and mandatory `X/10 logged` coverage pill. Shows `—` + `In Progress` when `< 5/10` active |
| `CategoryScoreBar` | Horizontal 0–10 bar with objective/subjective split indicator, `data_status` pill (**visible `partial` badge** for partial inputs per `OD-06`), and click-to-expand input provenance |
| `CommandPalette` | `Cmd/Ctrl + K` modal offering route jumps + instant quick-log commands (never indexes Private Vault!) |
| `QuickLogModal` | Compact keyboard-first forms (`Enter` submits, `Esc` closes) for Study, Water, Meal, Expense, Habit, Goal |
| `FocusTimerPill` | Persistent top-bar running timer chip synchronized with backend `started_at_utc` |
| `HabitStrengthRing` | Subtle circular indicator (`0–100%`) inspired by Loop Habit Tracker |
| `ChartCard` | Standardized Recharts wrapper (`ResponsiveContainer`, `#1F2631` dashed grid, dark tooltip `#181E27`, accessible data table toggle) |
| `SyncStatusBadge` | Shows `Online`, `Offline (N queued)`, `Syncing...`, or Android `Last sync 2h ago` / `Stale` |
| `VaultGate` | Passcode unlock modal, inactivity countdown bar, and `document.hidden` privacy blur shield |

---

## 6. Responsive Breakpoints, States & Accessibility

### 6.1 Breakpoints
| Breakpoint | Viewport | Layout Adaptation |
| :--- | :--- | :--- |
| Mobile | `< 768px` | Single-column cards, bottom nav + FAB, bottom-sheet modals, horizontal scroll for 30-day matrix |
| Tablet | `768px – 1279px` | Collapsible icon-rail sidebar (`64px`), 2-column bento grid |
| Desktop | `>= 1280px` | Full `240px` sidebar, max content width `1280px`, multi-column layouts |

### 6.2 Loading, Empty, Error & Offline States
- **Loading:** Structural dark shimmer skeletons matching final card dimensions (no jarring full-page spinners).
- **Empty:** Concise explanation + single primary CTA (e.g., *"No expenses logged today — Log expense or Confirm ₹0 day"*).
- **Error:** Inline calm banner with actionable retry button and `request_id` (zero raw stack traces).
- **Offline:** Non-blocking amber strip (`Offline — changes queued locally (N)`) with automatic replay on reconnect; clearly disables Vault writes when backend unreachable.

### 6.3 Keyboard Shortcuts & WCAG 2.1 AA Checklist
- **Shortcuts:** `⌘K` / `Ctrl+K` Command Palette · `[` Toggle Sidebar · `G D` Dashboard · `G S` Study · `G H` Habits · `G F` Finance · `L` Lock Vault immediately · `Esc` Close modal.
- **Accessibility:**
  - All interactive controls reachable via `Tab` with visible `2px` `#818CF8` focus ring.
  - Score bands **always** pair color with text label (`Elite`, `Strong`, `Steady`, `Drift`, `Missing`, `Rest`) — never color alone.
  - Minimum `44×44px` tap targets on mobile.
  - ARIA labels on icon-only buttons, dialogs (`role="dialog"`, focus trap), and live regions (`aria-live="polite"`) for quick-log confirmations.
