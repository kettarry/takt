"""Generate compact layouts only; reuse the legacy measures and styles."""
from pathlib import Path
import configparser
here=Path(__file__).resolve().parent
root=here.parents[1]/'Skins/Takt'
skins=root/'Glass/Clock'

def build(w,h,pad,hm,sec,cy,rule,weekday,step,line):
    p=configparser.ConfigParser(interpolation=None); p.optionxform=str
    p.read(skins/'Clock-320.ini',encoding='utf-16')
    if w==256:p['Rainmeter'].update(SkinWidth=str(w),SkinHeight=str(h),DynamicWindowSize='0')
    right=w-pad
    pitch=(right-pad)/7
    def setm(name,**changes):
        p[name].update({k:str(v) for k,v in changes.items()})
    setm('Metadata',Name=f'Takt Glass Clock {w}')
    first=weekday+step-line//2
    setm('Variables',Inset=pad,Pitch=round(pitch,5),FirstRow=first,RowStep=step,Half=line//2,UpRight=right)
    setm('Glass',W=w,H=h,Shape=f'Rectangle 0.5,0.5,{w-1},{h-1},15 | Fill LinearGradient Tint | StrokeWidth 1 | Stroke Color FFFFFF45',Shape2=f'Line {pad},{rule},{right},{rule} | Stroke Color FFFFFF24 | StrokeWidth 1',Shape3=f'Line 16,2,{w-16},2 | Stroke Color FFFFFF18 | StrokeWidth 1')
    def text(k,x,y,px,**opts): setm(k,X=x,Y=y,FontSize=px*.75,**opts)
    title,seconds=(20,20) if w==256 else (18,18)
    text('Label',pad,title,15); text('Year',right,title,13)
    text('HM',pad,cy,hm,InlineSetting=f'CharacterSpacing | 0 | {-hm*.04} | *')
    text('Sec',sec,cy+round((hm-seconds)*.35),seconds,FontWeight=400)
    del p['Sec']['InlineSetting']
    power=right-96
    setm('Power',X=power,Y=cy-19,DynamicVariables=1)
    text('Up',right,cy-11,13); text('Start',right,cy+11,14)
    setm('Hover',X=power-1,Y=cy-22,W=98,H=44)
    text('Date',pad,rule-12,14)
    setm('Today',X=pad,Y=first,Shape=f'Rectangle 0,0,{pitch:.3f},{line},8 | StrokeWidth 0 | Fill Color 9CE3F2')
    for i in range(49):
        k=f'Dow{i}' if i<7 else f'Cell{i-7}'
        text(k,round(pad+(i%7+.5)*pitch),weekday+i//7*step,13)
    with (skins/f'Clock-{w}.ini').open('w',encoding='utf-16') as f: p.write(f,space_around_delimiters=False)

if __name__=='__main__':
    (root/'@Resources/Glass/Clock/Clock.lua').write_text((here/'Clock.lua').read_text('utf8'),encoding='utf-16')
    build(256,250,12,42,108,51,94,106,21,20)
    build(224,248,9,36,92,57,108,122,18,17)
