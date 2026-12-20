import { useCallback, useEffect, useState, type FormEvent } from 'react';
import { Check, RefreshCw } from 'lucide-react';
import { useAuth } from '../../app/providers/AuthProvider';
import { Button } from '../../components/ui/Button';
import { ErrorBanner } from '../../components/ui/ErrorBanner';
import { Skeleton } from '../../components/ui/Skeleton';
import {
  apiClient,
  type MissingPolicy,
  type ScoringTargets,
  type SettingsRead,
} from '../../lib/apiClient';
import { ApiError, extractErrorMessage } from '../../lib/errors';
import { formatUtcTimestamp } from '../../lib/format';
import { PrivacySection, type PrivacyDraft } from './PrivacySection';
import { ProfileSection, type ProfileDraft } from './ProfileSection';
import { ScoringTargetsSection } from './ScoringTargetsSection';
import { UpcomingSections } from './UpcomingSections';

export function SettingsPage() {
  const { updateUserDisplayName } = useAuth();

  const [loaded, setLoaded] = useState<SettingsRead | null>(null);
  const [profile, setProfile] = useState<ProfileDraft | null>(null);
  const [targets, setTargets] = useState<ScoringTargets | null>(null);
  const [missingPolicy, setMissingPolicy] = useState<MissingPolicy>('normalize_active');
  const [privacy, setPrivacy] = useState<PrivacyDraft | null>(null);

  const [loading, setLoading] = useState(true);
  const [saving, setSaving] = useState(false);
  const [saveSuccess, setSaveSuccess] = useState(false);
  const [error, setError] = useState<{
    message: string;
    requestId: string | null;
    isConflict?: boolean;
  } | null>(null);

  const hydrateFromServer = useCallback((data: SettingsRead) => {
    setLoaded(data);
    setProfile({
      display_name: data.display_name,
      timezone: data.timezone,
      currency: data.currency,
      week_start_day: data.week_start_day,
    });
    setTargets(data.targets_json);
    setMissingPolicy(data.scoring_missing_policy);
    setPrivacy({
      hide_private_mode: data.hide_private_mode,
      vault_autolock_seconds: data.vault_autolock_seconds,
      vault_include_restraint_signal: data.vault_include_restraint_signal,
    });
  }, []);

  const loadSettings = useCallback(async () => {
    setLoading(true);
    setError(null);
    setSaveSuccess(false);
    try {
      const data = await apiClient.getSettings();
      hydrateFromServer(data);
    } catch (err) {
      setError(extractErrorMessage(err));
    } finally {
      setLoading(false);
    }
  }, [hydrateFromServer]);

  useEffect(() => {
    let active = true;
    const fetchInitial = async () => {
      try {
        const data = await apiClient.getSettings();
        if (!active) return;
        hydrateFromServer(data);
      } catch (err) {
        if (!active) return;
        setError(extractErrorMessage(err));
      } finally {
        if (active) setLoading(false);
      }
    };
    void fetchInitial();
    return () => {
      active = false;
    };
  }, [hydrateFromServer]);

  const handleSave = async (event: FormEvent<HTMLFormElement>) => {
    event.preventDefault();
    if (!loaded || !profile || !targets || !privacy) return;

    setSaving(true);
    setError(null);
    setSaveSuccess(false);
    try {
      const updated = await apiClient.updateSettings({
        version: loaded.version,
        display_name: profile.display_name.trim(),
        timezone: profile.timezone,
        currency: profile.currency.trim().toUpperCase(),
        week_start_day: profile.week_start_day,
        targets_json: targets,
        scoring_missing_policy: missingPolicy,
        hide_private_mode: privacy.hide_private_mode,
        vault_autolock_seconds: privacy.vault_autolock_seconds,
        vault_include_restraint_signal: privacy.vault_include_restraint_signal,
      });
      hydrateFromServer(updated);
      updateUserDisplayName(updated.display_name);
      setSaveSuccess(true);
    } catch (err) {
      const extracted = extractErrorMessage(err);
      setError({
        ...extracted,
        isConflict: err instanceof ApiError && err.status === 409,
      });
    } finally {
      setSaving(false);
    }
  };

  if (loading) {
    return (
      <div className="flex flex-col gap-4" aria-label="Loading settings">
        <Skeleton className="h-8 w-48" />
        <Skeleton className="h-44 w-full" />
        <Skeleton className="h-64 w-full" />
      </div>
    );
  }

  if (!loaded || !profile || !targets || !privacy) {
    return (
      <ErrorBanner
        title="Unable to load settings"
        message={error?.message ?? 'Settings could not be retrieved.'}
        requestId={error?.requestId}
        onRetry={() => void loadSettings()}
      />
    );
  }

  return (
    <form onSubmit={(e) => void handleSave(e)} className="flex flex-col gap-5">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <p className="text-text-muted text-xs">
            Version <span className="metric-value text-text-secondary">v{loaded.version}</span> ·
            Last updated {formatUtcTimestamp(loaded.updated_at_utc)}
          </p>
        </div>
        <div className="flex items-center gap-2.5">
          {saveSuccess && (
            <span
              className="text-success inline-flex items-center gap-1 text-xs font-medium"
              aria-live="polite"
            >
              <Check className="h-3.5 w-3.5" aria-hidden="true" />
              Saved
            </span>
          )}
          <Button
            variant="secondary"
            size="sm"
            onClick={() => void loadSettings()}
            disabled={saving}
          >
            <RefreshCw className="h-3.5 w-3.5" aria-hidden="true" />
            Reload
          </Button>
          <Button type="submit" variant="primary" size="sm" isLoading={saving}>
            Save changes
          </Button>
        </div>
      </div>

      {error && (
        <ErrorBanner
          title={error.isConflict ? 'Version conflict detected' : 'Could not save settings'}
          message={error.message}
          requestId={error.requestId}
          onRetry={error.isConflict ? () => void loadSettings() : undefined}
        />
      )}

      <ProfileSection
        email={loaded.email}
        draft={profile}
        onChange={(next) => {
          setProfile(next);
          setSaveSuccess(false);
        }}
      />

      <ScoringTargetsSection
        formulaVersion={loaded.active_formula_version}
        missingPolicy={missingPolicy}
        targets={targets}
        onPolicyChange={(policy) => {
          setMissingPolicy(policy);
          setSaveSuccess(false);
        }}
        onTargetsChange={(next) => {
          setTargets(next);
          setSaveSuccess(false);
        }}
      />

      <PrivacySection
        draft={privacy}
        onChange={(next) => {
          setPrivacy(next);
          setSaveSuccess(false);
        }}
      />

      <UpcomingSections />
    </form>
  );
}
