import configparser
import unittest

import package as p

class Design(unittest.TestCase):
    def test_headers(self):
        files=p.sources()
        keys={'Clock':'Label Year','CPU':'Model Tag','GPU':'Model Tag','Disks':'Title Media',
              'Network':'Title Adapter','Cooling':'TextTitle TextDevice TextOff',
              'Memory':'Title Capacity','Processes':'Title Top'}
        self.assertEqual(set(keys),set(p.WIDGETS))
        for w,a,y in ((256,12,20),(224,9,18)):
            for name,pair in keys.items():
                c=configparser.ConfigParser(interpolation=None,strict=False)
                c.read_string(files[f'Skins/Takt/Glass/{name}/{name}-{w}.ini'].decode('utf16'))
                if name=='Cooling':c.read_string(files[p.RES+f'Cooling{w}.inc'].decode('utf16'))
                for i,key in enumerate(pair.split()):
                    s=c[key]
                    self.assertEqual((s.getint('X'),s.getint('Y'),s['StringAlign']),
                                     (w-a if i else a,y,'RightCenter' if i else 'LeftCenter'),(name,key,w))
                if name=='Network':self.assertEqual((c['DayNote'].getint('X'),c['DayNote'].getint('Y')),(a+40,y))
                if name=='Clock':self.assertEqual(c['Sec'].getfloat('FontSize'),15 if w==256 else 13.5)
                if name=='Memory':
                    top,bottom=(186,216) if w==256 else (179,205)
                    for i,pos in [(36,top),(38,bottom)]:
                        self.assertEqual(c['Glass'][f'Shape{i}'].split(' |')[0],f'Line {a},{pos},{w-a},{pos}')
                if name=='Processes':
                    self.assertEqual(c['Tabs'].getint('H'),30)
                    for tab in ('CPU','RAM','GPU'):self.assertEqual(c['Tab'+tab].getint('H'),24)

if __name__=='__main__':
    unittest.main()
