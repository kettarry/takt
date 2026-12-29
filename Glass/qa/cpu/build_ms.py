"""Build both M/S pairs. Read only the 320 templates; preserve includes and actions."""
from configparser import ConfigParser
from pathlib import Path

QA=Path(__file__).resolve().parent.parent
ROOT=QA.parent/'Skins/Takt'


def generate(kind,w):
    cpu=kind=='CPU'
    folder=ROOT/'Glass'/kind
    c=ConfigParser(interpolation=None);c.optionxform=str
    c.read(folder/f'{kind}-320.ini',encoding='utf-16')
    if w==256:
        h,p,x,y,r,b,px,head,top,stat,dy=250,12,66,69,35,4,26,20,110,176,8
    else:
        h,p,x,y,r,b,px,head,top,stat,dy=(248 if cpu else 256),9,57,68,35,4,26,18,109,175 if cpu else 184,8
    margin=p+6
    base=h-dy
    def put(m,**opts):
        c[m].update({k:str(v) for k,v in opts.items()})
    put('Rainmeter',SkinWidth=w,SkinHeight=h)
    if cpu:put('Rainmeter',DynamicWindowSize=0)
    put('Variables',Width=w)
    put('Metadata',Name=f'Takt Glass {kind} {w}')
    for m in c.sections():
        if c[m].get('Meter')=='Shape':put(m,W=w,H=h,DynamicVariables=1)
        if c[m].get('Meter')=='String':put(m,FontSize=9.75)
    glass=c['Glass']
    glass['Shape']=f'Rectangle 1,1,{w-2},{h-2},15 | Fill LinearGradient Tint | StrokeWidth 1 | Stroke Color FFFFFF45'
    glass['Shape2']=f'Rectangle {p},{top},{w-2*p},{62 if cpu or w==256 else 70},9 | StrokeWidth 0 | Fill Color 050A124D'
    glass['Shape3']=f'Rectangle {p},{stat},{w-2*p},{dy*2+12},12 | StrokeWidth 0 | Fill Color 050A124D'
    glass['Shape12']=f'Line 20,2,{w-20},2 | Stroke Color FFFFFF18'
    for i in range(3):
        cy=base-i*dy;cx=p+round((w-2*p)*(i+1)/4)
        glass[f'Shape{4+i}']=f'Line {p},{cy},{w-p},{cy} | Stroke Color FFFFFF30'
        glass[f'Shape{7+i}']=f'Line {cx},{base-2*dy},{cx},{base} | Stroke Color FFFFFF30'
    put('Model',X=p,Y=head,W=w-2*p-34,H=21,FontSize=11.25)
    put('Tag',X=w-p,Y=head,FontFace='Consolas')
    for i,(m,k,cx) in enumerate([('Load','Clock',x),('Temp','Power',w-x)],10):
        glass[f'Shape{i}']=f'Ellipse {cx},{y},{r} | StrokeWidth {b} | Stroke Color FFFFFF26 | Fill Color 00000000'
        put(m,X=cx,Y=y,FontSize=px*.75,InlineSetting='Size | 10.5',InlinePattern='(?:%|°C)$')
        put(k,X=cx,Y=stat+dy+6,FontSize=12.75)
    put('History',X=p,Y=base-2*dy-9,FontWeight=400)
    put('Scale',X=w-p,Y=base-2*dy-9,FontWeight=400)
    if cpu:
        put('Title',X=margin,Y=top+13,Text='Ядра · 3 с, %',FontWeight=400)
        put('Mode',X=w-margin,Y=top+13,W=54,H=20,StringAlign='RightCenter')
        put('Missing',X=w//2,Y=top+39,Text='Ядра недоступны')
        center=w//2+10
        put('Range',X=center,Y=top+13,FontSize=9)
        for m,cx in [('Prev',center-20),('Next',center+20)]:put(m,X=cx,Y=top+13,W=18,H=20,FontSize=9.75)
        for i in range(1,9):put(f'Row{i}',X=margin,FontColor='9CE3F2')
        for i in range(1,33):put(f'Cell{i}',FontSize=9 if w==256 else 8.25)
    else:
        bar=129 if w==256 else 131
        glass['Shape13']=f'Rectangle {margin},{bar},{w-2*margin},7,4 | StrokeWidth 0 | Fill Color FFFFFF26'
        for m,cy in [('Memory',bar-10),('Hot',bar+17 if w==256 else bar+18),('Fans',bar+34 if w==256 else bar+37)]:
            put(m+'Label',X=margin,Y=cy,FontWeight=400)
            put(m,X=w-margin,Y=cy,FontSize=10.5)
    with (folder/f'{kind}-{w}.ini').open('w',encoding='utf-16') as f:c.write(f,space_around_delimiters=False)


if __name__=='__main__':
    for kind in ('CPU','GPU'):
        src=QA/kind.lower()/(kind+'.lua')
        (ROOT/'@Resources/Glass'/kind/src.name).write_text(src.read_text('utf8'),'utf-16')
        for w in (256,224):generate(kind,w)
