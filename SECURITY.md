# Security Policy

## Design

- **Read-only.** The toolkit only sends HTTPS `GET` requests to the Mist API, through a single method
  (`MistClient.get()`). It has no code path that creates, changes or deletes anything in Mist or on a router.
- **Transport.** TLS certificate verification is always on and HTTP redirects are refused. `MIST_HOST` must be
  an `https://` origin. Search pagination links are followed only on that same host, so the API token is never
  sent elsewhere.
- **Credentials.** The API token is read from the `MIST_API_TOKEN` environment variable or a hidden prompt. It is
  never printed, logged or written to an export.
- **Masking.** Site variables whose names contain `PASSWORD`, `PASSWD`, `SECRET`, `TOKEN`, `PRIVATE`, `API_KEY`,
  `CREDENTIAL`, `AUTH_KEY` or `PSK` are masked in every report and export, and are never searched by IP.
  This is a name-based safeguard, not a complete data-loss-prevention control.
- **Exports.** Files are only written when the operator chooses option `E`. Existing files are never
  overwritten, and CSV cells that could run as spreadsheet formulas (starting with `=`, `+`, `-`, `@`, a tab
  or a carriage return) are neutralized.

## Recommended use

- Use a Mist API token with the **Observer (read-only)** role, scoped to the organization you support.
- Keep tokens out of scripts, shell history files, tickets and chat. Revoke a token immediately if it is exposed.
- Treat reports and exports as internal: they contain site names, IP addressing and device identifiers.
- Never commit `.env` files, tokens or exports. The repository `.gitignore` excludes them by default.

## Reporting a vulnerability

Please do not open a public issue for security problems. Use GitHub's
**Security > Report a vulnerability** (private vulnerability reporting) on this repository, or contact the
maintainer privately. Include the version, steps to reproduce and the impact. You can expect an initial
response within five business days.
