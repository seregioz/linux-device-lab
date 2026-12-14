# Contributing

Start with a small issue describing the problem, environment and expected result. Remove hostnames, addresses, credentials and device identifiers from logs before sharing them.

## Development

Use Python 3.12 and an isolated virtual environment:

```sh
python -m venv .venv
# Activate it using the command for your operating system.
python -m pip install -r central/requirements-lock.txt
python -m unittest discover -s tests -v
python tools/release_check.py
```

The central tests use temporary files, a loopback HTTP server and mocked SSH. They do not contact a real device. Service action unit tests need Linux and are skipped on Windows.

Use a disposable Linux device or VM for installer and systemd integration tests. Never run these tests against operational equipment. Follow [the installation guide](docs/INSTALLATION.md).

## Change expectations

- Explain the user-visible problem and the resulting behavior.
- Test meaningful failure cases, particularly timeouts, permission failures and misleading success states.
- Keep command targets explicit. Do not add arbitrary shell execution APIs.
- Keep private configuration outside the repository.
- Update documentation when requirements, endpoints or support change.
- Keep UI text clear. Current interface language is Brazilian Portuguese; translations are welcome.

Submit contributions under the project's Apache-2.0 license. Do not contribute code or data that you do not have permission to share.
