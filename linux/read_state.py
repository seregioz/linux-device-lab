#!/usr/bin/env python3
"""Bounded read of diagnostics and the tail of the audit log."""
from collections import deque
import json
from pathlib import Path


def read_state(root=Path('/opt/linux-device-lab/state')):
    diagnostic = json.loads((root / 'latest.json').read_text(encoding='utf-8'))
    paths = [root / 'actions.jsonl.1', root / 'actions.jsonl']
    actions = deque(maxlen=20)
    for path in paths:
        if not path.exists():
            continue
        # Rotation bounds file size; a partial final line must not hide diagnostics.
        with path.open(encoding='utf-8') as stream:
            for line in deque(stream, maxlen=20):
                try:
                    value = json.loads(line)
                    if isinstance(value, dict):
                        actions.append(value)
                except json.JSONDecodeError:
                    continue
    return {'diagnostic': diagnostic, 'actions': list(actions)}


if __name__ == '__main__':
    print(json.dumps(read_state(), ensure_ascii=False))
