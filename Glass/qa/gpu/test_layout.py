import configparser,unittest,test_gpu

def config(w):
    p=test_gpu.root/f'Glass/GPU/GPU-{w}.ini'
    assert p.exists(),str(p)
    c=configparser.ConfigParser(interpolation=None);c.optionxform=str;c.read(p,encoding='utf-16');return c

class Layout(unittest.TestCase):
    def test_sizes(self):
        sizes=[]
        for w in (400,320):
            c=config(w);n=test_gpu.GPU();n.setUp(w);n.minute()
            self.assertEqual(int(c['Rainmeter']['SkinWidth']),w)
            self.assertEqual(c['Logic']['ScriptFile'],r'#@#Glass\GPU\GPU.lua')
            for m,opts in n.o.items():
                self.assertIn(m,c);self.assertEqual(c[m]['DynamicVariables'],'1')
                for k in opts:
                    if k.startswith('Shape'):self.assertIn(k,c[m])
            for i,(m,stat) in enumerate([('Load','Clock'),('Temp','Power')],10):
                x=c[m]['X'];self.assertEqual(c[stat]['X'],x)
                self.assertTrue(c['Glass'][f'Shape{i}'].startswith(f'Ellipse {x},118,62 |'))
                self.assertEqual(c[m]['Y'],'118');self.assertEqual(c[m]['FontSize'],'30')
            sizes.append({m:(c[m]['FontSize'],c[m].get('InlineSetting')) for m in c.sections() if c[m].get('Meter')=='String'})
        self.assertEqual(*sizes)
