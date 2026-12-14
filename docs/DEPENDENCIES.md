# Dependency review — 2026-12-14

## Runtime versions

- Node.js: 24.24.0, downloaded separately and checked against its official SHA-256 list.
- Node-RED: 5.0.10, the stable registry version checked during this preparation.
- Python packages: exact versions in `central/requirements-lock.txt`.

## Review results

- OSV query covering all seven pinned Python packages: no listed advisories returned at the time of checking.
- Initial npm production-dependency audit: 30 affected package entries, including 8 high and 22 moderate entries.
- Candidate lockfile after targeted overrides: 23 affected package entries, including 2 high and 21 moderate entries; no critical entries reported.

These are affected-package counts from npm, including parent packages that inherit findings. They are not counts of independent vulnerabilities or proof of exploitability in this configuration.

## Changes applied

The root package specifies targeted overrides for `ws@7.5.13` to `7.5.15`, `tar` to `8.1.8`, and `css-what` to `8.1.0`. Runtime installation and the supplied collection flow must be validated after these changes. A basic HTML-selector smoke test was also performed during review; this does not establish compatibility of every optional Node-RED node.

## Findings retained

Remaining findings include npm's bundled package-management dependencies and propagate into Node-RED's registry/runtime package entries. npm's bundled dependency copies are not fully replaced by ordinary root overrides. Forcing a downgrade to an obsolete Node-RED release was rejected as a remediation approach.

The supplied configuration disables the Node-RED editor, HTTP endpoints, palette install/upload, external-module installation and automatic module installation. The product uses a fixed local collection flow, not user-submitted flows or package uploads. These boundaries reduce reachable features; they do not prove that every upstream advisory is unreachable.

The installer still downloads and installs third-party code. Run this candidate on a laboratory device or VM. Do not expose it as a production remote-management service or accept untrusted flows, modules or archives.

## Rechecking

```sh
cd node-red
npm audit --omit=dev
```

Use the exact lockfile. Do not apply `npm audit fix --force` blindly: npm may suggest incompatible major changes or a downgrade. Review changes, regenerate the lockfile deliberately and repeat installation and end-to-end tests.

This review is a point-in-time check, not a guarantee that dependencies have no vulnerabilities. A future stable release should reassess these upstream findings and the deployment model.
