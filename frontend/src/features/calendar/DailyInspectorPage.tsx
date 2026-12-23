import { useCallback, useEffect, useState } from 'react';
import { Link, useNavigate, useParams } from 'react-router';
import { ChevronLeft, ChevronRight, RefreshCw } from 'lucide-react';
import { usePlatform } from '../../app/providers/PlatformProvider';
import { Badge } from '../../components/ui/Badge';
import { Button } from '../../components/ui/Button';
import { Card } from '../../components/ui/Card';
import { ErrorBanner } from '../../components/ui/ErrorBanner';
import { Skeleton } from '../../components/ui/Skeleton';
import { apiClient } from '../../lib/apiClient';
import { extractErrorMessage } from '../../lib/errors';
import { formatTimeShort, getLocalTodayIso, shiftIsoDate } from '../../lib/format';
import {
  resolveColorHex,
  type DailyScoreRead,
  type DayInspectorSummariesRead,
  type StatusPresetRead,
} from '../../lib/platformTypes';
import { DailyReflectionCard } from '../reflections/DailyReflectionCard';
import { ReflectionHistoryPanel } from '../reflections/ReflectionHistoryPanel';
import { ScoreBreakdownCard } from '../scoring/ScoreBreakdownCard';
import { ManualMarkPopover } from './ManualMarkPopover';

