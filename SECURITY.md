# Security Policy

## Reporting a Vulnerability

If you discover a security vulnerability in **SANKALPA**, please report it responsibly instead of opening a public issue with exploit details.

Once the public GitHub repository is published, use **GitHub Private Vulnerability Reporting** (`Security` → `Advisories` → `Report a vulnerability` on the repository page) to submit reports privately.

When submitting a report, please include:
- A clear description of the vulnerability and its potential impact.
- The affected version, commit hash, or component (backend API, frontend, desktop installer, or CLI).
- Minimal steps to reproduce the issue (using synthetic test data only — never share real credentials, tokens, or personal databases).
- Any suggested fix or mitigation, if available.

Because SANKALPA is maintained on a best-effort open-source basis, no fixed response or remediation SLA is guaranteed. Reports will be reviewed as maintainer time permits.

---

## Scope & Known Security Boundaries

Before reporting, please note SANKALPA's documented v1.0.0 security model:

- **Local-First Loopback Design:** Desktop mode binds strictly to `127.0.0.1` (loopback). Remote/LAN exposure and multi-user cloud hosting are **not** default v1.0.0 configurations.
- **At-Rest Data Protection (`R-06`):** SQLite databases and backups rely on owner-only OS filesystem permissions (`0700` directory / `0600` files). Ordinary private trackers (`visibility = 'private'`) are access-controlled at the application layer and are **not** cryptographically encrypted inside SQLite. Full-disk encryption (LUKS) or user-space encrypted storage (`gocryptfs`) is outside the application binary.
- **Encrypted Private Vault (`ARD-07`):** Not yet implemented in v1.0.0 (gated on encrypted-storage evaluation).
- **Secrets & Logs:** Never commit `.env` files, `JWT_SECRET_KEY`, `RESEND_API_KEY`, SQLite databases, or backup snapshots to issues, pull requests, or forks.
- **Read-Only Offline PWA:** Cached API responses are stored locally by the service worker for read-only offline viewing and purged on sign-out, expiry, or account deletion.

For full architecture and security details, see [README.md](README.md), [ARCHITECTURE.md](ARCHITECTURE.md), and [docs/ACCOUNT_RECOVERY.md](docs/ACCOUNT_RECOVERY.md).
