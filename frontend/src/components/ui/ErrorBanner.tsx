import { AlertTriangle } from 'lucide-react';
import { Button } from './Button';

interface ErrorBannerProps {
  title?: string;
  message: string;
  requestId?: string | null;
  onRetry?: () => void;
}

export function ErrorBanner({
  title = 'Something went wrong',
  message,
  requestId,
  onRetry,
}: ErrorBannerProps) {
  return (
    <div
      role="alert"
      className="bg-danger/10 border-danger/30 flex flex-col gap-3 rounded-[var(--radius-md)] border p-4 sm:flex-row sm:items-start sm:justify-between"
    >
      <div className="flex items-start gap-3">
        <AlertTriangle className="text-danger mt-0.5 h-4 w-4 shrink-0" aria-hidden="true" />
        <div className="min-w-0">
          <p className="text-text-primary text-sm font-medium">{title}</p>
          <p className="text-text-secondary mt-0.5 text-sm">{message}</p>
          {requestId && (
            <p className="text-text-muted metric-value mt-1 text-xs">Request ID: {requestId}</p>
          )}
        </div>
      </div>
      {onRetry && (
        <Button variant="secondary" size="sm" onClick={onRetry} className="shrink-0">
          Retry
        </Button>
      )}
    </div>
  );
}
