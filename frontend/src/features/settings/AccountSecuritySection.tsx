import { useCallback, useEffect, useState, type FormEvent } from 'react';
import { AlertTriangle, CheckCircle2, KeyRound, LogOut, MonitorSmartphone } from 'lucide-react';
import { useAuth } from '../../app/providers/AuthProvider';
import { Badge } from '../../components/ui/Badge';
import { Button } from '../../components/ui/Button';
import { Card } from '../../components/ui/Card';
import { ErrorBanner } from '../../components/ui/ErrorBanner';
import { Input } from '../../components/ui/Input';
import { Modal } from '../../components/ui/Modal';
import { apiClient, type SessionPublic } from '../../lib/apiClient';
import { extractErrorMessage } from '../../lib/errors';
import { formatUtcTimestamp } from '../../lib/format';

const DELETE_PHRASE = 'DELETE MY ACCOUNT';

function parseUserAgentLabel(ua: string | null): string {
  if (!ua) return 'Unknown client';
  if (ua.includes('Chrome/')) return 'Chrome';
  if (ua.includes('Firefox/')) return 'Firefox';
  if (ua.includes('Safari/') && !ua.includes('Chrome/')) return 'Safari';
  if (ua.includes('Edg/')) return 'Edge';
  return ua.slice(0, 48);
}

interface AccountSecuritySectionProps {
  accountEmail: string;
}

