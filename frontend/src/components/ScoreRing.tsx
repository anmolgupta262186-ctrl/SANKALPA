import { Badge, type BadgeTone } from './ui/Badge';

interface ScoreRingProps {
  score: number | null;
  loggedCount: number;
  totalCategories?: number;
  label?: string;
  coveragePct?: number | null;
  minCoveragePct?: number | null;
  isValidDay?: boolean;
  formulaVersion?: string | null;
  partialCount?: number;
  hasScoredTrackers?: boolean;
  missingPolicy?: string | null;
  compact?: boolean;
}

interface BandInfo {
  label: string;
  tone: BadgeTone;
  stroke: string;
}

function getScoreBand(params: {
  score: number | null;
  isValid: boolean;
  hasScoredTrackers: boolean;
  coverageMode: boolean;
}): BandInfo {
  const { score, isValid, hasScoredTrackers, coverageMode } = params;
  if (!hasScoredTrackers) {
    return {
      label: 'Not Configured',
      tone: 'neutral',
      stroke: 'var(--color-score-missing)',
    };
  }
  if (score === null || !isValid) {
    return {
      label: coverageMode ? 'Insufficient Data' : 'In Progress',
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
  coveragePct = null,
  minCoveragePct = null,
  isValidDay,
  formulaVersion = null,
  partialCount = 0,
  hasScoredTrackers = true,
  missingPolicy = null,
  compact = false,
}: ScoreRingProps) {
  const size = compact ? 120 : 148;
  const strokeWidth = compact ? 9 : 10;
  const radius = (size - strokeWidth) / 2;
  const circumference = 2 * Math.PI * radius;
  const coverageMode = isValidDay !== undefined || coveragePct !== null;
  const isValid = isValidDay !== undefined ? isValidDay : loggedCount >= 5;
  const hasNumericScore = hasScoredTrackers && score !== null && isValid;

  const band = getScoreBand({ score, isValid, hasScoredTrackers, coverageMode });
  const clamped = hasNumericScore ? Math.max(0, Math.min(100, score)) : 0;
  const offset = circumference - (clamped / 100) * circumference;

  const ariaLabel = !hasScoredTrackers
    ? `${label}: Not Configured`
    : !hasNumericScore
      ? `${label}: ${band.label}, ${loggedCount} of ${totalCategories} logged`
      : `${label}: ${clamped.toFixed(1)} out of 100 (${band.label}), ${loggedCount} of ${totalCategories} logged`;

  return (
    <div className="flex flex-col items-center gap-3 sm:flex-row sm:items-center sm:gap-6">
      <div
        className="relative flex shrink-0 items-center justify-center"
        style={{ width: size, height: size }}
      >
        <svg
          width={size}
          height={size}
          viewBox={`0 0 ${size} ${size}`}
          className="-rotate-90"
          role="img"
          aria-label={ariaLabel}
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
          <span
            className={`metric-value text-text-primary leading-none font-semibold ${
              compact ? 'text-[24px]' : 'text-[30px]'
            }`}
          >
            {hasNumericScore ? clamped.toFixed(1) : '—'}
          </span>
          <span className="text-text-muted mt-1 text-[11px] font-medium">/ 100</span>
        </div>
      </div>

      <div className="flex flex-col items-center gap-2 text-center sm:items-start sm:text-left">
        <p className="text-text-secondary text-xs font-medium tracking-wide uppercase">{label}</p>
        <div className="flex flex-wrap items-center justify-center gap-2 sm:justify-start">
          <Badge tone={band.tone}>{band.label}</Badge>
          {hasScoredTrackers && (
            <Badge tone="neutral">
              <span className="metric-value">
                {loggedCount}/{totalCategories}
              </span>
              logged
            </Badge>
          )}
          {coveragePct !== null && hasScoredTrackers && (
            <Badge tone="neutral">
              <span className="metric-value">{coveragePct.toFixed(1)}%</span> cov
            </Badge>
          )}
          {partialCount > 0 && <Badge tone="steady">{partialCount} partial</Badge>}
          {formulaVersion && <Badge tone="accent">{formulaVersion}</Badge>}
        </div>
        <p className="text-text-muted max-w-xs text-xs leading-relaxed">
          {!hasScoredTrackers
            ? 'Opt one or more trackers into scoring to compute your daily score.'
            : !hasNumericScore
              ? minCoveragePct !== null
                ? `Requires at least ${minCoveragePct.toFixed(0)}% coverage for a valid daily score. Missing data never defaults to zero.`
                : 'Requires at least 5 active categories for a valid daily score. Missing data never defaults to zero.'
              : `Calculated using ${missingPolicy ?? 'normalize_active'} policy${formulaVersion ? ` (${formulaVersion})` : ''}.`}
        </p>
      </div>
    </div>
  );
}
