/**
 * Self-contained Service Worker URL matching rules (M6 / M-4).
 *
 * IMPORTANT: Workbox generateSW serializes urlPattern functions via
 * Function.prototype.toString() directly into dist/sw.js. Each exported
 * predicate MUST remain 100% self-contained with ZERO references to
 * module-level constants or helper functions.
 */

export function isNetworkOnlyApiRequest({ url, request }: { url: URL; request: Request }): boolean {
  if (request.method !== 'GET') return false;
  const p = url.pathname;
  if (!p.startsWith('/api/')) return false;
  if (
    p.startsWith('/api/v1/auth/') ||
    p.startsWith('/api/v1/setup/') ||
    p.startsWith('/api/v1/export') ||
    p.startsWith('/api/v1/backups') ||
    p.startsWith('/api/v1/vault') ||
    p.startsWith('/api/v1/account') ||
    p === '/api/v1/health' ||
    p.startsWith('/api/v1/trackers/')
  ) {
    return true;
  }
  const falsyValues = new Set(['', 'false', '0', 'no', 'off', 'f', 'n']);
  for (const [rawKey, rawVal] of url.searchParams.entries()) {
    const key = rawKey.trim().toLowerCase();
    const val = rawVal.trim().toLowerCase();
    if (key === 'include_private' && !falsyValues.has(val)) {
      return true;
    }
    if (key === 'visibility' && val === 'private') {
      return true;
    }
  }
  return false;
}

export function isReadOnlyCacheableApiRequest({
  url,
  request,
}: {
  url: URL;
  request: Request;
}): boolean {
  if (request.method !== 'GET') return false;
  const falsyValues = new Set(['', 'false', '0', 'no', 'off', 'f', 'n']);
  for (const [rawKey, rawVal] of url.searchParams.entries()) {
    const key = rawKey.trim().toLowerCase();
    const val = rawVal.trim().toLowerCase();
    if (key === 'include_private' && !falsyValues.has(val)) {
      return false;
    }
    if (key === 'visibility' && val === 'private') {
      return false;
    }
  }
  const p = url.pathname;
  if (
    p === '/api/v1/dashboard/today' ||
    p === '/api/v1/workspaces' ||
    p === '/api/v1/trackers' ||
    p === '/api/v1/calendar/month' ||
    p === '/api/v1/calendar/heatmap' ||
    p === '/api/v1/calendar/week' ||
    p === '/api/v1/scoring/range' ||
    p === '/api/v1/scoring/formulas' ||
    p === '/api/v1/gamification/profile' ||
    p === '/api/v1/gamification/achievements' ||
    p === '/api/v1/settings'
  ) {
    return true;
  }
  if (/^\/api\/v1\/calendar\/day\/\d{4}-\d{2}-\d{2}\/summaries$/.test(p)) {
    return true;
  }
  if (/^\/api\/v1\/scoring\/daily\/\d{4}-\d{2}-\d{2}$/.test(p)) {
    return true;
  }
  if (/^\/api\/v1\/analytics\/(?:overview|trends|breakdown|compare|correlations)$/.test(p)) {
    return true;
  }
  return false;
}
