import { render, screen } from '@testing-library/react';
import { MemoryRouter } from 'react-router';
import { ScoreRing } from '../src/components/ScoreRing';
import { DashboardPage } from '../src/features/dashboard/DashboardPage';

describe('DashboardPage', () => {
  it('displays clean onboarding choices instead of synthetic 10-category sample data', () => {
    render(
      <MemoryRouter>
        <DashboardPage />
      </MemoryRouter>,
    );

    expect(screen.getByText(/Welcome to your calm command centre/i)).toBeInTheDocument();
    expect(screen.getAllByRole('button', { name: 'Add Tracker' }).length).toBeGreaterThanOrEqual(1);
    expect(
      screen.getAllByRole('button', { name: 'Create Workspace' }).length,
    ).toBeGreaterThanOrEqual(1);
    expect(screen.getByRole('link', { name: 'Browse Templates' })).toHaveAttribute(
      'href',
      '/trackers?tab=templates',
    );
    expect(screen.queryByText(/SAMPLE DATA/i)).not.toBeInTheDocument();
  });

  it('renders In Progress state cleanly when fewer than 5 categories are logged', () => {
    render(<ScoreRing score={null} loggedCount={3} />);
    expect(screen.getByText('—')).toBeInTheDocument();
    expect(screen.getByText('In Progress')).toBeInTheDocument();
    expect(screen.getByText(/3\/10/)).toBeInTheDocument();
  });
});
