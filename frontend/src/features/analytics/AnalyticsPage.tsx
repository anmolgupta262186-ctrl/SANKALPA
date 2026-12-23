import { lazy, Suspense, useCallback, useEffect, useState } from 'react';
import { useSearchParams } from 'react-router';
import { RefreshCw } from 'lucide-react';
import { usePlatform } from '../../app/providers/PlatformProvider';
import { Button } from '../../components/ui/Button';
import { ErrorBanner } from '../../components/ui/ErrorBanner';
import { Input } from '../../components/ui/Input';
import { Skeleton } from '../../components/ui/Skeleton';
import { apiClient } from '../../lib/apiClient';
import { extractErrorMessage } from '../../lib/errors';
import { getLocalTodayIso, shiftIsoDate } from '../../lib/format';
import type {
  AchievementsCatalogRead,
  AnalyticsBreakdownRead,
  AnalyticsCompareRead,
  AnalyticsCorrelationsRead,
  AnalyticsGranularity,
  AnalyticsOverviewRead,
  AnalyticsTrendsRead,
  GamificationEventType,
  GamificationHistoryRead,
  GamificationProfileRead,
} from '../../lib/platformTypes';
import type { CustomCompareDates } from './AnalyticsCompareTab';

const AnalyticsBreakdownTab = lazy(() =>
  import('./AnalyticsBreakdownTab').then((m) => ({ default: m.AnalyticsBreakdownTab })),
);
const AnalyticsCompareTab = lazy(() =>
  import('./AnalyticsCompareTab').then((m) => ({ default: m.AnalyticsCompareTab })),
);
const AnalyticsCorrelationsTab = lazy(() =>
  import('./AnalyticsCorrelationsTab').then((m) => ({ default: m.AnalyticsCorrelationsTab })),
);
const AnalyticsOverviewTab = lazy(() =>
  import('./AnalyticsOverviewTab').then((m) => ({ default: m.AnalyticsOverviewTab })),
);
const AnalyticsTrendsTab = lazy(() =>
  import('./AnalyticsTrendsTab').then((m) => ({ default: m.AnalyticsTrendsTab })),
);
const GamificationProgressionTab = lazy(() =>
  import('./GamificationProgressionTab').then((m) => ({ default: m.GamificationProgressionTab })),
);

type AnalyticsTab =
  'overview' | 'trends' | 'breakdown' | 'compare' | 'correlations' | 'progression';

const VALID_TABS: readonly AnalyticsTab[] = [
  'overview',
  'trends',
  'breakdown',
  'compare',
  'correlations',
  'progression',
];

const RANGE_PRESETS: Array<{
  key: '7d' | '30d' | '90d' | '1y' | 'custom';
  label: string;
  days: number;
}> = [
  { key: '7d', label: '7D', days: 6 },
  { key: '30d', label: '30D', days: 29 },
  { key: '90d', label: '90D', days: 89 },
  { key: '1y', label: '1Y', days: 364 },
  { key: 'custom', label: 'Custom', days: 29 },
];

