#!/usr/bin/env python3
"""Compare a box with its rescue .img and decide whether to go on.

  compat.py boxes/<name>/box.json [rescue.img]

Without a rescue file it only tells whether the box is ruled out already.
Exit code: 0 CAN_TRY, 1 UNSURE, 2 DO_NOT_PROCEED, 3 NEEDS_IMG, 4 error.
"""
import argparse
import json
import re
import struct
import sys
import zlib
from pathlib import Path
import amlpkg
import packrom
import superimg

LEVELS = {'CAN_TRY': 'OK TO TRY', 'UNSURE': 'UNSURE', 'DO_NOT_PROCEED': 'DO NOT PROCEED',
          'NEEDS_IMG': 'NOTHING RULES THE BOX OUT YET, BUT THE RESCUE .IMG IS MISSING'}


def _dt_ids(d):
    """Read amlogic-dt-id from every device tree in the data."""
    if d[:2] == b'\x1f\x8b':
        d = zlib.decompressobj(31).decompress(d, 1 << 26)
    ids, at = [], d.find(b'\xd0\x0d\xfe\xed')
    while at >= 0:
        try:
            _, total, st, names = struct.unpack('>4I', d[at:at + 16])
            pos = at + st
            while pos < at + total:
                tok = struct.unpack('>I', d[pos:pos + 4])[0]
                pos += 4
                if tok == 1:
                    pos = d.index(b'\0', pos) + 1
                    pos += -(pos - at) % 4
                elif tok == 3:
                    n, name = struct.unpack('>II', d[pos:pos + 8])
                    if d[at + names + name:].startswith(b'amlogic-dt-id\0'):
                        ids.append(d[pos + 8:pos + 8 + n].split(b'\0')[0].decode('ascii', 'replace'))
                    pos += 8 + n + -n % 4
                elif tok == 9:
                    break
        except (struct.error, ValueError):
            pass
        at = d.find(b'\xd0\x0d\xfe\xed', at + 4)
    return sorted(set(ids))


def inspect_image(path):
    g = {'soc': None, 'dt_ids': [], 'system_size': None, 'system_problem': None, 'avb_disabled': None,
         'errors': amlpkg.verify(path)}
    if g['errors']:
        return g
    p = amlpkg.read(path)

    def data(i):
        with open(path, 'rb') as f:
            f.seek(i.offset)
            return f.read(i.size)
    conf = p.find('conf', 'platform')
    m = conf and re.search(rb'soctype:\s*(\w+)', data(conf))
    g['soc'] = m[1].decode().lower() if m else None
    tree = p.find('PARTITION', '_aml_dtb')
    if tree:
        try:
            g['dt_ids'] = _dt_ids(data(tree))
        except zlib.error:
            pass
    vb = p.find('PARTITION', 'vbmeta_a') or p.find('PARTITION', 'vbmeta')
    try:
        g['avb_disabled'] = bool(packrom.avb_flags(data(vb)) & 2) if vb else None
        s = packrom._super(p)
        sup = superimg.read(path, s.offset, s.size)
        name = packrom.system_name(sup)
        g['system_size'] = sup.parts[name].size
        superimg.target(sup, name, 0)
    except (amlpkg.PackageError, superimg.SuperError) as e:
        g['system_problem'] = str(e)
    return g


def _board(i):
    return re.sub(r'-\d+g$', '', i.lower())


def judge(box, image):
    no, unsure = [], []
    if box['platform'] is None:
        unsure.append('Could not read the chip maker; it is not known whether this is Amlogic.')
    elif box['platform'] != 'amlogic':
        no.append(f'The box uses a {box["platform"]} chip; this kit only supports Amlogic.')
    if box['treble'] is None:
        no.append('The box does not report Treble (ro.treble.enabled is empty). A GSI cannot run without Treble.')
    elif not box['treble']:
        no.append('The box has no Treble, so it cannot run a generic system image (GSI).')
    if box['vndk'] is None or box['vndk'] < 30:
        unsure.append(f'The box VNDK is {box["vndk"] or "unknown"}: old drivers, a new Android may not run.')
    if not box['dynamic']:
        unsure.append('The box does not report dynamic partitions; the packing tool needs a super partition.')
    if box['avb_state'] == 'green':
        unsure.append('The box reports a locked boot state (green); it may refuse a self-built system.')
    missing = 'There is no rescue .img for this exact box yet. Get it before touching the box.'
    if image is None:
        pass
    elif image['errors']:
        no.append('The rescue .img is damaged or not the right kind of file: ' + ' '.join(image['errors']))
    else:
        if image['soc'] and box['soc'] and image['soc'] != box['soc']:
            no.append(f'The .img is for chip {image["soc"]}, the box has chip {box["soc"]}. Do not flash this file.')
        if not image['dt_ids'] or not box['dt_id']:
            unsure.append('Not enough information to compare the box board with the .img. Confirm the board yourself.')
        elif _board(box['dt_id']) not in map(_board, image['dt_ids']):
            no.append(f'The box board is {box["dt_id"]}; the .img only has: {", ".join(image["dt_ids"])}.')
        elif box['dt_id'].lower() not in map(str.lower, image['dt_ids']):
            unsure.append(f'The .img has the right board design but not the RAM variant of this box ({box["dt_id"]}).')
        if image.get('system_problem'):
            unsure.append('This .img cannot be packed yet: ' + image['system_problem'])
        if image['avb_disabled'] is None:
            unsure.append('It is not clear whether the .img enforces boot signature checks (AVB).')
        elif not image['avb_disabled']:
            no.append('The .img enforces boot signature checks (AVB): with a replaced system the box will not boot. This kit cannot turn AVB off.')
    if no:
        return 'DO_NOT_PROCEED', no + unsure + ([missing] if image is None else [])
    if image is None:
        return 'NEEDS_IMG', [missing] + unsure
    if unsure:
        return 'UNSURE', unsure
    return 'CAN_TRY', ['Same chip, same board design, Treble present, rescue file intact.',
                        'Many brands share one board design: the user must confirm that the .img is for this exact box name and version.',
                        'Only a real test shows whether Wi-Fi, Bluetooth and sound work.']


def gsi_arch(box):
    """GSI type to download; None if information is missing."""
    if not box['abi'] or not box['kernel_arch']:
        return None
    if 'arm64-v8a' in box['abi']:
        return 'arm64'
    return 'arm32' if box['kernel_arch'].startswith('armv7') else 'arm32_binder64'


def main():
    a = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    a.add_argument('box')
    a.add_argument('image', nargs='?')
    x = a.parse_args()
    try:
        box = json.loads(Path(x.box).read_text())
        image = inspect_image(x.image) if x.image else None
    except (OSError, ValueError) as e:
        print(f'ERROR: {e}', file=sys.stderr)
        sys.exit(4)
    level, why = judge(box, image)
    print(LEVELS[level])
    print('\n'.join('- ' + w for w in why))
    print('GSI type needed:', gsi_arch(box) or 'unknown')
    if image and image['system_size']:
        print(f'Room for system: {image["system_size"] / 2**20:.0f} MiB')
    sys.exit(list(LEVELS).index(level))


if __name__ == '__main__':
    main()
