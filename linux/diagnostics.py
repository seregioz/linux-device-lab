#!/usr/bin/env python3
"""Read-only Linux diagnostics, independent of corporate services."""
import datetime
import json
import os
from pathlib import Path
import platform
import shutil
import subprocess
import tempfile


def collect():
    memory = {}
    for line in Path('/proc/meminfo').read_text().splitlines():
        key, value = line.split(':', 1)
        memory[key] = int(value.strip().split()[0]) * 1024
    disk = shutil.disk_usage('/')
    service = subprocess.run(
        ['systemctl', 'is-active', 'linux-device-lab'],
        capture_output=True, text=True, timeout=5,
    )
    return {
        'schema_version': 1,
        'collected_at': datetime.datetime.now(datetime.timezone.utc).isoformat(),
        'hostname': platform.node(),
        'kernel': platform.release(),
        'uptime_seconds': float(Path('/proc/uptime').read_text().split()[0]),
        'cpu': {'logical_count': os.cpu_count(), 'load_average': list(os.getloadavg())},
        'memory': {'total_bytes': memory['MemTotal'], 'available_bytes': memory['MemAvailable']},
        'disk': {'path': '/', 'total_bytes': disk.total, 'used_bytes': disk.used, 'free_bytes': disk.free},
        'lab_service': service.stdout.strip() or 'unknown',
        'capabilities': {name: shutil.which(name) is not None for name in ['pactl', 'xrandr', 'java']},
    }


if __name__ == '__main__':
    import argparse
    parser = argparse.ArgumentParser()
    parser.add_argument('--output', type=Path)
    args = parser.parse_args()
    result = json.dumps(collect(), ensure_ascii=False, indent=2)
    if args.output:
        args.output.parent.mkdir(parents=True, exist_ok=True)
        fd, temp = tempfile.mkstemp(dir=str(args.output.parent), prefix='.diagnostic-')
        try:
            with os.fdopen(fd, 'w', encoding='utf-8') as stream:
                stream.write(result + '\n')
            os.replace(temp, str(args.output))
        finally:
            if os.path.exists(temp):
                os.unlink(temp)
    print(result)
