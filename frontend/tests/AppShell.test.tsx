import { render, screen, within } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { MemoryRouter, Route, Routes } from 'react-router';
import { AppShell } from '../src/app/layout/AppShell';
import { APP_ROUTES } from '../src/app/routes';

function renderShell(initialPath = '/') {
  return render(
    <MemoryRouter initialEntries={[initialPath]}>
      <Routes>
        <Route element={<AppShell userDisplayName="Demo User" />}>
          {APP_ROUTES.map((route) => (
            <Route key={route.path} path={route.path} element={<div>View: {route.label}</div>} />
          ))}
        </Route>
      </Routes>
    </MemoryRouter>,
  );
}

describe('AppShell', () => {
  it('renders all 11 approved routes grouped inside the desktop sidebar', () => {
    renderShell('/');
    const sidebar = screen.getByRole('complementary', { name: 'Primary navigation' });
    expect(within(sidebar).getByText('Core')).toBeInTheDocument();
    expect(within(sidebar).getByText('Trackers')).toBeInTheDocument();
    expect(within(sidebar).getByText('System')).toBeInTheDocument();

    for (const route of APP_ROUTES) {
      expect(within(sidebar).getByRole('link', { name: route.label })).toHaveAttribute(
        'href',
        route.path,
      );
    }
  });

  it('toggles collapsed sidebar rail via button and [ shortcut', async () => {
    const user = userEvent.setup();
    renderShell('/');
    const sidebar = screen.getByRole('complementary', { name: 'Primary navigation' });
    expect(sidebar.className).toContain('w-[240px]');

    await user.click(screen.getByRole('button', { name: 'Collapse sidebar' }));
    expect(sidebar.className).toContain('w-[64px]');

    await user.keyboard('[[');
    expect(sidebar.className).toContain('w-[240px]');
  });

  it('opens CommandPalette via Ctrl+K, navigates routes, and never indexes Private Vault', async () => {
    const user = userEvent.setup();
    renderShell('/');

    await user.keyboard('{Control>}k{/Control}');
    const dialog = screen.getByRole('dialog', { name: 'Quick Navigation' });
    expect(dialog).toBeInTheDocument();

    const searchInput = within(dialog).getByRole('textbox', { name: 'Search routes' });
    await user.type(searchInput, 'Private Vault');
    expect(within(dialog).getByText('No matching routes.')).toBeInTheDocument();

    await user.clear(searchInput);
    await user.type(searchInput, 'Finance');
    await user.keyboard('{Enter}');

    expect(screen.queryByRole('dialog', { name: 'Quick Navigation' })).not.toBeInTheDocument();
    expect(screen.getByText('View: Finance')).toBeInTheDocument();
  });
});
