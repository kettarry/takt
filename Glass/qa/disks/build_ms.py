"""Compact layouts on top of the original Rainmeter bindings."""
from pathlib import Path
from configparser import ConfigParser

here=Path(__file__).resolve().parent
root=here.parents[1]/'Skins/Takt'
out=root/'Glass/Disks'
(root/'@Resources/Glass/Disks/Disks.lua').write_text((here/'Disks.lua').read_text('utf8'),'utf-16')
for w,a,top,step,base in [(256,12,43,103,250),(224,9,32,94,36)]:
    c=ConfigParser(interpolation=None);c.optionxform=str
    c.read(out/'Disks-320.ini',encoding='utf-16')
    x=a+6; r=w-x; span=r-x; small=w==224
    def size(offset):
        return f'({base-offset}+#Count#*{step})' if small else str(base-offset)
    height=size(0)
    c['Rainmeter'].update(SkinWidth=str(w),SkinHeight=height)
    c['Metadata']['Name']=f'Takt Glass Disks {w}'
    c['Variables'].update(Span=str(span),CompactWidth=str(w))
    c['Glass'].update(W=str(w),H=height,
        Shape=f'Rectangle 1,1,{w-2},{size(2)},15 | Fill LinearGradient Tint | StrokeWidth 1 | Stroke Color FFFFFF45',
        Shape2=f'Line 20,2,{w-20},2 | Stroke Color FFFFFF18')
    def move(key,left,y,px=13):
        c[key].update(X=str(left),Y=str(y),FontSize=f'{px*.75:g}')
    header_y=18 if small else 20
    move('Title',a,header_y,15); move('Media',w-a,header_y)
    if small:c['Media']['Text']='— · МБ/с'
    bounds=[x,x+(78 if small else 74),r-(58 if small else 73),r]
    for i in '123':
        # Count is a setting, evaluated at refresh. Keep all three volumes
        # inside one M frame by tightening only the vertical spacing.
        y=top+(int(i)-1)*step; b=y+41
        dense=34+(int(i)-1)*71
        def pos(normal, compact):
            if small: return normal
            return f'(#Count#=3?{dense+compact}:{normal})'
        panel_h=89 if small else '(#Count#=3?70:89)'
        c['Panel'+i].update(Shape=f'Rectangle {a},{pos(y,0)},{w-2*a},{panel_h},9 | Fill Color 050A124D | StrokeWidth 0',
            Shape2=f'Rectangle {x},{pos(b,32)},{span},7,4 | Fill Color FFFFFF25 | StrokeWidth 0')
        for j,sx in enumerate(bounds[1:3],3):
            c['Panel'+i][f'Shape{j}']=f'Line {sx},{pos(b+11,40)},{sx},{pos(b+43,68)} | Stroke Color FFFFFF30'
        c['Bar'+i].update(X=str(x),Y=str(pos(b,32)),W=str(span),H='7',ToolTipText='Полоса показывает свободное место.')
        move('Letter'+i,x,pos(y+22,16),18);move('Temp'+i,r,pos(y+22,16))
        move('Caption'+i,x+23,pos(y+13,8));move('Space'+i,x+23,pos(y+30,24),14)
        c['Space'+i]['StringAlign']='LeftCenter'
        for j,key in enumerate(('Active','Reading','Writing')):
            center=(bounds[j]+bounds[j+1])//2
            move(key+'Title'+i,center,pos(b+18,47));move(key+i,center,pos(b+35,63),13 if small else 14)
            if small and j:c[key+i]['Text']='—'
    with (out/f'Disks-{w}.ini').open('w',encoding='utf-16') as f:c.write(f,space_around_delimiters=False)
