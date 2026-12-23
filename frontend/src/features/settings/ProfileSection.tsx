import { Card } from '../../components/ui/Card';
import { Input } from '../../components/ui/Input';
import { Select } from '../../components/ui/Select';
import { COMMON_TIMEZONES, WEEK_DAYS } from '../../lib/format';

export interface ProfileDraft {
  display_name: string;
  timezone: string;
  currency: string;
  week_start_day: number;
}

interface ProfileSectionProps {
  email: string;
  draft: ProfileDraft;
  onChange: (next: ProfileDraft) => void;
}

export function ProfileSection({ email, draft, onChange }: ProfileSectionProps) {
  const timezoneOptions = COMMON_TIMEZONES.includes(draft.timezone)
    ? COMMON_TIMEZONES
    : [draft.timezone, ...COMMON_TIMEZONES];

  return (
    <Card className="flex flex-col gap-4">
      <div>
        <h2 className="text-text-primary text-[15px] font-semibold">Profile & Preferences</h2>
        <p className="text-text-muted mt-0.5 text-xs">
          Used for logical record_date boundaries, weekly rollups, and currency formatting.
        </p>
      </div>

      <div className="grid grid-cols-1 gap-4 sm:grid-cols-2">
        <Input
          label="Display name"
          value={draft.display_name}
          onChange={(e) => onChange({ ...draft, display_name: e.target.value })}
        />
        <Input label="Account email" value={email} disabled hint="Identifier used to sign in" />
        <Select
          label="Timezone (IANA)"
          value={draft.timezone}
          onChange={(e) => onChange({ ...draft, timezone: e.target.value })}
        >
          {timezoneOptions.map((tz) => (
            <option key={tz} value={tz}>
              {tz}
            </option>
          ))}
        </Select>
        <div className="grid grid-cols-2 gap-3">
          <Input
            label="Currency"
            maxLength={3}
            value={draft.currency}
            onChange={(e) => onChange({ ...draft, currency: e.target.value.toUpperCase() })}
            hint="ISO-4217 code"
          />
          <Select
            label="Week start"
            value={draft.week_start_day}
            onChange={(e) => onChange({ ...draft, week_start_day: Number(e.target.value) })}
          >
            {WEEK_DAYS.map((d) => (
              <option key={d.value} value={d.value}>
                {d.label}
              </option>
            ))}
          </Select>
        </div>
      </div>
    </Card>
  );
}
