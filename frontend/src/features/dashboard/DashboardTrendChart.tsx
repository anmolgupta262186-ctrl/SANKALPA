import {
  CartesianGrid,
  Line,
  LineChart,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from 'recharts';

export interface DashboardTrendChartPoint {
  date: string;
  score: number | null;
  logged: number;
}

interface DashboardTrendChartProps {
  data: DashboardTrendChartPoint[];
}

export default function DashboardTrendChart({ data }: DashboardTrendChartProps) {
  return (
    <div className="h-40 w-full">
      <ResponsiveContainer width="100%" height="100%" minWidth={0} minHeight={160}>
        <LineChart data={data} margin={{ top: 8, right: 8, bottom: 0, left: -24 }}>
          <CartesianGrid stroke="#1f2631" strokeDasharray="3 3" vertical={false} />
          <XAxis
            dataKey="date"
            tick={{ fill: '#6e7b8f', fontSize: 10 }}
            axisLine={{ stroke: '#252d3a' }}
            tickLine={false}
            minTickGap={16}
          />
          <YAxis
            domain={[0, 100]}
            tick={{ fill: '#6e7b8f', fontSize: 10 }}
            axisLine={false}
            tickLine={false}
          />
          <Tooltip
            contentStyle={{
              backgroundColor: '#181e27',
              borderColor: '#252d3a',
              borderRadius: 8,
              fontSize: 11,
              color: '#f3f5f8',
            }}
          />
          <Line
            type="monotone"
            dataKey="score"
            name="Score"
            stroke="#6366f1"
            strokeWidth={2}
            dot={{ r: 2.5, fill: '#818cf8' }}
            connectNulls={false}
            isAnimationActive={false}
          />
        </LineChart>
      </ResponsiveContainer>
    </div>
  );
}
