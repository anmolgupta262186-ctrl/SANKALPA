# SPEC.md — SANKALPA Product Requirements Specification

> **Project:** SANKALPA (संकल्प) — Personal Discipline & Performance Intelligence Platform  
> **Version:** 2.0.0 (**ARD Approved `ARD-01`–`ARD-15`, 2026-12-21**)  
> **Supersedes:** M0 fixed 10-module baseline (`v1.0.0` scoring preserved historically)  
> **Last Updated:** 2026-12-21  
> **Related Docs:** [PRODUCT_ARCHITECTURE_REVISION.md](file:///home/anmol-gupta/Projects/SANKALPA/PRODUCT_ARCHITECTURE_REVISION.md) · [ARCHITECTURE.md](file:///home/anmol-gupta/Projects/SANKALPA/ARCHITECTURE.md) · [DATABASE.md](file:///home/anmol-gupta/Projects/SANKALPA/DATABASE.md) · [SCORING.md](file:///home/anmol-gupta/Projects/SANKALPA/SCORING.md) · [UI_UX.md](file:///home/anmol-gupta/Projects/SANKALPA/UI_UX.md)

---

## 1. Product Overview & Context

### 1.1 Vision & Mission
SANKALPA (संकल्प — *resolve, disciplined intention*) is a local-first, privacy-first, **user-configurable** personal discipline and performance intelligence platform. Instead of forcing every user into fixed categories, users decide **what** they track (Custom Tracker Builder + optional Starter Templates), **how** they organize it (Workspaces → Categories → optional 1-level Subcategories + customizable Dashboard Widgets), **how** it reads over time (GitHub-style Yearly Heatmap, Month, Week, and Daily Inspector with customizable status labels/colors), and **whether and how** it feeds an objective, versioned Daily Performance Score (`v2.0.0`).

### 1.2 Operating Context
| Attribute | Specification |
| :--- | :--- |
| **Primary Platforms** | Ubuntu Linux laptop (Web/PWA workspace + local backend) and Android smartphone (responsive PWA + personal sideloaded Kotlin companion APK for `UsageStatsManager`, `OD-04`) |
| **Development Hardware** | CPU-only Intel i5-1334U, ~14 GiB usable RAM, VS Code, Antigravity / Codex, Git/GitHub |
| **Product Evolution** | Single-user personal tool initially; multi-user isolated architecture ready for optional future public deployment |
| **Data Ownership** | Local-first (SQLite 3 WAL on user machine), offline-capable, exportable (JSON/CSV), zero mandatory cloud |
| **Tracking Model** | Hybrid — automatic wherever OS APIs allow (Android app usage via `connector_key`), ultra-fast (<10-second) typed manual entry otherwise |
| **Design Direction** | Dark-only Obsidian Minimal interface for v1.0 (`OD-09`), Notion-like workspace clarity, subtle decoupled gamification |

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
1. **Fragmentation Tax:** Disciplined users juggle 5–7 disconnected apps (Loop + TickTick + Digital Wellbeing + Cronometer/MFP + Cashew + Daylio + Notion) with no objective cross-domain view.
2. **Rigid vs. Brittle Tools:** Fixed trackers force everyone into the same mold; Notion-style DIY workspaces lack native validation, fast heatmaps, Android telemetry, and versioned scoring.
3. **Punitive vs. Honest Metrics:** Almost no tool handles **missing data honestly** without turning unlogged days into fake red `0` failures.
4. **Privacy Blind Spot:** Sensitive personal behavioral tracking is poorly served by cloud-first SaaS tools.

### 2.3 SANKALPA Unique Value Proposition (UVP)
> **SANKALPA combines Notion-like tracker configurability with structured typed validation, GitHub-style activity heatmaps, optional automatic Android screen-time telemetry, and a declarative, versioned Performance Score (`v2.0.0`) inside a single local-first Obsidian workspace—where tracking, calendar status, and scoring remain independent, missing data never equals failure, and sensitive personal records stay encrypted and isolated in a gated Private Vault.**

---

## 3. Core Platform Capabilities (`P01`–`P10`)

Each capability maps directly to [ARCHITECTURE.md](file:///home/anmol-gupta/Projects/SANKALPA/ARCHITECTURE.md), [DATABASE.md](file:///home/anmol-gupta/Projects/SANKALPA/DATABASE.md), and [UI_UX.md](file:///home/anmol-gupta/Projects/SANKALPA/UI_UX.md).

### P01: Customizable Home Dashboard (`/` — `ARD-06`)
- **Purpose:** Serve as a calm, user-curated daily landing page summarizing active widgets without clutter.
- **Requirements:**
  - `FR-P01-1`: Persist user-defined bento widgets in `dashboard_widgets` with **add, remove, pin, reorder**, and responsive size presets (`sm`, `md`, `lg`).
  - `FR-P01-2`: Approved widget registry: `score_ring`, `calendar_heatmap`, `tracker_kpi`, `tracker_quick_log`, `workspace_summary`, `streak_xp`, `daily_notes`.
  - `FR-P01-3`: Fresh installs seed 3 calm starter widgets (`score_ring`, `calendar_heatmap`, `streak_xp`) without forcing domain trackers.
  - `FR-P01-4`: Strictly exclude Private Vault (`P09`) contents, counts, or existence from dashboard widgets and responses.

### P02: User-Created Workspaces, Categories & 1-Level Subcategories (`/w/:slug` — `ARD-03`)
- **Purpose:** Let users create their own modular organization cleanly separated from Core System modules.
- **Requirements:**
  - `FR-P02-1`: Full CRUD + reorder + soft-archive/restore for `workspaces` (URL slug `/w/:slug`, icon, color token).
  - `FR-P02-2`: Enforce reserved core-slug guard (`calendar`, `daily`, `analytics`, `trackers`, `settings`, `vault`, `telemetry`, `login`, `setup`, `w`, `api`, `health`, `new`) so user workspaces never shadow Core System routes.
  - `FR-P02-3`: Support `tracker_categories` inside each workspace with **optional 1-level subcategories** (`parent_category_id`; depth `> 1` and cycles strictly rejected).
  - `FR-P02-4`: Verify `user_id` ownership across every cross-table FK (`workspace_id`, `category_id`, `parent_category_id`).
  - `FR-P02-5` *(ARD-12)*: Expose **`+ Create Workspace`** and **`+ Add Tracker`** as two distinct, top-level discoverable actions in the app shell and Tracker Studio.
  - `FR-P02-6` *(ARD-14 / `Q5`)*: Support safe category deletion (`DELETE /api/v1/categories/{id}` sets `trackers.category_id` and child `parent_category_id` to `NULL` without destroying records) and guarded workspace deletion (`DELETE /api/v1/workspaces/{id}` returns `409 WORKSPACE_NOT_EMPTY` while any tracker remains assigned — **no force deletion**; cleans workspace-bound dashboard widgets when empty).

### P03: Custom Tracker Builder, 10 Typed Fields, Multi-Entry Aggregation & Private Trackers (`/trackers`, `/trackers/:id` — `ARD-01`, `ARD-02`, `ARD-09`, `ARD-11`, `ARD-14`, `ARD-15`)
- **Purpose:** Enable users to define, evolve, archive, rate, isolate, and log arbitrary trackers with strict runtime validation.
- **Requirements:**
  - `FR-P03-1`: Guided **Add Tracker** creation experience covering custom name, description, whitelisted icon/color token, workspace/category/subcategory placement, `visibility` (`'standard'` | `'private'`), `entry_mode` (`single_daily` | `multi_entry`), `schedule_json`, `status_config_json`, `show_in_calendar`, optional `rating_enabled` (`false` default), optional `scoring_enabled` (`false` default), and optional `connector_key` (for M6+ Android telemetry).
  - `FR-P03-2`: Support all **10 approved core field types (`ARD-02`)**: `boolean`, `number`, `duration`, `rating`, `checklist`, `text`, `select`, `multi_select`, `currency`, `time_of_day`.
  - `FR-P03-3`: Validate every `tracker_entries.values_json` payload at runtime against active `tracker_fields` definitions via strict Pydantic v2 logic (`Decimal` for `number`/`currency`, max `20` active fields/tracker, `50` checklist items, `30` select options, `4,000` chars text, `32 KiB` total JSON, zero user regex or `eval()`).
  - `FR-P03-4`: **Non-destructive evolution:** `field_key` is immutable once an entry exists; archiving a tracker or field (`is_archived = true`) hides it forward-only while keeping all historical entries, calendar summaries, and score snapshots intact and readable. Restoring re-enables archived trackers cleanly.
  - `FR-P03-5`: Support idempotent `client_entry_id` and `source` (`manual` | `timer` | `telemetry` | `import`) for offline PWA outbox and Android sync readiness without schema redesign.
  - `FR-P03-6` *(ARD-09)*: Support **independent per-tracker rating** (`rating_enabled`, `rating_config_json`) including declarative **`range_tiers`** brackets (e.g., Screen Time `0–60=10`, `61–120=8`, `121–180=6`, `181–240=3`, `>240=0`), configurable `scale_min`/`scale_max`, overlap/gap validation, missing-data neutrality (`NULL`, never `0`), and `rating_explanation_json` calculation explanations — completely decoupled from overall Daily Performance Score.
  - `FR-P03-7` *(ARD-11 / `Q7`)*: Support **ordinary private user-created trackers** (`visibility = 'private'`, e.g., neutral personal habit tracking) using **session authentication, `hide_private_mode`, and strict backend authorization** (excluded from default `GET /trackers`, Overall Calendar, Dashboard widgets [`422` rejected], `Cmd/Ctrl + K`, Analytics, and Default Exports; dedicated separate calendar; `scoring_enabled = false` until explicit confirmation; log/error redaction). **Explicitly NOT encryption and NOT a separate security boundary** — distinct from the gated AES-256-GCM Private Vault (`P09` / `ARD-07`).
  - `FR-P03-8` *(ARD-14)*: **Archive is the default reversible lifecycle operation.** Provide explicit confirmed permanent tracker deletion (`DELETE /api/v1/trackers/{id}`) with UI warning (entry count + recommending Archive first): cascades child fields, entries, daily summaries, and per-tracker marks; removes dashboard widgets targeting the tracker; preserves immutable `tracker_score_snapshots` (`ON DELETE SET NULL` + `tracker_name_snapshot`).
  - `FR-P03-9` *(ARD-14 / `Q4`)*: Users must **not** be restricted to predefined categories, workspaces, or tracker types. Allow standalone custom trackers (`trackers.workspace_id = NULL`) and inline workspace/category creation inside the Add Tracker flow; Starter Templates remain 100% optional and editable.
  - `FR-P03-10` *(Approved `ARD-15`, `Q10`–`Q12`, 2026-12-21)*: **Reusable Multi-Entry Tracking & Aggregation Engine** — Keep Expense (`starter.financial_discipline`) and Nutrition (`starter.nutrition`) strictly as configurable tracker templates rather than hardcoded modules. Support creating/editing/deleting multiple timestamped entries per day on `multi_entry` trackers (manual numeric input with zero external database dependency), configurable `SUM`, `AVERAGE`, `MIN`, `MAX`, and `COUNT` (plus `latest`) using **exact `Decimal` arithmetic** (zero floating-point arithmetic for currency or numeric aggregation), strict unit & aggregation-mode compatibility validation (`422 INCOMPATIBLE_AGGREGATION_MODE`), dynamic category/group-wise aggregation (`group_by_field_key` preserving `uncategorized`; single-valued disjoint partitions vs `multi_select` non-disjoint partitions with `is_disjoint_partition=false`, `share_pct=null`, and explicit `overlap_notice` warning not to sum overlapping totals [`Q11`]), and deterministic `daily`/`weekly` (`week_start_day`)/`monthly`/`custom` (`<= 400` days) date-range summaries grouped strictly by persisted `record_date`. Empty periods return `has_entries=false`, `entry_count=0`, `count=0`, `sum/avg/min/max=null`, while an explicit `0` entry remains valid (`Q12`). Enforces `user_id` ownership and `ARD-11` private-tracker authorization; stays completely separate from global scoring (`ARD-05`) and per-tracker ratings (`ARD-09`); preserves `occurred_at_utc`/`created_at_utc` on edits; recomputes both old and new dates on cross-date edits and resets on final-entry delete; enforces forward-only config evolution (never silently reinterpreting historical entries; `409 ENTRY_MODE_CONFLICT` on `multi_entry → single_daily` when multi-entry days exist [`Q10`]). Preserves the `25`-table canonical schema and `11` M2 tables (`0` new tables).
  - `FR-P03-11` *(Approved `ARD-15` Clarification, 2026-12-21)*: **Universal Tracking Modes (`manual_input` & `yes_no`)** — Every user-created tracker (including all starter templates; zero domain-specific assumptions or hardcoded thresholds) supports one of two domain-agnostic modes orthogonal to `entry_mode`: **`manual_input`** (typed fields across all 10 `ARD-02` types, multi-entry support, compatible aggregations, optional non-forcing reference target) or **`yes_no`** supporting both **`simple_binary`** (nullable `target_config_json`, no numeric target required, e.g., *"Did I work out today?"*) and **`threshold_condition`** (declarative condition with 6 operators — `<`, `<=`, `>`, `>=`, `=`, `!=` — exact `Decimal` target value, unit, and optional prompt label; zero `eval()`). Entry payloads enforce the **single-authoritative-outcome XOR rule** (`simple_binary`: `achieved` only, rejecting `observed_value` w/ `422 OBSERVED_VALUE_UNSUPPORTED`; `threshold_condition`: either `achieved` alone or `observed_value` alone, rejecting both w/ `422 AMBIGUOUS_TARGET_INPUT`). Stores `observed_value` & `evaluation_source` in `values_json`, keeps `primary_boolean_value` as the canonical evaluated outcome, and freezes **only** target config & evaluation metadata in `target_snapshot_json` (editing `observed_value` re-evaluates strictly against the frozen snapshot). `multi_entry` `yes_no` preserves every timestamped entry and resolves conflicting answers deterministically with default `partial` (`mixed_achieved`, `A/N`). Locks `tracking_mode` once entries exist (`409 TRACKING_MODE_LOCKED`). Enforces `ARD-09` rating compatibility (`binary` only on `yes_no`, `422 INCOMPATIBLE_RATING_RULE`) and `ARD-11` log/error redaction of `target_config_json`/`target_snapshot_json`/`condition_label` (`0` new tables, `0` additional columns).

### P04: Optional Starter Templates & User Templates (`/trackers?tab=templates` — `ARD-04`)
- **Purpose:** Offer rapid setup for common workflows without forcing any mandatory domain module.
- **Requirements:**
  - `FR-P04-1`: **Blank-or-Template Onboarding:** After initial setup, users choose between starting with a **blank workspace** or cherry-picking from the 10 optional **Starter Templates** (`system_starter`).
  - `FR-P04-2`: Ship all 10 classic SANKALPA domains as editable 1-click Starter Templates: `starter.study_productivity`, `starter.digital_discipline`, `starter.nutrition`, `starter.fitness_activity`, `starter.sleep_recovery`, `starter.personal_habits`, `starter.financial_discipline`, `starter.goal_completion` *(Goals begin here per `ARD-04`)*, `starter.time_management`, `starter.self_discipline_reflection`.
  - `FR-P04-3`: Support **"Save as Template"** copying a tracker's fields, schedule, status colors, and default scoring/rating config into `tracker_templates` (`scope = 'user_custom'`) with **zero** personal entry data.

### P05: Calendar & Activity Intelligence (`/calendar`, `/daily/:date` — `ARD-10`, `Q6`)
- **Purpose:** Turn tracked history and manual daily status marks into fast, calm, honest visual summaries powered by materialized `tracker_daily_summaries`, `calendar_status_presets`, and `calendar_day_marks`.
- **Requirements:**
  - `FR-P05-1`: Four first-class views: **Yearly GitHub-style Heatmap (52–53 weeks, M3)**, **Monthly Calendar (M2)**, **Weekly Matrix (trackers × 7 days, M3)**, and **Daily Inspector (`/daily/:date`, M2)**.
  - `FR-P05-2`: Support **both** individual per-tracker calendars (`/trackers/:id?tab=calendar`, including separate calendars for `visibility = 'private'` trackers) and an **Overall Activity Calendar** (`/calendar`, excluding private trackers).
  - `FR-P05-3`: User-customizable status labels and colors via `status_config_json` (per-tracker) and `calendar_status_presets` (lazy-seeded `green`, `yellow`, `red`, `neutral`; max 20 active per user), mapped onto canonical `status_kind` buckets (`complete`, `partial`, `missed`, `neutral`, `unlogged`). Historical calendar cells retain label/color snapshots (`status_label_snapshot`, `ARD-14`) even after status config changes. Via `tracker_daily_summaries.status_source` *(`ARD-15` Clarification)*, calendars explicitly distinguish **achieved** (`entry`+`complete`), **not achieved** (`entry`+`missed`), **manually marked** (`manual_mark`), and **unlogged** (`unlogged`). Unlogged days never default to `missed`/red failures.
  - `FR-P05-4`: **Manual Date Marking without unrelated trackers (`ARD-10`):** Users can manually mark any date on the Overall Calendar (`calendar_day_marks`, `scope_type = 'overall'`, `tracker_id = NULL`) or on a specific tracker's calendar (`scope_type = 'tracker'`) with Green, Yellow, Red, or custom status presets/colors and optional notes (`<= 4,000` chars), edit or clear marks anytime, and preserve label/color snapshots on historical dates.
  - `FR-P05-5`: `tracker_daily_summaries` updates transactionally on every entry/mark/day-flag mutation and is **deterministically rebuildable** from canonical records (`POST /api/v1/calendar/rebuild`).
  - `FR-P05-6`: Surface day-level context toggles (`is_rest_day`, `is_sick_or_travel_day`, `zero_spend_confirmed`) anchored on `daily_records`.

### P06: Configurable Scoring Engine `v2.0.0` (`ARD-05` — 8 Mandatory Conditions, `ARD-09`)
- **Purpose:** Provide transparent, opt-in, objective scoring while strictly separating tracking, calendar status, per-tracker ratings, and overall performance evaluation.
- **Requirements:** All 8 `ARD-05` conditions enforced in [SCORING.md](file:///home/anmol-gupta/Projects/SANKALPA/SCORING.md):
  1. Activity tracking, calendar status, per-tracker rating, and overall performance scoring remain independent concepts.
  2. Missing data never automatically means failure.
  3. Coverage threshold (`user_settings.scoring_min_coverage_pct`, default `50.00%`) is user-configurable.
  4. Historical score snapshots (`daily_scores`, `tracker_score_snapshots`) and formula versions remain immutable.
  5. Tracker participation in scoring is optional (`scoring_enabled = false` by default).
  6. Double counting is prevented (1 contribution/tracker, unique `field_key` in `composite_weighted` summing to `100%`, overlap warning on duplicate `template_key`/`connector_key`, zero cross-tracker score references).
  7. Declarative rules only (**8 whitelisted rules** incl. approved `range_tiers`: `binary`, `threshold_linear`, `cap_decay`, `target_band`, `scale_linear`, `checklist_ratio`, `range_tiers`, `composite_weighted`) — never execute user code or `eval()`.
  8. Scoring `v1.0.0` remains historically preserved in `scoring_formula_versions`.

### P07: Core Daily & Period Reflection (`/daily/:date`, `/analytics` — `ARD-04`)
- **Purpose:** Keep qualitative self-awareness as a lightweight Core System capability paired with quantitative records.
- **Requirements:**
  - `FR-P07-1`: Upsert one reflection per `(user_id, period_type, period_key)` (`daily` | `weekly` | `monthly`) storing mood/energy (1–5), wins, friction, structured missed-target reasons, next focus, Markdown notes, and `honesty_check_completed`.
  - `FR-P07-2`: Exclude Private Vault contents completely from reflections and reflection search.

### P08: Performance Analytics & Subtle Gamification (`/analytics`, M5 Live)
- **Purpose:** Reveal cross-tracker trends, comparisons, correlations, and non-punishing momentum rewards.
- **Requirements:**
  - `FR-P08-1`: Configurable daily/weekly/monthly/yearly trends, period comparisons (presets & custom), and workspace/category/tracker breakdowns from `tracker_daily_summaries` and immutable `daily_scores` with honest missing-day gaps and explicit zero vs unlogged distinctions (exact `Decimal`, zero mutations).
  - `FR-P08-2`: Pairwise **Pearson `r`** correlation explorer guarded by `n >= 14`, zero-variance detection, compatible numeric series only, and "Correlation ≠ causation" label.
  - `FR-P08-3`: Idempotent append-only `gamification_events` (daily XP, levels, non-punishing streaks with 1/7d grace token, milestones, achievements) completely decoupled from `total_score`, pauseable via `user_settings.gamification_enabled`, and strictly excluding private trackers.

### P09: Strictly Isolated Private Vault (`/vault` — Gated per `ARD-07` / `R-06`)
- **Purpose:** Store ultra-sensitive personal behavioral records behind dedicated application-layer encryption, zero cross-module leakage, and explicit storage validation. **Distinct from ordinary private user-created trackers (`P03` / `FR-P03-7`, `ARD-11` / `Q7`)**, which use session authentication, `hide_private_mode`, and strict backend authorization in standard SQLite tables (**NOT encryption and NOT a separate security boundary**).
- **Requirements:**
  - `FR-P09-1`: **Gated on encrypted-storage evaluation (`gocryptfs` or equivalent)** per `ARD-07` / `R-06` before implementation.
  - `FR-P09-2`: Zero FKs to workspaces, trackers, entries, summaries, widgets, scores, or reflections — only `users.id`.
  - `FR-P09-3`: Application-layer AES-256-GCM (fresh 12-byte nonce + AAD `user_id + entry_id`), dedicated Argon2id passcode, auto-lock TTL, `Hide Private Mode`, `423 Locked` when locked, independent export/wipe, never indexed by `Cmd/Ctrl + K`.
  - `FR-P09-4`: Optional anonymized restraint boolean in scoring remains **OFF by default** and strictly opt-in (`OD-07`).

### P10: Android Telemetry & Offline-First Synchronization (`/telemetry`, M6–M7)
- **Purpose:** Feed automatic Android `UsageStatsManager` screen-time data and offline PWA/Android mutations into trackers without redesigning the data model.
- **Requirements:**
  - `FR-P10-1`: Native Kotlin companion APK (`minSdk = 29`, personal sideloaded APK per `OD-04`) syncing over **Tailscale HTTPS** (`OD-03`) using `queryEvents()` (`ACTIVITY_RESUMED`/`ACTIVITY_PAUSED`) clipped to local midnight boundaries.
  - `FR-P10-2`: `sync_devices`, `sync_batches` (`payload_type`: `'app_usage'` | `'tracker_entries'`), `tracked_apps`, `app_usage` integrate with opted-in trackers via `trackers.connector_key` (e.g., `'android_app_usage'`).
  - `FR-P10-3`: Manual fallback logging, stale-sync warning (`> 24h`), revocable hashed device tokens, and PWA IndexedDB outbox replaying idempotent `client_entry_id` payloads.

### P11: Settings Experience & Backward Compatibility (`/settings` — `ARD-12`)
- **Purpose:** Provide an unmistakable, safe, persistent settings UI reflecting the revised configurable platform while preserving backward compatibility with M1's `GET/PATCH /api/v1/settings` contract.
- **Requirements:**
  - `FR-P11-1`: Persistent sticky bottom action bar when changes exist showing **`Unsaved changes`**, **`Save Changes`**, and **`Discard Changes`**.
  - `FR-P11-2`: Client-side inline validation matching backend constraints (`hard_cap > limit`, `HH:MM`, `Decimal` spend, `sleep_min_full_minutes`/`sleep_max_full_minutes`, ISO currency, IANA timezone), scroll-visible success/error feedback, and `409 VERSION_CONFLICT` reload recovery.
  - `FR-P11-3`: Revised sections: `Profile & Regional`, `Calendar & Status Presets`, `Scoring Policy` (with collapsible **"Legacy v1.0.0 / Starter Default Targets"** accordion keeping `targets_json` API compatibility), `Privacy & Storage Posture` (separating ordinary Private Trackers from gated Private Vault `ARD-07`), and `Upcoming (M6/M8)`.

### P12: Optional Email Password Recovery (`/forgot-password`, `/reset-password` — `ARD-13`, `Q2`, `Q3`)
- **Purpose:** Offer secure, self-service email password reset from `/login` while preserving SANKALPA's local-first offline architecture and existing M1 emergency CLI recovery.
- **Requirements:**
  - `FR-P12-1`: Add a `Forgot password?` link on `/login` leading to `/forgot-password`, plus a `/reset-password` page for completing the reset.
  - `FR-P12-2`: Use **Resend** as the initial transactional email provider behind a swappable `EmailProvider` abstraction (`backend/app/core/email.py`, HTTPS REST API via **`httpx` runtime dep [`Q2`]**).
  - `FR-P12-3`: Issue cryptographically random, single-use, expiring password-reset tokens (`PASSWORD_RESET_TOKEN_EXPIRE_MINUTES=30` default [`Q3`], configurable `10..60`). Store **only** SHA-256 digests in `password_reset_tokens`; supersede prior active tokens on new requests; consume atomically on reset; revoke **all active `auth_sessions`** (`revoked_reason='password_changed'`) upon success.
  - `FR-P12-4`: **Prevent email enumeration:** return `503 EMAIL_RECOVERY_UNAVAILABLE` before any DB lookup when `EMAIL_RECOVERY_ENABLED=false`; when enabled, always return uniform `202 Accepted` regardless of whether the email exists, is inactive, or hits a transient delivery outage; return uniform `400 INVALID_OR_EXPIRED_RESET_TOKEN` on invalid/expired/used/revoked tokens.
  - `FR-P12-5`: Keep provider credentials (`RESEND_API_KEY`, `RESEND_FROM_EMAIL`, `APP_PUBLIC_BASE_URL`) strictly outside source control in gitignored `.env` and scrubbed from logs/errors. Build reset links strictly from `APP_PUBLIC_BASE_URL` (never request `Host`/`Origin`).
  - `FR-P12-6`: **Local-first & offline disclosure:** Core SANKALPA requires zero internet or Resend account. Email recovery is optional and requires outbound HTTPS internet access plus a configured Resend sender. When email delivery is unavailable or unconfigured, clearly guide local owners to the always-available M1 Emergency Recovery CLI (`python -m app.cli.recover_account --email <email>`). Resetting login password does **not** reset or unlock the separate Private Vault passcode (`ARD-07`).

---

## 3.1 User Stories (`US-P1`–`US-P18`)

| ID | User Story | Acceptance Criteria |
| :--- | :--- | :--- |
| **US-P1** | Start with a blank workspace **or** pick only desired starter templates. | Fresh install creates zero mandatory domain trackers; instantiating a template creates an editable tracker and workspace/category. |
| **US-P2** | Build a custom tracker with typed fields without touching code. | Saves with typed field validation, logs entries immediately, persists across reloads. |
| **US-P3** | Archive a tracker or remove a field without losing history. | Archiving hides forward-only while keeping entries, calendar history, and past score snapshots intact. |
| **US-P4** | Organize trackers into Workspaces, Categories, and optional 1-level Subcategories. | Dynamic `/w/:slug` nav separated from Core System routes; depth `> 1` rejected. |
| **US-P5** | Customize Home Dashboard by adding, removing, pinning, reordering, and resizing (`sm`/`md`/`lg`). | Persists in `dashboard_widgets` and restores across reloads/devices. |
| **US-P6** | Save any custom tracker as a reusable template. | Creates `user_custom` template with schema/status/scoring defaults and zero personal entries. |
| **US-P7** | Inspect a GitHub-style yearly heatmap for one tracker or overall activity. | 52–53 week grid renders in `< 150ms` locally from `tracker_daily_summaries`. |
| **US-P8** | Switch between Yearly, Monthly, Weekly, and Daily views and click any date to inspect/edit. | Opens `/daily/:date` with entries, notes, day flags, core reflection, and quick-add. |
| **US-P9** | Customize status labels and colors (`complete`/`partial`/`missed`/`neutral`/`unlogged`). | Unlogged days default to neutral slate and never render as red failures. |
| **US-P10** | Track activity purely for history without affecting Daily Performance Score. | `scoring_enabled = false` appears in calendars/trends/streaks with `0` score weight. |
| **US-P11** | Opt trackers into scoring with custom weights/targets without rewriting history. | Changes apply forward-only; past snapshots stay frozen (`v1.0.0` preserved). |
| **US-P12** | Quick-log any active non-vault tracker in `< 10s` via `Cmd/Ctrl + K`. | Dynamic Command Palette indexes active standard trackers only (never private trackers or Vault) and submits in `<= 3` interactions. |
| **US-P13** *(ARD-09)* | Define custom range-based rating brackets (e.g., Screen Time `0–60=10`, `61–120=8`, `121–180=6`, `181–240=3`, `>240=0`) on my own scale and see how a rating was calculated. | Engine rejects overlapping/contradictory ranges, treats missing data as `NULL` (never `0`), shows `rating_explanation_json`, and stays independent of overall Daily Performance Score. |
| **US-P14** *(ARD-10)* | Manually mark any calendar date with green, yellow, red, or custom status labels/colors and notes without creating an unrelated tracker. | `calendar_day_marks` persists overall/per-tracker marks independently, preserves historical label/color snapshots, and distinguishes `unlogged` from explicit `missed`. |
| **US-P15** *(ARD-11 / `Q7`)* | Track a sensitive personal habit in an ordinary private user-created tracker with its own separate calendar and optional notes. | Session auth + `hide_private_mode` + backend authz exclude it by default from `/trackers`, Overall Calendar, Dashboard widgets (`422`), `Cmd/Ctrl + K`, Analytics, and Default Exports (not encryption or a separate security boundary). |
| **US-P16** *(ARD-12)* | Clearly see unsaved changes, validate inputs, discard edits, and save Settings reliably at any scroll position. | Sticky bottom Save/Discard bar stays visible while scrolled, dirty badge tracks changes, Discard restores loaded server state, and edits persist across browser reloads without breaking legacy `targets_json`. |
| **US-P17** *(ARD-13)* | Request a password reset via `Forgot password?` on `/login` using Resend, reset my password securely, and fall back to the local CLI if email delivery is disabled or offline. | Single-use expiring `30m` hashed token revokes all existing `auth_sessions`; uniform `202`/`503` responses prevent email enumeration; zero credentials in source control; clear internet/email disclosure. |
| **US-P18** *(ARD-14)* | Create standalone custom trackers without predefined categories/workspaces, track custom statuses in Calendar, and safely delete trackers/categories/workspaces when no longer needed. | Standalone tracker saves with `workspace_id=NULL`; historical custom status labels stay intact; Archive is default while confirmed `DELETE /trackers/{id}` cascades cleanly and preserves immutable `tracker_score_snapshots`; non-empty workspace delete returns `409` (no force delete). |
| **US-P19** *(Approved `ARD-15`, `Q10`–`Q12`)* | Record, edit, and delete multiple timestamped entries per day (e.g., expenses with amount/category/description, meals with manual calories and optional macros, study sessions, water intake) and view `SUM`/`AVG`/`MIN`/`MAX`/`COUNT`, group-wise, and daily/weekly/monthly/custom summaries using one reusable engine. | Individual entries preserve timestamps & update derived summaries (incl. cross-date edit & last-entry delete); exact `Decimal` (zero float) & validated units/modes; manual values require zero external databases; summaries stay independent of global scoring; non-disjoint `multi_select` groups display overlap notice (`Q11`); config edits never silently reinterpret historical entries; empty buckets return `null` while explicit `0` stays valid (`Q12`). |
| **US-P20** *(Approved `ARD-15` Clarification)* | Create any tracker in **`Manual Input`** mode (typed fields + optional non-forcing target) or **`Yes/No`** mode — either simple binary (no numeric target required) or threshold-based (`<`/`<=`/`>`/`>=`/`=`/`!=` + exact `Decimal` target + unit) — without hardcoded domain assumptions. | Works identically across custom & starter trackers; `Yes/No` enforces XOR direct answer vs numeric observation (`422` on ambiguity), stores `observed_value`/`evaluation_source` in `values_json` and frozen target metadata in `target_snapshot_json` (`primary_boolean_value` canonical), preserves all `multi_entry` answers with `partial` conflict rollup, locks `tracking_mode` once entries exist (`409`), redacts private `condition_label`, and distinguishes `achieved`/`partial`/`not_achieved`/`manually_marked`/`unlogged`. |

---

## 4. Non-Functional Requirements (NFRs)

| Category | Requirement | Target / Verification |
| :--- | :--- | :--- |
| **Performance** | Local API response time (FastAPI + SQLite WAL on i5-1334U) | p95 `< 150ms` CRUD/dashboard/heatmap; `< 400ms` 90-day analytics |
| **Entry Speed** | Friction for common daily logs | `<= 3` interactions / `< 10 seconds` |
| **Resource Budget** | Runtime footprint leaving headroom for VS Code + Android Studio | Backend + DB + production frontend `<= 500 MiB` RAM (M1 measured `125.9 MiB` RSS) |
| **Reliability & Offline** | App shell & core mutations work offline (M7) | PWA caches shell; IndexedDB + Android Room outbox queue idempotent `client_entry_id` payloads |
| **Data Integrity** | Exact `Decimal` math, FK safety, rebuildable summaries | `Numeric(p,s)`, `PRAGMA foreign_keys = ON`, `WAL`, `sqlite3.Connection.backup()`, deterministic summary rebuild |
| **Security & Privacy** | Credential safety, IDOR prevention, Vault isolation | Argon2id, `SEC-M1`/`L1`–`L4`, cross-FK `user_id` checks, zero `eval()`, gated AES-256-GCM Vault |
| **Portability** | Zero vendor lock-in | One-click JSON/CSV export; documented SQLite → PostgreSQL 16+ path |
| **Accessibility** | Keyboard navigation, contrast, non-color-only cues | WCAG 2.1 AA (`>= 4.5:1`), text labels paired with status colors, `prefers-reduced-motion` |
| **Maintainability** | Modular monolith boundaries & strict static checks | `ruff`, `mypy --strict`, `tsc --noEmit`, `eslint`, `pytest`, `Vitest` |

---

## 5. Explicit Out-of-Scope Items (v1.0)

- Arbitrary-depth nested workspace/category trees (capped at 1-level subcategory per `ARD-03`).
- Freeform pixel-exact drag-and-drop dashboard canvas (using `sm`/`md`/`lg` presets per `ARD-06`).
- User-written formula scripts, code execution, or `eval()` expressions (`ARD-05`).
- File/image attachments, rich-text block editors per field, GPS fields, barcode lookups (deferred to v1.1+).
- Public/community template marketplace or collaborative shared trackers.
- Microservices, Redis, Celery, Kubernetes, GraphQL, or cloud LLM integrations.
- Direct bank/UPI scraping, social feeds, native iOS app, third-party SaaS telemetry, light theme toggle (`OD-09`), Google Play Store release (`OD-04`).
