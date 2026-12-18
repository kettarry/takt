from PIL import Image,ImageDraw,ImageFont
import re

def render(c,o):
    w,h=map(int,(c['Glass']['W'],c['Glass']['H']))
    im=Image.new('RGB',(w,h),'#435668'); d=ImageDraw.Draw(im,'RGBA'); boxes=[]
    for name in c.sections():
        s=dict(c[name]); s.update(dict(o[name] or {}))
        if s.get('Meter')=='Shape':
            for k,v in s.items():
                if not k.startswith('Shape') or '00000000' in v:continue
                if v.startswith('Path Surface'):
                    pts=[tuple(map(int,p)) for p in re.findall(r'(\d+),(\d+)',s['Surface'])]
                    base=int(s['Surface'].split(' |')[0].split(',')[1])
                    height=int(c['Variables'].get('PlotHeight',32))
                    assert all(0<=x<=w and base-height<=y<=base for x,y in pts)
                    color=bytes.fromhex(s['Fade'].split()[2][:6])
                    for (x,y),(end,z) in zip(pts,pts[1:]):
                        for col in range(x,end):
                            top=round(y+(z-y)*(col-x)/(end-x))
                            for row in range(top,base):d.point((col,row),(*color,5+round(77*(base-row)/height)))
                    continue
                kind,args=v.split(' |')[0].split(' ',1)
                x,y,a,*b=map(float,args.split(','));fill='#'+re.search(r'Color ([A-F0-9]+)',v)[1]
                if kind=='Rectangle':
                    assert 0<=x<x+a<=w and 0<=y<y+b[0]<=h
                    d.rounded_rectangle((x,y,x+a-1,y+b[0]-1),b[1],'#202B37' if k=='Shape' else fill,'#647482' if k=='Shape' else None)
                elif kind=='Line':
                    assert 0<=x<=a<=w and 0<=y<=h and 0<=b[0]<=h
                    d.line((x,y,a,b[0]),fill,2 if 'StrokeWidth 2' in v else 1)
                elif kind=='Ellipse':d.ellipse((x-a,y-a,x+a,y+a),fill)
        if s.get('Meter')!='String':continue
        x,y=int(s['X']),int(s['Y']);size=float(s['FontSize']);text=s['Text']
        face='seguisb.ttf' if s['FontWeight']=='600' else 'segoeui.ttf'
        parts=[(text,size)]
        if 'InlineSetting' in s and ' ' in text:
            val,unit=text.split(' ');parts=[(val,size),(' '+unit,float(s['InlineSetting'].split()[-1]))]
        pieces=[(t,ImageFont.truetype(face,round(pt*4/3))) for t,pt in parts]
        width=sum(f.getlength(t) for t,f in pieces)
        if s['StringAlign']=='RightCenter':x-=width
        assert 0<=x and x+width<=w and size*.7<=y<=h-size*.7,(name,text,x,width)
        for l,r,cy,sz,n in boxes:
            assert abs(cy-y)>=(sz+size)*.65 or x>=r+3 or l>=x+width+3,(name,n,text)
        boxes.append((x,x+width,y,size,name))
        for t,f in pieces:
            d.text((x,y+size*.48),t,'#'+s['FontColor'],font=f,anchor='ls');x+=f.getlength(t)
    return im
