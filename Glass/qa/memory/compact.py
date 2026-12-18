"""Derive M/S from unchanged 320 measure bindings and meter styles."""
from pathlib import Path
from configparser import ConfigParser

here = Path(__file__).resolve().parent
root = here.parents[1] / 'Skins/Takt'
out = root / 'Glass/Memory'
res = root / '@Resources/Glass/Memory'


def build(w,h,a,title,labels,big,px,bar,panel,history,base,plot):
    c=ConfigParser(interpolation=None); c.optionxform=str
    c.read(out/'Memory-320.ini', encoding='utf-16')
    r=w-a; span=r-a
    c['Rainmeter'].update(SkinWidth=str(w),SkinHeight=str(h))
    c['Metadata']['Name']=f'Takt Glass Memory {w}'
    c['Variables']=dict(Inset=a,Span=span,BarY=bar,PlotBase=base,PlotHeight=plot,BigPt=px*.75)
    for key in ('Glass','Area','Fill','Plot'):
        c[key].update(W=str(w),H=str(h))
    glass=c['Glass']
    glass['Shape']=f'Rectangle 1,1,{w-2},{h-2},15 | Fill LinearGradient Tint | StrokeWidth 1 | Stroke Color FFFFFF45'
    glass['Shape2']=f'Line 20,2,{w-20},2 | Stroke Color FFFFFF18'
    glass['Shape3']=f'Rectangle {a},{panel},{span},48,9 | Fill Color 050A124D | StrokeWidth 0'
    for i in range(32):
        x=int(i*span/32+.5); end=int((i+1)*span/32+.5)-2
        glass[f'Shape{i+4}']=f'Rectangle {a+x},{bar},{end-x},14 | Fill Color FFFFFF25 | StrokeWidth 0'
    for i in range(3):
        y=base-plot+i*plot//2; x=a+(i+1)*span//4
        glass[f'Shape{36+i}']=f'Line {a},{y},{r},{y} | Stroke Color FFFFFF30'
        glass[f'Shape{39+i}']=f'Line {x},{base-plot},{x},{base} | Stroke Color FFFFFF30'
    def pair(left,right,y,lp=13,rp=13,pad=0):
        for k,x,size in [(left,a+pad,lp),(right,r-pad,rp)]:
            c[k].update(X=str(x),Y=str(y),FontSize=str(size*.75))
    pair('Title','Capacity',title,15); c['Title']['Text']='Память'
    pair('ULabel','FLabel',labels)
    pair('Used','Free',big,px,px)
    for k in ('Used','Free'): c[k]['InlineSetting']='Size | 10.5'
    pair('CacheLabel','Cache',panel+14,13,14,6); c['CacheLabel']['Text']='Кеш'
    pair('PagesLabel','Pages',panel+34,13,14,6)
    pair('History','Scale',history)
    with (out/f'Memory-{w}.ini').open('w',encoding='utf-16') as f:
        c.write(f,space_around_delimiters=False)


if __name__=='__main__':
    build(256,228,12,20,47,69,26,91,112,176,216,30)
    build(224,216,9,18,43,64,23,85,106,169,205,26)
    (res/'Memory.lua').write_text((here/'Memory.lua').read_text('utf8'),'utf-16')
