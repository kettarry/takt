"""Run offline tests in separate interpreters to isolate widget fixture imports."""
import os
import subprocess
import sys
import unittest
from pathlib import Path

import package


def suite(folder):
    tests = unittest.defaultTestLoader.discover(folder, pattern='test_*.py')
    result = unittest.TextTestRunner(verbosity=2).run(tests)
    if not result.testsRun or not result.wasSuccessful() or result.skipped:
        raise SystemExit(f'Empty, failed or skipped suite: {folder}')


def main():
    os.chdir(Path(__file__).resolve().parent)
    os.environ.update(TAKT_OFFLINE='1', PYTHONDONTWRITEBYTECODE='1', PYTHONIOENCODING='utf8')
    python = [sys.executable, '-B']
    subprocess.run([*python, 'package.py', '--verify'], check=True)
    for folder in ['Native', *('Glass/qa/' + w.lower() for w in package.WIDGETS), '.']:
        print(f'Testing {folder}', flush=True)
        subprocess.run([*python, 'verify.py', '--suite', folder], check=True)


if __name__ == '__main__':
    if len(sys.argv) == 3 and sys.argv[1] == '--suite':
        suite(sys.argv[2])
    else:
        main()
