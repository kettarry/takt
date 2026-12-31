"""Offline release and synthetic grid contracts."""
import configparser
import hashlib
from itertools import combinations
import re
import sys
import unittest
import zipfile

import package as p

sys.path.insert(0, str(p.HERE / 'Glass/qa/cpu'))


class Acceptance(unittest.TestCase):
    def test_docs(self):
        version = re.search(r'(?m)^Version=([^\r\n]+)', p.META.decode('utf-16'))[1]
        tag = 'v' + version
        self.assertRegex(version, r'^\d+\.\d+\.\d+$')
        self.assertEqual(p.OUT.name, 'Takt-Glass.rmskin')
        intro = (p.HERE / 'README.md').read_text('utf-8').split('## Widget folders')[0]
        url = f'https://github.com/kettarry/takt/releases/latest/download/{p.OUT.name}'
        self.assertIn(f']({url})', intro.split('<img')[0])
        # Only the CI status badge may link to Actions, never the download instructions.
        ci_badge = (
            '[![CI](https://img.shields.io/github/actions/workflow/status/'
            'kettarry/takt/ci.yml?branch=main&label=CI&style=flat)]'
            '(https://github.com/kettarry/takt/actions/workflows/ci.yml?query=branch%3Amain)'
        )
        self.assertIn(ci_badge, intro.splitlines())
        instructions = intro.replace(ci_badge, '', 1)
        self.assertNotRegex(instructions, r'(?i)artifact|/actions/|dist/|unzip')
        notes = (p.HERE / f'docs/releases/{tag}.md').read_text('utf-8').strip()
        self.assertGreaterEqual(len(notes.encode()), 200)
        self.assertIn(p.OUT.name, notes)
        self.assertIn('CPU-256.ini', intro)

    def test_install(self):
        with zipfile.ZipFile(p.OUT) as archive:
            self.assertIn('Skins/Takt/Glass/CPU/CPU-256.ini', archive.namelist())
            for path in [p.HERE / 'LICENSE', *(p.HERE / 'notices').glob('*.txt')]:
                self.assertEqual(archive.read(p.RES + 'Licenses/' + path.name), path.read_bytes())

    def test_release(self):
        path = p.HERE / 'dist/Takt-Glass.rmskin'
        self.assertEqual(p.OUT, path)
        blob = path.read_bytes()
        p.verify(blob)
        self.assertEqual(hashlib.sha256(blob).hexdigest(),
                         '527627231aac3b4c32bcb0bdf974940010e1aa1486207fd1a1ebbe1605aa9e13')
        with zipfile.ZipFile(path) as archive:
            self.assertEqual(archive.namelist(), list(p.sources()))
            for name, source in p.source_paths().items():
                self.assertEqual(archive.read(name), source.read_bytes(), name)

    def test_policy(self):
        for name, data in p.sources().items():
            if not name.startswith('Skins/') or name in p.LICENSES:
                continue
            text = data.decode('utf-16' if data.startswith(b'\xff\xfe') else 'ascii')
            self.assertNotRegex(text, r'(?i)demo|fixture|replay|https?:|os\.execute|\bio\.|loadfile|require\(|dofile|runcommand|webparser|recorded|!write|снимок')
            self.assertFalse(set(re.findall(r'(?im)^Plugin=(\S+)', text)) - {'Takt', 'UsageMonitor', 'PingPlugin'})

    def test_grid(self):
        files = p.sources()
        rows = [('CPU', 'Clock'), ('GPU', 'Network'), ('Memory', 'Processes'), ('Disks', 'Cooling')]
        for width, heights in [(256, (250,) * 4), (224, (248, 256, 216, 224))]:
            boxes = {}
            y = 0
            for row, expected in zip(rows, heights, strict=True):
                for column, name in enumerate(row):
                    cfg = configparser.ConfigParser(interpolation=None, strict=False)
                    cfg.read_string(files[f'Skins/Takt/Glass/{name}/{name}-{width}.ini'].decode('utf-16'))
                    if name == 'Cooling':
                        cfg.read_string(files[p.RES + f'Cooling{width}.inc'].decode('utf-16'))
                    rm = cfg['Rainmeter']
                    w = int(rm.get('SkinWidth') or cfg['Glass']['W'])
                    h = rm.get('SkinHeight') or cfg['Glass']['H']
                    # Synthetic maximum for this grid: two disks, loop visible.
                    if name == 'Disks' and width == 224:
                        a, b = re.fullmatch(r'\((\d+)\+#Count#\*(\d+)\)', h).groups()
                        h = int(a) + 2 * int(b)
                    if name == 'Cooling' and width == 224:
                        a, b = re.fullmatch(r'\((\d+)\+(\d+)\*#ShowLoop#\)', h).groups()
                        h = int(a) + int(b)
                    if width == 256:
                        self.assertEqual(rm.get('SkinHeight'), '250', name)
                        self.assertEqual(cfg['Glass']['H'], '250', name)
                        if name in ('CPU', 'GPU'):
                            for i, x in enumerate((66, 190), 10):
                                self.assertTrue(cfg['Glass'][f'Shape{i}'].startswith(
                                    f'Ellipse {x},69,35 | StrokeWidth 4 |'))
                    self.assertEqual((w, int(h)), (width, expected), name)
                    boxes[name] = (column * (width + 10), y, w, int(h))
                y += expected + 10
            self.assertEqual(set(boxes), set(p.WIDGETS))
            self.check_boxes(boxes)
            self.check_transitions(width, heights[0], boxes)

    def check_boxes(self, boxes):
        for a, b in combinations(boxes, 2):
            x, y, w, h = boxes[a]
            u, v, s, t = boxes[b]
            self.assertTrue(x + w <= u or u + s <= x or y + h <= v or v + t <= y, (a, b))

    def check_transitions(self, width, height, boxes):
        from test_ms import feed, fixture

        cpu = fixture('CPU', width)
        checks = 0

        def check():
            nonlocal checks
            for key in ('Glass', 'Bars', 'Plot'):
                meter = cpu.o[key]
                size = int(meter.W or width), int(meter.H)
                self.check_boxes(boxes | {'CPU': (0, 0, *size)})
                self.assertEqual(size, (width, height), key)
            checks += 1

        for step, count in enumerate((16, 128, 17, 32, 0, 16), 1):
            time = step * 5
            feed(cpu, time, 100, 99999, 99999, (['P:100', 'E:-'] * 64)[:count])
            check()
            pages = (count + 15) // 16
            for index in range(pages):
                self.assertEqual(cpu.o.Range.Text, f'{index + 1}/{pages}')
                for _ in range(2):
                    cpu.g.Toggle()
                    check()
                cpu.g.Page(1)
                check()
            cpu.tick(time + 4)
            check()
        self.assertEqual(checks, 54)
