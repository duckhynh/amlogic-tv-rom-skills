"""Make small fake Amlogic packages and super images for the tests."""
import hashlib, struct, sys, zlib
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent / 'scripts'))
BS = 4096


def fix_crc(path):
    d = bytearray(Path(path).read_bytes())
    struct.pack_into('<I', d, 0, zlib.crc32(d[4:]) ^ 0xffffffff)
    Path(path).write_bytes(d)


def ext4(data, blocks=None):
    """Data with a valid ext4 header; blocks: block count the filesystem claims."""
    d = bytearray(2048) + data
    d += bytes(-len(d) % BS)
    struct.pack_into('<I', d, 1024 + 4, blocks or len(d) // BS)
    struct.pack_into('<I', d, 1024 + 24, 2)
    struct.pack_into('<H', d, 1024 + 56, 0xef53)
    return bytes(d)


def make_package(path, parts, verify=True, extra=()):
    """parts: partition -> data. extra: more items (main, sub, data)."""
    items = []
    for n, d in parts.items():
        items.append(('PARTITION', n, d))
        if verify:
            items.append(('VERIFY', n, b'sha1sum ' + hashlib.sha1(d).hexdigest().encode()))
    items += list(extra)
    off = 64 + 576 * len(items)
    table = body = b''
    for i, (m, s, d) in enumerate(items):
        table += struct.pack('<IIQQQ256s256sIHH24x', i, 0, 0, off, len(d), m.encode(), s.encode(), 0, 0, 0)
        d += bytes(-len(d) % 4)
        body += d
        off += len(d)
    h = struct.pack('<IIIQII', 0, 2, 0x27b51956, off, 4, len(items)).ljust(64, b'\0')
    Path(path).write_bytes(h + table + body)
    fix_crc(path)
    return path


def make_super(path, parts, sparse=True, split=None):
    """parts: name -> (data, bytes reserved). split: partition stored in two extents."""
    ext, pt, data, sec = b'', b'', {}, 2048
    ne = 0
    for name, (d, room) in parts.items():
        halves = [room // 2, room - room // 2] if name == split else [room]
        pt += struct.pack('<36sIIII', name.encode(), 1, ne, len(halves), 0)
        pos = 0
        for h in halves:
            ext += struct.pack('<QIQI', h // 512, 0, sec, 0)
            data[sec * 512] = d[pos:pos + h].ljust(h, b'\0')
            pos += h
            sec += h // 512 + 8
            ne += 1
    total = sec * 512
    total += -total % BS
    gr = struct.pack('<36sIQ', b'main_a', 0, total)
    bd = struct.pack('<QIIQ36sI', 2048, BS, 0, total, b'super', 0)
    t = pt + ext + gr + bd
    desc = b''
    o = 0
    for blob, size in ((pt, 52), (ext, 24), (gr, 48), (bd, 64)):
        desc += struct.pack('<III', o, len(blob) // size, size)
        o += len(blob)
    h = bytearray(struct.pack('<IHHI32sI32s', 0x414c5030, 10, 0, 128, bytes(32), len(t), hashlib.sha256(t).digest()) + desc)
    h[12:44] = hashlib.sha256(h).digest()
    img = bytearray(total)
    geo = struct.pack('<II32sIII', 0x616c4467, 52, bytes(32), 65536, 1, BS)
    img[4096:4096 + len(geo)] = geo
    img[12288:12288 + len(h) + len(t)] = bytes(h) + t
    for p, d in data.items():
        img[p:p + len(d)] = d
    if sparse:
        ch = []
        for i in range(0, total, BS):
            b = bytes(img[i:i + BS])
            k = 0xcac2 if b == bytes(BS) else 0xcac1
            if ch and ch[-1][0] == k:
                ch[-1][1] += 1
                ch[-1][2] += b
            else:
                ch.append([k, 1, b])
        out = struct.pack('<IHHHHIIII', 0xed26ff3a, 1, 0, 28, 12, BS, total // BS, len(ch), 0)
        for k, n, b in ch:
            b = b if k == 0xcac1 else bytes(4)
            out += struct.pack('<HHII', k, 0, n, 12 + len(b)) + b
        img = out
    Path(path).write_bytes(img)
    return path
