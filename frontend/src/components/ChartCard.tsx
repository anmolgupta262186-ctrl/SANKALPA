import type { ReactNode } from 'react';
import { ResponsiveContainer } from 'recharts';
import { Card } from './ui/Card';

interface ChartCardProps {
  title: string;
  subtitle?: string;
  height?: number;
  headerRight?: ReactNode;
  children: ReactNode;
}

export function ChartCard({
  title,
  subtitle,
  height = 220,
  headerRight,
  children,
}: ChartCardProps) {
  return (
    <Card className="flex flex-col gap-4">
      <div className="flex items-start justify-between gap-3">
        <div>
          <h3 className="text-text-primary text-[15px] font-semibold">{title}</h3>
          {subtitle && <p className="text-text-muted mt-0.5 text-xs">{subtitle}</p>}
        </div>
        {headerRight}
      </div>
      <div className="w-full" style={{ height }}>
        <ResponsiveContainer width="100%" height="100%" minWidth={0} minHeight={height}>
          {children}
        </ResponsiveContainer>
      </div>
    </Card>
  );
}
