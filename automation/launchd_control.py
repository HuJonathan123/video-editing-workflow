#!/usr/bin/env python3
"""Install/remove only this workspace's five-minute macOS worker."""
import argparse
import hashlib
import os
from pathlib import Path
import plistlib
import subprocess
import sys

ROOT = Path(__file__).resolve().parent
LABEL = 'local.shorts.worker.' + hashlib.sha256(str(ROOT).encode()).hexdigest()[:10]
PLIST = Path.home() / 'Library/LaunchAgents' / (LABEL + '.plist')
DOMAIN = f'gui/{os.getuid()}'


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('action', choices=['install', 'status', 'uninstall'])
    args = parser.parse_args()
    if args.action == 'status':
        return subprocess.run(['launchctl', 'print', f'{DOMAIN}/{LABEL}']).returncode
    if PLIST.exists():
        existing = plistlib.loads(PLIST.read_bytes())
        if existing.get('ProgramArguments', [])[-1:] != [str(ROOT / 'worker.py')]:
            raise RuntimeError('Existing launch agent belongs to a different worker')
        subprocess.run(['launchctl', 'bootout', f'{DOMAIN}/{LABEL}'], capture_output=True)
    if args.action == 'uninstall':
        PLIST.unlink(missing_ok=True)
        print('Removed', LABEL)
        return 0
    PLIST.parent.mkdir(parents=True, exist_ok=True)
    (ROOT / 'logs').mkdir(exist_ok=True)
    data = {'Label': LABEL, 'ProgramArguments': [sys.executable, str(ROOT / 'worker.py')],
            'WorkingDirectory': str(ROOT), 'StartInterval': 300, 'RunAtLoad': True,
            'EnvironmentVariables': {'PATH': '/opt/homebrew/bin:/usr/local/bin:/usr/bin:/bin:/usr/sbin:/sbin'},
            'StandardOutPath': str(ROOT / 'logs/worker.log'),
            'StandardErrorPath': str(ROOT / 'logs/worker-error.log'),
            'ProcessType': 'Background'}
    PLIST.write_bytes(plistlib.dumps(data))
    subprocess.run(['launchctl', 'bootstrap', DOMAIN, str(PLIST)], check=True)
    print('Installed', LABEL, 'every 5 minutes while logged in and awake')
    return 0


if __name__ == '__main__':
    sys.exit(main())
