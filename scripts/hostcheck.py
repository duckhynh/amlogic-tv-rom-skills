#!/usr/bin/env python3
"""Check whether this Linux computer is strong enough.

  hostcheck.py 1        stage 1: try a prebuilt ROM
  hostcheck.py 2        stage 2: download the source and build
  hostcheck.py limits   limits that build.sh will use
"""
import argparse
import os
import shutil
import sys
from pathlib import Path

# command -> package to install on Ubuntu/Debian/Mint
TOOLS = {1: {'adb': 'adb', 'xz': 'xz-utils', 'unzip': 'unzip', '7z': 'p7zip-full'},
         2: {'git': 'git', 'curl': 'curl', 'zip': 'zip', 'rsync': 'rsync', 'systemd-run': 'systemd'}}
FREE_GB = {1: 20, 2: 300}


def check(mem_gb, swap_gb, free_gb, tools, stage, has_source=False):
    """List of what is missing; empty means ready."""
    need = {c: p for n in range(1, stage + 1) for c, p in TOOLS[n].items()}
    errors = []
    missing = sorted({p for c, p in need.items() if c not in tools})
    if missing:
        errors.append('Missing tools. Install with: sudo apt install ' + ' '.join(missing))
    room = 100 if has_source and stage == 2 else FREE_GB[stage]
    if free_gb < room:
        errors.append(f'{free_gb:.0f} GB of disk free; stage {stage} needs about {room} GB.')
    if stage == 2:
        if mem_gb < 22:  # a 24 GB computer reports about 23
            errors.append(f'{mem_gb:.0f} GB of RAM; 24 GB is the least this kit has built with.')
        if mem_gb + swap_gb < 60:
            errors.append(f'RAM plus swap is {mem_gb + swap_gb:.0f} GB, about 64 GB is needed. Add more swap.')
    return errors


def advice(mem_gb, free_gb, threads):
    """What is below the recommended build computer; not a reason to stop."""
    return [text for low, text in ((mem_gb < 60, '64 GB of RAM'), (free_gb < 500, '500 GB of free SSD space'),
                                   (threads < 16, 'a CPU with 16 threads or more')) if low]


def limits(mem_gb, threads):
    """Leave RAM and CPU for the desktop so the computer does not freeze while building."""
    high = max(1, int(min(mem_gb - 6, mem_gb * .75)))
    return {'memory_high_gb': high, 'cpu_quota': max(100, int(threads * 40)), 'jobs': max(1, min(threads // 4, high // 4))}


def machine():
    m = {l.split(':')[0]: int(l.split()[1]) / 1048576 for l in open('/proc/meminfo') if 'kB' in l}
    return m['MemTotal'], m['SwapTotal'], shutil.disk_usage(Path(__file__).resolve().parent).free / 2**30


def main():
    a = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    a.add_argument('stage', choices=['1', '2', 'limits'])
    x = a.parse_args()
    mem, swap, free = machine()
    if x.stage == 'limits':
        g = limits(mem, os.cpu_count())
        print(g['memory_high_gb'], g['cpu_quota'], g['jobs'])
        return
    stage = int(x.stage)
    source = Path(os.environ.get('AOSP_DIR') or Path(__file__).resolve().parent.parent / 'build/aosp')
    errors = check(mem, swap, free, {c for t in TOOLS.values() for c in t if shutil.which(c)}, stage,
                   (source / 'build/envsetup.sh').exists())
    print(f'RAM {mem:.0f} GB, swap {swap:.0f} GB, free disk {free:.0f} GB, {os.cpu_count()} CPU threads')
    print('\n'.join('- ' + e for e in errors) if errors else f'READY for stage {stage}.')
    if stage == 2 and advice(mem, free, os.cpu_count()):
        print('It will be slower than recommended. Recommended: ' + ', '.join(advice(mem, free, os.cpu_count())) + '.')
    sys.exit(bool(errors))


if __name__ == '__main__':
    main()
