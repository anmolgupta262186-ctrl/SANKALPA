import { useState } from 'react';
import { AlertTriangle, Check, Plus, Trash2 } from 'lucide-react';
import { Badge } from '../../components/ui/Badge';
import { Button } from '../../components/ui/Button';
import { Card } from '../../components/ui/Card';
import { ErrorBanner } from '../../components/ui/ErrorBanner';
import { Input } from '../../components/ui/Input';
import { Select } from '../../components/ui/Select';
import { apiClient } from '../../lib/apiClient';
import { extractErrorMessage } from '../../lib/errors';
import type {
  ScoringRuleType,
  TrackerRead,
  ValidateScoringRuleResponse,
} from '../../lib/platformTypes';

interface TrackerScoringConfigEditorProps {
  tracker: TrackerRead;
  onSaved: (updated: TrackerRead) => void;
}

const RULE_OPTIONS: { value: ScoringRuleType; label: string }[] = [
  { value: 'binary', label: 'binary (Yes/No or boolean)' },
  { value: 'threshold_linear', label: 'threshold_linear (min 10, value / target)' },
  { value: 'cap_decay', label: 'cap_decay (limit -> hard cap decay)' },
  { value: 'target_band', label: 'target_band (range band with decay)' },
  { value: 'scale_linear', label: 'scale_linear (rating min -> max)' },
  { value: 'checklist_ratio', label: 'checklist_ratio (weighted completion)' },
  { value: 'range_tiers', label: 'range_tiers (piecewise brackets)' },
  { value: 'composite_weighted', label: 'composite_weighted (2–6 sub-rules = 100%)' },
];

interface CompositeRow {
  field_key: string;
  rule_type: ScoringRuleType;
  weight_pct: string;
  param_a: string;
  param_b: string;
}

function defaultRuleForTracker(tracker: TrackerRead): ScoringRuleType {
  if (tracker.scoring_rule_type) return tracker.scoring_rule_type;
  if (tracker.tracking_mode === 'yes_no') return 'binary';
  const primary = tracker.fields.find((f) => f.is_primary_metric && !f.is_archived);
  if (primary?.field_type === 'boolean') return 'binary';
  if (primary?.field_type === 'checklist') return 'checklist_ratio';
  if (primary?.field_type === 'rating') return 'scale_linear';
  return 'threshold_linear';
}

function initialConfigForRule(
  tracker: TrackerRead,
  rule: ScoringRuleType,
): Record<string, unknown> {
  const primary =
    tracker.fields.find((f) => f.is_primary_metric && !f.is_archived) ??
    tracker.fields.find((f) => !f.is_archived);
  const fk = tracker.tracking_mode === 'yes_no' ? 'achieved' : (primary?.field_key ?? 'value');
  switch (rule) {
    case 'binary':
      return { field_key: fk, target_value: true };
    case 'threshold_linear':
      return { field_key: fk, target: '60' };
    case 'cap_decay':
      return { field_key: fk, limit: '60', hard_cap: '180' };
    case 'target_band':
      return { field_key: fk, min_target: '420', max_target: '540' };
    case 'scale_linear':
      return { field_key: fk, min: '1', max: '5' };
    case 'checklist_ratio':
      return { field_key: fk, core_weight: '1.50', standard_weight: '1.00' };
    case 'range_tiers':
      return {
        field_key: fk,
        scale_min: '0',
        scale_max: '10',
        gap_policy: 'reject',
        tiers: [
          {
            min: '0',
            min_inclusive: true,
            max: '60',
            max_inclusive: true,
            rating: '10',
            label: 'Optimal',
          },
          {
            min: '61',
            min_inclusive: true,
            max: null,
            max_inclusive: true,
            rating: '5',
            label: 'Above Target',
          },
        ],
      };
    case 'composite_weighted': {
      const f1 = tracker.fields[0]?.field_key ?? 'field_a';
      const f2 = tracker.fields[1]?.field_key ?? 'field_b';
      return {
        components: [
          { field_key: f1, rule_type: 'threshold_linear', weight_pct: '60.00', target: '100' },
          { field_key: f2, rule_type: 'scale_linear', weight_pct: '40.00', min: '1', max: '5' },
        ],
      };
    }
  }
}

