# Linux Device Lab

[![Checks](https://github.com/seregioz/linux-device-lab/actions/workflows/ci.yml/badge.svg)](https://github.com/seregioz/linux-device-lab/actions/workflows/ci.yml)

**Diagnose a Linux device, perform a controlled maintenance action, and verify the outcome.**

Linux Device Lab is an early open-source project for teams maintaining Linux mini PCs, kiosks and other distributed devices. It combines a small Node-RED collection flow, Linux scripts and a local web console.

The first release candidate supports **one device and one harmless demonstration service**. It is a working foundation, not a complete fleet-management platform.

**Dependency status:** upstream Node-RED package-management dependencies still have known advisories. Editor/module installation is disabled in this laboratory configuration. See the [dependency review](docs/DEPENDENCIES.md); this is not a production-hardening claim.

![Console preview using fictional demonstration data](docs/images/dashboard.png)

## What works

- Collect memory, disk, uptime, kernel and load-average metrics every 30 seconds.
- Read diagnostics over SSH with pinned host keys and password or private-key authentication.
- Sign in to a loopback-only web console, refresh metrics and see communication failures without losing previous data.
- Confirm a demonstration-service restart and verify an active service with a new process ID.
- Record successful and failed actions with operator, timestamps, duration and before/after state.
- Install an isolated Node.js/Node-RED runtime using pinned dependencies, with backup and rollback.

No corporate inventory, transport application, ticketing platform or existing Node-RED installation is required. The source distribution contains no runtime binaries or private configuration.

## Quick start

### On the Linux device

Use a disposable device or VM with systemd, a non-root Linux user, Python 3, sudo, curl and the other prerequisites in the [installation guide](docs/INSTALLATION.md).

```sh
sudo bash linux/install.sh --user YOUR_LINUX_USER
systemctl status linux-device-lab linux-device-lab-demo
```

### On your computer

Use Python 3.12 and a virtual environment:

```sh
python -m venv .venv
# Activate the environment using the command for your OS.
python -m pip install -r central/requirements-lock.txt
python central/configure.py
```

The setup assistant checks SSH access and asks you to verify the device's host key. It saves configuration outside the project and prints the exact startup command.

To use an existing SSH private key:

```sh
python central/configure.py --ssh-key /path/to/private-key --device-id lab-01
```

Start the console with your private configuration:

```sh
python central/server.py --config /path/to/config.private.json
```

Open **http://127.0.0.1:8765** on the same computer. The interface currently uses Brazilian Portuguese.

## Architecture

```mermaid
flowchart LR
    Browser[Local browser] --> Central[Authenticated local console]
    Central -->|SSH| Device[Linux scripts]
    NodeRED[Isolated Node-RED] -->|30-second collection| State[(Diagnostic and action files)]
    Device --> State
    Device --> Demo[Allowlisted demo service]
```

Read the [architecture](docs/ARCHITECTURE.md), [installation instructions](docs/INSTALLATION.md), [validation evidence](docs/VALIDATION.md), and [roadmap](docs/ROADMAP.md).

## Scope and safety

This version is designed for local laboratory use. It binds to loopback and supports a fixed demonstration service. It does not expose arbitrary commands or restart your application or operating system.

It does not yet provide multiple-device registration, user roles, internet-facing deployment, tamper-proof audit storage or unattended application recovery. Load average is not CPU percentage, and a running process does not establish that physical audio or video works.

See [SECURITY.md](SECURITY.md) before deployment. Host keys and passwords must never be committed.

## Development

```sh
python -m unittest discover -s tests -v
python tools/release_check.py
python tools/package.py
```

The automated suite does not connect to real equipment. Linux action tests are skipped on Windows. The source bundle and its SHA-256 manifest are written under `dist/`.

Contributions and installation feedback are welcome: [contributing guide](CONTRIBUTING.md).

## License

Apache-2.0. See [LICENSE](LICENSE) and [NOTICE](NOTICE). Third-party runtimes and libraries retain their respective licenses.
