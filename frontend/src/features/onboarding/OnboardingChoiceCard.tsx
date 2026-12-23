import { Link } from 'react-router';
import { Calendar, FolderPlus, LayoutTemplate, Plus } from 'lucide-react';
import { Button } from '../../components/ui/Button';
import { Card } from '../../components/ui/Card';

interface OnboardingChoiceCardProps {
  onAddTracker: () => void;
  onCreateWorkspace: () => void;
}

export function OnboardingChoiceCard({
  onAddTracker,
  onCreateWorkspace,
}: OnboardingChoiceCardProps) {
  return (
    <Card className="flex flex-col gap-5 p-6">
      <div>
        <h2 className="text-text-primary text-lg font-semibold tracking-tight">
          Welcome to your calm command centre
        </h2>
        <p className="text-text-secondary mt-1 text-sm leading-relaxed">
          Start blank with your own custom trackers, pick from 10 ready-made starter templates, or
          simply mark days on the calendar — zero rigid categories required.
        </p>
      </div>

      <div className="grid grid-cols-1 gap-3 sm:grid-cols-2 lg:grid-cols-4">
        <div className="bg-surface-elevated border-border-subtle flex flex-col justify-between gap-3 rounded-[var(--radius-md)] border p-4">
          <div className="space-y-1.5">
            <div className="bg-accent-soft text-accent-hover flex h-8 w-8 items-center justify-center rounded-[var(--radius-sm)]">
              <Plus className="h-4 w-4" aria-hidden="true" />
            </div>
            <p className="text-text-primary text-sm font-semibold">Add Tracker</p>
            <p className="text-text-muted text-xs">
              Build a custom manual-input or Yes/No tracker with zero workspace required.
            </p>
          </div>
          <Button variant="primary" size="sm" onClick={onAddTracker}>
            Add Tracker
          </Button>
        </div>

        <div className="bg-surface-elevated border-border-subtle flex flex-col justify-between gap-3 rounded-[var(--radius-md)] border p-4">
          <div className="space-y-1.5">
            <div className="bg-surface border-border-default text-text-secondary flex h-8 w-8 items-center justify-center rounded-[var(--radius-sm)] border">
              <FolderPlus className="h-4 w-4" aria-hidden="true" />
            </div>
            <p className="text-text-primary text-sm font-semibold">Create Workspace</p>
            <p className="text-text-muted text-xs">
              Organize trackers into custom modules with categories and 1-level subcategories.
            </p>
          </div>
          <Button variant="secondary" size="sm" onClick={onCreateWorkspace}>
            Create Workspace
          </Button>
        </div>

        <div className="bg-surface-elevated border-border-subtle flex flex-col justify-between gap-3 rounded-[var(--radius-md)] border p-4">
          <div className="space-y-1.5">
            <div className="bg-surface border-border-default text-text-secondary flex h-8 w-8 items-center justify-center rounded-[var(--radius-sm)] border">
              <LayoutTemplate className="h-4 w-4" aria-hidden="true" />
            </div>
            <p className="text-text-primary text-sm font-semibold">Starter Templates</p>
            <p className="text-text-muted text-xs">
              Cherry-pick from 10 optional templates including Study, Nutrition, and Expenses.
            </p>
          </div>
          <Link
            to="/trackers?tab=templates"
            className="bg-surface border-border-default text-text-primary hover:bg-surface-hover inline-flex h-8 items-center justify-center rounded-[var(--radius-sm)] border px-3 text-xs font-medium transition-colors"
          >
            Browse Templates
          </Link>
        </div>

        <div className="bg-surface-elevated border-border-subtle flex flex-col justify-between gap-3 rounded-[var(--radius-md)] border p-4">
          <div className="space-y-1.5">
            <div className="bg-surface border-border-default text-text-secondary flex h-8 w-8 items-center justify-center rounded-[var(--radius-sm)] border">
              <Calendar className="h-4 w-4" aria-hidden="true" />
            </div>
            <p className="text-text-primary text-sm font-semibold">Mark Today</p>
            <p className="text-text-muted text-xs">
              Set a quick Green, Yellow, Red, or custom status with notes — no tracker needed.
            </p>
          </div>
          <Link
            to="/calendar"
            className="bg-surface border-border-default text-text-primary hover:bg-surface-hover inline-flex h-8 items-center justify-center rounded-[var(--radius-sm)] border px-3 text-xs font-medium transition-colors"
          >
            Open Calendar
          </Link>
        </div>
      </div>
    </Card>
  );
}
