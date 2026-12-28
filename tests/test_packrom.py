import struct, tempfile, unittest
from pathlib import Path
import fake, amlpkg, packrom, superimg
R = 64 * 1024


class T(unittest.TestCase):
    def setUp(s):
        t = tempfile.TemporaryDirectory(); s.addCleanup(t.cleanup); s.d = Path(t.name)
        packrom.MARK = s.d / 'build-running'
        s.stock = s.mk('stock.img', b'VENDOR'); s.sys = s.d / 'system.img'; s.sys.write_bytes(fake.ext4(b'NEW!' * 2048))
        s.out = s.d / 'out.img'

    def mk(s, name, vendor, sysname='system_a'):
        sp = fake.make_super(s.d / 'sp', {sysname: (b'OLD' * 5000, R), 'vendor_a': (vendor * 3000, R)})
        d = sp.read_bytes(); sp.unlink()
        return fake.make_package(s.d / name, {'bootloader': b'BL' * 9, 'super': d, 'logo': b'L' * 40})

    def test_pack_then_compare(s):
        logo = s.d / 'logo'; logo.write_bytes(b'MOI' * 7)
        packrom.pack(s.stock, s.sys, s.out, {'logo': logo})
        s.assertEqual(amlpkg.verify(s.out), [])
        s.assertEqual(packrom.compare(s.stock, s.out, s.sys, {'logo': logo}), [])
        s.assertIn('logo', ' '.join(packrom.compare(s.stock, s.out, s.sys)))

    def test_no_slot_suffix(s):
        k = s.mk('k.img', b'V', 'system')
        packrom.pack(k, s.sys, s.out); s.assertEqual(packrom.compare(k, s.out, s.sys), [])

    def test_compare_catches_changed_vendor(s):
        packrom.pack(s.mk('khac.img', b'VENDOX'), s.sys, s.out)
        s.assertIn('vendor', ' '.join(packrom.compare(s.stock, s.out, s.sys)))

    def test_compare_catches_wrong_system(s):
        packrom.pack(s.stock, s.sys, s.out); s.sys.write_bytes(fake.ext4(b'KHAC' * 2048))
        s.assertIn('system', ' '.join(packrom.compare(s.stock, s.out, s.sys)))

    def test_refuses_broken_stock(s):
        d = bytearray(s.stock.read_bytes()); d[-5] ^= 1; s.stock.write_bytes(d)
        with s.assertRaises(amlpkg.PackageError): packrom.pack(s.stock, s.sys, s.out)
        s.assertFalse(s.out.exists())

    def test_never_touches_bootloader(s):
        f = s.d / 'x'; f.write_bytes(b'1')
        for n in ('bootloader', 'super', '_aml_dtb', 'env'):
            with s.assertRaisesRegex(amlpkg.PackageError, 'Not allowed to replace'): packrom.pack(s.stock, s.sys, s.out, {n: f})

    def test_pack_refuses_during_build(s):
        boot = Path('/proc/sys/kernel/random/boot_id').read_text().strip()
        packrom.MARK.write_text(boot)
        with s.assertRaisesRegex(amlpkg.PackageError, 'build'): packrom.pack(s.stock, s.sys, s.out)
        packrom.MARK.write_text(boot + ' khong-co-build-nay.service'); s.assertFalse(packrom.building())
        packrom.MARK.write_text('lan-khoi-dong-truoc')
        packrom.pack(s.stock, s.sys, s.out); s.assertTrue(s.out.exists())

    def test_refuses_bad_system(s):
        good = fake.ext4(b'NEW!' * 4096)
        for bad in (b'', b'\x5a' * 8192, good[:8192]):
            s.sys.write_bytes(bad)
            with s.assertRaisesRegex(amlpkg.PackageError, 'system'): packrom.pack(s.stock, s.sys, s.out)
        s.assertFalse(s.out.exists())

    def test_never_overwrites(s):
        before = s.sys.read_bytes()
        for o in (s.sys, s.stock):
            with s.assertRaisesRegex(amlpkg.PackageError, 'already exists'): packrom.pack(s.stock, s.sys, o)
        s.assertEqual(s.sys.read_bytes(), before)

    def test_failed_check_leaves_nothing(s):
        old, packrom.compare = packrom.compare, lambda *a: ['damaged']
        try:
            with s.assertRaisesRegex(amlpkg.PackageError, 'damaged'): packrom.pack(s.stock, s.sys, s.out)
        finally: packrom.compare = old
        s.assertEqual({x.name for x in s.d.iterdir()}, {'stock.img', 'system.img'})

    def test_compare_strict(s):
        packrom.pack(s.stock, s.sys, s.out)
        with s.assertRaisesRegex(amlpkg.PackageError, 'Not allowed to replace'): packrom.compare(s.stock, s.out, s.sys, {'bootloader': s.sys})
        d = bytearray(s.out.read_bytes()); d[64 + 4] ^= 1; s.out.write_bytes(d); fake.fix_crc(s.out)
        s.assertTrue(packrom.compare(s.stock, s.out, s.sys))

    def test_box_gate(s):
        import json, compat
        b = s.d / 'box.json'; b.write_text(json.dumps({}))
        old = compat.judge
        try:
            for level, agreed, ok in (('DO_NOT_PROCEED', True, False), ('UNSURE', False, False), ('UNSURE', True, True), ('CAN_TRY', False, True)):
                compat.judge = lambda *a: (level, ['reason'])
                if ok: packrom.check_box(b, s.stock, agreed)
                else:
                    with s.assertRaisesRegex(amlpkg.PackageError, 'reason'): packrom.check_box(b, s.stock, agreed)
        finally: compat.judge = old

    def test_avb_flags(s):
        v = bytearray(b'AVB0' + bytes(300)); struct.pack_into('>I', v, 120, 2)
        s.assertEqual(packrom.avb_flags(bytes(v)), 2)
        with s.assertRaises(amlpkg.PackageError): packrom.avb_flags(b'XXXX' + bytes(300))


if __name__ == '__main__': unittest.main()
