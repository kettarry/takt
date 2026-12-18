"""Build both Rainmeter plugin architectures with the pinned LLVM-MinGW kit."""
from toolchain import arches, compile_native, out


if __name__ == '__main__':
    for arch in arches:
        dll = out / arch / 'Takt.dll'
        compile_native(arch, 'plugin.cpp', dll, '-shared', '-lpdh', '-liphlpapi', '-lole32')
        print(f'Built {arch}/{dll.name}')
