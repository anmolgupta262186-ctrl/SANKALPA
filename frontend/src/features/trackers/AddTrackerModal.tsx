import { useState } from 'react';
import { ChevronLeft, ChevronRight, Plus, ShieldAlert, Trash2 } from 'lucide-react';
import { usePlatform } from '../../app/providers/PlatformProvider';
import { Button } from '../../components/ui/Button';
import { ErrorBanner } from '../../components/ui/ErrorBanner';
import { Input } from '../../components/ui/Input';
import { Modal } from '../../components/ui/Modal';
import { Select } from '../../components/ui/Select';
import { apiClient } from '../../lib/apiClient';
import { extractErrorMessage } from '../../lib/errors';
import {
  ALLOWED_COLOR_TOKENS,
  ALLOWED_ICONS,
  type AggregationMode,
  type EntryMode,
  type FieldType,
  type TrackerFieldCreate,
  type TrackerFieldRead,
  type TrackerRead,
  type TrackingMode,
  type Visibility,
} from '../../lib/platformTypes';
import { RatingRuleEditor } from './RatingRuleEditor';

interface AddTrackerModalProps {
  isOpen: boolean;
  onClose: () => void;
  onCreated: (tracker: TrackerRead) => void;
}

const STEP_LABELS = ['Identity', 'Fields & Target', 'Schedule', 'Rating', 'Scoring'] as const;
const NUMERIC_TYPES: FieldType[] = ['number', 'duration', 'currency', 'rating'];

