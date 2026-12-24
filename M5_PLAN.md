# M5_PLAN.md — Analytics, Trends, Statistical Insights & Gamification

> **Historical Record Note:** Commit IDs in this preserved milestone document refer to the pre-privacy-rewrite Git history (kept offline as a backup). See [AGENTS.md](AGENTS.md) and [PROGRESS.md](PROGRESS.md) for current post-rewrite commit hashes.
>
> **Milestone:** M5 (`milestone/m5-analytics-gamification` branched from `master` @ `b127159700b96089a92a106b258a53f8c90cad3a`)  
> **Schema Target:** `0004_gamification_events` (`down_revision = "0003_scoring_v2_and_reflections"`, **`20` active tables**)  
> **Status:** Completed & Integrated on `master` @ `82a59e9b7d7fdf235238874c1d0a39337d9c73c6` (`milestone/m5-analytics-gamification` preserved @ `e114084`; no tag created, not pushed)

---

## 1. Architectural Separation (Modular Monolith)

M5 extends the existing FastAPI + SQLite WAL modular monolith without introducing microservices, Redis, Celery, Kubernetes, or new infrastructure. Four systems remain strictly decoupled:

1. **Tracker Data & Calendar State (`trackers`, `calendar`):** Source of truth for user entries, manual marks, day flags, and rebuildable `tracker_daily_summaries`. Never mutated by Analytics or Gamification.
2. **Scoring Engine (`scoring`):** Owns immutable `daily_scores`, `tracker_score_snapshots`, and `scoring_formula_versions`. Never mutated by Analytics or Gamification.
3. **Analytics & Statistical Insights (`analytics`, read-only):** Consumes `tracker_daily_summaries`, `daily_records`, `daily_scores` (`is_current=true`), `tracker_score_snapshots`, `reflections`, and standard `trackers`/`workspaces`/`tracker_categories` via batched SQL queries. Zero writes.
4. **Gamification (`gamification`, append-only ledger):** Owns `gamification_events` (XP, levels, streak bonuses, milestones, achievements). Never modifies tracker scores or determines whether a user achieved a target.

---

## 2. Data Model & Migration Plan (`0004_gamification_events`)

