# SPEC.md — SANKALPA Product Requirements Specification

> **Project:** SANKALPA (संकल्प) — Personal Discipline & Performance Intelligence System  
> **Version:** 1.0.0 (M0 Finalized — Approved Baseline)  
> **Last Updated:** 2026-12-21  
> **Related Docs:** [ARCHITECTURE.md](file:///home/anmol-gupta/Projects/SANKALPA/ARCHITECTURE.md) · [DATABASE.md](file:///home/anmol-gupta/Projects/SANKALPA/DATABASE.md) · [SCORING.md](file:///home/anmol-gupta/Projects/SANKALPA/SCORING.md) · [UI_UX.md](file:///home/anmol-gupta/Projects/SANKALPA/UI_UX.md)

---

## 1. Product Overview & Context

### 1.1 Vision & Mission
SANKALPA (संकल्प — *resolve, disciplined intention*) is a local-first, privacy-first personal discipline and performance intelligence application. It consolidates daily execution across study/work, digital screen time, nutrition, fitness, sleep, finance, habits (including strictly private personal tracking), goals, and reflection into a single calm dark workspace—converting everyday behavior into objective, versioned analytics.

### 1.2 Operating Context
| Attribute | Specification |
| :--- | :--- |
| **Primary Platforms** | Ubuntu Linux laptop (Web/PWA workspace + local backend) and Android smartphone (responsive PWA + personal sideloaded Kotlin companion APK for `UsageStatsManager`, `OD-04`) |
| **Development Hardware** | CPU-only Intel i5-1334U, ~14 GiB usable RAM, VS Code, OpenAI Codex, Git/GitHub |
| **Product Evolution** | Single-user personal tool initially; multi-user isolated architecture ready for optional future public deployment |
| **Data Ownership** | Local-first (SQLite on user machine), offline-capable, exportable (JSON/CSV), zero mandatory cloud |
| **Tracking Model** | Hybrid — automatic wherever OS APIs allow (Android app usage), ultra-fast (<10-second) manual entry otherwise |
| **Design Direction** | Premium dark-only Obsidian interface for v1.0 (`OD-09`), Notion-like workspace clarity, subtle gamification (XP, levels, non-punishing streaks, achievements) |

---

## 2. Competitor & Market Research

Research conducted on `2026-12-20` across habit tracking, productivity, screen-time, journaling, DIY workspaces, nutrition, and personal finance tools.

### 2.1 Detailed Product Analysis

| Product | Category | Core Functionality | Key Strengths | Key Weaknesses | Missing Integrations & Gaps |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **Loop Habit Tracker** | Habit Tracking | Android habit checklists, reminders, CSV/SQLite export | 100% free & open-source; zero ads; offline; non-punishing **Habit Strength** decay score | Android-only; no web/desktop app; no built-in sync; habits only | No study sessions, screen time, finance, nutrition, goals, or holistic daily score |
| **TickTick** | Productivity / Tasks & Habits | To-do lists, calendar, Eisenhower matrix, Pomodoro timer, habit tab | Strong unification of tasks + timer + habits; NLP quick-add; cross-platform sync | Habit analytics are shallow; advanced habit customization is paywalled; cloud-first | No automatic screen-time ingestion, nutrition, fitness, finance, or objective scoring engine |
| **Habitica** | Gamified Habits | RPG avatar, XP/HP, gold, gear, party boss battles tied to habits/dailies | High engagement via game loop & social accountability; robust free core | High cognitive overhead; punitive HP loss causes burnout/abandonment after bad weeks | Zero work-quality/accuracy tracking, zero quantitative cross-domain analytics, no screen time |
| **RescueTime** | Automatic Screen Time | Passive background app/website logging, focus sessions, productivity score | Truly automatic; objective time audits; daily productivity rating | Subscription-heavy; cloud privacy concerns; desktop/mobile tracking feels intrusive | Disconnected from study output/accuracy, nutrition, sleep, gym, finance, and reflections |
| **Android Digital Wellbeing** | OS Screen Time | Native Android app timers, focus/bedtime modes, daily usage bars | Zero install; built directly into OS; hard app-timer stops | Shallow analytics; short retention; no CSV/API export; easy to dismiss/bypass limits | No link to daily goals, mood/reflection, study sessions, or multi-domain discipline score |
| **Daylio** | Mood & Micro-Journaling | Tap-based mood + activity tags, charts correlating activities with mood | <10-second check-in friction; strong activity-to-mood correlation visuals | Fundamentally a mood journal, not a structured goal, study, finance, or discipline planner | No quantitative targets, no automated digital discipline, no work accuracy or budgets |
| **Notion** | DIY Workspace | Relational databases, Markdown pages, customizable dashboards | Infinite flexibility; clean dark aesthetics; links journals/projects/tasks | Extreme setup/maintenance friction ("productivity porn"); slow mobile entry; no native sensors | No native Android `UsageStatsManager` sync, no versioned statistical scoring engine, online-dependent |
| **Cronometer** *(benchmark)* | Nutrition Analytics | Micronutrient-accurate food logging, USDA-verified DB, barcode scan | Exceptional data integrity; generous free macro-in-grams & barcode scanning | Clinical/dense UI; steeper learning curve; smaller restaurant/regional catalog | Isolated from sleep, workout recovery, cognitive study output, and discipline score |
| **MyFitnessPal** *(benchmark)* | Nutrition Tracking | Massive crowdsourced food DB, calorie/macro diary | Fast logging for branded/restaurant foods; broad wearable integrations | Aggressive paywalls (grams/barcode); noisy, duplicate crowdsourced entries | No discipline scoring or cross-domain productivity correlation |
| **YNAB** *(benchmark)* | Personal Finance | Proactive zero-based envelope budgeting, debt planners, bank sync | Strong behavioral habit shift; powerful multi-user budget sharing | Expensive subscription; steep learning curve; bank-sync focus not ideal for privacy-first manual/local use | No behavioral tie-in to impulse spending triggers, mood, screen time, or daily discipline |
| **Cashew** *(benchmark)* | Personal Finance | Clean expense/budget tracker, local-first storage, optional personal cloud drive | Privacy-first; modern minimal UI; affordable one-time/pro model | Limited automation; lacks deep forecasting and behavioral analytics | Isolated from overall personal discipline score and daily reflection context |

### 2.2 Market Gaps & Differentiation Opportunities
1. **Fragmentation Tax:** Disciplined users currently juggle 5–7 disconnected apps (Loop + TickTick + Digital Wellbeing + Cronometer/MFP + Cashew + Daylio + Notion) and have no objective cross-domain view.
2. **Volume vs. Quality Confusion:** Existing productivity apps reward raw hours logged or checkboxes ticked—failing to separate **effort/time**, **work accuracy/quality**, and **behavioral consistency**.
3. **Punitive vs. Honest Metrics:** Habitica punishes missed days harshly; Notion templates rely on brittle manual streaks; almost none handle **missing data honestly** without counting unlogged days as failure (`0`).
4. **Privacy Blind Spot:** Personal behavioral tracking (especially sensitive private habits) is poorly served by cloud-first SaaS tools.

### 2.3 SANKALPA Unique Value Proposition (UVP)
> **SANKALPA unifies automatic Android screen-time telemetry with <10-second manual logging across study, health, finance, habits, and goals inside a single local-first, dark workspace—computing an objective, versioned Daily Performance Score (0–100) separately from Work Accuracy and Rolling Consistency, while keeping sensitive personal records encrypted and isolated in a Private Vault.**

---

## 3. Product Modules (`M01`–`M10`)

Every module below maps 1:1 to architectural boundaries in [ARCHITECTURE.md](file:///home/anmol-gupta/Projects/SANKALPA/ARCHITECTURE.md), database entities in [DATABASE.md](file:///home/anmol-gupta/Projects/SANKALPA/DATABASE.md), and routes in [UI_UX.md](file:///home/anmol-gupta/Projects/SANKALPA/UI_UX.md).

---

### M01: Command Centre
- **Route:** `/`
- **Purpose:** Serve as the calm, high-signal daily starting point summarizing today's performance score, essential metrics, goals, and instant quick-log triggers without dashboard clutter.
- **User Stories:**
  - *US-M01-1:* As a user, I open SANKALPA in the morning and see today's active goals, habit status, and key targets within 1 second.
  - *US-M01-2:* As a user, I log a meal, expense, water intake, study session, or habit check-in in <= 3 clicks/keystrokes via Quick Actions or `Cmd/Ctrl + K`.
  - *US-M01-3:* As a user, I see my current Daily Performance Score alongside its data coverage badge (e.g., `6/10 categories logged`) so partial days never look falsely terrible.
- **Functional Requirements:**
  - `FR-M01-1`: Display today's `daily_scores.total_score` (0–100), score band label, coverage indicator (`X/10`), and top-level breakdown spark bar across the 10 categories.
  - `FR-M01-2`: Render Today's Focus Goals (up to 5 pinned `daily` goals from M08) with inline check-off/progress increment.
  - `FR-M01-3`: Provide Quick Action buttons and global Command Palette (`Cmd/Ctrl + K`) routing to quick-log modals for M02, M04, M05, M06, M07, M08, and M10.
  - `FR-M01-4`: Show 4–6 key metric tiles: Study minutes, Distracting screen time (with last-synced timestamp), Calories/Protein vs target, Water vs target, Today's spend vs daily budget, Sleep duration.
  - `FR-M01-5`: Display subtle gamification summary chip (Current Level, XP progress bar, active non-punishing streak).
  - `FR-M01-6`: Strictly exclude Private Vault (`M07`) contents and counts from the dashboard when locked (and by default even when unlocked unless user explicitly navigates to `/habits`).
- **Data Inputs:** Read-only aggregated snapshots from M02–M10; quick-action modal inputs dispatched directly to the owning module's API.
- **Expected Outputs:** Single-view daily summary JSON (`GET /api/v1/command-centre/today`) and responsive dashboard UI.
- **Tracking Method:** Hybrid (read aggregation of automatic M03 + manual M02/M04/M05/M06/M07/M08/M10).
- **Dependencies:** M02–M09 read APIs; M01 renders gracefully with empty-state guidance during M1–M3 before Scoring Engine (M4) arrives.
- **Acceptance Criteria:**
  - Dashboard loads in `< 150ms` API p95 locally with zero N+1 queries.
  - Any quick-log action updates the affected KPI tile immediately without a full page reload.
  - Zero private vault titles, flags, or counts ever appear in Command Centre API responses or DOM.
- **MVP vs Future:**

| MVP (v1.0) | Future (v1.1+) |
| :--- | :--- |
| Fixed uncluttered bento layout, score ring + coverage, 5 daily goals, quick-log palette, subtle XP/streak chip | Customizable/drag-reorder widgets, adaptive morning/evening briefing modes, desktop system tray quick-add |

---

### M02: Study & Work Tracker
- **Route:** `/study`
- **Purpose:** Track deep work, study sessions, DSA problem-solving practice, subject-wise hours, project milestones, work accuracy/quality, and spaced revisions.
- **User Stories:**
  - *US-M02-1:* As a student/engineer, I start a deep-work Pomodoro or freeform timer tagged to a subject or project and log my focus quality (1–5) when done.
  - *US-M02-2:* As a learner preparing for interviews, I log DSA problems attempted, solved independently vs. with hints, difficulty, and time spent to measure real **accuracy**.
  - *US-M02-3:* As a user, I schedule revision dates for completed topics and see overdue revisions highlighted.
- **Functional Requirements:**
  - `FR-M02-1`: Create, start, pause, complete, or manually backfill `study_sessions` with `subject`, `session_type` (`deep_work`, `dsa`, `project`, `revision`, `lecture`, `reading`), `planned_minutes`, `duration_minutes`, `distraction_count`, `quality_rating` (1–5), and optional `notes`.
  - `FR-M02-2`: Support `study_tasks` covering regular tasks, project deliverables, and DSA problems (`difficulty`: `easy`/`medium`/`hard`, `outcome`: `solved_clean`/`solved_with_hint`/`unsolved`, `attempts`, `accuracy_pct`, `next_revision_date`, `revision_count`, `status`).
  - `FR-M02-3`: Link study sessions optionally to a `study_tasks` item or `goals` item.
  - `FR-M02-4`: Compute daily summaries: total focused minutes, deep-work ratio, subject-wise breakdown, DSA clean-solve accuracy rate, revision completion count, and task completion vs planned.
  - `FR-M02-5`: Enforce valid midnight-crossing handling (attribute to session start date by default; see [DATABASE.md](file:///home/anmol-gupta/Projects/SANKALPA/DATABASE.md)).
- **Data Inputs:** Manual timers, quick session entry, DSA task/outcome forms, revision check-offs, optional `study_quality` notes.
- **Expected Outputs:** Session log list, subject/project hours breakdown, Work Accuracy Index inputs, overdue revision queue, calendar/timeline feed.
- **Tracking Method:** Manual with built-in stopwatch/Pomodoro timer assist.
- **Dependencies:** `users`, `user_settings`, optional FK to `goals` (M08); feeds `study_productivity` and `time_management` in M09.
- **Acceptance Criteria:**
  - Timer survives browser tab refreshes via persisted `started_at` timestamp.
  - Logging a DSA task computes `accuracy_pct` automatically from `outcome`/`attempts` (or accepts explicit override) in `[0, 100]`.
  - Session creation rejects negative durations or `duration_minutes > 1440`.
- **MVP vs Future:**

| MVP (v1.0) | Future (v1.1+) |
| :--- | :--- |
| Focus timer, manual session CRUD, subjects, DSA accuracy tracking, basic revision queue (`next_revision_date`), project tasks | Automatic SM-2 spaced repetition intervals, GitHub commit/PR activity import, Linux window-title auto-tracker |

---

### M03: Digital Discipline
- **Route:** `/screen-time`
- **Purpose:** Objectively monitor Android app foreground usage, flag distracting apps (Instagram, Snapchat, YouTube, games, custom list), enforce personal daily limits, and visualize screen-time trends.
- **User Stories:**
  - *US-M03-1:* As an Android user, I want my phone's per-app foreground time synced automatically without manually entering minutes.
  - *US-M03-2:* As a user, I classify apps (e.g., Instagram, Snapchat, YouTube, Gaming) as `distracting`, `neutral`, or `productive` and set daily limits per app and overall.
  - *US-M03-3:* As a user, I want to see which days I exceeded limits and whether late-night usage correlated with poor sleep or lower study output.
- **Functional Requirements:**
  - `FR-M03-1`: Maintain `tracked_apps` registry mapping `package_name` → `display_name`, `app_category` (`social`, `video`, `gaming`, `productivity`, `messaging`, `browser`, `other`), `classification` (`distracting`, `neutral`, `productive`), `daily_limit_minutes`, `is_tracked`.
  - `FR-M03-2`: Ingest idempotent daily per-app foreground usage (`app_usage`) from the Android companion app (`UsageStatsManager.queryEvents()` aggregated locally to midnight boundaries).
  - `FR-M03-3`: Allow manual fallback entry/adjustment on Linux/web before M6 Android companion is built (marked with `source = 'manual'`).
  - `FR-M03-4`: Compute daily total screen time, total distracting minutes, per-app limit overages, launch count, and peak hour/late-night usage flag (when provided by Android event aggregation).
  - `FR-M03-5`: Display 7-day / 30-day app-wise trends, limit-adherence heatmap, and device last-sync health indicator (warning if Android hasn't synced in `> 24h`).
- **Data Inputs:** Automated Android `UsageStatsManager` daily aggregates (`package_name`, `foreground_ms`, `launch_count`, `late_night_ms`), user app classifications & limits, optional manual web entry.
- **Expected Outputs:** Daily/weekly/monthly screen-time breakdowns, limit overage flags, `digital_discipline` score inputs, stale-sync alerts.
- **Tracking Method:** Automatic on Android (M6+ via native Kotlin companion + `UsageStatsManager`), manual fallback supported from M1–M5 or for untracked devices.
- **Dependencies:** `sync_devices`, `sync_batches` (M6–M7); feeds `digital_discipline` in M09.
- **Acceptance Criteria:**
  - Duplicate sync uploads of the same `(user_id, device_id, record_date, package_name)` upsert cleanly without double-counting minutes.
  - Pre-seeded classification templates exist for Instagram (`com.instagram.android`), Snapchat (`com.snapchat.android`), YouTube (`com.google.android.youtube`), and custom Gaming apps.
  - Missing sync data sets `data_status = missing` rather than `0` minutes used.
- **MVP vs Future:**

| MVP (v1.0) | Future (v1.1+) |
| :--- | :--- |
| Native Android `UsageStatsManager` daily sync (M6), app classification & daily limits, 7/30-day trends, manual fallback, stale-sync warning | Desktop Ubuntu browser/window usage collector, optional in-app hard focus blocker/overlay prompts, URL-level YouTube productive vs distraction tagging |

---

### M04: Nutrition Tracker
- **Route:** `/nutrition`
- **Purpose:** Track daily calories, protein (plus optional carbs/fat/fiber), meals, water intake, and adherence to personal nutrition targets with minimal logging friction.
- **User Stories:**
  - *US-M04-1:* As a user, I log a recurring meal (e.g., eggs + oats, dal + rice + paneer) in 2 taps and track daily calories and protein against targets.
  - *US-M04-2:* As a user, I tap quick `+250ml` / `+500ml` hydration buttons throughout the day.
  - *US-M04-3:* As a user, I mark whether a meal was `home_cooked`, `healthy_out`, or `junk` so diet quality is measured alongside raw macros.
- **Functional Requirements:**
  - `FR-M04-1`: CRUD for `meals` (`meal_type`: `breakfast`/`lunch`/`dinner`/`snack`, `name`, `calories_kcal`, `protein_g`, `carbs_g`, `fat_g`, `fiber_g`, `quality_tag`, `consumed_at`, `record_date`).
  - `FR-M04-2`: Save reusable meal templates (`is_template` flag or quick-copy from recent 14 days' meals) for <5-second repeat logging.
  - `FR-M04-3`: CRUD + one-tap increment buttons (`+250ml`, `+500ml`, `+1000ml`) for `hydration_logs`.
  - `FR-M04-4`: Daily progress bars vs configurable targets in `user_settings.targets_json` (calories target & tolerance band, protein grams target, water mL target, junk-meal cap).
  - `FR-M04-5`: Daily rollups: total calories, protein, carbs, fat, fiber, hydration mL, junk-meal count, macro gap indicators.
- **Data Inputs:** Manual meal entry, template copy-log, one-tap water logs, configurable nutrition targets.
- **Expected Outputs:** Daily macro & hydration progress, weekly calorie/protein averages, `nutrition` score inputs.
- **Tracking Method:** Manual (optimized with meal templates and recent-food autocomplete).
- **Dependencies:** `user_settings` targets; feeds `nutrition` in M09.
- **Acceptance Criteria:**
  - Logging a saved meal template or water increment takes `<= 2` interactions.
  - Negative calories/macros/water are rejected at API validation layer.
  - Calorie target tolerance (e.g., `±10%`) supports bulk, cut, and maintenance goals cleanly.
- **MVP vs Future:**

| MVP (v1.0) | Future (v1.1+) |
| :--- | :--- |
| Meals CRUD, recent-meal copy/templates, kcal/protein/carbs/fat/fiber, quality tags, one-tap water tracking, targets | Local OpenFoodFacts/USDA food search DB, barcode scanner on Android, micronutrient tracking, meal-prep planner |

---

### M05: Fitness & Recovery
- **Route:** `/fitness`
- **Purpose:** Track gym/training sessions, physical activity (steps/cardio), body weight trends, sleep duration & quality, and subjective recovery.
- **User Stories:**
  - *US-M05-1:* As a lifter/athlete, I log a workout with type, duration, intensity (RPE 1–10), and structured exercises/sets/reps/weight.
  - *US-M05-2:* As a user, I log my sleep start/wake times and quality rating (1–5) each morning; the app attributes it to my wake-up date.
  - *US-M05-3:* As a user, I track morning body weight and daily steps to observe 7-day rolling averages rather than noisy single-day spikes.
- **Functional Requirements:**
  - `FR-M05-1`: CRUD for `workouts` (`workout_type`: `strength`, `cardio`, `mobility`, `sports`, `walk`, `hiit`, `rest_active`; `duration_minutes`, `intensity_rpe`, `calories_burned_est`, `exercises_json` for sets/reps/weight, `notes`, `record_date`).
  - `FR-M05-2`: CRUD for `sleep_records` (`sleep_start_utc`, `sleep_end_utc`, `duration_minutes` auto-computed, `quality_rating` 1–5, `interruptions_count`, `recovery_score_subjective` 1–5, `wake_date` mapped to `record_date`).
  - `FR-M05-3`: CRUD for `body_metrics` (`record_date`, `weight_kg`, `body_fat_pct`, `steps_count`, `resting_hr`, `energy_level` 1–5, `soreness_level` 1–5).
  - `FR-M05-4`: Support marking scheduled **rest days** explicitly so `fitness_activity` awards `rest_exempt` (neither inflating nor penalizing the score).
  - `FR-M05-5`: Compute 7-day rolling average body weight, weekly active minutes, workout frequency vs weekly target, and sleep consistency (bedtime/wake-time variance).
- **Data Inputs:** Manual workout logs, sleep start/end + quality, morning weight, steps/activity, rest-day toggle.
- **Expected Outputs:** Workout history, progressive-overload summary per exercise, sleep duration & regularity charts, `fitness_activity` and `sleep_recovery` score inputs.
- **Tracking Method:** Manual in v1.0 (future Android Health Connect optional).
- **Dependencies:** `user_settings` targets; feeds `fitness_activity` and `sleep_recovery` in M09.
- **Acceptance Criteria:**
  - `sleep_records` correctly computes duration across midnight (e.g., `23:30` to `07:00` = `450` min) and handles timezone offsets.
  - Rest-day toggle sets `fitness_activity` to `rest_exempt` without marking the day as failed.
  - 7-day rolling weight average displays clearly when `>= 3` weigh-ins exist in the window.
- **MVP vs Future:**

| MVP (v1.0) | Future (v1.1+) |
| :--- | :--- |
| Workouts CRUD + JSON sets/reps/load, sleep start/end/quality/recovery, body weight, steps, rest-day toggle, 7-day rolling charts | Health Connect (Android) passive steps/sleep sync, workout split templates, PR progression analytics |

---

### M06: Finance Tracker
- **Route:** `/finance`
- **Purpose:** Track daily expenses, spending categories, payment methods, monthly budgets, impulse vs planned spending, and financial discipline analytics.
- **User Stories:**
  - *US-M06-1:* As a user, I log a ₹180 lunch paid via UPI in under 5 seconds so I never fall behind on tracking.
  - *US-M06-2:* As a user, I set an overall monthly budget plus per-category caps (e.g., Food, Transport, Shopping, Entertainment) and see remaining allowance.
  - *US-M06-3:* As a user, I flag an expense as `need`, `want`, or `impulse` to separate essential spending from discipline leaks.
- **Functional Requirements:**
  - `FR-M06-1`: CRUD for `expenses` (`amount` as exact `Decimal` > 0, `currency` default `INR` configurable, `category`, `payment_method`: `upi`/`card`/`cash`/`netbanking`/`wallet`/`other`, `necessity_tag`: `need`/`want`/`impulse`, `merchant`, `notes`, `occurred_at`, `record_date`).
  - `FR-M06-2`: CRUD for `budgets` (`month_key` `YYYY-MM`, `category` nullable for overall monthly budget, `limit_amount` `Decimal`, `rollover_enabled`).
  - `FR-M06-3`: Support explicit **"Zero-spend day"** confirmation button so a day with no purchases registers `logged` (instead of ambiguous `missing`).
  - `FR-M06-4`: Compute daily spend, daily safe allowance (`remaining_budget / remaining_days`), month-to-date burn rate vs elapsed month percentage, category pie/bar breakdown, payment-method distribution, and impulse-spend total.
  - `FR-M06-5`: Warn softly when a category reaches `80%` and `100%` of monthly budget.
- **Data Inputs:** Manual expense entry, monthly budget definitions, zero-spend day confirmation.
- **Expected Outputs:** Transaction ledger with search/filter, budget burn gauges, spending analytics, `financial_discipline` score inputs.
- **Tracking Method:** Manual (zero bank credentials stored in v1.0 for strict privacy).
- **Dependencies:** `user_settings` currency & budget settings; feeds `financial_discipline` in M09.
- **Acceptance Criteria:**
  - All monetary math uses `Decimal` (`Numeric(12, 2)`) — zero floating-point drift (e.g., `0.10 + 0.20 == 0.30`).
  - Zero-spend confirmation persists cleanly in `daily_records.zero_spend_confirmed`.
  - Filtering by date range, category, payment method, and necessity tag executes in `< 100ms` locally.
- **MVP vs Future:**

| MVP (v1.0) | Future (v1.1+) |
| :--- | :--- |
| Expenses CRUD, zero-spend toggle, categories, payment methods, `need`/`want`/`impulse` tags, monthly overall & category budgets, CSV export | Recurring expense templates, CSV bank-statement importer, income/savings-rate ledger, multi-currency conversion |

---

### M07: Habit & Private Tracker
- **Route:** `/habits`
- **Purpose:** Manage custom daily/weekly habits (both build habits and quit/avoidance habits) plus a strictly isolated, encrypted **Private Vault** for sensitive personal behavioral tracking (including optional private masturbation/frequency tracking).
- **User Stories:**
  - *US-M07-1:* As a user, I check off my daily habits in one tap and view each habit's non-punishing **Habit Strength** score and streak.
  - *US-M07-2:* As a user, I optionally track sensitive personal behaviors (such as masturbation/relapse frequency or personal urges) privately behind a separate passcode so no one glancing at my screen or reading my raw database file can see them.
  - *US-M07-3:* As a user, I can wipe or export my Private Vault independently of my main workspace.
- **Functional Requirements:**
  - `FR-M07-1`: CRUD + archive for standard `habits` (`name`, `habit_type`: `build`/`avoid`, `frequency_type`: `daily`/`weekdays`/`custom_per_week`, `target_count_per_period`, `target_days_json`, `is_core`, `reminder_time`, `sort_order`).
  - `FR-M07-2`: Daily completion tracking in `habit_logs` (`status`: `completed`/`skipped_exempt`/`missed`/`partial`, `value_numeric`, `notes`).
  - `FR-M07-3`: Compute non-punishing **Habit Strength** (`0–100%` exponential moving average inspired by Loop Habit Tracker) alongside current streak and best streak.
  - `FR-M07-4`: **Private Vault** (`private_vault_entries`):
    - Locked by default on every app launch and auto-locked after configurable inactivity timeout (default `5 min`).
    - Protected by a **dedicated Vault Passcode** (Argon2id-hashed verifier; derived AES-256-GCM key held only in ephemeral server/session memory while unlocked—never persisted to disk).
    - Supports structured private event logging (`entry_type`: `frequency_event`/`urge_resisted`/`note`/`custom_private`, optional `occurred_at`, optional `intensity`/`trigger` tags, encrypted JSON payload). Specifically accommodates **optional private masturbation/frequency tracking** without putting any descriptive label in unencrypted tables, URLs, logs, or UI when locked.
    - Offers a **"Hide Private Mode"** setting that completely hides the Private Vault tab from navigation until re-enabled in `/settings`.
    - Strictly excluded from standard exports, dashboard summaries, notifications, browser tab titles, and search/Command Palette (`Cmd/Ctrl + K`).
    - Independent `DELETE /api/v1/vault/wipe` permanently purges all `private_vault_entries`.
    - Optional opt-in (approved per `OD-07` / `SC-03`: **OFF by default**, explicitly opt-in): expose only a single anonymized daily boolean (`restraint_adherence_met`) in-memory during scoring if the user explicitly enables it in `/settings` (see [SCORING.md](file:///home/anmol-gupta/Projects/SANKALPA/SCORING.md)).
- **Data Inputs:** One-tap habit completions, custom habit definitions, optional encrypted vault entries when unlocked.
- **Expected Outputs:** Habit checklist, 30-day habit matrix, Habit Strength gauges; inside unlocked vault: frequency counter, days-since-event timer, private trigger trend chart.
- **Tracking Method:** Manual.
- **Dependencies:** `vault` service (Argon2id + AES-256-GCM crypto primitives); standard `habits`/`habit_logs` feed `personal_habits` in M09.
- **Acceptance Criteria:**
  - Inspecting raw SQLite rows of `private_vault_entries` reveals only ciphertext, 12-byte random nonce, opaque `entry_type` code (or encrypted type), and timestamps—zero readable descriptions or counts of sensitive behaviors.
  - Calling any `/api/v1/vault/*` data endpoint while locked returns `423 Locked`.
  - Searching in `Cmd/Ctrl + K` or opening `/` (Command Centre) never leaks vault existence, labels, or counts.
  - Archiving a habit preserves all historical `habit_logs`.
- **MVP vs Future:**

| MVP (v1.0) | Future (v1.1+) |
| :--- | :--- |
| Custom `build`/`avoid` habits, daily/weekly schedules, habit matrix, Habit Strength %, full AES-256-GCM Private Vault (passcode, auto-lock, hide toggle, frequency/urge tracker, wipe) | Android biometric prompt wrapping vault key, client-side E2EE vault key (zero-knowledge cloud mode), decoy/cover labels |

---

### M08: Goals & Planning
- **Route:** `/goals`
- **Purpose:** Connect long-term direction to monthly, weekly, and daily executable goals with deadlines, measurable milestones, and progress logs.
- **User Stories:**
  - *US-M08-1:* As a user, I define a long-term goal (e.g., "Solve 300 DSA problems by June"), break it into monthly/weekly milestones, and pick up to 5 daily goals each morning.
  - *US-M08-2:* As a user, I update a goal's numeric progress or mark it complete and immediately see progress propagate up to its parent goal.
  - *US-M08-3:* As a user, I see overdue goals and deadlines clearly so I can reprioritize honestly instead of carrying stale zombie tasks.
- **Functional Requirements:**
  - `FR-M08-1`: CRUD for `goals` (`horizon`: `daily`/`weekly`/`monthly`/`long_term`, `parent_goal_id` self-FK for hierarchy, `domain_tag`, `title`, `description`, `priority`: `p1`/`p2`/`p3`, `metric_type`: `boolean`/`numeric`/`percentage`, `target_value`, `current_value`, `unit`, `start_date`, `due_date`, `status`: `active`/`completed`/`paused`/`missed`/`cancelled`).
  - `FR-M08-2`: Record incremental progress updates in `goal_logs` (`delta_value`, `new_value`, `note`, `record_date`).
  - `FR-M08-3`: Support daily goal pinning (maximum recommended `5` daily goals surfaced on Command Centre M01).
  - `FR-M08-4`: Calculate completion percentage, deadline countdown, overdue warnings, and parent-goal rollup previews.
  - `FR-M08-5`: Support carrying over or consciously deferring incomplete daily/weekly goals with optional reason (links to M10 reflections).
- **Data Inputs:** Manual goal creation, hierarchy linking, progress increments, completion toggles.
- **Expected Outputs:** Daily/weekly/monthly/long-term views, deadline tracker, completion rates, `goal_completion` score inputs.
- **Tracking Method:** Manual (optional display link to `study_tasks` in M02 without double-counting in M09).
- **Dependencies:** Self-referencing hierarchy; feeds `goal_completion` in M09; read by M01.
- **Acceptance Criteria:**
  - Circular `parent_goal_id` references are rejected.
  - Daily goals cap warnings appear gently if > 5 active daily goals are pinned.
  - Completing a goal logs an immutable timestamp and `goal_logs` entry.
- **MVP vs Future:**

| MVP (v1.0) | Future (v1.1+) |
| :--- | :--- |
| 4-horizon goals (`daily`/`weekly`/`monthly`/`long_term`), parent-child hierarchy, numeric/boolean progress, `goal_logs`, deadlines, overdue flags | Gantt/timeline roadmap view, automatic progress rules from M02/M05 metrics (guarded against double-counting), goal review templates |

---

### M09: Performance Intelligence
- **Routes:** `/daily` (and `/daily/:date`), `/analytics`
- **Purpose:** Transform raw behavioral logs from M02–M08 into an objective **Daily Performance Score (0–100)**, **10 category scores (0–10)**, separate **Work Accuracy** and **Consistency** indices, rolling trends, behavioural correlations, and period comparisons.
- **User Stories:**
  - *US-M09-1:* As a user, I inspect any day's score breakdown to see *exactly* which inputs produced each of the 10 category scores and which formula version was used.
  - *US-M09-2:* As a user, I compare this week vs. last week and this month vs. last month across every category without manually exporting spreadsheets.
  - *US-M09-3:* As a user, I discover honest correlations (e.g., Pearson `r` between sleep duration and next-day study quality, or distracting screen time and score).
- **Functional Requirements:**
  - `FR-M09-1`: Execute versioned Scoring Engine (`v1.0.0`, defined in [SCORING.md](file:///home/anmol-gupta/Projects/SANKALPA/SCORING.md)) persisting immutable snapshots in `daily_scores` and `category_scores` (`formula_version`, `target_snapshot_json`, `inputs_snapshot_json`, `data_status`, `is_current`). All personal targets must be loaded as editable configurable starting values from `user_settings.targets_json`—never hardcoded (`OD-08`).
  - `FR-M09-2`: Strictly separate three top-level metrics: **Daily Performance Score (0–100)**, **Work Accuracy Index (0–100%)**, and **Consistency Index (0–100%)**.
  - `FR-M09-3`: Render `/daily/:date` showing 10 category score bars (0–10), input provenance tooltips, missing/rest badges, coverage %, and daily reflection panel (M10).
  - `FR-M09-4`: Render `/analytics` with 7/30/90-day line/area trends, 10-axis radar chart (current period vs previous period), weekly/monthly averages, consistency heatmap, and pairwise correlation matrix / scatter plots (using Pearson `r` with minimum sample guard `n >= 14` and explicit "correlation != causation" label).
  - `FR-M09-5`: Calculate subtle gamification rewards (`gamification_events`: XP, levels, non-punishing streaks, objective achievements) decoupled from the raw 0–100 score.
  - `FR-M09-6`: Expose scoring formula version comparison without silently rewriting historical scores when user targets or formulas change.
- **Data Inputs:** Daily read summaries from M02–M08 + `scoring_formula_versions` + `user_settings.targets_json`.
- **Expected Outputs:** Daily/category score records, rolling averages, period comparisons, correlation coefficients, XP/level/achievement events.
- **Tracking Method:** Automatic computation triggered on relevant log updates or explicit "Recalculate Day" action.
- **Dependencies:** M02–M08 data services; strictly specified by [SCORING.md](file:///home/anmol-gupta/Projects/SANKALPA/SCORING.md).
- **Acceptance Criteria:**
  - Changing a target in `/settings` applies forward-only; previously finalized days retain their original `target_snapshot_json` and score (formula versioning preserved per `OD-08`).
  - Missing data uses `normalize_active` (`OD-05`, `>= 5/10` active categories for valid day) and never silently computes as `0/10`; `partial` categories are included immediately with a visible `partial` badge (`OD-06`).
  - Correlations display `Insufficient data (n < 14)` instead of noisy coefficients on small samples.
- **MVP vs Future:**

| MVP (v1.0) | Future (v1.1+) |
| :--- | :--- |
| Formula `v1.0.0` engine, 10 category snapshots, Coverage badge, Work Accuracy & Consistency indices, 7/30/90-day trends, period comparison, Pearson `r` correlations (`n >= 14`), XP/levels/streaks/achievements | Lagged correlations (e.g., sleep t-1 → focus t), anomaly detection, PDF quarterly report generator, opt-in formula A/B backtest view |

---

### M10: Review & Reflection
- **Routes:** Embedded on `/daily/:date` (daily journal & missed-target explanations) and `/analytics` (weekly/monthly reviews tab)
- **Purpose:** Pair cold quantitative metrics with structured qualitative self-awareness: daily journaling, missed-target root-cause explanations, weekly/monthly reviews, and personal observations.
- **User Stories:**
  - *US-M10-1:* As a user, I spend 2 minutes at night writing wins, friction points, and selecting a reason tag for any missed target (e.g., `low_sleep`, `poor_planning`, `distraction`, `unplanned_event`, `burnout`, `over_scoped`).
  - *US-M10-2:* As a user, I complete a guided weekly review summarizing score trend, best/worst category, top obstacle, and next week's single focus adjustment.
- **Functional Requirements:**
  - `FR-M10-1`: CRUD for `reflections` (`period_type`: `daily`/`weekly`/`monthly`, `period_key` e.g. `2026-12-20` / `2026-W51` / `2026-12`, `mood_rating` 1–5, `energy_rating` 1–5, `wins_text`, `friction_text`, `missed_targets_json` with structured category + reason code + note, `next_focus_text`, `freeform_markdown`, `honesty_check_completed`).
  - `FR-M10-2`: Surface auto-populated context prompts on weekly/monthly reviews (average score, best/lowest category, top missed-target reason codes from the period).
  - `FR-M10-3`: Full-text local search across non-private reflections (excluding `M07` vault entries completely).
  - `FR-M10-4`: Keep `reflections.honesty_check_completed` available as an input signal for Category 10 (`self_discipline_consistency`) in [SCORING.md](file:///home/anmol-gupta/Projects/SANKALPA/SCORING.md).
- **Data Inputs:** Manual structured prompts, Markdown notes, missed-target reason tags, mood/energy ratings.
- **Expected Outputs:** Saved reflections, missed-target frequency analytics, chronological review archive.
- **Tracking Method:** Manual (auto-assisted with quantitative summaries from M09).
- **Dependencies:** M09 daily/period summaries (optional read); feeds `honesty_check_completed` signal to Category 10.
- **Acceptance Criteria:**
  - Only one reflection per `(user_id, period_type, period_key)` (idempotent upsert prevents duplicates).
  - Weekly/monthly reviews auto-pull accurate aggregated stats for the exact date range.
  - Missed-target reason distribution aggregates cleanly across a 30-day window.
- **MVP vs Future:**

| MVP (v1.0) | Future (v1.1+) |
| :--- | :--- |
| Daily/weekly/monthly reflections, missed-target reason tagging, Markdown editor, mood/energy ratings, period summary prompts, local search | Custom reflection prompt templates, tag clouds, encrypted reflection entries inside Private Vault |

---

## 4. Non-Functional Requirements (NFRs)

| Category | Requirement | Target / Verification |
| :--- | :--- | :--- |
| **Performance** | Local API response time (FastAPI + SQLite on i5-1334U) | p95 `< 150ms` for CRUD & dashboard read; `< 400ms` for 90-day analytics |
| **Entry Speed** | Friction for common daily logs (water, habit, expense, template meal) | `<= 3` interactions / `< 10 seconds` |
| **Resource Budget** | Runtime footprint leaving headroom for VS Code + Android Studio | Backend + DB + production frontend `<= 500 MiB` RAM, idle CPU `< 2%` |
| **Reliability & Offline** | App shell & core reads/writes work without internet | PWA caches shell; IndexedDB + Android Room outbox queue mutations offline |
| **Data Integrity** | Exact math for finance & scores; referential integrity | `Decimal`/`Numeric`, `PRAGMA foreign_keys = ON`, `WAL`, `Connection.backup()` |
| **Security & Privacy** | Credential safety, private tracker isolation, tenant readiness | Argon2id, AES-256-GCM (unique 12B nonce + AAD), `user_id` scoping on all queries |
| **Portability** | Zero vendor lock-in | One-click JSON/CSV export; documented SQLite → PostgreSQL migration path |
| **Accessibility** | Keyboard navigation, contrast, screen readers | WCAG 2.1 AA contrast (`>= 4.5:1` body text), full keyboard support, `prefers-reduced-motion` |
| **Maintainability** | Clear modular monolith boundaries & testability | `ruff`, `mypy --strict`, `tsc --noEmit`, `pytest` golden scoring tests |

---

## 5. Explicit Out-of-Scope Items (v1.0)

To protect delivery velocity on a solo-developer hardware budget, the following are **explicitly out of scope** for v1.0:
- Direct bank-account/UPI API scraping or storing banking credentials.
- Social feeds, public profiles, leaderboards, or competitive multiplayer RPG mechanics.
- Cloud-hosted AI coaching chatbots or LLM API integrations.
- Native iOS application (iOS users can access the responsive PWA in future cloud deployments, without OS screen-time ingestion).
- Third-party SaaS telemetry or analytics trackers inside the application.
- Light theme UI toggle (deferred post-v1 per `OD-09`; CSS tokens stay ready).
- Google Play Store distribution (personal sideloaded Android APK for v1.0 per `OD-04`).
