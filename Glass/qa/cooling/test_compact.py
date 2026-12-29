import unittest, configparser
from test_skin import SKIN, RES, ROOT, AIO, TEMPS, sub, load

native=ROOT.parents[2]/'Native'

def passive(w):
    p=configparser.ConfigParser(interpolation=None); p.optionxform=str
    p.read([RES/'CoolingBindings.inc',native/'Cooling-Provider.inc',RES/f'Cooling{w}.inc'],encoding='utf-16')
    return p

class Compact(unittest.TestCase):
    def test_header(self):
        for w,pad,y in [(256,12,20),(224,9,18)]:
            p=load(w)
            for k in ('TextTitle','TextDevice','TextOff'):
                with self.subTest(w=w,meter=k):
                    x,a=(pad,'LeftCenter') if k=='TextTitle' else (w-pad,'RightCenter')
                    self.assertEqual((p[k].getint('X'),p[k].getint('Y'),p[k]['StringAlign']),(x,y,a))

    def test_passive(self):
        ref=passive(320)
        ref.read(native/'Cooling-320.inc',encoding='utf-16')
        for w,h,off,size in [(256,250,250,18),(224,224,86,15)]:
            with self.subTest(w=w):
                self.assertTrue((SKIN/f'Cooling-{w}.ini').exists(),w)
                p=passive(w)
                self.assertEqual(load(w)['Glass'],p['Glass'])
                self.assertEqual(p['Glass']['H'],str(h) if w==256 else f'({off}+{h-off}*#ShowLoop#)')
                self.assertEqual(p['Glass'].getint('W'),w)
                self.assertEqual(p['TextOff']['Text'],'СЖО скрыта')
                self.assertEqual(p['TextPump'].getfloat('FontSize'),size)
                for k in AIO+TEMPS:
                    m=p['Text'+k]
                    self.assertEqual(m['ToolTipText'],ref['Text'+k]['ToolTipText'])
                    self.assertEqual(m['MeasureName'],'Safe'+k)
                    self.assertEqual(m.get('Hidden'),'(1-#ShowLoop#)' if k in AIO else None)
                for v in ('——','0—','—0','100100'):
                    self.assertEqual('нет данных' in sub(p['Thermal']['Substitute'],v),v=='——')