export function AccountSecuritySection({ accountEmail }: AccountSecuritySectionProps) {
  const { connectionStatus, applyAuthToken, handleAccountDeleted } = useAuth();
  const isOffline = connectionStatus === 'offline';

  // Change password state
  const [currentPassword, setCurrentPassword] = useState('');
  const [newPassword, setNewPassword] = useState('');
  const [confirmPassword, setConfirmPassword] = useState('');
  const [pwSaving, setPwSaving] = useState(false);
  const [pwNotice, setPwNotice] = useState<string | null>(null);
  const [pwError, setPwError] = useState<{ message: string; requestId: string | null } | null>(
    null,
  );

  // Sessions state
  const [sessions, setSessions] = useState<SessionPublic[]>([]);
  const [sessionsLoading, setSessionsLoading] = useState(true);
  const [sessionsBusy, setSessionsBusy] = useState<string | null>(null);
  const [sessionsError, setSessionsError] = useState<{
    message: string;
    requestId: string | null;
  } | null>(null);
  const [sessionsNotice, setSessionsNotice] = useState<string | null>(null);

  // Delete account modal state
  const [deleteOpen, setDeleteOpen] = useState(false);
  const [delPassword, setDelPassword] = useState('');
  const [delEmail, setDelEmail] = useState('');
  const [delPhrase, setDelPhrase] = useState('');
  const [delError, setDelError] = useState<string | null>(null);
  const [deleting, setDeleting] = useState(false);

  const loadSessions = useCallback(async () => {
    setSessionsLoading(true);
    setSessionsError(null);
    try {
      const data = await apiClient.listSessions();
      setSessions(data);
    } catch (err) {
      setSessionsError(extractErrorMessage(err));
    } finally {
      setSessionsLoading(false);
    }
  }, []);

  useEffect(() => {
    let active = true;
    const init = async () => {
      try {
        const data = await apiClient.listSessions();
        if (active) setSessions(data);
      } catch (err) {
        if (active) setSessionsError(extractErrorMessage(err));
      } finally {
        if (active) setSessionsLoading(false);
      }
    };
    void init();
    return () => {
      active = false;
    };
  }, []);

  const handleChangePassword = async (event: FormEvent<HTMLFormElement>) => {
    event.preventDefault();
    setPwError(null);
    setPwNotice(null);

    if (!currentPassword) {
      setPwError({ message: 'Enter your current password.', requestId: null });
      return;
    }
    if (newPassword.length < 10 || newPassword.length > 128) {
      setPwError({
        message: 'New password must be between 10 and 128 characters.',
        requestId: null,
      });
      return;
    }
    if (newPassword !== confirmPassword) {
      setPwError({ message: 'New passwords do not match.', requestId: null });
      return;
    }
    if (newPassword === currentPassword) {
      setPwError({
        message: 'New password must be different from your current password.',
        requestId: null,
      });
      return;
    }

    setPwSaving(true);
    try {
      const resp = await apiClient.changePassword({
        current_password: currentPassword,
        new_password: newPassword,
      });
      applyAuthToken(resp);
      setCurrentPassword('');
      setNewPassword('');
      setConfirmPassword('');
      setPwNotice(
        `Password updated. ${resp.revoked_other_sessions} other active session(s) were signed out.`,
      );
      await loadSessions();
    } catch (err) {
      setPwError(extractErrorMessage(err));
    } finally {
      setPwSaving(false);
    }
  };

  const handleRevokeSession = async (sessionId: string) => {
    setSessionsBusy(sessionId);
    setSessionsError(null);
    setSessionsNotice(null);
    try {
      await apiClient.revokeSession(sessionId);
      setSessionsNotice('Session revoked.');
      await loadSessions();
    } catch (err) {
      setSessionsError(extractErrorMessage(err));
    } finally {
      setSessionsBusy(null);
    }
  };

  const handleRevokeOthers = async () => {
    setSessionsBusy('__others__');
    setSessionsError(null);
    setSessionsNotice(null);
    try {
      const res = await apiClient.revokeOtherSessions();
      setSessionsNotice(`Signed out ${res.revoked_count} other active session(s).`);
      await loadSessions();
    } catch (err) {
      setSessionsError(extractErrorMessage(err));
    } finally {
      setSessionsBusy(null);
    }
  };

  const handleDeleteAccount = async (event: FormEvent<HTMLFormElement>) => {
    event.preventDefault();
    setDelError(null);
    if (!delPassword) {
      setDelError('Current password is required.');
      return;
    }
    if (delEmail.trim().toLowerCase() !== accountEmail.toLowerCase()) {
      setDelError('Confirmation email must match your account email.');
      return;
    }
    if (delPhrase !== DELETE_PHRASE) {
      setDelError(`Type exactly "${DELETE_PHRASE}" to confirm.`);
      return;
    }

    setDeleting(true);
    try {
      await apiClient.deleteAccount({
        current_password: delPassword,
        confirm_email: delEmail.trim(),
        confirm_phrase: delPhrase,
      });
      setDeleteOpen(false);
      await handleAccountDeleted();
    } catch (err) {
      setDelError(extractErrorMessage(err).message);
    } finally {
      setDeleting(false);
    }
  };

  const otherSessionsCount = sessions.filter((s) => !s.is_current).length;

  return (
    <section aria-labelledby="account-security-heading" className="flex flex-col gap-4">
      <h2 id="account-security-heading" className="text-text-primary text-base font-semibold">
        Account & Security
      </h2>

      {/* Change Password card */}
      <Card className="flex flex-col gap-4">
        <div className="flex items-center gap-2">
          <KeyRound className="text-accent-hover h-4 w-4" aria-hidden="true" />
          <h3 className="text-text-primary text-sm font-semibold">Change Password</h3>
        </div>
        {pwError && (
          <ErrorBanner
            title="Password change failed"
            message={pwError.message}
            requestId={pwError.requestId}
          />
        )}
        {pwNotice && (
          <div
            role="status"
            className="bg-success/10 border-success/30 text-success flex items-center gap-2 rounded-[var(--radius-md)] border px-3 py-2 text-xs font-medium"
          >
            <CheckCircle2 className="h-4 w-4 shrink-0" aria-hidden="true" />
            <span>{pwNotice}</span>
          </div>
        )}
        <form
          onSubmit={(e) => void handleChangePassword(e)}
          className="grid grid-cols-1 gap-3 md:grid-cols-3"
        >
          <Input
            label="Current password"
            type="password"
            autoComplete="current-password"
            value={currentPassword}
            onChange={(e) => setCurrentPassword(e.target.value)}
            disabled={isOffline || pwSaving}
          />
          <Input
            label="New password"
            type="password"
            autoComplete="new-password"
            hint="10–128 characters"
            value={newPassword}
            onChange={(e) => setNewPassword(e.target.value)}
            disabled={isOffline || pwSaving}
          />
          <Input
            label="Confirm new password"
            type="password"
            autoComplete="new-password"
            value={confirmPassword}
            onChange={(e) => setConfirmPassword(e.target.value)}
            disabled={isOffline || pwSaving}
          />
          <div className="md:col-span-3 flex justify-end">
            <Button
              type="submit"
              variant="primary"
              size="sm"
              isLoading={pwSaving}
              disabled={isOffline}
            >
              Update Password
            </Button>
          </div>
        </form>
      </Card>

      {/* Active Sessions card */}
      <Card className="flex flex-col gap-4">
        <div className="flex flex-wrap items-center justify-between gap-2">
          <div className="flex items-center gap-2">
            <MonitorSmartphone className="text-accent-hover h-4 w-4" aria-hidden="true" />
            <h3 className="text-text-primary text-sm font-semibold">Active Sessions</h3>
          </div>
          <Button
            variant="secondary"
            size="sm"
            onClick={() => void handleRevokeOthers()}
            isLoading={sessionsBusy === '__others__'}
            disabled={isOffline || otherSessionsCount === 0}
          >
            <LogOut className="h-3.5 w-3.5" aria-hidden="true" />
            Sign out all other sessions
          </Button>
        </div>
        {sessionsError && (
          <ErrorBanner
            title="Could not load sessions"
            message={sessionsError.message}
            requestId={sessionsError.requestId}
          />
        )}
        {sessionsNotice && (
          <p role="status" className="text-success text-xs font-medium">
            {sessionsNotice}
          </p>
        )}
        {sessionsLoading ? (
          <p className="text-text-muted text-xs">Loading active sessions…</p>
        ) : sessions.length === 0 ? (
          <p className="text-text-secondary text-xs">No active sessions found.</p>
        ) : (
          <div className="flex flex-col gap-2">
            {sessions.map((s) => (
              <div
                key={s.id}
                className="bg-surface border-border-subtle flex flex-wrap items-center justify-between gap-3 rounded-[var(--radius-md)] border px-3 py-2.5 text-xs"
              >
                <div className="flex min-w-0 flex-col gap-0.5">
                  <div className="flex items-center gap-2">
                    <span className="text-text-primary font-medium">
                      {parseUserAgentLabel(s.user_agent)}
                    </span>
                    {s.is_current && <Badge tone="accent">Current</Badge>}
                  </div>
                  <p className="text-text-muted truncate">
                    IP{' '}
                    <span className="metric-value text-text-secondary">{s.ip_address ?? '—'}</span>{' '}
                    · Created {formatUtcTimestamp(s.created_at_utc)} · Last used{' '}
                    {formatUtcTimestamp(s.last_used_at_utc)}
                  </p>
                </div>
                {!s.is_current && (
                  <Button
                    variant="ghost"
                    size="sm"
                    onClick={() => void handleRevokeSession(s.id)}
                    isLoading={sessionsBusy === s.id}
                    disabled={isOffline}
                  >
                    Revoke
                  </Button>
                )}
              </div>
            ))}
          </div>
        )}
      </Card>

      {/* Danger Zone card */}
      <Card className="border-danger/30 flex flex-col gap-3">
        <div className="flex flex-wrap items-center justify-between gap-3">
          <div className="flex items-center gap-2">
            <AlertTriangle className="text-danger h-4 w-4" aria-hidden="true" />
            <div>
              <h3 className="text-danger text-sm font-semibold">Danger Zone — Delete Account</h3>
              <p className="text-text-secondary text-xs">
                Permanently deletes your account and all owned trackers, entries, scores,
                reflections, and settings from the active SQLite database.
              </p>
            </div>
          </div>
          <Button
            variant="danger"
            size="sm"
            onClick={() => {
              setDelPassword('');
              setDelEmail('');
              setDelPhrase('');
              setDelError(null);
              setDeleteOpen(true);
            }}
            disabled={isOffline}
          >
            Delete Account
          </Button>
        </div>
      </Card>

      {/* High-friction account deletion modal */}
      <Modal
        isOpen={deleteOpen}
        onClose={() => setDeleteOpen(false)}
        title="Delete Account Permanently"
        maxWidthClass="max-w-lg"
      >
        <form onSubmit={(e) => void handleDeleteAccount(e)} className="flex flex-col gap-4">
          <div className="bg-danger/10 border-danger/30 text-text-secondary space-y-1.5 rounded-[var(--radius-md)] border p-3 text-xs leading-relaxed">
            <p className="text-danger font-semibold">SQLite Data-Erasure & Backup Notice</p>
            <p>
              1. Deleting your account removes all owned rows via{' '}
              <code className="font-mono">ON DELETE CASCADE</code> and compacts SQLite with{' '}
              <code className="font-mono">PRAGMA wal_checkpoint(TRUNCATE)</code> +{' '}
              <code className="font-mono">VACUUM</code>. This removes active DB pages,{' '}
              <strong>but does not guarantee cryptographic or forensic erasure</strong> on SSD/NVMe
              wear-leveling blocks or unencrypted ext4 journals (R-06).
            </p>
            <p>
              2. Existing backups in <code className="font-mono">backend/data/backups/</code> and
              any previously downloaded JSON/CSV exports are <strong>not</strong> deleted
              automatically — remove them manually if desired.
            </p>
            <p>
              3. Browser read-only API caches are purged automatically on deletion; OS swap and
              external backups remain outside app control.
            </p>
          </div>

          {delError && <ErrorBanner title="Cannot delete account" message={delError} />}

          <Input
            label="Current password"
            type="password"
            autoComplete="current-password"
            value={delPassword}
            onChange={(e) => setDelPassword(e.target.value)}
            required
          />
          <Input
            label={`Confirm email (${accountEmail})`}
            type="email"
            placeholder={accountEmail}
            value={delEmail}
            onChange={(e) => setDelEmail(e.target.value)}
            required
          />
          <Input
            label={`Type ${DELETE_PHRASE} to confirm`}
            type="text"
            placeholder={DELETE_PHRASE}
            value={delPhrase}
            onChange={(e) => setDelPhrase(e.target.value)}
            required
          />

          <div className="flex justify-end gap-2">
            <Button variant="secondary" size="sm" onClick={() => setDeleteOpen(false)}>
              Cancel
            </Button>
            <Button type="submit" variant="danger" size="sm" isLoading={deleting}>
              Permanently Delete Account
            </Button>
          </div>
        </form>
      </Modal>
    </section>
  );
}
