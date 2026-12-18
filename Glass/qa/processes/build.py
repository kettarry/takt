from pathlib import Path
here=Path(__file__).resolve().parent
root=here.parents[1]/'Skins/Takt'
res=root/'@Resources/Glass/Processes';out=root/'Glass/Processes'
for p in (out,res):p.mkdir(exist_ok=True,parents=True)
(res/'Processes.lua').write_text((here/'Processes.lua').read_text('utf8'),'utf-16')
