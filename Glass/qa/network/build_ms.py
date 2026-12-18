"""Reuse the shipped measures and actions verbatim; reflow only the meters."""
from pathlib import Path
from configparser import ConfigParser

here=Path(__file__).resolve().parent
root=here.parents[1]/'Skins/Takt'
out=root/'Glass/Network'
(root/'@Resources/Glass/Network/Network.lua').write_text((here/'Network.lua').read_text('utf8'),'utf-16')
for w,h,a,ph,b1,b2,panel in [(256,282,12,30,113,195,203),(224,256,9,26,102,175,179)]:
    c=ConfigParser(interpolation=None); c.optionxform=str
    c.read(out/'Network-320.ini',encoding='utf-16')
    r=w-a; span=r-a
    c['Rainmeter'].update(SkinWidth=str(w),SkinHeight=str(h))
    c['Metadata']['Name']=f'Takt Glass Network {w}'
    c['Variables'].update(Inset=str(a),Span=str(span),PlotHeight=str(ph),InBase=str(b1),OutBase=str(b2))
    for s in c.values():
        if s.get('Meter')=='Shape':s.update(W=str(w),H=str(h))
    shapes=[f'Rectangle 1,1,{w-2},{h-2},15 | Fill LinearGradient Tint | StrokeWidth 1 | Stroke Color FFFFFF45',
            f'Line 20,2,{w-20},2 | Stroke Color FFFFFF18',
            f'Rectangle {a},{panel},{span},67,9 | Fill Color 050A124D | StrokeWidth 0']
    def move(name,x,y,px=13):
        c[name].update(X=str(x),Y=str(y),FontSize=f'{px*.75:g}')
    header_y=20 if w==256 else 18
    move('Title',a,header_y,15)
    move('Adapter',r,header_y)
    c['Adapter'].update(W=str(span-142),H='20')
    for side,base,rate in [('In',b1,50 if w==256 else 46),('Out',b2,132 if w==256 else 119)]:
        shapes.extend(f'Line {a},{y},{r},{y} | Stroke Color FFFFFF30' for y in (base-ph,base-ph//2,base))
        shapes.extend(f'Line {x},{base-ph},{x},{base} | Stroke Color FFFFFF30' for x in [a+i*span//4 for i in range(1,4)])
        move(side+'Label',a,rate+2);move(side+'Rate',r,rate,20)
        c[side+'Rate']['InlineSetting']='Size | 9.75'
        move(side+'Key',a,base-ph-8);move(side+'Scale',r,base-ph-8)
    for i,shape in enumerate(shapes,1):c['Glass']['Shape'+(str(i) if i>1 else '')]=shape
    for i,key in enumerate(('Latency','DayIn','DayOut')):
        y=panel+14+i*20
        move(key+'Label',a+6,y);move(key,r-6,y,14)
    move('DayNote',a+40,header_y)
    c['DayNote']['Text']='с LAN'
    with (out/f'Network-{w}.ini').open('w',encoding='utf-16') as f:c.write(f,space_around_delimiters=False)