- **`gamification_events` (new table, table #19 in `DATABASE.md`):**
  - `id` (`Uuid`, PK), `user_id` (`Uuid`, FK `users.id ON DELETE CASCADE`, NN), `record_date` (`Date`, NN)
  - `event_type` (`String(25)`, NN, `CK IN ('daily_xp','streak_bonus','milestone_bonus','achievement','manual_adjust')`)
  - `code` (`String(60)`, NN — idempotent reward code)
  - `xp_delta` (`Integer`, NN, `CK >= 0`)
  - `metadata_json` (`JSON`, nullable — strictly non-sensitive display metadata; never private tracker names/values/notes)
  - `created_at_utc` (`UTCDateTime`, NN)
  - Unique: `uq_gamification_user_code (user_id, code)`
  - Indexes: `idx_gamification_user_date (user_id, record_date)`, `idx_gamification_user_type_created (user_id, event_type, created_at_utc)`
- **`user_settings.gamification_enabled` (additive column):** `Boolean NOT NULL DEFAULT true` (configurable opt-out; disabling stops new grants while keeping historical ledger intact).
- **`dashboard_widgets` CHECK update:** adds `'analytics_trend'` to `widget_type` allowlist.
- **`tracker_score_snapshots` index:** adds `idx_tss_user_daily_score (user_id, daily_score_id)` for batched analytics range joins.
- **Downgrade:** cleanly drops `idx_tss_user_daily_score`, drops `gamification_events` & indexes, removes `'analytics_trend'` widget rows before restoring the 7-type CHECK constraint, and drops `user_settings.gamification_enabled`.

---

## 3. Privacy & Authorization Rules

- Every repository query filters `.where(Model.user_id == current_user_id)`. Cross-user IDs return `404`.
- Private trackers (`trackers.visibility == 'private'`) are **strictly excluded** from all `/api/v1/analytics/*` responses, correlations, breakdowns, dashboard `analytics_trend`, and `/api/v1/gamification/*` evaluations. Passing a private `tracker_id` to analytics returns `422 PRIVATE_TRACKER_DISALLOWED_IN_ANALYTICS`.
- Historical `tracker_score_snapshots` are filtered using both `inputs_snapshot_json.is_private` and live `Tracker.visibility == 'private'` checks.
- No private tracker names, values, notes, or `condition_label` strings are ever stored in `gamification_events.metadata_json`.

---

## 4. Analytics & Correlation Calculation Rules

- **Exact `Decimal` Arithmetic:** All metrics, percentages, deltas, and Pearson `r` use Python `Decimal` (`ROUND_HALF_UP`; `28`-digit context for Pearson `r`). Zero floats for persisted/returned numeric precision.
- **Missing-Data Semantics (Honest Gaps):**
  - Actual zero (`has_data: true`, `is_explicit_zero: true`, `value: "0.00"` or normalized scale) is strictly distinct from unlogged (`has_data: false`, `value: null`), insufficient coverage (`is_valid_day: false`, `total_score: null`), exempt (`is_rest_day` / `is_sick_or_travel_day`), and not scheduled.
  - `coverage_pct = (logged_scheduled / scheduled_non_exempt) * 100` (`None` if denominator is `0`).
  - `completion_rate_pct = (complete / logged) * 100` (`None` if `logged == 0`).
  - Daily trend buckets respect `user_settings.week_start_day` for `weekly`, ISO calendar months for `monthly`, and years for `yearly`. Logical `record_date` anchors timezone boundaries.
- **Period Comparison:** Exact `Decimal` `delta = period_b - period_a`, `pct_change = (delta / period_a) * 100` (`None` when baseline is `None` or `0`), `direction IN ('up','down','flat','unavailable')`.
- **Pearson `r` Correlation:**
  - Compatible numeric daily series only (overall `daily_score`, `coverage_pct`, reflection `mood_rating`/`energy_rating`, and standard numeric/duration/currency/rating tracker primary metrics or ratings).
  - Intersect dates where both observations are non-null `Decimal`.
  - Minimum sample guard: **`n >= 14`** (`n < 14` → `status: "insufficient_data"`, `pearson_r: null`).
  - Zero-variance guard: `sxx == 0` or `syy == 0` → `status: "zero_variance"`, `pearson_r: null`.
  - Strength bands: `>= 0.70` strong, `>= 0.40` moderate, `>= 0.20` weak, `< 0.20` negligible.
  - Every response includes `causation_disclaimer`: `"Correlation measures linear association only and does not imply causation."`
- **Range Guardrails:** `daily` granularity max `400` days; aggregated (`weekly`/`monthly`/`yearly`) max `1826` days.

---

## 5. Gamification Rules (Decoupled, Idempotent, Non-Punishing)

- **Level Curve (`SCORING.md` §2.6):** `xp_for_level(L) = round(100 * L^1.5)` XP required to advance from level `L` to `L + 1`.
- **Append-Only Idempotency:** Every reward carries a deterministic unique `code` scoped by `(user_id, code)` via `uq_gamification_user_code` and savepoint-guarded inserts (`begin_nested()`).
  - Duplicate submissions, repeated edits, create-delete-recreate cycles, and formula recalculations **never** double-grant or rewrite historical XP.
  - Missing/unlogged days award `0` XP. Daily XP is capped once per logical date to discourage unhealthy over-tracking.
- **Reward Catalog:**
  - `daily_xp`: `daily_log:{date}` (`+10`), `daily_valid:{date}` (`+15`), `daily_perf:{date}` (`round(total_score * 0.75)` clamped `1..75`), `daily_reflect:{date}` (`+15`), `weekly_reflect:{period_key}` (`+40`), `monthly_reflect:{period_key}` (`+100`).
  - `streak_bonus` (one-time): `streak_bonus:3` (`+25`), `streak_bonus:7` (`+60`), `streak_bonus:14` (`+120`), `streak_bonus:30` (`+250`), `streak_bonus:60` (`+450`), `streak_bonus:100` (`+750`).
  - `milestone_bonus` (one-time): `ms:active_days_10` (`+50`), `ms:active_days_30` (`+120`), `ms:active_days_100` (`+350`), `ms:valid_days_10` (`+75`), `ms:valid_days_30` (`+200`), `ms:reflections_10` (`+75`).
  - `achievement` (10 one-time badges): `ach:first_step` (`+20`), `ach:first_reflection` (`+20`), `ach:first_valid_day` (`+30`), `ach:week_warrior` (`+75`), `ach:month_anchor` (`+200`), `ach:strong_day` (`+40`), `ach:elite_day` (`+75`), `ach:reflective_week` (`+50`), `ach:monthly_strategist` (`+100`), `ach:honesty_streak_5` (`+60`).
- **Non-Punishing Streaks:** Exempt days (`is_rest_day` / `is_sick_or_travel_day`) bridge without breaking and do not consume grace tokens. `1` grace token per rolling 7-day window bridges a single unlogged non-exempt day; 2+ unlogged non-exempt days within 7 days break the streak.

---

## 6. API Contracts (`/api/v1`)

| Endpoint | Method | Purpose |
| :--- | :---: | :--- |
| `/analytics/overview` | `GET` | KPIs, day-state distribution, weekday consistency, reflection summary, daily score series |
| `/analytics/trends` | `GET` | Time-series trends (`daily`/`weekly`/`monthly`/`yearly`) with optional tracker/workspace/category scope |
| `/analytics/breakdown` | `GET` | Workspace, category, and per-tracker performance summaries respecting units and archived toggle |
| `/analytics/compare` | `GET` | Exact `Decimal` comparison between Period A and Period B (presets or custom ranges) |
| `/analytics/correlations` | `GET` | Pairwise Pearson `r` explorer (`n >= 14`, zero-variance safe, non-causation disclaimer) |
| `/analytics/gamification` | `GET` | Convenience alias delegating to `gamification.service.get_profile` |
| `/gamification/profile` | `GET` | Read-only level, XP progress, streaks, grace tokens, counts, recent events |
| `/gamification/history` | `GET` | Paginated auditable XP ledger with `event_type` and date filters |
| `/gamification/achievements` | `GET` | Full catalog of achievements & milestones with unlock timestamps and progress |
| `/gamification/sync` | `POST` | Idempotently evaluates historical standard records and grants newly eligible rewards |
| `/dashboard/today` | `GET` | Extended with batched `gamification` summary and `analytics_trend_30d` |
