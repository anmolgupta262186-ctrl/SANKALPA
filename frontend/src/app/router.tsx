import { Navigate, Route, Routes } from 'react-router';
import { Button } from '../components/ui/Button';
import { ErrorBanner } from '../components/ui/ErrorBanner';
import { Skeleton } from '../components/ui/Skeleton';
import { ForgotPasswordPage } from '../features/auth/ForgotPasswordPage';
import { LoginPage } from '../features/auth/LoginPage';
import { ResetPasswordPage } from '../features/auth/ResetPasswordPage';
import { SetupWizardPage } from '../features/auth/SetupWizardPage';
import { CalendarPage } from '../features/calendar/CalendarPage';
import { DailyInspectorPage } from '../features/calendar/DailyInspectorPage';
import { DashboardPage } from '../features/dashboard/DashboardPage';
import { ModulePlaceholderPage } from '../features/placeholders/ModulePlaceholderPage';
import { ScoringPage } from '../features/scoring/ScoringPage';
import { SettingsPage } from '../features/settings/SettingsPage';
import { TrackerDetailPage } from '../features/trackers/TrackerDetailPage';
import { TrackersStudioPage } from '../features/trackers/TrackersStudioPage';
import { WorkspacePage } from '../features/workspaces/WorkspacePage';
import { AppShell } from './layout/AppShell';
import { useAuth } from './providers/AuthProvider';
import { usePlatform } from './providers/PlatformProvider';
import { getLocalTodayIso } from '../lib/format';
import { APP_ROUTES, LEGACY_REDIRECT_ROUTES } from './routes';

function DailyTodayRedirect() {
  const { userTimezone } = usePlatform();
  return <Navigate to={`/daily/${getLocalTodayIso(userTimezone)}`} replace />;
}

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
  const analyticsRoute = APP_ROUTES.find((r) => r.path === '/analytics');
  const telemetryRoute = APP_ROUTES.find((r) => r.path === '/telemetry');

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
        <Route path="/forgot-password" element={<ForgotPasswordPage />} />
        <Route path="/reset-password" element={<ResetPasswordPage />} />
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
        <Route path="/daily" element={<DailyTodayRedirect />} />
        <Route path="/daily/:date" element={<DailyInspectorPage />} />
        <Route path="/calendar" element={<CalendarPage />} />
        <Route path="/trackers" element={<TrackersStudioPage />} />
        <Route path="/trackers/new" element={<TrackersStudioPage />} />
        <Route path="/trackers/:id" element={<TrackerDetailPage />} />
        <Route path="/scoring" element={<ScoringPage />} />
        <Route path="/w/:slug" element={<WorkspacePage />} />
        {analyticsRoute && (
          <Route path="/analytics" element={<ModulePlaceholderPage route={analyticsRoute} />} />
        )}
        {telemetryRoute && (
          <Route path="/telemetry" element={<ModulePlaceholderPage route={telemetryRoute} />} />
        )}
        <Route path="/settings" element={<SettingsPage />} />

        {/* Legacy M1 domain routes redirected cleanly (ARD-12) */}
        {LEGACY_REDIRECT_ROUTES.map((legacyPath) => (
          <Route
            key={legacyPath}
            path={legacyPath}
            element={<Navigate to="/trackers?tab=templates" replace />}
          />
        ))}

        <Route path="/login" element={<Navigate to="/" replace />} />
        <Route path="/setup" element={<Navigate to="/" replace />} />
        <Route path="*" element={<Navigate to="/" replace />} />
      </Route>
    </Routes>
  );
}
