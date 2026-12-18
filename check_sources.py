"""Check the source tree without a Windows SDK or third-party dependencies."""
from pathlib import Path
import configparser
import json
import re
import sys
import unittest

ROOT = Path(__file__).resolve().parent
SKINS = ROOT / 'Glass/Skins/Takt'
WIDGETS = 'CPU GPU Memory Disks Clock Network Processes Cooling'.split()


class SourceChecks(unittest.TestCase):
    def test_skin_matrix(self):
        expected = {SKINS / 'Glass' / name / f'{name}-{w}.ini'
                    for name in WIDGETS for w in (224, 256, 320, 400)}
        self.assertEqual(set(SKINS.rglob('*.ini')), expected)
        for path in sorted(expected):
            with self.subTest(skin=path.stem):
                skin = configparser.ConfigParser(interpolation=None, strict=False)
                skin.read_string(path.read_text(encoding='utf-16'))
                self.assertIn('Rainmeter', skin)
                self.assertGreater(skin.getint('Rainmeter', 'Update'), 0)

    def test_lua_sources(self):
        for name in WIDGETS:
            if name == 'Cooling':
                continue
            src = ROOT / 'Glass/qa' / name.lower() / f'{name}.lua'
            skin = SKINS / '@Resources/Glass' / name / f'{name}.lua'
            with self.subTest(widget=name):
                self.assertEqual(src.read_text('utf-8'), skin.read_text('utf-16'))

    def test_toolchain(self):
        lock = json.loads((ROOT / 'Native/toolchain.lock.json').read_text('utf-8'))
        self.assertRegex(lock['sha256'], r'^[0-9a-f]{64}$')
        self.assertRegex(lock['url'], r'^https://github\.com/mstorsjo/llvm-mingw/releases/download/'
                                      r'(\d{8})/llvm-mingw-\1-ucrt-x86_64\.zip$')
        self.assertIn(Path(lock['url']).stem, (ROOT / 'Native/toolchain.py').read_text('utf-8'))

    def test_tracked_files(self):
        tracked = sys.stdin.buffer.read().decode('utf-8').split('\0')
        self.assertIn('Makefile', tracked, 'Run git ls-files -z | python check_sources.py')
        for name in filter(None, tracked):
            with self.subTest(path=name):
                path = ROOT / name
                self.assertNotIn(path.suffix.lower(), {'.log', '.exe', '.dll', '.rmskin', '.pyd', '.pyc'})
                self.assertNotEqual(path.name.lower(), 'rainmeter.ini')
                raw = path.read_bytes()
                if path.suffix == '.png':
                    self.assertTrue(raw.startswith(b'\x89PNG\r\n\x1a\n'))
                    continue
                text = raw.decode('utf-16' if raw.startswith(b'\xff\xfe') else 'utf-8')
                self.assertIsNone(re.search(r'(?i)\b[a-z]:[\\/]+users[\\/]|/(?:home|Users)/[^/\s]+/', text))
                if path.suffix == '.py':
                    compile(text, name, 'exec')


if __name__ == '__main__':
    unittest.main()
