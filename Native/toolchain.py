"""Offline LLVM-MinGW; archive provenance in toolchain.lock.json."""
import ctypes
from pathlib import Path
import subprocess

root = Path(__file__).resolve().parent
out = root / 'out'
arches = ('x86_64', 'i686')


def tool(name):
    path = Path.home() / 'Tools/llvm-mingw-20261215-ucrt-x86_64/bin' / name
    if not path.is_file() or path.resolve(strict=True) != path:
        raise FileNotFoundError(f'Missing or redirected pinned tool: {path}')
    return path


def environment(build=False):
    buf = ctypes.create_unicode_buffer(32768)
    if not 0 < ctypes.windll.kernel32.GetSystemWindowsDirectoryW(buf, len(buf)) < len(buf):
        raise ctypes.WinError()
    win = Path(buf.value)
    paths = [win/'System32', win]
    if build:
        paths.insert(0, tool('clang++.exe').parent)
    return dict(PATH=';'.join(map(str, paths)), SystemRoot=str(win), WINDIR=str(win),
                TEMP=str(out), TMP=str(out), TMPDIR=str(out))


def flags(arch):
    if arch not in arches:
        raise ValueError(arch)
    return [tool('clang++.exe'), '--no-default-config', f'--target={arch}-w64-windows-gnu',
            # Explicit equivalents of the kit's mingw32-common.cfg.
            '-rtlib=compiler-rt', '-unwindlib=libunwind', '-stdlib=libc++', f"--ld-path={tool('ld.lld.exe')}",
            '-std=c++20', '-Wall', '-Wextra', '-Werror', '-O2', '-static',
            '-Wl,--no-insert-timestamp', '-s']


def compile_native(arch, source, output, *extra):
    cmd = flags(arch) + [*extra, root/source, '-o', output]
    output.parent.mkdir(exist_ok=True, parents=True)
    subprocess.run(cmd, check=True, env=environment(True), cwd=cmd[0].parent)


def run(cmd):
    subprocess.run(cmd, check=True, cwd=root, env=environment(), timeout=30)
