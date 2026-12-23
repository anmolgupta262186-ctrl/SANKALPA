import { createContext, useCallback, useContext, useEffect, useState, type ReactNode } from 'react';
import { apiClient } from '../../lib/apiClient';
import type { TrackerRead, WorkspaceRead } from '../../lib/platformTypes';

interface PlatformContextValue {
  workspaces: WorkspaceRead[];
  standardTrackers: TrackerRead[];
  hidePrivateMode: boolean;
  userTimezone: string;
  weekStartDay: number;
  setHidePrivateMode: (val: boolean) => void;
  refreshPlatform: () => Promise<void>;
  openAddTracker: () => void;
  openCreateWorkspace: () => void;
}

const PlatformContext = createContext<PlatformContextValue | null>(null);

interface PlatformProviderProps {
  children: ReactNode;
  onOpenAddTracker: () => void;
  onOpenCreateWorkspace: () => void;
  refreshToken: number;
}

export function PlatformProvider({
  children,
  onOpenAddTracker,
  onOpenCreateWorkspace,
  refreshToken,
}: PlatformProviderProps) {
  const [workspaces, setWorkspaces] = useState<WorkspaceRead[]>([]);
  const [standardTrackers, setStandardTrackers] = useState<TrackerRead[]>([]);
  const [hidePrivateMode, setHidePrivateMode] = useState(false);
  const [userTimezone, setUserTimezone] = useState('Asia/Kolkata');
  const [weekStartDay, setWeekStartDay] = useState(1);

  const refreshPlatform = useCallback(async () => {
    try {
      const [ws, trks, settings] = await Promise.all([
        apiClient.listWorkspaces(false),
        apiClient.listTrackers({ includeArchived: false, includePrivate: false }),
        apiClient.getSettings(),
      ]);
      setWorkspaces(ws);
      setStandardTrackers(trks);
      setHidePrivateMode(settings.hide_private_mode);
      setUserTimezone(settings.timezone);
      setWeekStartDay(settings.week_start_day);
    } catch {
      // Keep current state cleanly if offline or mid-test mock
    }
  }, []);

  useEffect(() => {
    let active = true;
    const run = async () => {
      try {
        const [ws, trks, settings] = await Promise.all([
          apiClient.listWorkspaces(false),
          apiClient.listTrackers({ includeArchived: false, includePrivate: false }),
          apiClient.getSettings(),
        ]);
        if (!active) return;
        setWorkspaces(ws);
        setStandardTrackers(trks);
        setHidePrivateMode(settings.hide_private_mode);
        setUserTimezone(settings.timezone);
        setWeekStartDay(settings.week_start_day);
      } catch {
        // Keep current state cleanly if offline or mid-test mock
      }
    };
    void run();
    return () => {
      active = false;
    };
  }, [refreshToken]);

  return (
    <PlatformContext.Provider
      value={{
        workspaces,
        standardTrackers,
        hidePrivateMode,
        userTimezone,
        weekStartDay,
        setHidePrivateMode,
        refreshPlatform,
        openAddTracker: onOpenAddTracker,
        openCreateWorkspace: onOpenCreateWorkspace,
      }}
    >
      {children}
    </PlatformContext.Provider>
  );
}

// eslint-disable-next-line react-refresh/only-export-components
export function usePlatform(): PlatformContextValue {
  const ctx = useContext(PlatformContext);
  if (!ctx) {
    return {
      workspaces: [],
      standardTrackers: [],
      hidePrivateMode: false,
      userTimezone: 'Asia/Kolkata',
      weekStartDay: 1,
      setHidePrivateMode: () => {},
      refreshPlatform: async () => {},
      openAddTracker: () => {},
      openCreateWorkspace: () => {},
    };
  }
  return ctx;
}
