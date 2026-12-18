import configparser,unittest
from pathlib import Path
here=Path(__file__).resolve().parent
from lupa.lua51 import LuaRuntime
root=here.parents[1]/'Skins/Takt'
res=root/'@Resources/Glass/GPU'
class GPU(unittest.TestCase):
    def setUp(self,w=400):
        lua=LuaRuntime();self.g=lua.globals();self.g.width=w
        self.assertEqual(self.g._VERSION,'Lua 5.1')
        path=res/'GPU.lua';self.assertTrue(path.exists(),'missing GPU.lua')
        lua.execute(path.read_text('utf-16'))
        lua.execute('''
        o={};os.time=function()return now end
        SKIN={GetVariable=function(_,k) assert(k=='Width');return tostring(width) end,
          GetMeasure=function(_,k) assert(k=='Snapshot');return {GetStringValue=function()return frame end} end,
          Bang=function(_,b,m,k,v) assert(b=='!SetOption');o[m]=o[m] or {};o[m][k]=v end}
        ''')
        self.o=self.g.o;self.g.Initialize()
    def tick(self,t,frame=''):
        self.g.now=t;self.g.frame=frame;self.g.Update()
    def replay(self,d,t):
        self.tick(t,'|'.join(map(str,[t,'QA',d['name'],d['gpu_pct'],d['temp_C'],d['graphics_MHz'],d['power_W'],d['v2_used_MiB'],d['total_MiB'],'-','-'])))
    def synthetic(self):
        d=dict(name='Demo',gpu_pct=25,temp_C=55,graphics_MHz=1250,power_W=75,v2_used_MiB=2304,total_MiB=9216)
        self.replay(d,1)
    def test_sensor_format(self):
        self.synthetic();o=self.o
        self.assertEqual((o.Load.Text,o.Temp.Text,o.Clock.Text,o.Power.Text),('25 %','55 °C','1,25 ГГц','75 Вт'))
        self.assertEqual(o.Memory.Text,'2,25 / 9,00 ГБ')
        self.assertIn('Rectangle 30,232,85,',o.Bar.Shape)
        self.assertEqual((o.Hot.Text,o.Fans.Text),('— °C','— об/мин'))
    def test_channels(self):
        self.tick(1,'1|A|Card|0|0|0|0|0|100|0|0');o=self.o
        for m in ['Load','Temp','Clock','Power','Memory','Hot','Fans']:self.assertTrue(o[m].Text.startswith('0'))
        self.assertIn('00000000',o.Bar.Shape)
        self.tick(2,'2|A|Card|101|-|-|-|100|100|84|1250')
        self.assertEqual((o.Hot.Text,o.Fans.Text,o.Temp.Text,o.Load.Text),('84 °C','1250 об/мин','— °C','— %'))
        self.assertIn('Rectangle 30,232,340,',o.Bar.Shape)
        self.tick(3,'3|A|Card|0|0|0|0|101|100|-|0%');self.assertIn('—',o.Memory.Text);self.assertIn('—',o.Fans.Text)
    def test_freshness(self):
        for row in ['', '1|A|Card|1|1|1|1|1|1|1|1','6|B|Card|1|1|1|1|1|1|1|1','5||Card|1|1|1|1|1|1|1|1','5|A|Card|3|5']:
            self.synthetic();self.tick(5,row)
            for m in ['Load','Temp','Clock','Power','Memory','Hot','Fans']:
                self.assertIn('—',self.o[m].Text);self.assertTrue(self.o[m].ToolTipText)
            self.assertEqual(self.o.Model.Text,'Видеокарта')
    def lines(self):
        self.assertIsNotNone(self.o.Plot)
        return sum(s.startswith('Line ') for s in self.o.Plot.values())
    def test_plot(self):
        def row(t,key='A'):return f'{t}|{key}|Card|0|0|0|0|0|1|-|-'
        self.tick(1,row(1));self.tick(2,row(1));self.assertEqual(self.lines(),0)
        self.tick(3,row(3));self.tick(4,row(4));self.assertEqual(self.lines(),1)
        self.tick(5);self.tick(6,row(6));self.assertEqual(self.lines(),1)
        self.tick(7,row(7,'B'));self.assertEqual(self.lines(),0)
        self.tick(8,row(8,'B'));self.assertEqual(self.lines(),1)
        self.tick(69,row(69,'B'));self.assertEqual(self.lines(),0)
    def minute(self):
        rows=[dict(ts=i,name='Demo',gpu_pct=i,temp_C=30+i//2,graphics_MHz=1000+i,
                   power_W=50+i,v2_used_MiB=256+i*64,total_MiB=8192) for i in range(1,62)]
        self.assertEqual(len(rows),61)
        for d in rows:self.replay(d,d['ts'])
        times={r['ts'] for r in rows if r['ts']>=rows[-1]['ts']-60}
        self.assertEqual(self.lines(),sum(t-1 in times for t in times))
        return rows
    def test_minute(self):self.minute()
    def test_arc(self):
        for w,x in [(400,105),(320,82)]:
            self.setUp(w)
            for n,dx,y in [(0,0,56),(25,62,118),(50,0,180),(75,-62,118),(100,0,56)]:
                self.tick(n,f'{n}|A|Card|{n}|{n}|0|0|0|1|-|-')
                for cx,s in [(x,self.o.Rings.Shape),(w-x,self.o.Rings.Shape2)]:
                    if n==0:self.assertIn('00000000',s)
                    elif n==100:self.assertTrue(s.startswith(f'Ellipse {cx},118,62 |'))
                    else:self.assertEqual(s.split(' |')[0],f'Arc {cx},56,{cx+dx:.3f},{y:.3f},62,62,0,0,{int(n>50)},0')
