import { useEffect, useState } from 'react';
import { Link } from 'react-router';
import { Search } from 'lucide-react';
import { Badge } from '../../components/ui/Badge';
import { Button } from '../../components/ui/Button';
import { Card } from '../../components/ui/Card';
import { Input } from '../../components/ui/Input';
import { apiClient } from '../../lib/apiClient';
import type { ReflectionPeriodType, ReflectionRead } from '../../lib/platformTypes';

interface ReflectionHistoryPanelProps {
  refreshKey?: number;
  activeDate?: string;
}

export function ReflectionHistoryPanel({
  refreshKey = 0,
  activeDate,
}: ReflectionHistoryPanelProps) {
  const [periodType, setPeriodType] = useState<ReflectionPeriodType>('daily');
  const [query, setQuery] = useState('');
  const [items, setItems] = useState<ReflectionRead[]>([]);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    let active = true;
    const run = async () => {
      try {
        const rows = query.trim()
          ? await apiClient.searchReflections(query.trim(), periodType, 30)
          : await apiClient.listReflections({ periodType, limit: 30 });
        if (!active) return;
        setItems(rows);
      } finally {
        if (active) setLoading(false);
      }
    };
    void run();
    return () => {
      active = false;
    };
  }, [periodType, refreshKey, query]);

  return (
    <Card className="flex flex-col gap-3 p-4">
      <div className="flex flex-wrap items-center justify-between gap-2">
        <h3 className="text-text-primary text-sm font-semibold">Reflection History</h3>
        <div className="flex gap-1">
          {(['daily', 'weekly', 'monthly'] as const).map((pt) => (
            <Button
              key={pt}
              variant={periodType === pt ? 'primary' : 'ghost'}
              size="sm"
              onClick={() => setPeriodType(pt)}
            >
              {pt.charAt(0).toUpperCase() + pt.slice(1)}
            </Button>
          ))}
        </div>
      </div>

      <div className="relative">
        <Search
          className="text-text-muted pointer-events-none absolute top-2.5 left-3 h-3.5 w-3.5"
          aria-hidden="true"
        />
        <Input
          aria-label="Search reflections"
          placeholder="Search wins, friction, notes..."
          value={query}
          onChange={(e) => setQuery(e.target.value)}
          className="pl-8 text-xs"
        />
      </div>

      {loading ? (
        <p className="text-text-muted py-3 text-xs">Loading reflections...</p>
      ) : items.length === 0 ? (
        <p className="text-text-muted py-3 text-xs">No saved reflections found.</p>
      ) : (
        <ul className="divide-border-subtle divide-y text-xs">
          {items.map((r) => (
            <li key={r.id} className="flex flex-col gap-1 py-2.5">
              <div className="flex items-center justify-between gap-2">
                {r.period_type === 'daily' ? (
                  <Link
                    to={`/daily/${r.period_key}`}
                    className={`metric-value font-semibold hover:underline ${
                      activeDate === r.period_key ? 'text-accent-hover' : 'text-text-primary'
                    }`}
                  >
                    {r.period_key}
                  </Link>
                ) : (
                  <span className="metric-value text-text-primary font-semibold">
                    {r.period_key}
                  </span>
                )}
                <div className="flex items-center gap-1.5">
                  {r.mood_rating !== null && <Badge tone="neutral">Mood {r.mood_rating}/5</Badge>}
                  {r.energy_rating !== null && (
                    <Badge tone="neutral">Energy {r.energy_rating}/5</Badge>
                  )}
                  {r.honesty_check_completed && <Badge tone="elite">Honest</Badge>}
                </div>
              </div>
              {r.wins_text && (
                <p className="text-text-secondary line-clamp-2 text-[11px]">
                  <span className="text-text-muted font-medium">Wins:</span> {r.wins_text}
                </p>
              )}
              {!r.wins_text && r.freeform_markdown && (
                <p className="text-text-secondary line-clamp-2 text-[11px]">
                  {r.freeform_markdown}
                </p>
              )}
            </li>
          ))}
        </ul>
      )}
    </Card>
  );
}
