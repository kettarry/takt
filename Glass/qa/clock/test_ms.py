import unittest, configparser, datetime as dt
import test_clock as base


def state(w, up):
    p=configparser.ConfigParser(interpolation=None)
    p.read(base.root/f'Glass/Clock/Clock-{w}.ini',encoding='utf-16')
    t=base.Clock(); t.setUp(); m=t.host()
    t.g.SKIN.GetVariable=lambda _,k,default: p['Variables'].get(k,default)
    t.g.Initialize()
    t.tick(dt.datetime(2025,3,31,23,59,59),up)
    for key in m: p[key].update(dict(m[key]))
    return p


class Compact(unittest.TestCase):
    def test_compact_line(self):
        for w,pad,y,pt in [(256,12,20,15),(224,9,18,13.5)]:
            p=state(w,86399)
            with self.subTest(w=w, meter='Sec'):
                self.assertEqual(p['Sec'].getfloat('FontSize'),pt)
                # Segoe UI numeral height ~70% em; align both baselines.
                def baseline(k):
                    return p[k].getint('Y')+p[k].getfloat('FontSize')*4/3*.35
                self.assertAlmostEqual(baseline('Sec'),baseline('HM'),delta=.5)
            for k,x,a in [('Label',pad,'LeftCenter'),('Year',w-pad,'RightCenter')]:
                with self.subTest(w=w,meter=k):
                    self.assertEqual((p[k].getint('X'),p[k].getint('Y'),p[k]['StringAlign']),(x,y,a))

    def test_power_follows_duration(self):
        for w in (256,224):
            typical=state(w,365*60)['Power'].getint('X')
            self.assertAlmostEqual(typical,160 if w==256 else 131,delta=2)
            self.assertLess(state(w,86399)['Power'].getint('X'),typical)
            self.assertGreater(state(w,1)['Power'].getint('X'),typical)

    def test_six_weeks(self):
        for w,h,size in [(256,276,31.5),(224,248,27)]:
            with self.subTest(w=w):
                self.assertTrue((base.root/f'Glass/Clock/Clock-{w}.ini').exists(),w)
                p=state(w,1234*86400+82800)
                self.assertEqual((p['Glass'].getint('W'),p['Glass'].getint('H')),(w,h))
                self.assertEqual(p['HM'].getfloat('FontSize'),size)
                self.assertEqual([p[k]['Text'] for k in ('HM','Sec','Up','Cell0','Cell35','Cell41')],['23:59',':59','1234 д 23 ч','24','31','6'])
                self.assertIn('Windows',p['Hover']['ToolTipText'])
                self.assertEqual(p['Today'].getint('Y')+p['Variables'].getint('Half'),p['Cell35'].getint('Y'))
                self.assertEqual(state(w,None)['Up']['Text'],'—')
