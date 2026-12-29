"""Offline Glass candidate. Format: rainmeter/rainmeter@0b1b99ed275856a881fd0e91f00f90ee8f2e1c7e
Library/DialogPackage.cpp:565-679,722-748; DialogInstall.h:76-81;
DialogInstall.cpp:359-382,450,517-539,589-635,1234-1262.
5.0.0 is our target floor, compared numerically against Rainmeter.dll.
"""
import hashlib
import io
from pathlib import Path
import re
import struct
import zipfile

HERE = Path(__file__).resolve().parent
VERSION = '0.1.0'
OUT = HERE / 'dist' / 'Takt-Glass.rmskin'
RES = 'Skins/Takt/@Resources/Glass/'
LICENSES = {RES+'Licenses/'+Path(src).name: src for src in (
    'LICENSE', 'notices/COPYING.MinGW-w64-runtime.txt',
    'notices/COPYING.winpthreads.txt', 'notices/LLVM.txt')}
META = (f'[rmskin]\r\nName=Takt Glass\r\nAuthor=Takt\r\nVersion={VERSION}\r\n'
        'MinimumRainmeter=5.0.0\r\n').encode('utf-16')
OVER = {'CPU/Snapshot.inc':'CPU-Snapshot.inc', 'GPU/Snapshot.inc':'Snapshot.inc',
        'Processes/Snapshot.inc':'Processes-Snapshot.inc', 'Network/Daily.inc':'Network-Daily.inc',
        'Disks/Sources.inc':'Disks-Sources.inc', 'Memory/PageFile.inc':'Memory-PageFile.inc',
        **{f'Cooling{x}.inc':f'Cooling-{x}.inc' for x in ('Provider','320','400')}}
WIDGETS = 'Clock CPU GPU Processes Network Disks Memory Cooling'.split()
DLL = {'Plugins/32bit/Takt.dll': ('i686',0x14c,0x10b,'dcc1ec1fc714ed11014fc10b161f3327f4fa2a3d6121c6e0b52b110dac83cc13'),
       'Plugins/64bit/Takt.dll': ('x86_64',0x8664,0x20b,'fb8473001491fcd3fba0b1310ad875fed051a6c97db1e266274e37f5cedea377')}


def source_paths():
    paths = dict(LICENSES)
    for w in WIDGETS:
        for width in (224,256,320,400):
            name = f'Skins/Takt/Glass/{w}/{w}-{width}.ini'
            paths[name] = 'Glass/'+name
        if w != 'Cooling':
            name = RES+f'{w}/{w}.lua'
            paths[name] = 'Glass/'+name
    for n in ('Cooling224.inc','Cooling256.inc','CoolingBindings.inc','Network/Settings.inc','Disks/Settings.inc'):
        paths[RES+n] = 'Glass/'+RES+n
    paths.update({RES+n:'Native/'+src for n,src in OVER.items()})
    paths.update({n:f'Native/out/{v[0]}/Takt.dll' for n,v in DLL.items()})
    return {n: HERE / src for n, src in sorted(paths.items())}


def sources():
    files = {'RMSKIN.ini':META}
    for name, path in source_paths().items():
        if path.resolve(strict=True) != path:
            raise ValueError('redirected source: '+name)
        files[name] = path.read_bytes()
    return files


def pack(files):
    buf = io.BytesIO()
    with zipfile.ZipFile(buf,'w',allowZip64=False) as z:
        for name,data in files.items():
            info = zipfile.ZipInfo(name, (2000,1,1,0,0,0))
            info.create_system = 0
            z.writestr(info,data,compress_type=zipfile.ZIP_DEFLATED,compresslevel=6)
    # Python omits bit 11 on ASCII names; match Skin Packager in both headers.
    raw = bytearray(buf.getvalue())
    cd = struct.unpack_from('<I',raw,len(raw)-6)[0]
    for info in z.infolist():
        struct.pack_into('<H',raw,info.header_offset+6,2048)
        struct.pack_into('<H',raw,cd+8,2048)
        cd += 46 + sum(struct.unpack_from('<HHH',raw,cd+28))
    return bytes(raw)+struct.pack('<qB7s',len(raw),0,b'RMSKIN')


def build():
    files = sources()
    check_skin(files)
    for name in DLL:
        check_dll(name,files[name])
    return pack(files)


