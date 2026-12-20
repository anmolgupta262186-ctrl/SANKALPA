import { render, screen, waitFor } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { App } from '../src/app/App';
import { apiClient, type AuthTokenResponse, type UserPublic } from '../src/lib/apiClient';
import { ApiError } from '../src/lib/errors';

const MOCK_USER: UserPublic = {
  id: '11111111-1111-1111-1111-111111111111',
  email: 'owner@example.com',
  display_name: 'Owner',
  role: 'user',
  is_active: true,
  last_login_at_utc: '2026-12-21T00:00:00Z',
  created_at_utc: '2026-12-21T00:00:00Z',
};

const MOCK_AUTH: AuthTokenResponse = {
  access_token: 'mock-access-token',
  token_type: 'bearer',
  expires_in: 900,
  user: MOCK_USER,
};

afterEach(() => {
  vi.restoreAllMocks();
  window.history.pushState({}, '', '/');
});

describe('AuthFlow', () => {
  it('routes to SetupWizard when uninitialized, validates password, and completes setup', async () => {
    const user = userEvent.setup();
    vi.spyOn(apiClient, 'getSetupStatus').mockResolvedValue({ initialized: false });
    const setupSpy = vi.spyOn(apiClient, 'runSetup').mockResolvedValue(MOCK_AUTH);

    render(<App />);
    expect(await screen.findByText('Welcome to SANKALPA')).toBeInTheDocument();

    await user.type(screen.getByLabelText('Display name'), 'Owner');
    await user.type(screen.getByLabelText('Email'), 'owner@example.com');
    await user.type(screen.getByLabelText('Password'), 'short');
    await user.type(screen.getByLabelText('Confirm password'), 'short');
    await user.click(screen.getByRole('button', { name: 'Initialize workspace' }));

    expect(screen.getByText('Password must be at least 10 characters long.')).toBeInTheDocument();
    expect(setupSpy).not.toHaveBeenCalled();

    await user.clear(screen.getByLabelText('Password'));
    await user.clear(screen.getByLabelText('Confirm password'));
    await user.type(screen.getByLabelText('Password'), 'StrongPassword!1234');
    await user.type(screen.getByLabelText('Confirm password'), 'StrongPassword!1234');
    await user.click(screen.getByRole('button', { name: 'Initialize workspace' }));

    await waitFor(() => {
      expect(setupSpy).toHaveBeenCalledTimes(1);
    });
    expect(await screen.findByText(/SAMPLE DATA — M1 FOUNDATION PREVIEW/i)).toBeInTheDocument();
  });

  it('routes to LoginPage when initialized without session and displays API error request_id', async () => {
    const user = userEvent.setup();
    vi.spyOn(apiClient, 'getSetupStatus').mockResolvedValue({ initialized: true });
    vi.spyOn(apiClient, 'refresh').mockResolvedValue(null);
    vi.spyOn(apiClient, 'login').mockRejectedValue(
      new ApiError({
        status: 401,
        code: 'INVALID_CREDENTIALS',
        message: 'Invalid email or password.',
        requestId: 'req_test_auth_401',
      }),
    );

    render(<App />);
    expect(await screen.findByText('Sign in to your local workspace')).toBeInTheDocument();

    await user.type(screen.getByLabelText('Email'), 'owner@example.com');
    await user.type(screen.getByLabelText('Password'), 'wrong-pass');
    await user.click(screen.getByRole('button', { name: 'Sign in' }));

    expect(await screen.findByText('Invalid email or password.')).toBeInTheDocument();
    expect(screen.getByText('Request ID: req_test_auth_401')).toBeInTheDocument();
  });
});
