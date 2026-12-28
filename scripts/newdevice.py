#!/usr/bin/env python3
"""Create an Android TV build configuration for a box from box.json and templates/.

  newdevice.py <box name> <release code> <AOSP source>      for example: newdevice.py my-box bp2a build/aosp
"""
import argparse
import json
import re
import sys
from pathlib import Path
import boxinfo
import compat

TEMPLATES = Path(__file__).resolve().parent.parent / 'templates'


class DeviceError(Exception):
    pass


def make(name, box, release, out):
    """Write the configuration to out and return the lunch name."""
    arch = compat.gsi_arch(box)
    if arch not in ('arm32_binder64', 'arm64') or 'armeabi-v7a' not in box['abi']:
        raise DeviceError(f'There is no template for this box: GSI type {arch or "unknown"}, ABI list {box["abi"]}.')
    if not box['vndk']:
        raise DeviceError('box.json has no VNDK number and it cannot be guessed.')
    out = Path(out)
    if out.exists():
        raise DeviceError(f'{out} already exists; your edited configuration is not overwritten.')
    ident = name.lower().replace('-', '_')
    values = {'ID': ident, 'RELEASE': release, 'VNDK': str(box['vndk']),
              'MODEL': re.sub(r'[^\w .-]', '', box['model'] or name, flags=re.ASCII) + ' ATV'}
    wide = arch == 'arm64'
    values |= {'BOARD': 'generic_arm64' if wide else 'generic',
               'BITS': '64-bit with 32-bit apps' if wide else '32-bit userspace, 64-bit binder',
               'CORE': '$(call inherit-product, $(SRC_TARGET_DIR)/product/core_64_bit.mk)\n' if wide else '',
               'SEPOLICY': '' if wide else 'BOARD_SEPOLICY_DIRS += build/make/target/board/generic_arm64/sepolicy\n'}
    target = {'AndroidProducts.mk': 'AndroidProducts.mk', 'system.prop': 'system.prop',
              'BoardConfig.mk': f'{ident}_tv/BoardConfig.mk', 'product.mk': f'tv_{ident}.mk'}
    for src, dst in target.items():
        text = re.sub('@([A-Z]+)@', lambda m: values[m[1]], (TEMPLATES / src).read_text())
        (out / dst).parent.mkdir(parents=True, exist_ok=True)
        (out / dst).write_text(text)
    return f'tv_{ident}-{release}-userdebug'


def main():
    a = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    a.add_argument('name')
    a.add_argument('release')
    a.add_argument('aosp')
    x = a.parse_args()
    try:
        box = json.loads((boxinfo.box_dir(x.name) / 'box.json').read_text())
        if not (Path(x.aosp) / 'device/phh/treble').is_dir():
            raise DeviceError(f'{x.aosp} does not contain AOSP with TrebleDroid.')
        out = Path(x.aosp) / 'device/box' / x.name.lower().replace('-', '_')
        lunch = make(x.name, box, x.release, out)
    except (DeviceError, boxinfo.BoxError, OSError, ValueError) as e:
        sys.exit(f'ERROR: {e}')
    print(f'Created {out}\nBuild command: scripts/build.sh {x.name} {lunch} systemimage')


if __name__ == '__main__':
    main()
