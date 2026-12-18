import calendar, configparser, datetime as dt, unittest
from pathlib import Path
here = Path(__file__).resolve().parent
from lupa.lua51 import LuaRuntime
root = here.parents[1]/'Skins/Takt'
res = root/'@Resources/Glass/Clock'

class Clock(unittest.TestCase):
    def setUp(self):
        self.lua = LuaRuntime(unpack_returned_tuples=True)
        self.g = self.lua.globals()
        script = res/'Clock.lua'
        self.assertTrue(script.exists(), 'Clock.lua missing')
        self.lua.execute(script.read_text('utf-16'))

    def test_duration(self):
        for minutes,expected in [(0,'0 мин'),(59,'59 мин'),(60,'1 ч 00 мин'),(365,'6 ч 05 мин'),(1439,'23 ч 59 мин'),(1440,'1 д 00 ч'),(179940,'124 д 23 ч')]:
            self.assertEqual(self.g.Duration(minutes*60+59),expected)

    def host(self):
        self.assertIsNotNone(self.g.Update,'no Update')
        self.lua.execute('''
        meters={}
        SKIN={GetMeasure=function(_,name) return {
            GetStringValue=function() return stamp end,
            GetValue=function() assert(name=='Elapsed'); return elapsed end} end,
            Bang=function(_,cmd,m,k,v) assert(cmd=='!SetOption'); meters[m]=meters[m] or {}; meters[m][k]=v end}
        os.time=function() return epoch end
        ''')
        self.g.Initialize()
        return self.g.meters

    def tick(self,t,up):
        self.g.stamp=t.strftime('%Y%m%d%H%M%S%w')
        self.g.epoch=int(t.timestamp())
        self.g.elapsed=up
        self.g.Update()

    def test_midnight(self):
        m=self.host()
        self.tick(dt.datetime(2024,12,31,23,59,59),90)
        self.assertEqual(m.Start.Text,'С 23:58')
        self.tick(dt.datetime(2025,1,1),91)
        self.assertEqual((m.HM.Text,m.Sec.Text,m.Year.Text,m.Date.Text),('00:00',':00','2025','Среда, 1 января'))
        self.assertEqual(m.Start.Text,'С 31.12')
        self.assertIn('31.12.2024, 23:58:29',m.Hover.ToolTipText)
        for bad in [None,-1,0,float('nan'),1e15]:
            self.tick(dt.datetime(2025,1,1),bad)
            self.assertEqual((m.Start.Text,m.Up.Text),('—','—'))
            self.assertNotIn('2024',m.Hover.ToolTipText)

    def test_grid(self):
        m=self.host()
        for y in (2000,2023,2024,2025,2026,2100):
            for month in range(1,13):
                gap,n=calendar.monthrange(y,month)
                for day in (1,n):
                    self.tick(dt.datetime(y,month,day),123)
                    expected=['']*gap+list(map(str,range(1,n+1)))+['']*(42-gap-n)
                    cells=[m['Cell'+str(i)] for i in range(42)]
                    self.assertEqual([c.Text for c in cells],expected)
                    self.assertEqual([i for i,c in enumerate(cells) if c.FontWeight=='700'],[gap+day-1])
                    for i,c in enumerate(cells):
                        if i!=gap+day-1: self.assertEqual(c.FontColor,'FFC28B' if i%7>=5 else 'F6F8FB')

    def test_boot_time(self):
        now=int(dt.datetime(2024,2,29,12,30,45).timestamp())
        up=98765
        m=self.host()
        self.tick(dt.datetime.fromtimestamp(now),up)
        self.assertIn(dt.datetime.fromtimestamp(now-up).strftime('%d.%m.%Y, %H:%M:%S'),m.Hover.ToolTipText)
        self.assertEqual(self.lua.eval('os.date("%Y%m%d%H%M%S%w",epoch)'),self.g.stamp)

    def test_fixed_type(self):
        sizes=[]
        for width in (400,320):
            raw=(root/f'Glass/Clock/Clock-{width}.ini').read_bytes()
            self.assertTrue(raw.startswith(b'\xff\xfe'))
            c=configparser.ConfigParser(interpolation=None)
            c.read_string(raw.decode('utf-16'))
            sizes.append(tuple(c[n].getint('FontSize') for n in ('HM','Sec','Up')))
        self.assertEqual(sizes[0],(45,25,12))
        self.assertEqual(sizes[1],sizes[0])

    def test_sizes(self):
        from PIL import ImageFont
        m=self.host()
        for width in (320,400):
            path=root/f'Glass/Clock/Clock-{width}.ini'
            self.assertTrue(path.exists(),path.name)
            c=configparser.ConfigParser(interpolation=None)
            c.read_string(path.read_text('utf-16'))
            self.assertEqual(c['LocalClock']['Format'],'%Y%m%d%H%M%S%w')
            self.assertEqual(c['Elapsed']['Measure'],'Uptime')
            self.assertEqual(c['Logic']['ScriptFile'],r'#@#Glass\Clock\Clock.lua')
            self.assertEqual(int(c['Glass']['W']),width)
            v=c['Variables']; pitch=int(v['Pitch']); left=int(v['Inset'])
            self.assertEqual(left*2+7*pitch,width)
            for i in range(42):
                cell=c['Cell'+str(i)]
                self.assertEqual(int(cell['X']),left+pitch*(i%7)+pitch//2)
                self.assertEqual(int(cell['Y']),213+36*(i//7))
                self.assertLess(int(cell['Y'])+16,int(c['Glass']['H']))
            self.tick(dt.datetime(2025,3,31,23,59,59),179940*60)
            self.assertEqual(m.Today.Y,'377')
            self.assertEqual(m.Today.X,'(#Inset#+0*#Pitch#)')
            self.assertTrue(set(m.keys())<=set(c.sections()))
            from PIL import Image,ImageDraw
            from glyphs import draw_text
            def ink(name,text):
                mask=Image.new('L',(width+128,200))
                draw_text(ImageDraw.Draw(mask),c[name],text,255,64,0)
                x,y,r,b=mask.getbbox()
                self.assertGreaterEqual(x-64,5)
                self.assertLessEqual(r-64,width-5)
                self.assertTrue(40<y<b<114)
                return x-64,r-64
            power=c['Power'].getint('X')
            self.assertEqual((m.HM.Text,m.Sec.Text,m.Up.Text),('23:59',':59','124 д 23 ч'))
            hm=ink('HM',m.HM.Text); sec=ink('Sec',m.Sec.Text)
            for minutes in (179940,1,1439,1234*1440+1380):
                self.tick(dt.datetime(2025,3,31,23,59,59),minutes*60)
                up=ink('Up',m.Up.Text); start=ink('Start',m.Start.Text)
                gaps=(sec[0]-hm[1],power-sec[1],up[0]-power-c['Power'].getint('W'))
                self.assertTrue(3<=gaps[0]<=8,gaps)
                self.assertGreaterEqual(min(gaps[1:]),4)
                self.assertGreater(start[0],power)
            self.assertLess(ImageFont.truetype('segoeui.ttf',16).getlength('Воскресенье, 30 сентября'),width-2*left)
            self.assertFalse(any('action' in k for s in c.values() for k in s))

if __name__ == '__main__': unittest.main(verbosity=2)
