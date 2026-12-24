import { lazy, Suspense } from 'react';
import { Navigate, Route, Routes } from 'react-router';
import { Button } from '../components/ui/Button';
import { ErrorBanner } from '../components/ui/ErrorBanner';
import { Skeleton } from '../components/ui/Skeleton';
import { LoginPage } from '../features/auth/LoginPage';
import { AppShell } from './layout/AppShell';
import { useAuth } from './providers/AuthProvider';
import { usePlatform } from './providers/PlatformProvider';
import { getLocalTodayIso } from '../lib/format';
import { APP_ROUTES, LEGACY_REDIRECT_ROUTES } from './routes';

const SetupWizardPage = lazy(() =>
  import('../features/auth/SetupWizardPage').then((m) => ({ default: m.SetupWizardPage })),
);
const ForgotPasswordPage = lazy(() =>
  import('../features/auth/ForgotPasswordPage').then((m) => ({ default: m.ForgotPasswordPage })),
);
const ResetPasswordPage = lazy(() =>
  import('../features/auth/ResetPasswordPage').then((m) => ({ default: m.ResetPasswordPage })),
);
const DashboardPage = lazy(() =>
  import('../features/dashboard/DashboardPage').then((m) => ({ default: m.DashboardPage })),
);
const DailyInspectorPage = lazy(() =>
  import('../features/calendar/DailyInspectorPage').then((m) => ({
    default: m.DailyInspectorPage,
  })),
);
const CalendarPage = lazy(() =>
  import('../features/calendar/CalendarPage').then((m) => ({ default: m.CalendarPage })),
);
const TrackersStudioPage = lazy(() =>
  import('../features/trackers/TrackersStudioPage').then((m) => ({
    default: m.TrackersStudioPage,
  })),
);
const TrackerDetailPage = lazy(() =>
  import('../features/trackers/TrackerDetailPage').then((m) => ({
    default: m.TrackerDetailPage,
  })),
);
const ScoringPage = lazy(() =>
  import('../features/scoring/ScoringPage').then((m) => ({ default: m.ScoringPage })),
);
const WorkspacePage = lazy(() =>
  import('../features/workspaces/WorkspacePage').then((m) => ({ default: m.WorkspacePage })),
);
const AnalyticsPage = lazy(() =>
  import('../features/analytics/AnalyticsPage').then((m) => ({ default: m.AnalyticsPage })),
);
const ModulePlaceholderPage = lazy(() =>
  import('../features/placeholders/ModulePlaceholderPage').then((m) => ({
    default: m.ModulePlaceholderPage,
  })),
);
const SettingsPage = lazy(() =>
  import('../features/settings/SettingsPage').then((m) => ({ default: m.SettingsPage })),
);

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

function RouteLoadingFallback() {
  return (
    <div className="flex flex-col gap-4" aria-label="Loading page">
      <Skeleton className="h-8 w-48" />
      <div className="grid grid-cols-1 gap-4 md:grid-cols-2">
        <Skeleton className="h-36 w-full" />
        <Skeleton className="h-36 w-full" />
      </div>
      <Skeleton className="h-56 w-full" />
    </div>
  );
}

export function AppRouter() {
  const { status, user, connectionStatus, bootstrapError, retryBootstrap, logout } = useAuth();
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
      <Suspense fallback={<BootstrapLoadingScreen />}>
        <Routes>
          <Route path="/setup" element={<SetupWizardPage />} />
          <Route path="*" element={<Navigate to="/setup" replace />} />
        </Routes>
      </Suspense>
    );
  }

  if (status === 'unauthenticated') {
    return (
      <Suspense fallback={<BootstrapLoadingScreen />}>
        <Routes>
          <Route path="/login" element={<LoginPage />} />
          <Route path="/forgot-password" element={<ForgotPasswordPage />} />
          <Route path="/reset-password" element={<ResetPasswordPage />} />
          <Route path="*" element={<Navigate to="/login" replace />} />
        </Routes>
      </Suspense>
    );
  }

  return (
    <Suspense fallback={<RouteLoadingFallback />}>
      <Routes>
        <Route
          element={
            <AppShell
              key={user?.id ?? 'anon'}
              userDisplayName={user?.display_name}
              connectionStatus={connectionStatus}
              onLogout={() => void logout()}
            />
          }
        >
          <Route
            path="/"
            element={
              <Suspense fallback={<RouteLoadingFallback />}>
                <DashboardPage />
              </Suspense>
            }
          />
          <Route path="/daily" element={<DailyTodayRedirect />} />
          <Route
            path="/daily/:date"
            element={
              <Suspense fallback={<RouteLoadingFallback />}>
                <DailyInspectorPage />
              </Suspense>
            }
          />
          <Route
            path="/calendar"
            element={
              <Suspense fallback={<RouteLoadingFallback />}>
                <CalendarPage />
              </Suspense>
            }
          />
          <Route
            path="/trackers"
            element={
              <Suspense fallback={<RouteLoadingFallback />}>
                <TrackersStudioPage />
              </Suspense>
            }
          />
          <Route
            path="/trackers/new"
            element={
              <Suspense fallback={<RouteLoadingFallback />}>
                <TrackersStudioPage />
              </Suspense>
            }
          />
          <Route
            path="/trackers/:id"
            element={
              <Suspense fallback={<RouteLoadingFallback />}>
                <TrackerDetailPage />
              </Suspense>
            }
          />
          <Route
            path="/scoring"
            element={
              <Suspense fallback={<RouteLoadingFallback />}>
                <ScoringPage />
              </Suspense>
            }
          />
          <Route
            path="/w/:slug"
            element={
              <Suspense fallback={<RouteLoadingFallback />}>
                <WorkspacePage />
              </Suspense>
            }
          />
          <Route
            path="/analytics"
            element={
              <Suspense fallback={<RouteLoadingFallback />}>
                <AnalyticsPage />
              </Suspense>
            }
          />
          {telemetryRoute && (
            <Route
              path="/telemetry"
              element={
                <Suspense fallback={<RouteLoadingFallback />}>
                  <ModulePlaceholderPage route={telemetryRoute} />
                </Suspense>
              }
            />
          )}
          <Route
            path="/settings"
            element={
              <Suspense fallback={<RouteLoadingFallback />}>
                <SettingsPage />
              </Suspense>
            }
          />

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
    </Suspense>
  );
}
