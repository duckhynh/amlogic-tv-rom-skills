#!/usr/bin/env python3
"""Pack a ROM: use the rescue .img as the base and replace only system.

  packrom.py pack    base.img system.img out.img --box boxes/<name>/box.json [--replace logo=file] [--replace boot_a=file]
  packrom.py compare base.img out.img system.img [--replace ...]    compare with the base
pack checks compatibility and the base first, and keeps the output only if the comparison passes.
"""
import argparse
import hashlib
import json
import os
import re
import shutil
import struct
import subprocess
import sys
from pathlib import Path
import amlpkg
import superimg
from amlpkg import PackageError
from superimg import SuperError

MARK = Path(__file__).resolve().parent.parent / 'build' / 'build-running'
ALLOWED = re.compile(r'(logo|boot|vendor_boot)(_[ab])?')


def building():
    """Is a build really running? Ignores leftovers of a dead build or an earlier boot."""
    try:
        boot, *unit = MARK.read_text().split()
        if boot != Path('/proc/sys/kernel/random/boot_id').read_text().strip():
            return False
    except (OSError, ValueError):
        return False
    return not unit or subprocess.run(['systemctl', '--user', 'is-active', '-q', unit[0]]).returncode == 0


def system_name(sup):
    for n in ('system_a', 'system'):
        if n in sup.parts:
            return n
    raise SuperError('The super image has no system partition.')


def avb_flags(vbmeta):
    """Bit 0: dm-verity off. Bit 1: signature checks off."""
    if vbmeta[:4] != b'AVB0' or len(vbmeta) < 124:
        raise PackageError('The vbmeta partition is not valid AVB data.')
    return struct.unpack('>I', vbmeta[120:124])[0]


def _super(p):
    i = p.find('PARTITION', 'super')
    if not i:
        raise PackageError('This package has no super partition (the box does not use dynamic partitions).')
    return i


def _check_extra(extra):
    for n in extra:
        if not ALLOWED.fullmatch(n):
            raise PackageError(f'Not allowed to replace {n}: only logo, boot and vendor_boot may be replaced.')


def check_system(path):
    """system.img must be a complete ext4 or EROFS image, or the box will not boot."""
    try:
        with superimg.Image(path) as g:
            h, size = (g.read_at(1024, 128) if g.size >= 4096 else bytes(128)), g.size
    except SuperError as e:
        raise PackageError(f'Cannot read the system file: {e}') from None
    if h[56:58] == b'\x53\xef':
        need = struct.unpack('<I', h[4:8])[0] << (10 + min(struct.unpack('<I', h[24:28])[0], 6))
    elif h[:4] == struct.pack('<I', 0xe0f5e1e2):
        need = struct.unpack('<I', h[36:40])[0] << min(h[12], 16)
    else:
        raise PackageError('The system file is not an ext4/EROFS system image. If it is .xz, unpack it first.')
    if not need or need > size:
        raise PackageError(f'The system file is incomplete: {need / 2**20:.1f} MiB needed, only {size / 2**20:.1f} MiB present.')


def check_box(box_json, stock, agreed=False):
    import compat
    try:
        box = json.loads(Path(box_json).read_text())
    except ValueError:
        raise PackageError(f'{box_json} is damaged; run boxinfo.py again.') from None
    level, why = compat.judge(box, compat.inspect_image(stock))
    why = '\n- '.join(['', *why])
    if level == 'UNSURE' and not agreed:
        raise PackageError('UNSURE whether this fits the box:' + why + '\nIf the user understands and accepts every point, add --accept-risks.')
    if level not in ('CAN_TRY', 'UNSURE'):
        raise PackageError('Refusing to pack for this box:' + why)


def pack(stock, system, out, extra={}):
    _check_extra(extra)
    out = Path(out)
    if out.exists():
        raise PackageError(f'{out} already exists. Choose another name; this tool never overwrites.')
    if building():
        raise PackageError('A build is running. Wait for it to finish; packing at the same time can freeze the computer.')
    check_system(system)
    errors = amlpkg.verify(stock)
    if errors:
        raise PackageError('The base file cannot be used: ' + ' '.join(errors))
    p = amlpkg.read(stock)
    s = _super(p)
    sup = superimg.read(stock, s.offset, s.size)
    need = 2 * (p.size + os.path.getsize(system))
    free = shutil.disk_usage(out.parent).free
    if free < need:
        raise PackageError(f'{free / 2**30:.1f} GB of disk free; packing needs about {need / 2**30:.1f} GB.')
    tmp, part = out.with_name(out.name + '.super'), out.with_name(out.name + '.unverified')
    try:
        superimg.replace(stock, system_name(sup), system, tmp, s.offset, s.size)
        amlpkg.replace(stock, {'super': tmp, **extra}, part)
        tmp.unlink()
        errors = compare(stock, part, system, extra)
        if errors:
            raise PackageError('FAIL: the comparison found problems, the output was discarded: ' + ' '.join(errors))
        os.replace(part, out)
    finally:
        tmp.unlink(missing_ok=True)
        part.unlink(missing_ok=True)


