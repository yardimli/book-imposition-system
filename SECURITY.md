# Security review and operating boundaries

Reviewed application source and local dependencies on 2026-09-27. This is a targeted code review and regression test pass, not a penetration test of the live Ubuntu server or a guarantee against compromise.

## Changes made

- Password configured in a private `.env`; missing credentials fail closed. No password is included in the frontend build. Opaque, server-revocable sessions; hashed session IDs in SQLite; HttpOnly, SameSite=Strict cookies, Secure on HTTPS. Eight-hour maximum session life and thirty-minute idle expiry. Rotating the password or session secret and restarting the API invalidates existing sessions.
- Backend authentication covers projects, source PDFs, completed exports, manifests and calibration downloads, including loopback callers. All password holders share one workspace; there are no separate user accounts or project permissions.
- Constant-time derived-password comparison, ten attempts per address and sixty globally per fifteen minutes. The global cap can itself cause temporary login denial during an attack; add edge rate limiting for public deployments.
- CSRF token, custom request header and origin validation for changes. Login also requires the custom header and allowed origin. No permissive CORS.
- Fixed-loopback PHP destination, no redirects, strict path/method/query validation and generic gateway errors. The gateway supplies the client address itself. No shell interpolation for subprocesses; SQL queries use parameters. No direct command or SQL injection path was identified in the reviewed code.
- PDF inspection and export run in child processes with wall-clock timeouts; Linux additionally limits address space, CPU time, open files and output-file size. Upload, queue, project, export and calibration limits bound ordinary use. These limits can reject legitimate very large books.
- Reject detected JavaScript, automatic actions, attachments, XFA, external-file streams and other active PDF features. This is a conservative print-input policy, not an antivirus or complete PDF sanitizer. Previously retained inputs are not retroactively scanned.
- Source/dotfile denial for local Apache, response security headers, generic validation errors and disabled API documentation. Ubuntu deployment keeps source, credentials and PDFs outside the public directory.
- Restricted systemd templates run without root privileges, prohibit writes outside private data, and deny network sockets and credential-file access to the export worker.

## Remaining limits

Native PDF parsers may have unknown vulnerabilities. A subprocess is not a complete security sandbox: the inspection child shares API privileges and can theoretically read API-accessible files if compromised. The service restrictions reduce impact but do not isolate individual projects or protect data from a compromised service. For hostile public uploads, move PDF processing to a dedicated container/VM with no credentials, no network and per-job mounted files.

Apache, PHP, Linux, SSH, other sites on the host, firewall rules and backup permissions were not remotely assessed. Keep them patched. Do not expose port 8765. Require HTTPS remotely and configure limits at Apache/reverse-proxy level. If behind a proxy/CDN, configure trusted client-IP handling at Apache; do not trust arbitrary forwarded headers.

Stored projects have no automatic deletion. Monitor disk space and set a filesystem/service quota if needed; the application free-space check is not a disk reservation. Back up the database consistently together with PDFs; backups can contain sessions and project data and require private permissions. Rotate the session secret after restoring a backup to invalidate restored sessions.

Dependency audits identify published advisories, not all vulnerabilities. Re-run `npm audit` and a Python environment audit regularly. Python memory/file/CPU resource limits and systemd confinement require Linux; Windows development only enforces child wall-clock timeouts.

## Reporting

Do not publish `.env`, session cookies, source books or private logs in issues. Record a minimal reproducible example without production credentials.

## Verification on 2026-09-27

44 Python tests passed, including authentication/CSRF, expiry and password rotation, HTTPS cookie flags, login throttling, active-content rejection, subprocess timeout/secret exclusion and the authenticated upload/export/download lifecycle. TypeScript production build and PHP syntax checks passed. Local Apache login/logout, protected PDF download, hostile-origin rejection, source/dotfile blocking and absence of the password in the frontend bundle were checked. Desktop and 390 px password screens were inspected.

`npm audit`: zero known advisories. `pip-audit` of the local Python environment: zero known advisories after upgrading pip from 26.0.1 to 26.2.1. These results do not cover the remote server's OS, Apache or PHP packages.
