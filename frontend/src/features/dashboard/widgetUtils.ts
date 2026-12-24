import type { DashboardTodayRead, DashboardWidgetRead } from '../../lib/platformTypes';

export function getWidgetTitle(widget: DashboardWidgetRead, data: DashboardTodayRead): string {
  if (widget.title_override && widget.title_override.trim()) {
    return widget.title_override.trim();
  }
  const tid = widget.config_json.tracker_id ? String(widget.config_json.tracker_id) : '';
  const wid = widget.config_json.workspace_id ? String(widget.config_json.workspace_id) : '';
  switch (widget.widget_type) {
    case 'score_ring':
      return 'Daily Progress';
    case 'calendar_heatmap':
      return tid && data.tracker_snapshots[tid]
        ? `${data.tracker_snapshots[tid].tracker_name} Activity`
        : 'Activity Heatmap (13w)';
    case 'tracker_kpi':
      return tid && data.tracker_snapshots[tid]
        ? data.tracker_snapshots[tid].tracker_name
        : 'Tracker KPI';
    case 'tracker_quick_log':
      return tid && data.tracker_snapshots[tid]
        ? `Quick Log: ${data.tracker_snapshots[tid].tracker_name}`
        : 'Quick Log';
    case 'workspace_summary':
      return wid && data.workspace_snapshots[wid]
        ? data.workspace_snapshots[wid].name
        : 'Workspaces';
    case 'streak_xp':
      return 'Level, XP & Streak';
    case 'daily_notes':
      return 'Recent Calendar Notes';
    case 'analytics_trend':
      return widget.config_json.window === '7d' ? 'Score Trend (7d)' : 'Score Trend (30d)';
  }
}
