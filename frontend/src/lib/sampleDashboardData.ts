/**
 * Strictly synthetic placeholder fixtures for the M1 Dashboard preview.
 * Contains ZERO real personal data. Replaced by live API data in M4.
 */

export interface SampleCategoryBar {
  key: string;
  label: string;
  score: number | null;
  status: 'logged' | 'partial' | 'missing' | 'rest_exempt';
}

export interface SampleKpiCard {
  id: string;
  label: string;
  value: string;
  subtitle: string;
}

export interface SampleTrendPoint {
  day: string;
  score: number;
}

export const SAMPLE_SCORE = 78.4;
export const SAMPLE_LOGGED_COUNT = 7;

export const SAMPLE_CATEGORIES: SampleCategoryBar[] = [
  { key: 'study_productivity', label: 'Study', score: 8.2, status: 'logged' },
  { key: 'digital_discipline', label: 'Digital', score: 7.5, status: 'logged' },
  { key: 'nutrition', label: 'Nutrition', score: 7.8, status: 'partial' },
  { key: 'fitness_activity', label: 'Fitness', score: null, status: 'rest_exempt' },
  { key: 'sleep_recovery', label: 'Sleep', score: 8.6, status: 'logged' },
  { key: 'personal_habits', label: 'Habits', score: 8.0, status: 'logged' },
  { key: 'financial_discipline', label: 'Finance', score: 7.4, status: 'logged' },
  { key: 'goal_completion', label: 'Goals', score: 7.3, status: 'logged' },
  { key: 'time_management', label: 'Time Mgmt', score: null, status: 'missing' },
  { key: 'self_discipline_consistency', label: 'Discipline', score: null, status: 'missing' },
];

export const SAMPLE_KPI_CARDS: SampleKpiCard[] = [
  { id: 'study', label: 'Study Focus', value: '185 min', subtitle: 'Sample target preview' },
  { id: 'screen', label: 'Distracting Apps', value: '48 min', subtitle: 'Android sync arrives M6' },
  {
    id: 'nutrition',
    label: 'Calories / Protein',
    value: '1,920 / 98g',
    subtitle: 'Partial sample entry',
  },
  { id: 'water', label: 'Hydration', value: '2,250 mL', subtitle: 'Quick log arrives M3' },
  { id: 'spend', label: 'Daily Spend', value: '180.00', subtitle: 'Exact Decimal math (M3)' },
  { id: 'sleep', label: 'Sleep Duration', value: '7h 20m', subtitle: 'Wake-date attribution' },
];

export const SAMPLE_WEEKLY_TREND: SampleTrendPoint[] = [
  { day: 'Mon', score: 71.2 },
  { day: 'Tue', score: 75.0 },
  { day: 'Wed', score: 68.5 },
  { day: 'Thu', score: 80.1 },
  { day: 'Fri', score: 76.8 },
  { day: 'Sat', score: 82.4 },
  { day: 'Sun', score: 78.4 },
];
