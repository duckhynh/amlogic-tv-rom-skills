import gzip, struct, tempfile, unittest
from pathlib import Path
import fake, compat

BOX = {'model': 'Demo Box', 'soc': 's4', 'platform': 'amlogic', 'dt_id': 's4_demo_a1-4g', 'android': '11', 'sdk': 30, 'treble': True, 'vndk': 30,
       'abi': ['armeabi-v7a'], 'kernel_arch': 'armv8l', 'ab': True, 'dynamic': True, 'super_size': 1, 'ram_mb': 3891, 'avb_state': 'orange'}
IMG = {'soc': 's4', 'dt_ids': ['s4_demo_a1-2g', 's4_demo_a1-4g'], 'system_size': 1267490816, 'avb_disabled': True, 'errors': []}


def dtb(ident):
    st = b'amlogic-dt-id\0'
    v = ident.encode() + b'\0'
    body = struct.pack('>I', 1) + bytes(4) + struct.pack('>III', 3, len(v), 0) + v + bytes(-len(v) % 4) + struct.pack('>II', 2, 9)
    return struct.pack('>10I', 0xd00dfeed, 40 + len(body) + len(st), 40, 40 + len(body), 40, 17, 16, 0, len(st), len(body)) + body + st


class T(unittest.TestCase):
    def j(s, want, word='', box={}, img={}):
        level, why = compat.judge({**BOX, **box}, None if img is None else {**IMG, **img})
        s.assertEqual(level, want, why); s.assertIn(word, ' '.join(why)); s.assertTrue(why)

    def test_ok(s): s.j('CAN_TRY')
    def test_other_ram_variant(s): s.j('UNSURE', 'RAM', box={'dt_id': 's4_demo_a1-8g'})

    def test_board_suffix_is_not_ram(s):
        s.j('DO_NOT_PROCEED', 'board', {'dt_id': 'sm1_s905x3-ac213', 'soc': 'sm1'}, {'soc': 'sm1', 'dt_ids': ['sm1_s905x3-ac214']})

    def test_no(s):
        s.j('DO_NOT_PROCEED', 'Amlogic', {'platform': 'rockchip', 'soc': 'rk3528'})
        s.j('DO_NOT_PROCEED', 'Treble', {'treble': False})
        s.j('DO_NOT_PROCEED', 'Treble', {'treble': None})
        s.j('NEEDS_IMG', '.img', img=None)
        s.j('DO_NOT_PROCEED', 'Amlogic', {'platform': 'rockchip'}, None)
        s.j('DO_NOT_PROCEED', 'signature', img={'avb_disabled': False})
        s.j('DO_NOT_PROCEED', 'does not report', {'treble': None})
        s.j('DO_NOT_PROCEED', 'damaged', img={'errors': ['file is damaged']})
        s.j('DO_NOT_PROCEED', 'chip', img={'soc': 'sc2'})
        s.j('DO_NOT_PROCEED', 'board', img={'dt_ids': ['s4_demo_b2-2g']})

    def test_unsure(s):
        s.j('UNSURE', 'dynamic partitions', {'dynamic': None})
        s.j('UNSURE', 'VNDK', {'vndk': 28})
        s.j('UNSURE', 'signature', img={'avb_disabled': None})
        s.j('UNSURE', 'locked', {'avb_state': 'green'})
        s.j('UNSURE', 'board', {'dt_id': None})
        s.j('UNSURE', 'chip', {'platform': None, 'soc': None})
        s.j('UNSURE', 'extents', img={'system_problem': 'system_a is split into 2 extents'})

    def test_arch(s):
        for a, k, w in ((['armeabi-v7a'], 'armv8l', 'arm32_binder64'), (['armeabi-v7a'], 'aarch64', 'arm32_binder64'),
                        (['arm64-v8a', 'armeabi-v7a'], 'aarch64', 'arm64'), (['armeabi-v7a'], 'armv7l', 'arm32')):
            s.assertEqual(compat.gsi_arch({'abi': a, 'kernel_arch': k}), w)
        s.assertIsNone(compat.gsi_arch({'abi': None, 'kernel_arch': None}))

    def test_inspect(s):
        with tempfile.TemporaryDirectory() as t:
            t = Path(t); R = 65536
            sup = fake.make_super(t / 's', {'system_a': (b'x' * 9, R), 'vendor_a': (b'v', R)}).read_bytes()
            vb = bytearray(b'AVB0' + bytes(300)); struct.pack_into('>I', vb, 120, 2)
            multi = b'AML_' + bytes(60) + dtb('s4_demo_a1-2g') + bytes(8) + dtb('s4_demo_a1-4g')
            p = fake.make_package(t / 'a.img', {'super': sup, 'vbmeta_a': bytes(vb), '_aml_dtb': gzip.compress(multi)},
                                  extra=[('conf', 'platform', b'Platform:0x0812\nsoctype:S4\n')])
            g = compat.inspect_image(p)
            s.assertEqual(g, {'soc': 's4', 'dt_ids': ['s4_demo_a1-2g', 's4_demo_a1-4g'], 'system_size': R,
                              'system_problem': None, 'avb_disabled': True, 'errors': []})
            p.write_bytes(p.read_bytes()[:-9]); s.assertTrue(compat.inspect_image(p)['errors'])


if __name__ == '__main__': unittest.main()