export function TrackerScoringConfigEditor({ tracker, onSaved }: TrackerScoringConfigEditorProps) {
  const activeFields = tracker.fields.filter((f) => !f.is_archived);
  const initRule = defaultRuleForTracker(tracker);
  const initCfg = tracker.scoring_config_json ?? initialConfigForRule(tracker, initRule);

  const [enabled, setEnabled] = useState(tracker.scoring_enabled);
  const [weight, setWeight] = useState(tracker.scoring_weight);
  const [ruleType, setRuleType] = useState<ScoringRuleType>(initRule);
  const [cfg, setCfg] = useState<Record<string, unknown>>(initCfg);
  const [rangeTiersText, setRangeTiersText] = useState(() => JSON.stringify(initCfg, null, 2));
  const [outputQuality, setOutputQuality] = useState(Boolean(initCfg.output_quality));
  const [confirmPrivate, setConfirmPrivate] = useState(false);

  const [compositeRows, setCompositeRows] = useState<CompositeRow[]>(() => {
    const raw = initCfg.components;
    if (Array.isArray(raw) && raw.length > 0) {
      return raw.map((c) => {
        const obj = c as Record<string, unknown>;
        const rt = String(obj.rule_type ?? 'threshold_linear') as ScoringRuleType;
        return {
          field_key: String(obj.field_key ?? ''),
          rule_type: rt,
          weight_pct: String(obj.weight_pct ?? '50.00'),
          param_a: String(obj.target ?? obj.limit ?? obj.min_target ?? obj.min ?? '1'),
          param_b: String(obj.hard_cap ?? obj.max_target ?? obj.max ?? '5'),
        };
      });
    }
    return [
      {
        field_key: activeFields[0]?.field_key ?? '',
        rule_type: 'threshold_linear',
        weight_pct: '60.00',
        param_a: '100',
        param_b: '',
      },
      {
        field_key: activeFields[1]?.field_key ?? '',
        rule_type: 'scale_linear',
        weight_pct: '40.00',
        param_a: '1',
        param_b: '5',
      },
    ];
  });

  const [testInput, setTestInput] = useState('');
  const [preview, setPreview] = useState<ValidateScoringRuleResponse | null>(null);
  const [saving, setSaving] = useState(false);
  const [testing, setTesting] = useState(false);
  const [savedVersion, setSavedVersion] = useState<number | null>(null);
  const [syncedVersion, setSyncedVersion] = useState<number>(tracker.version);
  const [error, setError] = useState<{ message: string; requestId: string | null } | null>(null);

  if (syncedVersion !== tracker.version) {
    const nextRule = defaultRuleForTracker(tracker);
    const nextCfg = tracker.scoring_config_json ?? initialConfigForRule(tracker, nextRule);
    setSyncedVersion(tracker.version);
    setEnabled(tracker.scoring_enabled);
    setWeight(tracker.scoring_weight);
    setRuleType(nextRule);
    setCfg(nextCfg);
    setRangeTiersText(JSON.stringify(nextCfg, null, 2));
    setOutputQuality(Boolean(nextCfg.output_quality));
  }

  const savedOk = savedVersion !== null && savedVersion === tracker.version;

  const setSavedOk = (ok: boolean) => {
    if (!ok) setSavedVersion(null);
  };

  const allowedRules =
    tracker.tracking_mode === 'yes_no'
      ? RULE_OPTIONS.filter((r) => r.value === 'binary')
      : RULE_OPTIONS;

  const buildPayloadConfig = (): Record<string, unknown> => {
    let base: Record<string, unknown>;
    if (ruleType === 'composite_weighted') {
      base = {
        components: compositeRows.map((row) => {
          const obj: Record<string, unknown> = {
            field_key: row.field_key,
            rule_type: row.rule_type,
            weight_pct: row.weight_pct,
          };
          if (row.rule_type === 'threshold_linear') obj.target = row.param_a;
          else if (row.rule_type === 'cap_decay') {
            obj.limit = row.param_a;
            obj.hard_cap = row.param_b;
          } else if (row.rule_type === 'target_band') {
            obj.min_target = row.param_a;
            obj.max_target = row.param_b;
          } else if (row.rule_type === 'scale_linear') {
            obj.min = row.param_a;
            obj.max = row.param_b;
          } else if (row.rule_type === 'binary') {
            obj.target_value = true;
          }
          return obj;
        }),
      };
    } else if (ruleType === 'range_tiers') {
      let parsed: unknown;
      try {
        parsed = JSON.parse(rangeTiersText);
      } catch {
        throw new Error('Range tiers configuration must be valid JSON.');
      }
      if (parsed === null || typeof parsed !== 'object' || Array.isArray(parsed)) {
        throw new Error('Range tiers configuration must be valid JSON.');
      }
      base = { ...(parsed as Record<string, unknown>) };
    } else {
      base = { ...cfg };
    }
    if (outputQuality) base.output_quality = true;
    else delete base.output_quality;
    return base;
  };

  const handleRuleChange = (nextRule: ScoringRuleType) => {
    const nextCfg = initialConfigForRule(tracker, nextRule);
    setRuleType(nextRule);
    setCfg(nextCfg);
    if (nextRule === 'range_tiers') {
      setRangeTiersText(JSON.stringify(nextCfg, null, 2));
    }
    setPreview(null);
    setSavedOk(false);
  };

  const handleTestRule = async () => {
    setTesting(true);
    setError(null);
    try {
      const built = buildPayloadConfig();
      let testValues: Record<string, unknown> | null = null;
      if (testInput.trim()) {
        if (ruleType === 'binary') {
          testValues = {
            [String(built.field_key ?? 'achieved')]: testInput.trim().toLowerCase() === 'true',
          };
        } else if (built.field_key) {
          testValues = { [String(built.field_key)]: testInput.trim() };
        }
      }
      const res = await apiClient.validateScoringRule({
        tracker_id: tracker.id,
        tracking_mode: tracker.tracking_mode,
        scoring_rule_type: ruleType,
        scoring_config_json: built,
        test_values: testValues,
      });
      setPreview(res);
    } catch (err) {
      setError(extractErrorMessage(err));
      setPreview(null);
    } finally {
      setTesting(false);
    }
  };

  const handleSave = async () => {
    setSaving(true);
    setError(null);
    setSavedOk(false);
    try {
      const built = buildPayloadConfig();
      const updated = await apiClient.updateTracker(tracker.id, {
        version: tracker.version,
        scoring_enabled: enabled,
        scoring_weight: weight,
        scoring_rule_type: ruleType,
        scoring_config_json: built,
        confirm_private_scoring: confirmPrivate,
      });
      setSavedVersion(updated.version);
      onSaved(updated);
    } catch (err) {
      setError(extractErrorMessage(err));
    } finally {
      setSaving(false);
    }
  };

  const compositeSum = compositeRows.reduce((acc, r) => acc + (Number(r.weight_pct) || 0), 0);

  return (
    <Card className="flex flex-col gap-4 p-4">
      <div className="flex flex-wrap items-start justify-between gap-2">
        <div>
          <h3 className="text-text-primary text-sm font-semibold">
            Scoring Configuration · {tracker.name}
          </h3>
          <p className="text-text-muted text-[11px]">
            Changes apply forward-only. Existing historical score snapshots stay immutable unless
            you run an explicit recalculation (ARD-05).
          </p>
        </div>
        {savedOk && (
          <Badge tone="elite">
            <Check className="h-3 w-3" aria-hidden="true" /> Saved
          </Badge>
        )}
      </div>

      {error && (
        <ErrorBanner
          title="Scoring rule error"
          message={error.message}
          requestId={error.requestId}
        />
      )}

      <label className="bg-surface-elevated border-border-subtle flex items-center justify-between rounded-[var(--radius-sm)] border p-3 text-xs text-text-primary">
        <span>Opt this tracker into Overall Daily Performance Score</span>
        <input
          type="checkbox"
          checked={enabled}
          onChange={(e) => {
            setEnabled(e.target.checked);
            setSavedOk(false);
          }}
          className="accent-accent h-4 w-4"
        />
      </label>

      {tracker.visibility === 'private' && enabled && (
        <label className="bg-score-steady/10 border-score-steady/30 flex items-start gap-2 rounded-[var(--radius-sm)] border p-3 text-xs text-text-secondary">
          <input
            type="checkbox"
            checked={confirmPrivate}
            onChange={(e) => setConfirmPrivate(e.target.checked)}
            className="accent-accent mt-0.5 h-4 w-4"
          />
          <span>
            Confirm opting this private tracker into overall scoring (masked in standard views when
            Hide Private Mode is enabled).
          </span>
        </label>
      )}

      <div className="grid grid-cols-1 gap-3 sm:grid-cols-2">
        <Input
          label="Relative Weight"
          className="metric-value"
          value={weight}
          onChange={(e) => {
            setWeight(e.target.value);
            setSavedOk(false);
          }}
        />
        <Select
          label="Declarative Scoring Rule"
          value={ruleType}
          onChange={(e) => handleRuleChange(e.target.value as ScoringRuleType)}
        >
          {allowedRules.map((opt) => (
            <option key={opt.value} value={opt.value}>
              {opt.label}
            </option>
          ))}
        </Select>
      </div>

      {ruleType !== 'composite_weighted' && ruleType !== 'range_tiers' && (
        <div className="bg-surface-elevated border-border-subtle grid grid-cols-1 gap-3 rounded-[var(--radius-sm)] border p-3 sm:grid-cols-3">
          {tracker.tracking_mode !== 'yes_no' && (
            <Select
              label="Target Field"
              value={String(cfg.field_key ?? '')}
              onChange={(e) => setCfg({ ...cfg, field_key: e.target.value })}
            >
              {activeFields.map((f) => (
                <option key={f.id} value={f.field_key}>
                  {f.label} ({f.field_type})
                </option>
              ))}
            </Select>
          )}
          {ruleType === 'binary' && (
            <Select
              label="Target Boolean"
              value={String(Boolean(cfg.target_value ?? true))}
              onChange={(e) => setCfg({ ...cfg, target_value: e.target.value === 'true' })}
            >
              <option value="true">True (Build habit)</option>
              <option value="false">False (Avoid habit)</option>
            </Select>
          )}
          {ruleType === 'threshold_linear' && (
            <Input
              label="Target Value (for 10/10)"
              className="metric-value"
              value={String(cfg.target ?? '')}
              onChange={(e) => setCfg({ ...cfg, target: e.target.value })}
            />
          )}
          {ruleType === 'cap_decay' && (
            <>
              <Input
                label="Limit (10/10 up to)"
                className="metric-value"
                value={String(cfg.limit ?? '')}
                onChange={(e) => setCfg({ ...cfg, limit: e.target.value })}
              />
              <Input
                label="Hard Cap (0/10 at)"
                className="metric-value"
                value={String(cfg.hard_cap ?? '')}
                onChange={(e) => setCfg({ ...cfg, hard_cap: e.target.value })}
              />
            </>
          )}
          {ruleType === 'target_band' && (
            <>
              <Input
                label="Min Target (10/10)"
                className="metric-value"
                value={String(cfg.min_target ?? '')}
                onChange={(e) => setCfg({ ...cfg, min_target: e.target.value })}
              />
              <Input
                label="Max Target (10/10)"
                className="metric-value"
                value={String(cfg.max_target ?? '')}
                onChange={(e) => setCfg({ ...cfg, max_target: e.target.value })}
              />
            </>
          )}
          {ruleType === 'scale_linear' && (
            <>
              <Input
                label="Scale Min (0/10)"
                className="metric-value"
                value={String(cfg.min ?? '1')}
                onChange={(e) => setCfg({ ...cfg, min: e.target.value })}
              />
              <Input
                label="Scale Max (10/10)"
                className="metric-value"
                value={String(cfg.max ?? '5')}
                onChange={(e) => setCfg({ ...cfg, max: e.target.value })}
              />
            </>
          )}
          {ruleType === 'checklist_ratio' && (
            <>
              <Input
                label="Core Weight"
                className="metric-value"
                value={String(cfg.core_weight ?? '1.50')}
                onChange={(e) => setCfg({ ...cfg, core_weight: e.target.value })}
              />
              <Input
                label="Standard Weight"
                className="metric-value"
                value={String(cfg.standard_weight ?? '1.00')}
                onChange={(e) => setCfg({ ...cfg, standard_weight: e.target.value })}
              />
            </>
          )}
        </div>
      )}

      {ruleType === 'range_tiers' && (
        <div className="bg-surface-elevated border-border-subtle flex flex-col gap-2 rounded-[var(--radius-sm)] border p-3 text-xs">
          <div className="flex flex-wrap items-center justify-between gap-2">
            <span className="font-medium text-text-primary">Range Tiers JSON (0–1000 scale)</span>
            {tracker.rating_enabled && tracker.rating_config_json?.rule_type === 'range_tiers' && (
              <Button
                variant="secondary"
                size="sm"
                onClick={() => {
                  const copied = tracker.rating_config_json ?? cfg;
                  setCfg(copied);
                  setRangeTiersText(JSON.stringify(copied, null, 2));
                  setSavedOk(false);
                }}
              >
                Copy from Rating Rule
              </Button>
            )}
          </div>
          <textarea
            aria-label="Range tiers JSON"
            rows={6}
            className="font-mono border-border-default bg-surface text-text-primary rounded-[var(--radius-sm)] border p-2 text-[11px]"
            value={rangeTiersText}
            onChange={(e) => {
              setRangeTiersText(e.target.value);
              setSavedOk(false);
            }}
          />
        </div>
      )}

      {ruleType === 'composite_weighted' && (
        <div className="bg-surface-elevated border-border-subtle flex flex-col gap-2.5 rounded-[var(--radius-sm)] border p-3 text-xs">
          <div className="flex items-center justify-between">
            <span className="font-medium text-text-primary">
              Composite Sub-Rules (unique fields, sum = 100%)
            </span>
            <Badge tone={Math.abs(compositeSum - 100) < 0.001 ? 'elite' : 'drift'}>
              Total: {compositeSum.toFixed(2)}%
            </Badge>
          </div>
          {compositeRows.map((row, idx) => (
            <div key={idx} className="grid grid-cols-2 gap-2 sm:grid-cols-6">
              <Select
                label="Field"
                value={row.field_key}
                onChange={(e) => {
                  const next = [...compositeRows];
                  next[idx] = { ...row, field_key: e.target.value };
                  setCompositeRows(next);
                }}
              >
                {activeFields.map((f) => (
                  <option key={f.id} value={f.field_key}>
                    {f.field_key}
                  </option>
                ))}
              </Select>
              <Select
                label="Rule"
                value={row.rule_type}
                onChange={(e) => {
                  const next = [...compositeRows];
                  next[idx] = { ...row, rule_type: e.target.value as ScoringRuleType };
                  setCompositeRows(next);
                }}
              >
                <option value="threshold_linear">threshold_linear</option>
                <option value="cap_decay">cap_decay</option>
                <option value="target_band">target_band</option>
                <option value="scale_linear">scale_linear</option>
                <option value="binary">binary</option>
              </Select>
              <Input
                label="Weight %"
                className="metric-value"
                value={row.weight_pct}
                onChange={(e) => {
                  const next = [...compositeRows];
                  next[idx] = { ...row, weight_pct: e.target.value };
                  setCompositeRows(next);
                }}
              />
              <Input
                label={
                  row.rule_type === 'cap_decay'
                    ? 'Limit'
                    : row.rule_type === 'threshold_linear'
                      ? 'Target'
                      : 'Min'
                }
                className="metric-value"
                value={row.param_a}
                onChange={(e) => {
                  const next = [...compositeRows];
                  next[idx] = { ...row, param_a: e.target.value };
                  setCompositeRows(next);
                }}
              />
              <Input
                label={row.rule_type === 'cap_decay' ? 'Cap' : 'Max'}
                className="metric-value"
                value={row.param_b}
                disabled={row.rule_type === 'threshold_linear' || row.rule_type === 'binary'}
                onChange={(e) => {
                  const next = [...compositeRows];
                  next[idx] = { ...row, param_b: e.target.value };
                  setCompositeRows(next);
                }}
              />
              <div className="flex items-end">
                <Button
                  variant="ghost"
                  size="sm"
                  disabled={compositeRows.length <= 2}
                  onClick={() => setCompositeRows(compositeRows.filter((_, i) => i !== idx))}
                >
                  <Trash2 className="text-danger h-3.5 w-3.5" aria-hidden="true" />
                </Button>
              </div>
            </div>
          ))}
          {compositeRows.length < 6 && (
            <Button
              variant="secondary"
              size="sm"
              className="self-start"
              onClick={() =>
                setCompositeRows([
                  ...compositeRows,
                  {
                    field_key: activeFields[0]?.field_key ?? '',
                    rule_type: 'threshold_linear',
                    weight_pct: '0.00',
                    param_a: '10',
                    param_b: '',
                  },
                ])
              }
            >
              <Plus className="h-3.5 w-3.5" aria-hidden="true" />
              Add Component
            </Button>
          )}
        </div>
      )}

      <label className="flex items-center gap-2 text-xs text-text-secondary">
        <input
          type="checkbox"
          checked={outputQuality}
          onChange={(e) => setOutputQuality(e.target.checked)}
          className="accent-accent h-4 w-4"
        />
        <span>Tag as Output Quality metric (feeds separate Output Quality Index)</span>
      </label>

      <div className="border-border-subtle bg-surface-elevated flex flex-wrap items-end gap-2 rounded-[var(--radius-sm)] border p-3">
        <div className="min-w-[160px] flex-1">
          <Input
            label="Test Value (optional preview)"
            placeholder={ruleType === 'binary' ? 'true or false' : 'e.g. 95'}
            value={testInput}
            onChange={(e) => setTestInput(e.target.value)}
          />
        </div>
        <Button
          variant="secondary"
          size="sm"
          isLoading={testing}
          onClick={() => void handleTestRule()}
        >
          Validate & Preview
        </Button>
      </div>

      {preview && (
        <div className="border-success/30 bg-success/10 text-text-primary flex flex-col gap-1.5 rounded-[var(--radius-sm)] border p-3 text-xs">
          <p className="font-semibold text-success">
            Rule valid
            {preview.preview_score !== null ? ` · Preview score: ${preview.preview_score}/10` : ''}
          </p>
          {preview.preview_explanation && (
            <p className="text-text-secondary text-[11px]">{preview.preview_explanation}</p>
          )}
          {preview.overlap_warnings.map((w, i) => (
            <p key={i} className="text-warning flex items-center gap-1.5 text-[11px]">
              <AlertTriangle className="h-3.5 w-3.5 shrink-0" aria-hidden="true" />
              {w}
            </p>
          ))}
        </div>
      )}

      <div className="flex justify-end">
        <Button variant="primary" size="sm" isLoading={saving} onClick={() => void handleSave()}>
          Save Scoring Rule
        </Button>
      </div>
    </Card>
  );
}
