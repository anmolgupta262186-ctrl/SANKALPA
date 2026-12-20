import type { LucideIcon } from 'lucide-react';
import {
  BarChart3,
  BookOpen,
  CalendarCheck,
  CheckSquare,
  Dumbbell,
  LayoutDashboard,
  Settings,
  Smartphone,
  Target,
  Utensils,
  Wallet,
} from 'lucide-react';

export type NavGroup = 'Core' | 'Trackers' | 'System';

export interface RouteMeta {
  path: string;
  label: string;
  group: NavGroup;
  icon: LucideIcon;
  milestone: string;
  description: string;
  plannedCapabilities: string[];
  mobilePrimary?: boolean;
}

export const APP_ROUTES: RouteMeta[] = [
  {
    path: '/',
    label: 'Dashboard',
    group: 'Core',
    icon: LayoutDashboard,
    milestone: 'M1 Preview / M4 Live',
    description: 'Calm Command Centre summarizing today’s score, coverage, goals, and key KPIs.',
    plannedCapabilities: ['Daily Score Ring', 'Pinned focus goals', '6 key KPI tiles'],
    mobilePrimary: true,
  },
  {
    path: '/daily',
    label: 'Daily',
    group: 'Core',
    icon: CalendarCheck,
    milestone: 'M4',
    description:
      'Date-scoped breakdown of all 10 categories alongside the daily reflection editor.',
    plannedCapabilities: [
      '10 category score cards with provenance',
      'Visible partial badges (OD-06)',
      'Structured reflection & honesty check',
    ],
  },
  {
    path: '/goals',
    label: 'Goals',
    group: 'Core',
    icon: Target,
    milestone: 'M2',
    description: 'Four-horizon goal planning connecting long-term direction to daily execution.',
    plannedCapabilities: [
      'Daily, weekly, monthly, and long-term goals',
      'Parent-child goal hierarchy',
      'Progress logs & daily pinning',
    ],
  },
  {
    path: '/analytics',
    label: 'Analytics',
    group: 'Core',
    icon: BarChart3,
    milestone: 'M5',
    description: 'Long-range trends, period comparisons, correlations, and periodic reviews.',
    plannedCapabilities: [
      '7/30/90-day trend lines with honest gaps',
      '10-axis radar period comparisons',
      'Pearson r explorer (n >= 14 guard)',
    ],
    mobilePrimary: true,
  },
  {
    path: '/study',
    label: 'Study',
    group: 'Trackers',
    icon: BookOpen,
    milestone: 'M2',
    description: 'Deep-work timer, subject breakdowns, DSA accuracy tracking, and revision queue.',
    plannedCapabilities: [
      'Reload-safe focus timer',
      'DSA clean/hint/unsolved accuracy',
      'Overdue revision scheduling',
    ],
    mobilePrimary: true,
  },
  {
    path: '/screen-time',
    label: 'Screen Time',
    group: 'Trackers',
    icon: Smartphone,
    milestone: 'M6',
    description: 'Objective Android UsageStatsManager telemetry synced via Tailscale HTTPS.',
    plannedCapabilities: [
      'App classification & daily limits',
      'Stale-sync indicator (>24h)',
      'Manual fallback logging',
    ],
  },
  {
    path: '/nutrition',
    label: 'Nutrition',
    group: 'Trackers',
    icon: Utensils,
    milestone: 'M3',
    description: 'Fast meal logging with reusable templates, macro bands, and one-tap hydration.',
    plannedCapabilities: [
      'Meal templates for 2-tap repeat entry',
      'Quick +250ml / +500ml / +1L water logs',
      'Calories ±10% tolerance band',
    ],
  },
  {
    path: '/fitness',
    label: 'Fitness',
    group: 'Trackers',
    icon: Dumbbell,
    milestone: 'M3',
    description: 'Workouts, wake-date sleep tracking, body metrics, and rest-day exemptions.',
    plannedCapabilities: [
      'Structured sets/reps/load logging',
      'Midnight-safe sleep duration math',
      '7-day rolling weight average',
    ],
  },
  {
    path: '/finance',
    label: 'Finance',
    group: 'Trackers',
    icon: Wallet,
    milestone: 'M3',
    description: 'Exact-Decimal expense tracking, monthly budgets, and zero-spend confirmation.',
    plannedCapabilities: [
      'Need / want / impulse tagging',
      'Monthly burn-rate warnings (80%/100%)',
      'Explicit zero-spend day confirmation',
    ],
  },
  {
    path: '/habits',
    label: 'Habits',
    group: 'Trackers',
    icon: CheckSquare,
    milestone: 'M2',
    description:
      'Build/avoid habit tracking with Habit Strength %. Encrypted Private Vault stays isolated and deferred pending storage security validation.',
    plannedCapabilities: [
      'One-tap daily completions',
      '30-day habit matrix',
      'Soft-archive history preservation',
    ],
    mobilePrimary: true,
  },
  {
    path: '/settings',
    label: 'Settings',
    group: 'System',
    icon: Settings,
    milestone: 'M1 Live',
    description:
      'Profile, editable scoring targets for all 10 categories, and privacy preferences.',
    plannedCapabilities: [
      'Editable targets (zero hardcoding)',
      'Formula version v1.0.0 viewer',
      'Privacy controls (Vault signal OFF by default)',
    ],
  },
];

export const NAV_GROUPS: NavGroup[] = ['Core', 'Trackers', 'System'];

export function getRouteMeta(pathname: string): RouteMeta | undefined {
  if (pathname === '/') {
    return APP_ROUTES[0];
  }
  if (pathname.startsWith('/daily/')) {
    return APP_ROUTES.find((r) => r.path === '/daily');
  }
  return APP_ROUTES.find((r) => r.path !== '/' && pathname.startsWith(r.path));
}
