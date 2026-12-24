import {
  createContext,
  useCallback,
  useContext,
  useEffect,
  useMemo,
  useState,
  type ReactNode,
} from 'react';
import {
  apiClient,
  registerSessionExpiredHandler,
  setAccessToken,
  setApiOfflineMode,
  type AuthTokenResponse,
  type LoginRequest,
  type SetupRequest,
  type UserPublic,
} from '../../lib/apiClient';
import { extractErrorMessage } from '../../lib/errors';
import { purgeReadOnlyApiCache } from '../../lib/offlineCache';
import type { ConnectionState } from '../../components/SyncStatusBadge';

export type AuthStatus = 'loading' | 'needs_setup' | 'unauthenticated' | 'authenticated' | 'error';

interface AuthContextValue {
  status: AuthStatus;
  user: UserPublic | null;
  connectionStatus: ConnectionState;
  bootstrapError: { message: string; requestId: string | null } | null;
  retryBootstrap: () => Promise<void>;
  login: (payload: LoginRequest) => Promise<void>;
  setup: (payload: SetupRequest) => Promise<void>;
  logout: () => Promise<void>;
  updateUserDisplayName: (displayName: string) => void;
  applyAuthToken: (response: AuthTokenResponse) => void;
  handleAccountDeleted: () => Promise<void>;
}

const AuthContext = createContext<AuthContextValue | null>(null);

export function AuthProvider({ children }: { children: ReactNode }) {
  const [status, setStatus] = useState<AuthStatus>('loading');
  const [user, setUser] = useState<UserPublic | null>(null);
  const [connectionStatus, setConnectionStatus] = useState<ConnectionState>('checking');
  const [bootstrapError, setBootstrapError] = useState<{
    message: string;
    requestId: string | null;
  } | null>(null);

  const setConnState = useCallback((next: ConnectionState) => {
    setConnectionStatus(next);
    setApiOfflineMode(next === 'offline');
  }, []);

  const probeHealth = useCallback(async () => {
    if (typeof navigator !== 'undefined' && navigator.onLine === false) {
      setConnState('offline');
      return;
    }
    try {
      await apiClient.getHealth();
      setConnState('online');
    } catch {
      setConnState('offline');
    }
  }, [setConnState]);

  const bootstrap = useCallback(async () => {
    setStatus('loading');
    setBootstrapError(null);
    setConnState('checking');
    try {
      const setupStatus = await apiClient.getSetupStatus();
      setConnState('online');

      if (!setupStatus.initialized) {
        setAccessToken(null);
        setUser(null);
        await purgeReadOnlyApiCache();
        setStatus('needs_setup');
        return;
      }

      const refreshed = await apiClient.refresh();
      if (refreshed) {
        setUser(refreshed.user);
        setStatus('authenticated');
      } else {
        setAccessToken(null);
        setUser(null);
        await purgeReadOnlyApiCache();
        setStatus('unauthenticated');
      }
    } catch (err) {
      setConnState('offline');
      setBootstrapError(extractErrorMessage(err));
      setStatus('error');
    }
  }, [setConnState]);

  useEffect(() => {
    let active = true;
    const runInitialBootstrap = async () => {
      try {
        const setupStatus = await apiClient.getSetupStatus();
        if (!active) return;
        setConnState('online');

        if (!setupStatus.initialized) {
          setAccessToken(null);
          setUser(null);
          await purgeReadOnlyApiCache();
          if (!active) return;
          setStatus('needs_setup');
          return;
        }

        const refreshed = await apiClient.refresh();
        if (!active) return;
        if (refreshed) {
          setUser(refreshed.user);
          setStatus('authenticated');
        } else {
          setAccessToken(null);
          setUser(null);
          await purgeReadOnlyApiCache();
          if (!active) return;
          setStatus('unauthenticated');
        }
      } catch (err) {
        if (!active) return;
        setConnState('offline');
        setBootstrapError(extractErrorMessage(err));
        setStatus('error');
      }
    };
    void runInitialBootstrap();
    return () => {
      active = false;
    };
  }, [setConnState]);

  useEffect(() => {
    const handleOnline = () => {
      void probeHealth();
    };
    const handleOffline = () => {
      setConnState('offline');
    };
    const handleVisibility = () => {
      if (document.visibilityState === 'visible') {
        void probeHealth();
      }
    };
    window.addEventListener('online', handleOnline);
    window.addEventListener('offline', handleOffline);
    document.addEventListener('visibilitychange', handleVisibility);
    return () => {
      window.removeEventListener('online', handleOnline);
      window.removeEventListener('offline', handleOffline);
      document.removeEventListener('visibilitychange', handleVisibility);
    };
  }, [probeHealth, setConnState]);

  useEffect(() => {
    registerSessionExpiredHandler(() => {
      setAccessToken(null);
      setUser(null);
      void purgeReadOnlyApiCache();
      setStatus('unauthenticated');
    });
    return () => registerSessionExpiredHandler(null);
  }, []);

  const login = useCallback(
    async (payload: LoginRequest) => {
      const response = await apiClient.login(payload);
      await purgeReadOnlyApiCache();
      setAccessToken(response.access_token);
      setUser(response.user);
      setConnState('online');
      setStatus('authenticated');
    },
    [setConnState],
  );

  const setup = useCallback(
    async (payload: SetupRequest) => {
      const response = await apiClient.runSetup(payload);
      await purgeReadOnlyApiCache();
      setAccessToken(response.access_token);
      setUser(response.user);
      setConnState('online');
      setStatus('authenticated');
    },
    [setConnState],
  );

  const logout = useCallback(async () => {
    try {
      await apiClient.logout();
    } finally {
      setAccessToken(null);
      setUser(null);
      await purgeReadOnlyApiCache();
      setStatus('unauthenticated');
    }
  }, []);

  const applyAuthToken = useCallback(
    (response: AuthTokenResponse) => {
      setAccessToken(response.access_token);
      setUser(response.user);
      setConnState('online');
      setStatus('authenticated');
    },
    [setConnState],
  );

  const handleAccountDeleted = useCallback(async () => {
    setAccessToken(null);
    setUser(null);
    await purgeReadOnlyApiCache();
    try {
      const setupStatus = await apiClient.getSetupStatus();
      setConnState('online');
      setStatus(setupStatus.initialized ? 'unauthenticated' : 'needs_setup');
    } catch {
      setStatus('unauthenticated');
    }
  }, [setConnState]);

  const updateUserDisplayName = useCallback((displayName: string) => {
    setUser((prev) => (prev ? { ...prev, display_name: displayName } : prev));
  }, []);

  const value = useMemo<AuthContextValue>(
    () => ({
      status,
      user,
      connectionStatus,
      bootstrapError,
      retryBootstrap: bootstrap,
      login,
      setup,
      logout,
      updateUserDisplayName,
      applyAuthToken,
      handleAccountDeleted,
    }),
    [
      status,
      user,
      connectionStatus,
      bootstrapError,
      bootstrap,
      login,
      setup,
      logout,
      updateUserDisplayName,
      applyAuthToken,
      handleAccountDeleted,
    ],
  );

  return <AuthContext.Provider value={value}>{children}</AuthContext.Provider>;
}

// eslint-disable-next-line react-refresh/only-export-components
export function useAuth(): AuthContextValue {
  const ctx = useContext(AuthContext);
  if (!ctx) {
    throw new Error('useAuth must be used inside AuthProvider');
  }
  return ctx;
}
