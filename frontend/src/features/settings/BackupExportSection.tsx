import { useCallback, useEffect, useState } from 'react';
import {
  CheckCircle2,
  Copy,
  DatabaseBackup,
  Download,
  ShieldAlert,
  Terminal,
  Trash2,
} from 'lucide-react';
import { useAuth } from '../../app/providers/AuthProvider';
import { Badge } from '../../components/ui/Badge';
import { Button } from '../../components/ui/Button';
import { Card } from '../../components/ui/Card';
import { ErrorBanner } from '../../components/ui/ErrorBanner';
import { Modal } from '../../components/ui/Modal';
import { apiClient, type BackupListResponse, type ExportFormat } from '../../lib/apiClient';
import { extractErrorMessage } from '../../lib/errors';
import { formatUtcTimestamp } from '../../lib/format';

function formatBytes(bytes: number): string {
  if (bytes < 1024) return `${bytes} B`;
  if (bytes < 1024 * 1024) return `${(bytes / 1024).toFixed(1)} KB`;
  return `${(bytes / (1024 * 1024)).toFixed(2)} MB`;
}

function triggerBrowserDownload(blob: Blob, filename: string): void {
  const url = URL.createObjectURL(blob);
  const link = document.createElement('a');
  link.href = url;
  link.download = filename;
  document.body.appendChild(link);
  link.click();
  document.body.removeChild(link);
  URL.revokeObjectURL(url);
}

