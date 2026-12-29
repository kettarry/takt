"""Compile and run synthetic fixtures only. No plugin host or live samplers."""
import unittest

from toolchain import arches, compile_native, out, run


class NativeTests(unittest.TestCase):
    def test_fixtures(self):
        for arch in arches:
            for name in ('cpu', 'page', 'process', 'sensors'):
                with self.subTest(arch=arch, fixture=name):
                    exe = out / arch / f'{name}_test.exe'
                    compile_native(arch, f'{name}_test.cpp', exe, '-lpdh', '-liphlpapi', '-lole32')
                    run([exe])
