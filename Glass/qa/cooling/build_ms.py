"""M/S only. The package supplies Passive; never write the measures or pins."""
import configparser
from test_skin import SKIN, RES, ROOT, AIO, TEMPS


def section(name,**opts):
    return '['+name+']\n'+''.join(f'{k}={v}\n' for k,v in opts.items())+'\n'


def save(path,text):
    path.parent.mkdir(exist_ok=True,parents=True)
    path.write_text(text,encoding='utf-16')


def layout(w,h,base,pad,focus,panel,micro,channels,port,thermal):
    native=ROOT.parents[2]/'Native'
    ref=configparser.ConfigParser(interpolation=None)
    ref.read(native/'Cooling-320.inc',encoding='utf-16')
    delta=h-base
    def pos(y): return str(y) if not delta else f'({y-delta}+{delta}*#ShowLoop#)'
    loop='(1-#ShowLoop#)'
    white='F6F8FB'; sub='CBD4DE'; ice='9CE3F2'
    right=w-pad; mid=w//2+2; inner=pad+6
    out=[]
    def shape(name,*parts,**opts):
        out.append(section(name,Meter='Shape',AntiAlias=1,**opts,**{('Shape' if i==1 else f'Shape{i}'):v for i,v in enumerate(parts,1)}))
    def line(x,y,x2,y2):return f'Line {x},{y},{x2},{y2} | Stroke Color FFFFFF24 | StrokeWidth 1'
    def dividers(left,y,end):
        return [line(x,y,x,end) for i in (1,2,3) for x in [round(left+(w-2*left+4)*i/4)]]
    shape('Glass',f'Rectangle 0.5,0.5,{w-1},{pos(h-1)},15 | Fill LinearGradient Tint | StrokeWidth 1 | Stroke Color FFFFFF45',W=w,H=pos(h),Tint='25 | 161E29E0 ; 0.0 | 141A22C9 ; 1.0')
    top,bottom=panel
    shape('Panel',f'Rectangle {pad},{top},{w-2*pad},{bottom-top},9 | Fill Color 050A124D | StrokeWidth 0',line(mid,focus[0]-8,mid,top-4),*dividers(inner,port-8,bottom-5),Hidden=loop)
    rule=thermal+8
    shape('ThermalLines',line(pad,0,right,0),*dividers(pad,4,36),Y=pos(rule))
    def text(key,label,x,y,width,px=13,align='Left',weight=400,color=sub,aio=False,**opts):
        if aio:opts['Hidden']=loop
        if key in AIO+TEMPS:
            opts.update(MeasureName='Safe'+key,ToolTipText=ref['Text'+key]['ToolTipText'])
        out.append(section('Text'+key,Meter='String',Text=label,X=x,Y=y,W=width,H=round(px*1.45),FontSize=px*.75,FontFace='Consolas' if key=='Device' else 'Segoe UI',FontWeight=weight,FontColor=color,StringAlign=align+'Center',AntiAlias=1,ClipString=1,**opts))
    title=20 if w==256 else 18
    text('Title','Охлаждение',pad,title,106,15,weight=600,color=white)
    text('Device','%1',right,title,right-pad-106,13,'Right',600,aio=True,MeasureName='Source',ToolTipText='[Notice]',DynamicVariables=1)
    text('Off','СЖО скрыта',right,title,right-pad-106,13,'Right',600,Hidden='#ShowLoop#')
    for key,label,x,end,unit,c in [('Liquid','Жидкость',pad,mid-2,'°C',ice),('Pump','Помпа',mid+7,right,'об/мин',white),('Micro','Микровентилятор',inner,w-inner,'об/мин',white)]:
        small=key=='Micro'
        text(key+('Label' if small else 'Title'),label,x,micro if small else focus[0],end-x,aio=True,**({'InlineSetting':'CharacterSpacing | 0 | -0.3 | *'} if small and w==224 else {}))
        # Format after reading Safe*, so a missing sample has no dangling unit.
        out.append(section('Display'+key,Measure='String',String=f'[Safe{key}]',DynamicVariables=1,RegExpSubstitute=1,Substitute=rf'"^(-?[0-9]+(?:,[0-9]+)?)$":"\1 {unit}"'))
        size=14 if small else focus[2]
        opts=dict(InlineSetting='Size | 9.75',InlinePattern=unit,InlineSetting2='Weight | 400',InlinePattern2=unit)
        if small:
            opts.update(InlineSetting3='Size | 8.25',InlinePattern3=r'^\d{4,} об/мин$')
        else:
            opts.update(InlineSetting3='CharacterSpacing | 0 | -0.8 | *',InlinePattern3=r'^[-0-9,]+',InlineSetting4='Size | 12',InlinePattern4=r'^-?[0-9,]{5,}')
        text(key,'%2',end if small else x,micro if small else focus[1],end-x,size,'Right' if small else 'Left',600,c,True,MeasureName2='Display'+key,**opts)
    size=13 if w==256 else 12.5
    text('Channels','Каналы контроллера',inner,channels,w-2*inner-47,size,aio=True)
    text('Unit','об/мин',w-inner,channels,47,size,'Right',aio=True)
    text('Thermal','%1',pad,pos(thermal),right-pad,MeasureName='Thermal')
    for keys,labels,left,show in [(AIO[3:],'1234',inner,True),(TEMPS,['CPU','GPU','Плата','VRM'],pad,False)]:
        pitch=(w-2*left+4)/4
        for i,(k,label) in enumerate(zip(keys,labels)):
            x=round(left+(i+.5)*pitch-2); width=int(pitch)-2
            text(k+'Title',label,x,port if show else pos(rule+12),width,13,'Center',aio=show)
            opts={'InlineSetting':'Size | 10.5','InlinePattern':r'^\d{5}$'} if show else {}
            text(k,'%1',x,port+19 if show else pos(rule+28),width,17 if show else 14,'Center',600,white if show else sub,show,**opts)
    save(RES/f'Cooling{w}.inc',''.join(out))
    skin=(SKIN/'Cooling-320.ini').read_text('utf-16').replace('Cooling320.inc',f'Cooling{w}.inc')
    if w==256:
        skin=skin.replace('DynamicWindowSize=1',f'DynamicWindowSize=0\nSkinWidth={w}\nSkinHeight={h}')
    save(SKIN/f'Cooling-{w}.ini',skin)

if __name__=='__main__':
    layout(256,250,250,12,(47,70,24),(93,180),106,127,146,194)
    layout(224,224,86,9,(38,58,20),(73,160),86,106,126,171)
