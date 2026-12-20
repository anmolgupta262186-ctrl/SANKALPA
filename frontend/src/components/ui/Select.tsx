import { useId, type ReactNode, type SelectHTMLAttributes } from 'react';

interface SelectProps extends SelectHTMLAttributes<HTMLSelectElement> {
  label?: string;
  hint?: string;
  error?: string;
  children: ReactNode;
}

export function Select({
  label,
  hint,
  error,
  id,
  className = '',
  children,
  ...props
}: SelectProps) {
  const generatedId = useId();
  const selectId = id ?? generatedId;

  return (
    <div className="flex flex-col gap-1.5">
      {label && (
        <label htmlFor={selectId} className="text-text-secondary text-xs font-medium">
          {label}
        </label>
      )}
      <select
        id={selectId}
        aria-invalid={error ? 'true' : undefined}
        className={`bg-surface-elevated border-border-default text-text-primary focus:border-accent-hover h-10 w-full rounded-[var(--radius-sm)] border px-3 text-sm transition-colors duration-150 disabled:cursor-not-allowed disabled:opacity-50 ${
          error ? 'border-danger' : ''
        } ${className}`}
        {...props}
      >
        {children}
      </select>
      {error && <p className="text-danger text-xs">{error}</p>}
      {!error && hint && <p className="text-text-muted text-xs">{hint}</p>}
    </div>
  );
}
