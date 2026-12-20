import type { ReactNode } from 'react';

interface EmptyStateProps {
  icon?: ReactNode;
  title: string;
  description: string;
  action?: ReactNode;
}

export function EmptyState({ icon, title, description, action }: EmptyStateProps) {
  return (
    <div className="bg-surface border-border-default flex flex-col items-center justify-center rounded-[var(--radius-md)] border px-6 py-10 text-center">
      {icon && (
        <div className="bg-surface-elevated border-border-subtle text-text-secondary mb-3 flex h-11 w-11 items-center justify-center rounded-full border">
          {icon}
        </div>
      )}
      <h3 className="text-text-primary text-sm font-semibold">{title}</h3>
      <p className="text-text-secondary mt-1.5 max-w-md text-sm leading-relaxed">{description}</p>
      {action && <div className="mt-5">{action}</div>}
    </div>
  );
}
