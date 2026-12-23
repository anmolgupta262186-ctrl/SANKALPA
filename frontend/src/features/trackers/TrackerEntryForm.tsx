import { useState, type FormEvent } from 'react';
import { Check, X } from 'lucide-react';
import { Button } from '../../components/ui/Button';
import { ErrorBanner } from '../../components/ui/ErrorBanner';
import { Input } from '../../components/ui/Input';
import { Select } from '../../components/ui/Select';
import type { TrackerFieldRead, TrackerRead } from '../../lib/platformTypes';

interface TrackerEntryFormProps {
  tracker: TrackerRead;
  defaultDate: string;
  initialValues?: Record<string, unknown>;
  initialNotes?: string | null;
  submitLabel?: string;
  submitting?: boolean;
  error?: { message: string; requestId: string | null } | null;
  onSubmit: (payload: {
    record_date: string;
    values_json: Record<string, unknown>;
    notes: string | null;
  }) => void;
  onCancel?: () => void;
}

interface SelectOption {
  key: string;
  label: string;
}

interface ChecklistItem {
  id: string;
  label: string;
}

export function TrackerEntryForm({
  tracker,
  defaultDate,
  initialValues,
  initialNotes = '',
  submitLabel = 'Save entry',
  submitting = false,
  error = null,
  onSubmit,
  onCancel,
}: TrackerEntryFormProps) {
  const [recordDate, setRecordDate] = useState(defaultDate);
  const [notes, setNotes] = useState(initialNotes ?? '');
  const [values, setValues] = useState<Record<string, unknown>>(() => initialValues ?? {});

  const isYesNo = tracker.tracking_mode === 'yes_no';
  const targetKind = String(tracker.target_config_json?.kind ?? 'simple_binary');
  const isThreshold = isYesNo && targetKind === 'threshold_condition';

  const [yesNoInputMode, setYesNoInputMode] = useState<'direct' | 'observed'>(() =>
    initialValues?.evaluation_source === 'observed_value' ? 'observed' : 'direct',
  );
  const [achieved, setAchieved] = useState<boolean | null>(() =>
    typeof initialValues?.achieved === 'boolean' ? initialValues.achieved : null,
  );
  const [observedValue, setObservedValue] = useState<string>(() =>
    initialValues?.observed_value !== undefined && initialValues?.observed_value !== null
      ? String(initialValues.observed_value)
      : '',
  );
  const [localError, setLocalError] = useState<string | null>(null);

  const activeFields = tracker.fields.filter(
    (f) => !f.is_archived && !(isYesNo && f.field_key === 'achieved'),
  );

  const setFieldValue = (key: string, val: unknown) => {
    setValues((prev) => ({ ...prev, [key]: val }));
  };

  const handleSubmit = (event: FormEvent<HTMLFormElement>) => {
    event.preventDefault();
    setLocalError(null);
    const out: Record<string, unknown> = {};

    if (isYesNo) {
      if (isThreshold && yesNoInputMode === 'observed') {
        if (!observedValue.trim()) {
          setLocalError('Enter a measured value or switch to Yes/No answer.');
          return;
        }
        out.observed_value = observedValue.trim();
      } else {
        if (achieved === null) {
          setLocalError('Choose Yes (Achieved) or No (Not Achieved).');
          return;
        }
        out.achieved = achieved;
      }
    }

    for (const field of activeFields) {
      const raw = values[field.field_key];
      if (raw === undefined || raw === null || raw === '') continue;
      if (field.field_type === 'duration' || field.field_type === 'rating') {
        out[field.field_key] = Number(raw);
      } else if (field.field_type === 'number' || field.field_type === 'currency') {
        out[field.field_key] = String(raw).trim();
      } else {
        out[field.field_key] = raw;
      }
    }

    onSubmit({
      record_date: recordDate,
      values_json: out,
      notes: notes.trim() ? notes.trim() : null,
    });
  };

  const renderField = (field: TrackerFieldRead) => {
    const val = values[field.field_key];
    const labelWithUnit = field.unit ? `${field.label} (${field.unit})` : field.label;

    switch (field.field_type) {
      case 'boolean':
        return (
          <label
            key={field.id}
            className="bg-surface border-border-subtle flex items-center justify-between rounded-[var(--radius-sm)] border px-3 py-2.5 text-sm"
          >
            <span className="text-text-primary">{labelWithUnit}</span>
            <input
              type="checkbox"
              checked={Boolean(val)}
              onChange={(e) => setFieldValue(field.field_key, e.target.checked)}
              className="accent-accent h-4 w-4"
            />
          </label>
        );
      case 'number':
      case 'currency':
        return (
          <Input
            key={field.id}
            label={labelWithUnit}
            type="text"
            inputMode="decimal"
            className="metric-value"
            value={val !== undefined && val !== null ? String(val) : ''}
            onChange={(e) => setFieldValue(field.field_key, e.target.value)}
            required={field.is_required}
            placeholder={field.field_type === 'currency' ? '0.00' : '0'}
          />
        );
      case 'duration':
        return (
          <Input
            key={field.id}
            label={labelWithUnit}
            type="number"
            min={0}
            max={1440}
            className="metric-value"
            value={val !== undefined && val !== null ? String(val) : ''}
            onChange={(e) => setFieldValue(field.field_key, e.target.value)}
            required={field.is_required}
            placeholder="Minutes"
          />
        );
      case 'rating': {
        const minR = Number(field.validation_json.min ?? 1);
        const maxR = Number(field.validation_json.max ?? 5);
        const range = Array.from({ length: maxR - minR + 1 }, (_, i) => minR + i);
        return (
          <div key={field.id} className="flex flex-col gap-1.5">
            <span className="text-text-secondary text-xs font-medium">{labelWithUnit}</span>
            <div className="flex flex-wrap gap-1.5">
              {range.map((n) => (
                <button
                  key={n}
                  type="button"
                  onClick={() => setFieldValue(field.field_key, n)}
                  className={`metric-value h-8 min-w-8 rounded-[var(--radius-sm)] border px-2 text-xs font-medium transition-colors ${
                    Number(val) === n
                      ? 'bg-accent border-accent text-white'
                      : 'bg-surface border-border-default text-text-secondary hover:bg-surface-hover'
                  }`}
                >
                  {n}
                </button>
              ))}
            </div>
          </div>
        );
      }
      case 'time_of_day':
        return (
          <Input
            key={field.id}
            label={labelWithUnit}
            type="text"
            className="metric-value"
            placeholder="HH:MM (24h)"
            value={typeof val === 'string' ? val : ''}
            onChange={(e) => setFieldValue(field.field_key, e.target.value)}
            required={field.is_required}
          />
        );
      case 'select': {
        const options = (field.validation_json.options as SelectOption[] | undefined) ?? [];
        return (
          <Select
            key={field.id}
            label={labelWithUnit}
            value={typeof val === 'string' ? val : ''}
            onChange={(e) => setFieldValue(field.field_key, e.target.value)}
            required={field.is_required}
          >
            <option value="">Select…</option>
            {options.map((opt) => (
              <option key={opt.key} value={opt.key}>
                {opt.label}
              </option>
            ))}
          </Select>
        );
      }
      case 'multi_select': {
        const options = (field.validation_json.options as SelectOption[] | undefined) ?? [];
        const selected = Array.isArray(val) ? (val as string[]) : [];
        const toggle = (key: string) => {
          const next = selected.includes(key)
            ? selected.filter((x) => x !== key)
            : [...selected, key];
          setFieldValue(field.field_key, next);
        };
        return (
          <div key={field.id} className="flex flex-col gap-1.5">
            <span className="text-text-secondary text-xs font-medium">{labelWithUnit}</span>
            <div className="flex flex-wrap gap-1.5">
              {options.map((opt) => {
                const active = selected.includes(opt.key);
                return (
                  <button
                    key={opt.key}
                    type="button"
                    onClick={() => toggle(opt.key)}
                    className={`rounded-full border px-2.5 py-1 text-xs transition-colors ${
                      active
                        ? 'bg-accent-soft border-accent text-text-primary'
                        : 'bg-surface border-border-default text-text-secondary hover:bg-surface-hover'
                    }`}
                  >
                    {opt.label}
                  </button>
                );
              })}
            </div>
          </div>
        );
      }
      case 'checklist': {
        const items = (field.validation_json.items as ChecklistItem[] | undefined) ?? [];
        const stateList = Array.isArray(val) ? (val as { id: string; done: boolean }[]) : [];
        const isDone = (id: string) => stateList.find((x) => x.id === id)?.done ?? false;
        const toggle = (id: string) => {
          const next = items.map((item) => ({
            id: item.id,
            done: item.id === id ? !isDone(item.id) : isDone(item.id),
          }));
          setFieldValue(field.field_key, next);
        };
        return (
          <div key={field.id} className="flex flex-col gap-1.5">
            <span className="text-text-secondary text-xs font-medium">{labelWithUnit}</span>
            <div className="flex flex-col gap-1">
              {items.map((item) => (
                <label
                  key={item.id}
                  className="bg-surface border-border-subtle flex items-center gap-2 rounded-[var(--radius-sm)] border px-3 py-2 text-xs"
                >
                  <input
                    type="checkbox"
                    checked={isDone(item.id)}
                    onChange={() => toggle(item.id)}
                    className="accent-accent h-4 w-4"
                  />
                  <span className="text-text-primary">{item.label}</span>
                </label>
              ))}
            </div>
          </div>
        );
      }
      case 'text':
      default:
        return (
          <Input
            key={field.id}
            label={labelWithUnit}
            type="text"
            value={typeof val === 'string' ? val : ''}
            onChange={(e) => setFieldValue(field.field_key, e.target.value)}
            required={field.is_required}
          />
        );
    }
  };

  return (
    <form onSubmit={handleSubmit} className="flex flex-col gap-3.5" noValidate>
      {(localError || error) && (
        <ErrorBanner
          title="Could not save entry"
          message={localError ?? error?.message ?? 'Validation failed.'}
          requestId={error?.requestId}
        />
      )}

      <Input
        label="Date"
        type="date"
        className="metric-value"
        value={recordDate}
        onChange={(e) => setRecordDate(e.target.value)}
        required
      />

      {isYesNo && (
        <div className="bg-surface border-border-subtle flex flex-col gap-3 rounded-[var(--radius-sm)] border p-3">
          {Boolean(tracker.target_config_json?.condition_label) && (
            <p className="text-text-primary text-xs font-medium">
              {String(tracker.target_config_json?.condition_label)}
            </p>
          )}
          {isThreshold && (
            <div className="flex gap-2">
              <button
                type="button"
                onClick={() => setYesNoInputMode('direct')}
                className={`rounded-[var(--radius-sm)] border px-2.5 py-1 text-xs font-medium ${
                  yesNoInputMode === 'direct'
                    ? 'bg-accent-soft border-accent text-text-primary'
                    : 'bg-surface-elevated border-border-default text-text-muted'
                }`}
              >
                Answer Yes/No
              </button>
              <button
                type="button"
                onClick={() => setYesNoInputMode('observed')}
                className={`rounded-[var(--radius-sm)] border px-2.5 py-1 text-xs font-medium ${
                  yesNoInputMode === 'observed'
                    ? 'bg-accent-soft border-accent text-text-primary'
                    : 'bg-surface-elevated border-border-default text-text-muted'
                }`}
              >
                Enter Measured Value
              </button>
            </div>
          )}

          {isThreshold && yesNoInputMode === 'observed' ? (
            <Input
              label={`Measured value (${String(tracker.target_config_json?.unit ?? '')})`}
              type="text"
              inputMode="decimal"
              className="metric-value"
              value={observedValue}
              onChange={(e) => setObservedValue(e.target.value)}
              hint={`Target: ${String(tracker.target_config_json?.operator)} ${String(
                tracker.target_config_json?.target_value,
              )} ${String(tracker.target_config_json?.unit ?? '')}`}
            />
          ) : (
            <div className="grid grid-cols-2 gap-2">
              <button
                type="button"
                onClick={() => setAchieved(true)}
                className={`flex h-10 items-center justify-center gap-1.5 rounded-[var(--radius-sm)] border text-sm font-medium transition-colors ${
                  achieved === true
                    ? 'bg-status-complete/20 border-status-complete text-status-complete'
                    : 'bg-surface-elevated border-border-default text-text-secondary hover:bg-surface-hover'
                }`}
              >
                <Check className="h-4 w-4" aria-hidden="true" />
                Yes (Achieved)
              </button>
              <button
                type="button"
                onClick={() => setAchieved(false)}
                className={`flex h-10 items-center justify-center gap-1.5 rounded-[var(--radius-sm)] border text-sm font-medium transition-colors ${
                  achieved === false
                    ? 'bg-status-missed/20 border-status-missed text-status-missed'
                    : 'bg-surface-elevated border-border-default text-text-secondary hover:bg-surface-hover'
                }`}
              >
                <X className="h-4 w-4" aria-hidden="true" />
                No (Not Achieved)
              </button>
            </div>
          )}
        </div>
      )}

      {!isYesNo && tracker.target_config_json?.kind === 'reference_target' && (
        <p className="text-text-muted text-[11px]">
          Reference target (informational): {String(tracker.target_config_json.operator ?? '')}{' '}
          {String(tracker.target_config_json.target_value ?? '')}{' '}
          {String(tracker.target_config_json.unit ?? '')}
        </p>
      )}

      {activeFields.map(renderField)}

      <Input
        label="Notes (optional)"
        value={notes}
        onChange={(e) => setNotes(e.target.value)}
        placeholder="Context for this log entry"
      />

      <div className="flex justify-end gap-2 pt-2">
        {onCancel && (
          <Button variant="secondary" size="sm" onClick={onCancel} disabled={submitting}>
            Cancel
          </Button>
        )}
        <Button type="submit" variant="primary" size="sm" isLoading={submitting}>
          {submitLabel}
        </Button>
      </div>
    </form>
  );
}
