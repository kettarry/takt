import re
from PIL import Image,ImageDraw,ImageFont

def render(c,o,n):
    def num(x):
        x=x.replace('#Count#',str(n))
        choice=re.fullmatch(r'\((\d+)=3\?(\d+):(\d+)\)',x)
        if choice: return int(choice[2] if int(choice[1])==3 else choice[3])
        m=re.fullmatch(r'\((\d+)\+(\d+)\*(\d+)\)',x)
        return int(m[1])+int(m[2])*int(m[3]) if m else int(x)
    w,h=map(num,[c['Rainmeter'][k] for k in ('SkinWidth','SkinHeight')])
    im=Image.new('RGB',(w,h),'#435668'); d=ImageDraw.Draw(im,'RGBA'); boxes=[]; visible=[]
    for name in c.sections():
        s=dict(c[name]); s.update(dict(o[name] or {}))
        hidden=s.get('Hidden','0'); m=re.fullmatch(r'\(#Count# < (\d)\)',hidden)
        if (n<int(m[1]) if m else int(hidden)): continue
        x,y=num(s.get('X','0')),num(s.get('Y','0'))
        if s.get('Meter')=='Shape':
            for k,v in s.items():
                if not k.startswith('Shape'): continue
                kind,args=v.split(' |')[0].split(' '); a,b,u,t,*z=map(num,args.split(',')); a+=x;b+=y
                color='#'+re.search('Color ([A-F0-9]+)',v)[1]
                if kind=='Rectangle':
                    assert 0<=a<a+u<=w and 0<=b<b+t<=h,(name,a,b,u,t)
                    glass=name=='Glass'; d.rounded_rectangle((a,b,a+u-1,b+t-1),z[0] if z else 0,'#202B37' if glass else color,'#647482' if glass else None)
                else:
                    assert kind=='Line' and 0<=a<=u<=w and 0<=b<=t<=h
                    d.line((a,b,u,t),color)
        if s.get('Meter')!='String': continue
        visible.append(name); text=s['Text']; size=float(s['FontSize'])
        font=ImageFont.truetype('seguisb.ttf' if s['FontWeight']=='600' else 'segoeui.ttf',round(size*4/3))
        width=font.getlength(text); x-=width*{'LeftCenter':0,'CenterCenter':.5,'RightCenter':1}[s['StringAlign']]
        baseline=round(y+size*.48); l,top,r,b=d.textbbox((x,baseline),text,font=font,anchor='ls')
        assert 0<=l<r<=w and 0<=top<b<=h,(name,l,r,top,b)
        for left,right,t,bottom,key in boxes:
            assert bottom+2<=top or b+2<=t or right+3<=l or r+3<=left,(key,name,text,l,right)
        boxes.append((l,r,top,b,name)); d.text((x,baseline),text,'#'+s['FontColor'],font=font,anchor='ls')
    assert len(visible)==2+n*10,visible
    return im
