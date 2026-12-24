import { useState } from 'react';
import { render, screen, within } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { MemoryRouter, Route, Routes } from 'react-router';
import { AppShell } from '../src/app/layout/AppShell';
import { APP_ROUTES } from '../src/app/routes';
import { Modal } from '../src/components/ui/Modal';
import { apiClient } from '../src/lib/apiClient';

function renderShell(initialPath = '/') {
  return render(
    <MemoryRouter initialEntries={[initialPath]}>
      <Routes>
        <Route element={<AppShell userDisplayName="Demo User" />}>
          {APP_ROUTES.map((route) => (
            <Route
              key={route.path}
              path={route.path}
              element={
                <div>
                  <span>View: {route.label}</span>
                  <input aria-label="Sample input" />
                </div>
              }
            />
          ))}
        </Route>
      </Routes>
    </MemoryRouter>,
  );
}

beforeEach(() => {
  vi.spyOn(apiClient, 'listWorkspaces').mockResolvedValue([]);
  vi.spyOn(apiClient, 'listTrackers').mockResolvedValue([]);
  vi.spyOn(apiClient, 'getSettings').mockRejectedValue(new Error('not needed'));
});

afterEach(() => {
  vi.restoreAllMocks();
});

describe('M7 accessibility, shortcuts, and polish', () => {
  it('displays v1.0.0 badge in sidebar and Trackers label in mobile bottom nav', () => {
    renderShell('/');
    const sidebar = screen.getByRole('complementary', { name: 'Primary navigation' });
    expect(within(sidebar).getByText('v1.0.0')).toBeInTheDocument();
    expect(within(sidebar).queryByText('M5')).not.toBeInTheDocument();

    const mobileNav = screen.getByRole('navigation', { name: 'Mobile navigation' });
    expect(within(mobileNav).getByRole('link', { name: 'Trackers' })).toHaveAttribute(
      'href',
      '/trackers',
    );
  });

  it('includes a skip-to-main-content link targeting #main-content', () => {
    renderShell('/');
    const skipLink = screen.getByRole('link', { name: 'Skip to main content' });
    expect(skipLink).toHaveAttribute('href', '#main-content');
    expect(document.getElementById('main-content')).toBeInTheDocument();
  });

  it('supports G D/C/T/S/A navigation chords and ignores them while typing', async () => {
    const user = userEvent.setup();
    renderShell('/');

    await user.keyboard('gc');
    expect(screen.getByText('View: Calendar')).toBeInTheDocument();

    await user.keyboard('gt');
    expect(screen.getByText('View: Tracker Studio')).toBeInTheDocument();

    await user.keyboard('gs');
    expect(screen.getByText('View: Scoring')).toBeInTheDocument();

    await user.keyboard('ga');
    expect(screen.getByText('View: Analytics')).toBeInTheDocument();

    await user.keyboard('gd');
    expect(screen.getByText('View: Dashboard')).toBeInTheDocument();

    const input = screen.getByLabelText('Sample input');
    await user.click(input);
    await user.keyboard('gc');
    expect(screen.getByText('View: Dashboard')).toBeInTheDocument();
  });

  it('closes MoreDrawer on Escape', async () => {
    const user = userEvent.setup();
    renderShell('/');

    await user.click(screen.getByRole('button', { name: 'More pages' }));
    expect(screen.getByRole('dialog', { name: 'More navigation routes' })).toBeInTheDocument();

    await user.keyboard('{Escape}');
    expect(
      screen.queryByRole('dialog', { name: 'More navigation routes' }),
    ).not.toBeInTheDocument();
  });

  it('restores focus to trigger button when Modal closes via Escape', async () => {
    const user = userEvent.setup();

    function ModalHarness() {
      const [open, setOpen] = useState(false);
      return (
        <div>
          <button type="button" onClick={() => setOpen(true)}>
            Open Dialog
          </button>
          <Modal isOpen={open} onClose={() => setOpen(false)} title="Test Modal">
            <button type="button">Inside</button>
          </Modal>
        </div>
      );
    }

    render(<ModalHarness />);
    const trigger = screen.getByRole('button', { name: 'Open Dialog' });
    await user.click(trigger);
    expect(screen.getByRole('dialog', { name: 'Test Modal' })).toBeInTheDocument();

    await user.keyboard('{Escape}');
    expect(screen.queryByRole('dialog', { name: 'Test Modal' })).not.toBeInTheDocument();
    expect(trigger).toHaveFocus();
  });
});
