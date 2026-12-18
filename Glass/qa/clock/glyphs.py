"""Offline approximation of String meters at 96 DPI, shared by preview and QA."""
from PIL import ImageFont


def draw_text(draw,s,text,color,dx,dy):
    face='consolab' if s['FontFace']=='Consolas' else {
        400:'segoeui',500:'segoeui',600:'seguisb',700:'segoeuib'}[int(s['FontWeight'])]
    font=ImageFont.truetype(face+'.ttf',int(s['FontSize'])*4/3)
    x=dx+int(s['X']); y=dy+int(s['Y'])
    anchor={'L':'lm','R':'rm','C':'mm'}[s['StringAlign'][0]]
    if 'InlineSetting' not in s:
        draw.text((x,y),text,color,font,anchor)
        return
    kind,leading,trailing,minimum=map(str.strip,s['InlineSetting'].split('|'))
    assert kind=='CharacterSpacing' and minimum=='*' and anchor=='lm'
    for char in text:
        x+=float(leading)
        draw.text((x,y),char,color,font,anchor)
        x+=font.getlength(char)+float(trailing)