export function AddTrackerModal({ isOpen, onClose, onCreated }: AddTrackerModalProps) {
  const { workspaces, refreshPlatform } = usePlatform();
  const [step, setStep] = useState(0);
  const [submitting, setSubmitting] = useState(false);
  const [error, setError] = useState<{ message: string; requestId: string | null } | null>(null);

  // Step 1: Identity & Mode
  const [name, setName] = useState('');
  const [description, setDescription] = useState('');
  const [workspaceId, setWorkspaceId] = useState('');
  const [inlineWsName, setInlineWsName] = useState('');
  const [creatingInlineWs, setCreatingInlineWs] = useState(false);
  const [icon, setIcon] = useState('activity');
  const [colorToken, setColorToken] = useState('indigo');
  const [visibility, setVisibility] = useState<Visibility>('standard');
  const [trackingMode, setTrackingMode] = useState<TrackingMode>('manual_input');
  const [entryMode, setEntryMode] = useState<EntryMode>('multi_entry');

  // Step 2: Manual fields OR Yes/No target config
  const [fields, setFields] = useState<TrackerFieldCreate[]>([
    {
      field_key: 'value',
      label: 'Value',
      field_type: 'number',
      unit: '',
      is_required: true,
      is_primary_metric: true,
      aggregation_mode: 'sum',
      validation_json: { decimals: 2, min: '0' },
      sort_order: 0,
    },
  ]);
  const [yesNoKind, setYesNoKind] = useState<'simple_binary' | 'threshold_condition'>(
    'simple_binary',
  );
  const [conditionLabel, setConditionLabel] = useState('');
  const [thresholdOp, setThresholdOp] = useState<'lt' | 'lte' | 'gt' | 'gte' | 'eq' | 'neq'>('lt');
  const [thresholdTarget, setThresholdTarget] = useState('60');
  const [thresholdUnit, setThresholdUnit] = useState('min');

  // Step 3: Schedule & Statuses
  const [scheduleType, setScheduleType] = useState<'daily' | 'weekdays' | 'flexible'>('daily');
  const [showInCalendar, setShowInCalendar] = useState(true);
  const [conflictPolicy, setConflictPolicy] = useState<
    'partial' | 'all_achieved' | 'any_achieved' | 'latest'
  >('partial');

  // Step 4: Rating (ARD-09)
  const [ratingEnabled, setRatingEnabled] = useState(false);
  const [ratingConfig, setRatingConfig] = useState<Record<string, unknown> | null>(null);

  // Step 5: Scoring (M4 opt-in)
  const [scoringEnabled, setScoringEnabled] = useState(false);
  const [scoringWeight, setScoringWeight] = useState('10.00');
  const [confirmPrivateScoring, setConfirmPrivateScoring] = useState(false);

  const reset = () => {
    setStep(0);
    setName('');
    setDescription('');
    setWorkspaceId('');
    setInlineWsName('');
    setIcon('activity');
    setColorToken('indigo');
    setVisibility('standard');
    setTrackingMode('manual_input');
    setEntryMode('multi_entry');
    setYesNoKind('simple_binary');
    setConditionLabel('');
    setRatingEnabled(false);
    setRatingConfig(null);
    setScoringEnabled(false);
    setConfirmPrivateScoring(false);
    setError(null);
  };

  const handleClose = () => {
    reset();
    onClose();
  };

  const handleCreateInlineWorkspace = async () => {
    const cleaned = inlineWsName.trim();
    if (!cleaned) return;
    setCreatingInlineWs(true);
    setError(null);
    try {
      const slug = cleaned
        .toLowerCase()
        .replace(/[^a-z0-9]+/g, '-')
        .replace(/^-+|-+$/g, '')
        .slice(0, 72);
      const ws = await apiClient.createWorkspace({
        name: cleaned,
        slug: slug.length >= 2 ? slug : `ws-${Date.now()}`,
      });
      await refreshPlatform();
      setWorkspaceId(ws.id);
      setInlineWsName('');
    } catch (err) {
      setError(extractErrorMessage(err));
    } finally {
      setCreatingInlineWs(false);
    }
  };

  const handleCreate = async () => {
    setError(null);
    if (!name.trim()) {
      setStep(0);
      setError({ message: 'Tracker name is required.', requestId: null });
      return;
    }

    let targetConfig: Record<string, unknown> | null = null;
    if (trackingMode === 'yes_no') {
      if (yesNoKind === 'threshold_condition') {
        targetConfig = {
          kind: 'threshold_condition',
          operator: thresholdOp,
          target_value: thresholdTarget.trim(),
          unit: thresholdUnit.trim() || 'unit',
          ...(conditionLabel.trim() ? { condition_label: conditionLabel.trim() } : {}),
        };
      } else if (conditionLabel.trim()) {
        targetConfig = {
          kind: 'simple_binary',
          condition_label: conditionLabel.trim(),
        };
      }
    }

    const statusConfig: Record<string, unknown> = {
      complete: { label: 'On Track', status_kind: 'complete', color_token: 'emerald' },
      partial: { label: 'Partial', status_kind: 'partial', color_token: 'amber' },
      missed: { label: 'Missed', status_kind: 'missed', color_token: 'rose' },
      neutral: { label: 'Rest / Neutral', status_kind: 'neutral', color_token: 'slate' },
      unlogged: { label: 'Unlogged', status_kind: 'unlogged', color_token: '#1F2631' },
      ...(trackingMode === 'yes_no' ? { multi_entry_conflict_policy: conflictPolicy } : {}),
    };

    const payloadFields =
      trackingMode === 'yes_no'
        ? []
        : fields.map((f, idx) => ({
            ...f,
            unit:
              f.field_type === 'currency'
                ? (f.unit?.trim() || 'INR').toUpperCase()
                : f.unit?.trim() || null,
            validation_json:
              f.field_type === 'currency'
                ? {
                    currency_code: (f.unit?.trim() || 'INR').toUpperCase(),
                    decimals: 2,
                    min: '0',
                    ...f.validation_json,
                  }
                : f.validation_json,
            sort_order: idx,
          }));

    setSubmitting(true);
    try {
      const created = await apiClient.createTracker({
        workspace_id: workspaceId || null,
        name: name.trim(),
        description: description.trim() || null,
        icon,
        color_token: colorToken,
        visibility,
        tracking_mode: trackingMode,
        entry_mode: entryMode,
        target_config_json: targetConfig,
        schedule_json: { type: scheduleType },
        status_config_json: statusConfig,
        show_in_calendar: showInCalendar,
        rating_enabled: ratingEnabled,
        rating_config_json: ratingEnabled ? ratingConfig : null,
        scoring_enabled:
          visibility === 'private' ? scoringEnabled && confirmPrivateScoring : scoringEnabled,
        scoring_weight: scoringWeight,
        confirm_private_scoring: confirmPrivateScoring,
        fields: payloadFields,
      });
      await refreshPlatform();
      reset();
      onCreated(created);
    } catch (err) {
      setError(extractErrorMessage(err));
    } finally {
      setSubmitting(false);
    }
  };

  const pseudoFields: TrackerFieldRead[] = fields.map((f, idx) => ({
    ...f,
    id: `draft-${idx}`,
    user_id: '',
    tracker_id: '',
    unit: f.unit ?? null,
    is_required: Boolean(f.is_required),
    is_primary_metric: Boolean(f.is_primary_metric),
    aggregation_mode: (f.aggregation_mode ?? 'sum') as AggregationMode,
    validation_json: f.validation_json ?? {},
    sort_order: idx,
    is_archived: false,
    created_at_utc: '',
    updated_at_utc: '',
    version: 1,
  }));

  return (
    <Modal isOpen={isOpen} onClose={handleClose} title="Add Tracker" maxWidthClass="max-w-2xl">
      <div className="flex flex-col gap-4">
        {/* Stepper */}
        <ol className="grid grid-cols-5 gap-1.5" aria-label="Wizard steps">
          {STEP_LABELS.map((label, idx) => (
            <li key={label}>
              <button
                type="button"
                onClick={() => setStep(idx)}
                className={`w-full rounded-[var(--radius-sm)] border px-2 py-1.5 text-[11px] font-medium transition-colors ${
                  idx === step
                    ? 'bg-accent-soft border-accent text-text-primary'
                    : idx < step
                      ? 'bg-surface border-border-default text-text-secondary'
                      : 'bg-surface border-border-subtle text-text-muted'
                }`}
              >
                {idx + 1}. {label}
              </button>
            </li>
          ))}
        </ol>

        {error && (
          <ErrorBanner
            title="Could not create tracker"
            message={error.message}
            requestId={error.requestId}
          />
        )}

        {/* Step 0: Identity */}
        {step === 0 && (
          <div className="flex flex-col gap-3">
            <Input
              label="Tracker name"
              value={name}
              onChange={(e) => setName(e.target.value)}
              placeholder="e.g. Deep Work, Expenses, Screen Time"
              required
            />
            <Input
              label="Description (optional)"
              value={description}
              onChange={(e) => setDescription(e.target.value)}
              placeholder="What does this tracker measure?"
            />

            <div className="grid grid-cols-1 gap-3 sm:grid-cols-2">
              <Select
                label="Workspace (optional — standalone allowed)"
                value={workspaceId}
                onChange={(e) => setWorkspaceId(e.target.value)}
              >
                <option value="">Standalone (no workspace)</option>
                {workspaces.map((ws) => (
                  <option key={ws.id} value={ws.id}>
                    {ws.name}
                  </option>
                ))}
              </Select>
              <div className="flex items-end gap-2">
                <Input
                  label="Or create inline workspace"
                  value={inlineWsName}
                  onChange={(e) => setInlineWsName(e.target.value)}
                  placeholder="New workspace name"
                />
                <Button
                  type="button"
                  variant="secondary"
                  size="sm"
                  isLoading={creatingInlineWs}
                  onClick={() => void handleCreateInlineWorkspace()}
                  disabled={!inlineWsName.trim()}
                >
                  Create
                </Button>
              </div>
            </div>

            <div className="grid grid-cols-2 gap-3 sm:grid-cols-4">
              <Select
                label="Tracking Mode"
                value={trackingMode}
                onChange={(e) => setTrackingMode(e.target.value as TrackingMode)}
              >
                <option value="manual_input">Manual Input</option>
                <option value="yes_no">Yes / No</option>
              </Select>
              <Select
                label="Entry Mode"
                value={entryMode}
                onChange={(e) => setEntryMode(e.target.value as EntryMode)}
              >
                <option value="multi_entry">Multi-entry / day</option>
                <option value="single_daily">Single daily</option>
              </Select>
              <Select label="Icon" value={icon} onChange={(e) => setIcon(e.target.value)}>
                {ALLOWED_ICONS.map((k) => (
                  <option key={k} value={k}>
                    {k}
                  </option>
                ))}
              </Select>
              <Select
                label="Color"
                value={colorToken}
                onChange={(e) => setColorToken(e.target.value)}
              >
                {ALLOWED_COLOR_TOKENS.map((c) => (
                  <option key={c.key} value={c.key}>
                    {c.label}
                  </option>
                ))}
              </Select>
            </div>

            <div className="bg-surface border-border-subtle flex flex-col gap-2 rounded-[var(--radius-sm)] border p-3">
              <div className="flex items-center justify-between gap-2">
                <div>
                  <p className="text-text-primary text-xs font-medium">Visibility</p>
                  <p className="text-text-muted text-[11px]">
                    Private trackers are hidden from Overall Calendar, Dashboard, and Cmd/Ctrl+K.
                  </p>
                </div>
                <Select
                  label=""
                  aria-label="Visibility"
                  value={visibility}
                  onChange={(e) => setVisibility(e.target.value as Visibility)}
                >
                  <option value="standard">Standard</option>
                  <option value="private">Private</option>
                </Select>
              </div>
              {visibility === 'private' && (
                <div className="text-score-steady flex items-start gap-1.5 text-[11px]">
                  <ShieldAlert className="mt-0.5 h-3.5 w-3.5 shrink-0" />
                  <span>
                    Uses session auth + hide_private_mode + backend authorization — NOT encryption
                    (stored on unencrypted ext4, R-06).
                  </span>
                </div>
              )}
            </div>
          </div>
        )}

        {/* Step 1: Fields & Target */}
        {step === 1 &&
          (trackingMode === 'yes_no' ? (
            <div className="flex flex-col gap-3">
              <Select
                label="Yes / No target type"
                value={yesNoKind}
                onChange={(e) =>
                  setYesNoKind(e.target.value as 'simple_binary' | 'threshold_condition')
                }
              >
                <option value="simple_binary">Simple Yes/No (no numeric target required)</option>
                <option value="threshold_condition">
                  Threshold Condition (declarative operator + target)
                </option>
              </Select>
              <Input
                label="Prompt / condition label (optional)"
                value={conditionLabel}
                onChange={(e) => setConditionLabel(e.target.value)}
                placeholder={
                  yesNoKind === 'simple_binary'
                    ? 'e.g. Did I work out today?'
                    : 'e.g. Screen time under 60 min'
                }
              />
              {yesNoKind === 'threshold_condition' && (
                <div className="grid grid-cols-3 gap-2.5">
                  <Select
                    label="Operator"
                    value={thresholdOp}
                    onChange={(e) => setThresholdOp(e.target.value as typeof thresholdOp)}
                  >
                    <option value="lt">&lt; (less than)</option>
                    <option value="lte">&lt;= (at most)</option>
                    <option value="gt">&gt; (greater than)</option>
                    <option value="gte">&gt;= (at least)</option>
                    <option value="eq">= (equal to)</option>
                    <option value="neq">!= (not equal)</option>
                  </Select>
                  <Input
                    label="Target value"
                    className="metric-value"
                    value={thresholdTarget}
                    onChange={(e) => setThresholdTarget(e.target.value)}
                  />
                  <Input
                    label="Unit"
                    value={thresholdUnit}
                    onChange={(e) => setThresholdUnit(e.target.value)}
                    placeholder="min, ml, INR"
                  />
                </div>
              )}
              <p className="text-text-muted text-[11px]">
                A canonical boolean <span className="font-mono">achieved</span> field is provisioned
                automatically.
              </p>
            </div>
          ) : (
            <div className="flex flex-col gap-2.5">
              <div className="flex items-center justify-between">
                <p className="text-text-secondary text-xs">
                  Define fields (max 20 active). Numeric/currency values use exact Decimal math.
                </p>
                <Button
                  type="button"
                  variant="secondary"
                  size="sm"
                  onClick={() =>
                    setFields((prev) => [
                      ...prev,
                      {
                        field_key: `field_${prev.length + 1}`,
                        label: `Field ${prev.length + 1}`,
                        field_type: 'number',
                        unit: '',
                        is_required: false,
                        is_primary_metric: false,
                        aggregation_mode: 'sum',
                        validation_json: { decimals: 2 },
                      },
                    ])
                  }
                >
                  <Plus className="h-3 w-3" aria-hidden="true" />
                  Add Field
                </Button>
              </div>
              <div className="max-h-64 space-y-2 overflow-y-auto pr-1">
                {fields.map((f, idx) => (
                  <div
                    key={idx}
                    className="bg-surface border-border-subtle grid grid-cols-2 items-end gap-2 rounded-[var(--radius-sm)] border p-2.5 sm:grid-cols-6"
                  >
                    <Input
                      label="Label"
                      value={f.label}
                      onChange={(e) => {
                        const next = [...fields];
                        next[idx] = { ...f, label: e.target.value };
                        setFields(next);
                      }}
                    />
                    <Input
                      label="Key"
                      className="font-mono"
                      value={f.field_key}
                      onChange={(e) => {
                        const next = [...fields];
                        next[idx] = {
                          ...f,
                          field_key: e.target.value.toLowerCase().replace(/[^a-z0-9_]/g, '_'),
                        };
                        setFields(next);
                      }}
                    />
                    <Select
                      label="Type"
                      value={f.field_type}
                      onChange={(e) => {
                        const nextType = e.target.value as FieldType;
                        const next = [...fields];
                        next[idx] = {
                          ...f,
                          field_type: nextType,
                          aggregation_mode: NUMERIC_TYPES.includes(nextType) ? 'sum' : 'count',
                        };
                        setFields(next);
                      }}
                    >
                      <option value="number">Number</option>
                      <option value="duration">Duration</option>
                      <option value="currency">Currency</option>
                      <option value="boolean">Boolean</option>
                      <option value="rating">Rating</option>
                      <option value="text">Text</option>
                      <option value="time_of_day">Time</option>
                    </Select>
                    <Input
                      label="Unit"
                      value={f.unit ?? ''}
                      placeholder={f.field_type === 'currency' ? 'INR' : 'min'}
                      onChange={(e) => {
                        const next = [...fields];
                        next[idx] = { ...f, unit: e.target.value };
                        setFields(next);
                      }}
                    />
                    <label className="flex h-9 items-center gap-1.5 text-[11px] text-text-secondary">
                      <input
                        type="checkbox"
                        checked={Boolean(f.is_primary_metric)}
                        onChange={(e) => {
                          const checked = e.target.checked;
                          setFields((prev) =>
                            prev.map((item, i) => ({
                              ...item,
                              is_primary_metric:
                                i === idx ? checked : checked ? false : item.is_primary_metric,
                            })),
                          );
                        }}
                        className="accent-accent h-3.5 w-3.5"
                      />
                      Primary
                    </label>
                    <Button
                      type="button"
                      variant="ghost"
                      size="sm"
                      onClick={() => setFields((prev) => prev.filter((_, i) => i !== idx))}
                      aria-label={`Remove field ${idx + 1}`}
                    >
                      <Trash2 className="text-danger h-3.5 w-3.5" aria-hidden="true" />
                    </Button>
                  </div>
                ))}
              </div>
            </div>
          ))}

        {/* Step 2: Schedule */}
        {step === 2 && (
          <div className="flex flex-col gap-3">
            <Select
              label="Schedule"
              value={scheduleType}
              onChange={(e) => setScheduleType(e.target.value as typeof scheduleType)}
            >
              <option value="daily">Daily</option>
              <option value="weekdays">Weekdays (Mon–Fri)</option>
              <option value="flexible">Flexible (any day)</option>
            </Select>
            <label className="bg-surface border-border-subtle flex items-center justify-between rounded-[var(--radius-sm)] border p-3 text-xs">
              <span className="text-text-primary">Show in Overall Calendar (standard only)</span>
              <input
                type="checkbox"
                checked={showInCalendar}
                onChange={(e) => setShowInCalendar(e.target.checked)}
                className="accent-accent h-4 w-4"
              />
            </label>
            {trackingMode === 'yes_no' && (
              <Select
                label="Multi-entry Yes/No conflict policy"
                value={conflictPolicy}
                onChange={(e) => setConflictPolicy(e.target.value as typeof conflictPolicy)}
                hint="How a day with both Yes and No entries rolls up on calendars."
              >
                <option value="partial">Partial / Mixed (default)</option>
                <option value="all_achieved">Require all achieved</option>
                <option value="any_achieved">Any achieved counts</option>
                <option value="latest">Use latest entry</option>
              </Select>
            )}
          </div>
        )}

        {/* Step 3: Rating */}
        {step === 3 && (
          <RatingRuleEditor
            trackingMode={trackingMode}
            fields={pseudoFields}
            enabled={ratingEnabled}
            config={ratingConfig}
            onChange={(en, cfg) => {
              setRatingEnabled(en);
              setRatingConfig(cfg);
            }}
          />
        )}

        {/* Step 4: Scoring */}
        {step === 4 && (
          <div className="flex flex-col gap-3">
            <div className="bg-surface border-border-subtle space-y-2 rounded-[var(--radius-sm)] border p-3 text-xs">
              <label className="flex items-center justify-between gap-2 text-text-primary font-medium">
                <span>Opt into Overall Daily Performance Score (M4)</span>
                <input
                  type="checkbox"
                  checked={scoringEnabled}
                  onChange={(e) => setScoringEnabled(e.target.checked)}
                  className="accent-accent h-4 w-4"
                />
              </label>
              <p className="text-text-muted leading-relaxed">
                Scoring is completely optional (ARD-05 #5). Leaving this off keeps full tracking,
                aggregation, calendar, and per-tracker rating features working independently.
              </p>
            </div>
            {scoringEnabled && (
              <Input
                label="Relative scoring weight"
                className="metric-value"
                value={scoringWeight}
                onChange={(e) => setScoringWeight(e.target.value)}
              />
            )}
            {visibility === 'private' && scoringEnabled && (
              <label className="bg-score-steady/10 border-score-steady/30 flex items-start gap-2 rounded-[var(--radius-sm)] border p-3 text-xs text-text-secondary">
                <input
                  type="checkbox"
                  checked={confirmPrivateScoring}
                  onChange={(e) => setConfirmPrivateScoring(e.target.checked)}
                  className="accent-accent mt-0.5 h-4 w-4"
                />
                <span>
                  I explicitly confirm enabling scoring for this <strong>private</strong> tracker.
                </span>
              </label>
            )}
          </div>
        )}

        {/* Footer controls */}
        <div className="border-border-subtle flex items-center justify-between border-t pt-3">
          <Button
            type="button"
            variant="secondary"
            size="sm"
            onClick={() => (step === 0 ? handleClose() : setStep(step - 1))}
            disabled={submitting}
          >
            <ChevronLeft className="h-3.5 w-3.5" aria-hidden="true" />
            {step === 0 ? 'Cancel' : 'Back'}
          </Button>
          {step < STEP_LABELS.length - 1 ? (
            <Button type="button" variant="primary" size="sm" onClick={() => setStep(step + 1)}>
              Next
              <ChevronRight className="h-3.5 w-3.5" aria-hidden="true" />
            </Button>
          ) : (
            <Button
              type="button"
              variant="primary"
              size="sm"
              isLoading={submitting}
              onClick={() => void handleCreate()}
            >
              Create Tracker
            </Button>
          )}
        </div>
      </div>
    </Modal>
  );
}
