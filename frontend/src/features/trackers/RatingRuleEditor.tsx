import { useState } from 'react';
import { Plus, Trash2 } from 'lucide-react';
import { Button } from '../../components/ui/Button';
import { Card } from '../../components/ui/Card';
import { ErrorBanner } from '../../components/ui/ErrorBanner';
import { Input } from '../../components/ui/Input';
import { Select } from '../../components/ui/Select';
import { apiClient } from '../../lib/apiClient';
import { extractErrorMessage } from '../../lib/errors';
import type {
  RangeTier,
  RatingPreviewResponse,
  TrackerFieldRead,
  TrackingMode,
} from '../../lib/platformTypes';

interface RatingRuleEditorProps {
  trackingMode: TrackingMode;
  fields: TrackerFieldRead[];
  enabled: boolean;
  config: Record<string, unknown> | null;
  onChange: (enabled: boolean, config: Record<string, unknown> | null) => void;
  onSave?: () => void;
  saving?: boolean;
}

const DEFAULT_TIERS: RangeTier[] = [
  {
    min: '0',
    min_inclusive: true,
    max: '60',
    max_inclusive: true,
    rating: '10',
    label: 'Excellent',
    status_kind: 'complete',
  },
  {
    min: '61',
    min_inclusive: true,
    max: '120',
    max_inclusive: true,
    rating: '8',
    label: 'Controlled',
    status_kind: 'complete',
  },
  {
    min: '120',
    min_inclusive: false,
    max: null,
    max_inclusive: true,
    rating: '3',
    label: 'High',
    status_kind: 'partial',
  },
];

