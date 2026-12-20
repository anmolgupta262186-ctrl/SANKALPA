from decimal import Decimal

from app.modules.settings.schemas import (
    DigitalDisciplineTargets,
    FinancialDisciplineTargets,
    FitnessActivityTargets,
    GoalCompletionTargets,
    NutritionTargets,
    PersonalHabitsTargets,
    ScoringTargets,
    SelfDisciplineConsistencyTargets,
    SleepRecoveryTargets,
    StudyProductivityTargets,
    TimeManagementTargets,
)


def build_default_targets() -> ScoringTargets:
    """Return initial configurable starter values written ONLY during setup (OD-08).

    Never import these inside domain/scoring calculations — always read from
    persisted user_settings.targets_json.
    """
    return ScoringTargets(
        study_productivity=StudyProductivityTargets(
            study_target_minutes=240,
            deep_work_ratio_target=0.70,
        ),
        digital_discipline=DigitalDisciplineTargets(
            distracting_daily_limit_min=60,
            distracting_hard_cap_min=180,
            late_night_limit_min=10,
        ),
        nutrition=NutritionTargets(
            calories_target=2200,
            calories_tolerance_pct=0.10,
            protein_target_g=120,
            water_target_ml=3000,
            junk_meals_max=0,
        ),
        fitness_activity=FitnessActivityTargets(
            workout_target_minutes=45,
            steps_target=8000,
        ),
        sleep_recovery=SleepRecoveryTargets(
            sleep_target_minutes=450,
            sleep_min_full_minutes=420,
            sleep_max_full_minutes=540,
            target_bedtime_local="23:30",
            bedtime_tolerance_min=45,
        ),
        personal_habits=PersonalHabitsTargets(core_habit_weight=1.5),
        financial_discipline=FinancialDisciplineTargets(
            daily_spend_target=Decimal("300.00"),
        ),
        goal_completion=GoalCompletionTargets(max_pinned_daily_goals=5),
        time_management=TimeManagementTargets(
            morning_plan_cutoff_local="11:00",
            max_distractions_per_hour=2,
        ),
        self_discipline_consistency=SelfDisciplineConsistencyTargets(min_valid_categories=5),
    )