def check_dll(name, data):
    _, machine, magic, digest = DLL[name]
    offset = int.from_bytes(data[60:64],'little')
    if (data[:2] != b'MZ' or offset < 64 or offset+26 > len(data)
            or data[offset:offset+4] != b'PE\0\0'
            or struct.unpack_from('<H',data,offset+4)[0] != machine
            or not struct.unpack_from('<H',data,offset+22)[0] & 0x2000
            or struct.unpack_from('<H',data,offset+24)[0] != magic):
        raise ValueError('PE: '+name)
    if hashlib.sha256(data).hexdigest() != digest:
        raise ValueError('SHA256: '+name)


def verify(blob):
    import zlib
    if len(blob)<38 or blob[-16:] != struct.pack('<qB7s',len(blob)-16,0,b'RMSKIN'):
        raise ValueError('footer')
    expected = sources()
    try:
        with zipfile.ZipFile(io.BytesIO(blob[:-16])) as z:
            if z.namelist() != list(expected) or z.comment:
                raise ValueError('unexpected, missing, reordered or duplicate paths')
            for i in z.infolist():
                if (i.flag_bits != 2048 or i.compress_type != 8 or i.extra or i.comment
                        or i.file_size > max(map(len,expected.values()))):
                    raise ValueError('ZIP headers')
            if z.testzip() is not None:
                raise ValueError('CRC')
            actual = {n:z.read(n) for n in expected}
    except (zipfile.BadZipFile,zlib.error,EOFError) as exc:
        raise ValueError('bad ZIP') from exc
    for n in DLL:
        check_dll(n,actual[n])
    check_skin(actual)
    if actual != expected or blob != pack(expected):
        raise ValueError('not canonical')


def check_skin(files):
    text = {}
    h = hashlib.sha256()
    for n in sorted(files):
        if not n.startswith('Skins/'):
            continue
        data = files[n]
        h.update(n.encode()+hashlib.sha256(data).digest())
        if n in LICENSES:
            if data != (HERE / LICENSES[n]).read_bytes():
                raise ValueError('license mismatch: '+n)
            continue
        t = data.decode('utf-16' if data.startswith(b'\xff\xfe') else 'ascii')
        if (re.search(r'(?im)^\s*(?:load|loadtype|onrefreshAction)\s*=|[a-z]:[\\/]|'
                      r'[0-9a-f]{8}-(?:[0-9a-f]{4}-){3}[0-9a-f]{12}|\x00',t)
                or set(re.findall(r'!\w+',t)) - {'!SetOption','!UpdateMeter','!Redraw',
                                                '!CommandMeasure','!SetVariable'}):
            raise ValueError('policy: '+n)
        text[n] = t

    seen = set()
    def visit(name,stack):
        if name in stack:
            raise ValueError('cycle: '+name)
        if name not in text:
            raise ValueError('missing resource: '+name)
        seen.add(name)
        for line in text[name].splitlines():
            key,_,value = line.strip().partition('=')
            key = key.strip().lower()
            if key.startswith('@include') or key == 'scriptfile':
                ext = '.lua' if key == 'scriptfile' else '.inc'
                if not value.startswith('#@#Glass\\') or not value.endswith(ext):
                    raise ValueError('invalid resource: '+name)
                visit(RES+value[9:].replace('\\','/'),stack+[name])

    for w in WIDGETS:
        for width in (224,256,320,400):
            n = f'Skins/Takt/Glass/{w}/{w}-{width}.ini'
            visit(n,[])
            body = text[n]
            if w == 'Cooling':
                if f'Cooling{width}.inc' not in body:
                    raise ValueError('cooling variant')
                body += '\n'+text[RES+f'Cooling{width}.inc']
            if not body.startswith('[Rainmeter]') or not re.search(
                    rf'(?m)^(?:SkinWidth|W)={width}\r?$',body):
                raise ValueError('widget: '+n)
    if seen != set(text):
        raise ValueError('orphan resource')
    # Freeze all source bytes, including bindings and settings, for this release.
    if h.hexdigest() != '4d2ee13b3b49aca2deab0a8f61e80eff5376e40ae6d1a8fc3ef7b9ad745ca2da':
        raise ValueError('unreviewed skin snapshot')


if __name__ == '__main__':
    import argparse
    from tempfile import NamedTemporaryFile
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--verify',action='store_true',help='check existing candidate only')
    if not parser.parse_args().verify:
        candidate = build()
        verify(candidate)
        OUT.parent.mkdir(exist_ok=True)
        with NamedTemporaryFile(dir=OUT.parent, delete=False) as f:
            temp = Path(f.name)
            try:
                f.write(candidate)
                f.close()
                temp.replace(OUT)
            finally:
                temp.unlink(missing_ok=True)
    blob = OUT.read_bytes()
    verify(blob)
    print(OUT.relative_to(HERE),len(blob),hashlib.sha256(blob).hexdigest())
