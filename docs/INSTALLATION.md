# Installation guide

This is an experimental, single-device laboratory release. Read [SECURITY.md](../SECURITY.md) and the [dependency review](DEPENDENCIES.md) before installing it.

## Tested environments

- Linux device: Ubuntu 20.04.6 and a clean Ubuntu 24.04 x86_64 VM, systemd and Python 3.
- Central: Python 3.12 on Windows and inside the clean Ubuntu VM.
- Private runtime: Node.js 24.24.0 and Node-RED 5.0.10, plus the explicit overrides in `node-red/package.json`.

No existing Node-RED, Node.js or corporate application is required. ARM, non-systemd distributions and other Python versions are not claimed as supported.

## 1. Install on the Linux device

Use a disposable machine or VM first. You need a non-root Linux user, sudo privileges for installation, internet access, standard GNU utilities and these commands: `python3`, `curl`, `tar`, `sha256sum`, `systemctl`, `runuser`, `visudo`, and `flock`.

On minimal Ubuntu, install missing prerequisites through its package manager. `runuser` and `flock` are supplied by util-linux; `visudo` by sudo.

Copy or extract the entire source directory, then run from its root:

```sh
sudo bash linux/install.sh --user YOUR_LINUX_USER
systemctl status linux-device-lab linux-device-lab-demo
cat /opt/linux-device-lab/state/latest.json
```

Use the selected account for SSH from the central. The installer does not create a login account or add blanket sudo access.

### Installation behavior

1. Checks prerequisites, prevents concurrent installation and saves a backup.
2. Downloads Node.js and checks its SHA-256 against the official version-specific list.
3. Uses `npm ci` with the project lockfile and disabled package lifecycle scripts.
4. Installs code and a private runtime below `/opt/linux-device-lab`.
5. Creates two systemd services and a scoped sudo rule for restarting the demo service.
6. Starts services and requires a diagnostic newly written after startup.
7. On failure during switch/validation, attempts to restore previous files, runtime selection and service state.

The service runs as the selected non-root account. Code/runtime belong to root; the service account writes its state directory. Node-RED editor, HTTP endpoints and external-module installation are disabled.

Runtime versions are kept in `/opt/linux-device-lab/runtime/`, selected through `runtime/current`. Diagnostics and audit records are in `state/`. The installed source version is recorded in `VERSION`. Backups are under `/var/backups/linux-device-lab/`.

Rerunning the installer upgrades while retaining state. Old runtimes and backups require manual retention management.

## 2. Configure the central

Use Python 3.12 in a virtual environment. Windows PowerShell:

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r central\requirements-lock.txt
.\.venv\Scripts\python.exe central\configure.py
```

Ubuntu/Linux:

```sh
# Install python3-venv through your package manager if unavailable.
python3 -m venv .venv
.venv/bin/python -m pip install -r central/requirements-lock.txt
.venv/bin/python central/configure.py
```

The assistant requests the device address, SSH account, panel username and a new panel password. Compare the displayed SSH fingerprint with the device through a trusted channel before accepting it. It checks SSH authentication and the presence of the diagnostic.

Private configuration is stored outside the repository, by default `~/.linux-device-lab`. The panel password is hashed. For password-based SSH, the SSH password is stored in that private file. Protect it using OS permissions and do not publish it.

### Existing dedicated SSH key

```sh
python central/configure.py --ssh-key /path/to/private-key --device-id lab-01
```

Use a dedicated unencrypted key protected by OS file permissions. SSH-agent authentication and interactive unlocking of encrypted keys are not implemented. Set a custom port with `--ssh-port PORT`.

To inspect a public host-key fingerprint on the device:

```sh
ssh-keygen -lf /etc/ssh/ssh_host_ed25519_key.pub
```

Match the key type shown by the assistant; a server can advertise multiple types.

### Start the central

Use the command printed by the assistant, for example:

```sh
python central/server.py --config /path/to/private/config.private.json
```

Open **http://127.0.0.1:8765** on that same computer. It is not reachable from other computers and does not start automatically with Windows. Keep its process running. Sign in again after restarting the central.

## 3. Validate an action

1. Sign in and confirm device name and collection timestamp.
2. Select `Verificar serviço`.
3. Select `Reiniciar demonstração` and confirm.
4. Check verified result, changed PID and operator in history.
5. Sign out and confirm data access requires a new login.

Only the harmless demo service is restarted. Physical audio/video and real application health are outside this action scope.

## 4. Troubleshooting

- Missing diagnostic: inspect `systemctl status linux-device-lab` and `journalctl -u linux-device-lab -n 50`.
- SSH failure: check account, network, host-key pin and authentication.
- Changed host key: verify independently before replacing the known-host entry.
- Restart denied: check the exact sudo rule and selected SSH account.
- Dependency alerts: see [DEPENDENCIES.md](DEPENDENCIES.md). Do not apply forced downgrades.

## 5. Remove Linux services

```sh
sudo bash linux/uninstall.sh
```

This disables/removes the laboratory services and restart sudo rule. Files, state and runtimes under `/opt/linux-device-lab` are retained for inspection/recovery. Other services and accounts are preserved.

## References

- [Node.js distributions](https://nodejs.org/dist/).
- [Node-RED runtime documentation](https://nodered.org/docs/getting-started/local).

Versions are pinned for repeatable testing. Review and retest changes deliberately.
