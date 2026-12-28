import tempfile, unittest
from pathlib import Path
import fake, superimg
R = 64 * 1024


class T(unittest.TestCase):
    def setUp(s):
        t = tempfile.TemporaryDirectory(); s.addCleanup(t.cleanup); s.d = Path(t.name)
        s.parts = {'system_a': (b'OLD' * 5000, R), 'vendor_a': (b'VENDOR' * 3000, R)}
        s.n = s.d / 'sys.img'; s.n.write_bytes(b'N' * 4096 + bytes(8192) + b'M' * 4096)

    def data(s, p, name):
        with superimg.Image(p) as im:
            return b''.join(im.read_at(a, n) for a, n in superimg.read(p).parts[name].extents)

    def test_reads_fake_super(s):
        for sparse in (True, False):
            p = superimg.read(fake.make_super(s.d / 's', s.parts, sparse))
            s.assertEqual({k: v.size for k, v in p.parts.items()}, {'system_a': R, 'vendor_a': R})
            s.assertEqual(p.parts['system_a'].group, 'main_a'); s.assertIn('main_a', p.groups)
            s.assertEqual(s.data(s.d / 's', 'vendor_a'), (b'VENDOR' * 3000).ljust(R, b'\0'))

    def test_replace_only_system(s):
        for sparse in (True, False):
            a, b = fake.make_super(s.d / 'a', s.parts, sparse), s.d / 'b'
            superimg.replace(a, 'system_a', s.n, b)
            s.assertEqual(s.data(b, 'system_a'), s.n.read_bytes().ljust(R, b'\0'))
            s.assertEqual(s.data(b, 'vendor_a'), s.data(a, 'vendor_a'))

    def test_too_big(s):
        a = fake.make_super(s.d / 'a', s.parts); s.n.write_bytes(b'x' * (R + 4096))
        with s.assertRaisesRegex(superimg.SuperError, 'MiB'): superimg.replace(a, 'system_a', s.n, s.d / 'b')
        s.assertEqual({x.name for x in s.d.iterdir()}, {'a', 'sys.img'})

    def test_split_extents_refused(s):
        a = fake.make_super(s.d / 'a', s.parts, split='system_a')
        with s.assertRaisesRegex(superimg.SuperError, 'extents'): superimg.replace(a, 'system_a', s.n, s.d / 'b')

    def test_bad_table(s):
        a = fake.make_super(s.d / 'a', s.parts, False)
        d = bytearray(a.read_bytes()); d[12288 + 130] ^= 1; a.write_bytes(d)
        with s.assertRaises(superimg.SuperError): superimg.read(a)


if __name__ == '__main__': unittest.main()
