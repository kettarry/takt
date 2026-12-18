import unittest
import test_network as net
from draw import render

class Compact(unittest.TestCase):
    def test_sizes(self):
        for w,h in [(256,282),(224,256)]:
            with self.subTest(width=w):
                n=net.Network(); n.setUp(); old=n.config(320); c=n.config(w)
                for name in ('Probe','Logic','InBits','OutBits','Alias','Status','Guid'):
                    self.assertEqual(dict(c[name]),dict(old[name]))
                self.assertEqual(c['Rainmeter']['SkinHeight'],str(h))
                self.assertEqual(c['InRate']['FontSize'],'15')
                for k,v in c['Variables'].items(): n.v[k]=v
                n.g.Initialize(); n.d.DayGuid='A'; n.d.LocalDate=20261231
                for j,v in enumerate((999400000000,0,-1)):
                    n.d.DayState=(2,1,0)[j]
                    n.d.InBytes=n.d.OutBytes=v*1000
                    for t in range(63):
                        n.d.InBits=n.d.OutBits=v*(0.5+t%7/12) if t<62 else v
                        n.tick(j*63+t)
                    self.assertEqual(n.o.Latency.Text,'выключен');self.assertIsNone(n.o.Probe)
                    self.assertEqual(n.o.OutRate.Text,('999 Гбит/с','0 бит/с','—')[j])
                    self.assertEqual(n.o.DayIn.Text,('999 ТБ','0 Б','—')[j])
                    self.assertIn('LAN',c['DayOut']['ToolTipText'])
                    a,y=(12,20) if w==256 else (9,18)
                    for key,x,align in [('Title',a,'LeftCenter'),('DayNote',a+40,'LeftCenter'),('Adapter',w-a,'RightCenter')]:
                        s={**c[key],**dict(n.o[key] or {})}
                        self.assertEqual((int(s['X']),int(s['Y']),s['StringAlign']),(x,y,align),key)
                    self.assertEqual(c['Rainmeter']['SkinWidth'],str(w))
                    glass={**c['Glass'],**dict(n.o.Glass or {})}
                    self.assertEqual((glass['W'],glass['H']),(str(w),str(h)))
                    if not j:self.assertIn('неполный',n.o.DayNote.Text)
                    im=render(c,n.o);self.assertEqual(im.size,(w,h))
                n.d.DayState=1; n.d.InBytes=n.d.OutBytes=float(2**64-1)
                n.d.InBits=n.d.OutBits=9_990_000_000
                n.tick(189)
                render(c,n.o)
                self.assertEqual(n.o.DayOut.Text,'18,4 ЭБ')
