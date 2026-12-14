# Validation evidence

This document records what was actually checked. It is not a claim that every Linux distribution, Node-RED node or deployment model is supported.

## Environment

- Device host: Ubuntu 20.04.6, x86_64, systemd.
- Clean guest: official Ubuntu 24.04 cloud image, fresh QCOW2 overlay, 2 virtual CPUs and 1.5 GiB RAM, accelerated with KVM.
- Central: Python 3.12 on Windows and inside the clean Ubuntu guest.
- Date: 2026-12-14.

## Completed checks

| Area | Evidence |
|---|---|
| Independent installation | Fresh guest had no existing application directory, Node.js or Node-RED. Installer downloaded and verified its own runtime and produced diagnostics. |
| Real service action | Status and restart succeeded, with a different PID after restart. |
| Clean central | Created a new Python virtual environment, installed pinned dependencies, ran guided setup and authenticated to SSH using a dedicated key. |
| End-to-end central | Login, live diagnostics, a verified restart and the declared operator were confirmed through HTTP requests inside the guest. |
| Automated tests | 24 tests passed on Linux. Six Linux-only action tests are skipped on Windows; the remaining 18 passed. |
| Browser | Real-device login, metrics, restart confirmation, operator audit, mobile width and logout checked in Chromium without JavaScript errors during that path. |
| Rollback | A deliberately invalid settings file caused installation validation to fail; the previous installation was restored and resumed collecting. |
| Existing host services | Existing unrelated agent retained its process during installation and rollback testing. |
| Python advisories | OSV batch query for all seven pinned dependencies returned no listed advisories at the time of checking. |
| Installation concurrency | A second installer holding the same lock was rejected before changes. |
| Removal/reinstallation | Services and scoped sudo rule were removed while state was retained, then installation and restart validation succeeded again. |
| Distribution | Two builds from unchanged source produced the same ZIP digest; every manifest entry was checked against its file. |
| Source secret scan | Gitleaks scanned the publication source snapshot without reporting a leak. Private configuration and runtimes were excluded. |

## Distribution image

The documentation screenshot uses fictional example device information and reserved documentation addressing. It is illustrative, not a captured corporate console.

## Remaining scope

- No support claim for ARM, non-systemd Linux, multiple users or multiple devices.
- No physical audio/video validation in this release candidate.
- No internet-facing deployment or role-based permissions.
- GitHub Actions passed on both Ubuntu and Windows after publication: [initial hosted run](https://github.com/seregioz/linux-device-lab/actions/runs/49355043603). Windows skips the six Linux-specific action tests.
- Upstream Node.js package-management dependency advisories remain: see [DEPENDENCIES.md](DEPENDENCIES.md). The candidate is not a production-hardening claim.