export function AnalyticsPage() {
  const [searchParams, setSearchParams] = useSearchParams();
  const { userTimezone, standardTrackers, workspaces } = usePlatform();
  const todayIso = getLocalTodayIso(userTimezone);

  const rawTab = searchParams.get('tab') as AnalyticsTab | null;
  const [tab, setTab] = useState<AnalyticsTab>(
    rawTab && VALID_TABS.includes(rawTab) ? rawTab : 'overview',
  );
  const [preset, setPreset] = useState<'7d' | '30d' | '90d' | '1y' | 'custom'>('30d');
  const [fromDate, setFromDate] = useState(() => shiftIsoDate(todayIso, -29));
  const [toDate, setToDate] = useState(todayIso);
  const [includeArchived, setIncludeArchived] = useState(false);

  const [granularity, setGranularity] = useState<AnalyticsGranularity>('daily');
  const [scopeValue, setScopeValue] = useState('overall');
  const [comparePreset, setComparePreset] = useState('wow');
  const [customCompare, setCustomCompare] = useState<CustomCompareDates>(() => ({
    periodAFrom: shiftIsoDate(todayIso, -13),
    periodATo: shiftIsoDate(todayIso, -7),
    periodBFrom: shiftIsoDate(todayIso, -6),
    periodBTo: todayIso,
  }));
  const [seriesX, setSeriesX] = useState('');
  const [seriesY, setSeriesY] = useState('overall:daily_score');
  const [historyFilter, setHistoryFilter] = useState<GamificationEventType | 'all'>('all');

  const [overview, setOverview] = useState<AnalyticsOverviewRead | null>(null);
  const [trends, setTrends] = useState<AnalyticsTrendsRead | null>(null);
  const [breakdown, setBreakdown] = useState<AnalyticsBreakdownRead | null>(null);
  const [comparison, setComparison] = useState<AnalyticsCompareRead | null>(null);
  const [correlations, setCorrelations] = useState<AnalyticsCorrelationsRead | null>(null);
  const [profile, setProfile] = useState<GamificationProfileRead | null>(null);
  const [achievements, setAchievements] = useState<AchievementsCatalogRead | null>(null);
  const [history, setHistory] = useState<GamificationHistoryRead | null>(null);

  const [loading, setLoading] = useState(true);
  const [syncing, setSyncing] = useState(false);
  const [notice, setNotice] = useState<string | null>(null);
  const [error, setError] = useState<{ message: string; requestId: string | null } | null>(null);

  const switchTab = (next: AnalyticsTab) => {
    setTab(next);
    setSearchParams(next === 'overview' ? {} : { tab: next }, { replace: true });
    setNotice(null);
  };

  const applyPreset = (next: '7d' | '30d' | '90d' | '1y' | 'custom') => {
    setPreset(next);
    if (next !== 'custom') {
      const meta = RANGE_PRESETS.find((r) => r.key === next);
      if (meta) {
        setToDate(todayIso);
        setFromDate(shiftIsoDate(todayIso, -meta.days));
      }
    }
  };

  const loadTabData = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      if (tab === 'overview') {
        setOverview(
          await apiClient.getAnalyticsOverview({
            fromDate,
            toDate,
            includeArchived,
          }),
        );
      } else if (tab === 'trends') {
        const trackerId = scopeValue.startsWith('tracker:') ? scopeValue.slice(8) : undefined;
        const workspaceId = scopeValue.startsWith('workspace:') ? scopeValue.slice(10) : undefined;
        setTrends(
          await apiClient.getAnalyticsTrends({
            fromDate,
            toDate,
            granularity,
            trackerId,
            workspaceId,
            includeArchived,
          }),
        );
      } else if (tab === 'breakdown') {
        setBreakdown(
          await apiClient.getAnalyticsBreakdown({
            fromDate,
            toDate,
            includeArchived,
          }),
        );
      } else if (tab === 'compare') {
        setComparison(
          await apiClient.getAnalyticsCompare(
            comparePreset === 'custom'
              ? {
                  periodAFrom: customCompare.periodAFrom,
                  periodATo: customCompare.periodATo,
                  periodBFrom: customCompare.periodBFrom,
                  periodBTo: customCompare.periodBTo,
                  includeArchived,
                }
              : {
                  preset: comparePreset,
                  includeArchived,
                },
          ),
        );
      } else if (tab === 'correlations') {
        const res = await apiClient.getAnalyticsCorrelations({
          fromDate,
          toDate,
          seriesX: seriesX || undefined,
          seriesY: seriesX && seriesY ? seriesY : undefined,
          includeArchived,
        });
        setCorrelations(res);
      } else {
        const [p, a, h] = await Promise.all([
          apiClient.getGamificationProfile(),
          apiClient.getGamificationAchievements(),
          apiClient.getGamificationHistory({
            eventType: historyFilter === 'all' ? undefined : historyFilter,
            limit: 50,
          }),
        ]);
        setProfile(p);
        setAchievements(a);
        setHistory(h);
      }
    } catch (err) {
      setError(extractErrorMessage(err));
    } finally {
      setLoading(false);
    }
  }, [
    tab,
    fromDate,
    toDate,
    includeArchived,
    granularity,
    scopeValue,
    comparePreset,
    customCompare,
    seriesX,
    seriesY,
    historyFilter,
  ]);

  useEffect(() => {
    let active = true;
    const run = async () => {
      try {
        if (tab === 'overview') {
          const res = await apiClient.getAnalyticsOverview({
            fromDate,
            toDate,
            includeArchived,
          });
          if (active) setOverview(res);
        } else if (tab === 'trends') {
          const trackerId = scopeValue.startsWith('tracker:') ? scopeValue.slice(8) : undefined;
          const workspaceId = scopeValue.startsWith('workspace:')
            ? scopeValue.slice(10)
            : undefined;
          const res = await apiClient.getAnalyticsTrends({
            fromDate,
            toDate,
            granularity,
            trackerId,
            workspaceId,
            includeArchived,
          });
          if (active) setTrends(res);
        } else if (tab === 'breakdown') {
          const res = await apiClient.getAnalyticsBreakdown({
            fromDate,
            toDate,
            includeArchived,
          });
          if (active) setBreakdown(res);
        } else if (tab === 'compare') {
          const res = await apiClient.getAnalyticsCompare(
            comparePreset === 'custom'
              ? {
                  periodAFrom: customCompare.periodAFrom,
                  periodATo: customCompare.periodATo,
                  periodBFrom: customCompare.periodBFrom,
                  periodBTo: customCompare.periodBTo,
                  includeArchived,
                }
              : {
                  preset: comparePreset,
                  includeArchived,
                },
          );
          if (active) setComparison(res);
        } else if (tab === 'correlations') {
          const res = await apiClient.getAnalyticsCorrelations({
            fromDate,
            toDate,
            seriesX: seriesX || undefined,
            seriesY: seriesX && seriesY ? seriesY : undefined,
            includeArchived,
          });
          if (active) setCorrelations(res);
        } else {
          const [p, a, h] = await Promise.all([
            apiClient.getGamificationProfile(),
            apiClient.getGamificationAchievements(),
            apiClient.getGamificationHistory({
              eventType: historyFilter === 'all' ? undefined : historyFilter,
              limit: 50,
            }),
          ]);
          if (active) {
            setProfile(p);
            setAchievements(a);
            setHistory(h);
          }
        }
        if (active) setError(null);
      } catch (err) {
        if (active) setError(extractErrorMessage(err));
      } finally {
        if (active) setLoading(false);
      }
    };
    void run();
    return () => {
      active = false;
    };
  }, [
    tab,
    fromDate,
    toDate,
    includeArchived,
    granularity,
    scopeValue,
    comparePreset,
    customCompare,
    seriesX,
    seriesY,
    historyFilter,
  ]);

  const handleSyncRewards = async () => {
    setSyncing(true);
    setNotice(null);
    setError(null);
    try {
      const res = await apiClient.syncGamificationRewards();
      setNotice(
        res.newly_granted_count > 0
          ? `Granted ${res.newly_granted_count} reward(s) (+${res.newly_granted_xp} XP).`
          : 'Reward ledger is already up to date.',
      );
      await loadTabData();
    } catch (err) {
      setError(extractErrorMessage(err));
    } finally {
      setSyncing(false);
    }
  };

  const tabs: Array<{ key: AnalyticsTab; label: string }> = [
    { key: 'overview', label: 'Overview' },
    { key: 'trends', label: 'Trends' },
    { key: 'breakdown', label: 'Breakdown' },
    { key: 'compare', label: 'Compare' },
    { key: 'correlations', label: 'Correlations' },
    { key: 'progression', label: 'Progression & XP' },
  ];

  const showDateControls = tab !== 'compare' && tab !== 'progression';

  return (
    <div className="flex flex-col gap-5">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <h2 className="text-text-primary text-lg font-semibold tracking-tight">
            Analytics & Progression
          </h2>
          <p className="text-text-muted text-xs">
            Read-only trends, comparisons, Pearson correlations, and decoupled XP progression.
            Private trackers stay excluded.
          </p>
        </div>
        <Button variant="secondary" size="sm" onClick={() => void loadTabData()} disabled={loading}>
          <RefreshCw className="h-3.5 w-3.5" aria-hidden="true" />
          Refresh
        </Button>
      </div>

      <div
        role="tablist"
        aria-label="Analytics sections"
        className="border-border-subtle flex flex-wrap gap-1 border-b"
      >
        {tabs.map((item) => (
          <button
            key={item.key}
            role="tab"
            type="button"
            aria-selected={tab === item.key}
            onClick={() => switchTab(item.key)}
            className={`border-b-2 px-3 py-2 text-xs font-medium transition-colors ${
              tab === item.key
                ? 'border-accent text-text-primary'
                : 'border-transparent text-text-muted hover:text-text-primary'
            }`}
          >
            {item.label}
          </button>
        ))}
      </div>

      {showDateControls && (
        <div className="flex flex-wrap items-end justify-between gap-3">
          <div className="flex flex-wrap items-center gap-1.5">
            {RANGE_PRESETS.map((r) => (
              <button
                key={r.key}
                type="button"
                onClick={() => applyPreset(r.key)}
                className={`rounded-[var(--radius-sm)] border px-2.5 py-1 text-xs font-medium transition-colors ${
                  preset === r.key
                    ? 'bg-accent-soft border-accent/40 text-text-primary'
                    : 'bg-surface border-border-default text-text-secondary hover:text-text-primary'
                }`}
              >
                {r.label}
              </button>
            ))}
          </div>

          <div className="flex flex-wrap items-end gap-2">
            {preset === 'custom' && (
              <>
                <Input
                  aria-label="From date"
                  type="date"
                  value={fromDate}
                  onChange={(e) => e.target.value && setFromDate(e.target.value)}
                  className="metric-value w-36"
                />
                <Input
                  aria-label="To date"
                  type="date"
                  value={toDate}
                  onChange={(e) => e.target.value && setToDate(e.target.value)}
                  className="metric-value w-36"
                />
              </>
            )}
            <label className="text-text-secondary inline-flex cursor-pointer items-center gap-2 rounded-[var(--radius-sm)] border border-border-default bg-surface px-2.5 py-1.5 text-xs">
              <input
                type="checkbox"
                checked={includeArchived}
                onChange={(e) => setIncludeArchived(e.target.checked)}
                className="accent-accent"
              />
              Include archived
            </label>
          </div>
        </div>
      )}

      {notice && (
        <div
          role="status"
          className="bg-success/10 border-success/30 text-success rounded-[var(--radius-sm)] border px-3 py-2 text-xs"
        >
          {notice}
        </div>
      )}

      {error && (
        <ErrorBanner
          title="Could not load analytics"
          message={error.message}
          requestId={error.requestId}
          onRetry={() => void loadTabData()}
        />
      )}

      {loading ? (
        <div className="grid grid-cols-1 gap-4 md:grid-cols-2">
          <Skeleton className="h-32 w-full" />
          <Skeleton className="h-32 w-full" />
          <Skeleton className="h-60 w-full md:col-span-2" />
        </div>
      ) : (
        <Suspense
          fallback={
            <div className="grid grid-cols-1 gap-4 md:grid-cols-2">
              <Skeleton className="h-32 w-full" />
              <Skeleton className="h-32 w-full" />
              <Skeleton className="h-60 w-full md:col-span-2" />
            </div>
          }
        >
          {tab === 'overview' && overview && <AnalyticsOverviewTab data={overview} />}
          {tab === 'trends' && (
            <AnalyticsTrendsTab
              data={trends}
              granularity={granularity}
              scopeValue={scopeValue}
              standardTrackers={standardTrackers}
              workspaces={workspaces}
              onGranularityChange={setGranularity}
              onScopeChange={setScopeValue}
            />
          )}
          {tab === 'breakdown' && breakdown && <AnalyticsBreakdownTab data={breakdown} />}
          {tab === 'compare' && (
            <AnalyticsCompareTab
              data={comparison}
              preset={comparePreset}
              customDates={customCompare}
              onPresetChange={setComparePreset}
              onCustomDatesChange={setCustomCompare}
            />
          )}
          {tab === 'correlations' && (
            <AnalyticsCorrelationsTab
              data={correlations}
              seriesX={seriesX}
              seriesY={seriesY}
              onSeriesChange={(x, y) => {
                setSeriesX(x);
                setSeriesY(y);
              }}
              onAnalyze={() => void loadTabData()}
            />
          )}
          {tab === 'progression' && profile && achievements && history && (
            <GamificationProgressionTab
              profile={profile}
              achievements={achievements}
              history={history}
              historyFilter={historyFilter}
              syncing={syncing}
              onSync={() => void handleSyncRewards()}
              onHistoryFilterChange={setHistoryFilter}
            />
          )}
        </Suspense>
      )}
    </div>
  );
}
