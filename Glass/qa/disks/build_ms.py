"""Compact layouts on top of the original Rainmeter bindings."""
from pathlib import Path
from configparser import ConfigParser

here=Path(__file__).resolve().parent
root=here.parents[1]/'Skins/Takt'
out=root/'Glass/Disks'
(root/'@Resources/Glass/Disks/Disks.lua').write_text((here/'Disks.lua').read_text('utf8'),'utf-16')
for w,a,top,step,base in [(256,12,47,103,48),(224,9,32,94,36)]:
    c=ConfigParser(interpolation=None);c.optionxform=str
    c.read(out/'Disks-320.ini',encoding='utf-16')
    x=a+6; r=w-x; span=r-x; small=w==224
    height=f'({base}+#Count#*{step})'
    c['Rainmeter'].update(SkinWidth=str(w),SkinHeight=height)
    c['Metadata']['Name']=f'Takt Glass Disks {w}'
    c['Variables'].update(Span=str(span),CompactWidth=str(w))
    c['Glass'].update(W=str(w),H=height,
        Shape=f'Rectangle 1,1,{w-2},({base-2}+#Count#*{step}),15 | Fill LinearGradient Tint | StrokeWidth 1 | Stroke Color FFFFFF45',
        Shape2=f'Line 20,2,{w-20},2 | Stroke Color FFFFFF18')
    def move(key,left,y,px=13):
        c[key].update(X=str(left),Y=str(y),FontSize=f'{px*.75:g}')
    header_y=18 if small else 20
    move('Title',a,header_y,15); move('Media',w-a,header_y)
    if small:c['Media']['Text']='— · МБ/с'
    bounds=[x,x+(78 if small else 74),r-(58 if small else 73),r]
    for i in '123':
        y=top+(int(i)-1)*step; b=y+41
        c['Panel'+i].update(Shape=f'Rectangle {a},{y},{w-2*a},89,9 | Fill Color 050A124D | StrokeWidth 0',
            Shape2=f'Rectangle {x},{b},{span},7,4 | Fill Color FFFFFF25 | StrokeWidth 0')
        for j,sx in enumerate(bounds[1:3],3):
            c['Panel'+i][f'Shape{j}']=f'Line {sx},{b+11},{sx},{b+43} | Stroke Color FFFFFF30'
        c['Bar'+i].update(X=str(x),Y=str(b),W=str(span),H='7',ToolTipText='Полоса показывает свободное место.')
        move('Letter'+i,x,y+22,18);move('Temp'+i,r,y+22)
        move('Caption'+i,x+23,y+13);move('Space'+i,x+23,y+30,14)
        c['Space'+i]['StringAlign']='LeftCenter'
        for j,key in enumerate(('Active','Reading','Writing')):
            center=(bounds[j]+bounds[j+1])//2
            move(key+'Title'+i,center,b+18);move(key+i,center,b+35,13 if small else 14)
            if small and j:c[key+i]['Text']='—'
    with (out/f'Disks-{w}.ini').open('w',encoding='utf-16') as f:c.write(f,space_around_delimiters=False)
