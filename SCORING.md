# SCORING.md — SANKALPA Scoring Engine & Rubrics

> **Project:** SANKALPA (संकल्प) — Personal Discipline & Performance Intelligence System  
> **Active Specification:** Formula `v1.0.0` (Approved M0 Baseline — Finalized 2026-12-21)  
> **Scale:** 10 Categories × 10 Points = **100 Points** (Equal weights — `OD-08`)  
> **Last Updated:** 2026-12-21  
> **Related Docs:** [DATABASE.md](file:///home/anmol-gupta/Projects/SANKALPA/DATABASE.md) · [SPEC.md](file:///home/anmol-gupta/Projects/SANKALPA/SPEC.md) · [UI_UX.md](file:///home/anmol-gupta/Projects/SANKALPA/UI_UX.md)

---

## 1. Philosophy & Design Principles

1. **Objective First, Bounded Subjective Second:** Every category maximizes measurable inputs (minutes, grams, ratios, currency, binary outcomes). Subjective ratings (focus quality, sleep quality, morning recovery) are explicitly separated and capped.
2. **Zero Double-Counting:** Each logged event contributes to **exactly one** authoritative scoring category (see §3).
3. **Missing Data ≠ Zero:** An unlogged category is marked `missing` or `rest_exempt`—**never** silently converted to `0/10`.
4. **Editable Configurable Targets, Forward-Only (`OD-08`):** Every personal threshold lives in `user_settings.targets_json` as an **editable configurable starting value — NEVER hardcoded** in scoring code. Updating a target changes future scoring without rewriting historical days.
5. **Versioned & Immutable:** Formula definitions live in `scoring_formula_versions`. Every `daily_scores` row freezes `formula_version`, `target_snapshot_json`, and per-category `inputs_snapshot_json`.
6. **Three Distinct Truths:** Daily performance, work accuracy, and rolling consistency measure different dimensions and are **never** mashed into one ambiguous number.

---

## 2. Three Separate Intelligence Indices

| Index | Range | What It Measures | Persisted In |
| :--- | :---: | :--- | :--- |
| **Daily Performance Score** | `0.00 – 100.00` | Today's holistic discipline execution across active categories | `daily_scores.total_score` |
| **Work Accuracy Index** | `0.00% – 100.00%` | Quality & correctness of output: DSA clean-solve rate, study focus quality, revision completion (tracked **separately** from hours spent!) | `daily_scores.work_accuracy_index` |
| **Consistency Index (14d)** | `0.00% – 100.00%` | Rolling behavioral stability over the last 14 days: valid-day ratio (`70%`) + low score variance (`30%`) | `daily_scores.consistency_index_14d` |

### Exact Formulas for Secondary Indices

- **Work Accuracy Index (daily, `null` if no study sessions or DSA/revision tasks logged):**
  $$\text{WorkAccuracy} = \text{clip}\!\left(0.50 \cdot \text{DSAAccuracy\%} + 0.30 \cdot \left(\frac{\overline{\text{quality\_rating}}}{5} \times 100\right) + 0.20 \cdot \text{RevisionHit\%},\; 0,\; 100\right)$$
  *(Weights re-normalize cleanly over whichever sub-components exist that day.)*

- **Consistency Index (14-day rolling, computed once `>= 5` valid days exist in last 14):**
  $$\text{ValidRatio} = \frac{\text{valid\_days}_{14}}{14}, \qquad \text{Stability} = \max\!\left(0,\; 1 - \frac{\sigma_{14}}{25}\right)$$
  $$\text{Consistency}_{14d} = \left(0.70 \cdot \text{ValidRatio} + 0.30 \cdot \text{Stability}\right) \times 100$$
  *Why:* A user scoring steady `72–78` every day outperforms a volatile user bouncing between `95` and `25`.

---

## 3. Anti-Double-Counting Responsibility Matrix

To prevent one good action (e.g., studying 4 focused hours) from artificially inflating 4 categories at once, every entity maps to **one primary category**:

| Data Source / Table | Primary Category (Authoritative) | Explicitly NOT Counted In |
| :--- | :--- | :--- |
| `study_sessions.duration_minutes`, `quality_rating`, `study_tasks.outcome`, revision tasks | **1. `study_productivity`** | NOT in `goal_completion`, `personal_habits`, or `time_management` |
| `app_usage` (`distracting` minutes, per-app limits, late-night usage) | **2. `digital_discipline`** | NOT in `sleep_recovery` or `time_management` |
| `meals` (kcal, protein, junk tags), `hydration_logs` | **3. `nutrition`** | NOT in `personal_habits` or `fitness_activity` |
| `workouts`, `body_metrics.steps_count`, `daily_records.is_rest_day` | **4. `fitness_activity`** | NOT in `sleep_recovery` or `personal_habits` |
| `sleep_records` (duration, quality, bedtime regularity, subjective recovery) | **5. `sleep_recovery`** | NOT in `fitness_activity` or `time_management` |
| `habits`, `habit_logs` (custom non-tracked build/avoid habits only) | **6. `personal_habits`** | Exclude habits duplicating study/gym/sleep/water/spending (UI warns on overlap) |
| `expenses`, `budgets`, `daily_records.zero_spend_confirmed` | **7. `financial_discipline`** | NOT in `personal_habits` or `goal_completion` |
| `goals` (daily/weekly milestone progress & deadlines), `goal_logs` | **8. `goal_completion`** | Do NOT double-count raw study minutes here; count discrete goal completion outcomes only |
| `daily_records.day_plan_created_at_utc`, `study_sessions.planned_minutes` vs actual, `distraction_count`, on-time task completion | **9. `time_management`** | Measures **schedule adherence & focus ratio**, NOT total study hours |
| `reflections.honesty_check_completed`, rolling valid-day continuity, optional opt-in anonymized vault restraint boolean | **10. `self_discipline_consistency`** | **Never** averages Categories 1–9! Uses orthogonal meta-discipline inputs only |

---

## 4. Category Rubrics — Formula `v1.0.0` (0.00 to 10.00 each)

All formulas clamp results strictly to `[0.00, 10.00]` rounded to `2` decimal places (`Decimal`, `ROUND_HALF_UP`).
Configurable starting values shown below are initial seed defaults stored in `user_settings.targets_json` (**never hardcoded**; every personal target is editable in `/settings` per `OD-08`).

---

### Category 1: `study_productivity` — Study & Productivity
- **Inputs:** `study_sessions` (`duration_minutes`, `session_type`, `quality_rating`), `study_tasks` (`task_type`, `status`, `outcome`, `accuracy_pct`).
- **Default Targets:** `study_target_minutes = 240` (4 hrs/day), `deep_work_ratio_target = 0.70`.
- **Weights:** `80%` objective / `20%` subjective.
- **Formula:**
  - `VolumeScore` (0–4.0): `min(4.0, (focused_minutes / study_target_minutes) * 4.0)`
  - `DeepWorkScore` (0–2.0): `min(2.0, (deep_work_minutes / max(1, focused_minutes)) / deep_work_ratio_target * 2.0)`
  - `OutputQualityScore` (0–2.0): average of available `{dsa_accuracy_pct/100, revision_completion_ratio, study_tasks_done_ratio}` × `2.0` *(re-allocated to `VolumeScore` if no task/DSA items exist)*
  - `SubjectiveFocusScore` (0–2.0): `(avg_quality_rating / 5.0) * 2.0` *(duration-weighted average)*
- **Missing Data:** If 0 sessions and 0 scheduled study tasks logged → `missing` (`null`).
- **Worked Example:** 210 min total (150 min `deep_work` → ratio 0.71), DSA accuracy 75% (2 clean, 1 hint → ~0.83), avg quality 4.0/5 → `3.50 + 2.00 + 1.66 + 1.60 = 8.76 / 10`.

---

### Category 2: `digital_discipline` — Digital Discipline
- **Inputs:** `app_usage` joined to `tracked_apps` (`classification == 'distracting'`, `daily_limit_minutes`, `late_night_ms`).
- **Default Targets:** `distracting_daily_limit_min = 60`, `distracting_hard_cap_min = 180`, `late_night_limit_min = 10`.
- **Weights:** `100%` objective.
- **Formula:**
  - `DistractionBudgetScore` (0–6.0):
    - If `distracting_min <= distracting_daily_limit_min`: `6.0`
    - Else linear decay to `0.0` at `distracting_hard_cap_min`: `max(0, 6.0 * (1 - (distracting_min - limit) / (cap - limit)))`
  - `PerAppLimitScore` (0–2.5): `(apps_within_limit / tracked_distracting_apps_with_limits) * 2.5` *(2.5 if none exceeded)*
  - `LateNightScore` (0–1.5): `1.5` if `late_night_distracting_min <= late_night_limit_min`, else linear decay to `0.0` at `45 min`.
- **Missing Data:** If Android sync has not reported for `record_date` AND no manual fallback exists → `missing` (`null`). *(Never assumes 0 min scrolling!)*
- **Worked Example:** 75 min distracting (limit 60, cap 180 → `5.25`), 2/3 limited apps within cap (`1.67`), 0 late-night min (`1.50`) → `8.42 / 10`.

---

### Category 3: `nutrition` — Nutrition
- **Inputs:** `meals` (`calories_kcal`, `protein_g`, `quality_tag`), `hydration_logs` (`amount_ml`).
- **Default Targets:** `calories_target = 2200` (`±10%` band, hard miss at `±35%`), `protein_target_g = 120`, `water_target_ml = 3000`, `junk_meals_max = 0`.
- **Weights:** `100%` objective.
- **Formula:**
  - `ProteinScore` (0–3.5): `min(3.5, (protein_g / protein_target_g) * 3.5)`
  - `CalorieBandScore` (0–3.0): `3.0` if `|cal - target| / target <= 0.10`; else linear decay to `0.0` at `0.35` deviation.
  - `HydrationScore` (0–2.0): `min(2.0, (water_ml / water_target_ml) * 2.0)`
  - `MealQualityScore` (0–1.5): `max(0.0, 1.5 - (junk_meals_count * 0.75))`
- **Missing Data:** Zero meals and zero water logged → `missing`. Only water logged (no meals) → `partial` (still scored carefully or flagged for review; see §5).
- **Worked Example:** 110g protein (`3.21`), 2150 kcal (`3.00`), 2500 ml water (`1.67`), 0 junk meals (`1.50`) → `9.38 / 10`.

---

### Category 4: `fitness_activity` — Fitness & Physical Activity
- **Inputs:** `workouts` (`duration_minutes`, `intensity_rpe`), `body_metrics.steps_count`, `daily_records.is_rest_day`.
- **Default Targets:** `workout_target_minutes = 45`, `steps_target = 8000`.
- **Weights:** `100%` objective.
- **Formula:**
  - If `daily_records.is_rest_day == true`: `data_status = 'rest_exempt'`, `score = null` *(excluded from denominator so rest days never hurt scores).*
  - Otherwise:
    - `WorkoutScore` (0–6.0): `min(6.0, (workout_minutes / workout_target_minutes) * 6.0)`
    - `StepsScore` (0–4.0): `min(4.0, (steps_count / steps_target) * 4.0)` *(if steps not logged, WorkoutScore scales cleanly to 10.0 and marks `partial` unless configured otherwise).*
- **Missing Data:** Not a rest day, 0 workouts, null steps → `missing`.
- **Worked Example:** 50 min strength (`6.00`), 6500 steps (`3.25`) → `9.25 / 10`.

---

### Category 5: `sleep_recovery` — Sleep & Recovery
- **Inputs:** `sleep_records` (`duration_minutes`, `sleep_start_utc`, `quality_rating`, `recovery_score_subjective`).
- **Default Targets:** `sleep_target_minutes = 450` (7h 30m; full points at `420–540 min` = 7–9h), `target_bedtime_local = "23:30"` (`±45 min` band).
- **Weights:** `70%` objective / `30%` subjective.
- **Formula:**
  - `DurationScore` (0–5.0): `5.0` inside `[420, 540]` min; linear decay outside (to `0.0` at `< 240` min or `> 660` min).
  - `BedtimeRegularityScore` (0–2.0): `2.0` if `|bedtime - target_bedtime| <= 45 min`; linear decay to `0.0` at `150 min` drift.
  - `QualityRecoveryScore` (0–3.0): `((quality_rating + recovery_score_subjective) / 10.0) * 3.0` *(uses whichever is provided).*
- **Missing Data:** No `sleep_records` row for wake date → `missing`.
- **Worked Example:** 435 min (`5.00`), bedtime 23:55 (25 min drift → `2.00`), quality 4 & recovery 4 (`2.40`) → `9.40 / 10`.

---

### Category 6: `personal_habits` — Personal Habits
- **Inputs:** Active non-archived `habits` scheduled for `record_date` + their `habit_logs`.
- **Default Targets:** All scheduled active habits (`build` + non-vault `avoid` habits).
- **Weights:** `100%` objective.
- **Formula:**
  - Let `applicable` = scheduled habits excluding `skipped_exempt`.
  - Weight core habits (`is_core = true`) at `1.5×`, standard habits at `1.0×`.
  - `completed = 1.0`, `partial = 0.5`, `missed = 0.0`.
  - `Score = (sum(weight_i * credit_i) / sum(weight_i)) * 10.0`.
- **Missing Data:** Zero habits configured, or zero habits scheduled today, or zero logs recorded while app wasn't opened → `missing`. *(Note: an explicit missed toggle marks `logged` with `0.0` credit.)*
- **Worked Example:** 4 core habits (1.5 ea) + 2 standard (1.0 ea) = total weight 8.0. All core completed (`6.0`) + 1 standard completed (`1.0`) + 1 standard partial (`0.5`) → `(7.5 / 8.0) * 10 = 9.38 / 10`.

---

### Category 7: `financial_discipline` — Financial Discipline
- **Inputs:** `expenses`, `budgets` (month `YYYY-MM`), `daily_records.zero_spend_confirmed`.
- **Default Targets:** Derived daily allowance = `monthly_overall_budget / days_in_month` (e.g., ₹9,000 / 30 = `₹300/day`); fallback `daily_spend_target` in `user_settings.targets_json`.
- **Weights:** `100%` objective.
- **Formula:**
  - `DailyBudgetScore` (0–5.0): `5.0` if `daily_spend <= daily_allowance`; else linear decay to `0.0` at `2.0 × daily_allowance`.
  - `ImpulsePenaltyScore` (0–3.0): `3.0` if `impulse_spend == 0`; else `max(0.0, 3.0 * (1 - impulse_spend / max(1, daily_allowance)))`.
  - `MonthPaceScore` (0–2.0): `2.0` if `mtd_spend_ratio <= mtd_days_ratio + 0.05`; else linear decay to `0.0` at `+0.30` overspend pace.
- **Missing Data:** Zero expenses AND `zero_spend_confirmed == false` → `missing` *(never assumes zero spend if the user simply forgot to log receipts!).* If `zero_spend_confirmed == true` → `logged` (`10.00 / 10` assuming MTD pace is healthy).
- **Worked Example:** Daily spend ₹240 vs ₹300 (`5.00`), impulse ₹60 (`2.40`), MTD on pace (`2.00`) → `9.40 / 10`.

---

### Category 8: `goal_completion` — Goal Completion
- **Inputs:** `goals` with `horizon == 'daily'` and `due_date == record_date` (or `is_pinned_today`), plus any `goal_logs` updated today for `weekly`/`monthly` milestones.
- **Default Targets:** Up to `5` pinned daily goals.
- **Weights:** `100%` objective.
- **Formula:**
  - Priority weights: `p1 = 2.0`, `p2 = 1.5`, `p3 = 1.0`.
  - For each daily goal: progress fraction = `min(1.0, current_value / target_value)` (or `1.0` if `completed`, `0.0` if `missed`/`cancelled` excluded).
  - `DailyGoalScore` (0–8.0): weighted mean progress × `8.0`.
  - `WeeklyMomentumBonus` (0–2.0): `2.0` if at least one `weekly`/`monthly`/`long_term` `goal_logs` increment occurred today (encourages moving big rocks daily, **not** just easy checkboxes); else `0.0`.
- **Missing Data:** No active daily goals set for `record_date` → `missing`.
- **Worked Example:** Two `p1` goals (100%, 100%) + one `p2` goal (50%) → `(2.0 + 2.0 + 0.75) / 5.5 * 8.0 = 6.91` + weekly milestone log (`2.00`) → `8.91 / 10`.

---

### Category 9: `time_management` — Time Management
- **Inputs:** `daily_records.day_plan_created_at_utc`, `study_sessions` (`planned_minutes`, `duration_minutes`, `distraction_count`), `study_tasks` (`scheduled_date == record_date`).
- **Default Targets:** Morning plan completed before `11:00` local time; `max_distractions_per_hour = 2`.
- **Weights:** `100%` objective.
- **Formula:**
  - `PlanningScore` (0–3.0): `3.0` if `day_plan_created_at_utc` exists before `11:00` local time; `1.5` if planned later in the day; `0.0` if unlogged when sessions exist.
  - `PlanAdherenceScore` (0–4.0): ratio of actual vs planned duration across planned sessions/tasks (penalizes both massive under-delivery and chaotic unplanned overrun: `min(1, actual/planned)` for under, slight decay above `1.5x`).
  - `FocusIntegrityScore` (0–3.0): `3.0` if `distractions_per_hour <= 1`; linear decay to `0.0` at `>= 6 distractions/hour`.
- **Missing Data:** No plan timestamp AND no planned sessions/tasks → `missing`.
- **Worked Example:** Planned at 08:30 (`3.00`), 85% adherence (`3.40`), 1.5 distractions/hr (`2.70`) → `9.10 / 10`.

---

### Category 10: `self_discipline_consistency` — Self-Discipline & Consistency
> **Orthogonal Design:** This category explicitly does **NOT** average Categories 1–9. It measures *meta-discipline*: honest tracking, keeping promises to oneself, and staying on the wagon over time.

- **Inputs:**
  1. `reflections.honesty_check_completed` (evening reflection + honest missed-target log)
  2. `logging_completeness` = fraction of core tracking categories actively logged (`logged`/`partial`/`rest_exempt`)
  3. `trailing_7d_valid_ratio` = valid days (`>= 5/10` categories) in the preceding 7 days
  4. **Optional (Default OFF — requires explicit user opt-in in `/settings`):** Anonymized boolean `restraint_adherence_met` derived in-memory from Private Vault (`M07`) without exposing any label or count.
- **Formula (Default: Vault signal OFF):**
  - `HonestLoggingScore` (0–4.0): `min(4.0, (logged_categories / 8) * 4.0)` *(rewards showing up and logging honestly—even on bad days!)*
  - `EveningReflectionScore` (0–3.0): `3.0` if daily reflection `honesty_check_completed == true`; else `0.0`.
  - `ContinuityScore` (0–3.0): `trailing_7d_valid_ratio * 3.0`.
- **Formula (Optional Variant: Vault signal ON):** Allocates `2.5` pts to anonymized `restraint_adherence_met`, scaling Honesty `3.0`, Reflection `2.5`, Continuity `2.0`.
- **Missing Data:** Requires at least 1 other category or reflection logged; completely empty day → `missing`.
- **Worked Example (Vault OFF):** 7/8 categories logged (`3.50`), honesty check done (`3.00`), 6/7 trailing valid days (`2.57`) → `9.07 / 10`.

---

## 5. Missing Data & Coverage Policy

Every `category_scores` row stores one of four `data_status` values (exact match with [DATABASE.md](file:///home/anmol-gupta/Projects/SANKALPA/DATABASE.md)):

| `data_status` | Meaning | Included in `total_score`? |
| :--- | :--- | :--- |
| `logged` | Sufficient inputs recorded for full calculation | **Yes** |
| `partial` | Subset of inputs recorded (e.g., water logged, no meals yet) | **Yes** (included immediately with a visible **`partial` badge** — `OD-06`) |
| `rest_exempt` | Intentionally exempted (e.g., scheduled gym rest day) | **No** (excluded from denominator cleanly) |
| `missing` | No data recorded / sync absent | **No** (never penalized as `0` by default) |

### Approved v1.0.0 Policy: `normalize_active` (`OD-05` / `OD-06`)
$$\text{TotalScore} = \frac{\sum_{i \in \text{active}} \text{score}_i}{|\text{active}| \times 10} \times 100$$
- **Valid Day Threshold:** `is_valid_day = true` when `active_categories_count >= 5`. If `< 5`, `total_score` is displayed as `In Progress / Insufficient Data` (stored `null` when finalized) to prevent gaming by logging 1 easy category for a fake `100/100`.
- **Coverage & Partial Transparency:** UI **always** renders `coverage_pct` (e.g., `8/10 logged`) beside the score ring and displays a visible **`partial` badge** on any category scored from partial inputs (`OD-06`).

### Deferred / Non-Default Alternatives (Retained for Reference)
| Policy Key | Behavior | Tradeoff |
| :--- | :--- | :--- |
| `normalize_active` *(approved v1.0.0)* | Divides only by active categories; requires `>= 5/10` | Honest and forgiving; paired with coverage & `partial` badges |
| `neutral_baseline` | Imputes `5.0/10` for missing categories | Prevents wild jumps on sparse days, but pulls high performers down |
| `zero_unlogged` | Treats missing categories as `0.0/10` | Strictest accountability, but punishes app sync outages or forgotten logs |

---

## 6. Subtle Gamification Engine (Decoupled from Score)

Gamification rewards **consistency and honest logging**—never distorting the objective 0–100 score.

- **Daily XP Formula:**
  - Valid day logged (`>= 5/10` categories): `+25 XP`
  - Daily performance bonus: `round(total_score * 0.75)` XP (max `+75 XP`)
  - Daily reflection completed: `+15 XP`
  - Weekly review completed: `+40 XP`
  - Monthly review completed: `+100 XP`
- **Level Curve (Gentle Quadratic):**
  $$\text{XP\_for\_Level}(L) = 100 \cdot L^{1.5} \quad (\text{cumulative from } L=1)$$
  *(Level 2 ≈ 283 XP; Level 5 ≈ 1,118 XP; Level 10 ≈ 3,162 XP)*
- **Non-Punishing Streaks:** Tracks consecutive **valid days** (`>= 5/10` logged). Allows **1 automatic grace/rest token per rolling 7 days** (earned after 5 valid days) so illness or travel doesn't obliterate months of momentum.
- **Sample Objective Achievements (`gamification_events.code`):**
  - `ach_first_valid_day` — First valid day logged
  - `ach_7d_valid_streak` — 7 consecutive valid days
  - `ach_30d_valid_streak` — 30 consecutive valid days
  - `ach_honest_week` — 7 daily reflections in a row
  - `ach_zero_impulse_7d` — 7 days with zero `impulse` expenses
  - `ach_deep_work_50h` — 50 cumulative hours of `deep_work`
  - `ach_digital_detox_7d` — 7 synced days under distracting-app daily limit

---

## 7. Formula Versioning & Historical Immutability

1. New formulas receive semantic versions (`v1.0.0`, `v1.1.0`, `v2.0.0`) inserted into `scoring_formula_versions`.
2. Editing targets or shipping `v1.1.0` applies **forward-only** to unfinalized/new dates.
3. Users may explicitly trigger `POST /api/v1/scores/recalculate` on a past date range with a chosen `formula_version`; the old `daily_scores` row flips `is_current = false` and remains queryable for audit comparison.

---

## 8. Approved Scoring Decisions (`v1.0.0` Baseline)

All scoring decisions below were approved on **2026-12-21** (cross-referenced with `OD-05`–`OD-08` in [PROGRESS.md](file:///home/anmol-gupta/Projects/SANKALPA/PROGRESS.md)):

| ID | Topic | Approved `v1.0.0` Decision | Status |
| :--- | :--- | :--- | :---: |
| **SC-01** | Missing data policy (`OD-05`) | **`normalize_active`** with `>= 5/10` valid-day threshold (`missing` never defaults to `0`) | Approved (2026-12-21) |
| **SC-02** | Partial category handling (`OD-06`) | Include `partial` categories immediately with a **visible `partial` badge** | Approved (2026-12-21) |
| **SC-03** | Category 10 Vault signal (`OD-07`) | Private Vault anonymized restraint boolean **OFF by default**, explicitly **opt-in** in `/settings` | Approved (2026-12-21) |
| **SC-04** | Equal vs weighted categories (`OD-08`) | Equal `10` pts × `10` categories = `100` (formula versioning preserved for future variants) | Approved (2026-12-21) |
| **SC-05** | Starting targets (`OD-08`) | Proposed values (4h study, 60m distracting cap, 2200 kcal / 120g protein / 3L water, 45m workout / 8k steps, 7–9h sleep, ₹300/day budget) are **editable configurable starting values only — never hardcoded** | Approved (2026-12-21) |
| **SC-06** | Midnight study sessions (`OD-08`) | Attribute entire session to **start `record_date`**; preserve formula versioning | Approved (2026-12-21) |
