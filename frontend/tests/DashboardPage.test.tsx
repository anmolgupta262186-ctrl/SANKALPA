import { render, screen } from '@testing-library/react';
import { MemoryRouter } from 'react-router';
import { ScoreRing } from '../src/components/ScoreRing';
import { DashboardPage } from '../src/features/dashboard/DashboardPage';

describe('DashboardPage', () => {
  it('displays an explicit sample-data notice and synthetic metrics', () => {
    render(
      <MemoryRouter>
        <DashboardPage />
      </MemoryRouter>,
    );

    expect(screen.getByText(/SAMPLE DATA — M1 FOUNDATION PREVIEW/i)).toBeInTheDocument();
    expect(screen.getByText('78.4')).toBeInTheDocument();
    expect(screen.getByText(/7\/10/)).toBeInTheDocument();
    expect(screen.getByText('7-Day Sample Score Trend')).toBeInTheDocument();
    expect(screen.getByRole('link', { name: /Configure targets/i })).toHaveAttribute(
      'href',
      '/settings',
    );
  });

  it('renders In Progress state cleanly when fewer than 5 categories are logged', () => {
    render(<ScoreRing score={null} loggedCount={3} />);
    expect(screen.getByText('—')).toBeInTheDocument();
    expect(screen.getByText('In Progress')).toBeInTheDocument();
    expect(screen.getByText(/3\/10/)).toBeInTheDocument();
  });
});
