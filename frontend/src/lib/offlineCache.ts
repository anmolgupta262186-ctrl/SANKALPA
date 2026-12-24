/** Read-only offline API cache lifecycle helpers (M6). */

export const READONLY_API_CACHE_NAME = 'sankalpa-readonly-api-v1';

/**
 * Purge cached read-only API responses from the browser Cache API.
 * Called on logout, session expiry, bootstrap unauthenticated/setup discovery,
 * before login/setup establish a session, and on account deletion so data never
 * survives sign-out or leaks across accounts.
 */
export async function purgeReadOnlyApiCache(): Promise<void> {
  if (typeof window === 'undefined' || !('caches' in window)) {
    return;
  }
  try {
    await window.caches.delete(READONLY_API_CACHE_NAME);
  } catch {
    // Best-effort cleanup; ignore storage errors in restricted browsing contexts.
  }
}

/**
 * Purge cached scoring responses (including /api/v1/dashboard/today, which embeds
 * today_score) when hide_private_mode is enabled so unredacted private scoring
 * snapshots cannot remain in the read-only offline cache (H-1).
 */
export async function purgeCachedScoringResponses(): Promise<void> {
  if (
    typeof window === 'undefined' ||
    !('caches' in window) ||
    typeof window.caches?.open !== 'function'
  ) {
    return;
  }
  try {
    const cache = await window.caches.open(READONLY_API_CACHE_NAME);
    const keys = await cache.keys();
    await Promise.all(
      keys.map(async (request) => {
        try {
          const parsed = new URL(request.url, window.location.origin);
          if (
            parsed.pathname.startsWith('/api/v1/scoring/') ||
            parsed.pathname === '/api/v1/dashboard/today'
          ) {
            await cache.delete(request);
          }
        } catch {
          // Ignore malformed cache keys.
        }
      }),
    );
  } catch {
    // Best-effort cleanup; ignore storage errors in restricted browsing contexts.
  }
}
