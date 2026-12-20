import { Navigate, Route, Routes } from 'react-router';
import { Button } from '../components/ui/Button';
import { ErrorBanner } from '../components/ui/ErrorBanner';
import { Skeleton } from '../components/ui/Skeleton';
import { LoginPage } from '../features/auth/LoginPage';
import { SetupWizardPage } from '../features/auth/SetupWizardPage';
import { DashboardPage } from '../features/dashboard/DashboardPage';
import { ModulePlaceholderPage } from '../features/placeholders/ModulePlaceholderPage';
import { SettingsPage } from '../features/settings/SettingsPage';
import { AppShell } from './layout/AppShell';
import { useAuth } from './providers/AuthProvider';
import { APP_ROUTES } from './routes';

function BootstrapLoadingScreen() {
  return (
    <div className="bg-canvas flex min-h-screen items-center justify-center p-6">
      <div className="w-full max-w-md space-y-4">
        <Skeleton className="mx-auto h-10 w-10 rounded-[var(--radius-md)]" />
        <Skeleton className="mx-auto h-5 w-40" />
        <Skeleton className="h-36 w-full rounded-[var(--radius-md)]" />
      </div>
    </div>
  );
}

export function AppRouter() {
  const { status, user, connectionStatus, bootstrapError, retryBootstrap, logout } = useAuth();
  const dailyRoute = APP_ROUTES.find((r) => r.path === '/daily');

  if (status === 'loading') {
    return <BootstrapLoadingScreen />;
  }

  if (status === 'error') {
    return (
      <div className="bg-canvas flex min-h-screen items-center justify-center p-6">
        <div className="w-full max-w-md space-y-4">
          <ErrorBanner
            title="Cannot connect to local API"
            message={
              bootstrapError?.message ?? 'Ensure the SANKALPA backend is running on 127.0.0.1:8000.'
            }
            requestId={bootstrapError?.requestId}
          />
          <Button variant="primary" onClick={() => void retryBootstrap()} className="w-full">
            Retry connection
          </Button>
        </div>
      </div>
    );
  }

  if (status === 'needs_setup') {
    return (
      <Routes>
        <Route path="/setup" element={<SetupWizardPage />} />
        <Route path="*" element={<Navigate to="/setup" replace />} />
      </Routes>
    );
  }

  if (status === 'unauthenticated') {
    return (
      <Routes>
        <Route path="/login" element={<LoginPage />} />
        <Route path="*" element={<Navigate to="/login" replace />} />
      </Routes>
    );
  }

  return (
    <Routes>
      <Route
        element={
          <AppShell
            userDisplayName={user?.display_name}
            connectionStatus={connectionStatus}
            onLogout={() => void logout()}
          />
        }
      >
        <Route path="/" element={<DashboardPage />} />
        <Route path="/settings" element={<SettingsPage />} />
        {APP_ROUTES.filter((r) => r.path !== '/' && r.path !== '/settings').map((route) => (
          <Route
            key={route.path}
            path={route.path}
            element={<ModulePlaceholderPage route={route} />}
          />
        ))}
        {dailyRoute && (
          <Route path="/daily/:date" element={<ModulePlaceholderPage route={dailyRoute} />} />
        )}
        <Route path="/login" element={<Navigate to="/" replace />} />
        <Route path="/setup" element={<Navigate to="/" replace />} />
        <Route path="*" element={<Navigate to="/" replace />} />
      </Route>
    </Routes>
  );
}
