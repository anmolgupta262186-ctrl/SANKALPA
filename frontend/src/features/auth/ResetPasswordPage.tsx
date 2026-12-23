import { useEffect, useState, type FormEvent } from 'react';
import { Link, useNavigate } from 'react-router';
import { ArrowLeft, KeyRound, ShieldAlert } from 'lucide-react';
import { Button } from '../../components/ui/Button';
import { Card } from '../../components/ui/Card';
import { ErrorBanner } from '../../components/ui/ErrorBanner';
import { Input } from '../../components/ui/Input';
import { apiClient } from '../../lib/apiClient';
import { extractErrorMessage } from '../../lib/errors';

export function ResetPasswordPage() {
  const navigate = useNavigate();
  const [token, setToken] = useState<string>(() => {
    if (typeof window === 'undefined') return '';
    return new URLSearchParams(window.location.search).get('token') ?? '';
  });
  const [newPassword, setNewPassword] = useState('');
  const [confirmPassword, setConfirmPassword] = useState('');
  const [submitting, setSubmitting] = useState(false);
  const [error, setError] = useState<{ message: string; requestId: string | null } | null>(null);

  useEffect(() => {
    if (window.location.search.includes('token=')) {
      window.history.replaceState({}, '', '/reset-password');
    }
  }, []);

  const handleSubmit = async (event: FormEvent<HTMLFormElement>) => {
    event.preventDefault();
    setError(null);
    if (!token.trim()) {
      setError({ message: 'Reset token is missing or invalid.', requestId: null });
      return;
    }
    if (newPassword.length < 10) {
      setError({ message: 'New password must be at least 10 characters.', requestId: null });
      return;
    }
    if (newPassword !== confirmPassword) {
      setError({ message: 'Passwords do not match.', requestId: null });
      return;
    }
    setSubmitting(true);
    try {
      await apiClient.confirmPasswordReset(token.trim(), newPassword);
      navigate('/login', {
        replace: true,
        state: {
          notice: 'Password updated. All prior sessions have been signed out — please sign in.',
        },
      });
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
            <KeyRound className="h-5 w-5" aria-hidden="true" />
          </div>
          <h1 className="text-text-primary text-[22px] font-semibold tracking-tight">
            Choose new password
          </h1>
          <p className="text-text-secondary mt-1 text-sm">
            Signs out all active sessions once saved
          </p>
        </div>

        <Card className="p-6">
          <form onSubmit={(e) => void handleSubmit(e)} className="flex flex-col gap-4" noValidate>
            {error && (
              <ErrorBanner
                title="Reset failed"
                message={error.message}
                requestId={error.requestId}
              />
            )}

            <div className="bg-score-steady/10 border-score-steady/30 flex items-start gap-2 rounded-[var(--radius-sm)] border p-2.5 text-[11px] leading-relaxed">
              <ShieldAlert className="text-score-steady mt-0.5 h-3.5 w-3.5 shrink-0" />
              <p className="text-text-secondary">
                Resetting your login password does{' '}
                <strong className="text-text-primary">not</strong> reset or unlock any separate
                Private Vault passcode (ARD-07).
              </p>
            </div>

            {!token && (
              <Input
                label="Reset token"
                name="token"
                type="text"
                value={token}
                onChange={(e) => setToken(e.target.value)}
                required
              />
            )}

            <Input
              label="New password"
              name="new_password"
              type="password"
              autoComplete="new-password"
              value={newPassword}
              onChange={(e) => setNewPassword(e.target.value)}
              hint="Minimum 10 characters"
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

            <Button type="submit" variant="primary" size="lg" isLoading={submitting}>
              Update password
            </Button>

            <Link
              to="/login"
              className="text-text-muted hover:text-text-primary inline-flex items-center justify-center gap-1.5 text-xs transition-colors"
            >
              <ArrowLeft className="h-3.5 w-3.5" aria-hidden="true" />
              Back to sign in
            </Link>
          </form>
        </Card>
      </div>
    </div>
  );
}
