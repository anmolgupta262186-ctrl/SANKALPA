import { Link, useParams } from 'react-router';
import { ArrowLeft, CalendarClock } from 'lucide-react';
import { Badge } from '../../components/ui/Badge';
import { Button } from '../../components/ui/Button';
import { Card } from '../../components/ui/Card';
import type { RouteMeta } from '../../app/routes';

interface ModulePlaceholderPageProps {
  route: RouteMeta;
}

export function ModulePlaceholderPage({ route }: ModulePlaceholderPageProps) {
  const { date } = useParams<{ date?: string }>();
  const Icon = route.icon;

  return (
    <div className="mx-auto flex max-w-2xl flex-col gap-5 py-4">
      <Card className="flex flex-col gap-4 p-6">
        <div className="flex items-start justify-between gap-4">
          <div className="flex items-center gap-3">
            <div className="bg-surface-elevated border-border-default text-accent-hover flex h-11 w-11 items-center justify-center rounded-[var(--radius-md)] border">
              <Icon className="h-5 w-5" aria-hidden="true" />
            </div>
            <div>
              <h2 className="text-text-primary text-lg font-semibold">{route.label}</h2>
              <p className="text-text-muted text-xs">{route.group} Module</p>
            </div>
          </div>
          <Badge tone="accent">Scheduled: {route.milestone}</Badge>
        </div>

        {date && (
          <div className="bg-surface-elevated border-border-subtle text-text-secondary inline-flex w-fit items-center gap-2 rounded-[var(--radius-sm)] border px-3 py-1.5 text-xs">
            <CalendarClock className="h-3.5 w-3.5" aria-hidden="true" />
            <span className="metric-value">Selected date: {date}</span>
          </div>
        )}

        <p className="text-text-secondary text-sm leading-relaxed">{route.description}</p>

        <div className="border-border-subtle border-t pt-4">
          <p className="text-text-muted mb-2.5 text-xs font-semibold tracking-wider uppercase">
            Planned Capabilities
          </p>
          <ul className="flex flex-col gap-2">
            {route.plannedCapabilities.map((item) => (
              <li key={item} className="text-text-secondary flex items-center gap-2.5 text-sm">
                <span className="bg-accent h-1.5 w-1.5 rounded-full" aria-hidden="true" />
                {item}
              </li>
            ))}
          </ul>
        </div>

        <div className="border-border-subtle flex flex-wrap items-center gap-2.5 border-t pt-4">
          <Link to="/">
            <Button variant="secondary" size="sm">
              <ArrowLeft className="h-3.5 w-3.5" aria-hidden="true" />
              Back to Dashboard
            </Button>
          </Link>
          <Link to="/settings">
            <Button variant="primary" size="sm">
              Open Settings
            </Button>
          </Link>
        </div>
      </Card>
    </div>
  );
}
