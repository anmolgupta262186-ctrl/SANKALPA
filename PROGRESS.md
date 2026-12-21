# PROGRESS.md — SANKALPA Project Status & Decision Log

> **Project:** SANKALPA (संकल्प) — Personal Discipline & Performance Intelligence Platform  
> **Active State:** **M1 Product UX Gap Audit Complete · Proposed Amendments `ARD-09`–`ARD-12` Pending User Approval (Design/Docs Only — ZERO code changed)**  
> **M0 Checkpoint:** `af0b0e825ce7cf4af3ffb70a5acf8bc62cc6ec4b` (tag `m0-complete` on `master`)  
> **M1 Branch:** `milestone/m1-foundation` at `8f21e00` — **NOT yet merged or tagged `m1-complete` per modified `ARD-08`**  
> **Last Updated:** 2026-12-21

---

## 1. Milestone Tracker

| Milestone | Title | Status | Notes |
| :---: | :--- | :--- | :--- |
| **M0** | Research & architecture | **Completed (`m0-complete`)** | Committed at `af0b0e8`, tagged `m0-complete` on `master` |
| **M1** | Project foundation & core app | **Implemented on Branch (`8f21e00`) — Pending `ARD-08` Gate** | Includes security hardening (`837a846`) & Web Locks refresh (`8f21e00`). **Pending manual browser verification, issue fixes, git verification & final M1 readiness report. DO NOT merge/tag yet.** |
| **M2** | Core platform engine (`0002`, 10 tables) | **Corrected Design — Pending Approval** | Revised [M2_PLAN.md](file:///home/anmol-gupta/Projects/SANKALPA/M2_PLAN.md): Add Tracker + Create Workspace, `range_tiers` Rating Engine, Manual Calendar Marks/Monthly/Daily, Private Trackers, Settings sticky Save/Discard, nav cleanup *(Vault gated on `ARD-07` / `R-06`)* |
| **M3** | Full calendar suite & dashboard widgets | Not Started | 52–53w Yearly GitHub Heatmap, Weekly Matrix, interactive `sm`/`md`/`lg` widgets, dynamic `Cmd/Ctrl+K` (excludes private/Vault) |
| **M4** | Scoring `v2.0.0` & reflections (`0003`) | Not Started | `ARD-05` 8 conditions, configurable coverage, `v1.0.0` preserved, core reflections |
| **M5** | Analytics & intelligence (`0004`) | Not Started | Trends, comparisons, Pearson `r` (`n >= 14`), XP/streaks |
| **M6** | Android companion & telemetry (`0005`) | Not Started | Kotlin `minSdk 29`, sideloaded APK (`OD-04`), Tailscale HTTPS (`OD-03`), `connector_key` |
| **M7** | Notifications, PWA offline & sync | Not Started | WorkManager, IndexedDB outbox (`client_entry_id`), quiet-hours reminders |
| **M8** | Security, backups, E2E & release `v1.0.0` | Not Started | `sqlite3.backup()`, portable export, Playwright E2E, PG 16+ dry-run |
| **Gate** | Private Vault (`000x_private_vault`) | **Gated (`ARD-07` / `R-06`)** | Blocked until separate `gocryptfs`/encrypted-storage evaluation is approved |

---

## 2. Canonical Documentation Set (Revised 2026-12-21)

| Document | Status | Summary |
| :--- | :---: | :--- |
| [AGENTS.md](file:///home/anmol-gupta/Projects/SANKALPA/AGENTS.md) | Updated | Platform v2.0 layout, declarative/validation rules, cross-FK isolation, `ARD-08` gate |
| [PRODUCT_ARCHITECTURE_REVISION.md](file:///home/anmol-gupta/Projects/SANKALPA/PRODUCT_ARCHITECTURE_REVISION.md) | Updated | Approved `ARD-01`–`ARD-08` + §14 M1 UX Gap Audit & Proposed `ARD-09`–`ARD-12` |
| [SPEC.md](file:///home/anmol-gupta/Projects/SANKALPA/SPEC.md) | Updated | Platform v2.0 (`P01`–`P11`), `US-P1`–`US-P16`, `range_tiers`, manual marks, private trackers, Settings UX |
| [ARCHITECTURE.md](file:///home/anmol-gupta/Projects/SANKALPA/ARCHITECTURE.md) | Updated | Preserved research (A–E), 6 core mechanisms (incl. Rating Engine & Private Tracker isolation/redaction), API map |
| [DATABASE.md](file:///home/anmol-gupta/Projects/SANKALPA/DATABASE.md) | Updated | Schema v2.1.0-proposed (**24 tables**, `0002` = 10 tables), `calendar_status_presets`, `calendar_day_marks`, extended `trackers`/`tracker_daily_summaries` |
| [SCORING.md](file:///home/anmol-gupta/Projects/SANKALPA/SCORING.md) | Updated | Two-layer rating vs scoring (`ARD-09`), 8th rule `range_tiers` + worked Screen Time example, `v1.0.0` preserved |
| [UI_UX.md](file:///home/anmol-gupta/Projects/SANKALPA/UI_UX.md) | Updated | Zero hardcoded domain nav, Add Tracker vs Create Workspace, Calendar-first, Private Trackers, Settings sticky Save/Discard |
| [PLANS.md](file:///home/anmol-gupta/Projects/SANKALPA/PLANS.md) | Updated | Revised M2 vs M3 split (`ARD-12`), `ARD-08`/`ARD-07` gates, risk register (`R-01`–`R-16`) |
| [PROGRESS.md](file:///home/anmol-gupta/Projects/SANKALPA/PROGRESS.md) | Updated | Current status, approved `ARD-01`–`ARD-08`, proposed `ARD-09`–`ARD-12`, M1 gate, next steps |
| [M1_PLAN.md](file:///home/anmol-gupta/Projects/SANKALPA/M1_PLAN.md) | Preserved | Executed M1 foundation checkpoint reference (unmodified) |
| [M2_PLAN.md](file:///home/anmol-gupta/Projects/SANKALPA/M2_PLAN.md) | **Updated** | Corrected 7-stage M2 plan (design-only; 10-table `0002`, rating engine, manual calendar, private trackers, Settings, nav cleanup, test matrix) |

---

## 3. Approved ARD Decisions Log (`ARD-01`–`ARD-08`, Approved 2026-12-21)

| ID | Decision | Status | Key Terms / Conditions |
| :--- | :--- | :---: | :--- |
| **ARD-01** | Hybrid Relational Core + Typed JSON Entry Payload + Materialized `tracker_daily_summaries` | **Approved** | Summaries deterministically rebuildable from canonical records |
| **ARD-02** | All 10 proposed core field types for v1.0 | **Approved** | `boolean`, `number`, `duration`, `rating`, `checklist`, `text`, `select`, `multi_select`, `currency`, `time_of_day` |
| **ARD-03** | Workspaces → Categories → optional 1-level Subcategories | **Approved** | Max depth 1, cycle-free, reserved core-slug protection |
| **ARD-04** | Daily Reflection core; Goals optional Starter Template | **Approved** | Reflection on `/daily/:date`; Goals in `starter.goal_completion` |
| **ARD-05** | Configurable Scoring `v2.0.0` | **Approved w/ Conditions** | (1) Independent tracking/calendar/scoring; (2) missing ≠ failure; (3) configurable `scoring_min_coverage_pct`; (4) immutable snapshots & versions; (5) optional opt-in participation; (6) anti-double-counting; (7) declarative rules only (zero `eval()`/user code); (8) `v1.0.0` historically preserved |
| **ARD-06** | Dashboard customization | **Approved** | Add/remove/pin/reorder + responsive `sm`/`md`/`lg` presets (`dashboard_widgets`) |
| **ARD-07** | Private Vault gating | **Approved** | Remains gated on separate encrypted-storage evaluation (`gocryptfs` or equivalent per `R-06`) |
| **ARD-08** | M1 release & Git sequence | **Approved (Modified)** | **Do NOT merge M1 or tag `m1-complete` yet.** Complete manual browser verification → fix issues → verify working tree & branch history → present final M1 readiness report → wait for explicit user approval |

### Proposed ARD Amendments (`ARD-09`–`ARD-12` — Pending User Approval, 2026-12-21)

| ID | Amendment | Status | Key Terms |
| :--- | :--- | :---: | :--- |
| **ARD-09** | Per-Tracker Rating Engine & `range_tiers` | **Proposed — Pending Approval** | Independent `rating_enabled`/`rating_config_json`, 8th declarative rule `range_tiers`, configurable `scale_min`/`scale_max`, overlap/gap validation, `NULL` missing data, `rating_explanation_json`, `POST /trackers/rating-preview` |
| **ARD-10** | Manual Calendar Date Marking & Status Presets | **Proposed — Pending Approval** | Adds `calendar_status_presets` & `calendar_day_marks` (`0002` → 10 tables; total 24), zero-tracker overall marks, snapshots, notes, `unlogged` vs `missed` |
| **ARD-11** | Private User-Created Trackers | **Proposed — Pending Approval** | `trackers.visibility='private'` (distinct from gated Vault `ARD-07`), default-excluded from lists/Overall Calendar/Dashboard(`422`)/`Cmd/Ctrl+K`/Analytics/Exports, separate calendar, log/error redaction, `R-06` ext4 notice |
| **ARD-12** | M2/M3 Split, Nav Cleanup & Settings Redesign | **Proposed — Pending Approval** | Retires M1 hardcoded domain routes; distinct `+ Add Tracker` vs `+ Create Workspace`; Settings sticky Save/Discard + backward-compatible collapsible legacy `targets_json`; M2 gets Month+Daily+Manual Marks, M3 gets Year Heatmap+Weekly Matrix+Widget Grid+dynamic `Cmd/Ctrl+K` |

> [!NOTE]
> **Preserved Draft Inconsistency (Unresolved):** `AGENTS.md` (§2) and `PRODUCT_ARCHITECTURE_REVISION.md` (§11.2) reference the approved 22-table `ARD-01` baseline, whereas `DATABASE.md` (`v2.1.0-proposed`) and `PRODUCT_ARCHITECTURE_REVISION.md` (§14) reference 24 tables assuming proposed `ARD-10`. This discrepancy is intentionally preserved without silent resolution and requires explicit reconciliation when `ARD-09`–`ARD-12` are reviewed. Preserving these drafts in Git does **not** constitute user approval of `ARD-09`–`ARD-12`.

### 10 Additional Architectural Requirements Tracked
1. `tracker_fields` validate every entry payload. · 2. Archived trackers/fields preserve history. · 3. User-customizable calendar status labels & colors. · 4. Individual & overall calendar views. · 5. Blank workspace or optional templates on start. · 6. User-created modules separate from Core System. · 7. DB + API ownership/isolation enforcement. · 8. Minimal complexity with SQLite initial DB. · 9. Rebuildable materialized daily summaries. · 10. Future Android tracking & sync without schema redesign.

---

## 4. Preserved M0 Decisions (`OD-01`–`OD-09`, Approved 2026-12-21)

| ID | Area | Approved Decision |
| :---: | :--- | :--- |
| **OD-01** | Environment | **Python `3.12`** pinned via `uv` (`.python-version`) |
| **OD-02** | Security | `R-06` amendment: host `ext4` preserved, `0o700`/`0o600` OS perms (not encryption at rest), **no `sqlcipher3`**, Vault gated on `gocryptfs`/equivalent (`ARD-07`) + AES-256-GCM |
| **OD-03** | Sync Transport | **Tailscale HTTPS** for Android-to-laptop sync |
| **OD-04** | Android Distro | **Personal sideloaded APK** (`minSdk = 29`) for v1.0 |
| **OD-05** | Missing Data | **`normalize_active`** default (`missing` never defaults to `0`) |
| **OD-06** | Partial Inputs | Include `partial` immediately with a **visible `partial` badge** |
| **OD-07** | Vault Signal | Anonymized restraint signal **OFF by default**, opt-in in `/settings` |
| **OD-08** | Targets & History | Editable configurable targets (zero hardcoding); formula versioning preserved; midnight study → start date |
| **OD-09** | UI Theme | **Dark-only Obsidian theme** for v1.0 (tokenized for future light theme) |

---

## 5. M1 Status Checklist (Branch `milestone/m1-foundation` @ `8f21e00`)

- [x] Branch created from `m0-complete` (`af0b0e8`).
- [x] Stages 1–5 implemented (`a4c4db3`, `b04c11b`, `e2263bb`, `b2886e9`, `c718c86`, `c11cc07`).
- [x] Post-Stage-6 security hardening (`837a846`: `SEC-M1`, `SEC-L1`–`SEC-L4`).
- [x] Cross-tab refresh coordination via Web Locks (`8f21e00`).
- [ ] **Pending (`ARD-08`):** Manual browser verification of M1 (setup, login, reload, cross-tab refresh, settings persistence, logout, responsive shell).
- [ ] **Pending (`ARD-08`):** Resolve any issues discovered during manual verification.
- [ ] **Pending (`ARD-08`):** Verify working tree and branch history.
- [ ] **Pending (`ARD-08`):** Present final M1 readiness report & **wait for explicit user approval** before merging to `master` or tagging `m1-complete`.

---

## 6. Next Steps

1. **Await User Approval** on the M1 UX Gap Audit findings, proposed amendments **`ARD-09`–`ARD-12`**, open decisions, and corrected [M2_PLAN.md](file:///home/anmol-gupta/Projects/SANKALPA/M2_PLAN.md) (no code changes yet).
2. **M1 Gate (`ARD-08`):** Complete pending manual browser verification of M1, fix any issues, verify working tree & branch history, present final M1 readiness report, and wait for explicit merge/tag approval.
3. **Vault Gate (`ARD-07` / `R-06`):** Conduct separate `gocryptfs`/encrypted-storage evaluation before designing `000x_private_vault`.
4. **Begin M2:** Only after approvals, branch `milestone/m2-platform-core` and execute Stages 1–7 of [M2_PLAN.md](file:///home/anmol-gupta/Projects/SANKALPA/M2_PLAN.md).
