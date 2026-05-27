# Security Policy

## Supported Versions

Multidoc is currently in beta. Security fixes target the `main` branch.

## Reporting A Vulnerability

Do not open a public issue for sensitive vulnerabilities.

Report privately to the repository owner or maintainer. Include:

- Affected version or commit.
- Reproduction steps.
- Impact.
- Suggested fix, if known.

## Security Posture

Multidoc beta is designed for self-hosted single-workspace use. It is not a public multi-tenant SaaS.

Before exposing beyond localhost:

- Set `MULTIDOC_ADMIN_PASSWORD`.
- Set `MULTIDOC_API_KEYS` for API use.
- Set a strong `MULTIDOC_SESSION_SECRET`.
- Serve behind HTTPS.
- Set `MULTIDOC_SECURE_COOKIES=true` when HTTPS is active.
- Keep `MULTIDOC_STORAGE_DIR` outside public static paths.
- Keep `.env`, databases, logs, uploads, and generated artifacts out of Git.

## Upload Security

The app validates:

- Supported extensions.
- Signature-sniffed MIME type.
- Extension/MIME agreement.
- Maximum upload size.
- Safe internal filenames.

Original files and artifacts are stored under generated document IDs.

## Known Beta Risks

- OCR-heavy optional adapters are not fully production-wired.
- Rate limiting is not yet included.
- Public multi-tenant auth, billing, and team isolation are out of scope for beta.
- Scanned document extraction quality depends on optional OCR integrations.
