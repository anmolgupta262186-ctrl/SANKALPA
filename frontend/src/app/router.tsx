import { Navigate, Route, Routes } from 'react-router';
import { AppShell } from './layout/AppShell';
import { APP_ROUTES } from './routes';
import { DashboardPage } from '../features/dashboard/DashboardPage';
import { ModulePlaceholderPage } from '../features/placeholders/ModulePlaceholderPage';

export function AppRouter() {
  const dailyRoute = APP_ROUTES.find((r) => r.path === '/daily');

  return (
    <Routes>
      <Route element={<AppShell />}>
        <Route path="/" element={<DashboardPage />} />
        {APP_ROUTES.filter((r) => r.path !== '/').map((route) => (
          <Route
            key={route.path}
            path={route.path}
            element={<ModulePlaceholderPage route={route} />}
          />
        ))}
        {dailyRoute && (
          <Route path="/daily/:date" element={<ModulePlaceholderPage route={dailyRoute} />} />
        )}
        <Route path="*" element={<Navigate to="/" replace />} />
      </Route>
    </Routes>
  );
}
