import type { LucideIcon } from 'lucide-react';
import {
  BarChart3,
  Calendar,
  CalendarCheck,
  Gauge,
  LayoutDashboard,
  Layers,
  Radio,
  Settings,
} from 'lucide-react';

export type NavGroup = 'Core System' | 'System';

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

export const LEGACY_REDIRECT_ROUTES = [
  '/study',
  '/screen-time',
  '/nutrition',
  '/fitness',
  '/finance',
  '/habits',
  '/goals',
] as const;

export const APP_ROUTES: RouteMeta[] = [
  {
    path: '/',
    label: 'Dashboard',
    group: 'Core System',
    icon: LayoutDashboard,
    milestone: 'Live',
    description: 'Calm Command Centre with live Scoring v2.0.0, Analytics trends, and Progression.',
    plannedCapabilities: [
      'Onboarding & quick actions',
      'Live Score Ring & Trend widget',
      'Level, XP & Streak widget',
    ],
    mobilePrimary: true,
  },
  {
    path: '/daily',
    label: 'Daily',
    group: 'Core System',
    icon: CalendarCheck,
    milestone: 'Live',
    description:
      'Date-scoped inspector for day flags, overall marks, tracker logs, ratings, and reflections.',
    plannedCapabilities: [
      'Day flags & manual mark',
      'Tracker summaries & ratings',
      'Daily reflections',
    ],
  },
  {
    path: '/calendar',
    label: 'Calendar',
    group: 'Core System',
    icon: Calendar,
    milestone: 'Live',
    description: 'Calendar-first Month, Year heatmap, and Week matrix with custom presets.',
    plannedCapabilities: [
      'Monthly view & quick-mark popover',
      'Overall vs per-tracker switcher',
      'Year heatmap & Week matrix',
    ],
    mobilePrimary: true,
  },
  {
    path: '/trackers',
    label: 'Tracker Studio',
    group: 'Core System',
    icon: Layers,
    milestone: 'Live',
    description:
      'Create and manage custom trackers, starter templates, private trackers, and archive.',
    plannedCapabilities: [
      'All 10 field types',
      'Yes/No & Manual Input modes',
      '10 Starter Templates',
    ],
  },
  {
    path: '/scoring',
    label: 'Scoring',
    group: 'Core System',
    icon: Gauge,
    milestone: 'Live',
    description:
      'Configurable Scoring v2.0.0 breakdown, per-tracker rules, formula versions, and safe recalculation.',
    plannedCapabilities: [
      '8 declarative scoring rules',
      'Immutable formula snapshots',
      'Coverage & partial-data transparency',
    ],
  },
  {
    path: '/analytics',
    label: 'Analytics',
    group: 'Core System',
    icon: BarChart3,
    milestone: 'Live',
    description:
      'Long-range trends, period comparisons, Pearson correlations, and decoupled XP progression.',
    plannedCapabilities: [
      'Daily/Weekly/Monthly/Yearly trends',
      'Period comparisons & breakdown',
      'Pearson r explorer (n >= 14) & XP',
    ],
  },
  {
    path: '/telemetry',
    label: 'Telemetry',
    group: 'System',
    icon: Radio,
    milestone: 'v1.1 (M8)',
    description:
      'Android UsageStatsManager device pairing and app classification over Tailscale HTTPS.',
    plannedCapabilities: ['Paired device health', 'App classification & limits', 'Manual fallback'],
  },
  {
    path: '/settings',
    label: 'Settings',
    group: 'System',
    icon: Settings,
    milestone: 'Live',
    description:
      'Profile, scoring policy, privacy posture, backups, data export, and account security.',
    plannedCapabilities: [
      'Sticky Save/Discard bar',
      'Online backups & JSON/CSV export',
      'Password, sessions & account lifecycle',
    ],
  },
];

export const NAV_GROUPS: NavGroup[] = ['Core System', 'System'];

export function getRouteMeta(pathname: string): RouteMeta | undefined {
  if (pathname === '/') return APP_ROUTES[0];
  if (pathname.startsWith('/daily/')) return APP_ROUTES.find((r) => r.path === '/daily');
  if (pathname.startsWith('/trackers/')) return APP_ROUTES.find((r) => r.path === '/trackers');
  return APP_ROUTES.find((r) => r.path !== '/' && pathname.startsWith(r.path));
}
