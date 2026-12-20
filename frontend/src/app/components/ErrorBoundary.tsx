import { Component, type ErrorInfo, type ReactNode } from 'react';
import { Button } from '../../components/ui/Button';

interface ErrorBoundaryProps {
  children: ReactNode;
}

interface ErrorBoundaryState {
  hasError: boolean;
}

export class ErrorBoundary extends Component<ErrorBoundaryProps, ErrorBoundaryState> {
  state: ErrorBoundaryState = { hasError: false };

  static getDerivedStateFromError(): ErrorBoundaryState {
    return { hasError: true };
  }

  componentDidCatch(error: Error, info: ErrorInfo): void {
    console.error('Unhandled UI error boundary:', error.message, info.componentStack);
  }

  render(): ReactNode {
    if (this.state.hasError) {
      return (
        <div className="bg-canvas flex min-h-screen items-center justify-center p-6">
          <div className="bg-surface border-border-default max-w-md rounded-[var(--radius-lg)] border p-6 text-center">
            <h1 className="text-text-primary text-lg font-semibold">Unexpected interface error</h1>
            <p className="text-text-secondary mt-2 text-sm">
              SANKALPA encountered a display error. Reload the page to continue safely.
            </p>
            <Button variant="primary" className="mt-5" onClick={() => window.location.reload()}>
              Reload application
            </Button>
          </div>
        </div>
      );
    }
    return this.props.children;
  }
}
