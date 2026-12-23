import { useEffect, useState } from 'react';
import { Check, Trash2 } from 'lucide-react';
import { Badge } from '../../components/ui/Badge';
import { Button } from '../../components/ui/Button';
import { Card } from '../../components/ui/Card';
import { ErrorBanner } from '../../components/ui/ErrorBanner';
import { Input } from '../../components/ui/Input';
import { apiClient } from '../../lib/apiClient';
import { extractErrorMessage } from '../../lib/errors';
import type { ReflectionRead } from '../../lib/platformTypes';

interface DailyReflectionCardProps {
  dateStr: string;
  onSaved?: (reflection: ReflectionRead | null) => void;
}

export function DailyReflectionCard({ dateStr, onSaved }: DailyReflectionCardProps) {
  const [loaded, setLoaded] = useState<ReflectionRead | null>(null);
  const [mood, setMood] = useState<number | null>(null);
  const [energy, setEnergy] = useState<number | null>(null);
  const [wins, setWins] = useState('');
  const [friction, setFriction] = useState('');
  const [nextFocus, setNextFocus] = useState('');
  const [freeform, setFreeform] = useState('');
  const [honestyDone, setHonestyDone] = useState(false);

  const [loading, setLoading] = useState(true);
  const [saving, setSaving] = useState(false);
  const [savedNotice, setSavedNotice] = useState(false);
  const [error, setError] = useState<{ message: string; requestId: string | null } | null>(null);

  const hydrate = (row: ReflectionRead | null) => {
    setLoaded(row);
    setMood(row?.mood_rating ?? null);
    setEnergy(row?.energy_rating ?? null);
    setWins(row?.wins_text ?? '');
    setFriction(row?.friction_text ?? '');
    setNextFocus(row?.next_focus_text ?? '');
    setFreeform(row?.freeform_markdown ?? '');
    setHonestyDone(row?.honesty_check_completed ?? false);
  };

  useEffect(() => {
    let active = true;
    const run = async () => {
      try {
        const res = await apiClient.getReflection('daily', dateStr);
        if (!active) return;
        hydrate(res.reflection);
        setSavedNotice(false);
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

  const handleSave = async () => {
    setSaving(true);
    setError(null);
    setSavedNotice(false);
    try {
      const updated = await apiClient.upsertReflection('daily', dateStr, {
        version: loaded?.version ?? null,
        mood_rating: mood,
        energy_rating: energy,
        wins_text: wins.trim() || null,
        friction_text: friction.trim() || null,
        next_focus_text: nextFocus.trim() || null,
        missed_targets_json: loaded?.missed_targets_json ?? null,
        freeform_markdown: freeform.trim() || null,
        honesty_check_completed: honestyDone,
      });
      hydrate(updated);
      setSavedNotice(true);
      onSaved?.(updated);
    } catch (err) {
      setError(extractErrorMessage(err));
    } finally {
      setSaving(false);
    }
  };

  const handleDelete = async () => {
    if (!loaded) return;
    setSaving(true);
    setError(null);
    setSavedNotice(false);
    try {
      await apiClient.deleteReflection('daily', dateStr);
      hydrate(null);
      onSaved?.(null);
    } catch (err) {
      setError(extractErrorMessage(err));
    } finally {
      setSaving(false);
    }
  };

  return (
    <Card id="reflection" className="flex flex-col gap-3 p-4">
      <div className="flex flex-wrap items-center justify-between gap-2">
        <div>
          <h3 className="text-text-primary text-sm font-semibold">Daily Reflection</h3>
          <p className="text-text-muted text-[11px]">
            Saved independently of tracker entries for{' '}
            <span className="metric-value">{dateStr}</span>.
          </p>
        </div>
        <div className="flex items-center gap-1.5">
          {loaded && <Badge tone="neutral">v{loaded.version}</Badge>}
          {savedNotice && (
            <span
              className="text-success inline-flex items-center gap-1 text-[11px] font-medium"
              aria-live="polite"
            >
              <Check className="h-3.5 w-3.5" aria-hidden="true" />
              Saved
            </span>
          )}
        </div>
      </div>

      {error && (
        <ErrorBanner title="Reflection error" message={error.message} requestId={error.requestId} />
      )}

      {loading ? (
        <p className="text-text-muted py-3 text-xs">Loading reflection...</p>
      ) : (
        <div className="flex flex-col gap-3 text-xs">
          <div className="grid grid-cols-1 gap-3 sm:grid-cols-2">
            <div>
              <p className="text-text-secondary mb-1.5 font-medium">Mood (1–5)</p>
              <div className="flex gap-1.5">
                {[1, 2, 3, 4, 5].map((n) => (
                  <button
                    key={n}
                    type="button"
                    aria-label={`Mood ${n}`}
                    aria-pressed={mood === n}
                    onClick={() => {
                      setMood((prev) => (prev === n ? null : n));
                      setSavedNotice(false);
                    }}
                    className={`metric-value h-8 w-8 rounded-[var(--radius-sm)] border text-xs font-semibold transition-colors ${
                      mood === n
                        ? 'border-accent bg-accent-soft text-accent-hover'
                        : 'border-border-default bg-surface-elevated text-text-secondary hover:text-text-primary'
                    }`}
                  >
                    {n}
                  </button>
                ))}
              </div>
            </div>
            <div>
              <p className="text-text-secondary mb-1.5 font-medium">Energy (1–5)</p>
              <div className="flex gap-1.5">
                {[1, 2, 3, 4, 5].map((n) => (
                  <button
                    key={n}
                    type="button"
                    aria-label={`Energy ${n}`}
                    aria-pressed={energy === n}
                    onClick={() => {
                      setEnergy((prev) => (prev === n ? null : n));
                      setSavedNotice(false);
                    }}
                    className={`metric-value h-8 w-8 rounded-[var(--radius-sm)] border text-xs font-semibold transition-colors ${
                      energy === n
                        ? 'border-accent bg-accent-soft text-accent-hover'
                        : 'border-border-default bg-surface-elevated text-text-secondary hover:text-text-primary'
                    }`}
                  >
                    {n}
                  </button>
                ))}
              </div>
            </div>
          </div>

          <Input
            label="Wins"
            placeholder="What went well today?"
            value={wins}
            onChange={(e) => {
              setWins(e.target.value);
              setSavedNotice(false);
            }}
          />

          <Input
            label="Friction"
            placeholder="What slowed you down or distracted you?"
            value={friction}
            onChange={(e) => {
              setFriction(e.target.value);
              setSavedNotice(false);
            }}
          />

          <Input
            label="Next Focus"
            placeholder="One clear priority for tomorrow..."
            value={nextFocus}
            onChange={(e) => {
              setNextFocus(e.target.value);
              setSavedNotice(false);
            }}
          />

          <label className="flex flex-col gap-1.5">
            <span className="text-text-secondary font-medium">Journal / Notes (Markdown)</span>
            <textarea
              rows={4}
              placeholder="Write candid reflections for this day..."
              value={freeform}
              onChange={(e) => {
                setFreeform(e.target.value);
                setSavedNotice(false);
              }}
              className="border-border-default bg-surface-elevated text-text-primary placeholder:text-text-muted focus:border-accent rounded-[var(--radius-sm)] border px-3 py-2 text-xs leading-relaxed outline-none"
            />
          </label>

          <label className="bg-surface-elevated border-border-subtle flex items-center justify-between gap-2 rounded-[var(--radius-sm)] border p-2.5">
            <span className="text-text-primary font-medium">Complete honesty check</span>
            <input
              type="checkbox"
              checked={honestyDone}
              onChange={(e) => {
                setHonestyDone(e.target.checked);
                setSavedNotice(false);
              }}
              className="accent-accent h-4 w-4"
            />
          </label>

          <div className="flex flex-wrap items-center justify-between gap-2 pt-1">
            {loaded ? (
              <Button
                variant="ghost"
                size="sm"
                disabled={saving}
                onClick={() => void handleDelete()}
              >
                <Trash2 className="text-danger h-3.5 w-3.5" aria-hidden="true" />
                Delete
              </Button>
            ) : (
              <span />
            )}
            <Button
              variant="primary"
              size="sm"
              isLoading={saving}
              onClick={() => void handleSave()}
            >
              Save Reflection
            </Button>
          </div>
        </div>
      )}
    </Card>
  );
}
