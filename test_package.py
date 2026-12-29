import io, struct, unittest, zipfile
import re, warnings
import package as p


class Glass(unittest.TestCase):
    def test_duplicate_and_crc(self):
        blob = bytearray(p.build())
        cd = struct.unpack_from('<I',blob,len(blob)-22)[0]
        blob[cd+16] ^= 1
        with self.assertRaisesRegex(ValueError,'CRC'):
            p.verify(bytes(blob))
        buf = io.BytesIO(p.build()[:-16])
        with warnings.catch_warnings(), zipfile.ZipFile(buf,'a') as z:
            warnings.simplefilter('ignore', UserWarning)
            z.writestr('RMSKIN.ini',p.META)
        with self.assertRaisesRegex(ValueError,'duplicate'):
            p.verify(buf.getvalue()+struct.pack('<qB7s',len(buf.getvalue()),0,b'RMSKIN'))

    def test_private_markers(self):
        for name,data in p.sources().items():
            with self.subTest(name=name):
                self.assertIsNone(re.search(rb'(?i)users[\\/]|[a-f0-9]{8}-(?:[a-f0-9]{4}-){3}[a-f0-9]{12}',data.replace(b'\0',b'')))

    def test_validator(self):
        files = p.sources()
        good = p.build()
        p.verify(good)
        for blob in (good[:-16],good+b'x',good[:-8]+b'\1'+good[-7:],b'bad'):
            with self.assertRaises(ValueError):
                p.verify(blob)
        damaged = bytearray(good)
        damaged[45] ^= 32
        with self.assertRaises(ValueError):
            p.verify(bytes(damaged))
        for extra in ('../bad','Skins/Takt/other.log','rmskin.INI','Layouts/x/Rainmeter.ini','Plugins/64bit/QA.dll'):
            with self.subTest(extra=extra), self.assertRaises(ValueError):
                p.verify(p.pack(files | {extra:b''}))
        for name in p.DLL:
            bad = bytearray(files[name])
            bad[-1] ^= 1
            with self.assertRaisesRegex(ValueError,'SHA256'):
                p.verify(p.pack(files | {name:bytes(bad)}))
            other, = set(p.DLL)-{name}
            with self.assertRaisesRegex(ValueError,'PE'):
                p.verify(p.pack(files | {name:files[other]}))
        for key in ('RMSKIN.ini',p.RES+'CoolingBindings.inc','Skins/Takt/Glass/Clock/Clock-400.ini'):
            with self.assertRaises(ValueError):
                p.verify(p.pack({k:v for k,v in files.items() if k!=key}))
            with self.assertRaises(ValueError):
                p.verify(p.pack(files | {key:files[key]+b'X'}))

    def test_skin(self):
        files = p.sources()
        p.check_skin(files)
        n = p.RES+'CoolingProvider.inc'
        for line,reason in [(r'@Include=#@#Glass\CoolingProvider.inc','cycle'),
                            (r'@Include=#@#Glass\missing.inc','resource'),
                            ('[!ActivateConfig abc]','policy'), ('Load=abc','policy'),
                            ('{' + '-'.join('0' * size for size in (8,4,4,4,12)) + '}','policy'),
                            ('; drift','snapshot')]:
            with self.subTest(line=line), self.assertRaisesRegex(ValueError,reason):
                p.check_skin(files | {n:files[n]+('\r\n'+line).encode('utf-16le')})

    def test_candidate(self):
        blob = p.build()
        self.assertEqual(blob, p.build())
        self.assertGreater(len(blob),16)
        self.assertEqual(blob[-16:], struct.pack('<QB7s',len(blob)-16,0,b'RMSKIN'))
        with zipfile.ZipFile(io.BytesIO(blob)) as z:
            self.assertIsNone(z.testzip())
            self.assertEqual(len(z.namelist()),60)
            self.assertTrue(all(i.flag_bits==2048 and i.compress_type==8 for i in z.infolist()))
            self.assertEqual(z.read('RMSKIN.ini').decode('utf-16').splitlines(),
                ['[rmskin]', 'Name=Takt Glass', 'Author=Takt', 'Version=0.1.0', 'MinimumRainmeter=5.0.0'])
            self.assertEqual({n for n in z.namelist() if n.endswith('.ini') and '/' in n},
                {f'Skins/Takt/Glass/{w}/{w}-{s}.ini' for w in 'Clock CPU GPU Processes Network Disks Memory Cooling'.split() for s in (224,256,320,400)})
            for n in z.namelist():
                if n.startswith('Skins/') and n not in p.LICENSES and not n.endswith(tuple(p.OVER)):
                    self.assertEqual(z.read(n),(p.HERE/'Glass'/n).read_bytes())
            for n,src in p.OVER.items():
                self.assertEqual(z.read(p.RES+n),(p.HERE/'Native'/src).read_bytes())
            self.assertEqual(len(p.OVER),9)