export function BackupExportSection() {
  const { connectionStatus } = useAuth();
  const isOffline = connectionStatus === 'offline';

  const [backupState, setBackupState] = useState<BackupListResponse | null>(null);
  const [loading, setLoading] = useState(true);
  const [creating, setCreating] = useState(false);
  const [busyFile, setBusyFile] = useState<string | null>(null);
  const [notice, setNotice] = useState<string | null>(null);
  const [error, setError] = useState<{ message: string; requestId: string | null } | null>(null);

  const [deleteTarget, setDeleteTarget] = useState<string | null>(null);
  const [copiedCmd, setCopiedCmd] = useState(false);
  const [copyFailed, setCopyFailed] = useState(false);

  const [includePrivate, setIncludePrivate] = useState(false);
  const [exportingFormat, setExportingFormat] = useState<ExportFormat | null>(null);
  const [pendingPrivateFormat, setPendingPrivateFormat] = useState<ExportFormat | null>(null);

  const loadBackups = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      const data = await apiClient.listBackups();
      setBackupState(data);
    } catch (err) {
      setError(extractErrorMessage(err));
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    let active = true;
    const init = async () => {
      try {
        const data = await apiClient.listBackups();
        if (active) setBackupState(data);
      } catch (err) {
        if (active) setError(extractErrorMessage(err));
      } finally {
        if (active) setLoading(false);
      }
    };
    void init();
    return () => {
      active = false;
    };
  }, []);

  const handleCreateBackup = async () => {
    setCreating(true);
    setError(null);
    setNotice(null);
    try {
      const res = await apiClient.createBackup(true);
      setNotice(
        `Backup created: ${res.backup.filename}` +
          (res.pruned_count > 0 ? ` (${res.pruned_count} older snapshot(s) pruned).` : '.'),
      );
      await loadBackups();
    } catch (err) {
      setError(extractErrorMessage(err));
    } finally {
      setCreating(false);
    }
  };

  const handleVerify = async (filename: string) => {
    setBusyFile(filename);
    setError(null);
    setNotice(null);
    try {
      const res = await apiClient.verifyBackup(filename);
      if (res.exists && res.sha256_match && res.quick_check_ok && res.foreign_key_check_ok) {
        setNotice(`Verified ${filename}: SHA-256 and SQLite integrity checks passed.`);
      } else {
        setError({
          message: res.error ?? `Verification reported issues for ${filename}.`,
          requestId: null,
        });
      }
      await loadBackups();
    } catch (err) {
      setError(extractErrorMessage(err));
    } finally {
      setBusyFile(null);
    }
  };

  const handleDeleteConfirm = async () => {
    if (!deleteTarget) return;
    const target = deleteTarget;
    setBusyFile(target);
    setDeleteTarget(null);
    setError(null);
    setNotice(null);
    try {
      await apiClient.deleteBackup(target);
      setNotice(`Deleted backup ${target}.`);
      await loadBackups();
    } catch (err) {
      setError(extractErrorMessage(err));
    } finally {
      setBusyFile(null);
    }
  };

  const executeExport = async (format: ExportFormat, confirmPrivate: boolean) => {
    setExportingFormat(format);
    setError(null);
    setNotice(null);
    try {
      const { blob, filename } = await apiClient.downloadExport(
        format,
        includePrivate,
        confirmPrivate,
      );
      triggerBrowserDownload(blob, filename);
      setNotice(`Downloaded ${filename}.`);
    } catch (err) {
      setError(extractErrorMessage(err));
    } finally {
      setExportingFormat(null);
    }
  };

  const handleExportClick = (format: ExportFormat) => {
    if (includePrivate) {
      setPendingPrivateFormat(format);
      return;
    }
    void executeExport(format, false);
  };

  const latestBackupName = backupState?.backups[0]?.filename ?? '<backup-filename.db>';
  const restoreCmd = `systemctl --user stop sankalpa.service && cd backend && uv run python -m app.cli.restore --backup ${latestBackupName} --confirm`;

  const handleCopyRestoreCmd = async () => {
    try {
      await navigator.clipboard.writeText(restoreCmd);
      setCopiedCmd(true);
      setCopyFailed(false);
      window.setTimeout(() => setCopiedCmd(false), 2000);
    } catch {
      setCopyFailed(true);
      window.setTimeout(() => setCopyFailed(false), 3000);
    }
  };

  return (
    <section aria-labelledby="backups-export-heading" className="flex flex-col gap-4">
      <h2 id="backups-export-heading" className="text-text-primary text-base font-semibold">
        Backups & Data Export
      </h2>

      {error && (
        <ErrorBanner
          title="Backup / Export notice"
          message={error.message}
          requestId={error.requestId}
        />
      )}
      {backupState?.warning && (
        <ErrorBanner title="Backup manifest warning" message={backupState.warning} />
      )}
      {notice && (
        <div
          role="status"
          className="bg-success/10 border-success/30 text-success flex items-center gap-2 rounded-[var(--radius-md)] border px-3 py-2 text-xs font-medium"
        >
          <CheckCircle2 className="h-4 w-4 shrink-0" aria-hidden="true" />
          <span>{notice}</span>
        </div>
      )}

      {/* Backups card */}
      <Card className="flex flex-col gap-4">
        <div className="flex flex-wrap items-center justify-between gap-3">
          <div className="flex items-center gap-2">
            <DatabaseBackup className="text-accent-hover h-4 w-4" aria-hidden="true" />
            <div>
              <h3 className="text-text-primary text-sm font-semibold">Online SQLite Backups</h3>
              <p className="text-text-muted text-xs">
                Retention:{' '}
                <span className="metric-value text-text-secondary">
                  {backupState
                    ? `${backupState.retention.daily} daily · ${backupState.retention.monthly} monthly`
                    : '—'}
                </span>
                {backupState && (
                  <>
                    {' '}
                    · Total{' '}
                    <span className="metric-value text-text-secondary">
                      {formatBytes(backupState.total_size_bytes)}
                    </span>
                  </>
                )}
              </p>
            </div>
          </div>
          <Button
            variant="primary"
            size="sm"
            onClick={() => void handleCreateBackup()}
            isLoading={creating}
            disabled={isOffline}
            title={isOffline ? 'Reconnect to the local server to create backups.' : undefined}
          >
            Create Backup
          </Button>
        </div>

        {loading ? (
          <p className="text-text-muted text-xs">Loading backups…</p>
        ) : !backupState || backupState.backups.length === 0 ? (
          <p className="text-text-secondary text-xs">
            No backups recorded yet. Create an online WAL-safe snapshot above.
          </p>
        ) : (
          <div className="overflow-x-auto">
            <table className="w-full min-w-[600px] border-collapse text-left text-xs">
              <thead>
                <tr className="border-border-subtle text-text-muted border-b">
                  <th className="py-2 pr-3 font-medium">Snapshot</th>
                  <th className="py-2 pr-3 font-medium">Created</th>
                  <th className="py-2 pr-3 font-medium">Size</th>
                  <th className="py-2 pr-3 font-medium">SHA-256</th>
                  <th className="py-2 pr-3 font-medium">Trigger</th>
                  <th className="py-2 pr-3 font-medium">Health</th>
                  <th className="py-2 text-right font-medium">Actions</th>
                </tr>
              </thead>
              <tbody className="divide-border-subtle divide-y">
                {backupState.backups.map((rec) => {
                  const filePresent = rec.file_exists !== false;
                  const healthy =
                    filePresent && rec.sha256_ok && rec.quick_check_ok && rec.foreign_key_check_ok;
                  const healthLabel = healthy
                    ? 'OK'
                    : !filePresent
                      ? 'Missing'
                      : !rec.sha256_ok
                        ? 'Hash Mismatch'
                        : 'Issue';
                  const rowBusy = busyFile === rec.filename;
                  return (
                    <tr key={rec.filename} className="text-text-secondary">
                      <td className="metric-value text-text-primary py-2.5 pr-3">{rec.filename}</td>
                      <td className="py-2.5 pr-3 whitespace-nowrap">
                        {formatUtcTimestamp(rec.created_at_utc)}
                      </td>
                      <td className="metric-value py-2.5 pr-3 whitespace-nowrap">
                        {formatBytes(rec.size_bytes)}
                      </td>
                      <td className="metric-value text-text-muted py-2.5 pr-3">
                        {rec.sha256.slice(0, 10)}…
                      </td>
                      <td className="py-2.5 pr-3">
                        <Badge tone="neutral">{rec.trigger}</Badge>
                      </td>
                      <td className="py-2.5 pr-3">
                        <Badge tone={healthy ? 'elite' : 'drift'}>{healthLabel}</Badge>
                      </td>
                      <td className="py-2.5 text-right whitespace-nowrap">
                        <div className="inline-flex items-center gap-1.5">
                          <Button
                            variant="secondary"
                            size="sm"
                            onClick={() => void handleVerify(rec.filename)}
                            isLoading={rowBusy}
                            disabled={isOffline}
                          >
                            Verify
                          </Button>
                          <Button
                            variant="ghost"
                            size="sm"
                            aria-label={`Delete ${rec.filename}`}
                            onClick={() => setDeleteTarget(rec.filename)}
                            disabled={isOffline || rowBusy}
                          >
                            <Trash2 className="text-danger h-3.5 w-3.5" aria-hidden="true" />
                          </Button>
                        </div>
                      </td>
                    </tr>
                  );
                })}
              </tbody>
            </table>
          </div>
        )}

        {/* CLI-only restore box */}
        <div className="bg-surface border-border-default flex flex-col gap-2 rounded-[var(--radius-md)] border p-3">
          <div className="flex items-center justify-between gap-2">
            <div className="flex items-center gap-2 text-xs font-medium text-text-primary">
              <Terminal className="text-text-muted h-3.5 w-3.5" aria-hidden="true" />
              CLI-Only Restore
            </div>
            <Button variant="ghost" size="sm" onClick={() => void handleCopyRestoreCmd()}>
              <Copy className="h-3.5 w-3.5" aria-hidden="true" />
              {copiedCmd ? 'Copied' : 'Copy'}
            </Button>
          </div>
          <p className="text-text-secondary text-xs leading-relaxed">
            Database restore is intentionally CLI-only while the backend is stopped (use{' '}
            <code className="font-mono">systemctl --user stop sankalpa.service</code> or{' '}
            <code className="font-mono">scripts/sankalpa-desktop.sh --stop</code>) to prevent live
            WAL-mode corruption. Restoring automatically saves a{' '}
            <code className="font-mono">pre_restore_*.db</code> safety copy first.
          </p>
          {copyFailed && (
            <p className="text-warning text-[11px]">
              Clipboard access unavailable — select and copy the command manually.
            </p>
          )}
          <pre className="bg-canvas border-border-subtle text-text-primary overflow-x-auto rounded-[var(--radius-sm)] border px-2.5 py-2 font-mono text-[11px]">
            {restoreCmd}
          </pre>
        </div>
      </Card>

      {/* Data Export card */}
      <Card className="flex flex-col gap-4">
        <div className="flex flex-wrap items-center justify-between gap-3">
          <div className="flex items-center gap-2">
            <Download className="text-accent-hover h-4 w-4" aria-hidden="true" />
            <div>
              <h3 className="text-text-primary text-sm font-semibold">Portable Data Export</h3>
              <p className="text-text-muted text-xs">
                Exact decimal strings (never float). Credentials, sessions, and reset tokens are
                always excluded. CSV cells neutralize formula injection.
              </p>
            </div>
          </div>
        </div>

        <label className="flex cursor-pointer items-start gap-2.5 text-xs text-text-secondary">
          <input
            type="checkbox"
            checked={includePrivate}
            onChange={(e) => setIncludePrivate(e.target.checked)}
            className="mt-0.5 h-4 w-4 rounded border-border-default bg-surface-elevated accent-accent"
          />
          <span>
            Include ordinary private trackers (ARD-11) — unchecked by default. Requires explicit
            confirmation before downloading.
          </span>
        </label>

        <div className="flex flex-wrap items-center gap-2">
          <Button
            variant="secondary"
            size="sm"
            onClick={() => handleExportClick('json')}
            isLoading={exportingFormat === 'json'}
            disabled={isOffline}
            title={isOffline ? 'Reconnect to the local server to export data.' : undefined}
          >
            <Download className="h-3.5 w-3.5" aria-hidden="true" />
            Download JSON
          </Button>
          <Button
            variant="secondary"
            size="sm"
            onClick={() => handleExportClick('csv')}
            isLoading={exportingFormat === 'csv'}
            disabled={isOffline}
            title={isOffline ? 'Reconnect to the local server to export data.' : undefined}
          >
            <Download className="h-3.5 w-3.5" aria-hidden="true" />
            Download CSV (ZIP)
          </Button>
        </div>
      </Card>

      {/* Delete backup confirmation modal */}
      <Modal
        isOpen={deleteTarget !== null}
        onClose={() => setDeleteTarget(null)}
        title="Delete backup snapshot?"
        maxWidthClass="max-w-md"
      >
        <div className="flex flex-col gap-4">
          <p className="text-text-secondary text-xs leading-relaxed">
            This permanently deletes{' '}
            <code className="font-mono text-text-primary">{deleteTarget}</code> from disk and
            removes it from <code className="font-mono">manifest.json</code>.
          </p>
          <div className="flex justify-end gap-2">
            <Button variant="secondary" size="sm" onClick={() => setDeleteTarget(null)}>
              Cancel
            </Button>
            <Button variant="danger" size="sm" onClick={() => void handleDeleteConfirm()}>
              Delete Backup
            </Button>
          </div>
        </div>
      </Modal>

      {/* Private export confirmation modal */}
      <Modal
        isOpen={pendingPrivateFormat !== null}
        onClose={() => setPendingPrivateFormat(null)}
        title="Confirm private tracker export"
        maxWidthClass="max-w-md"
      >
        <div className="flex flex-col gap-4">
          <div className="bg-warning/10 border-warning/30 text-warning flex items-start gap-2 rounded-[var(--radius-sm)] border p-3 text-xs">
            <ShieldAlert className="mt-0.5 h-4 w-4 shrink-0" aria-hidden="true" />
            <span>
              This export will include ordinary private trackers (ARD-11) and their entries in
              plaintext inside the downloaded {pendingPrivateFormat?.toUpperCase()} file. Store it
              securely.
            </span>
          </div>
          <div className="flex justify-end gap-2">
            <Button variant="secondary" size="sm" onClick={() => setPendingPrivateFormat(null)}>
              Cancel
            </Button>
            <Button
              variant="primary"
              size="sm"
              onClick={() => {
                const fmt = pendingPrivateFormat;
                setPendingPrivateFormat(null);
                if (fmt) void executeExport(fmt, true);
              }}
            >
              Confirm & Download
            </Button>
          </div>
        </div>
      </Modal>
    </section>
  );
}
