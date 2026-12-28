#!/usr/bin/env python3
"""Pause the build when RAM is nearly used up and resume it afterwards. Started by build.sh.

  ramguard.py <service name>
"""
import os
import subprocess
import sys
import time


def available():
    return next(int(l.split()[1]) for l in open('/proc/meminfo') if l.startswith('MemAvailable')) / 1048576


def pressure():
    """0 if the kernel has no PSI; then only free RAM is watched."""
    if not os.path.exists('/proc/pressure/memory'):
        return 0
    return next(float(l.split()[1].split('=')[1]) for l in open('/proc/pressure/memory') if l.startswith('full'))


def main():
    if len(sys.argv) != 2 or sys.argv[1] in ('-h', '--help'):
        print(__doc__)
        return
    group = subprocess.run(['systemctl', '--user', 'show', sys.argv[1], '-p', 'ControlGroup', '--value'],
                           capture_output=True, text=True).stdout.strip()
    if not group:
        sys.exit('No running build found.')
    path, frozen, since, count = f'/sys/fs/cgroup{group}/cgroup.freeze', False, 0, 0

    def say(*a):
        print(time.strftime('%H:%M:%S'), *a, flush=True)
    while True:
        try:
            free, full = available(), pressure()
            if not frozen and (free < 3 or full > 25):
                open(path, 'w').write('1')
                frozen, since, count = True, time.time(), count + 1
                say(f'PAUSED #{count}: {free:.1f} GB free, pressure {full:.0f}%')
            elif frozen and time.time() - since > 8 and ((free > 4 and full < 10) or time.time() - since > 90):
                open(path, 'w').write('0')
                frozen = False
                say(f'RESUMED: {free:.1f} GB free')
                time.sleep(4)
            else:
                open(path).close()
        except OSError:
            if os.path.exists(path):
                time.sleep(1)
                continue
            say('Build ended, times paused:', count)
            return
        time.sleep(1)


if __name__ == '__main__':
    main()
