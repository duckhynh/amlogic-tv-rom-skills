import json, tempfile, unittest
from pathlib import Path
import fake, newdevice

BOX = {'model': 'Demo Box', 'abi': ['armeabi-v7a'], 'kernel_arch': 'armv8l', 'vndk': 30}


class T(unittest.TestCase):
    def setUp(s):
        t = tempfile.TemporaryDirectory(); s.addCleanup(t.cleanup); s.d = Path(t.name) / 'device'

    def test_makes_tree(s):
        lunch = newdevice.make('demo-box', BOX, 'bp2a', s.d)
        s.assertEqual(lunch, 'tv_demo_box-bp2a-userdebug')
        text = ''.join(p.read_text() for p in s.d.rglob('*') if p.is_file())
        s.assertNotIn('@', text.replace('$@', '')); s.assertIn('PRODUCT_EXTRA_VNDK_VERSIONS := 30', text)
        s.assertIn(lunch, (s.d / 'AndroidProducts.mk').read_text())
        s.assertTrue((s.d / 'tv_demo_box.mk').exists()); s.assertTrue((s.d / 'demo_box_tv/BoardConfig.mk').exists())

    def test_follows_the_box(s):
        newdevice.make('a', BOX, 'bp2a', s.d / '32')
        newdevice.make('a', {**BOX, 'abi': ['arm64-v8a', 'armeabi-v7a'], 'kernel_arch': 'aarch64', 'vndk': 31}, 'bp2a', s.d / '64')
        a, b = (((s.d / n / 'tv_a.mk').read_text(), (s.d / n / 'a_tv/BoardConfig.mk').read_text()) for n in ('32', '64'))
        s.assertNotIn('core_64_bit', a[0]); s.assertIn('board/generic/BoardConfig.mk', a[1])
        s.assertIn('core_64_bit.mk', b[0]); s.assertIn('board/generic_arm64/BoardConfig.mk', b[1])
        s.assertIn('PRODUCT_EXTRA_VNDK_VERSIONS := 31', b[0])

    def test_refuses_unknown(s):
        for b in ({**BOX, 'vndk': None}, {**BOX, 'abi': None}, {**BOX, 'kernel_arch': 'armv7l'}, {**BOX, 'abi': ['arm64-v8a']}):
            with s.assertRaises(newdevice.DeviceError): newdevice.make('x', b, 'bp2a', s.d)
        s.assertFalse(s.d.exists())

    def test_never_overwrites(s):
        newdevice.make('x', BOX, 'bp2a', s.d)
        with s.assertRaises(newdevice.DeviceError): newdevice.make('x', BOX, 'bp2a', s.d)


if __name__ == '__main__': unittest.main()
