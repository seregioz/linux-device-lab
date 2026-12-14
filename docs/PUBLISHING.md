# Publication preparation

## Candidate

- Repository owner: `seregioz`.
- Proposed repository: `linux-device-lab`.
- License: Apache-2.0.
- Candidate: `0.1.0-rc.1`.
- Description: `Local Linux diagnostics and verified maintenance actions with Node-RED and SSH.`

Source is now published at [seregioz/linux-device-lab](https://github.com/seregioz/linux-device-lab). The connected GitHub account was verified and used to upload the source. The [initial hosted checks](https://github.com/seregioz/linux-device-lab/actions/runs/49355043603) passed on Ubuntu and Windows. Private Vulnerability Reporting is enabled. No separate GitHub Release has been created yet.

## Before sending source

1. Review the source and the limitations in SECURITY.md and DEPENDENCIES.md.
2. Run the automated suite and source checks.
3. Inspect the source bundle and SHA-256 manifest.
4. Scan the exact staged source for credentials and private data.
5. Confirm the repository visibility and first publication.

## Publishing future updates

The public branch is `main`. Review and validate each update before sending it.

```sh
git remote -v
git push -u origin main
```

The remote is prepared as `https://github.com/seregioz/linux-device-lab.git`. Pushing requires an authenticated Git client; the connected GitHub application does not automatically provide a local CLI token.

After each push, inspect the GitHub Actions results. Do not treat a prior green run as verification of a changed commit.

## Repository setup after publication

- Keep Private Vulnerability Reporting enabled and maintain the channel in SECURITY.md.
- Add repository description/topics and retain clear laboratory/experimental scope.
- Track upstream package-management advisories in an issue without describing the candidate as production-hardened.
- Invite a second person to install using only the public documentation.
- Create a prerelease only after checking CI and the source bundle.

## Suggested prerelease summary

Linux Device Lab's first candidate provides independent Linux diagnostic collection, a loopback-only central console, and a harmless service action with postcondition verification and audit records. Installation and end-to-end behavior were tested on a clean Ubuntu VM and an existing Ubuntu laboratory host. Known upstream Node-RED package-management dependency advisories remain documented. This candidate is intended for laboratory evaluation, not internet-facing or production fleet management.

No claims of existing external adoption, production certification or guaranteed OSS-program eligibility are made.
