import { useCallback, useEffect, useMemo, useState, type FormEvent } from 'react';
import { Check, RefreshCw, RotateCcw } from 'lucide-react';
import { useAuth } from '../../app/providers/AuthProvider';
import { usePlatform } from '../../app/providers/PlatformProvider';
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
import { purgeCachedScoringResponses } from '../../lib/offlineCache';
import { AccountSecuritySection } from './AccountSecuritySection';
import { BackupExportSection } from './BackupExportSection';
import { PrivacySection, type PrivacyDraft } from './PrivacySection';
import { ProfileSection, type ProfileDraft } from './ProfileSection';
import { ScoringTargetsSection } from './ScoringTargetsSection';
import { UpcomingSections } from './UpcomingSections';

const HHMM_RE = /^(?:[01]\d|2[0-3]):[0-5]\d$/;
const ISO_CURRENCY_RE = /^[A-Z]{3}$/;

function validateSettingsDraft(
  profile: ProfileDraft,
  targets: ScoringTargets,
  privacy: PrivacyDraft,
  minCoveragePct: string,
): string | null {
  if (!profile.display_name.trim()) return 'Display name cannot be blank.';
  if (!ISO_CURRENCY_RE.test(profile.currency.trim().toUpperCase())) {
    return 'Currency must be a 3-letter ISO-4217 code (e.g. INR, USD).';
  }
  if (
    targets.digital_discipline.distracting_hard_cap_min <=
    targets.digital_discipline.distracting_daily_limit_min
  ) {
    return 'Digital Discipline hard cap must be greater than daily limit.';
  }
  if (
    targets.sleep_recovery.sleep_max_full_minutes < targets.sleep_recovery.sleep_min_full_minutes
  ) {
    return 'Sleep max full minutes must be greater than or equal to min full minutes.';
  }
  if (!HHMM_RE.test(targets.sleep_recovery.target_bedtime_local)) {
    return 'Sleep target bedtime must use 24-hour HH:MM format.';
  }
  if (!HHMM_RE.test(targets.time_management.morning_plan_cutoff_local)) {
    return 'Morning plan cutoff must use 24-hour HH:MM format.';
  }
  const spendNum = Number(targets.financial_discipline.daily_spend_target);
  if (
    !/^\d+(?:\.\d{1,2})?$/.test(targets.financial_discipline.daily_spend_target.trim()) ||
    !Number.isFinite(spendNum) ||
    spendNum <= 0
  ) {
    return 'Daily spend target must be a positive decimal amount (up to 2 decimal places).';
  }
  if (privacy.vault_autolock_seconds < 30 || privacy.vault_autolock_seconds > 3600) {
    return 'Auto-lock timeout must be between 30 and 3600 seconds.';
  }
  const covNum = Number(minCoveragePct);
  if (
    !/^\d+(?:\.\d{1,2})?$/.test(minCoveragePct.trim()) ||
    !Number.isFinite(covNum) ||
    covNum < 0 ||
    covNum > 100
  ) {
    return 'Minimum coverage % must be between 0.00 and 100.00.';
  }
  return null;
}

