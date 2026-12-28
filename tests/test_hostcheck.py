import os, shutil, subprocess, tempfile, time, unittest
from pathlib import Path
import fake, hostcheck
ROOT = Path(__file__).resolve().parent.parent
ALL = set(hostcheck.TOOLS[1]) | set(hostcheck.TOOLS[2])


class T(unittest.TestCase):
    def test_limits(s):
        g = hostcheck.limits(24, 16)
        s.assertLessEqual(g['memory_high_gb'], 18); s.assertEqual(g['jobs'], 4); s.assertLessEqual(g['cpu_quota'], 640)
        g = hostcheck.limits(8, 2); s.assertGreaterEqual(g['jobs'], 1); s.assertGreaterEqual(g['memory_high_gb'], 1)

    def test_stage1_light(s): s.assertEqual(hostcheck.check(8, 0, 40, ALL, 1), [])
    def test_stage2_ok(s): s.assertEqual(hostcheck.check(24, 64, 400, ALL, 2), [])

    def test_stage2_missing(s):
        s.assertIn('swap', ' '.join(hostcheck.check(24, 0, 400, ALL, 2)))
        s.assertIn('300', ' '.join(hostcheck.check(24, 64, 200, ALL, 2)))
        s.assertIn('RAM', ' '.join(hostcheck.check(8, 64, 400, ALL, 2)))

    def test_resume_with_source(s):
        s.assertEqual(hostcheck.check(24, 64, 150, ALL, 2, True), []); s.assertTrue(hostcheck.check(24, 64, 40, ALL, 2, True))

    def test_minimum_and_recommended(s):
        s.assertIn('RAM', ' '.join(hostcheck.check(15.5, 64, 400, ALL, 2)))
        s.assertEqual(hostcheck.check(23, 41, 300, ALL, 2), [])
        s.assertEqual(hostcheck.advice(62, 600, 16), [])
        s.assertEqual(len(hostcheck.advice(23, 300, 4)), 3)

    def test_missing_adb(s):
        e = hostcheck.check(24, 64, 400, ALL - {'adb'}, 1)
        s.assertEqual(len(e), 1); s.assertIn('sudo apt install adb', e[0])


@unittest.skipUnless(shutil.which('systemd-run') and os.environ.get('XDG_RUNTIME_DIR'), 'can systemd cua nguoi dung')
class Build(unittest.TestCase):
    def run_build(s, body):
        t = tempfile.TemporaryDirectory(); s.addCleanup(t.cleanup)
        r = Path(t.name) / 'thư mục rom'; shutil.copytree(ROOT / 'scripts', r / 'scripts')
        (r / 'aosp/build').mkdir(parents=True)
        (r / 'aosp/build/envsetup.sh').write_text('lunch(){ echo "lunch $1"; }\nm(){ echo "m $*"; ' + body + '; }\n')
        env = {**os.environ, 'AOSP_DIR': 'thư mục rom/aosp', 'SKIP_SWAP_CHECK': '1'}
        name = f'thu{os.getpid()}{time.time_ns() % 10000}'
        p = subprocess.run(['bash', str(r / 'scripts/build.sh'), name, 'gsi-bp-userdebug', 'systemimage'], env=env, cwd=t.name, capture_output=True, text=True)
        s.assertEqual(p.returncode, 0, p.stdout + p.stderr)
        st, seen = r / f'build/{name}.status', False
        for _ in range(100):
            seen |= (r / 'build/build-running').exists()
            if st.exists() and not (r / 'build/build-running').exists(): break
            time.sleep(.1)
        s.assertTrue(seen); s.assertFalse((r / 'build/build-running').exists())
        return st.read_text().strip(), (r / f'build/{name}.log').read_text()

    def test_good(s):
        st, log = s.run_build('sleep 1')
        s.assertEqual(st, 'rc=0'); s.assertIn('lunch gsi-bp-userdebug', log); s.assertRegex(log, r'm -j\d+ systemimage')

    def test_bad(s): s.assertEqual(s.run_build('sleep 1; return 7')[0], 'rc=7')


if __name__ == '__main__': unittest.main()