def compare(stock, new, system, extra={}):
    """List of unwanted differences; empty means it passed."""
    _check_extra(extra)
    errors = amlpkg.verify(new)
    if errors:
        return errors
    a, b = amlpkg.read(stock), amlpkg.read(new)
    if a.align != b.align or [(i.main, i.sub, i.rest) for i in a.items] != [(i.main, i.sub, i.rest) for i in b.items]:
        return ['The item list differs from the base.']
    changed = {'super', *extra}
    with open(stock, 'rb') as fa, open(new, 'rb') as fb:
        for i, j in zip(a.items, b.items):
            if i.sub in changed and i.main == 'VERIFY':
                continue
            got = amlpkg.sha1_of(fb, j.offset, j.size)
            if i.main == 'PARTITION' and i.sub in extra:
                with open(extra[i.sub], 'rb') as g:
                    want = amlpkg.sha1_of(g, 0, os.path.getsize(extra[i.sub]))
            elif i.main == 'PARTITION' and i.sub == 'super':
                continue
            else:
                want = amlpkg.sha1_of(fa, i.offset, i.size)
            if got != want:
                errors.append(f'{i.sub} ({i.main}) is not what was expected.')
    i, j = _super(a), _super(b)
    with superimg.Image(stock, i.offset, i.size) as x, superimg.Image(new, j.offset, j.size) as y, \
            superimg.Image(system) as g:
        if x.size != y.size:
            return errors + ['The super size differs from the base.']
        sup = superimg._parse(x)
        name = system_name(sup)
        lo, hi = superimg.target(sup, name, g.size)
        if y.digest(lo, lo + g.size) != g.digest(0, g.size):
            errors.append(f'{name} in the package differs from system.img.')
        if any(b.strip(b'\0') for b in y.pieces(lo + g.size, hi)):
            errors.append(f'The space after {name} is not clean.')
        before = len(errors)
        for n, q in sup.parts.items():
            if n != name and any(x.digest(o, o + k) != y.digest(o, o + k) for o, k in q.extents):
                errors.append(f'{n} inside super was changed from the base.')
        if len(errors) == before and any(x.digest(*r) != y.digest(*r) for r in ((0, lo), (hi, x.size))):
            errors.append('Another area of super was changed from the base.')
    return errors


def main():
    a = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    a.add_argument('command', choices=['pack', 'compare'])
    a.add_argument('base')
    a.add_argument('second', help='pack: system.img; compare: output file')
    a.add_argument('third', help='pack: output file; compare: system.img')
    a.add_argument('--replace', action='append', default=[], metavar='NAME=FILE')
    a.add_argument('--box', help='box.json of the box to flash (required for pack)')
    a.add_argument('--accept-risks', action='store_true', help='the user has accepted every UNSURE point')
    x = a.parse_args()
    if x.command == 'pack' and not x.box:
        a.error('pack needs --box boxes/<name>/box.json')
    if any('=' not in t for t in x.replace):
        a.error('--replace must look like name=file')
    extra = dict(t.split('=', 1) for t in x.replace)
    system, out = (x.second, x.third) if x.command == 'pack' else (x.third, x.second)
    try:
        if x.command == 'pack':
            check_box(x.box, x.base, x.accept_risks)
            pack(x.base, system, out, extra)
        errors = [] if x.command == 'pack' else compare(x.base, out, system, extra)
        if errors:
            sys.exit('FAIL, do not flash this file:\n' + '\n'.join(errors))
        h = hashlib.sha256()
        with open(out, 'rb') as f:
            for b in iter(lambda: f.read(1 << 24), b''):
                h.update(b)
        print('PASS: apart from the parts you chose to replace, everything matches the base.\nsha256', h.hexdigest())
    except (PackageError, SuperError, OSError) as e:
        sys.exit(f'ERROR: {e}')


if __name__ == '__main__':
    main()
