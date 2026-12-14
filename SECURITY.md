# Security and deployment scope

This initial version is a **single-operator, loopback-only laboratory tool**, not an internet-facing remote management service.

Known upstream dependency advisories are tracked in [the dependency review](docs/DEPENDENCIES.md). This candidate is not represented as having a clean npm audit.

## Existing boundaries

- The central binds to `127.0.0.1` and does not enable CORS.
- Sessions expire, use HttpOnly/SameSite cookies, and state-changing requests require an expected Origin and CSRF token.
- Login attempts are limited in memory. Restarting the central resets that limiter and all sessions.
- Passwords for the panel are PBKDF2-HMAC-SHA256 hashes. SSH host keys are pinned and unknown changes are rejected.
- SSH password or private-key location is stored in configuration outside the source tree.
- Only status and restart of a fixed demonstration service are supported.
- The Linux service runs under the selected non-root user. Its sudo rule allows one exact systemctl command.
- Node-RED's editor and HTTP endpoints are disabled in the supplied settings.

## Important limitations

- Plain HTTP is appropriate only to this loopback binding; there is no TLS deployment recipe.
- The configured SSH account determines access to the remote machine. Prefer a dedicated account and key. Do not expose its key or grant a new account blanket sudo access for routine operation.
- The installer needs root to install files and configure systemd. Routine panel actions do not run the central as root.
- Operator names in device audit records are declared by the trusted central, not independently authenticated on the device.
- Device audit files are writable by the service account and are not tamper-proof.
- There are no role-based permissions, multi-user administration, encrypted private configuration or central durable job recovery yet.
- A successful process restart does not prove that a physical display, amplifier or speaker works.

## Reporting

Do not include secrets or exploitation details in public issues. When a GitHub repository is created, maintainers should enable GitHub Private Vulnerability Reporting before publication. Until a private reporting channel exists, do not publish sensitive reports here. The public repository URL and maintainer contact will be finalized at publication.
