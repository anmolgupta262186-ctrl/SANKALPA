import { useState, type FormEvent } from 'react';
import { Link, useLocation, useNavigate } from 'react-router';
import { useAuth } from '../../app/providers/AuthProvider';
import { Button } from '../../components/ui/Button';
import { Card } from '../../components/ui/Card';
import { ErrorBanner } from '../../components/ui/ErrorBanner';
import { Input } from '../../components/ui/Input';
import { extractErrorMessage } from '../../lib/errors';

export function LoginPage() {
  const { login } = useAuth();
  const navigate = useNavigate();
  const location = useLocation();
  const notice = (location.state as { notice?: string } | null)?.notice ?? null;

  const [email, setEmail] = useState('');
  const [password, setPassword] = useState('');
  const [formError, setFormError] = useState<{ message: string; requestId: string | null } | null>(
    null,
  );
  const [submitting, setSubmitting] = useState(false);

  const handleSubmit = async (event: FormEvent<HTMLFormElement>) => {
    event.preventDefault();
    setFormError(null);

    if (!email.trim() || !password) {
      setFormError({ message: 'Please enter both email and password.', requestId: null });
      return;
    }

    setSubmitting(true);
    try {
      await login({ email: email.trim(), password });
      navigate('/', { replace: true });
    } catch (err) {
      setFormError(extractErrorMessage(err));
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <div className="bg-canvas flex min-h-screen items-center justify-center p-4 sm:p-6">
      <div className="w-full max-w-sm">
        <div className="mb-6 text-center">
          <div className="bg-accent-soft border-accent/30 text-accent-hover mx-auto mb-3 flex h-12 w-12 items-center justify-center rounded-[var(--radius-md)] border text-lg font-semibold">
            स
          </div>
          <h1 className="text-text-primary text-[22px] font-semibold tracking-tight">SANKALPA</h1>
          <p className="text-text-secondary mt-1 text-sm">Sign in to your local workspace</p>
        </div>

        <Card className="p-6">
          <form onSubmit={(e) => void handleSubmit(e)} className="flex flex-col gap-4" noValidate>
            {notice && (
              <div
                role="status"
                className="bg-success/10 border-success/30 text-success rounded-[var(--radius-sm)] border px-3 py-2 text-xs"
              >
                {notice}
              </div>
            )}
            {formError && (
              <ErrorBanner
                title="Sign in failed"
                message={formError.message}
                requestId={formError.requestId}
              />
            )}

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

            <Input
              label="Password"
              name="password"
              type="password"
              autoComplete="current-password"
              value={password}
              onChange={(e) => setPassword(e.target.value)}
              required
            />

            <div className="-mt-2 flex justify-end">
              <Link
                to="/forgot-password"
                className="text-text-muted hover:text-accent-hover text-xs transition-colors"
              >
                Forgot password?
              </Link>
            </div>

            <Button
              type="submit"
              variant="primary"
              size="lg"
              isLoading={submitting}
              className="mt-1"
            >
              Sign in
            </Button>
          </form>
        </Card>
      </div>
    </div>
  );
}
