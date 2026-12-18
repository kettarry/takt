import unittest,configparser
from pathlib import Path
here=Path(__file__).resolve().parent
from lupa.lua51 import LuaRuntime
root=here.parents[1]/'Skins/Takt'
res=root/'@Resources/Glass/Network'
class Network(unittest.TestCase):
    def setUp(self):
        lua=LuaRuntime(); self.g=lua.globals()
        self.assertTrue((res/'Network.lua').exists(),'missing Network.lua')
        lua.execute((res/'Network.lua').read_text('utf-16'))
        lua.execute('''
        d={Alias='Ethernet',Guid='A',Status=1,InBits=1250000,OutBits=0}
        vars={Inset=18,Span=364,Link='Ethernet',PingTarget='',Reply='0'}
        o={}
        SKIN={GetVariable=function(_,n) return vars[n] end,
          GetMeasure=function(_,n) if d[n]~=nil then return {GetValue=function() return d[n] end,GetStringValue=function() return tostring(d[n]) end} end end,
          Bang=function(_,b,m,k,v) if b=='!SetVariable' then vars[m]=k;return end;assert(b=='!SetOption');o[m]=o[m] or {};o[m][k]=v end}
        os.time=function() return now end
        os.date=function(fmt) assert(fmt=='%Y%m%d');return day end
        day='20261231'
        ''')
        self.d,self.v,self.o=self.g.d,self.g.vars,self.g.o
        self.g.Initialize()
    def tick(self,t):
        self.g.now=t;self.g.Update()
    def test_bits(self):
        self.tick(0);self.assertEqual(self.o.InRate.Text,'—')
        self.tick(1);self.assertEqual(self.o.InRate.Text,'1,25 Мбит/с');self.assertEqual(self.o.OutRate.Text,'0 бит/с')
        self.d.InBits=8000;self.d.OutBits=2000000000;self.tick(2)
        self.assertEqual(self.o.InRate.Text,'8 Кбит/с');self.assertEqual(self.o.OutRate.Text,'2 Гбит/с')

    def test_disconnect(self):
        for i in range(3):self.tick(i)
        self.assertIsNotNone(self.o.Adapter)
        self.assertEqual(self.o.Adapter.Text,'Ethernet')
        self.d.Status=-1;self.tick(3);self.assertEqual(self.o.OutRate.Text,'—')
        self.d.Status=1;self.tick(4);self.assertEqual(self.o.InRate.Text,'—')
        self.tick(5);self.assertEqual(self.o.OutRate.Text,'0 бит/с')
        self.d.Guid='B';self.tick(6);self.assertEqual(self.o.InRate.Text,'—')
        self.assertNotIn('Line ',str(list(self.o.InPlot.values())))
        self.d.Alias='VPN';self.tick(7);self.assertEqual(self.o.InRate.Text,'—')
        self.v.Link='0';self.d.Alias='0';self.tick(8);self.tick(9);self.assertEqual(self.o.InRate.Text,'—')
    def test_gaps(self):
        for t in (0,1,2,5,6,7):self.tick(t)
        self.assertIsNotNone(self.o.InPlot)
        def count(side):return sum(str(v).startswith('Line ') for v in self.o[side+'Plot'].values())
        self.assertEqual(count('In'),2);self.assertEqual(count('Out'),2)
        self.d.InBits=None;self.tick(8);self.assertEqual(count('In'),2);self.assertEqual(count('Out'),3)
        self.tick(62);self.assertEqual(count('In'),1)
        self.tick(70);self.assertEqual(count('Out'),0)
        self.tick(1);self.assertEqual(count('In'),0)

    def test_same_second(self):
        self.tick(0);self.tick(1);self.tick(2);self.tick(2)
        self.assertEqual(self.o.InRate.Text,'1,25 Мбит/с')
        self.assertEqual(sum(v.startswith('Line ') for v in self.o.InPlot.values()),1)
        self.d.Status=0;self.tick(2);self.assertEqual(self.o.InRate.Text,'—')
    def test_replay(self):
        rows=[dict(sec=i,rx=(i%7)*100000,tx=(i%11)*50000) for i in range(1,61)]
        self.assertEqual([r['sec'] for r in rows],list(range(1,61)))
        self.tick(0)
        for row in rows:
            self.assertEqual(set(row),{'sec','rx','tx'})
            self.d.InBits=row['rx'];self.d.OutBits=row['tx'];self.tick(row['sec'])
        for side in ('In','Out'):
            self.assertEqual(sum(v.startswith('Line ') for v in self.o[side+'Plot'].values()),59)
    def test_midnight(self):
        self.tick(0);self.assertIsNotNone(self.o.DayIn);self.assertEqual(self.o.DayIn.Text,'—')
        self.d.DayGuid='A';self.d.LocalDate=20261231;self.d.DayState=1
        self.d.InBytes=1250000;self.d.OutBytes=0
        self.tick(1);self.assertEqual(self.o.DayIn.Text,'1,25 МБ');self.assertEqual(self.o.DayOut.Text,'0 Б')
        self.g.day='20270101';self.tick(2);self.assertEqual(self.o.DayIn.Text,'—')
        self.d.LocalDate=20270101;self.d.DayState=2;self.tick(3)
        self.assertIn('неполный день',self.o.DayNote.Text)
        self.d.DayGuid='B';self.tick(4);self.assertEqual(self.o.DayOut.Text,'—')
    def test_ping(self):
        self.tick(1);self.assertIsNotNone(self.o.Latency);self.assertEqual(self.o.Latency.Text,'выключен')
        self.assertIsNone(self.o.Probe)
        self.v.PingTarget='host.invalid';self.tick(2);self.assertEqual(self.o.Probe.Disabled,'0')
        self.d.Probe=0;self.tick(3);self.assertEqual(self.o.Latency.Text,'—')
        self.v.Reply='1';self.tick(4);self.assertEqual(self.o.Latency.Text,'0 мс')
        self.d.Probe=30000;self.tick(5);self.assertEqual(self.o.Latency.Text,'нет ответа')
        self.d.Status=-1;self.tick(6);self.assertEqual(self.o.Probe.Disabled,'1');self.assertEqual(self.o.Latency.Text,'—')

    def config(self,w):
        c=configparser.ConfigParser(interpolation=None);c.optionxform=str
        self.assertTrue(c.read(root/f'Glass/Network/Network-{w}.ini',encoding='utf-16'),'missing INI')
        self.v.Inset=int(c['Variables']['Inset']);self.v.Span=int(c['Variables']['Span']);self.g.Initialize()
        return c
    def test_sources(self):
        for w in (400,320):
            c=self.config(w)
            self.assertEqual(c['Rainmeter']['Update'],'1000')
            for side in ('In','Out'):
                m=c[side+'Bits'];self.assertEqual((m['Measure'],m['Interface'],m['UseBits']),('Net'+side,'#Link#','1'))
                self.assertNotIn('Cumulative',m)
            for k in ('Guid','Alias','Status'):self.assertEqual(c[k]['SysInfoData'],'#Link#')
            self.assertEqual(c['Probe']['Disabled'],'1');self.assertEqual(c['Probe']['DestAddress'],'#PingTarget#')
            self.assertIn('\nPingTarget=\n',(res/'Settings.inc').read_text('utf-16'))
    def test_layout(self):
        fonts=[]
        for w in (400,320):
            c=self.config(w)
            from draw import render
            fonts.append({n:(c[n]['FontSize'],c[n].get('InlineSetting')) for n in c if 'FontSize' in c[n]})
            self.assertEqual(len(fonts[-1]),17)
            for t in range(63):self.tick(t)
            self.assertEqual(render(c,self.o).width,w)
            self.d.InBits=999400000000;self.d.OutBits=999400000000;self.tick(63)
            self.assertEqual(render(c,self.o).width,w)
        self.assertEqual(*fonts)

if __name__=='__main__':unittest.main(verbosity=2)
