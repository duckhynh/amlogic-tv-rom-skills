#!/usr/bin/env python3
"""Find private information in files that git will publish and in the git history.

  scan_private.py [repo directory]
Put your own private words (computer name, real name...), one per line, in private-words.txt; git ignores that file.
"""
import re
import subprocess
import sys
from pathlib import Path

BAD_EXT = {'.img', '.apk', '.apex', '.zip', '.xz', '.pk8', '.pem', '.jks', '.keystore', '.partition', '.ko', '.so', '.bin'}
RULES = [
    ('private key', re.compile(r'BEGIN [A-Z ]*PRIVATE ' + 'KEY')),
    ('email', re.compile(r'(?<![\w.])(?!git@github\.com)[\w.+-]+@(?!users\.noreply\.github\.com|anthropic\.com|[\w.-]*example\.)[\w-]+\.[a-z]{2,}[\w.]*', re.I)),
    ('IP', re.compile(r'(?<![\d.])(?!192\.0\.2\.|127\.0\.0\.1|0\.0\.0\.0)(?:(?:25[0-5]|2[0-4]\d|1?\d?\d)\.){3}(?:25[0-5]|2[0-4]\d|1?\d?\d)(?![\d.])')),
    ('MAC', re.compile(r'(?<![\w:])(?:[0-9a-f]{2}:){5}[0-9a-f]{2}(?![\w:])', re.I)),
    ('password', re.compile(r'\b(?:password|passwd|psk)\s*[:=]\s*["\']?\w', re.I)),
    ('home directory', re.compile(r'/(?:home|Users)/[\w.-]+')),
    ('token', re.compile(r'\b(?:gh[pousr]_\w{20,}|github_pat_\w{20,}|AIza[\w-]{30,}|sk-[\w-]{20,})')),
]


def git(root, *args):
    return subprocess.run(['git', '-C', str(root), *args], capture_output=True, check=True).stdout


def _text(where, text, words):
    found = []
    for n, line in enumerate(text.splitlines(), 1):
        found += [f'{where}:{n}: {name}' for name, r in RULES if r.search(line)]
        found += [f'{where}:{n}: private word' for w in words if w.lower() in line.lower()]
    return found


def _file(where, name, data, words):
    found = _text(f'file name {name}', name, words)
    if Path(name).suffix.lower() in BAD_EXT:
        found.append(f'{where}: file type that must not be published')
    if len(data) > 1_000_000:
        found.append(f'{where}: larger than 1 MB')
    elif b'\0' in data:
        found.append(f'{where}: binary file')
    else:
        found += _text(where, data.decode('utf-8', 'replace'), words)
    return found


def scan(root, words):
    """List of places to check; empty means clean. Never prints the sensitive text itself."""
    root, found = Path(root), []
    for name in git(root, 'ls-files', '-z').decode().split('\0'):
        if name and (root / name).is_file():
            found += _file(name, name, (root / name).read_bytes(), words)
    if subprocess.run(['git', '-C', str(root), 'rev-parse', '-q', '--verify', 'HEAD'], capture_output=True).returncode == 0:
        names = set(git(root, 'log', '--all', '-m', '--name-only', '-z', '--format=').decode().split('\0'))
        for name in sorted(n.strip('\n') for n in names):  # identical files show only one name in rev-list
            if name and Path(name).suffix.lower() in BAD_EXT:
                found.append(f'git history {name}: file type that must not be published')
        for line in git(root, '-c', 'core.quotePath=false', 'rev-list', '--all', '--objects').decode().splitlines():
            ident, _, name = line.partition(' ')
            if name and git(root, 'cat-file', '-t', ident).strip() == b'blob':
                found += _file(f'git history {ident[:8]} {name}', name, git(root, 'cat-file', 'blob', ident), words)
        for line in git(root, 'log', '--all', '--format=%h|%an %ae %cn %ce %s %b').decode().splitlines():
            found += [f'commit {line.split("|")[0]}: {x.split(": ")[-1]} in author, email or message' for x in _text('', line, words)]
    return found


def main():
    if '-h' in sys.argv or '--help' in sys.argv:
        print(__doc__)
        return
    root = Path(sys.argv[1] if len(sys.argv) > 1 else Path(__file__).resolve().parent.parent)
    own = root / 'private-words.txt'
    words = [w.strip() for w in own.read_text().splitlines() if w.strip()] if own.exists() else []
    found = scan(root, words)
    print('\n'.join(found) if found else f'CLEAN (also checked {len(words)} private words).')
    sys.exit(bool(found))


if __name__ == '__main__':
    main()
