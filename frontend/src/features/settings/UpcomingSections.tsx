import { DatabaseBackup, Smartphone } from 'lucide-react';
import { Badge } from '../../components/ui/Badge';
import { Card } from '../../components/ui/Card';

export function UpcomingSections() {
  return (
    <div className="grid grid-cols-1 gap-4 md:grid-cols-2">
      <Card className="flex flex-col gap-2">
        <div className="flex items-center justify-between gap-2">
          <div className="flex items-center gap-2">
            <Smartphone className="text-text-muted h-4 w-4" aria-hidden="true" />
            <h3 className="text-text-primary text-sm font-semibold">Android Sync & Devices</h3>
          </div>
          <Badge tone="neutral">M6–M7</Badge>
        </div>
        <p className="text-text-secondary text-xs leading-relaxed">
          Device pairing QR codes, Tailscale HTTPS endpoint setup guide (OD-03), and revocable
          SHA-256 hashed bearer tokens will be configured here in Milestone M6.
        </p>
      </Card>

      <Card className="flex flex-col gap-2">
        <div className="flex items-center justify-between gap-2">
          <div className="flex items-center gap-2">
            <DatabaseBackup className="text-text-muted h-4 w-4" aria-hidden="true" />
            <h3 className="text-text-primary text-sm font-semibold">Backups & Data Export</h3>
          </div>
          <Badge tone="neutral">M8</Badge>
        </div>
        <p className="text-text-secondary text-xs leading-relaxed">
          Safe WAL-consistent SQLite backups (sqlite3.Connection.backup + PRAGMA quick_check),
          JSON/CSV exports, and hard account deletion land in Milestone M8.
        </p>
      </Card>
    </div>
  );
}