export function RatingRuleEditor({
  trackingMode,
  fields,
  enabled,
  config,
  onChange,
  onSave,
  saving = false,
}: RatingRuleEditorProps) {
  const isYesNo = trackingMode === 'yes_no';
  const activeFields = fields.filter((f) => !f.is_archived);
  const numericFields = activeFields.filter((f) =>
    ['number', 'duration', 'currency', 'rating'].includes(f.field_type),
  );

  const ruleType = String(config?.rule_type ?? (isYesNo ? 'binary' : 'range_tiers'));
  const scaleMin = String(config?.scale_min ?? '0');
  const scaleMax = String(config?.scale_max ?? '10');
  const fieldKey = String(
    config?.field_key ?? (isYesNo ? 'achieved' : (numericFields[0]?.field_key ?? '')),
  );
  const tiers: RangeTier[] = Array.isArray(config?.tiers)
    ? (config.tiers as RangeTier[])
    : DEFAULT_TIERS;

  const [testValue, setTestValue] = useState(isYesNo ? 'true' : '95');
  const [preview, setPreview] = useState<RatingPreviewResponse | null>(null);
  const [previewError, setPreviewError] = useState<{
    message: string;
    requestId: string | null;
  } | null>(null);
  const [testing, setTesting] = useState(false);

  const updateCfg = (patch: Record<string, unknown>) => {
    const base: Record<string, unknown> = config ?? {
      rule_type: isYesNo ? 'binary' : 'range_tiers',
      field_key: fieldKey,
      scale_min: scaleMin,
      scale_max: scaleMax,
      ...(isYesNo ? { target_value: true } : { gap_policy: 'reject', tiers: DEFAULT_TIERS }),
    };
    onChange(enabled, { ...base, ...patch });
  };

  const handleTestPreview = async () => {
    setTesting(true);
    setPreviewError(null);
    setPreview(null);
    try {
      const cfgToTest = config ?? {
        rule_type: isYesNo ? 'binary' : 'range_tiers',
        field_key: fieldKey,
        scale_min: scaleMin,
        scale_max: scaleMax,
        ...(isYesNo ? { target_value: true } : { gap_policy: 'reject', tiers }),
      };
      const matched = activeFields.find((f) => f.field_key === fieldKey);
      const parsedVal = isYesNo ? testValue === 'true' : testValue.trim();
      const res = await apiClient.previewRating({
        rating_config_json: cfgToTest,
        test_value: parsedVal,
        unit: matched?.unit ?? null,
        field_type: matched?.field_type ?? null,
        tracking_mode: trackingMode,
      });
      setPreview(res);
    } catch (err) {
      setPreviewError(extractErrorMessage(err));
    } finally {
      setTesting(false);
    }
  };

  return (
    <Card className="flex flex-col gap-4 p-4">
      <div className="flex flex-wrap items-center justify-between gap-2">
        <div>
          <h3 className="text-text-primary text-sm font-semibold">
            Per-Tracker Rating Engine (ARD-09)
          </h3>
          <p className="text-text-muted text-[11px]">
            Optional bracketed rating on a custom scale — independent of overall scoring.
          </p>
        </div>
        <label className="flex items-center gap-2 text-xs text-text-primary">
          <input
            type="checkbox"
            checked={enabled}
            onChange={(e) => {
              const next = e.target.checked;
              onChange(
                next,
                next
                  ? (config ?? {
                      rule_type: isYesNo ? 'binary' : 'range_tiers',
                      field_key: isYesNo ? 'achieved' : (numericFields[0]?.field_key ?? 'value'),
                      scale_min: '0',
                      scale_max: '10',
                      ...(isYesNo
                        ? { target_value: true }
                        : { gap_policy: 'reject', tiers: DEFAULT_TIERS }),
                    })
                  : config,
              );
            }}
            className="accent-accent h-4 w-4"
          />
          Enable rating
        </label>
      </div>

      {enabled && (
        <div className="flex flex-col gap-3.5">
          <div className="grid grid-cols-2 gap-3 sm:grid-cols-4">
            <Select
              label="Rule"
              value={ruleType}
              onChange={(e) => updateCfg({ rule_type: e.target.value })}
            >
              {isYesNo ? (
                <option value="binary">Binary (Yes/No)</option>
              ) : (
                <>
                  <option value="range_tiers">Range Tiers</option>
                  <option value="threshold_linear">Threshold Linear</option>
                  <option value="cap_decay">Cap Decay</option>
                  <option value="target_band">Target Band</option>
                  <option value="scale_linear">Scale Linear</option>
                </>
              )}
            </Select>
            {!isYesNo && (
              <Select
                label="Field"
                value={fieldKey}
                onChange={(e) => updateCfg({ field_key: e.target.value })}
              >
                {numericFields.map((f) => (
                  <option key={f.id} value={f.field_key}>
                    {f.label}
                  </option>
                ))}
                {numericFields.length === 0 && <option value="value">value</option>}
              </Select>
            )}
            <Input
              label="Scale min"
              type="text"
              inputMode="decimal"
              className="metric-value"
              value={scaleMin}
              onChange={(e) => updateCfg({ scale_min: e.target.value })}
            />
            <Input
              label="Scale max"
              type="text"
              inputMode="decimal"
              className="metric-value"
              value={scaleMax}
              onChange={(e) => updateCfg({ scale_max: e.target.value })}
            />
          </div>

          {!isYesNo && ruleType === 'range_tiers' && (
            <div className="flex flex-col gap-2">
              <div className="flex items-center justify-between">
                <span className="text-text-secondary text-xs font-medium">Range Tiers</span>
                <Button
                  type="button"
                  variant="secondary"
                  size="sm"
                  onClick={() =>
                    updateCfg({
                      tiers: [
                        ...tiers,
                        {
                          min: '',
                          min_inclusive: true,
                          max: null,
                          max_inclusive: true,
                          rating: scaleMax,
                          label: 'New tier',
                          status_kind: 'partial',
                        },
                      ],
                    })
                  }
                >
                  <Plus className="h-3 w-3" aria-hidden="true" />
                  Add Tier
                </Button>
              </div>
              {tiers.map((tier, idx) => (
                <div
                  key={idx}
                  className="bg-surface-elevated border-border-subtle grid grid-cols-2 items-end gap-2 rounded-[var(--radius-sm)] border p-2.5 sm:grid-cols-6"
                >
                  <Input
                    label="Min"
                    className="metric-value"
                    value={tier.min ?? ''}
                    placeholder="-∞"
                    onChange={(e) => {
                      const next = [...tiers];
                      next[idx] = { ...tier, min: e.target.value.trim() || null };
                      updateCfg({ tiers: next });
                    }}
                  />
                  <Input
                    label="Max"
                    className="metric-value"
                    value={tier.max ?? ''}
                    placeholder="+∞"
                    onChange={(e) => {
                      const next = [...tiers];
                      next[idx] = { ...tier, max: e.target.value.trim() || null };
                      updateCfg({ tiers: next });
                    }}
                  />
                  <Input
                    label="Rating"
                    className="metric-value"
                    value={tier.rating}
                    onChange={(e) => {
                      const next = [...tiers];
                      next[idx] = { ...tier, rating: e.target.value };
                      updateCfg({ tiers: next });
                    }}
                  />
                  <Input
                    label="Label"
                    value={tier.label}
                    onChange={(e) => {
                      const next = [...tiers];
                      next[idx] = { ...tier, label: e.target.value };
                      updateCfg({ tiers: next });
                    }}
                  />
                  <Select
                    label="Status"
                    value={tier.status_kind ?? 'partial'}
                    onChange={(e) => {
                      const next = [...tiers];
                      next[idx] = {
                        ...tier,
                        status_kind: e.target.value as RangeTier['status_kind'],
                      };
                      updateCfg({ tiers: next });
                    }}
                  >
                    <option value="complete">Complete</option>
                    <option value="partial">Partial</option>
                    <option value="missed">Missed</option>
                    <option value="neutral">Neutral</option>
                  </Select>
                  <Button
                    type="button"
                    variant="ghost"
                    size="sm"
                    onClick={() => updateCfg({ tiers: tiers.filter((_, i) => i !== idx) })}
                    aria-label={`Remove tier ${idx + 1}`}
                  >
                    <Trash2 className="text-danger h-3.5 w-3.5" aria-hidden="true" />
                  </Button>
                </div>
              ))}
            </div>
          )}

          {/* Live rating preview */}
          <div className="bg-surface border-border-subtle flex flex-wrap items-end gap-2.5 rounded-[var(--radius-sm)] border p-3">
            {isYesNo ? (
              <Select
                label="Test outcome"
                value={testValue}
                onChange={(e) => setTestValue(e.target.value)}
              >
                <option value="true">Yes (Achieved)</option>
                <option value="false">No (Not Achieved)</option>
              </Select>
            ) : (
              <Input
                label="Test value"
                className="metric-value"
                value={testValue}
                onChange={(e) => setTestValue(e.target.value)}
                placeholder="e.g. 95"
              />
            )}
            <Button
              type="button"
              variant="secondary"
              size="sm"
              isLoading={testing}
              onClick={() => void handleTestPreview()}
            >
              Preview Rating
            </Button>
            {preview && (
              <p className="metric-value text-status-complete text-xs font-medium">
                {String(preview.explanation.summary ?? '')}
              </p>
            )}
          </div>

          {previewError && (
            <ErrorBanner
              title="Invalid rating rule"
              message={previewError.message}
              requestId={previewError.requestId}
            />
          )}
        </div>
      )}

      {onSave && (
        <div className="flex justify-end">
          <Button variant="primary" size="sm" isLoading={saving} onClick={onSave}>
            Save Rating Rule
          </Button>
        </div>
      )}
    </Card>
  );
}
