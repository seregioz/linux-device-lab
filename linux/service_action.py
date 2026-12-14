#!/usr/bin/env python3
"""Allowlisted service maintenance with postcondition verification and audit."""
import argparse
import datetime
import fcntl
import json
from pathlib import Path
import re
import os
import subprocess
import time
import uuid

SERVICE = 'linux-device-lab-demo.service'
STATE = Path('/opt/linux-device-lab/state')
MAX_AUDIT_BYTES = 2 * 1024 * 1024


def query():
    result = subprocess.run(
        ['/usr/bin/systemctl', 'show', SERVICE,
         '--property=ActiveState,SubState,MainPID'],
        capture_output=True, text=True, timeout=5, check=True,
    )
    return dict(line.split('=', 1) for line in result.stdout.splitlines() if '=' in line)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('action', choices=['status', 'restart'])
    parser.add_argument('--actor', default='local-cli')
    args = parser.parse_args()
    if not re.fullmatch(r'[A-Za-z0-9_.@-]{1,64}', args.actor):
        parser.error('Invalid actor identifier')
    STATE.mkdir(parents=True, exist_ok=True)
    with (STATE / 'service-action.lock').open('a') as lock:
        try:
            fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError:
            print(json.dumps({'success': False, 'error': 'Another action is in progress.'}))
            return 1
        started = time.monotonic()
        record = {
            'schema_version': 1, 'id': str(uuid.uuid4()),
            'started_at': datetime.datetime.now(datetime.timezone.utc).isoformat(),
            'actor': args.actor, 'service': SERVICE, 'action': args.action,
            'success': False,
        }
        try:
            record['before'] = query()
            if args.action == 'restart':
                subprocess.run(
                    ['/usr/bin/sudo', '-n', '/usr/bin/systemctl', 'restart', SERVICE],
                    capture_output=True, text=True, timeout=15, check=True,
                )
            deadline = time.monotonic() + 8
            while True:
                after = query()
                running = after.get('ActiveState') == 'active' and int(after.get('MainPID', '0')) > 0
                changed = args.action != 'restart' or after.get('MainPID') != record['before'].get('MainPID')
                if (running and changed) or time.monotonic() >= deadline:
                    break
                time.sleep(0.25)
            record['after'] = after
            record['success'] = running and changed
            if not record['success']:
                record['error'] = 'Postcondition failed: service must be active; restart must change PID.'
        except Exception as exc:
            record['error'] = type(exc).__name__ + ': ' + str(exc)[:500]
        record['duration_ms'] = round((time.monotonic() - started) * 1000)
        record['finished_at'] = datetime.datetime.now(datetime.timezone.utc).isoformat()
        audit = STATE / 'actions.jsonl'
        if audit.exists() and audit.stat().st_size >= MAX_AUDIT_BYTES:
            os.replace(audit, STATE / 'actions.jsonl.1')
        with audit.open('a', encoding='utf-8') as stream:
            stream.write(json.dumps(record, ensure_ascii=False) + '\n')
        print(json.dumps(record, ensure_ascii=False, indent=2))
        return 0 if record['success'] else 1


if __name__ == '__main__':
    raise SystemExit(main())
