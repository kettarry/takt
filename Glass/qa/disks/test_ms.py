import unittest
import test_disks as disk
from draw import render

class Compact(unittest.TestCase):
    def test_sizes(self):
        for w,h,step in [(256,250,0),(224,224,94)]:
            with self.subTest(width=w):
                for n in (1,2,3):
                    m=disk.Disks();m.setUp();c=m.load(w,n)
                    height=h+(n-2)*step
                    for j,v in enumerate((99999,0,-1,12.5,999.4,.001)):
                        for i in '123':
                            for k,val in dict(Kind=4,Total=99999*disk.G,Free=min(v,88888)*disk.G,Verified=1,Idle=100 if not v else .01,Read=v*2**20,Write=v*2**20,Thermal=150,SSD=1).items():
                                m.d[k+i]=val; m.g.names[k+i]=m.v['Volume'+i]
                        m.g.Update()
                        a,y=(12,20) if w==256 else (9,18)
                        for key,x,align in [('Title',a,'LeftCenter'),('Media',w-a,'RightCenter')]:
                            s={**c[key],**dict(m.o[key] or {})}
                            self.assertEqual((int(s['X']),int(s['Y']),s['StringAlign']),(x,y,align),key)
                        glass={**c['Glass'],**dict(m.o.Glass or {})}
                        self.assertEqual((glass['W'],glass['H']),(str(w),c['Rainmeter']['SkinHeight']))
                        self.assertIn('занятое',m.o.Space1.ToolTipText)
                        self.assertIn('занятое',c['Bar1']['ToolTipText'])
                        self.assertIn('МБ/с',m.o.Reading1.ToolTipText)
                        self.assertEqual('МБ/с' in m.o.Media.Text,w==224)
                        if j==0:self.assertIn('99999',m.o.Writing1.ToolTipText)
                        if j==1:self.assertEqual(m.o.Reading1.Text,'0' if w==224 else '0 МБ/с')
                        if j==2:self.assertIn('—',m.o.Reading1.Text)
                        if j==3:self.assertEqual(m.o.Reading1.Text,'12,5' if w==224 else '12,5 МБ/с')
                        im=render(c,m.o,n);self.assertEqual(im.size,(w,height))
                    m.d.Total1=float(2**64-1); m.d.Free1=float(2**63)
                    m.d.Read1=2**50; m.d.Write1=2**50
                    m.g.Update();render(c,m.o,n)
                    self.assertIn('ПБ',m.o.Space1.Text)
                    self.assertIn('ГБ',m.o.Space1.ToolTipText)
