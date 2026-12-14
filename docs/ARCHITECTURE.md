# Architecture

Linux Device Lab has three logical components. A separate monitoring server is not required.

```mermaid
flowchart LR
    Browser[Local browser] -->|HTTP on loopback / authenticated requests| Central[Python central]
    Central -->|SSH / pinned host key| Agent[Linux scripts]
    NodeRED[Private Node-RED runtime] -->|Every 30 seconds| Diagnostics[Read-only diagnostics]
    Diagnostics --> State[(Latest diagnostic JSON)]
    Agent --> State
    Agent -->|Exact permitted command| Demo[Demonstration systemd service]
    Agent --> Audit[(Rotated action log)]
```

## Read path

Node-RED calls `linux/diagnostics.py` every 30 seconds. The script reads Linux metrics and replaces the latest JSON file atomically. The central requests a bounded state snapshot over SSH. Browser polling reads the central's cache; it does not create an SSH connection per browser cache read.

When a refresh fails, the central retains old data and reports a communication error. The interface separately marks old collection timestamps as stale.

## Action path

An authenticated user confirms a fixed action. The central admits one action at a time and returns a job identifier immediately. Its worker executes the allowlisted script over SSH. The script obtains a local lock, records the previous PID, runs the exact permitted systemctl command, and checks the resulting process. Success requires an active service and, for restart, a different nonzero PID.

The action outcome and declared operator are written to the device's JSONL audit file. Rotation retains the current and previous file. The central displays the last 20 records, ignoring an incomplete trailing line.

## Boundaries

- SSH credentials, known hosts and panel login configuration live outside the source directory.
- Runtime binaries are downloaded at installation and are not included in the source distribution.
- The Node-RED service has no editor or HTTP action endpoints.
- Neither the central nor the device agent accepts arbitrary shell commands as API actions.
- The demo service is independent of a real application's lifecycle.

See [SECURITY.md](../SECURITY.md) for assumptions and limitations.
