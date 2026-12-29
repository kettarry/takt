import unittest, sys, math
from pathlib import Path
import test_cpu
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'gpu'))
import test_gpu, test_layout


def fixture(kind,w):
    n=(test_cpu.CPU if kind=='CPU' else test_gpu.GPU)()
    n.setUp(w)
    return n


def config(kind,w):
    return test_cpu.CPU().config(w) if kind=='CPU' else test_layout.config(w)


def feed(n,t,v,clock=4900,power=136,cores=None):
    if isinstance(n,test_cpu.CPU):
        n.d.Total=v
        if cores is None: cores=[k+':'+str(v) for k in 'P'*8+'E'*8]
        n.d.Snapshot=f'{t}|{v}|{clock}|{power}|{len(cores)}|'+','.join(cores)
        n.tick(t)
    else:
        n.tick(t,f'{t}|A|Synthetic Adapter|{v}|{v}|{clock}|{power}|{v*128}|12800|{v}|{v*99}')


class Small(unittest.TestCase):
    def test_all_counts_and_loss(self):
        for w,h,top in ((224,248,109),(256,250,110)):
            c=config('CPU',w);n=fixture('CPU',w)
            self.assertEqual(c['Rainmeter']['DynamicWindowSize'],'0')
            def bounds():
                for m in ('Glass','Bars','Plot'):
                    self.assertEqual(int(n.o[m].H),h)
                self.assertEqual(int(n.o.Clock.Y),int(c['Clock']['Y']))
                self.assertEqual(int(n.o.History.Y),int(c['History']['Y']))
            for count in range(129):
                cores=(['P:100','E:-','N:12.345']*43)[:count]
                feed(n,1,100,cores=cores)
                for start in range(0,max(1,count),16):
                    for numbers in (False,True):
                        bounds()
                        self.assertEqual(n.o.Missing.Hidden,str(int(count>0)))
                        self.assertEqual(n.o.Mode.Text,'Полосы' if numbers else 'Числа')
                        right=0
                        for i in range(16):
                            cell=n.o[f'Cell{i+1}'];idx=start+i
                            self.assertEqual(cell.Hidden,str(int(idx>=count)))
                            for j in (2*i+1,2*i+2):
                                bar=n.o.Bars['Shape' if j==1 else f'Shape{j}']
                                self.assertEqual('00000000' in bar,numbers or idx>=count or idx%3==1)
                            if idx>=count:continue
                            label,value=('P','100 %') if idx%3==0 else ('E','нет данных') if idx%3==1 else ('Ядро','12,345 %')
                            self.assertEqual(cell.ToolTipText,f'{label} {idx+1} · {value}')
                            self.assertEqual(cell.Text,('100','—','12')[idx%3] if numbers else (' ','—',' ')[idx%3])
                            y=int(cell.Y);x=int(cell.X);half=int(cell.W)/2
                            self.assertEqual(y,top+24+19*(i//8))
                            self.assertLessEqual(y+int(cell.H),top+62)
                            self.assertGreaterEqual(x-half,right if i%8 else int(c['Row1']['X'])+12)
                            right=x+half;self.assertLessEqual(right,w-int(c['Row1']['X']))
                        n.g.Toggle()
                    n.g.Page(1)
                n.tick(5);bounds()
                self.assertEqual((n.o.Cell1.Hidden,n.o.Next.Hidden,n.o.Missing.Hidden),('1','1','0'))
                self.assertTrue(all('00000000' in v for k,v in n.o.Bars.items() if k.startswith('Shape')))

    def test_fixed_grid(self):
        for w,h in ((256,250),(224,248)):
            with self.subTest(w=w):
                n=fixture('CPU',w);feed(n,1,100);n.g.Toggle()
                self.assertEqual(int(n.o.Glass.H),h)
                c=config('CPU',w)
                self.assertEqual(int(c['Rainmeter']['SkinHeight']),h)
                self.assertEqual(c['Title']['Text'],'Ядра · 3 с, %')
                self.assertEqual((n.o.Row1.Text,n.o.Row2.Text,n.o.Mode.Text),('P','E','Полосы'))
                self.assertTrue(all('00000000' in v for k,v in n.o.Bars.items() if k.startswith('Shape')))
                n.g.Toggle();self.assertEqual(n.o.Mode.Text,'Числа')
                self.assertIn('FFFFFF26',n.o.Bars.Shape)

    def test_compact_mixed(self):
        for w,h in ((256,250),(224,248)):
            for kinds in ('P'*6+'E'*10,'PEN'*5+'N','N'*16,'P'*8+'E'*8):
                n=fixture('CPU',w);feed(n,1,25,cores=[k+':25' for k in kinds])
                self.assertEqual(int(n.o.Glass.H),h)
                self.assertEqual(n.o.Row3.Hidden,'1')
                tips={n.o['Cell'+str(i)].ToolTipText for i in range(1,17)}
                for i,k in enumerate(kinds,1):
                    label='Ядро' if k=='N' else k
                    self.assertIn(f'{label} {i} · 25 %',tips)
                if kinds=='P'*8+'E'*8:self.assertEqual(n.o.Row2.Text,'E')

    def test_binding_and_freshness(self):
        for w in (224,256):
            c=config('CPU',w)
            self.assertEqual(c['Total']['Measure'],'CPU')
            self.assertIn('3 секунды',c['Title']['ToolTipText'])
            for m,cmd in [('Mode','Toggle()'),('Next','Page(1)'),('Prev','Page(-1)')]:
                self.assertIn(cmd,c[m]['LeftMouseUpAction'])
            for kind,section in [('CPU','Total'),('GPU','Variables')]:
                self.assertEqual(config(kind,w)[section]['@Include'+kind],fr'#@#Glass\{kind}\Snapshot.inc')
            n=fixture('CPU',w);feed(n,1,10);n.d.Total=73;n.tick(2)
            self.assertEqual(n.o.Load.Text,'73%');self.assertIn('10 %',n.o.Cell1.ToolTipText)
            n.tick(5);self.assertEqual(n.o.Missing.Hidden,'0');self.assertEqual(n.o.Load.Text,'73%')

    def test_pages(self):
        for w in (224,256):
            for count in (1,8,16,17,32,64,127,128):
                n=fixture('CPU',w);feed(n,1,100,cores=[k+':100' for k in ('PEN'*43)[:count]])
                self.assertEqual(n.o.Cell1.Text,' ')
                self.assertEqual(n.o.Next.Hidden,str(int(count<=16)))
                n.g.Toggle()
                for start in range(0,count,16):
                    for i in range(1,min(16,count-start)+1):
                        cell=n.o['Cell'+str(i)]
                        self.assertEqual(cell.Text,'100');self.assertGreaterEqual(int(cell.W),21 if w==224 else 24)
                        self.assertLess(int(cell.Y)+int(cell.H),int(n.o.Clock.Y))
                    self.assertEqual(n.o.Range.Text,f'{start//16+1}/{math.ceil(count/16)}')
                    if count>16:self.assertEqual(n.o.Range.ToolTipText,f'{start+1}–{min(count,start+16)} из {count}')
                    n.g.Page(1)
                n.g.Page(-1); n.g.Toggle();self.assertEqual(n.o.Cell1.Text,' ')

    def test_gpu_panel(self):
        for w,y in ((224,131),(256,129)):
            n=fixture('GPU',w);feed(n,1,75)
            self.assertIn(f',{y},',n.o.Bar.Shape)
            self.assertEqual((n.o.Hot.Text,n.o.Fans.Text),('75 °C','7425 об/мин'))
            n.tick(2,'2|A|GPU|0|0|0|0|16777216|16777216|0|0')
            self.assertEqual(n.o.MemoryLabel.Text,'VRAM')
            n.tick(3);self.assertIn('—',n.o.Memory.Text)

    def test_sizes(self):
        for kind in ('CPU','GPU'):
            for w,h,x,y,pt in [(256,250,66,69,19.5),(224,248 if kind=='CPU' else 256,57,68,19.5)]:
                with self.subTest(kind=kind,w=w):
                    c=config(kind,w);n=fixture(kind,w);feed(n,1,80)
                    self.assertEqual(int(c['Rainmeter']['SkinWidth']),w)
                    p,head=(12,20) if w==256 else (9,18)
                    for m,xpos in [('Model',p),('Tag',w-p)]:
                        self.assertEqual((int(c[m]['X']),int(c[m]['Y'])),(xpos,head))
                        self.assertTrue(c[m]['StringAlign'].endswith('Center'))
                    self.assertEqual(c['Rainmeter']['Update'],'1000')
                    self.assertEqual(int(n.o.Glass.H if kind=='CPU' else c['Rainmeter']['SkinHeight']),h)
                    for m,k,pos in [('Load','Clock',x),('Temp','Power',w-x)]:
                        self.assertEqual((int(c[m]['X']),int(c[m]['Y']),float(c[m]['FontSize'])),(pos,y,pt))
                        self.assertEqual(c[m]['X'],c[k]['X'])
                        self.assertEqual(float(c[k]['FontSize']),12.75)
                    for m,opts in n.o.items():
                        self.assertEqual(c[m]['DynamicVariables'],'1')
                        for k in opts:
                            if k.startswith('Shape'):self.assertIn(k,c[m])

    def test_updates(self):
        for kind in ('CPU','GPU'):
            for w,x,y,r in [(256,66,69,35),(224,57,68,35)]:
                n=fixture(kind,w)
                for t,v in enumerate((0,50,51,75,99,100,0),1):
                    feed(n,t,v,4900+t*10,t)
                    self.assertEqual(n.o.Clock.Text,f'4,9{t} ГГц');self.assertEqual(n.o.Power.Text,f'{t} Вт')
                    for key,cx in [('Shape',x),('Shape2',w-x)]:
                        s=n.o.Rings[key].split(' |')[0]
                        if not v:self.assertTrue(s.startswith('Rectangle'));continue
                        self.assertIn('StrokeWidth 4 |',n.o.Rings[key])
                        shape,args=s.split();a=list(map(float,args.split(',')))
                        if v==100:self.assertEqual((shape,a),('Ellipse',[cx,y,r]));continue
                        self.assertEqual((shape,a[:2],a[4:]),('Arc',[cx,y-r],[r,r,0,0,int(v>50),0]))
                        self.assertAlmostEqual(a[2],cx+r*math.sin(math.pi*v/50),places=3)
                        self.assertAlmostEqual(a[3],y-r*math.cos(math.pi*v/50),places=3)
                self.assertIn('Line ',n.o.Plot.Shape2)
