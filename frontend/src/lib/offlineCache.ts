/** Read-only offline API cache lifecycle helpers (M6). */

export const READONLY_API_CACHE_NAME = 'sankalpa-readonly-api-v1';

/**
 * Purge cached read-only API responses from the browser Cache API.
 * Called on logout, session expiry, and account deletion so sensitive data
 * never survives sign-out.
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
