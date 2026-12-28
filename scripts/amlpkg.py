#!/usr/bin/env python3
"""Read, check and edit Amlogic flashing packages (USB Burning Tool, version 2).

  amlpkg.py info    package.img            list the parts inside
  amlpkg.py verify  package.img            check size, CRC and the sha1 of every part
  amlpkg.py extract package.img outdir     split the parts into files
"""
import argparse
import hashlib
import os
import struct
import sys
import zlib
from dataclasses import dataclass
from pathlib import Path

MAGIC, HEAD, ROW, CHUNK = 0x27b51956, 64, 576, 1 << 24


class PackageError(Exception):
    pass


@dataclass
class Item:
    main: str
    sub: str
    offset: int
    size: int
    rest: bytes = b''  # rest of the table row, kept for comparison


@dataclass
class Package:
    path: Path
    crc: int
    size: int
    align: int
    items: list

    def find(self, main, sub):
        return next((i for i in self.items if (i.main, i.sub) == (main, sub)), None)


def _text(b):
    try:
        return b.split(b'\0')[0].decode()
    except UnicodeDecodeError:
        raise PackageError('The name table in the package is damaged.') from None


def read(path):
    path = Path(path)
    with open(path, 'rb') as f:
        h = f.read(HEAD)
        if len(h) < HEAD:
            raise PackageError(f'{path.name}: file is too short, not an Amlogic flashing package.')
        crc, ver, magic, size, align, n = struct.unpack('<IIIQII', h[:28])
        if magic != MAGIC:
            raise PackageError(f'{path.name}: not an Amlogic flashing package (USB Burning Tool).')
        if ver != 2:
            raise PackageError(f'{path.name}: Amlogic package version {ver}; this tool only reads version 2.')
        table = f.read(ROW * n) if n < 4096 else b''
        if not n or len(table) < ROW * n:
            raise PackageError(f'{path.name}: the item table is missing or damaged.')
    items = []
    for i in range(n):
        r = table[ROW * i:ROW * (i + 1)]
        off, sz = struct.unpack('<QQ', r[16:32])
        items.append(Item(_text(r[32:288]), _text(r[288:544]), off, sz, r[:16] + r[32:]))
    return Package(path, crc, size, align or 1, items)


def _pieces(f, off, size):
    f.seek(off)
    while size:
        b = f.read(min(size, CHUNK))
        if not b:
            raise PackageError('The file is cut off at the end.')
        yield b
        size -= len(b)


def sha1_of(f, off, size):
    h = hashlib.sha1()
    for b in _pieces(f, off, size):
        h.update(b)
    return h.hexdigest()


def _crc(f, end):
    z = 0
    for b in _pieces(f, 4, end - 4):
        z = zlib.crc32(b, z)
    return z ^ 0xffffffff


def verify(path):
    """List of problems; empty means it passed."""
    try:
        p = read(path)
    except PackageError as e:
        return [str(e)]
    real = os.path.getsize(path)
    if real != p.size:
        return [f'The size is wrong: the package says {p.size} bytes, the file has {real}. The download may be incomplete.']
    bad = [i.sub for i in p.items if i.offset + i.size > real]
    if bad:
        return ['Items outside the file: ' + ', '.join(bad)]
    errors = []
    with open(path, 'rb') as f:
        if _crc(f, real) != p.crc:
            errors.append('The package CRC is wrong: the file is damaged.')
        for i in p.items:
            v = p.find('VERIFY', i.sub) if i.main == 'PARTITION' else None
            if v:
                f.seek(v.offset)
                want = f.read(v.size)
                if want[:8] != b'sha1sum ' or want[8:48].decode('ascii', 'replace') != sha1_of(f, i.offset, i.size):
                    errors.append(f'Wrong checksum for partition {i.sub}.')
    return errors


def extract(path, outdir):
    p = read(path)
    names = {}
    for i in p.items:
        name = f'{i.sub}.{i.main}'
        if '/' in name or '\\' in name or name.startswith('.') or name in names:
            raise PackageError(f'Unsafe or duplicate item name: {name!r}')
        names[name] = i
    outdir = Path(outdir)
    outdir.mkdir(parents=True, exist_ok=True)
    with open(path, 'rb') as f:
        for name, i in names.items():
            with open(outdir / name, 'wb') as o:
                for b in _pieces(f, i.offset, i.size):
                    o.write(b)


def replace(src, files, out):
    """Replace partitions in a package; files: {partition: new file}. Everything else stays byte for byte."""
    src, out = Path(src), Path(out)
    if out.exists() and out.samefile(src):
        raise PackageError('The output file must not be the input file.')
    p = read(src)
    new = {}
    for name, file in files.items():
        i = p.find('PARTITION', name)
        if not i:
            raise PackageError(f'The base package has no partition {name}.')
        new[i.offset] = Path(file)
    start = HEAD + ROW * len(p.items)
    offs = sorted({i.offset for i in p.items})
    if offs[0] < start:
        raise PackageError('The item table overlaps the data.')
    tmp = out.with_name(out.name + '.dang-ghi')
    try:
        with open(src, 'rb') as a, open(tmp, 'wb+') as o:
            head = bytearray(b''.join(_pieces(a, 0, start)))
            o.write(head)
            for b in _pieces(a, start, offs[0] - start):
                o.write(b)
            moved = {}
            for off, end in zip(offs, offs[1:] + [p.size]):
                moved[off] = o.tell()
                if off in new:
                    size = os.path.getsize(new[off])
                    with open(new[off], 'rb') as g:
                        for b in _pieces(g, 0, size):
                            o.write(b)
                    o.write(bytes(-size % p.align))
                else:
                    for b in _pieces(a, off, end - off):
                        o.write(b)
            total = o.tell()
            for n, i in enumerate(p.items):
                size = os.path.getsize(new[i.offset]) if i.offset in new else i.size
                struct.pack_into('<QQ', head, HEAD + ROW * n + 16, moved[i.offset], size)
            struct.pack_into('<Q', head, 12, total)
            for name, file in files.items():
                v = p.find('VERIFY', name)
                if v:
                    with open(file, 'rb') as g:
                        digest = sha1_of(g, 0, os.path.getsize(file))
                    o.seek(moved[v.offset])
                    o.write(b'sha1sum ' + digest.encode())
            o.seek(0)
            o.write(head)
            o.flush()
            crc = _crc(o, total)
            o.seek(0)
            o.write(struct.pack('<I', crc))
        os.replace(tmp, out)
    finally:
        tmp.unlink(missing_ok=True)


def main():
    a = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    a.add_argument('command', choices=['info', 'verify', 'extract'])
    a.add_argument('package')
    a.add_argument('outdir', nargs='?')
    x = a.parse_args()
    if x.command == 'extract' and not x.outdir:
        a.error('extract needs an output directory')
    try:
        if x.command == 'info':
            for i in read(x.package).items:
                print(f'{i.main:10} {i.sub:24} {i.size:>12} byte')
        elif x.command == 'extract':
            extract(x.package, x.outdir)
            print('Extracted to', x.outdir)
        else:
            errors = verify(x.package)
            print('\n'.join(errors) if errors else 'PASS: the file is intact.')
            sys.exit(bool(errors))
    except (PackageError, OSError) as e:
        sys.exit(f'ERROR: {e}')


if __name__ == '__main__':
    main()
