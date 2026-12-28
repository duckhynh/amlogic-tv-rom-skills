import json, tempfile, unittest
from pathlib import Path
import fake, boxinfo

SAMPLE = {'getprop': '\n'.join(f'[{k}]: [{v}]' for k, v in {
    'ro.product.model': 'Demo Box', 'ro.hardware': 'a1', 'ro.build.version.release': '11', 'ro.build.version.sdk': '30',
    'ro.treble.enabled': 'true', 'ro.vndk.version': '30', 'ro.product.cpu.abilist': 'armeabi-v7a,armeabi', 'ro.build.ab_update': 'true',
    'ro.boot.dynamic_partitions': 'true', 'ro.boot.verifiedbootstate': 'orange'}.items()),
    'uname -m': 'armv8l\n', 'cat /proc/meminfo': 'MemTotal:        3984588 kB\nMemFree: 1 kB\n',
    'cat /proc/device-tree/compatible': 'amlogic, s4\0', 'cat /proc/device-tree/amlogic-dt-id': 's4_demo_a1-4g\0',
    'blockdev --getsize64 /dev/block/by-name/super': '2415919104\n'}
D = 'List of devices attached\n'


class T(unittest.TestCase):
    def test_all_values(s):
        b = boxinfo.collect(lambda c: SAMPLE.get(c, ''))
        s.assertEqual(b, {'model': 'Demo Box', 'soc': 's4', 'platform': 'amlogic', 'dt_id': 's4_demo_a1-4g', 'android': '11', 'sdk': 30,
            'treble': True, 'vndk': 30, 'abi': ['armeabi-v7a', 'armeabi'], 'kernel_arch': 'armv8l', 'ab': True, 'dynamic': True,
            'super_size': 2415919104, 'ram_mb': 3891, 'avb_state': 'orange'})

    def test_missing_is_null(s):
        b = boxinfo.collect(lambda c: 'cat: No such file or directory' if 'cat' in c else '')
        s.assertEqual({k: v for k, v in b.items() if v is not None}, {})

    def test_other_chip(s):
        s.assertEqual(boxinfo.collect(lambda c: 'rockchip,rk3528-box\0rockchip,rk3528\0' if 'compatible' in c else '')['platform'], 'rockchip')

    def test_one_device_still_needs_choice(s):
        with s.assertRaisesRegex(boxinfo.BoxError, '--serial'): boxinfo.pick(D + 'R58\tdevice\n', None)

    def test_chip_from_props(s):
        for v, w in (('rk3528', 'rockchip'), ('sun50iw9', 'allwinner'), ('amlogic', 'amlogic'), ('a1', None)):
            s.assertEqual(boxinfo.collect(lambda c: f'[ro.board.platform]: [{v}]' if c == 'getprop' else '')['platform'], w)

    def test_no_overwrite_other_box(s):
        with tempfile.TemporaryDirectory() as t:
            p = Path(t) / 'a' / 'box.json'
            boxinfo.save(p, {'model': 'A', 'dt_id': '1'}); boxinfo.save(p, {'model': 'A', 'dt_id': '1', 'sdk': 30})
            with s.assertRaisesRegex(boxinfo.BoxError, 'another'): boxinfo.save(p, {'model': 'Phone', 'dt_id': None})
            s.assertEqual(json.loads(p.read_text())['sdk'], 30)

    def test_two_devices_need_choice(s):
        o = D + '192.0.2.10:5555\tdevice\nR58\tdevice\n'
        with s.assertRaisesRegex(boxinfo.BoxError, '--serial'): boxinfo.pick(o, None)
        s.assertEqual(boxinfo.pick(o, 'R58'), 'R58')

    def test_unauthorized(s):
        with s.assertRaisesRegex(boxinfo.BoxError, 'TV'): boxinfo.pick(D + 'x\tunauthorized\n', 'x')

    def test_none(s):
        with s.assertRaisesRegex(boxinfo.BoxError, 'debugging'): boxinfo.pick(D, None)

    def test_bad_name(s):
        for n in ('../x', '', 'a/b', '.x'):
            with s.assertRaises(boxinfo.BoxError): boxinfo.box_dir(n)


if __name__ == '__main__': unittest.main()