export function DailyInspectorPage() {
  const { date } = useParams<{ date: string }>();
  const navigate = useNavigate();
  const { userTimezone } = usePlatform();
  const todayIso = getLocalTodayIso(userTimezone);
  const dateStr = date ?? todayIso;

  const [data, setData] = useState<DayInspectorSummariesRead | null>(null);
  const [dailyScore, setDailyScore] = useState<DailyScoreRead | null>(null);
  const [presets, setPresets] = useState<StatusPresetRead[]>([]);
  const [reflectionRefreshKey, setReflectionRefreshKey] = useState(0);
  const [showReflectionHistory, setShowReflectionHistory] = useState(false);
  const [loading, setLoading] = useState(true);
  const [busy, setBusy] = useState(false);
  const [markOpen, setMarkOpen] = useState(false);
  const [notice, setNotice] = useState<string | null>(null);
  const [error, setError] = useState<{ message: string; requestId: string | null } | null>(null);

  const load = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      const [dayRes, presetRes, scoreRes] = await Promise.all([
        apiClient.getDaySummaries(dateStr, true),
        apiClient.listStatusPresets(false),
        apiClient.getDailyScore(dateStr),
      ]);
      setData(dayRes);
      setPresets(presetRes);
      setDailyScore(scoreRes);
    } catch (err) {
      setError(extractErrorMessage(err));
    } finally {
      setLoading(false);
    }
  }, [dateStr]);

  useEffect(() => {
    let active = true;
    const run = async () => {
      try {
        const [dayRes, presetRes, scoreRes] = await Promise.all([
          apiClient.getDaySummaries(dateStr, true),
          apiClient.listStatusPresets(false),
          apiClient.getDailyScore(dateStr),
        ]);
        if (!active) return;
        setData(dayRes);
        setPresets(presetRes);
        setDailyScore(scoreRes);
        setError(null);
      } catch (err) {
        if (!active) return;
        setError(extractErrorMessage(err));
      } finally {
        if (active) setLoading(false);
      }
    };
    void run();
    return () => {
      active = false;
    };
  }, [dateStr]);

  const toggleFlag = async (
    key: 'is_rest_day' | 'is_sick_or_travel_day' | 'zero_spend_confirmed',
  ) => {
    if (!data) return;
    setBusy(true);
    setError(null);
    try {
      await apiClient.updateDayFlags(dateStr, {
        is_rest_day:
          key === 'is_rest_day' ? !data.flags?.is_rest_day : Boolean(data.flags?.is_rest_day),
        is_sick_or_travel_day:
          key === 'is_sick_or_travel_day'
            ? !data.flags?.is_sick_or_travel_day
            : Boolean(data.flags?.is_sick_or_travel_day),
        zero_spend_confirmed:
          key === 'zero_spend_confirmed'
            ? !data.flags?.zero_spend_confirmed
            : Boolean(data.flags?.zero_spend_confirmed),
      });
      await load();
    } catch (err) {
      setError(extractErrorMessage(err));
    } finally {
      setBusy(false);
    }
  };

  const handleRebuild = async () => {
    setBusy(true);
    setNotice(null);
    setError(null);
    try {
      const res = await apiClient.rebuildSummaries({ from_date: dateStr, to_date: dateStr });
      setNotice(`Rebuilt ${res.rebuilt_rows} summary row(s) deterministically.`);
      await load();
    } catch (err) {
      setError(extractErrorMessage(err));
    } finally {
      setBusy(false);
    }
  };

  return (
    <div className="flex flex-col gap-5">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div className="flex items-center gap-2">
          <Button
            variant="secondary"
            size="sm"
            aria-label="Previous day"
            onClick={() => navigate(`/daily/${shiftIsoDate(dateStr, -1)}`)}
          >
            <ChevronLeft className="h-4 w-4" aria-hidden="true" />
          </Button>
          <h2 className="metric-value text-text-primary text-base font-semibold">{dateStr}</h2>
          <Button
            variant="secondary"
            size="sm"
            aria-label="Next day"
            onClick={() => navigate(`/daily/${shiftIsoDate(dateStr, 1)}`)}
          >
            <ChevronRight className="h-4 w-4" aria-hidden="true" />
          </Button>
          {dateStr !== todayIso && (
            <Button variant="ghost" size="sm" onClick={() => navigate(`/daily/${todayIso}`)}>
              Today
            </Button>
          )}
        </div>

        <div className="flex flex-wrap items-center gap-2">
          <Button variant="secondary" size="sm" onClick={() => setMarkOpen(true)}>
            {data?.overall_mark ? 'Edit Overall Mark' : 'Mark Day'}
          </Button>
          <Button
            variant="secondary"
            size="sm"
            isLoading={busy}
            onClick={() => void handleRebuild()}
          >
            <RefreshCw className="h-3.5 w-3.5" aria-hidden="true" />
            Rebuild Summaries
          </Button>
        </div>
      </div>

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
          title="Daily Inspector error"
          message={error.message}
          requestId={error.requestId}
        />
      )}

      {loading ? (
        <Skeleton className="h-48 w-full" />
      ) : data ? (
        <div className="grid grid-cols-1 gap-4 lg:grid-cols-12">
          <div className="flex flex-col gap-4 lg:col-span-8">
            {dailyScore && (
              <ScoreBreakdownCard
                key={`${dailyScore.record_date}-${dailyScore.id ?? 'live'}`}
                score={dailyScore}
                compact={true}
              />
            )}
            <Card className="flex flex-col gap-3 p-4">
              <h3 className="text-text-primary text-sm font-semibold">Day Context Flags</h3>
              <div className="flex flex-wrap gap-2">
                <Button
                  variant={data.flags?.is_rest_day ? 'primary' : 'secondary'}
                  size="sm"
                  disabled={busy}
                  onClick={() => void toggleFlag('is_rest_day')}
                >
                  Rest Day
                </Button>
                <Button
                  variant={data.flags?.is_sick_or_travel_day ? 'primary' : 'secondary'}
                  size="sm"
                  disabled={busy}
                  onClick={() => void toggleFlag('is_sick_or_travel_day')}
                >
                  Sick / Travel Day
                </Button>
                <Button
                  variant={data.flags?.zero_spend_confirmed ? 'primary' : 'secondary'}
                  size="sm"
                  disabled={busy}
                  onClick={() => void toggleFlag('zero_spend_confirmed')}
                >
                  Zero Spend Confirmed
                </Button>
              </div>
            </Card>

            <Card className="flex flex-col gap-3 p-4">
              <h3 className="text-text-primary text-sm font-semibold">
                Standard Tracker Summaries
              </h3>
              {data.summaries.length === 0 ? (
                <p className="text-text-muted py-4 text-xs">
                  No standard tracker activity recorded for this date.
                </p>
              ) : (
                <ul className="divide-border-subtle divide-y">
                  {data.summaries.map((s) => (
                    <li key={s.id} className="flex flex-col gap-1.5 py-3 text-xs">
                      <div className="flex flex-wrap items-center justify-between gap-2">
                        <Link
                          to={`/trackers/${s.tracker_id}`}
                          className="text-text-primary hover:text-accent-hover text-sm font-medium"
                        >
                          {s.tracker_name ?? 'Tracker'}
                        </Link>
                        <div className="flex items-center gap-2">
                          <span
                            className="h-2.5 w-2.5 rounded-full"
                            style={{ backgroundColor: resolveColorHex(s.status_color_token) }}
                          />
                          <Badge tone="neutral">{s.status_label_snapshot}</Badge>
                          <span className="text-text-muted text-[10px]">({s.status_source})</span>
                          {s.computed_rating && (
                            <span className="metric-value text-text-primary font-semibold">
                              {s.computed_rating}/{s.rating_scale_max}
                            </span>
                          )}
                        </div>
                      </div>
                      <p className="text-text-muted metric-value text-[11px]">
                        Entries: {s.entry_count}
                        {s.aggregated_value !== null ? ` · Primary: ${s.aggregated_value}` : ''}
                      </p>
                      {s.rating_explanation_json && (
                        <p className="text-text-secondary text-[11px]">
                          Rating trace: {String(s.rating_explanation_json.summary ?? '')}
                        </p>
                      )}
                      {s.entries && s.entries.length > 0 && (
                        <ul className="border-border-subtle mt-1.5 space-y-1 border-l-2 pl-2.5">
                          {s.entries.map((entry) => (
                            <li
                              key={entry.id}
                              className="text-text-secondary flex flex-wrap items-center justify-between gap-2 text-[11px]"
                            >
                              <span className="metric-value text-text-muted">
                                {formatTimeShort(entry.occurred_at_utc, userTimezone)}
                              </span>
                              <span className="text-text-primary flex-1 truncate">
                                {entry.primary_numeric_value !== null
                                  ? entry.primary_numeric_value
                                  : entry.primary_boolean_value !== null
                                    ? entry.primary_boolean_value
                                      ? 'Achieved'
                                      : 'Not Achieved'
                                    : entry.computed_status_key}
                                {entry.notes ? ` — ${entry.notes}` : ''}
                              </span>
                            </li>
                          ))}
                        </ul>
                      )}
                    </li>
                  ))}
                </ul>
              )}
            </Card>
          </div>

          <div className="flex flex-col gap-4 lg:col-span-4">
            <Card className="flex flex-col gap-2.5 p-4">
              <h3 className="text-text-primary text-sm font-semibold">Overall Manual Mark</h3>
              {data.overall_mark ? (
                <div className="space-y-1.5 text-xs">
                  <div className="flex items-center gap-2">
                    <span
                      className="h-3 w-3 rounded-full"
                      style={{
                        backgroundColor: resolveColorHex(data.overall_mark.color_token_snapshot),
                      }}
                    />
                    <span className="text-text-primary font-medium">
                      {data.overall_mark.status_label_snapshot}
                    </span>
                  </div>
                  {data.overall_mark.notes && (
                    <p className="text-text-secondary leading-relaxed">{data.overall_mark.notes}</p>
                  )}
                </div>
              ) : (
                <p className="text-text-muted text-xs">No overall mark set for this date.</p>
              )}
            </Card>

            <DailyReflectionCard
              key={dateStr}
              dateStr={dateStr}
              onSaved={() => setReflectionRefreshKey((k) => k + 1)}
            />

            <Button
              variant="secondary"
              size="sm"
              onClick={() => setShowReflectionHistory((prev) => !prev)}
            >
              {showReflectionHistory ? 'Hide Reflection History' : 'View Reflection History'}
            </Button>

            {showReflectionHistory && (
              <ReflectionHistoryPanel refreshKey={reflectionRefreshKey} activeDate={dateStr} />
            )}
          </div>
        </div>
      ) : null}

      <ManualMarkPopover
        isOpen={markOpen}
        dateStr={dateStr}
        presets={presets}
        existingMark={data?.overall_mark ?? null}
        saving={busy}
        onClose={() => setMarkOpen(false)}
        onSave={async (p) => {
          setBusy(true);
          try {
            await apiClient.upsertOverallMark(dateStr, p);
            setMarkOpen(false);
            await load();
          } catch (err) {
            setError(extractErrorMessage(err));
          } finally {
            setBusy(false);
          }
        }}
        onClear={async () => {
          setBusy(true);
          try {
            await apiClient.deleteOverallMark(dateStr);
            setMarkOpen(false);
            await load();
          } catch (err) {
            setError(extractErrorMessage(err));
          } finally {
            setBusy(false);
          }
        }}
      />
    </div>
  );
}
