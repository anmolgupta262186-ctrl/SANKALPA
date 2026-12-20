import type { ReactNode } from 'react';

export type BadgeTone = 'neutral' | 'accent' | 'elite' | 'strong' | 'steady' | 'drift' | 'missing';

interface BadgeProps {
  tone?: BadgeTone;
  children: ReactNode;
  className?: string;
}

const TONE_CLASSES: Record<BadgeTone, string> = {
  neutral: 'bg-surface-elevated text-text-secondary border-border-default',
  accent: 'bg-accent-soft text-accent-hover border-accent/30',
  elite: 'bg-score-elite/12 text-score-elite border-score-elite/30',
  strong: 'bg-score-strong/12 text-score-strong border-score-strong/30',
  steady: 'bg-score-steady/12 text-score-steady border-score-steady/30',
  drift: 'bg-score-drift/12 text-score-drift border-score-drift/30',
  missing: 'bg-score-missing/20 text-text-secondary border-score-missing/40',
};

export function Badge({ tone = 'neutral', children, className = '' }: BadgeProps) {
  return (
    <span
      className={`inline-flex items-center gap-1 rounded-full border px-2.5 py-0.5 text-xs font-medium whitespace-nowrap ${TONE_CLASSES[tone]} ${className}`}
    >
      {children}
    </span>
  );
}
