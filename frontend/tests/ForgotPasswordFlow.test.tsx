import { render, screen, waitFor } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { MemoryRouter, Route, Routes } from 'react-router';
import { ForgotPasswordPage } from '../src/features/auth/ForgotPasswordPage';
import { ResetPasswordPage } from '../src/features/auth/ResetPasswordPage';
import { apiClient } from '../src/lib/apiClient';

afterEach(() => {
  vi.restoreAllMocks();
});

describe('ForgotPasswordFlow', () => {
  it('shows offline CLI notice when email recovery is disabled', async () => {
    vi.spyOn(apiClient, 'getRecoveryStatus').mockResolvedValue({ email_recovery_enabled: false });
    render(
      <MemoryRouter initialEntries={['/forgot-password']}>
        <ForgotPasswordPage />
      </MemoryRouter>,
    );
    expect(await screen.findByText(/Optional email recovery is disabled/i)).toBeInTheDocument();
    expect(screen.getByText(/python -m app\.cli\.recover_account/i)).toBeInTheDocument();
  });

  it('submits reset request and displays uniform confirmation when enabled', async () => {
    const user = userEvent.setup();
    vi.spyOn(apiClient, 'getRecoveryStatus').mockResolvedValue({ email_recovery_enabled: true });
    vi.spyOn(apiClient, 'requestPasswordReset').mockResolvedValue({
      message: 'If an active account matches that email, a password reset link has been sent.',
    });

    render(
      <MemoryRouter initialEntries={['/forgot-password']}>
        <ForgotPasswordPage />
      </MemoryRouter>,
    );
    const emailInput = await screen.findByLabelText('Account email');
    await user.type(emailInput, 'owner@example.com');
    await user.click(screen.getByRole('button', { name: 'Send reset link' }));
    expect(await screen.findByRole('status')).toHaveTextContent(/If an active account matches/i);
  });

  it('strips ?token= from URL on mount and submits new password', async () => {
    const user = userEvent.setup();
    window.history.replaceState({}, '', '/reset-password?token=secret_reset_tok_123456');
    const confirmSpy = vi
      .spyOn(apiClient, 'confirmPasswordReset')
      .mockResolvedValue({ message: 'Password updated' });

    render(
      <MemoryRouter initialEntries={['/reset-password']}>
        <Routes>
          <Route path="/reset-password" element={<ResetPasswordPage />} />
          <Route path="/login" element={<div>Login View</div>} />
        </Routes>
      </MemoryRouter>,
    );

    await waitFor(() => {
      expect(window.location.search).toBe('');
    });
    await user.type(screen.getByLabelText('New password'), 'new-strong-password-123');
    await user.type(screen.getByLabelText('Confirm password'), 'new-strong-password-123');
    await user.click(screen.getByRole('button', { name: 'Update password' }));

    await waitFor(() => {
      expect(confirmSpy).toHaveBeenCalledWith('secret_reset_tok_123456', 'new-strong-password-123');
    });
    expect(await screen.findByText('Login View')).toBeInTheDocument();
  });
});