export function SettingsPage() {
  const { updateUserDisplayName } = useAuth();
  const { setHidePrivateMode } = usePlatform();

  const [loaded, setLoaded] = useState<SettingsRead | null>(null);
  const [profile, setProfile] = useState<ProfileDraft | null>(null);
  const [targets, setTargets] = useState<ScoringTargets | null>(null);
  const [missingPolicy, setMissingPolicy] = useState<MissingPolicy>('normalize_active');
  const [minCoveragePct, setMinCoveragePct] = useState('50.00');
  const [gamificationEnabled, setGamificationEnabled] = useState(true);
  const [privacy, setPrivacy] = useState<PrivacyDraft | null>(null);

  const [loading, setLoading] = useState(true);
  const [saving, setSaving] = useState(false);
  const [saveSuccess, setSaveSuccess] = useState(false);
  const [validationError, setValidationError] = useState<string | null>(null);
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
    setMinCoveragePct(data.scoring_min_coverage_pct ?? '50.00');
    setGamificationEnabled(data.gamification_enabled ?? true);
    setPrivacy({
      hide_private_mode: data.hide_private_mode,
      vault_autolock_seconds: data.vault_autolock_seconds,
      vault_include_restraint_signal: data.vault_include_restraint_signal,
    });
    setValidationError(null);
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

  const isDirty = useMemo(() => {
    if (!loaded || !profile || !targets || !privacy) return false;
    const loadedProfile: ProfileDraft = {
      display_name: loaded.display_name,
      timezone: loaded.timezone,
      currency: loaded.currency,
      week_start_day: loaded.week_start_day,
    };
    const loadedPrivacy: PrivacyDraft = {
      hide_private_mode: loaded.hide_private_mode,
      vault_autolock_seconds: loaded.vault_autolock_seconds,
      vault_include_restraint_signal: loaded.vault_include_restraint_signal,
    };
    return (
      JSON.stringify(profile) !== JSON.stringify(loadedProfile) ||
      JSON.stringify(targets) !== JSON.stringify(loaded.targets_json) ||
      missingPolicy !== loaded.scoring_missing_policy ||
      minCoveragePct !== (loaded.scoring_min_coverage_pct ?? '50.00') ||
      gamificationEnabled !== (loaded.gamification_enabled ?? true) ||
      JSON.stringify(privacy) !== JSON.stringify(loadedPrivacy)
    );
  }, [loaded, profile, targets, missingPolicy, minCoveragePct, gamificationEnabled, privacy]);

  const handleDiscard = () => {
    if (!loaded) return;
    hydrateFromServer(loaded);
    setError(null);
    setSaveSuccess(false);
  };

  const handleSave = async (event: FormEvent<HTMLFormElement>) => {
    event.preventDefault();
    if (!loaded || !profile || !targets || !privacy) return;

    const inlineErr = validateSettingsDraft(profile, targets, privacy, minCoveragePct);
    if (inlineErr) {
      setValidationError(inlineErr);
      setSaveSuccess(false);
      return;
    }

    setValidationError(null);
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
        scoring_min_coverage_pct: minCoveragePct.trim(),
        gamification_enabled: gamificationEnabled,
        hide_private_mode: privacy.hide_private_mode,
        vault_autolock_seconds: privacy.vault_autolock_seconds,
        vault_include_restraint_signal: privacy.vault_include_restraint_signal,
      });
      hydrateFromServer(updated);
      updateUserDisplayName(updated.display_name);
      setHidePrivateMode(updated.hide_private_mode);
      if (updated.hide_private_mode) {
        await purgeCachedScoringResponses();
      }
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
    <div className="flex flex-col gap-6 pb-20">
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
          </div>
        </div>

        {validationError && <ErrorBanner title="Validation error" message={validationError} />}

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
            setValidationError(null);
          }}
        />

        <ScoringTargetsSection
          formulaVersion={loaded.active_formula_version}
          missingPolicy={missingPolicy}
          minCoveragePct={minCoveragePct}
          gamificationEnabled={gamificationEnabled}
          targets={targets}
          onPolicyChange={(policy) => {
            setMissingPolicy(policy);
            setSaveSuccess(false);
            setValidationError(null);
          }}
          onMinCoverageChange={(val) => {
            setMinCoveragePct(val);
            setSaveSuccess(false);
            setValidationError(null);
          }}
          onGamificationEnabledChange={(en) => {
            setGamificationEnabled(en);
            setSaveSuccess(false);
            setValidationError(null);
          }}
          onTargetsChange={(next) => {
            setTargets(next);
            setSaveSuccess(false);
            setValidationError(null);
          }}
        />

        <PrivacySection
          draft={privacy}
          onChange={(next) => {
            setPrivacy(next);
            setSaveSuccess(false);
            setValidationError(null);
          }}
        />

        {/* Sticky bottom Save/Discard bar when dirty (ARD-12) */}
        {isDirty && (
          <div
            role="region"
            aria-label="Unsaved settings changes"
            className="bg-surface-elevated/95 border-border-strong sticky bottom-16 z-20 flex flex-wrap items-center justify-between gap-3 rounded-[var(--radius-md)] border px-4 py-3 shadow-2xl backdrop-blur-md md:bottom-4"
          >
            <div className="flex items-center gap-2 text-xs">
              <span className="bg-warning h-2 w-2 rounded-full" aria-hidden="true" />
              <span className="text-text-primary font-medium">Unsaved changes</span>
            </div>
            <div className="flex items-center gap-2">
              <Button
                type="button"
                variant="secondary"
                size="sm"
                onClick={handleDiscard}
                disabled={saving}
              >
                <RotateCcw className="h-3.5 w-3.5" aria-hidden="true" />
                Discard Changes
              </Button>
              <Button type="submit" variant="primary" size="sm" isLoading={saving}>
                Save Changes
              </Button>
            </div>
          </div>
        )}
      </form>

      <BackupExportSection />

      <AccountSecuritySection accountEmail={loaded.email} />

      <UpcomingSections />
    </div>
  );
}
