"""M/S only; retain 320 bindings, actions and snapshot provider."""
from configparser import ConfigParser
from build import out


def build(w,h,p,line,gap):
    c=ConfigParser(interpolation=None); c.optionxform=str
    c.read(out/'Processes-320.ini',encoding='utf-16')
    c['Rainmeter'].update(SkinWidth=str(w),SkinHeight=str(h))
    c['Variables']['Width']=str(w)
    c['Metadata']['Name']=f'Takt Glass Processes {w}'
    c['Glass'].update(W=str(w),H=str(h),
        Shape=f'Rectangle 1,1,{w-2},{h-2},15 | Fill LinearGradient Tint | StrokeWidth 1 | Stroke Color FFFFFF45',
        Shape2=f'Line 20,2,{w-20},2 | Stroke Color FFFFFF18')
    span=w-2*p; right=w-p
    def place(key,x,y,width,height,px=13):
        c[key].update(X=str(x),Y=str(y),W=str(width),H=str(height),FontSize=str(px*.75))
    header=20 if w==256 else 18
    place('Title',p,header,112,22,15)
    place('Top',right,header,64,22)
    c['Top'].update(FontFace='Consolas',StringAlign='RightCenter',FontWeight='700',FontColor='F3F7FA',ToolTipText='по именам')
    del c['Mode']
    step=(span-6)/3
    c['Tabs']=dict(Meter='Shape',DynamicVariables=1,AntiAlias=1,W=w,H=30,Y=34,
        Shape=f'Rectangle {p},0,{span},30,7 | StrokeWidth 0 | Fill Color 080B10E0',
        Shape2=f'Rectangle {p+3},3,{int(step)},24,6 | StrokeWidth 0 | Fill Color E4EDF4')
    for i,tab in enumerate(('CPU','RAM','GPU')):
        key='Tab'+tab
        place(key,p+3+round((i+.5)*step),49,int(step),24)
        c[key]['SolidColor']='00000001'
    for j in range(6):
        y=69+j*(line+3+gap)
        n,v,b=[key+str(j+1) for key in ('Name','Value','Bar')]
        center=y+line//2
        place(n,p,center,span-88,18)
        place(v,right,center,84,18)
        c[v]['FontWeight']='400'
        c[b].update(H='2',Y=str(y+line+1),Shape2=f'Rectangle {p},0,{span},2,1 | StrokeWidth 0 | Fill Color FFFFFF28')
    with (out/f'Processes-{w}.ini').open('w',encoding='utf-16') as f:
        for k in c.sections():
            if k=='Tabs': continue
            for section in (['Tabs',k] if k=='TabCPU' else [k]):
                f.write(f'[{section}]\n')
                for key,value in c[section].items(): f.write(f'{key}={value}\n')
                f.write('\n')


if __name__=='__main__':
    build(256,250,12,16,11)
    build(224,216,9,15,6)
