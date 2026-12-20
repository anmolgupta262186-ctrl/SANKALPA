import { Badge, type BadgeTone } from './ui/Badge';

interface ScoreRingProps {
  score: number | null;
  loggedCount: number;
  totalCategories?: number;
  label?: string;
}

interface BandInfo {
  label: string;
  tone: BadgeTone;
  stroke: string;
}

function getScoreBand(score: number | null, loggedCount: number): BandInfo {
  if (score === null || loggedCount < 5) {
    return {
      label: 'In Progress',
      tone: 'missing',
      stroke: 'var(--color-score-missing)',
    };
  }
  if (score >= 85) {
    return { label: 'Elite', tone: 'elite', stroke: 'var(--color-score-elite)' };
  }
  if (score >= 70) {
    return { label: 'Strong', tone: 'strong', stroke: 'var(--color-score-strong)' };
  }
  if (score >= 50) {
    return { label: 'Steady', tone: 'steady', stroke: 'var(--color-score-steady)' };
  }
  return { label: 'Drift', tone: 'drift', stroke: 'var(--color-score-drift)' };
}

export function ScoreRing({
  score,
  loggedCount,
  totalCategories = 10,
  label = 'Daily Performance Score',
}: ScoreRingProps) {
  const size = 148;
  const strokeWidth = 10;
  const radius = (size - strokeWidth) / 2;
  const circumference = 2 * Math.PI * radius;
  const band = getScoreBand(score, loggedCount);
  const clamped = score === null || loggedCount < 5 ? 0 : Math.max(0, Math.min(100, score));
  const offset = circumference - (clamped / 100) * circumference;

  return (
    <div className="flex flex-col items-center gap-3 sm:flex-row sm:items-center sm:gap-6">
      <div className="relative flex h-[148px] w-[148px] shrink-0 items-center justify-center">
        <svg
          width={size}
          height={size}
          viewBox={`0 0 ${size} ${size}`}
          className="-rotate-90"
          role="img"
          aria-label={
            score === null || loggedCount < 5
              ? `${label}: In Progress, ${loggedCount} of ${totalCategories} logged`
              : `${label}: ${clamped.toFixed(1)} out of 100 (${band.label}), ${loggedCount} of ${totalCategories} logged`
          }
        >
          <circle
            cx={size / 2}
            cy={size / 2}
            r={radius}
            fill="none"
            stroke="var(--color-border-subtle)"
            strokeWidth={strokeWidth}
          />
          <circle
            cx={size / 2}
            cy={size / 2}
            r={radius}
            fill="none"
            stroke={band.stroke}
            strokeWidth={strokeWidth}
            strokeLinecap="round"
            strokeDasharray={circumference}
            strokeDashoffset={offset}
            className="transition-[stroke-dashoffset] duration-300 ease-out"
          />
        </svg>
        <div className="absolute inset-0 flex flex-col items-center justify-center text-center">
          <span className="metric-value text-text-primary text-[30px] leading-none font-semibold">
            {score === null || loggedCount < 5 ? '—' : clamped.toFixed(1)}
          </span>
          <span className="text-text-muted mt-1 text-[11px] font-medium">/ 100</span>
        </div>
      </div>

      <div className="flex flex-col items-center gap-2 text-center sm:items-start sm:text-left">
        <p className="text-text-secondary text-xs font-medium tracking-wide uppercase">{label}</p>
        <div className="flex flex-wrap items-center justify-center gap-2 sm:justify-start">
          <Badge tone={band.tone}>{band.label}</Badge>
          <Badge tone="neutral">
            <span className="metric-value">
              {loggedCount}/{totalCategories}
            </span>
            logged
          </Badge>
        </div>
        <p className="text-text-muted max-w-xs text-xs leading-relaxed">
          {score === null || loggedCount < 5
            ? 'Requires at least 5 active categories for a valid daily score. Missing data never defaults to zero.'
            : 'Normalized across active categories only (normalize_active policy, formula v1.0.0).'}
        </p>
      </div>
    </div>
  );
}
