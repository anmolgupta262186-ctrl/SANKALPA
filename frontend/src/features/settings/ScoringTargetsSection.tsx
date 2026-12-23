import { useState } from 'react';
import { Link } from 'react-router';
import { ChevronDown, ChevronRight } from 'lucide-react';
import { Badge } from '../../components/ui/Badge';
import { Card } from '../../components/ui/Card';
import { Input } from '../../components/ui/Input';
import { Select } from '../../components/ui/Select';
import type { MissingPolicy, ScoringTargets } from '../../lib/apiClient';

interface ScoringTargetsSectionProps {
  formulaVersion: string;
  missingPolicy: MissingPolicy;
  minCoveragePct: string;
  gamificationEnabled: boolean;
  targets: ScoringTargets;
  onPolicyChange: (policy: MissingPolicy) => void;
  onMinCoverageChange: (value: string) => void;
  onGamificationEnabledChange: (enabled: boolean) => void;
  onTargetsChange: (next: ScoringTargets) => void;
}

export function ScoringTargetsSection({
  formulaVersion,
  missingPolicy,
  minCoveragePct,
  gamificationEnabled,
  targets,
  onPolicyChange,
  onMinCoverageChange,
  onGamificationEnabledChange,
  onTargetsChange,
}: ScoringTargetsSectionProps) {
  const [legacyOpen, setLegacyOpen] = useState(false);

  return (
    <Card className="flex flex-col gap-5">
      <div className="flex flex-wrap items-start justify-between gap-3">
        <div>
          <h2 className="text-text-primary text-[15px] font-semibold">Scoring Policy</h2>
          <p className="text-text-muted mt-0.5 text-xs">
            Configurable Scoring v2.0.0 is active. Formula v1.0.0 stays preserved historically
            (ARD-05). Manage versions and rules in{' '}
            <Link to="/scoring" className="text-accent-hover hover:underline">
              Scoring Studio
            </Link>
            .
          </p>
        </div>
        <Badge tone="accent">Formula {formulaVersion}</Badge>
      </div>

      <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 max-w-2xl">
        <Select
          label="Missing-data policy"
          value={missingPolicy}
          onChange={(e) => onPolicyChange(e.target.value as MissingPolicy)}
          hint="Approved default: normalize_active (OD-05)"
        >
          <option value="normalize_active">normalize_active (recommended)</option>
          <option value="neutral_baseline">neutral_baseline (5.0 / 10)</option>
          <option value="zero_unlogged">zero_unlogged (strictest)</option>
        </Select>
        <Input
          label="Minimum coverage % for valid day"
          type="text"
          inputMode="decimal"
          className="metric-value"
          value={minCoveragePct}
          onChange={(e) => onMinCoverageChange(e.target.value)}
          hint="0.00–100.00% (default 50.00% per ARD-05)"
        />
      </div>

      <label className="bg-surface-elevated border-border-subtle flex max-w-2xl cursor-pointer items-center justify-between gap-4 rounded-[var(--radius-sm)] border px-4 py-3 text-xs">
        <div>
          <p className="text-text-primary font-medium">Enable XP, Levels & Achievements</p>
          <p className="text-text-muted mt-0.5 text-[11px]">
            Decoupled from Daily Performance Score. Turning this off pauses new rewards while
            preserving your historical XP ledger.
          </p>
        </div>
        <input
          type="checkbox"
          aria-label="Enable XP, Levels & Achievements"
          checked={gamificationEnabled}
          onChange={(e) => onGamificationEnabledChange(e.target.checked)}
          className="accent-accent h-4 w-4 shrink-0"
        />
      </label>

      <div className="border-border-subtle overflow-hidden rounded-[var(--radius-sm)] border">
        <button
          type="button"
          onClick={() => setLegacyOpen((prev) => !prev)}
          aria-expanded={legacyOpen}
          className="bg-surface-elevated hover:bg-surface-hover flex w-full items-center justify-between px-4 py-3 text-left transition-colors"
        >
          <div className="flex items-center gap-2">
            {legacyOpen ? (
              <ChevronDown className="text-text-muted h-4 w-4" aria-hidden="true" />
            ) : (
              <ChevronRight className="text-text-muted h-4 w-4" aria-hidden="true" />
            )}
            <span className="text-text-primary text-xs font-semibold">
              Legacy v1.0.0 / Starter Default Targets
            </span>
          </div>
          <span className="text-text-muted text-[11px]">
            Backward-compatible targets_json (OD-08)
          </span>
        </button>

        {legacyOpen && (
          <div className="border-border-subtle grid grid-cols-1 gap-4 border-t p-4 md:grid-cols-2">
            <div className="bg-surface-elevated border-border-subtle flex flex-col gap-3 rounded-[var(--radius-sm)] border p-4">
              <p className="text-text-primary text-xs font-semibold">1. Study & Productivity</p>
              <div className="grid grid-cols-2 gap-3">
                <Input
                  label="Target (min/day)"
                  type="number"
                  min={15}
                  max={960}
                  className="metric-value"
                  value={targets.study_productivity.study_target_minutes}
                  onChange={(e) =>
                    onTargetsChange({
                      ...targets,
                      study_productivity: {
                        ...targets.study_productivity,
                        study_target_minutes: Number(e.target.value),
                      },
                    })
                  }
                />
                <Input
                  label="Deep-work ratio"
                  type="number"
                  step={0.05}
                  min={0.1}
                  max={1}
                  className="metric-value"
                  value={targets.study_productivity.deep_work_ratio_target}
                  onChange={(e) =>
                    onTargetsChange({
                      ...targets,
                      study_productivity: {
                        ...targets.study_productivity,
                        deep_work_ratio_target: Number(e.target.value),
                      },
                    })
                  }
                />
              </div>
            </div>

            <div className="bg-surface-elevated border-border-subtle flex flex-col gap-3 rounded-[var(--radius-sm)] border p-4">
              <p className="text-text-primary text-xs font-semibold">2. Digital Discipline</p>
              <div className="grid grid-cols-3 gap-2.5">
                <Input
                  label="Limit (m)"
                  type="number"
                  min={0}
                  max={720}
                  className="metric-value"
                  value={targets.digital_discipline.distracting_daily_limit_min}
                  onChange={(e) =>
                    onTargetsChange({
                      ...targets,
                      digital_discipline: {
                        ...targets.digital_discipline,
                        distracting_daily_limit_min: Number(e.target.value),
                      },
                    })
                  }
                />
                <Input
                  label="Cap (m)"
                  type="number"
                  min={15}
                  max={1440}
                  className="metric-value"
                  value={targets.digital_discipline.distracting_hard_cap_min}
                  onChange={(e) =>
                    onTargetsChange({
                      ...targets,
                      digital_discipline: {
                        ...targets.digital_discipline,
                        distracting_hard_cap_min: Number(e.target.value),
                      },
                    })
                  }
                />
                <Input
                  label="Late (m)"
                  type="number"
                  min={0}
                  max={240}
                  className="metric-value"
                  value={targets.digital_discipline.late_night_limit_min}
                  onChange={(e) =>
                    onTargetsChange({
                      ...targets,
                      digital_discipline: {
                        ...targets.digital_discipline,
                        late_night_limit_min: Number(e.target.value),
                      },
                    })
                  }
                />
              </div>
            </div>

            <div className="bg-surface-elevated border-border-subtle flex flex-col gap-3 rounded-[var(--radius-sm)] border p-4 md:col-span-2">
              <p className="text-text-primary text-xs font-semibold">3. Nutrition</p>
              <div className="grid grid-cols-2 gap-3 sm:grid-cols-5">
                <Input
                  label="Calories (kcal)"
                  type="number"
                  min={800}
                  max={8000}
                  className="metric-value"
                  value={targets.nutrition.calories_target}
                  onChange={(e) =>
                    onTargetsChange({
                      ...targets,
                      nutrition: { ...targets.nutrition, calories_target: Number(e.target.value) },
                    })
                  }
                />
                <Input
                  label="Tolerance (0–0.5)"
                  type="number"
                  step={0.01}
                  min={0.02}
                  max={0.5}
                  className="metric-value"
                  value={targets.nutrition.calories_tolerance_pct}
                  onChange={(e) =>
                    onTargetsChange({
                      ...targets,
                      nutrition: {
                        ...targets.nutrition,
                        calories_tolerance_pct: Number(e.target.value),
                      },
                    })
                  }
                />
                <Input
                  label="Protein (g)"
                  type="number"
                  min={20}
                  max={400}
                  className="metric-value"
                  value={targets.nutrition.protein_target_g}
                  onChange={(e) =>
                    onTargetsChange({
                      ...targets,
                      nutrition: { ...targets.nutrition, protein_target_g: Number(e.target.value) },
                    })
                  }
                />
                <Input
                  label="Water (mL)"
                  type="number"
                  min={500}
                  max={10000}
                  className="metric-value"
                  value={targets.nutrition.water_target_ml}
                  onChange={(e) =>
                    onTargetsChange({
                      ...targets,
                      nutrition: { ...targets.nutrition, water_target_ml: Number(e.target.value) },
                    })
                  }
                />
                <Input
                  label="Max junk meals"
                  type="number"
                  min={0}
                  max={10}
                  className="metric-value"
                  value={targets.nutrition.junk_meals_max}
                  onChange={(e) =>
                    onTargetsChange({
                      ...targets,
                      nutrition: { ...targets.nutrition, junk_meals_max: Number(e.target.value) },
                    })
                  }
                />
              </div>
            </div>

            <div className="bg-surface-elevated border-border-subtle flex flex-col gap-3 rounded-[var(--radius-sm)] border p-4">
              <p className="text-text-primary text-xs font-semibold">4. Fitness & Activity</p>
              <div className="grid grid-cols-2 gap-3">
                <Input
                  label="Workout (min)"
                  type="number"
                  min={10}
                  max={300}
                  className="metric-value"
                  value={targets.fitness_activity.workout_target_minutes}
                  onChange={(e) =>
                    onTargetsChange({
                      ...targets,
                      fitness_activity: {
                        ...targets.fitness_activity,
                        workout_target_minutes: Number(e.target.value),
                      },
                    })
                  }
                />
                <Input
                  label="Steps/day"
                  type="number"
                  min={1000}
                  max={50000}
                  className="metric-value"
                  value={targets.fitness_activity.steps_target}
                  onChange={(e) =>
                    onTargetsChange({
                      ...targets,
                      fitness_activity: {
                        ...targets.fitness_activity,
                        steps_target: Number(e.target.value),
                      },
                    })
                  }
                />
              </div>
            </div>

            <div className="bg-surface-elevated border-border-subtle flex flex-col gap-3 rounded-[var(--radius-sm)] border p-4">
              <p className="text-text-primary text-xs font-semibold">5. Sleep & Recovery</p>
              <div className="grid grid-cols-2 gap-3 sm:grid-cols-3">
                <Input
                  label="Target (min)"
                  type="number"
                  min={240}
                  max={720}
                  className="metric-value"
                  value={targets.sleep_recovery.sleep_target_minutes}
                  onChange={(e) =>
                    onTargetsChange({
                      ...targets,
                      sleep_recovery: {
                        ...targets.sleep_recovery,
                        sleep_target_minutes: Number(e.target.value),
                      },
                    })
                  }
                />
                <Input
                  label="Min full (m)"
                  type="number"
                  min={240}
                  max={720}
                  className="metric-value"
                  value={targets.sleep_recovery.sleep_min_full_minutes}
                  onChange={(e) =>
                    onTargetsChange({
                      ...targets,
                      sleep_recovery: {
                        ...targets.sleep_recovery,
                        sleep_min_full_minutes: Number(e.target.value),
                      },
                    })
                  }
                />
                <Input
                  label="Max full (m)"
                  type="number"
                  min={300}
                  max={840}
                  className="metric-value"
                  value={targets.sleep_recovery.sleep_max_full_minutes}
                  onChange={(e) =>
                    onTargetsChange({
                      ...targets,
                      sleep_recovery: {
                        ...targets.sleep_recovery,
                        sleep_max_full_minutes: Number(e.target.value),
                      },
                    })
                  }
                />
                <Input
                  label="Bedtime (HH:MM)"
                  type="text"
                  className="metric-value"
                  value={targets.sleep_recovery.target_bedtime_local}
                  onChange={(e) =>
                    onTargetsChange({
                      ...targets,
                      sleep_recovery: {
                        ...targets.sleep_recovery,
                        target_bedtime_local: e.target.value,
                      },
                    })
                  }
                />
                <Input
                  label="Tolerance (m)"
                  type="number"
                  min={5}
                  max={180}
                  className="metric-value"
                  value={targets.sleep_recovery.bedtime_tolerance_min}
                  onChange={(e) =>
                    onTargetsChange({
                      ...targets,
                      sleep_recovery: {
                        ...targets.sleep_recovery,
                        bedtime_tolerance_min: Number(e.target.value),
                      },
                    })
                  }
                />
              </div>
            </div>

            <div className="bg-surface-elevated border-border-subtle flex flex-col gap-3 rounded-[var(--radius-sm)] border p-4">
              <p className="text-text-primary text-xs font-semibold">6. Personal Habits</p>
              <Input
                label="Core habit weight multiplier"
                type="number"
                step={0.1}
                min={1}
                max={3}
                className="metric-value"
                value={targets.personal_habits.core_habit_weight}
                onChange={(e) =>
                  onTargetsChange({
                    ...targets,
                    personal_habits: { core_habit_weight: Number(e.target.value) },
                  })
                }
              />
            </div>

            <div className="bg-surface-elevated border-border-subtle flex flex-col gap-3 rounded-[var(--radius-sm)] border p-4">
              <p className="text-text-primary text-xs font-semibold">7. Financial Discipline</p>
              <Input
                label="Daily spend target (Decimal)"
                type="text"
                inputMode="decimal"
                className="metric-value"
                value={targets.financial_discipline.daily_spend_target}
                onChange={(e) =>
                  onTargetsChange({
                    ...targets,
                    financial_discipline: { daily_spend_target: e.target.value },
                  })
                }
              />
            </div>

            <div className="bg-surface-elevated border-border-subtle flex flex-col gap-3 rounded-[var(--radius-sm)] border p-4">
              <p className="text-text-primary text-xs font-semibold">8. Goal Completion</p>
              <Input
                label="Max pinned daily goals"
                type="number"
                min={1}
                max={10}
                className="metric-value"
                value={targets.goal_completion.max_pinned_daily_goals}
                onChange={(e) =>
                  onTargetsChange({
                    ...targets,
                    goal_completion: { max_pinned_daily_goals: Number(e.target.value) },
                  })
                }
              />
            </div>

            <div className="bg-surface-elevated border-border-subtle flex flex-col gap-3 rounded-[var(--radius-sm)] border p-4">
              <p className="text-text-primary text-xs font-semibold">9. Time Management</p>
              <div className="grid grid-cols-2 gap-3">
                <Input
                  label="Plan cutoff (HH:MM)"
                  type="text"
                  className="metric-value"
                  value={targets.time_management.morning_plan_cutoff_local}
                  onChange={(e) =>
                    onTargetsChange({
                      ...targets,
                      time_management: {
                        ...targets.time_management,
                        morning_plan_cutoff_local: e.target.value,
                      },
                    })
                  }
                />
                <Input
                  label="Max distractions/hr"
                  type="number"
                  min={0}
                  max={20}
                  className="metric-value"
                  value={targets.time_management.max_distractions_per_hour}
                  onChange={(e) =>
                    onTargetsChange({
                      ...targets,
                      time_management: {
                        ...targets.time_management,
                        max_distractions_per_hour: Number(e.target.value),
                      },
                    })
                  }
                />
              </div>
            </div>

            <div className="bg-surface-elevated border-border-subtle flex flex-col gap-3 rounded-[var(--radius-sm)] border p-4 md:col-span-2">
              <p className="text-text-primary text-xs font-semibold">
                10. Self-Discipline & Consistency
              </p>
              <div className="max-w-xs">
                <Input
                  label="Min active categories for valid day"
                  type="number"
                  min={1}
                  max={10}
                  className="metric-value"
                  value={targets.self_discipline_consistency.min_valid_categories}
                  onChange={(e) =>
                    onTargetsChange({
                      ...targets,
                      self_discipline_consistency: {
                        min_valid_categories: Number(e.target.value),
                      },
                    })
                  }
                />
              </div>
            </div>
          </div>
        )}
      </div>
    </Card>
  );
}
