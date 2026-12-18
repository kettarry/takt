import configparser,unittest
from pathlib import Path
here=Path(__file__).resolve().parent
from lupa.lua51 import LuaRuntime
root=here.parents[1]/'Skins/Takt'
res=root/'@Resources/Glass/CPU'
class CPU(unittest.TestCase):
    def setUp(self,w=400):
        lua=LuaRuntime(); self.g=lua.globals()
        path=res/'CPU.lua'
        self.assertTrue(path.exists(),'missing CPU.lua')
        lua.execute(path.read_text('utf-16'))
        self.g.width=w
        lua.execute('''
        d={Brand='7th Gen Demo(R) Core(TM) X',Total=100,Snapshot=''};o={}
        os.time=function() return now end
        SKIN={GetVariable=function(_,k) assert(k=='Width');return tostring(width) end,
          GetMeasure=function(_,k) if d[k]~=nil then return {GetValue=function()return d[k] end,GetStringValue=function()return tostring(d[k]) end} end end,
          Bang=function(_,b,m,k,v) if b=='!SetOption' then o[m]=o[m] or {};o[m][k]=v else assert(b=='!UpdateMeter' or b=='!Redraw') end end}
        ''')
        self.o,self.d=self.g.o,self.g.d;self.g.Initialize()
    def tick(self,t):
        self.g.now=t;self.g.Update()
    def test_resource_encoding(self):
        raw=(res/'CPU.lua').read_bytes()
        self.assertTrue(raw.startswith(b'\xff\xfe'))
        self.assertEqual(raw[2:].decode('utf-16-le').replace('\r\n','\n'),(here/'CPU.lua').read_text('utf8'))
    def test_ring_shapes(self):
        import math
        for w,centers in ((320,(82,238)),(400,(105,295))):
            self.setUp(w)
            for n in (0,25,50,51,75,99,100):
                self.d.Total=n
                self.d.Snapshot=f'{n+1}|{n}|2450|0|1|N:0'
                self.tick(n+1)
                for key,x in zip(('Shape','Shape2'),centers):
                    with self.subTest(width=w,ring=key,value=n):
                        shape=self.o.Rings[key]
                        if n==75 and __name__=='__main__':print(f'{w} {key}={shape}')
                        if n==0:
                            self.assertEqual(shape,'Rectangle 0,0,1,1 | Fill Color 00000000 | StrokeWidth 0')
                            continue
                        geometry=shape.split(' | ')[0]
                        if n==100:
                            self.assertEqual(geometry,f'Ellipse {x},118,62')
                            continue
                        kind,args=geometry.split()
                        self.assertEqual(kind,'Arc')
                        sx,sy,ex,ey,rx,ry,*flags=map(float,args.split(','))
                        self.assertEqual((sx,sy,rx,ry),(x,56,62,62))
                        angle=math.radians(3.6*n-90)
                        self.assertAlmostEqual(ex,x+62*math.cos(angle),delta=0.00051)
                        self.assertAlmostEqual(ey,118+62*math.sin(angle),delta=0.00051)
                        # RotationAngle, SweepDirection, ArcSize, ShapeEnding
                        self.assertEqual(flags,[0,0,int(n>50),0],geometry)
    def test_native(self):
        self.tick(1);o=self.o
        self.assertEqual(o.Model.Text,'Demo Core X'); self.assertEqual(o.Load.Text,'100 %')
        self.assertIn('Ellipse',o.Rings.Shape)
        self.assertEqual(o.Temp.Text,'— °C'); self.assertEqual(o.Clock.Text,'— ГГц');self.assertEqual(o.Power.Text,'— Вт')
        self.assertEqual(o.Missing.Hidden,'0');self.assertEqual(o.Cell1.Hidden,'1')
        self.d.Total=None;self.tick(2);self.assertEqual(o.Load.Text,'— %')
        self.d.Total=0;self.tick(3);self.assertEqual(o.Load.Text,'0 %')
        self.assertNotIn('Line ',str(list(o.Plot.values())))
        self.tick(4);self.assertIn('Line ',str(list(o.Plot.values())))
        self.tick(6);self.assertEqual(str(list(o.Plot.values())).count('Line '),1)
        self.tick(65);self.assertNotIn('Line ',str(list(o.Plot.values())))
    def frame(self,values,t=10):
        self.d.Snapshot=f'{t}|100|2450|0|{len(values)}|'+','.join(values);self.tick(t)
    def test_pages(self):
        for w in (320,400):
            for n in (1,32,33,64,128):
                self.setUp(w);self.frame(['N:100']*n);o=self.o
                self.assertEqual(o.Cell1.Text,' ');self.g.Toggle()
                for start in range(0,n,32):
                    for i in range(1,33):
                        cell=o[f'Cell{i}'];self.assertEqual(cell.Hidden,str(int(start+i>n)))
                        if start+i<=n:
                            self.assertEqual(cell.Text,'100');self.assertEqual(cell.ToolTipText,f'Ядро {start+i} · 100 %')
                    self.g.Page(1)
                self.assertIn(f'Ядро {start+1} ·',o.Cell1.ToolTipText)
                for _ in range(5):self.g.Page(-1)
                self.assertIn('Ядро 1 ·',o.Cell1.ToolTipText)
    def test_narrow_hybrid(self):
        self.setUp(320);self.frame(['P:100']*8+['E:100']*8)
        for _ in range(2):
            self.assertEqual(self.o.Row1.Text,'P 1–8');self.assertEqual(self.o.Row2.Text,'E 9–16')
            for i in range(1,17):self.assertGreaterEqual(int(self.o['Cell'+str(i)].W),26)
            self.g.Toggle()
    def test_channels(self):
        self.frame(['P:0','E:-','E:9.25']);o=self.o
        self.assertEqual((o.Temp.Text,o.Clock.Text,o.Power.Text),('100 °C','2,45 ГГц','0 Вт'))
        self.assertEqual(o.Cell3.ToolTipText,'E 3 · 9,25 %');self.g.Toggle()
        self.assertEqual((o.Cell1.Text,o.Cell2.Text),('0','—'))
        self.tick(14);self.assertEqual(o.Missing.Hidden,'0');self.assertEqual(o.Temp.Text,'— °C')
        for bad in ('14|-|-|-|2|P:1','14|-|-|-|1|X:2','14|-|-|-|1|N:0,N:0'):
            self.d.Snapshot=bad;self.tick(14);self.assertEqual(o.Missing.Hidden,'0')
    def replay(self):
        from datetime import datetime
        cores=[{'Slots':[2*i,2*i+1]} for i in range(8)]
        cores.extend({'Slots':[i]} for i in range(16,24))
        data=dict(cpu='Demo Hybrid',labels=list('PPPPPPPPEEEEEEEE'),cores=cores,samples=[])
        for second in range(61):
            base=second%50
            logical={i:base+i for i in range(24)}
            expected=[base+2*i+0.5 for i in range(8)]+list(range(base+16,base+24))
            if second==60:
                del logical[2],logical[7]
                expected[1]=expected[3]=None
            data['samples'].append(dict(utc=f'2024-01-01T00:{second//60:02}:{second%60:02}+00:00',
                                        logical=logical,corePct=expected,valid=len(logical)))
        self.d.Brand=data['cpu'];self.assertEqual(data['labels'],['P']*8+['E']*8)
        slots=[s for c in data['cores'] for s in c['Slots']];self.assertEqual(len(set(slots)),len(slots))
        for r in data['samples']:
            t=int(datetime.fromisoformat(r['utc']).timestamp());lp=r['logical'];values=[]
            for c,label,pct in zip(data['cores'],data['labels'],r['corePct'],strict=True):
                a=[lp.get(s) for s in c['Slots']]
                if None in a:self.assertIsNone(pct)
                else:self.assertAlmostEqual(sum(a)/len(a),pct,places=2)
                values.append(label+':'+('-' if pct is None else str(pct)))
            self.d.Total=sum(lp.values())/len(slots) if r['valid']==len(slots) else None
            self.d.Snapshot=f'{t}|-|-|-|16|'+','.join(values);self.tick(t)
    def test_partial_hybrid(self):
        self.replay();self.g.Toggle();o=self.o
        self.assertEqual(o.Load.Text,'— %');self.assertEqual(o.Cell2.Text,'—');self.assertEqual(o.Cell4.Text,'—')
        self.assertEqual(o.Row1.Text,'P 1–8');self.assertEqual(o.Row2.Text,'E 9–16');self.assertEqual(o.Cell17.Hidden,'1')
    def config(self,w):
        c=configparser.ConfigParser(interpolation=None);c.optionxform=str
        self.assertTrue(c.read(root/f'Glass/CPU/CPU-{w}.ini',encoding='utf-16'))
        return c
    def test_skins(self):
        fonts=[]
        for w in (400,320):
            c=self.config(w);self.setUp(w);self.frame(['P:100']*17+['E:100']*111);self.g.Toggle()
            self.assertEqual(c['Total']['Measure'],'CPU');self.assertEqual(c['Total']['Processor'],'0')
            self.assertEqual(c['Brand']['RegValue'],'ProcessorNameString')
            self.assertEqual(int(c['Glass']['W']),w)
            fonts.append({m:tuple(c[m].get(k) for k in ('FontSize','FontFace','FontWeight','InlineSetting')) for m in c if 'FontSize' in c[m]})
            for k,cmd in [('Mode','Toggle()'),('Next','Page(1)'),('Prev','Page(-1)')]:self.assertIn(cmd,c[k]['LeftMouseUpAction'])
            for a,b in [('Load','Clock'),('Temp','Power')]:
                self.assertEqual(c[a]['X'],c[b]['X']);self.assertTrue(c[b]['ToolTipText'])
            self.assertEqual(fonts[-1]['Load'],fonts[-1]['Temp'])
            for _ in range(4):
                self.assertFalse(set(self.o.keys())-set(c.sections()))
                for i in range(1,33):
                    cell=self.o[f'Cell{i}'];x,y,b,h=[int(cell[k]) for k in ('X','Y','W','H')]
                    self.assertTrue(b>=26 and x+b/2<=w and y+h<int(self.o.Clock.Y))
                self.g.Page(1)
        self.assertEqual(*fonts)
    def test_fallback(self):
        capture=dict(model='Demo CPU',samples=[(i,i*7%101) for i in range(1,62)])
        self.d.Brand=capture['model']
        self.assertEqual([t for t,v in capture['samples']],list(range(1,62)))
        for t,v in capture['samples']:self.d.Total=v;self.tick(t)
        self.assertEqual(self.o.Missing.Hidden,'0');self.assertEqual(str(list(self.o.Plot.values())).count('Line '),60)
if __name__=='__main__':unittest.main(verbosity=2)
