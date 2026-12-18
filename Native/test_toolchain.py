import os
from pathlib import Path
import unittest
from unittest.mock import patch
import toolchain as tc


class Isolation(unittest.TestCase):
    def test_missing_no_fallback(self):
        real = Path.home() / 'Tools/llvm-mingw-20261215-ucrt-x86_64'
        with patch.dict(os.environ, PATH=str(real/'bin'), TAKT_LLVM=str(real)), \
             patch.object(Path, 'home', return_value=Path(__file__).parent/'absent'):
            with self.assertRaises(FileNotFoundError):
                tc.tool('clang++.exe')

    def test_foreign_environment(self):
        pinned = Path.home() / 'Tools/llvm-mingw-20261215-ucrt-x86_64/bin'
        win = Path(os.environ['SystemRoot'])
        with patch.dict(os.environ, dict.fromkeys('PATH TAKT_LLVM LIB CPATH INCLUDE CXXFLAGS CLANG_CONFIG_FILE_USER_DIR CCC_OVERRIDE_OPTIONS'.split(), 'foreign')):
            self.assertEqual(tc.tool('clang++.exe'), pinned/'clang++.exe')
            env = tc.environment(build=True)
            self.assertEqual(env['PATH'].split(';'), list(map(str, (pinned, win/'System32', win))))
            self.assertNotIn('foreign', env.values())
            self.assertIn('--no-default-config', tc.flags('i686'))
            self.assertNotIn(str(pinned), tc.environment()['PATH'])
