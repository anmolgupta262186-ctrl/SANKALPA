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
  type LoginRequest,
  type SetupRequest,
  type UserPublic,
} from '../../lib/apiClient';
import { extractErrorMessage } from '../../lib/errors';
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

  const bootstrap = useCallback(async () => {
    setStatus('loading');
    setBootstrapError(null);
    setConnectionStatus('checking');
    try {
      const setupStatus = await apiClient.getSetupStatus();
      setConnectionStatus('online');

      if (!setupStatus.initialized) {
        setAccessToken(null);
        setUser(null);
        setStatus('needs_setup');
        return;
      }

      const refreshed = await apiClient.refresh();
      if (refreshed) {
        setUser(refreshed.user);
        setStatus('authenticated');
      } else {
        setUser(null);
        setStatus('unauthenticated');
      }
    } catch (err) {
      setConnectionStatus('offline');
      setBootstrapError(extractErrorMessage(err));
      setStatus('error');
    }
  }, []);

  useEffect(() => {
    let active = true;
    const runInitialBootstrap = async () => {
      try {
        const setupStatus = await apiClient.getSetupStatus();
        if (!active) return;
        setConnectionStatus('online');

        if (!setupStatus.initialized) {
          setAccessToken(null);
          setUser(null);
          setStatus('needs_setup');
          return;
        }

        const refreshed = await apiClient.refresh();
        if (!active) return;
        if (refreshed) {
          setUser(refreshed.user);
          setStatus('authenticated');
        } else {
          setUser(null);
          setStatus('unauthenticated');
        }
      } catch (err) {
        if (!active) return;
        setConnectionStatus('offline');
        setBootstrapError(extractErrorMessage(err));
        setStatus('error');
      }
    };
    void runInitialBootstrap();
    return () => {
      active = false;
    };
  }, []);

  useEffect(() => {
    registerSessionExpiredHandler(() => {
      setAccessToken(null);
      setUser(null);
      setStatus('unauthenticated');
    });
    return () => registerSessionExpiredHandler(null);
  }, []);

  const login = useCallback(async (payload: LoginRequest) => {
    const response = await apiClient.login(payload);
    setAccessToken(response.access_token);
    setUser(response.user);
    setConnectionStatus('online');
    setStatus('authenticated');
  }, []);

  const setup = useCallback(async (payload: SetupRequest) => {
    const response = await apiClient.runSetup(payload);
    setAccessToken(response.access_token);
    setUser(response.user);
    setConnectionStatus('online');
    setStatus('authenticated');
  }, []);

  const logout = useCallback(async () => {
    try {
      await apiClient.logout();
    } finally {
      setAccessToken(null);
      setUser(null);
      setStatus('unauthenticated');
    }
  }, []);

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
