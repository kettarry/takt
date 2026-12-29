import unittest, configparser
from pathlib import Path
here=Path(__file__).resolve().parent
from lupa.lua51 import LuaRuntime
root=here.parents[1]/'Skins/Takt'
res=root/'@Resources/Glass/Disks'
G=2**30

class Disks(unittest.TestCase):
    def setUp(self):
        self.lua=LuaRuntime(); self.g=self.lua.globals()
        self.assertEqual(self.g._VERSION,'Lua 5.1')
        self.assertTrue((res/'Disks.lua').exists(),'missing Disks.lua')
        self.lua.execute((res/'Disks.lua').read_text('utf-16'))
        self.lua.execute('''
        vars={Count=1,Volume1='X:',Volume2='F:',Volume3='W:',Span=280}
        data={Free1=25*2^30,Total1=100*2^30,Kind1=4}; names={}; opts={}
        SKIN={GetVariable=function(_,n) return vars[n] end,
        GetMeasure=function(_,n) if data[n]~=nil then return {GetValue=function() return data[n] end,
          GetStringValue=function() return names[n] end,GetMaxValue=function() return data['Total'..n:sub(-1)] end} end end,
        Bang=function(_,b,m,k,v) assert(b=='!SetOption');opts[m]=opts[m] or {};opts[m][k]=v end}
        ''')
        self.d=self.g.data; self.o=self.g.opts; self.v=self.g.vars

    def test_capacity(self):
        self.g.Update()
        self.assertEqual(self.o.Space1.Text,'75 / 100 ГБ')
        self.assertIn('0,0,210,12',self.o.Bar1.Shape)
        for f in (0,100):
            self.d.Free1=f*G; self.g.Update()
            self.assertEqual(self.o.Space1.Text,f'{100-f} / 100 ГБ')
            self.assertEqual(self.o.Bar1.Hidden,'1' if f==100 else '0')
            if not f:self.assertIn('0,0,280,12',self.o.Bar1.Shape)
        for f in (None,-1,101*G,float('nan')):
            self.d.Free1=f; self.g.Update()
            self.assertEqual(self.o.Space1.Text,'— / — ГБ'); self.assertEqual(self.o.Bar1.Hidden,'1')

    def test_near_full_activity(self):
        self.g.names.Idle1='X:'; self.d.Idle1=0.05; self.g.Update()
        self.assertNotEqual(self.o.Active1.Text,'100 %')

    def test_io(self):
        for k in ['Idle1','Read1','Write1']: self.g.names[k]='X:'
        self.d.Idle1=75; self.d.Read1=2**19; self.d.Write1=1
        self.g.Update()
        def values(): return [self.o[k].Text for k in ('Active1','Reading1','Writing1')]
        self.assertEqual(values(),['25 %','0,5 МБ/с','<0,1 МБ/с'])
        self.d.Idle1=100; self.g.Update(); self.assertEqual(values()[0],'0 %')
        for bad in [None,-1,0,float('inf'),float('nan')]:
            self.d.Idle1=self.d.Read1=self.d.Write1=bad; self.g.Update()
            self.assertEqual(values(),['— %','— МБ/с','— МБ/с'])
        self.d.Idle1=101; self.d.Read1=10; self.g.names.Read1='W:'; self.g.Update()
        self.assertEqual(values()[:2],['— %','— МБ/с'])
        self.d.Idle1=self.d.Read1=self.d.Write1=0
        self.g.names.Read1='X:'; self.d.Verified1=1; self.g.Update()
        self.assertEqual(values(),['100 %','0 МБ/с','0 МБ/с'])
        self.d.Total1=0; self.g.Update(); self.assertEqual(values(),['— %','— МБ/с','— МБ/с'])

    def test_mapping(self):
        self.v.Count=3; self.g.Update()
        self.assertEqual(self.o.Letter3.Text,'W:'); self.assertEqual(self.o.Space3.Text,'— / — ГБ')
        self.assertEqual(self.o.Temp1.Text,'— °C'); self.assertEqual(self.o.Media.Text,'—')
        self.d.Kind3=4; self.d.Free3=0; self.d.Total3=500*G; self.g.Update()
        self.assertEqual(self.o.Space3.Text,'500 / 500 ГБ')
        self.d.Kind3=1; self.g.Update(); self.assertEqual(self.o.Space3.Text,'— / — ГБ')
        self.d.Thermal1=36; self.d.SSD1=1; self.g.names.Thermal1='W:'; self.g.Update()
        self.assertEqual(self.o.Temp1.Text,'— °C')
        self.v.Count=1; self.g.names.Thermal1=self.g.names.SSD1='X:'; self.g.Update()
        self.assertEqual(self.o.Temp1.Text,'36 °C'); self.assertEqual(self.o.Media.Text,'SSD')
        self.d.Thermal1=None; self.d.SSD1=None; self.g.Update()
        self.assertEqual(self.o.Temp1.Text,'— °C'); self.assertEqual(self.o.Media.Text,'—')

    def load(self,w,n):
        p=root/f'Glass/Disks/Disks-{w}.ini'
        self.assertTrue(p.exists(),p)
        c=configparser.ConfigParser(interpolation=None); c.optionxform=str
        text=p.read_text('utf-16')
        c.read_string(text)
        for name in ['Settings','Sources']:
            self.assertEqual(c['Variables']['@Include'+name],'#@#Glass\\Disks\\'+name+'.inc')
            c.read_string((res/(name+'.inc')).read_text('utf-16'))
        for k,v in c['Variables'].items(): self.v[k]=v
        self.assertEqual((self.v.Count,self.v.Volume1,self.v.Volume2),('2','C:','D:'))
        self.v.Count=n
        for i in '123':
            self.assertEqual(c['Caption'+i]['Text'],'Занято')
            self.assertIn('занятое',c['Space'+i]['ToolTipText'])
            for k in ['Kind','Free','Total']:
                m=c[k+i]; self.assertEqual((m['Measure'],m['Drive'],m['Disabled']),('FreeDiskSpace','#Volume'+i+'#',f'(#Count# < {i})'))
            self.assertEqual(c['Total'+i]['Total'],'1'); self.assertEqual(c['Kind'+i]['Type'],'1')
            for k,t in [('Idle','% Idle Time'),('Read','Disk Read Bytes/sec'),('Write','Disk Write Bytes/sec')]:
                m=c[k+i]; self.assertEqual((m['Plugin'],m['Category'],m['Counter'],m['Name']),('UsageMonitor','LogicalDisk',t,'#Volume'+i+'#'))
                self.g.names[k+i]=self.v['Volume'+i]
            self.assertEqual(c['Verified'+i]['Formula'],'0')
        return c

    def replay(self,w):
        c=self.load(w,2)
        sample={'locale':'ru-RU','rows':{self.v['Volume'+str(i)]:dict(Total=i*128*G,Free=i*32*G,
                Idle=20*i,Read=i*2**20,Write=i*2**19,Verified=1) for i in (1,2)}}
        self.assertEqual(sample['locale'],'ru-RU')
        for i in '12':
            row=sample['rows'][self.v['Volume'+i]]; self.d['Kind'+i]=4
            for k,v in row.items(): self.d[k+i]=v
        self.g.Update()
        for i in '12':
            r=sample['rows'][self.v['Volume'+i]]
            self.assertEqual(self.o['Space'+i].Text,f"{round((r['Total']-r['Free'])/G)} / {round(r['Total']/G)} ГБ")
        return c

    def test_windows(self):
        for w in [400,320,256,224]: self.replay(w)

    def test_layout(self):
        for n in (1,2,3):
            fonts=[]
            for w in (400,320):
                c=self.load(w,n)
                fonts.append({k:tuple(c[k][a] for a in ('FontFace','FontSize','FontWeight')) for k in c if c[k].get('Meter')=='String'})
                for i in '123':
                    for k,v in dict(Kind=4,Total=99999*G,Free=88888*G,Idle=0.01,Read=99999*2**20,Write=99999*2**20,Thermal=150).items(): self.d[k+i]=v
                    self.g.names['Thermal'+i]=self.v['Volume'+i]
                self.g.Update()
                from draw import render
                im=render(c,self.o,n); self.assertEqual(im.width,w)
            self.assertEqual(*fonts)

if __name__=='__main__': unittest.main(verbosity=2)
