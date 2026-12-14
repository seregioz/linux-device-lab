# Publication preparation

## Candidate

- Repository owner: `seregioz`.
- Proposed repository: `linux-device-lab`.
- License: Apache-2.0.
- Candidate: `0.1.0-rc.1`.
- Description: `Local Linux diagnostics and verified maintenance actions with Node-RED and SSH.`

The GitHub account connection was checked during preparation. That connection is separate from local Git's credential manager. No GitHub repository, remote commit, issue or release was created during this preparation.

## Before sending source

1. Review the source and the limitations in SECURITY.md and DEPENDENCIES.md.
2. Run the automated suite and source checks.
3. Inspect the source bundle and SHA-256 manifest.
4. Scan the exact staged source for credentials and private data.
5. Confirm the repository visibility and first publication.

## Publishing an empty repository

Create an empty repository under the proposed account, without initializing another README or license. The prepared local branch is `main`.

```sh
git remote -v
git push -u origin main
```

The remote is prepared as `https://github.com/seregioz/linux-device-lab.git`. Pushing requires an authenticated Git client; the connected GitHub application does not automatically provide a local CLI token.

After the first push, inspect the GitHub Actions results. This workflow has been prepared and its equivalent checks run locally, but a GitHub-hosted run cannot be verified before publication.

## Repository setup after publication

- Enable Private Vulnerability Reporting and finalize the private reporting channel in SECURITY.md.
- Add repository description/topics and retain clear laboratory/experimental scope.
- Track upstream package-management advisories in an issue without describing the candidate as production-hardened.
- Invite a second person to install using only the public documentation.
- Create a prerelease only after checking CI and the source bundle.

## Suggested prerelease summary

Linux Device Lab's first candidate provides independent Linux diagnostic collection, a loopback-only central console, and a harmless service action with postcondition verification and audit records. Installation and end-to-end behavior were tested on a clean Ubuntu VM and an existing Ubuntu laboratory host. Known upstream Node-RED package-management dependency advisories remain documented. This candidate is intended for laboratory evaluation, not internet-facing or production fleet management.

No claims of existing external adoption, production certification or guaranteed OSS-program eligibility are made.
