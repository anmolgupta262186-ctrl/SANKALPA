import { render, screen, waitFor } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { MemoryRouter } from 'react-router';
import { TemplateGallery } from '../src/features/templates/TemplateGallery';
import { apiClient } from '../src/lib/apiClient';
import type { TemplateRead, TrackerRead } from '../src/lib/platformTypes';

const MOCK_TEMPLATE: TemplateRead = {
  id: 'tpl-1',
  user_id: null,
  template_key: 'starter.nutrition',
  scope: 'system_starter',
  name: 'Nutrition & Hydration',
  description: 'Manual meal and water tracking',
  icon: 'utensils',
  suggested_workspace_name: 'Health',
  definition_json: {},
  is_archived: false,
  created_at_utc: '2026-12-21T00:00:00Z',
  updated_at_utc: '2026-12-21T00:00:00Z',
  version: 1,
};

afterEach(() => {
  vi.restoreAllMocks();
});

describe('TemplateGallery', () => {
  it('lists starter template and installs via modal', async () => {
    const user = userEvent.setup();
    vi.spyOn(apiClient, 'listTemplates').mockResolvedValue([MOCK_TEMPLATE]);
    const instSpy = vi.spyOn(apiClient, 'instantiateTemplate').mockResolvedValue({
      id: 'trk-new',
    } as TrackerRead);

    render(
      <MemoryRouter>
        <TemplateGallery />
      </MemoryRouter>,
    );

    expect(await screen.findByText('Nutrition & Hydration')).toBeInTheDocument();
    await user.click(screen.getByRole('button', { name: 'Install' }));
    await user.click(await screen.findByRole('button', { name: 'Install Tracker' }));

    await waitFor(() => {
      expect(instSpy).toHaveBeenCalledWith(
        'tpl-1',
        expect.objectContaining({ create_suggested_workspace: true }),
      );
    });
  });
});
