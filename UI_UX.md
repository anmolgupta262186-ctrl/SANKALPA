# UI_UX.md — SANKALPA Design System & Navigation Specification

> **Project:** SANKALPA (संकल्प) — Personal Discipline & Performance Intelligence Platform  
> **Design Language:** Obsidian Minimal Platform UI/UX v2.0 — **Dark-Only v1.0 (`OD-09`)**, Notion-Like Calm Precision (`ARD-01`–`ARD-15` approved, 2026-12-21)  
> **Last Updated:** 2026-12-24 *(M7 RC on `milestone/m7-security-polish-v1`: `v1.0.0` badge, `Trackers` mobile tab, skip-to-content link, `G D`/`G C`/`G T`/`G S`/`G A` chords, `MoreDrawer` `Escape`, `Modal` focus restore & scroll cap, `0` ESLint warnings)*  
> **Related Docs:** [PRODUCT_ARCHITECTURE_REVISION.md](file:///home/anmol-gupta/Projects/SANKALPA/PRODUCT_ARCHITECTURE_REVISION.md) · [SPEC.md](file:///home/anmol-gupta/Projects/SANKALPA/SPEC.md) · [SCORING.md](file:///home/anmol-gupta/Projects/SANKALPA/SCORING.md) · [ARCHITECTURE.md](file:///home/anmol-gupta/Projects/SANKALPA/ARCHITECTURE.md)

---

## 1. Design Vision & Core Principles

1. **Calm Discipline Over Dashboard Noise:** High signal-to-whitespace ratio; clean bento grid (`sm` / `md` / `lg` presets); zero aggressive gamification popups.
2. **Dark-Only Obsidian Workspace (`OD-09`):** Deep charcoal-slate canvas (`#0B0D10`) with crisp hairline borders (`#252D3A`); CSS custom properties remain tokenized for future light-theme support.
3. **10-Second Entry Guarantee:** Dynamic `Cmd/Ctrl + K` palette (desktop) and centered `+` Quick-Log FAB (mobile) log any active non-vault tracker in `<= 3` interactions.
4. **Honest Visuals (`Missing ≠ Failure`):** Unlogged days always render as calm neutral slate (`#1F2631`), never alarming red `0`s; coverage % and visible `partial` badges (`OD-06`) always pair with scores.
5. **Clear Separation & Privacy:** User-created Workspaces (`/w/:slug`) live visually apart from Core System modules. Private Vault (`/vault`, gated on `ARD-07` / `R-06`) is locked by default, hideable, and never indexed in `Cmd/Ctrl + K` or dashboards.

---

## 2. Information Architecture & Navigation

### 2.1 Revised Navigation Map (Zero Hardcoded Domain Trackers — `ARD-12`)

```mermaid
flowchart TD
    Shell["SANKALPA App Shell\n(Obsidian Dark + Quick Actions + Cmd/Ctrl+K)"]

    subgraph Quick["Top-Level Discoverable Actions"]
        AddT["+ Add Tracker\n(Guided AddTrackerModal)"]
        AddW["+ Create Workspace\n(WorkspaceFormModal)"]
    end

    subgraph Core["Core System"]
        Dash["/  Dashboard\n(Onboarding / Widgets sm/md/lg)"]
        Daily["/daily/:date  Daily Inspector\n(Entries, Manual Mark, Rating & Reflection)"]
        Cal["/calendar  Calendar & Activity\n(Month M2 · Year Heatmap & Week M3)"]
        Studio["/trackers & /trackers/:id\n(Tracker Studio, Templates & Private Tab)"]
        Ana["/analytics  Analytics & Progression (M5 Live)"]
    end

    subgraph Workspaces["My Workspaces (User-Created)"]
        WS1["/w/:slug  User Workspace\n(Categories + 1-level Subcategories)"]
    end

    subgraph System["System"]
        Vault["/vault  Private Vault\n(Gated ARD-07 / Hideable)"]
        Tel["/telemetry  Telemetry & Sync (Placeholder: M6)"]
        Set["/settings  Settings (Sticky Save/Discard)"]
    end

    Shell --> Quick
    Shell --> Core
    Shell --> Workspaces
    Shell --> System
```

> **Legacy M1 Routes Retired in M2:** `/study`, `/screen-time`, `/nutrition`, `/fitness`, `/finance`, `/habits`, `/goals` redirect cleanly to `/trackers?tab=templates`. Remaining future-milestone pages (`Analytics` M5, `Telemetry` M6) stay explicitly marked as upcoming placeholders — never misrepresented as completed features.  
> **Reserved Core Slugs (Blocked for `/w/:slug`):** `calendar`, `daily`, `analytics`, `trackers`, `settings`, `vault`, `telemetry`, `login`, `setup`, `forgot-password`, `reset-password`, `w`, `api`, `health`, `new`.

### 2.2 Shell Chrome
- **Desktop Sidebar (`>= 1280px`):** `240px` collapsible to `64px` icon rail (`[` shortcut). Distinct quick-action buttons (`+ Add Tracker`, `+ Create Workspace`) sit above three groups: **Core System** (`Dashboard`, `Daily`, `Calendar`, `Tracker Studio`, `Analytics`), **My Workspaces** (dynamic user list `/w/:slug` + `+ Create Workspace`), **System** (`Telemetry`, `Settings`). Footer displays active version/theme status (removing hardcoded `Formula v1.0.0` / `M1` badge).
- **Top Bar (`56px`):** Breadcrumb/title, Date Switcher (`< Today >` on date-scoped views), Search/Quick-Log (`⌘K`), connection status badge, privacy/sign-out menu.
- **Mobile Bottom Nav (`< 768px`):** 4 core tabs (`Home`, `Calendar`, `Workspaces`, `More`) + centered **`+` Quick Action FAB** (`Add Tracker`, `Create Workspace`, `Mark Today`, recent standard trackers) + **`More` drawer** (`Daily`, `Tracker Studio`, `Analytics`, `Telemetry`, `Vault` [if enabled/visible], `Settings`).

---

## 3. Page-by-Page Specifications

### 3.0 `/login`, `/forgot-password`, `/reset-password` — Authentication & Email Recovery (`ARD-13`)
- **`/login`:** Adds a quiet `Forgot password?` link below the password field routing to `/forgot-password` (existing sign-in flow unchanged).
- **`/forgot-password`:** Checks `GET /api/v1/auth/recovery-status` on load.
  - When `email_recovery_enabled = false`: displays calm offline notice explaining that optional email recovery is unconfigured/disabled and shows the always-available local-owner CLI command (`python -m app.cli.recover_account --email <email>`).
  - When `email_recovery_enabled = true`: collects email and shows **uniform** confirmation copy (*"If an active account matches that email, a password-reset link has been sent."*) regardless of account existence or transient outage, plus a subtle reminder that local owners can use the offline CLI if no email arrives.
- **`/reset-password`:** Immediately strips `?token=` from browser address bar via `window.history.replaceState` on mount (paired with `Referrer-Policy: no-referrer`), collects new password + confirmation (`10..128` chars), submits token inside the `POST` JSON body, and redirects to `/login` with a confirmation notice explaining all prior sessions were signed out. Explicitly notes that resetting login password does **not** reset the separate Private Vault passcode (`ARD-07`).

### 3.1 `/` — Customizable Dashboard (`ARD-06`, `ARD-12`)
- **M2 Clean Start (Replaces M1 Synthetic `10-Category Snapshot`):** Removes the hardcoded 10-category bar chart and fixed sample KPI tiles. When zero trackers exist, shows calm onboarding cards: **`+ Add Tracker`**, **`+ Create Workspace`**, and **`Browse 10 Starter Templates`** (plus quick link to mark today on `/calendar`).
- **Bento Grid (`max-width: 1280px`, Live in M3):** Renders `dashboard_widgets` ordered by `(is_pinned DESC, sort_order ASC)` via a single batched `GET /api/v1/dashboard/today` call using clean responsive presets (`sm` = 1 col / 4 of 12, `md` = 2 cols / 6 of 12, `lg` = full row / 12 of 12). Customize mode enables add/remove/pin/unpin/resize/reorder/restore defaults (`POST /api/v1/dashboard/widgets/reset`). Approved widget types: `score_ring`, `calendar_heatmap` (13w overall or standard per-tracker), `tracker_kpi`, `tracker_quick_log`, `workspace_summary`, `streak_xp`, `daily_notes`. **Never** binds or displays `visibility = 'private'` trackers (`422`) or private notes.
- **M1/M2 Notice:** Until M4 live scoring activates, `score_ring` displays clearly labelled upcoming/in-progress state.

### 3.2 `/trackers` & `/trackers/:id` — Tracker Studio, Add Tracker Wizard & Private Tab
- **Tabs on `/trackers`:** `Active Trackers` (standard only) | `Templates` (10 `system_starter` incl. `Goals` + `user_custom`) | `Private` *(hidden when `hide_private_mode = true`, explicit opt-in load)* | `Archived`.
- **Two Separate Discoverable Creation Flows:**
  1. **`+ Add Tracker` Guided Wizard (`AddTrackerModal` / `/trackers/new`):**
     - *Step 1 — Identity, Placement & Universal Tracking Mode:* Name, description, whitelisted Lucide icon, color token / `#RRGGBB`, optional workspace + category + optional 1-level subcategory *(`ARD-14` / `Q4`: may leave unassigned or create inline via `+ New Workspace` / `+ New Category`)*, **`visibility`** (`standard` default vs `private` with honest `R-06` note), and **`tracking_mode`** *(`ARD-15` Clarification: **`Manual Input`** default vs **`Yes/No`**, orthogonal to `entry_mode`, available to every tracker with zero hardcoded thresholds)*.
     - *Step 2 — Fields, Target Condition & Limits:* For `Manual Input`, add/reorder up to 20 typed fields across all **10 `ARD-02` types**, primary metric selector, `entry_mode` (`single_daily` | `multi_entry`), and optional non-forcing `reference_target` (`auto_evaluate_status: false`). For `Yes/No`, choose **`Simple Yes/No`** *(prompt only, no numeric target required, e.g., "Did I work out today?")* or **`Threshold Condition`** *(operator `<`, `<=`, `>`, `>=`, `=`, `!=`, exact `Decimal` target value, unit, optional prompt label)*.
     - *Step 3 — Schedule, Calendar & Statuses:* Schedule rule, `show_in_calendar` toggle, custom status labels/colors mapped to canonical `status_kind` buckets.
     - *Step 4 — Optional Rating Rules (`ARD-09`):* Independent `rating_enabled` toggle (`false` default), configurable `scale_min`/`scale_max`, declarative rule selector incl. **`range_tiers`** visual bracket editor with **live overlap/gap validation** and **live test-value preview** (`POST /api/v1/trackers/rating-preview`).
     - *Step 5 — Optional Scoring Opt-In:* `scoring_enabled` toggle (`false` default; explicit confirmation warning if `visibility = 'private'`), relative weight, overlap warning for duplicate `template_key`/`connector_key`.
  2. **`+ Create Workspace` Modal (`WorkspaceFormModal`):** Distinct flow for creating/editing/archiving customizable `/w/:slug` modules containing categories and trackers.
- **Tracker Detail (`/trackers/:id`):** Tabs for `Fields` (locks `field_key` after first entry; soft-archive preserves history), `Statuses`, `Rating` (edit `range_tiers` & test values), `Scoring` (M4), `Calendar` (**separate per-tracker calendar**, including manual per-tracker date marks and custom status label snapshots), and `History` ledger *(Approved `ARD-15`, `Q11`–`Q12`: renders reusable `TrackerEntriesList` with chronological timestamps, create/edit/delete, and running day totals, plus `TrackerAggregationSummary` with `Daily`/`Weekly`/`Monthly`/`Custom` switcher, `SUM`/`AVG`/`MIN`/`MAX`/`COUNT` selector showing only valid modes per field type, dynamic `Group by` field selector, and exact `tabular-nums` breakdown — Expense & Nutrition remain configurable templates with zero hardcoded domain pages; non-disjoint `multi_select` groups display a clear warning that overlapping group totals must not be added together; unlogged empty periods display calm neutral empty states distinct from explicit `0` entries)*. Menu actions: **Save as Template** (zero personal entries), **Archive** *(default reversible action)*, **Restore**, and **Delete Permanently** *(`ARD-14`: explicit confirmation modal displaying entry count, warning that entries/summaries/per-tracker marks will be deleted while immutable `tracker_score_snapshots` stay preserved, recommending Archive first)*.
- **Private Trackers UX (`visibility = 'private'`, `ARD-11` / `Q7`):** Shows subtle `Private` badge; dedicated separate calendar tab; never indexed in `Cmd/Ctrl + K` or bindable to Dashboard widgets; optional privacy blur on `document.hidden`; honest disclosure that ordinary private trackers rely on **session authentication, `hide_private_mode`, and strict backend authorization** (NOT encryption and NOT a separate security boundary; stored in standard SQLite on unencrypted `ext4`, `R-06`), linking to gated Private Vault (`ARD-07` / `Q9`).

### 3.3 `/w/:slug` — User-Created Workspace
- Clean header with workspace icon, color accent, description, edit/archive controls, **Delete Workspace** *(`ARD-14` / `Q5`: guarded with `409 WORKSPACE_NOT_EMPTY` explanation while trackers remain assigned — no force deletion)*, `+ Add Tracker`, and `+ From Template`.
- Groups standard trackers by **Category** and optional **1-level Subcategory** (`ARD-03`) with inline Quick-Log actions, category edit/archive/delete controls (`SET NULL`, never destroys trackers), and compact activity indicators.

### 3.4 `/calendar` — Calendar-First Activity Intelligence (`ARD-10`, `Q6`)
- **Mode Switch:** `Overall Activity` *(standard trackers + overall manual marks; zero private trackers)* vs. specific standard tracker dropdown (`Per-Tracker Calendar`). Private trackers open their calendar strictly from `/trackers/:id?tab=calendar`.
- **View Switcher (Unified `?view=month|year|week` Tabs, M2–M3 Live):**
  - `Month` **(M2 + M3 Enhanced):** Classic calendar grid with widened `Calendar view` selector (`min-w-[240px] sm:w-72`), `Today` shortcut, manual mark dot/tint, logged tracker & multi-entry counts, notes indicator, day flags (`Rest`, `Travel`), and responsive `SelectedDayDetailPanel` (inline quick mark, day flags, batched entries, and link to `/daily/:date`).
  - `Year` **(M3 Live):** 52–53 week GitHub-style heatmap (`365` / `366` leap-year days) respecting `week_start_day` and user timezone, year switcher, summary stat strip, keyboard arrow-key navigation, accessible hover/focus readout, clear legend (`Unlogged`, `Rest / Exempt`, `Missed`, `Partial / Mixed`, `Achieved`, `Manual Mark`), and `SelectedDayDetailPanel` (`< 150ms`). Also available as a `Month | Year` toggle inside `PrivateTrackerCalendarView` with blur shield.
  - `Week` **(M3 Live):** Monday–Sunday tracker × 7-day matrix with prev/next/Today navigation, workspace filter, `Show archived` toggle (excludes private trackers), clickable cells opening `WeeklyCellModal`, desktop sticky-column table, and mobile stacked cards.
- **Manual Date Marking Popover / Drawer (Zero Trackers Required):**
  - Pick **Green** (`On Track`), **Yellow** (`Partial`), **Red** (`Missed`), **Neutral** (`Rest / Neutral`), or any user-created **custom preset** (`calendar_status_presets`).
  - Inline **Manage Status Presets** modal to add, edit, reorder, or archive custom status labels & validated `#RRGGBB` colors (max 20 active; past marks keep snapshots).
  - Add optional notes (`<= 4,000` chars) and **Clear mark** button (returns date to neutral `unlogged` or derived state).
- **Missing ≠ Failure & 5-State Distinction (`status_source`, `ARD-15` Clarification):** Calendars and Daily Inspector explicitly distinguish **Achieved** (`entry` + `complete`), **Mixed / Partial** (`entry` + `partial`, `mixed_achieved` for conflicting `multi_entry` `yes_no` answers e.g. `2/3`), **Not Achieved** (`entry` + `missed`), **Manually Marked** (`manual_mark` indicator/badge), and **Unlogged** (`unlogged` neutral `#1F2631` slate with `"Not Logged"` tooltip text — never rendered as `Not Achieved` / `#F43F5E`), always pairing color with text/ARIA labels.

### 3.5 `/daily/:date` — Daily Inspector & Core Reflection (`ARD-04`)
- Date navigator (`< 2026-12-21 >`), day-context toggles (`is_rest_day`, `is_sick_or_travel_day`, `zero_spend_confirmed`), manual overall date status mark editor + notes (M2), and `Rebuild Summaries` utility access.
- **2-Column Layout:**
  - *Left:* Active standard trackers grouped by scheduled/logged vs. unlogged, inline typed Quick-Add, per-tracker manual mark override, **per-tracker rating + calculation explanation drawer** (`ARD-09`, M2), and (M4+) `v2.0.0` Score Ring + `tracker_score_snapshots` breakdown with visible **`partial` badge** (`OD-06`).
  - *Right:* **Core Daily Reflection** (M4: mood/energy 1–5, wins, friction, missed-target reason tags, next focus, Markdown notes, `Complete Honesty Check`).

### 3.6 `/analytics`, `/vault`, `/telemetry`, `/settings`
- **`/analytics` (M5 Live):** 6 URL-synced tabs (`Overview`, `Trends`, `Breakdown`, `Compare`, `Correlations`, `Progression & XP`), shared `7D`/`30D`/`90D`/`1Y`/`Custom` range & `Include archived` toggle, honest missing-data gaps (`connectNulls={false}`), explicit zero vs unlogged markers, custom Period A vs Period B comparison + tracker deltas, Pearson `r` guarded by `n >= 14` + zero-variance + "Correlation ≠ causation" banner, decoupled level/XP/grace-token progression, 22-item achievements/milestones/streak catalog, and auditable XP ledger. Private trackers strictly excluded.
- **`/vault` (Gated `ARD-07` / `R-06`):** Neutral locked state by default (`Unlock Vault`, zero counts/labels leaked); `document.hidden` privacy blur shield; countdown auto-lock + instant lock (`L`); independent export/wipe; hidden completely when `hide_private_mode = true`.
- **`/telemetry` (Placeholder → Live M8 `v1.1.0`):** Paired Android device health (`Stale >24h` badge), `tracked_apps` classification/limits, manual fallback, `connector_key` mapping.
- **`/settings` (Redesigned in M2 — `ARD-12`; Expanded in M6 Plan):**
  - **Preferences Form (100% Backward-Compatible `GET/PATCH /api/v1/settings`):** Sticky bottom Save/Discard bar (`Unsaved changes`, `Discard Changes`, `Save Changes`), inline validation, and `409 VERSION_CONFLICT` reload recovery across `Profile & Regional`, `Scoring Policy` (incl. `scoring_min_coverage_pct`, `gamification_enabled`, formula version viewer, and collapsible legacy `targets_json` accordion), and `Privacy & Storage Posture` (ordinary Private Trackers vs gated Private Vault `ARD-07` / `R-06`, restraint signal OFF by default per `OD-07`).
  - **Backups & Data Export (M6 Planned — sibling non-form section):** Backup creation, verified list (timestamp, size, SHA-256 prefix, health badge, Verify/Delete), copyable **CLI-only restore** instructions, and JSON/CSV ZIP export buttons with unchecked-by-default private tracker opt-in checkbox & confirmation modal.
  - **Account & Security (M6 Planned — sibling non-form section):** Change Password form, Active Sessions list (`Current` badge, UA/IP, Revoke / Sign out all others), and Danger Zone **Delete Account** modal (password + exact email + `"DELETE MY ACCOUNT"` + honest SQLite erasure & local backups notice).
  - **Upcoming (M6+):** Retains **Android Sync & Devices (M8)** placeholder card once Backups & Export ship in M6.

---

## 4. Design System & Tailwind CSS v4 Tokens

Configured CSS-first in `frontend/src/styles/theme.css` (`@theme`, no `tailwind.config.js`).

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

  /* Interactive Accent */
  --color-accent: #6366f1;
  --color-accent-hover: #818cf8;
  --color-accent-soft: rgba(99, 102, 241, 0.14);

  /* Canonical Calendar Status Tokens (customizable per tracker) */
  --color-status-complete: #10b981;
  --color-status-partial: #f59e0b;
  --color-status-missed: #f43f5e;
  --color-status-neutral: #475569;
  --color-status-unlogged: #1f2631;

  /* Score Band Tokens */
  --color-score-elite: #10b981;
  --color-score-strong: #38bdf8;
  --color-score-steady: #f59e0b;
  --color-score-drift: #f43f5e;
  --color-score-missing: #475569;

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

> **WCAG 2.1 AA:** Body contrast passes `>= 4.5:1` (`#F3F5F8`/`#0B0D10` ≈ `17.5:1`; `#9AA6B8`/`#12161C` ≈ `7.1:1`; `#6E7B8F`/`#0B0D10` ≈ `4.7:1`). All numeric metrics, timers, currency, and scores use `JetBrains Mono` `tabular-nums`. Status colors are **always** paired with text labels/ARIA labels — never color alone.

---

## 5. Core Reusable Components & Accessibility

- **Components:** `ScoreRing`, `HeatmapGrid` (52–53w accessible SVG/grid), `TrackerEntryForm` (renders all 10 typed fields), `StatusBadge` (renders `complete`/`partial`/`missed`/`neutral`/`unlogged` + custom label), `WidgetCard` (`sm`/`md`/`lg` wrapper), `CommandPalette` (`Cmd/Ctrl + K`, active non-vault trackers, workspaces, date jumps), `ChartCard` (Recharts wrapper), `SyncStatusBadge`, `VaultGate` (gated).
- **Breakpoints:** Mobile `< 768px` (bottom nav + `+` FAB, `44×44px` tap targets) · Tablet `768–1279px` (icon rail + 2-col grid) · Desktop `>= 1280px` (`240px` sidebar, `1280px` max content).
- **Shortcuts:** `⌘K`/`Ctrl+K` Command Palette · `[` Toggle Sidebar · `G D` Dashboard · `G C` Calendar · `G T` Tracker Studio · `G A` Analytics · `L` Lock Vault · `Esc` Close modal.
- **States:** Structural dark shimmer skeletons, calm empty states with single primary CTA, inline error banners with `request_id`, read-only offline banner & `Offline (Read-Only)` status pill (M6 — zero offline writes; mutation outbox deferred beyond M6), and full `@media (prefers-reduced-motion: reduce)` support.
