#!/usr/bin/env python3
"""Read box details over ADB (read only, changes nothing on the box) into boxes/<name>/box.json.

  boxinfo.py --name my-box --serial 192.0.2.10:5555
"""
import argparse
import json
import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


class BoxError(Exception):
    pass


def box_dir(name):
    if not re.fullmatch(r'[A-Za-z0-9][A-Za-z0-9_-]*', name):
        raise BoxError('Box names may only use a-z, 0-9 and hyphens, for example: my-box')
    return ROOT / 'boxes' / name


def pick(devices, serial):
    """Pick the device from `adb devices` output; never guess."""
    found = dict(l.split('\t')[:2] for l in devices.splitlines() if '\t' in l)
    if not found:
        raise BoxError('No box found. Turn on USB or network debugging in Developer options, then run: adb connect <IP>:5555')
    if serial is None:
        raise BoxError('Name the box with --serial. Connected now: ' + ', '.join(found))
    state = found.get(serial)
    if state == 'unauthorized':
        raise BoxError('The box has not allowed this computer. Look at the TV, choose "Always allow" and OK, then run this again.')
    if state != 'device':
        raise BoxError(f'{serial} is not ready ({state or "not found"}).')
    return serial


def save(path, box):
    """Write box.json; never overwrite the data of another device."""
    path = Path(path)
    if path.exists():
        old = json.loads(path.read_text())
        if (old.get('model'), old.get('dt_id')) != (box.get('model'), box.get('dt_id')):
            raise BoxError(f'{path} belongs to another device ({old.get("model")}); the one just read is {box.get("model")}. Check --serial or use another name.')
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(box, ensure_ascii=False, indent=2) + '\n')


def _vendor(value):
    """Chip maker from ro.board.platform when the device tree is unreadable; None if unknown."""
    v = (value or '').lower()
    return next((name for r, name in ((r'rk\d', 'rockchip'), (r'sun\d', 'allwinner'), (r'mt\d', 'mediatek'), (r'hi\d', 'hisilicon'),
                                      (r'(aml|amlogic|meson)', 'amlogic')) if re.match(r, v)), None)


def collect(sh):
    """sh(command) -> printed text. Anything unreadable becomes None, never a guess."""
    prop = dict(re.findall(r'^\[(.+?)\]: \[(.*?)\]\r?$', sh('getprop'), re.M))

    def get(*names):
        return next((prop[n] for n in names if prop.get(n)), None)

    def num(v):
        return int(v) if v and re.fullmatch(r'\d+', v.strip()) else None

    def flag(v):
        return None if v is None else v in ('true', '1')

    def tree(name):
        t = sh(f'cat /proc/device-tree/{name}')
        return [] if 'cat:' in t or 'denied' in t else [x.strip() for x in t.split('\0') if x.strip()]
    compatible = [re.split(r',\s*', x, maxsplit=1) for x in tree('compatible') if ',' in x]
    vendors = [c[0].lower() for c in compatible]
    platform = 'amlogic' if 'amlogic' in vendors else vendors[-1] if vendors else (
        _vendor(get('ro.board.platform')) or _vendor(get('ro.hardware')))
    soc = next((c[1].lower() for c in compatible if c[0].lower() == platform), None)
    mem = re.search(r'MemTotal:\s+(\d+) kB', sh('cat /proc/meminfo'))
    arch = sh('uname -m').strip()
    abi = get('ro.product.cpu.abilist')
    return {
        'model': get('ro.product.model', 'ro.product.vendor.model'), 'soc': soc, 'platform': platform,
        'dt_id': next(iter(tree('amlogic-dt-id')), None),
        'android': get('ro.build.version.release'), 'sdk': num(get('ro.build.version.sdk')),
        'treble': flag(get('ro.treble.enabled')), 'vndk': num(get('ro.vndk.version', 'ro.vendor.vndk.version')),
        'abi': abi.split(',') if abi else None,
        'kernel_arch': arch if re.fullmatch(r'aarch64|armv\d\w*', arch) else None,
        'ab': flag(get('ro.build.ab_update')), 'dynamic': flag(get('ro.boot.dynamic_partitions')),
        'super_size': num(sh('blockdev --getsize64 /dev/block/by-name/super')),
        'ram_mb': int(mem[1]) // 1024 if mem else None, 'avb_state': get('ro.boot.verifiedbootstate'),
    }


def main():
    a = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    a.add_argument('--name', required=True, help='directory name for the box, for example my-box')
    a.add_argument('--serial', help='address or serial of the box as shown by adb devices')
    x = a.parse_args()

    def adb(*args):
        return subprocess.run(['adb', *args], capture_output=True, text=True, errors='replace', timeout=20).stdout
    try:
        d = box_dir(x.name)
        serial = pick(adb('devices'), x.serial)
        box = collect(lambda c: adb('-s', serial, 'shell', c))
    except (BoxError, FileNotFoundError, subprocess.TimeoutExpired) as e:
        sys.exit('ERROR: ' + ('adb is not installed.' if isinstance(e, FileNotFoundError) else
                            'The box does not answer.' if isinstance(e, subprocess.TimeoutExpired) else str(e)))
    if box['sdk'] is None:
        sys.exit('ERROR: Connected, but could not read anything. Try again.')
    try:
        save(d / 'box.json', box)
    except BoxError as e:
        sys.exit(f'ERROR: {e}')
    print(json.dumps(box, ensure_ascii=False, indent=2))
    print(f'Wrote {d / "box.json"}. A null value could not be read.\nAsk the user: is {box["model"]} really the box to work on?')


if __name__ == '__main__':
    main()
