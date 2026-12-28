import tempfile, unittest
from pathlib import Path
import fake, amlpkg


class T(unittest.TestCase):
    def setUp(s):
        t = tempfile.TemporaryDirectory(); s.addCleanup(t.cleanup)
        s.d = Path(t.name) / 'Tải về'; s.d.mkdir()
        s.parts = {'boot_a': b'BOOT' * 50, 'logo': b'LOGO' * 9 + b'x', 'vendor_boot_a': b'VB' * 77}
        s.p = fake.make_package(s.d / 'a.img', s.parts)

    def test_verify_good(s):
        s.assertEqual(amlpkg.verify(s.p), [])
        s.assertEqual([i.sub for i in amlpkg.read(s.p).items if i.main == 'PARTITION'], list(s.parts))

    def test_verify_truncated(s):
        s.p.write_bytes(s.p.read_bytes()[:-1])
        s.assertIn('size', ' '.join(amlpkg.verify(s.p)))

    def test_verify_bad_sha1(s):
        i = next(x for x in amlpkg.read(s.p).items if (x.main, x.sub) == ('VERIFY', 'logo'))
        d = bytearray(s.p.read_bytes()); d[i.offset + 10] ^= 1; s.p.write_bytes(d); fake.fix_crc(s.p)
        e = amlpkg.verify(s.p)
        s.assertEqual(len(e), 1); s.assertIn('logo', e[0])

    def test_not_amlogic(s):
        for data in (b'', b'PK\3\4' * 100):
            s.p.write_bytes(data)
            with s.assertRaises(amlpkg.PackageError): amlpkg.read(s.p)

    def test_replace_keeps_others(s):
        n = s.d / 'logo mới'; n.write_bytes(b'NEW' * 100)
        o = s.d / 'b.img'; amlpkg.replace(s.p, {'logo': n}, o)
        s.assertEqual(amlpkg.verify(o), [])
        amlpkg.extract(o, s.d / 'x')
        got = {k: (s.d / 'x' / f'{k}.PARTITION').read_bytes() for k in s.parts}
        s.assertEqual(got, {**s.parts, 'logo': b'NEW' * 100})

    def test_replace_unknown_part(s):
        o = s.d / 'b.img'
        with s.assertRaisesRegex(amlpkg.PackageError, 'missing_part'): amlpkg.replace(s.p, {'missing_part': s.p}, o)
        s.assertEqual([x.name for x in s.d.iterdir()], ['a.img'])

    def test_extract_name_traversal(s):
        fake.make_package(s.p, {'../x': b'1'})
        with s.assertRaises(amlpkg.PackageError): amlpkg.extract(s.p, s.d / 'x')
        s.assertFalse((s.d / 'x.PARTITION').exists())


if __name__ == '__main__': unittest.main()
