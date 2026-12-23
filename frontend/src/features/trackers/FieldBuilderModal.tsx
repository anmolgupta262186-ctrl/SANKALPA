import { useState, type FormEvent } from 'react';
import { Button } from '../../components/ui/Button';
import { ErrorBanner } from '../../components/ui/ErrorBanner';
import { Input } from '../../components/ui/Input';
import { Modal } from '../../components/ui/Modal';
import { Select } from '../../components/ui/Select';
import { apiClient } from '../../lib/apiClient';
import { extractErrorMessage } from '../../lib/errors';
import type { AggregationMode, FieldType, TrackerFieldRead } from '../../lib/platformTypes';

interface FieldBuilderModalProps {
  isOpen: boolean;
  trackerId: string;
  onClose: () => void;
  onSaved: (field: TrackerFieldRead) => void;
}

const NUMERIC_TYPES: FieldType[] = ['number', 'duration', 'currency', 'rating'];

export function FieldBuilderModal({ isOpen, trackerId, onClose, onSaved }: FieldBuilderModalProps) {
  const [label, setLabel] = useState('');
  const [fieldKey, setFieldKey] = useState('');
  const [fieldType, setFieldType] = useState<FieldType>('number');
  const [unit, setUnit] = useState('');
  const [aggMode, setAggMode] = useState<AggregationMode>('sum');
  const [isRequired, setIsRequired] = useState(false);
  const [isPrimary, setIsPrimary] = useState(false);
  const [optionsText, setOptionsText] = useState('option_a:Option A\noption_b:Option B');
  const [checklistText, setChecklistText] = useState('item_1:Item 1\nitem_2:Item 2');
  const [saving, setSaving] = useState(false);
  const [error, setError] = useState<{ message: string; requestId: string | null } | null>(null);

  const isNumeric = NUMERIC_TYPES.includes(fieldType);

  const handleSubmit = async (event: FormEvent<HTMLFormElement>) => {
    event.preventDefault();
    setError(null);
    const cleanedKey = fieldKey
      .trim()
      .toLowerCase()
      .replace(/[^a-z0-9_]/g, '_');
    if (!label.trim() || !cleanedKey) {
      setError({ message: 'Label and snake_case field key are required.', requestId: null });
      return;
    }

    const validationJson: Record<string, unknown> = {};
    if (fieldType === 'currency') {
      const code = (unit.trim() || 'INR').toUpperCase();
      validationJson.currency_code = code;
      validationJson.decimals = 2;
      validationJson.min = '0';
    } else if (fieldType === 'select' || fieldType === 'multi_select') {
      const opts = optionsText
        .split('\n')
        .map((line) => line.trim())
        .filter(Boolean)
        .map((line) => {
          const [k, ...rest] = line.split(':');
          return { key: (k ?? '').trim().toLowerCase(), label: (rest.join(':') || k || '').trim() };
        });
      validationJson.options = opts;
    } else if (fieldType === 'checklist') {
      const items = checklistText
        .split('\n')
        .map((line) => line.trim())
        .filter(Boolean)
        .map((line) => {
          const [id, ...rest] = line.split(':');
          return { id: (id ?? '').trim(), label: (rest.join(':') || id || '').trim() };
        });
      validationJson.items = items;
    } else if (fieldType === 'rating') {
      validationJson.min = 1;
      validationJson.max = 5;
    }

    setSaving(true);
    try {
      const created = await apiClient.addTrackerField(trackerId, {
        field_key: cleanedKey,
        label: label.trim(),
        field_type: fieldType,
        unit: fieldType === 'currency' ? (unit.trim() || 'INR').toUpperCase() : unit.trim() || null,
        is_required: isRequired,
        is_primary_metric: isPrimary,
        aggregation_mode: isNumeric ? aggMode : aggMode === 'latest' ? 'latest' : 'count',
        validation_json: validationJson,
      });
      setLabel('');
      setFieldKey('');
      setUnit('');
      onSaved(created);
    } catch (err) {
      setError(extractErrorMessage(err));
    } finally {
      setSaving(false);
    }
  };

  return (
    <Modal isOpen={isOpen} onClose={onClose} title="Add Tracker Field" maxWidthClass="max-w-md">
      <form onSubmit={(e) => void handleSubmit(e)} className="flex flex-col gap-3" noValidate>
        {error && (
          <ErrorBanner
            title="Could not add field"
            message={error.message}
            requestId={error.requestId}
          />
        )}
        <Input
          label="Field label"
          value={label}
          onChange={(e) => {
            setLabel(e.target.value);
            if (!fieldKey) {
              setFieldKey(
                e.target.value
                  .trim()
                  .toLowerCase()
                  .replace(/[^a-z0-9]+/g, '_')
                  .replace(/^_+|_+$/g, ''),
              );
            }
          }}
          placeholder="e.g. Focused Minutes"
          required
        />
        <Input
          label="Field key (immutable once logged)"
          className="font-mono"
          value={fieldKey}
          onChange={(e) => setFieldKey(e.target.value.toLowerCase())}
          placeholder="focused_minutes"
          required
        />
        <div className="grid grid-cols-2 gap-3">
          <Select
            label="Field type"
            value={fieldType}
            onChange={(e) => {
              const nextType = e.target.value as FieldType;
              setFieldType(nextType);
              setAggMode(NUMERIC_TYPES.includes(nextType) ? 'sum' : 'count');
            }}
          >
            <option value="number">Number (Decimal)</option>
            <option value="duration">Duration (min)</option>
            <option value="currency">Currency (Decimal)</option>
            <option value="boolean">Boolean</option>
            <option value="rating">Rating (1–5)</option>
            <option value="text">Text</option>
            <option value="select">Select (single)</option>
            <option value="multi_select">Multi-Select (tags)</option>
            <option value="checklist">Checklist</option>
            <option value="time_of_day">Time of Day (HH:MM)</option>
          </Select>
          <Input
            label={fieldType === 'currency' ? 'ISO Currency' : 'Unit (optional)'}
            value={unit}
            onChange={(e) => setUnit(e.target.value)}
            placeholder={fieldType === 'currency' ? 'INR' : 'min / kcal / g'}
          />
        </div>
        <Select
          label="Aggregation mode"
          value={isNumeric ? aggMode : aggMode === 'latest' ? 'latest' : 'count'}
          onChange={(e) => setAggMode(e.target.value as AggregationMode)}
        >
          {isNumeric && (
            <>
              <option value="sum">SUM</option>
              <option value="avg">AVG</option>
              <option value="min">MIN</option>
              <option value="max">MAX</option>
            </>
          )}
          <option value="count">COUNT</option>
          <option value="latest">LATEST</option>
        </Select>

        {(fieldType === 'select' || fieldType === 'multi_select') && (
          <div className="flex flex-col gap-1">
            <label className="text-text-secondary text-xs font-medium">
              Options (one per line: key:Label)
            </label>
            <textarea
              rows={3}
              value={optionsText}
              onChange={(e) => setOptionsText(e.target.value)}
              className="bg-surface border-border-default text-text-primary rounded-[var(--radius-sm)] border p-2 font-mono text-xs"
            />
          </div>
        )}

        {fieldType === 'checklist' && (
          <div className="flex flex-col gap-1">
            <label className="text-text-secondary text-xs font-medium">
              Checklist items (one per line: id:Label)
            </label>
            <textarea
              rows={3}
              value={checklistText}
              onChange={(e) => setChecklistText(e.target.value)}
              className="bg-surface border-border-default text-text-primary rounded-[var(--radius-sm)] border p-2 font-mono text-xs"
            />
          </div>
        )}

        <div className="flex flex-wrap gap-4 pt-1 text-xs text-text-secondary">
          <label className="flex items-center gap-2">
            <input
              type="checkbox"
              checked={isRequired}
              onChange={(e) => setIsRequired(e.target.checked)}
              className="accent-accent h-4 w-4"
            />
            Required field
          </label>
          <label className="flex items-center gap-2">
            <input
              type="checkbox"
              checked={isPrimary}
              onChange={(e) => setIsPrimary(e.target.checked)}
              className="accent-accent h-4 w-4"
            />
            Primary metric
          </label>
        </div>

        <div className="flex justify-end gap-2 pt-2">
          <Button variant="secondary" size="sm" onClick={onClose} disabled={saving}>
            Cancel
          </Button>
          <Button type="submit" variant="primary" size="sm" isLoading={saving}>
            Add Field
          </Button>
        </div>
      </form>
    </Modal>
  );
}
