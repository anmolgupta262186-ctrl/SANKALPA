import { useState, type FormEvent } from 'react';
import { useNavigate } from 'react-router';
import { useAuth } from '../../app/providers/AuthProvider';
import { Button } from '../../components/ui/Button';
import { Card } from '../../components/ui/Card';
import { ErrorBanner } from '../../components/ui/ErrorBanner';
import { Input } from '../../components/ui/Input';
import { Select } from '../../components/ui/Select';
import { extractErrorMessage } from '../../lib/errors';
import { COMMON_TIMEZONES, detectBrowserTimezone, WEEK_DAYS } from '../../lib/format';

export function SetupWizardPage() {
  const { setup } = useAuth();
  const navigate = useNavigate();

  const detectedTz = detectBrowserTimezone();
  const timezoneOptions = COMMON_TIMEZONES.includes(detectedTz)
    ? COMMON_TIMEZONES
    : [detectedTz, ...COMMON_TIMEZONES];

  const [displayName, setDisplayName] = useState('');
  const [email, setEmail] = useState('');
  const [password, setPassword] = useState('');
  const [confirmPassword, setConfirmPassword] = useState('');
  const [timezone, setTimezone] = useState(detectedTz);
  const [currency, setCurrency] = useState('INR');
  const [weekStartDay, setWeekStartDay] = useState(1);

  const [formError, setFormError] = useState<{ message: string; requestId: string | null } | null>(
    null,
  );
  const [submitting, setSubmitting] = useState(false);

  const handleSubmit = async (event: FormEvent<HTMLFormElement>) => {
    event.preventDefault();
    setFormError(null);

    if (!displayName.trim()) {
      setFormError({ message: 'Please enter a display name.', requestId: null });
      return;
    }
    if (!email.trim()) {
      setFormError({ message: 'Please enter an email address.', requestId: null });
      return;
    }
    if (password.length < 10) {
      setFormError({
        message: 'Password must be at least 10 characters long.',
        requestId: null,
      });
      return;
    }
    if (password !== confirmPassword) {
      setFormError({ message: 'Passwords do not match.', requestId: null });
      return;
    }

    setSubmitting(true);
    try {
      await setup({
        display_name: displayName.trim(),
        email: email.trim(),
        password,
        timezone,
        currency: currency.trim().toUpperCase(),
        week_start_day: weekStartDay,
      });
      navigate('/', { replace: true });
    } catch (err) {
      setFormError(extractErrorMessage(err));
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <div className="bg-canvas flex min-h-screen items-center justify-center p-4 sm:p-6">
      <div className="w-full max-w-lg">
        <div className="mb-6 text-center">
          <div className="bg-accent-soft border-accent/30 text-accent-hover mx-auto mb-3 flex h-12 w-12 items-center justify-center rounded-[var(--radius-md)] border text-lg font-semibold">
            स
          </div>
          <h1 className="text-text-primary text-[22px] font-semibold tracking-tight">
            Welcome to SANKALPA
          </h1>
          <p className="text-text-secondary mt-1 text-sm">
            Complete your one-time local setup to initialize your workspace. All scoring targets can
            be edited anytime in Settings.
          </p>
        </div>

        <Card className="p-6">
          <form onSubmit={(e) => void handleSubmit(e)} className="flex flex-col gap-4" noValidate>
            {formError && (
              <ErrorBanner
                title="Setup could not complete"
                message={formError.message}
                requestId={formError.requestId}
              />
            )}

            <Input
              label="Display name"
              name="display_name"
              autoComplete="name"
              placeholder="e.g., Alex"
              value={displayName}
              onChange={(e) => setDisplayName(e.target.value)}
              required
            />

            <Input
              label="Email"
              name="email"
              type="email"
              autoComplete="email"
              placeholder="you@example.com"
              value={email}
              onChange={(e) => setEmail(e.target.value)}
              required
            />

            <div className="grid grid-cols-1 gap-4 sm:grid-cols-2">
              <Input
                label="Password"
                name="password"
                type="password"
                autoComplete="new-password"
                hint="Minimum 10 characters (hashed with Argon2id)"
                value={password}
                onChange={(e) => setPassword(e.target.value)}
                required
              />
              <Input
                label="Confirm password"
                name="confirm_password"
                type="password"
                autoComplete="new-password"
                value={confirmPassword}
                onChange={(e) => setConfirmPassword(e.target.value)}
                required
              />
            </div>

            <div className="border-border-subtle grid grid-cols-1 gap-4 border-t pt-4 sm:grid-cols-3">
              <Select
                label="Timezone"
                name="timezone"
                value={timezone}
                onChange={(e) => setTimezone(e.target.value)}
              >
                {timezoneOptions.map((tz) => (
                  <option key={tz} value={tz}>
                    {tz}
                  </option>
                ))}
              </Select>

              <Input
                label="Currency"
                name="currency"
                maxLength={3}
                value={currency}
                onChange={(e) => setCurrency(e.target.value.toUpperCase())}
              />

              <Select
                label="Week starts"
                name="week_start_day"
                value={weekStartDay}
                onChange={(e) => setWeekStartDay(Number(e.target.value))}
              >
                {WEEK_DAYS.map((day) => (
                  <option key={day.value} value={day.value}>
                    {day.label}
                  </option>
                ))}
              </Select>
            </div>

            <Button
              type="submit"
              variant="primary"
              size="lg"
              isLoading={submitting}
              className="mt-2"
            >
              Initialize workspace
            </Button>
          </form>
        </Card>

        <p className="text-text-muted mt-4 text-center text-xs">
          Local-first workspace. Refresh sessions are hashed and stored server-side in SQLite.
        </p>
      </div>
    </div>
  );
}
