import { useState } from 'react';
import { Link } from 'react-router';
import { ArrowRight, Calendar, FolderPlus, Plus } from 'lucide-react';
import { usePlatform } from '../../app/providers/PlatformProvider';
import { Badge } from '../../components/ui/Badge';
import { Button } from '../../components/ui/Button';
import { Card } from '../../components/ui/Card';
import { resolveColorHex, type TrackerRead } from '../../lib/platformTypes';
import { OnboardingChoiceCard } from '../onboarding/OnboardingChoiceCard';
import { QuickLogEntryModal } from '../trackers/QuickLogEntryModal';

export function DashboardPage() {
  const { standardTrackers, workspaces, openAddTracker, openCreateWorkspace, refreshPlatform } =
    usePlatform();
  const [quickLogTracker, setQuickLogTracker] = useState<TrackerRead | null>(null);

  const todayIso = new Date().toISOString().slice(0, 10);

  return (
    <div className="flex flex-col gap-5">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <h2 className="text-text-primary text-lg font-semibold tracking-tight">Dashboard</h2>
          <p className="text-text-muted text-xs">
            Today is <span className="metric-value text-text-secondary">{todayIso}</span> · Live
            overall scoring arrives in Milestone M4
          </p>
        </div>
        <div className="flex flex-wrap items-center gap-2">
          <Link
            to="/calendar"
            className="bg-surface border-border-default text-text-secondary hover:bg-surface-hover hover:text-text-primary inline-flex h-8 items-center gap-1.5 rounded-[var(--radius-sm)] border px-3 text-xs font-medium transition-colors"
          >
            <Calendar className="h-3.5 w-3.5" aria-hidden="true" />
            Calendar
          </Link>
          <Button variant="secondary" size="sm" onClick={openCreateWorkspace}>
            <FolderPlus className="h-3.5 w-3.5" aria-hidden="true" />
            Create Workspace
          </Button>
          <Button variant="primary" size="sm" onClick={openAddTracker}>
            <Plus className="h-3.5 w-3.5" aria-hidden="true" />
            Add Tracker
          </Button>
        </div>
      </div>

      {standardTrackers.length === 0 ? (
        <OnboardingChoiceCard
          onAddTracker={openAddTracker}
          onCreateWorkspace={openCreateWorkspace}
        />
      ) : (
        <div className="grid grid-cols-1 gap-4 lg:grid-cols-12">
          <Card className="flex flex-col gap-4 lg:col-span-8">
            <div className="flex items-center justify-between gap-2">
              <h3 className="text-text-primary text-[15px] font-semibold">Active Trackers</h3>
              <Link
                to="/trackers"
                className="text-accent-hover hover:text-text-primary inline-flex items-center gap-1 text-xs font-medium"
              >
                Open Studio
                <ArrowRight className="h-3.5 w-3.5" aria-hidden="true" />
              </Link>
            </div>
            <div className="grid grid-cols-1 gap-3 sm:grid-cols-2">
              {standardTrackers.slice(0, 6).map((tracker) => (
                <div
                  key={tracker.id}
                  className="bg-surface-elevated border-border-subtle flex items-center justify-between gap-3 rounded-[var(--radius-md)] border p-3.5"
                >
                  <div className="flex min-w-0 items-center gap-3">
                    <span
                      className="h-2.5 w-2.5 shrink-0 rounded-full"
                      style={{ backgroundColor: resolveColorHex(tracker.color_token) }}
                      aria-hidden="true"
                    />
                    <div className="min-w-0">
                      <Link
                        to={`/trackers/${tracker.id}`}
                        className="text-text-primary hover:text-accent-hover block truncate text-sm font-medium"
                      >
                        {tracker.name}
                      </Link>
                      <p className="text-text-muted text-[11px]">
                        {tracker.tracking_mode === 'yes_no' ? 'Yes/No' : 'Manual input'} ·{' '}
                        <span className="metric-value">{tracker.entry_count}</span> entries
                      </p>
                    </div>
                  </div>
                  <Button variant="secondary" size="sm" onClick={() => setQuickLogTracker(tracker)}>
                    Log
                  </Button>
                </div>
              ))}
            </div>
          </Card>

          <Card className="flex flex-col gap-3 lg:col-span-4">
            <div className="flex items-center justify-between gap-2">
              <h3 className="text-text-primary text-[15px] font-semibold">Workspaces</h3>
              <Badge tone="neutral">{workspaces.length}</Badge>
            </div>
            {workspaces.length === 0 ? (
              <p className="text-text-muted text-xs leading-relaxed">
                Your trackers are currently standalone. Create a workspace anytime to group them.
              </p>
            ) : (
              <ul className="flex flex-col gap-2">
                {workspaces.map((ws) => (
                  <li key={ws.id}>
                    <Link
                      to={`/w/${ws.slug}`}
                      className="bg-surface-elevated border-border-subtle hover:bg-surface-hover flex items-center justify-between rounded-[var(--radius-sm)] border px-3 py-2 text-sm transition-colors"
                    >
                      <span className="text-text-primary truncate font-medium">{ws.name}</span>
                      <span className="metric-value text-text-muted text-xs">
                        {ws.tracker_count}
                      </span>
                    </Link>
                  </li>
                ))}
              </ul>
            )}
            <div className="border-border-subtle mt-auto border-t pt-3">
              <p className="text-text-muted text-[11px] leading-relaxed">
                Interactive bento widget layout arrives in M3. Live overall Daily Performance Score
                v2.0.0 arrives in M4.
              </p>
            </div>
          </Card>
        </div>
      )}

      {quickLogTracker && (
        <QuickLogEntryModal
          isOpen={true}
          tracker={quickLogTracker}
          defaultDate={todayIso}
          onClose={() => setQuickLogTracker(null)}
          onSaved={() => {
            setQuickLogTracker(null);
            void refreshPlatform();
          }}
        />
      )}
    </div>
  );
}
