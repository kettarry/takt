from pathlib import Path
import unittest, configparser, re

ROOT=Path(__file__).resolve().parents[2]/'Skins/Takt'
SKIN=ROOT/'Glass/Cooling'
RES=ROOT/'@Resources/Glass'
AIO=['Liquid','Pump','Micro','Port1','Port2','Port3','Port4']
TEMPS=['CPU','GPU','Board','VRM']

def load(width):
    p=configparser.ConfigParser(interpolation=None)
    p.optionxform=str
    p.read(SKIN/f'Cooling-{width}.ini',encoding='utf-16')
    for key,val in list(p.items('Rainmeter')):
        if key.startswith('@Include'):
            path=ROOT/'@Resources'/val.removeprefix('#@#').replace('\\','/')
            p.read(path,encoding='utf-16')
    return p

def sub(rule,s):
    for pattern,value in re.findall(r'"([^"]*)":"([^"]*)"',rule):
        s=re.sub(pattern,value,s)
    return s

class Skin(unittest.TestCase):
    def skin(self,w=400):
        self.assertTrue((SKIN/f'Cooling-{w}.ini').exists(),f'missing variant {w}')
        return load(w)
    def test_bindings(self):
        for w in (320,400):
            p=self.skin(w)
            for k in AIO+TEMPS:
                self.assertEqual(p['Text'+k]['MeasureName'],'Safe'+k)
                self.assertEqual(p['Safe'+k]['String'],f'[Exists{k}]|[Read{k}]')
                self.assertEqual(sub(p['Safe'+k]['Substitute'],'no|0'),'—')
                self.assertEqual(sub(p['Safe'+k]['Substitute'],'yes|0'),'0')
                exists=p['Exists'+k]['Substitute'].replace('#'+k+'Index#','1')
                self.assertEqual(sub(exists,'|Label1|ValueRaw11|'),'no')
                self.assertEqual(sub(exists,'|Label1|ValueRaw1|'),'yes')
                self.assertIn('Measure',p['Read'+k])
                for part in ['Sensor','Label','Value','ValueRaw']:
                    m=p[part+k]
                    self.assertEqual(m['RegValue'],part+'#'+k+'Index#')
                    self.assertEqual(m['RegKey'],r'SOFTWARE\HWiNFO64\VSB')
    def test_guard(self):
        p=self.skin()
        for k in AIO+TEMPS:
            m=p['Read'+k]
            sensor='Loop' if k in AIO else k
            rule=m['Substitute'].replace('#'+sensor+'Sensor#','Device').replace('#'+k+'Label#','Channel')
            unit='°C' if k in TEMPS+['Liquid'] else 'RPM'
            good='Device|Channel|0 '+unit+'|0.0'
            self.assertEqual(sub(rule,good),'0,0' if k=='Liquid' else '0')
            for bad in [good.replace('Device','Other'),good.replace('Channel','Other'),good.replace(unit,'W'),good[:-3],good.replace('0 '+unit,''),good.replace('0.0','NaN')]:
                self.assertEqual(sub(rule,bad),'—')
    def test_pipeline(self):
        p=self.skin()
        for k in AIO+TEMPS:
            self.assertEqual(p['Read'+k]['String'],'|'.join(f'[{part}{k}]' for part in ('Sensor','Label','Value','ValueRaw')))
            self.assertEqual(p['Variables'][k+'Bound'],'0')
            self.assertIn('#'+k+'Bound#',p['Sensor'+k]['Disabled'])
        for key,n in [('Notice',len(AIO)),('Thermal',len(TEMPS))]:
            rule=p[key]['Substitute']
            self.assertIn('свежесть неизвестна',sub(rule,'0'+'—'*(n-1)))
            self.assertIn('нет данных',sub(rule,'—'*n).lower())
        rule=p['ReadLiquid']['Substitute'].replace('#LoopSensor#','Device').replace('#LiquidLabel#','Water')
        for raw,formatted,expected in [('25','25','25,0'),('25,40','25,4','25,4'),('0','25','—'),('0','0','0,0')]:
            self.assertEqual(sub(rule,'Device|Water|'+formatted+' °C|'+raw),expected)

    def test_layout(self):
        for w in (320,400):
            p=self.skin(w)
            self.assertEqual(int(p['Glass']['W']),w)
            for group in [AIO[3:],TEMPS]:
                prev=0
                for k in group:
                    m=p['Text'+k]; x=int(m['X']); half=int(m['W'])/2
                    self.assertGreaterEqual(x-half,prev); prev=x+half
                self.assertLessEqual(prev,w-16)
            for k in AIO: self.assertEqual(p['Text'+k]['Hidden'],'(1-#ShowLoop#)')
    def test_passive(self):
        native=ROOT.parents[2]/'Native'
        for w in (320,400):
            p=configparser.ConfigParser(interpolation=None); p.optionxform=str
            for f in [RES/'CoolingBindings.inc',native/'Cooling-Provider.inc',native/f'Cooling-{w}.inc']:
                self.assertTrue(f.is_file(),f.name)
                self.assertTrue(f.read_bytes().startswith(b'\xff\xfe'))
                self.assertNotRegex(f.read_text('utf-16'),r'(?i)recorded|снимок|(?<!Update=)\b[1-9]\d{3}\b|\b[3-5]\d[.,]\d\b|RunCommand|\.dll|fixture|!Write|Measure=Registry|Без СЖО')
                p.read(f,encoding='utf-16')
            self.assertEqual({k for k in p if 'Plugin' in p[k]},{'SafeCPU','SafeGPU'})
            for k in AIO+TEMPS:
                self.assertEqual(p['Text'+k]['MeasureName'],'Safe'+k)
                m=p['Safe'+k]
                if k in ('CPU','GPU'):
                    self.assertEqual([m[j] for j in ('Measure','Plugin','Source','Field')],['Plugin','Takt','Cooling',k])
                    self.assertIn('DTS' if k=='CPU' else 'NVML',p['Text'+k]['ToolTipText'])
                else:self.assertEqual((m['Measure'],m['String']),('String','—'))
            self.assertIn('Нет данных',p['Notice']['String'])
            self.assertEqual(p['Source']['String'],'—')
            self.assertNotIn('HWiNFO',p['TextGPU']['ToolTipText'])
            for values in ('——','0—','—0','4236'):
                label=sub(p['Thermal']['Substitute'],values)
                self.assertEqual('нет данных' in label,values=='——')
                self.assertNotIn('HWiNFO',label)
            original=self.skin(w)
            for k in original:
                if 'Meter' not in original[k]:continue
                for key,val in original[k].items():
                    if key!='ToolTipText' and (k,key)!=('TextOff','Text'):self.assertEqual(p[k][key],val)
            for show in ('0','1'):
                self.assertEqual(p['TextOff']['Hidden'].replace('#ShowLoop#',show),show)
                for k in AIO:self.assertEqual(p['Text'+k]['Hidden'].replace('#ShowLoop#',show),f'(1-{show})')
    def test_clean(self):
        files={f for f in SKIN.rglob('*') if f.is_file()}
        files.update(f for f in RES.rglob('Cooling*') if f.is_file())
        for w in (320,400):
            for key,val in self.skin(w)['Rainmeter'].items():
                if key.startswith('@Include'):
                    files.add(ROOT/'@Resources'/val.removeprefix('#@#').replace('\\','/'))
        self.assertTrue(files)
        for f in files:
            self.assertIn(f.suffix,['.inc','.ini'])
            self.assertNotRegex(f.read_text('utf-16'),r'(?i)recorded|снимок|(?<!Update=)\b[1-9]\d{3}\b|\b[3-5]\d[.,]\d\b|Plugin=|RunCommand|\.dll|fixture|!Write')

if __name__=='__main__': unittest.main(verbosity=2)
