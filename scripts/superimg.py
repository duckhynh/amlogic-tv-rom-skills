#!/usr/bin/env python3
"""Read a super image (dynamic partitions) and replace one partition inside it.

  superimg.py info super.img       list partitions and sizes; sparse or raw
"""
import argparse
import hashlib
import os
import struct
import sys
from bisect import bisect_right
from dataclasses import dataclass
from pathlib import Path

BS, SPARSE = 4096, 0xed26ff3a
RAW, FILL, SKIP, CRC = 0xcac1, 0xcac2, 0xcac3, 0xcac4


class SuperError(Exception):
    pass


@dataclass
class Part:
    name: str
    group: str
    size: int
    extents: list  # [(offset, bytes)]


@dataclass
class Super:
    parts: dict
    groups: dict
    size: int


class Image:
    """Read the real content of a sparse/raw image, possibly inside another file."""

    def __init__(self, path, offset=0, size=None):
        self.f, self.base = open(path, 'rb'), offset
        self.sparse, self.chunks = False, []
        real = os.path.getsize(path) - offset if size is None else size
        self.f.seek(offset)
        h = self.f.read(28)
        if len(h) == 28 and struct.unpack('<I', h[:4])[0] == SPARSE:
            _, _, _, hl, cl, bs, blocks, n, _ = struct.unpack('<IHHHHIIII', h)
            if bs != BS or cl != 12:
                raise SuperError(f'The sparse image uses {bs}-byte blocks; this tool only reads 4096-byte blocks.')
            self.sparse, self.head, pos, at = True, h, offset + hl, 0
            for _ in range(n):
                self.f.seek(pos)
                c = self.f.read(12)
                if len(c) < 12:
                    raise SuperError('The sparse image is incomplete.')
                kind, _, k, total = struct.unpack('<HHII', c)
                body = {RAW: k * BS, FILL: 4, SKIP: 0, CRC: 4}.get(kind)
                if body is None or total != body + 12:
                    raise SuperError('The sparse image has an unknown chunk type.')
                if kind != CRC:
                    self.chunks.append((kind, k, at, pos + 12))
                    at += k
                pos += total
            if at != blocks or pos > offset + real:
                raise SuperError('The sparse image is incomplete.')
            self.size = blocks * BS
        else:
            if real % BS:
                raise SuperError('The image size is not a multiple of 4096 bytes.')
            self.size = real
            self.chunks = [(RAW, real // BS, 0, offset)]
        self.starts = [c[2] for c in self.chunks]

    def __enter__(self):
        return self

    def __exit__(self, *_):
        self.f.close()

    def spans(self, lo, hi):
        """Chunks (type, offset, bytes, position in file) covering [lo, hi)."""
        i = max(bisect_right(self.starts, lo // BS) - 1, 0)
        for kind, k, at, pos in self.chunks[i:]:
            s, e = max(at * BS, lo), min((at + k) * BS, hi)
            if at * BS >= hi:
                break
            if s < e:
                yield kind, s, e - s, pos + (s - at * BS if kind == RAW else 0)

    def pieces(self, lo, hi):
        for kind, _, n, pos in self.spans(lo, hi):
            self.f.seek(pos)
            fill = self.f.read(4) if kind == FILL else bytes(4)
            if kind == RAW:
                self.f.seek(pos)
            while n:
                k = min(n, 1 << 24)
                b = self.f.read(k) if kind == RAW else (fill * (k // 4 + 1))[:k]
                if len(b) < k:
                    raise SuperError('The image is incomplete.')
                yield b
                n -= k

    def read_at(self, pos, n):
        if pos + n > self.size:
            raise SuperError('The super image is incomplete.')
        return b''.join(self.pieces(pos, pos + n))

    def digest(self, lo, hi):
        h = hashlib.sha1()
        for b in self.pieces(lo, hi):
            h.update(b)
        return h.hexdigest()


def _name(b):
    return b.split(b'\0')[0].decode('ascii', 'replace')


def _parse(im):
    if im.size < 1 << 16 or im.read_at(4096, 4) != struct.pack('<I', 0x616c4467):
        raise SuperError('Not a super image (dynamic partitions).')
    h = im.read_at(12288, 128)
    magic, major, _, hsize = struct.unpack('<IHHI', h[:12])
    tsize = struct.unpack('<I', h[44:48])[0]
    if magic != 0x414c5030 or major != 10 or tsize > 1 << 20:
        raise SuperError('The partition table in super has an unknown format.')
    t = im.read_at(12288 + hsize, tsize)
    if hashlib.sha256(t).digest() != h[48:80]:
        raise SuperError('The partition table in super is damaged (wrong checksum).')

    def rows(i, fmt):
        off, n, size = struct.unpack('<III', h[80 + 12 * i:92 + 12 * i])
        k = struct.calcsize(fmt)
        return [struct.unpack(fmt, t[off + j * size:off + j * size + k]) for j in range(n)]
    ext, groups = rows(1, '<QIQI'), rows(2, '<36sIQ')
    names = [_name(g[0]) for g in groups]
    parts = {}
    for name, _, first, n, g in rows(0, '<36sIIII'):
        es = ext[first:first + n]
        if any(e[1] != 0 or e[3] != 0 for e in es):
            raise SuperError(f'Partition {_name(name)} uses an unsupported storage type.')
        es = [(e[2] * 512, e[0] * 512) for e in es]
        parts[_name(name)] = Part(_name(name), names[g], sum(e[1] for e in es), es)
    return Super(parts, {_name(g[0]): g[2] for g in groups}, im.size)


def read(path, offset=0, size=None):
    with Image(path, offset, size) as im:
        return _parse(im)


def target(sup, part, need):
    """(start, end) of the partition; raises if it cannot be replaced safely."""
    p = sup.parts.get(part)
    if not p:
        raise SuperError(f'The super image has no partition {part}.')
    if len(p.extents) != 1:
        raise SuperError(f'{part} is split into {len(p.extents)} extents, which is not supported yet.')
    if need > p.size:
        raise SuperError(f'{part} only has {p.size / 2**20:.1f} MiB, the ROM needs {need / 2**20:.1f} MiB: '
                         f'{(need - p.size) / 2**20:.1f} MiB short.')
    return p.extents[0][0], p.extents[0][0] + p.size


def replace(src, part, img, out, offset=0, size=None):
    out = Path(out)
    tmp = out.with_name(out.name + '.dang-ghi')
    try:
        with Image(src, offset, size) as s, Image(img) as g, open(tmp, 'wb') as o:
            lo, hi = target(_parse(s), part, g.size)
            if lo % BS or hi % BS:
                raise SuperError(f'{part} is not aligned to 4096-byte blocks.')
            (_write_sparse if s.sparse else _write_raw)(s, g, o, lo, hi)
        os.replace(tmp, out)
    finally:
        tmp.unlink(missing_ok=True)


def _write_raw(s, g, o, lo, hi):
    for im, a, b in ((s, 0, lo), (g, 0, g.size)):
        for x in im.pieces(a, b):
            o.write(x)
    o.write(bytes(BS) * ((hi - lo - g.size) // BS))
    for x in s.pieces(hi, s.size):
        o.write(x)


def _write_sparse(s, g, o, lo, hi):
    most = max((c[1] for c in s.chunks if c[0] == RAW), default=16384)
    plan = []  # [type, blocks, source image, offset]; FILL: 4-byte value instead of the offset

    def keep(a, b):
        for kind, _, n, pos in s.spans(a, b):
            if kind == FILL:
                s.f.seek(pos)
                pos = s.f.read(4)
            plan.append([kind, n // BS, s, pos])
    keep(0, lo)
    zero, run, at = bytes(BS), None, 0
    for piece in g.pieces(0, g.size):
        for i in range(0, len(piece), BS):
            kind = FILL if piece[i:i + BS] == zero else RAW
            if run and run[0] == kind and (kind == FILL or run[1] < most):
                run[1] += 1
            else:
                run = [kind, 1, None if kind == FILL else g, bytes(4) if kind == FILL else at]
                plan.append(run)
            at += BS
    if hi - lo > g.size:
        plan.append([FILL, (hi - lo - g.size) // BS, None, bytes(4)])
    keep(hi, s.size)
    h = struct.unpack('<IHHHHIIII', s.head)
    o.write(struct.pack('<IHHHHIIII', *h[:3], 28, 12, BS, h[6], len(plan), 0))
    for kind, n, im, pos in plan:
        body = n * BS if kind == RAW else 4 if kind == FILL else 0
        o.write(struct.pack('<HHII', kind, 0, n, 12 + body))
        if kind == FILL:
            o.write(pos)
        elif kind == RAW and im is s:
            s.f.seek(pos)
            o.write(s.f.read(body))
        elif kind == RAW:
            for x in g.pieces(pos, pos + body):
                o.write(x)


def main():
    a = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    a.add_argument('command', choices=['info'])
    a.add_argument('image')
    x = a.parse_args()
    try:
        s = read(x.image)
    except (SuperError, OSError) as e:
        sys.exit(f'ERROR: {e}')
    for p in s.parts.values():
        print(f'{p.name:20} {p.size / 2**20:8.1f} MiB  {len(p.extents)} extents  group {p.group}')
    print(f'Total super: {s.size / 2**20:.0f} MiB')


if __name__ == '__main__':
    main()
