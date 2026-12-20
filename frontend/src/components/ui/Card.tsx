import type { HTMLAttributes, ReactNode } from 'react';

interface CardProps extends HTMLAttributes<HTMLDivElement> {
  elevated?: boolean;
  children: ReactNode;
}

export function Card({ elevated = false, className = '', children, ...props }: CardProps) {
  const surfaceClass = elevated ? 'bg-surface-elevated' : 'bg-surface';
  return (
    <div
      className={`${surfaceClass} border-border-default rounded-[var(--radius-md)] border p-4 sm:p-5 ${className}`}
      {...props}
    >
      {children}
    </div>
  );
}
