import unittest, configparser
from pathlib import Path
here=Path(__file__).resolve().parent
from lupa.lua51 import LuaRuntime
root=here.parents[1]/'Skins/Takt'
res=root/'@Resources/Glass/Memory'
G=2**30

class Memory(unittest.TestCase):
    def setUp(self):
        self.lua=LuaRuntime()
        self.g=self.lua.globals()
        self.assertTrue((res/'Memory.lua').exists(),'missing Memory.lua')
        self.lua.execute((res/'Memory.lua').read_text('utf-16'))
        self.lua.execute('''
        data={TotalRAM=32*2^30,UsedRAM=8*2^30,FreeRAM=24*2^30,CacheBytes=2^30,CacheState=2}
        opts={}
        SKIN={GetVariable=function(_,n) return vars[n] end,
          GetMeasure=function(_,n) return {GetValue=function() return data[n] end} end,
          Bang=function(_,b,m,k,v) assert(b=='!SetOption');opts[m]=opts[m] or {};opts[m][k]=v end}
        vars={Inset=18,Span=364}
        os.time=function() return now end
        ''')
        self.g.Initialize()
        self.o=self.g.opts
        self.d=self.g.data

    def tick(self,t):
        self.g.now=t
        self.g.Update()

    def test_ram(self):
        self.tick(1)
        self.assertEqual([self.o[k].Text for k in ['Capacity','Used','Free','Cache']],['32 ГБ','8,0 ГБ','24,0 ГБ','1,0 ГБ'])
        for n in (0,32):
            self.d.UsedRAM=n*G; self.d.FreeRAM=(32-n)*G
            self.tick(n+2)
            self.assertEqual(self.o.Used.Text,f'{n},0 ГБ')
        for bad in (None,-1,33*G,float('nan'),0):
            self.d.UsedRAM=bad
            self.tick(42)
            self.assertEqual(self.o.Used.Text,'—')
        self.d.CacheBytes=0
        self.tick(43)
        self.assertEqual(self.o.Cache.Text,'—')

    def test_pages(self):
        self.tick(1)
        self.assertIsNotNone(self.o.Pages)
        self.assertEqual(self.o.Pages.Text,'—')
        for state,u,t,expected in [(1,0,0,'Отключён'),(2,0,8192,'0,0 / 8,0 ГБ'),(2,1,8192,'<0,1 / 8,0 ГБ'),(2,2048,1024,'—'),(2,None,1024,'—'),(0,0,0,'—')]:
            self.d.PageState=state; self.d.PageUsedMiB=u; self.d.PageSizeMiB=t
            self.tick(2)
            self.assertEqual(self.o.Pages.Text,expected)

    def test_history(self):
        def visible():
            return [v for k,v in self.o.Plot.items() if k.startswith('Shape') and '00000000' not in v]
        self.tick(100)
        self.assertIsNotNone(self.o.Plot)
        self.assertEqual(len(visible()),1)
        self.assertIn('Ellipse 382,268',visible()[0])
        self.tick(101); self.tick(101)
        self.assertEqual(len(visible()),2)
        self.assertTrue(any(v.startswith('Line ') for v in visible()))
        self.d.UsedRAM=None; self.tick(102)
        self.d.UsedRAM=8*G; self.tick(103)
        self.assertEqual(len(visible()),3)
        self.assertEqual(sum(v.startswith('Line ') for v in visible()),1)
        self.tick(163)
        self.assertEqual(len(visible()),1)
        self.assertTrue(visible()[0].startswith('Ellipse'))
        for n in range(164,224): self.tick(n)
        self.assertEqual(len(visible()),60)
        self.tick(3); self.assertEqual(len(visible()),1)
        self.d.TotalRAM=0; self.tick(4); self.assertFalse(visible())

    def test_area_gaps(self):
        self.tick(1)
        self.assertIsNotNone(self.o.Area)
        self.assertIn('00000000',self.o.Area.Shape)
        for t in (2,5,6): self.tick(t)
        self.assertEqual(self.o.Area.Shape.split(' |')[0],'Path Surface')
        self.assertIn('LineTo 357,276 | LineTo 376,276',self.o.Area.Surface)
        self.tick(66)
        self.assertIn('00000000',self.o.Area.Shape)

    def test_confirmed_zero(self):
        self.d.CacheBytes=0; self.d.CacheState=1
        self.tick(100)
        self.assertEqual(self.o.Cache.Text,'0,0 ГБ')
        self.d.CacheBytes=G; self.d.CacheState=0
        self.tick(101)
        self.assertEqual(self.o.Cache.Text,'—')

    def test_strip(self):
        self.tick(1)
        self.assertIsNotNone(self.o.Fill)
        for n in [8,0,32,None]:
            self.d.UsedRAM=n*G if n is not None else None
            self.d.FreeRAM=(32-(n or 0))*G; self.tick(2)
            self.assertEqual(sum('9CE3F2' in v for v in self.o.Fill.values()),n or 0)

    def replay(self,c):
        self.g.vars=self.lua.table_from(dict(c['Variables'].items()))
        self.g.Initialize()
        log=dict(cache=3*G,samples=[dict(time=i,total=16*G,used=(4+i%8)*G,free=(12-i%8)*G)
                                    for i in range(1,62)])
        self.d.CacheBytes=log['cache']
        for s in log['samples']:
            self.d.TotalRAM=s['total']; self.d.UsedRAM=s['used']; self.d.FreeRAM=s['free']
            self.tick(s['time'])
            for k,raw in [('Used',s['used']),('Free',s['free']),('Cache',log['cache'])]:
                self.assertEqual(self.o[k].Text,('%.1f ГБ'%(raw/G)).replace('.',','))

    def test_compact(self):
        for w,h,a,base,dy,bar,pt in [(256,228,12,216,30,91,19.5),(224,216,9,205,26,85,17.25)]:
            with self.subTest(w=w):
                c=ini(w)
                self.assertIn('Glass',c.sections())
                self.assertEqual((c['Rainmeter'].getint('SkinWidth'),c['Rainmeter'].getint('SkinHeight')),(w,h))
                self.assertEqual(c['Used'].getfloat('FontSize'),pt)
                self.assertEqual(c['Title']['Text'],'Память')
                for n in ('TotalRAM','UsedRAM','FreeRAM','CacheState','CacheBytes','Logic'):
                    self.assertEqual(dict(c[n]),dict(ini(320)[n]))
                self.replay(c)
                self.d.PageState=2; self.d.PageSizeMiB=8192; self.d.PageUsedMiB=2048
                self.d.TotalRAM=32*G; self.d.UsedRAM=32*G; self.d.FreeRAM=0
                for i in range(61): self.tick(i)
                self.assertEqual(self.o.Pages.Text,'2,0 / 8 ГБ')
                self.assertIn(f'Rectangle {a},{bar},',self.o.Fill.Shape)
                self.assertIn(f'Ellipse {a},{base-dy},',self.o.Plot.Shape)
                self.assertIn(f',{w-a},{base-dy} |',self.o.Plot.Shape60)
                self.assertIn(f'LineTo {w-a},{base-dy} | LineTo {w-a},{base}',self.o.Area.Surface)
                for i in range(3):
                    y=base-dy+i*dy//2; x=a+(i+1)*(w-2*a)//4
                    self.assertEqual(c['Glass'][f'Shape{36+i}'].split(' |')[0],f'Line {a},{y},{w-a},{y}')
                    self.assertEqual(c['Glass'][f'Shape{39+i}'].split(' |')[0],f'Line {x},{base-dy},{x},{base}')
                for key in ('History','Scale'):
                    self.assertEqual(c[key].getint('Y'),base-dy-10)
                render(c,self.o)

    def test_header(self):
        for w,a,y in [(256,12,20),(224,9,18)]:
            with self.subTest(w=w):
                c=ini(w)
                self.g.vars=self.lua.table_from(dict(c['Variables'])); self.g.Initialize()
                for total in (2048,0):
                    self.d.TotalRAM=total*G; self.d.UsedRAM=self.d.FreeRAM=total*G/2
                    self.tick(total)
                    self.assertEqual(self.o.Capacity.Text,'2048 ГБ' if total else '—')
                    render(c,self.o)
                    for key,x,align in [('Title',a,'LeftCenter'),('Capacity',w-a,'RightCenter')]:
                        s=dict(c[key]) | dict(self.o[key] or {})
                        self.assertEqual((int(s['X']),int(s['Y']),s['StringAlign']),(x,y,align))

    def test_ini(self):
        fonts=[]
        for w in [400,320]:
            c=ini(w)
            self.assertIn('Glass',c)
            self.assertEqual(c['Glass'].getint('W'),w)
            self.assertEqual(c['TotalRAM']['Total'],'1'); self.assertEqual(c['FreeRAM']['InvertMeasure'],'1')
            self.assertEqual([c[n]['Measure'] for n in ['TotalRAM','UsedRAM','FreeRAM']],['PhysicalMemory']*3)
            self.assertEqual(c['CacheBytes']['Counter'],'Cache Bytes')
            self.replay(c)
            fonts.append({n:(c[n]['FontSize'],c[n].get('InlineSetting')) for n in c if c[n].get('Meter')=='String'})
            self.assertEqual(fonts[-1]['Used'],('24','Size | 12'))
            for name,opts in self.o.items():
                self.assertEqual(c[name]['DynamicVariables'],'1')
                for key in opts: self.assertIn(key,c[name])
            for val in [32,128,1024]:
                self.d.TotalRAM=val*G; self.d.UsedRAM=self.d.FreeRAM=val*G/2
                self.d.PageState=2; self.d.PageUsedMiB=self.d.PageSizeMiB=1024**2
                self.tick(10)
                render(c,self.o)
        self.assertEqual(*fonts)

def ini(w):
    c=configparser.ConfigParser(interpolation=None); c.optionxform=str
    c.read(root/f'Glass/Memory/Memory-{w}.ini',encoding='utf-16')
    return c

from draw import render
if __name__=='__main__': unittest.main(verbosity=2)
