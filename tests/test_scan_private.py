import subprocess, tempfile, unittest
from pathlib import Path
import fake, scan_private


class T(unittest.TestCase):
    def setUp(s):
        t = tempfile.TemporaryDirectory(); s.addCleanup(t.cleanup); s.d = Path(t.name)
        s.git('init', '-q')

    def git(s, *a): subprocess.run(['git', '-C', str(s.d), '-c', 'user.name=t', '-c', 'user.email=t@users.noreply.github.com', *a], check=True, capture_output=True)

    def put(s, name, data):
        p = s.d / name; p.parent.mkdir(parents=True, exist_ok=True); p.write_bytes(data if isinstance(data, bytes) else data.encode())
        s.git('add', '-f', name)

    def test_finds(s):
        cases = {'a.txt': '-----BEGIN ' + 'PRIVATE KEY-----', 'b.md': 'ai' + '.do@' + 'gmail.com', 'c.sh': 'adb connect 192.' + '168.1.18',
                 'd.py': '/ho' + 'me/nguyenvana/x', 'e.txt': 'ten may: MayCuaToi', 'rom.img': 'x', 'k.pk8': 'x', 'app.apk': 'x', 'f.jks': 'x', 'big.txt': 'a' * 1100000}
        for n, v in cases.items(): s.put(n, v)
        got = scan_private.scan(s.d, ['maycuatoi'])
        for n in cases: s.assertTrue(any(n in g for g in got), n)

    def test_more_words(s):
        for i, v in enumerate(('AI' + '.DO@' + 'GMAIL.COM', 'aa:bb:cc' + ':11:22:33', 'ps' + 'k="matkhau1"', 'pass' + 'word: abc123', 'may 8.8' + '.8.8')):
            s.put(f'm{i}.txt', v)
        got = scan_private.scan(s.d, [])
        for i in range(5): s.assertTrue(any(f'm{i}.txt' in g for g in got), i)

    def test_deleted_binaries(s):
        for n in ('app.apk', 'release.pk8', 'rom.dat'): s.put(n, b'\0\1' * (60 if n == 'rom.dat' else 50))
        s.git('commit', '-qm', '1'); s.git('rm', '-q', 'app.apk', 'release.pk8', 'rom.dat'); s.git('commit', '-qm', '2')
        got = ' '.join(scan_private.scan(s.d, []))
        for n in ('app.apk', 'release.pk8', 'rom.dat'): s.assertIn(n, got)

    def test_clean(s):
        s.put('README.md', 'adb connect 192.0.2.10:5555, http://a.b, x@users.noreply.github.com, noreply@anthropic.com, git@github.com:a/b, /home/<ten>/x')
        s.assertEqual(scan_private.scan(s.d, []), [])

    def test_history(s):
        s.put('x.txt', 'ip 10.' + '1.2.3'); s.git('commit', '-qm', '1'); s.put('x.txt', 'ok'); s.git('commit', '-qm', '2')
        s.assertTrue(any('history' in g for g in scan_private.scan(s.d, [])))

    def test_commit_email(s):
        s.put('x.txt', 'ok')
        subprocess.run(['git', '-C', str(s.d), '-c', 'user.name=t', '-c', 'user.email=that@' + 'gmail.com', 'commit', '-qm', '1'], check=True)
        s.assertTrue(any('commit' in g for g in scan_private.scan(s.d, [])))


if __name__ == '__main__': unittest.main()
