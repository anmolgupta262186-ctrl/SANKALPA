# SCORING.md — SANKALPA Scoring Engine & Rubrics

> **Project:** SANKALPA (संकल्प) — Personal Discipline & Performance Intelligence Platform  
> **Active Platform Spec:** **Formula `v2.0.0` (Approved `ARD-05` with 8 Mandatory Conditions) · Approved `ARD-09` Per-Tracker Rating Engine & `range_tiers` (2026-12-21) · `ARD-01`–`ARD-15` Approved**  
> **Historical Baseline:** **Formula `v1.0.0` Preserved Untouched** (seeded in M1 `0001_initial_core_tables`, §3 below)  
> **Last Updated:** 2026-12-23 *(Integrated & verified on `master` @ `619528f`: `backend/app/modules/scoring/{validator.py,engine.py,service.py,router.py}`)*  
> **Related Docs:** [PRODUCT_ARCHITECTURE_REVISION.md](file:///home/anmol-gupta/Projects/SANKALPA/PRODUCT_ARCHITECTURE_REVISION.md) · [DATABASE.md](file:///home/anmol-gupta/Projects/SANKALPA/DATABASE.md) · [SPEC.md](file:///home/anmol-gupta/Projects/SANKALPA/SPEC.md) · [UI_UX.md](file:///home/anmol-gupta/Projects/SANKALPA/UI_UX.md)

---

## 1. Approved `ARD-05` Conditions & Core Principles (`v2.0.0`)

All eight conditions approved on `2026-12-21` are non-negotiable engineering requirements:

1. **Independent Concepts:** Activity tracking (`show_in_calendar`), calendar status (`status_key` / `status_kind`), and performance scoring (`scoring_enabled`) remain strictly independent concepts. A tracker may appear in calendars/heatmaps with `0` impact on scores.
2. **Missing Data ≠ Failure:** Unlogged, `missing`, `rest_exempt`, and `not_scheduled` states never automatically mean failure (`0.00` or red indicators).
3. **Configurable Coverage Thresholds:** `user_settings.scoring_min_coverage_pct` (`Numeric(5, 2) NOT NULL DEFAULT 50.00`, `CHECK (0..100)`) is editable in `/settings` and frozen into every `daily_scores.min_coverage_pct_snapshot`.
4. **Immutable Historical Snapshots & Versions:** Every `daily_scores`, `tracker_score_snapshots`, and `scoring_formula_versions` record is immutable. Changing targets, weights, or rules applies forward-only unless the user explicitly runs a scoped recalculation (which sets the prior row `is_current = false` and appends a new row). Permanently deleting a custom tracker (`ARD-14`) preserves historical `tracker_score_snapshots` via `ON DELETE SET NULL` + `tracker_name_snapshot`, keeping activity tracking, deletion, and historical scoring strictly independent.
5. **Optional Tracker Participation:** Trackers default to `scoring_enabled = false` and contribute to scoring strictly by explicit opt-in.
6. **Prevent Double Counting:** Enforced via the guardrails in §2.5 (max 1 contribution per tracker, unique `field_key` per `composite_weighted` sub-rule summing to `100%`, duplicate `template_key`/`connector_key` warnings, zero cross-tracker score references).
7. **Declarative Rules Only:** Scoring and per-tracker rating execute strictly the **8 approved whitelisted declarative rules** in §2.2 (incl. `range_tiers`, `ARD-09`) over exact Python `Decimal` math — **never** execute user-provided code, scripts, or `eval()`/`exec()`.
8. **Preserve Scoring `v1.0.0`:** The `scoring_formula_versions` row `'v1.0.0'` seeded in M1 migration `0001_initial_core_tables` remains intact and historically preserved alongside `'v2.0.0'` (documented in §3).

---

## 1.5 Two-Layer Architecture: Per-Tracker Rating Engine (M2) vs. Overall Daily Score (M4) *(Approved `ARD-09`, 2026-12-21)*

> **Status:** Approved Amendment `ARD-09` (2026-12-21). Preserves all 8 `ARD-05` conditions above.

| Layer | Columns / Storage | Milestone | Purpose | Independence Guarantee |
| :--- | :--- | :---: | :--- | :--- |
| **Layer 1: Per-Tracker Rating** | `trackers.rating_enabled` (`false` default), `trackers.rating_config_json`; outputs stored on `tracker_daily_summaries` (`computed_rating`, `rating_scale_max`, `rating_explanation_json`) | **M2** | Evaluates one tracker's daily input on a **user-configurable scale** (`scale_min`..`scale_max`, default `0`–`10`) with a human-readable explanation | Works completely independently when `scoring_enabled = false`. Never mutates or requires `daily_scores`. |
| **Layer 2: Overall Daily Performance Score (`v2.0.0`)** | `trackers.scoring_enabled` (`false` default), `trackers.scoring_weight`; outputs stored on `daily_scores` & `tracker_score_snapshots` | **M4** | Aggregates explicitly opted-in trackers via weighted `normalize_active` into `TotalScore` (`0.00–100.00`) | If a tracker enables both rating and overall scoring, its rating normalizes to `[0.00, 10.00]` via exact `Decimal`: `((rating - scale_min) / (scale_max - scale_min)) * 10.00`. |

> **Tracking / Universal Modes / Aggregation Independence *(Approved `ARD-15`, 2026-12-21)*:** Universal tracking modes (`trackers.tracking_mode`: `manual_input` / `yes_no` supporting `simple_binary` & `threshold_condition`), declarative target conditions (`trackers.target_config_json`, nullable for `simple_binary`, 6 operators, exact `Decimal`, zero `eval()`), and multi-entry daily/weekly/monthly/custom and group-wise aggregations (`tracker_daily_summaries.field_aggregates_json`, `GET /api/v1/trackers/{id}/aggregations`) operate strictly inside the **tracking/summary layer** — completely independent of both Layer 1 per-tracker ratings (`rating_enabled = false`) and Layer 2 overall Daily Performance Score (`scoring_enabled = false`). **`ARD-09` Compatibility:** On `yes_no` trackers, only the `binary` rating rule is allowed (`422 INCOMPATIBLE_RATING_RULE` for numeric-only rules); conflicting `multi_entry` `yes_no` days (`0 < A < N`) compute deterministic proportional exact `Decimal` rating `scale_min + (A/N) * (scale_max - scale_min)` with `rating_explanation_json`. Opted-in `yes_no` trackers can optionally map via the existing declarative `binary` scoring rule without coupling. Aggregating expenses, nutrition macros, study sessions, or water intake never forces scoring opt-in or alters `daily_scores`.

### `range_tiers` Schema, Validation & Explainability (`ARD-09`)
- **Rule Payload (`rating_config_json` / `scoring_config_json`):**
  - `rule_type`: `'range_tiers'` (compatible with `number`, `duration`, `currency`, `rating`)
  - `field_key`: target numeric/duration/currency/rating field key
  - `scale_min`, `scale_max`: exact `Decimal`, `0 <= scale_min < scale_max <= 1000` (default `0` to `10`)
  - `gap_policy`: `'reject'` (default; contiguous integer-step recognition for `duration`/`rating` so `[0, 60]` + `[61, 120]` + `> 240` is valid and gap-free)
  - `tiers`: `1..20` entries of `{min: Decimal | null, min_inclusive: bool, max: Decimal | null, max_inclusive: bool, rating: Decimal, label: str (1..60), status_kind?: 'complete'|'partial'|'missed'|'neutral'}`
- **Strict Boundary & Contradiction Validation (`422`):**
  - Rejects `rating` outside `[scale_min, scale_max]`.
  - Rejects inverted/empty intervals (`min > max`, or `min == max` unless both inclusive).
  - Rejects multiple lower-unbounded (`min = null`) or upper-unbounded (`max = null`) tiers.
  - Rejects **any overlapping or contradictory boundary** (`T_i.max > T_{i+1}.min`, or `T_i.max == T_{i+1}.min` with both inclusive → `422 RATING_RULE_OVERLAP`).
  - Rejects unintended gaps under `gap_policy = 'reject'` (`422 RATING_RULE_GAP`).
- **Missing Data Neutrality:** When `entry_count == 0`, `is_exempt == true`, or the target field is `null`, `computed_rating = NULL` (**never `0.00`**) and `rating_explanation_json.status` is `'unlogged' | 'exempt' | 'missing_field'`.
- **Worked Example — Daily Screen Time (`duration`, minutes, scale `0–10`):**
  - `0–60 min` → **`10/10`** (`complete`) · `61–120 min` → **`8/10`** (`complete`) · `121–180 min` → **`6/10`** (`partial`) · `181–240 min` → **`3/10`** (`partial`) · `> 240 min` → **`0/10`** (`missed`).
  - Input `95 min` → `computed_rating: "8.00"`, `rating_scale_max: "10.00"`, `rating_explanation_json`:
    ```json
    {
      "status": "evaluated",
      "rule_type": "range_tiers",
      "field_key": "screen_time_minutes",
      "input_value": "95",
      "unit": "min",
      "matched_tier": { "min": "61", "min_inclusive": true, "max": "120", "max_inclusive": true, "label": "Controlled" },
      "rating": "8.00",
      "scale_min": "0.00",
      "scale_max": "10.00",
      "normalized_10": "8.00",
      "summary": "95 min matched 61–120 min (Controlled) -> 8/10"
    }
    ```
- **Live Preview Endpoint:** `POST /api/v1/trackers/rating-preview` validates the rule draft and evaluates a test value without persisting data.

---

## 2. Configurable Scoring Architecture — Formula `v2.0.0`

### 2.1 Canonical `data_status` Enum (`v2.0.0`, 5 States)

| `data_status` | Meaning | Included in `TotalScore`? |
| :--- | :--- | :---: |
| `logged` | Sufficient inputs recorded for full rule evaluation | **Yes** |
| `partial` | Subset of inputs recorded (e.g., partial checklist or composite sub-rules) | **Yes** *(visible **`partial` badge** per `OD-06`)* |
| `rest_exempt` | Intentionally exempted (`is_rest_day` / `is_sick_or_travel_day`) | **No** (excluded from denominator) |
| `missing` | Scheduled scored tracker has zero logged data today | **No** (never penalized as `0`) |
| `not_scheduled` | Tracker is not scheduled for `record_date` (and unlogged) | **No** (excluded from denominator) |

### 2.2 Declarative Per-Field-Type Scoring Rules (`0.00–10.00`, Exact `Decimal`, `ROUND_HALF_UP`)

All rules clamp strictly to `[0.00, 10.00]`. Personal targets live inside editable `trackers.scoring_config_json` (**never hardcoded** per `OD-08`).

| `scoring_rule_type` | Compatible `field_type`s | Declarative Formula |
| :--- | :--- | :--- |
| `binary` | `boolean` | `10.00` when entry matches `target_value` (`true` for build, `false` for avoid); `0.00` when logged opposite |
| `threshold_linear` | `number`, `duration`, `currency` | `min(10.00, (value / target) * 10.00)` *(e.g., study minutes, steps, protein)* |
| `cap_decay` | `number`, `duration`, `currency` | `10.00` if `value <= limit`; linear decay to `0.00` at `hard_cap` *(e.g., distracting screen time, daily spend)* |
| `target_band` | `number`, `duration`, `time_of_day` | `10.00` inside `[target - tol, target + tol]`; linear decay outside to `0.00` at `max_deviation` *(e.g., calories, sleep, bedtime)* |
| `scale_linear` | `rating` | `((value - min) / (max - min)) * 10.00` |
| `checklist_ratio` | `checklist` | `(sum(weight_i * done_i) / sum(weight_i)) * 10.00` |
| `range_tiers` *(`ARD-09`)* | `number`, `duration`, `currency`, `rating` | Matches non-overlapping piecewise bracket → configured `rating` on `[scale_min, scale_max]`, normalized to `[0.00, 10.00]` via exact `Decimal` when opted into overall scoring |
| `composite_weighted` | Multi-field trackers | Weighted sum of `2–6` declarative sub-rules above; each `field_key` used at most once; sub-weights **must** sum to `100%` |

### 2.3 Weighted `normalize_active` Daily Score Formula

Let `S` be active opted-in trackers on `record_date` with `data_status IN ('logged', 'partial')` and `weight_t > 0`, and let `ScheduledScored` be all active opted-in trackers scheduled on `record_date` excluding `rest_exempt`:

$$\text{TotalScore} = \frac{\sum_{t \in S} \left(\text{score}_t \times \text{weight}_t\right)}{\sum_{t \in S} \left(10.00 \times \text{weight}_t\right)} \times 100.00$$

$$\text{CoveragePct} = \frac{\sum_{t \in S} \text{weight}_t}{\sum_{t \in \text{ScheduledScored}} \text{weight}_t} \times 100.00$$

- **Valid Day Threshold:** `is_valid_day = (CoveragePct >= user_settings.scoring_min_coverage_pct)` (default `50.00%`, user-editable). When `is_valid_day == false`, `total_score` is stored as `null` and UI displays `In Progress / Insufficient Data`.
- **Worked `v2.0.0` Example:** Three opted-in trackers scheduled (`Study` weight `20`, `Sleep` weight `15`, `Reading` weight `5`; total scheduled weight `40`). `Study` logs `210/240 min` (`8.75`), `Sleep` logs `450 min` (`10.00`), `Reading` is `unlogged` (`missing`). `Active weight = 35`, `CoveragePct = 35 / 40 = 87.50%` (`>= 50%` valid day). `TotalScore = (8.75*20 + 10.00*15) / (10*35) * 100 = 325 / 350 * 100 = 92.86`.

### 2.4 Secondary Separate Indices
- **`Consistency Index (14d)` (`0.00–100.00%`):** Requires `>= 5` valid days in trailing 14 days: `(0.70 * valid_days/14 + 0.30 * max(0, 1 - sigma_14/25)) * 100`.
- **`Output Quality Index` (`0.00–100.00%`, optional):** Computed only from trackers explicitly tagged as output-quality metrics (separate from raw duration/effort and `TotalScore`).

### 2.5 Anti-Double-Counting Guardrails
1. Each tracker may contribute at most **once** to `daily_scores`.
2. Inside `composite_weighted`, each `field_key` may appear in at most **one** sub-rule, and sub-rule weights must sum strictly to `100%`.
3. Enabling `scoring_enabled = true` on a second tracker sharing the same `template_key` or `connector_key` (e.g., two `android_app_usage` trackers) displays an explicit overlap warning before saving.
4. Trackers **cannot** reference another tracker's score (preventing circular inflation).
5. Private Vault restraint signal remains **OFF by default**, explicitly opt-in (`OD-07`), and gated pending `ARD-07` / `R-06`.

### 2.6 Subtle Decoupled Gamification (M5 Live — `gamification_events`)
Gamification rewards consistency and honesty — never mutating `TotalScore` or determining target achievement:
- Daily XP (capped once per logical date, zero on empty reflections or unlogged days): `daily_log` `+10 XP` · `daily_valid` `+15 XP` · `daily_perf` `round(total_score * 0.75)` XP (clamped `0..75`) · `daily_reflect` `+15 XP` · `weekly_reflect` `+40 XP` · `monthly_reflect` `+100 XP`.
- One-time catalog (`22` rewards): `10` Achievements (`ach:*`), `6` Milestones (`ms:*`), and `6` Streak Bonus tiers (`streak_bonus:3..100`).
- Level curve: `XP_for_Level(L) = round(100 * L^1.5)` to advance `L → L + 1`.
- Non-punishing streaks: exempt days (`is_rest_day` / `is_sick_or_travel_day`) bridge cleanly without consuming grace tokens; `1` rolling 7-day grace token bridges a single unlogged non-exempt day.
- Optional pause toggle: `user_settings.gamification_enabled` (`DEFAULT true`); pausing preserves historical ledger intact. Idempotency enforced via `uq_gamification_user_code (user_id, code)` and savepoint-guarded inserts.

---

## 3. Historical Preservation — Formula `v1.0.0` Baseline Specification

> **Immutability Guarantee (`ARD-05` #8):** Formula `v1.0.0` (`"Baseline Objective Rubric v1"`) remains permanently stored in `scoring_formula_versions` (seeded by M1 `0001_initial_core_tables.py`). This section preserves the exact M0/M1 `v1.0.0` baseline specification for auditability and historical reference.

- **Scale:** 10 Equal-Weight Categories × 10 Points = `100` (`OD-08`).
- **`v1.0.0` `data_status` (4 states):** `logged`, `partial`, `rest_exempt`, `missing` (`normalize_active`, `>= 5/10` valid day per `OD-05`; visible `partial` badge per `OD-06`).
- **Approved M0 Decisions (`SC-01`–`SC-06`, 2026-12-21):**
  - `SC-01` (`OD-05`): `normalize_active` (`>= 5/10` valid day).
  - `SC-02` (`OD-06`): Include `partial` immediately with visible `partial` badge.
  - `SC-03` (`OD-07`): Cat 10 Vault restraint signal **OFF by default**, opt-in.
  - `SC-04` (`OD-08`): Equal `10 × 10 = 100` weights in `v1.0.0`.
  - `SC-05` (`OD-08`): Starting targets are editable defaults only, never hardcoded.
  - `SC-06` (`OD-08`): Midnight-crossing study sessions attributed to start `record_date`.

### `v1.0.0` Canonical 10-Category Reference (Archived Starter Mapping)

| # | `v1.0.0` `category_key` | Starter Template Equivalent (`v2.0.0`) | Default Starting Targets (`editable`) | `v1.0.0` Rule Summary |
| :-: | :--- | :--- | :--- | :--- |
| 1 | `study_productivity` | `starter.study_productivity` | 240 min/day, 70% deep work | Volume 4 + Deep Work 2 + Output 2 + Focus 2 |
| 2 | `digital_discipline` | `starter.digital_discipline` | 60m limit, 180m cap, 10m late-night | Distraction 6 + App Limits 2.5 + Late-Night 1.5 |
| 3 | `nutrition` | `starter.nutrition` | 2200 kcal `±10%`, 120g protein, 3000ml water | Protein 3.5 + Calorie Band 3 + Water 2 + Quality 1.5 |
| 4 | `fitness_activity` | `starter.fitness_activity` | 45m workout, 8000 steps | Workout 6 + Steps 4 (`rest_exempt` on rest day) |
| 5 | `sleep_recovery` | `starter.sleep_recovery` | 420–540m sleep, `23:30 ±45m` bedtime | Duration 5 + Regularity 2 + Quality/Recovery 3 |
| 6 | `personal_habits` | `starter.personal_habits` | Core `1.5×`, standard `1.0×` | Weighted completion ratio × 10 |
| 7 | `financial_discipline` | `starter.financial_discipline` | Daily allowance (e.g. ₹300/d) | Daily Budget 5 + Impulse Penalty 3 + MTD Pace 2 |
| 8 | `goal_completion` | `starter.goal_completion` | Up to 5 pinned daily (`p1=2, p2=1.5, p3=1`) | Daily Goal 8 + Weekly Momentum 2 |
| 9 | `time_management` | `starter.time_management` | Plan `<11:00`, `<=2` distractions/hr | Planning 3 + Adherence 4 + Focus Integrity 3 |
| 10 | `self_discipline_consistency` | `starter.self_discipline_reflection` | Orthogonal meta-discipline | Honesty 4 + Reflection 3 + 7d Continuity 3 *(optional opt-in Vault 2.5 variant)* |
