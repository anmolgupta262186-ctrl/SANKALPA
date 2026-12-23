import {
  apiClient,
  getAccessToken,
  registerSessionExpiredHandler,
  setAccessToken,
  type AuthTokenResponse,
  type UserPublic,
} from '../src/lib/apiClient';
import { ApiError } from '../src/lib/errors';

const MOCK_USER: UserPublic = {
  id: '11111111-1111-1111-1111-111111111111',
  email: 'owner@example.com',
  display_name: 'Owner',
  role: 'user',
  is_active: true,
  last_login_at_utc: '2026-12-21T00:00:00Z',
  created_at_utc: '2026-12-21T00:00:00Z',
};

function makeAuthResponse(accessToken: string): AuthTokenResponse {
  return {
    access_token: accessToken,
    token_type: 'bearer',
    expires_in: 900,
    user: MOCK_USER,
  };
}

function jsonResponse(body: unknown, status = 200): Response {
  return new Response(JSON.stringify(body), {
    status,
    headers: { 'Content-Type': 'application/json' },
  });
}

function createDeferred<T>(): {
  promise: Promise<T>;
  resolve: (value: T) => void;
  reject: (reason?: unknown) => void;
} {
  let resolve!: (value: T) => void;
  let reject!: (reason?: unknown) => void;
  const promise = new Promise<T>((res, rej) => {
    resolve = res;
    reject = rej;
  });
  return { promise, resolve, reject };
}

function getAuthHeader(init?: RequestInit): string | null {
  return new Headers(init?.headers).get('Authorization');
}

const originalLocksDescriptor = Object.getOwnPropertyDescriptor(navigator, 'locks');

function setNavigatorLocks(locks: unknown): void {
  Object.defineProperty(navigator, 'locks', {
    configurable: true,
    writable: true,
    value: locks,
  });
}

function restoreNavigatorLocks(): void {
  if (originalLocksDescriptor) {
    Object.defineProperty(navigator, 'locks', originalLocksDescriptor);
  } else {
    delete (navigator as { locks?: unknown }).locks;
  }
}

afterEach(() => {
  setAccessToken(null);
  registerSessionExpiredHandler(null);
  restoreNavigatorLocks();
  vi.restoreAllMocks();
});

