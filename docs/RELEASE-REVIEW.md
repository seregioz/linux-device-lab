# Release review: 0.1.0-rc.1

Prepared on 2026-12-14 for the proposed repository `seregioz/linux-device-lab`.

## Concrete deliverables

- Independent component installation, guided central configuration and a source-only distribution.
- Apache-2.0 license and contributor/security documentation.
- Architecture, installation, validation, roadmap and known-dependency documentation.
- Synthetic screenshot with example device data.
- Unit/integration tests for authentication, sessions, concurrency, failures, process verification, audit rotation and distribution integrity.
- Prepared GitHub Actions workflow and issue/pull-request templates.
- Local Git repository with a private GitHub noreply author address and the proposed origin URL.

## Validation summary

- 24 tests passed in clean Ubuntu; 18 applicable tests passed on Windows and six Linux-only tests were skipped.
- Fresh VM installation, end-to-end SSH-key central action and verified restart passed.
- Removal/reinstallation, installation locking and rollback scenarios were exercised.
- Source patterns, local documentation links and package manifest were checked.
- Dedicated secret scanning of the publication source reported no leak.
- Python package advisory lookup returned no listed findings at the time checked.

## Known release limitation

The final npm audit retains 23 affected-package entries, including 2 high and 21 moderate entries, largely in upstream bundled package-management tools and propagated parent packages. Editor/module installation is disabled in the supplied configuration. Reachability has not been exhaustively proven. These findings are documented rather than hidden or presented as fixed.

Publish this as an **experimental release candidate**, not a stable production fleet-management product. See DEPENDENCIES.md and SECURITY.md.

## Not yet performed

- Creating a repository on GitHub or pushing commits.
- Running the prepared workflow on GitHub-hosted runners.
- Publishing a release or claiming adoption by external users.

The next operation is publication, after reviewing the candidate and its stated limitations.
