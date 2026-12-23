import { useEffect, useState, type FormEvent } from 'react';
import { Link } from 'react-router';
import { ArrowLeft, Mail, Terminal } from 'lucide-react';
import { Button } from '../../components/ui/Button';
import { Card } from '../../components/ui/Card';
import { ErrorBanner } from '../../components/ui/ErrorBanner';
import { Input } from '../../components/ui/Input';
import { apiClient } from '../../lib/apiClient';
import { extractErrorMessage } from '../../lib/errors';

export function ForgotPasswordPage() {
  const [email, setEmail] = useState('');
  const [emailEnabled, setEmailEnabled] = useState<boolean | null>(null);
  const [submitting, setSubmitting] = useState(false);
  const [confirmation, setConfirmation] = useState<string | null>(null);
  const [error, setError] = useState<{ message: string; requestId: string | null } | null>(null);

  useEffect(() => {
    let active = true;
    apiClient
      .getRecoveryStatus()
      .then((res) => {
        if (active) setEmailEnabled(res.email_recovery_enabled);
      })
      .catch(() => {
        if (active) setEmailEnabled(false);
      });
    return () => {
      active = false;
    };
  }, []);

  const handleSubmit = async (event: FormEvent<HTMLFormElement>) => {
    event.preventDefault();
    setError(null);
    setConfirmation(null);
    if (!email.trim()) {
      setError({ message: 'Please enter your email address.', requestId: null });
      return;
    }
    setSubmitting(true);
    try {
      const res = await apiClient.requestPasswordReset(email.trim());
      setConfirmation(res.message);
    } catch (err) {
      setError(extractErrorMessage(err));
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <div className="bg-canvas flex min-h-screen items-center justify-center p-4 sm:p-6">
      <div className="w-full max-w-sm space-y-4">
        <div className="text-center">
          <div className="bg-accent-soft border-accent/30 text-accent-hover mx-auto mb-3 flex h-12 w-12 items-center justify-center rounded-[var(--radius-md)] border">
            <Mail className="h-5 w-5" aria-hidden="true" />
          </div>
          <h1 className="text-text-primary text-[22px] font-semibold tracking-tight">
            Reset password
          </h1>
          <p className="text-text-secondary mt-1 text-sm">Recover access to your local account</p>
        </div>

        <Card className="p-6">
          {emailEnabled === false ? (
            <div className="space-y-4">
              <div className="bg-surface-elevated border-border-default flex items-start gap-2.5 rounded-[var(--radius-sm)] border p-3 text-xs leading-relaxed">
                <Terminal className="text-accent-hover mt-0.5 h-4 w-4 shrink-0" />
                <div className="space-y-1.5">
                  <p className="text-text-primary font-medium">
                    Optional email recovery is disabled
                  </p>
                  <p className="text-text-secondary">
                    SANKALPA works fully offline without an email provider. Local owners can reset
                    their password anytime using the CLI:
                  </p>
                  <code className="bg-canvas border-border-subtle text-text-primary block overflow-x-auto rounded border px-2 py-1.5 font-mono text-[11px]">
                    python -m app.cli.recover_account --email &lt;email&gt;
                  </code>
                </div>
              </div>
              <Link
                to="/login"
                className="text-accent-hover hover:text-text-primary inline-flex items-center gap-1.5 text-xs font-medium"
              >
                <ArrowLeft className="h-3.5 w-3.5" aria-hidden="true" />
                Back to sign in
              </Link>
            </div>
          ) : (
            <form onSubmit={(e) => void handleSubmit(e)} className="flex flex-col gap-4" noValidate>
              {error && (
                <ErrorBanner
                  title="Request failed"
                  message={error.message}
                  requestId={error.requestId}
                />
              )}
              {confirmation ? (
                <div
                  role="status"
                  className="bg-success/10 border-success/30 text-text-primary rounded-[var(--radius-sm)] border p-3 text-xs leading-relaxed"
                >
                  {confirmation}
                  <p className="text-text-muted mt-2">
                    If no email arrives, local owners can also run{' '}
                    <span className="font-mono">python -m app.cli.recover_account</span>.
                  </p>
                </div>
              ) : (
                <>
                  <Input
                    label="Account email"
                    name="email"
                    type="email"
                    autoComplete="email"
                    placeholder="you@example.com"
                    value={email}
                    onChange={(e) => setEmail(e.target.value)}
                    required
                  />
                  <Button
                    type="submit"
                    variant="primary"
                    size="lg"
                    isLoading={submitting}
                    disabled={emailEnabled === null}
                  >
                    Send reset link
                  </Button>
                </>
              )}
              <Link
                to="/login"
                className="text-text-muted hover:text-text-primary inline-flex items-center justify-center gap-1.5 text-xs transition-colors"
              >
                <ArrowLeft className="h-3.5 w-3.5" aria-hidden="true" />
                Back to sign in
              </Link>
            </form>
          )}
        </Card>
      </div>
    </div>
  );
}