describe('apiClient refresh concurrency', () => {
  it('deduplicates three simultaneous same-tab 401 responses into a single refresh request', async () => {
    setAccessToken('expired-token');
    const refreshDeferred = createDeferred<Response>();
    let refreshCalls = 0;
    const retriedAuthHeaders: Array<string | null> = [];

    vi.spyOn(globalThis, 'fetch').mockImplementation(async (input, init) => {
      const url = String(input);
      if (url.endsWith('/auth/refresh')) {
        refreshCalls += 1;
        return refreshDeferred.promise;
      }
      const auth = getAuthHeader(init);
      if (auth === 'Bearer expired-token') {
        return jsonResponse(
          { error: { code: 'INVALID_ACCESS_TOKEN', message: 'Expired', details: {} } },
          401,
        );
      }
      retriedAuthHeaders.push(auth);
      if (url.endsWith('/settings')) {
        return jsonResponse({ user_id: MOCK_USER.id, version: 1 });
      }
      return jsonResponse(MOCK_USER);
    });

    const p1 = apiClient.getMe();
    const p2 = apiClient.getSettings();
    const p3 = apiClient.getMe();

    await Promise.resolve();
    await Promise.resolve();
    expect(refreshCalls).toBe(1);

    refreshDeferred.resolve(jsonResponse(makeAuthResponse('fresh-token')));

    const [r1, r2, r3] = await Promise.all([p1, p2, p3]);
    expect(r1.email).toBe('owner@example.com');
    expect(r2.version).toBe(1);
    expect(r3.email).toBe('owner@example.com');
    expect(refreshCalls).toBe(1);
    expect(retriedAuthHeaders).toEqual([
      'Bearer fresh-token',
      'Bearer fresh-token',
      'Bearer fresh-token',
    ]);
    expect(getAccessToken()).toBe('fresh-token');
  });

  it('retries a late 401 with the already-refreshed token without triggering another refresh or loop', async () => {
    setAccessToken('expired-token');
    const lateInitial401 = createDeferred<Response>();
    let meCalls = 0;
    let refreshCalls = 0;
    const retryAuthHeaders: Array<string | null> = [];

    vi.spyOn(globalThis, 'fetch').mockImplementation(async (input, init) => {
      const url = String(input);
      if (url.endsWith('/auth/refresh')) {
        refreshCalls += 1;
        return jsonResponse(makeAuthResponse('fresh-token'));
      }
      if (url.endsWith('/auth/me')) {
        meCalls += 1;
        const auth = getAuthHeader(init);
        if (auth === 'Bearer expired-token') {
          // Request A fails immediately; Request B's 401 arrives after refresh completes.
          if (meCalls === 1) {
            return jsonResponse(
              { error: { code: 'INVALID_ACCESS_TOKEN', message: 'Expired', details: {} } },
              401,
            );
          }
          return lateInitial401.promise;
        }
        retryAuthHeaders.push(auth);
        return jsonResponse(MOCK_USER);
      }
      return jsonResponse({}, 404);
    });

    const reqA = apiClient.getMe();
    const reqB = apiClient.getMe();

    const resA = await reqA;
    expect(resA.email).toBe('owner@example.com');
    expect(refreshCalls).toBe(1);
    expect(getAccessToken()).toBe('fresh-token');

    // Request B's stale 401 now arrives after Request A already cleared refreshInFlight.
    lateInitial401.resolve(
      jsonResponse(
        { error: { code: 'INVALID_ACCESS_TOKEN', message: 'Expired', details: {} } },
        401,
      ),
    );
    const resB = await reqB;
    expect(resB.email).toBe('owner@example.com');
    expect(refreshCalls).toBe(1);
    expect(retryAuthHeaders).toEqual(['Bearer fresh-token', 'Bearer fresh-token']);

    // Verify a retried stale 401 that still returns 401 rejects cleanly without looping.
    setAccessToken('old-token-2');
    const secondLate401 = createDeferred<Response>();
    let settingsCalls = 0;
    let secondRefreshCalls = 0;
    vi.spyOn(globalThis, 'fetch').mockImplementation(async (input, init) => {
      const url = String(input);
      if (url.endsWith('/auth/refresh')) {
        secondRefreshCalls += 1;
        return jsonResponse(makeAuthResponse('still-rejected-token'));
      }
      const auth = getAuthHeader(init);
      if (url.endsWith('/auth/me') && auth === 'Bearer old-token-2') {
        return jsonResponse(
          { error: { code: 'INVALID_ACCESS_TOKEN', message: 'Expired', details: {} } },
          401,
        );
      }
      if (url.endsWith('/settings')) {
        settingsCalls += 1;
        if (auth === 'Bearer old-token-2') {
          return secondLate401.promise;
        }
        return jsonResponse(
          { error: { code: 'INVALID_ACCESS_TOKEN', message: 'Still rejected', details: {} } },
          401,
        );
      }
      return jsonResponse(MOCK_USER);
    });

    const okA = apiClient.getMe();
    const failB = apiClient.getSettings();
    await okA;
    secondLate401.resolve(
      jsonResponse(
        { error: { code: 'INVALID_ACCESS_TOKEN', message: 'Expired', details: {} } },
        401,
      ),
    );
    await expect(failB).rejects.toMatchObject({ status: 401, code: 'INVALID_ACCESS_TOKEN' });
    expect(secondRefreshCalls).toBe(1);
    expect(settingsCalls).toBe(2);
  });

  it('serializes cross-tab refresh operations with Web Locks named sankalpa_auth_refresh', async () => {
    const requestedLockNames: string[] = [];
    let queue: Promise<void> = Promise.resolve();
    let activeLocks = 0;
    let maxConcurrentLocks = 0;

    setNavigatorLocks({
      request: (name: string, callback: () => Promise<unknown>) => {
        requestedLockNames.push(name);
        const run = queue.then(async () => {
          activeLocks += 1;
          maxConcurrentLocks = Math.max(maxConcurrentLocks, activeLocks);
          try {
            return await callback();
          } finally {
            activeLocks -= 1;
          }
        });
        queue = run.then(
          () => undefined,
          () => undefined,
        );
        return run;
      },
    });

    const tab1RefreshDeferred = createDeferred<Response>();
    const tab2RefreshDeferred = createDeferred<Response>();
    const events: string[] = [];
    let refreshCalls = 0;

    vi.spyOn(globalThis, 'fetch').mockImplementation(async (input) => {
      expect(String(input)).toContain('/auth/refresh');
      refreshCalls += 1;
      const callIndex = refreshCalls;
      events.push(`start-${callIndex}`);
      const res =
        callIndex === 1 ? await tab1RefreshDeferred.promise : await tab2RefreshDeferred.promise;
      events.push(`end-${callIndex}`);
      return res;
    });

    vi.resetModules();
    const tab1 = await import('../src/lib/apiClient');
    vi.resetModules();
    const tab2 = await import('../src/lib/apiClient');

    const pTab1 = tab1.apiClient.refresh();
    const pTab2 = tab2.apiClient.refresh();

    await Promise.resolve();
    await Promise.resolve();
    expect(requestedLockNames).toEqual(['sankalpa_auth_refresh', 'sankalpa_auth_refresh']);
    // Tab 2 must not start its refresh fetch until Tab 1 releases the lock.
    expect(refreshCalls).toBe(1);
    expect(events).toEqual(['start-1']);

    tab1RefreshDeferred.resolve(jsonResponse(makeAuthResponse('tab1-token-at2')));
    const res1 = await pTab1;
    expect(res1?.access_token).toBe('tab1-token-at2');
    expect(tab1.getAccessToken()).toBe('tab1-token-at2');

    // Now Tab 2 holds the lock and executes its refresh request.
    await Promise.resolve();
    await Promise.resolve();
    expect(refreshCalls).toBe(2);
    expect(events).toEqual(['start-1', 'end-1', 'start-2']);

    tab2RefreshDeferred.resolve(jsonResponse(makeAuthResponse('tab2-token-at3')));
    const res2 = await pTab2;
    expect(res2?.access_token).toBe('tab2-token-at3');
    expect(tab2.getAccessToken()).toBe('tab2-token-at3');
    expect(events).toEqual(['start-1', 'end-1', 'start-2', 'end-2']);
    expect(maxConcurrentLocks).toBe(1);
  });

  it('falls back to same-tab deduplication when Web Locks are missing or raise SecurityError', async () => {
    setNavigatorLocks(undefined);
    const refreshDeferred = createDeferred<Response>();
    let refreshCalls = 0;

    vi.spyOn(globalThis, 'fetch').mockImplementation(async () => {
      refreshCalls += 1;
      return refreshDeferred.promise;
    });

    const p1 = apiClient.refresh();
    const p2 = apiClient.refresh();
    await Promise.resolve();
    expect(refreshCalls).toBe(1);

    refreshDeferred.resolve(jsonResponse(makeAuthResponse('fallback-token')));
    const [r1, r2] = await Promise.all([p1, p2]);
    expect(r1?.access_token).toBe('fallback-token');
    expect(r2?.access_token).toBe('fallback-token');
    expect(getAccessToken()).toBe('fallback-token');

    // Also gracefully fall back when navigator.locks.request rejects with SecurityError.
    setNavigatorLocks({
      request: () => Promise.reject(new DOMException('Locks disabled', 'SecurityError')),
    });
    vi.spyOn(globalThis, 'fetch').mockResolvedValue(
      jsonResponse(makeAuthResponse('security-fallback-token')),
    );
    const r3 = await apiClient.refresh();
    expect(r3?.access_token).toBe('security-fallback-token');
    expect(getAccessToken()).toBe('security-fallback-token');
  });

  it('clears token and triggers session-expired handler when refresh fails', async () => {
    setAccessToken('expired-token');
    const onExpired = vi.fn();
    registerSessionExpiredHandler(onExpired);

    vi.spyOn(globalThis, 'fetch').mockImplementation(async (input) => {
      const url = String(input);
      if (url.endsWith('/auth/refresh')) {
        return jsonResponse(
          {
            error: {
              code: 'INVALID_REFRESH_TOKEN',
              message: 'Refresh session revoked.',
              details: {},
            },
          },
          401,
        );
      }
      return jsonResponse(
        {
          error: {
            code: 'INVALID_ACCESS_TOKEN',
            message: 'Access token expired.',
            details: {},
          },
        },
        401,
      );
    });

    let caught: unknown;
    try {
      await apiClient.getMe();
    } catch (err) {
      caught = err;
    }

    expect(caught).toBeInstanceOf(ApiError);
    expect(caught).toMatchObject({ status: 401, code: 'INVALID_ACCESS_TOKEN' });
    expect(getAccessToken()).toBeNull();
    expect(onExpired).toHaveBeenCalledTimes(1);
  });
});
