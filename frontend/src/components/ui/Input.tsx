import { useId, type InputHTMLAttributes } from 'react';

interface InputProps extends InputHTMLAttributes<HTMLInputElement> {
  label?: string;
  hint?: string;
  error?: string;
}

export function Input({ label, hint, error, id, className = '', ...props }: InputProps) {
  const generatedId = useId();
  const inputId = id ?? generatedId;

  return (
    <div className="flex flex-col gap-1.5">
      {label && (
        <label htmlFor={inputId} className="text-text-secondary text-xs font-medium">
          {label}
        </label>
      )}
      <input
        id={inputId}
        aria-invalid={error ? 'true' : undefined}
        className={`bg-surface-elevated border-border-default text-text-primary placeholder:text-text-muted focus:border-accent-hover h-10 w-full rounded-[var(--radius-sm)] border px-3 text-sm transition-colors duration-150 disabled:cursor-not-allowed disabled:opacity-50 ${
          error ? 'border-danger' : ''
        } ${className}`}
        {...props}
      />
      {error && <p className="text-danger text-xs">{error}</p>}
      {!error && hint && <p className="text-text-muted text-xs">{hint}</p>}
    </div>
  );
}
