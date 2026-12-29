import unittest,configparser
import locale
import sys
from pathlib import Path
here=Path(__file__).resolve().parent
from lupa.lua51 import LuaRuntime
root=here.parents[1]/'Skins/Takt'
res=root/'@Resources/Glass/Processes'
def context(w=400):
    l=LuaRuntime();g=l.globals();g.width=w
    l.execute('''assert(_VERSION=='Lua 5.1');d={Snapshot={''}};o={};os.time=function()return 100 end
    SKIN={GetVariable=function(_,k)return k=='Logical' and '24' or tostring(width)end,
    GetMeasure=function(_,k)local a=d[k];if a then return {GetStringValue=function()return a[1]end,GetValue=function()return a[2]end} end end,
    Bang=function(_,b,m,k,v) if b=='!SetOption' then o[m]=o[m] or {};o[m][k]=v else assert(b=='!UpdateMeter' or b=='!Redraw')end end}
    function put(k,s,v)d[k]={s,v}end''')
    if (res/'Processes.lua').exists():l.execute((res/'Processes.lua').read_text('utf-16'))
    if g.Initialize:g.Initialize()
    return g
class Test(unittest.TestCase):
    def test_rollup(self):
        g=context();self.assertTrue(g.Update,'no ranking on Lua 5.1')
        for i,n in enumerate(['Idle','A','_Total','B','B',''],1):g.put('CPU'+str(i),n,[90,72,100,288,288,0][i-1])
        g.put('RAM1','C',2097152);g.Update();o=g.o
        self.assertEqual((o.Name1.Text,o.Value1.Text,o.Name2.Text,o.Name3.Text),('B','12 %','A','—'))
        self.assertIn(',91,3,',o.Bar2.Shape);g.Select('GPU');self.assertEqual(o.Name1.Text,'B')
        g.Select('RAM');self.assertEqual((o.Name1.Text,o.Value1.Text),('C','2 МБ'))
        g.put('RAM1','',0);g.Update();self.assertEqual(o.Value1.Text,'—')
    def test_identity(self):
        g=context();o=g.o
        g.put('Snapshot','100|24|A:0|1,133555555555555551,240,0,A:0:1:20+A:0:2:30+B:0:1:99,Twin|2,10,480,0,A:0:1:0,Twin')
        g.Update();self.assertEqual((o.Value1.Text,o.Value2.Text),('20 %','10 %'))
        self.assertIn('PID 2',o.Name1.ToolTipText);self.assertIn('PID 1',o.Name2.ToolTipText)
        g.Select('RAM');self.assertEqual(o.Value1.Text,'0 МБ');self.assertIn('00000000',o.Bar1.Shape)
        g.Select('GPU');self.assertEqual(o.Value1.Text,'30 %')
        for frame in ('100|24|A:0|1,133555555555555552,24,0,B:0:1:80,New','100|24|-|1,20,24,0,-,New'):
            g.put('Snapshot',frame);g.Update();g.Select('GPU');self.assertEqual(o.Name1.Text,'New · PID 1');self.assertEqual(o.Value1.Text,'1 %')
            self.assertEqual(o.TabGPU.LeftMouseUpAction,'')
        g.put('Snapshot','96|24|A:0|1,20,24,0,A:0:1:42,Old');g.Update();self.assertEqual(o.Name1.Text,'—')
    def test_text(self):
        g=context();g.put('CPU1','[!Refresh]#@#%1%TEST_VARIABLE%\n'+('я'*200),2);g.Update()
        self.assertNotRegex(g.o.Name1.ToolTipText,r'[\[\]#%\n]');self.assertIn('я'*200,g.o.Name1.ToolTipText)
    def test_process_name_code_pages(self):
        pages = ('.1252', '.1251', 'C') if sys.platform == 'win32' else ('C',)
        previous = locale.setlocale(locale.LC_CTYPE)
        try:
            for code_page in pages:
                with self.subTest(code_page=code_page):
                    locale.setlocale(locale.LC_CTYPE, code_page)
                    g = context(256)
                    name = 'Тест_я_Ё_€_🧭'
                    controls = ''.join(map(chr, range(32))) + '\x7f'
                    g.put('CPU1', name + controls, 24)
                    g.Update()
                    self.assertEqual(g.o.Name1.Text, name + ' ' * len(controls))
                    g.put('Snapshot', '100|24|-|1,10,24,0,-,' + name)
                    g.Update()
                    self.assertEqual(g.o.Name1.ToolTipText, name + ' · PID 1')
        finally:
            locale.setlocale(locale.LC_CTYPE, previous)

    def test_geometry(self):
        fonts=[]
        for w in [400,320]:
            c=ini(w);g=context(w);g.put('CPU1','Demo',1);g.Update()
            self.assertEqual(int(c['Glass']['W']),w);fonts.append({k:c[k]['FontSize'] for k in c if 'FontSize' in c[k]})
            for i in range(1,7):
                n,v=c[f'Name{i}'],c[f'Value{i}'];self.assertEqual(n['ClipString'],'1')
                self.assertLessEqual(int(n['X'])+int(n['W'])+8,int(v['X'])-int(v['W']))
                for t in ['CPU','RAM']:
                    m=c[t+str(i)];self.assertEqual((m['Alias'],m['Index'],m['Percent'],m['Rollup'],m['Blacklist']),(t,str(i),'0','1','_Total|Idle'))
            self.assertEqual(c['Variables']['Logical'],'%NUMBER_OF_PROCESSORS%')
            self.assertIn('Select',c['TabRAM']['LeftMouseUpAction']);self.assertIn('привяз',g.o.TabGPU.ToolTipText)
            self.assertIn('по именам',g.o.Mode.Text)
        self.assertEqual(fonts[0],fonts[1])
    def test_compact_layout(self):
        for w,h,p,gap,line in [(256,250,12,11,16),(224,216,9,6,15)]:
            with self.subTest(w=w):
                c=ini(w); g=context(w); g.Update()
                self.assertEqual((c['Rainmeter'].getint('SkinWidth'),c['Rainmeter'].getint('SkinHeight')),(w,h))
                self.assertEqual(c['Tabs'].getint('H'),30)
                self.assertEqual(c['Tabs'].getint('Y'),34)
                self.assertEqual(dict(c['Variables']),dict(ini(320)['Variables']) | {'Width':str(w)})
                for tab in ('CPU','RAM','GPU'):
                    t=c['Tab'+tab]
                    self.assertEqual((t.getint('H'),t.getint('Y'),t.getfloat('FontSize')),(24,49,9.75))
                    self.assertEqual(t.getint('W'),(w-2*p-6)//3)
                self.assertIn('Select',c['TabRAM']['LeftMouseUpAction'])
                g.Select('RAM'); self.assertIn('Rectangle',g.o.Tabs.Shape2)
                for i in range(1,7):
                    n=c[f'Name{i}']; v=c[f'Value{i}']; b=c[f'Bar{i}']
                    self.assertEqual(n['ClipString'],'1')
                    self.assertLessEqual(n.getint('X')+n.getint('W')+4,v.getint('X')-v.getint('W'))
                    self.assertEqual(b.getint('Y'),69+line+1+(i-1)*(line+3+gap))
                    self.assertEqual(b.getint('H'),2)
                    for tab in ('CPU','RAM'):
                        self.assertEqual(dict(c[tab+str(i)]),dict(ini(320)[tab+str(i)]))

    def test_stable_header_and_slots(self):
        for w,p,y in [(256,12,20),(224,9,18)]:
            with self.subTest(w=w):
                c=ini(w); g=context(c['Variables'].getint('Width'))
                g.put('Snapshot','100|24|A:0|1,100,2400,1099511627776,A:0:1:100,Demo'); g.Update()
                for tab in ('CPU','RAM','GPU',None):
                    if tab: g.Select(tab)
                    else: g.put('Snapshot',''); g.Update()
                    self.assertEqual(g.o.Name6.Text,'—')
                    for key,opts in g.o.items():
                        self.assertFalse(set(opts.keys()) & {'X','Y','W','H'},key)
                    for key,x,align in [('Title',p,'LeftCenter'),('Top',w-p,'RightCenter')]:
                        s=c[key]
                        self.assertEqual((s.getint('X'),s.getint('Y'),s['StringAlign']),(x,y,align))

    def test_compact_rank(self):
        for w,p in [(256,12),(224,9)]:
            with self.subTest(w=w):
                g=context(w); o=g.o
                name='Синтетика'*18
                rows=[f'{i},10,{24*i},{(9-i)*1048576},A:0:1:{10*i},{name}' for i in range(1,9)]
                g.put('Snapshot','100|24|A:0|'+'|'.join(rows)); g.Update()
                for tab,first,value in [('CPU',8,'8 %'),('RAM',1,'8 МБ'),('GPU',8,'80 %')]:
                    g.Select(tab)
                    self.assertEqual(o.Value1.Text,value)
                    self.assertTrue(o.Bar1.Shape.startswith(f'Rectangle {p},0,{w-2*p},2,'))
                    self.assertEqual(o.Name1.ToolTipText,f'{name} · PID {first}')
                    self.assertEqual(o.Name1.Text,name)
                    self.assertEqual(len({o[f'Name{i}'].ToolTipText for i in range(1,7)}),6)
                    self.assertIn('PID',o.Top.ToolTipText)
                for i in range(1,7):
                    for tab in ('CPU','RAM'): g.put(tab+str(i),f'Тест{i}',24*i)
                g.put('Snapshot','');g.Update();g.Select('GPU')
                self.assertEqual(o.TabGPU.LeftMouseUpAction,'')
                self.assertIn('именам',o.Top.ToolTipText)
                self.assertEqual(o.Value6.Text,'1 %')
                g.Select('RAM'); self.assertEqual(o.Name6.Text,'Тест1')

    def test_six(self):
        g=context();g.put('Snapshot','100|24|-|'+'|'.join(f'{i},100,{24*i},0,-,Demo{i}' for i in range(1,9)));g.Update()
        self.assertEqual([g.o['Name'+str(i)].Text.split()[0] for i in range(1,7)],['Demo8','Demo7','Demo6','Demo5','Demo4','Demo3'])
        self.assertIsNone(g.o.Name7)
def ini(w):
    c=configparser.ConfigParser(interpolation=None);c.optionxform=str
    p=root/f'Glass/Processes/Processes-{w}.ini';assert p.exists(),'missing INI'
    c.read(p,encoding='utf-16');return c
if __name__=='__main__':unittest.main(verbosity=2)
