import { render, screen, waitFor } from '@testing-library/react';
import { MemoryRouter } from 'react-router';
import { AppRouter } from '../src/app/router';
import { AuthProvider } from '../src/app/providers/AuthProvider';
import { apiClient } from '../src/lib/apiClient';

afterEach(() => {
  vi.restoreAllMocks();
});

describe('WorkspacesAndNav', () => {
  it('redirects legacy M1 domain routes to /trackers?tab=templates', async () => {
    vi.spyOn(apiClient, 'getSetupStatus').mockResolvedValue({ initialized: true });
    vi.spyOn(apiClient, 'refresh').mockResolvedValue({
      access_token: 'tok',
      token_type: 'bearer',
      expires_in: 900,
      user: {
        id: 'u1',
        email: 'owner@example.com',
        display_name: 'Owner',
        role: 'user',
        is_active: true,
        last_login_at_utc: null,
        created_at_utc: '2026-12-21T00:00:00Z',
      },
    });
    vi.spyOn(apiClient, 'listWorkspaces').mockResolvedValue([]);
    vi.spyOn(apiClient, 'listTrackers').mockResolvedValue([]);
    vi.spyOn(apiClient, 'listTemplates').mockResolvedValue([]);
    vi.spyOn(apiClient, 'getSettings').mockRejectedValue(new Error('offline'));

    render(
      <MemoryRouter initialEntries={['/study']}>
        <AuthProvider>
          <AppRouter />
        </AuthProvider>
      </MemoryRouter>,
    );

    await waitFor(() => {
      expect(
        screen.getAllByRole('heading', { name: 'Tracker Studio' }).length,
      ).toBeGreaterThanOrEqual(1);
    });
    const templatesTab = await screen.findByRole('tab', { name: 'Templates' });
    expect(templatesTab).toHaveAttribute('aria-selected', 'true');
  });
});
