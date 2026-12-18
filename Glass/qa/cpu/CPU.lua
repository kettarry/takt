local w,pad,left,right,history,last,cache
local ice,heat='9CE3F2','FFD09C'
local blank='Rectangle 0,0,1,1 | Fill Color 00000000 | StrokeWidth 0'
local fmt=string.format
local function round(x) return math.floor(x+0.5) end
local function set(m,k,v)
    cache[m]=cache[m] or {}
    v=tostring(v)
    if cache[m][k]~=v then
        SKIN:Bang('!SetOption',m,k,v)
        cache[m][k]=v
    end
end
local function shape(m,i,s) set(m,i==1 and 'Shape' or 'Shape'..i,s or blank) end
local function number(s,max)
    local n=tonumber(s)
    if n and n>=0 and n<=max then return n end
end
local function read(name)
    local m=SKIN:GetMeasure(name)
    return m and m:GetStringValue() or ''
end
function Initialize()
    w=tonumber(SKIN:GetVariable('Width'))
    pad=w==256 and 12 or w==224 and 9 or w==400 and 18 or 12
    left=w==224 and 57 or round((w+2*pad-16)/4);right=w-left
    history,cache,last={},{},nil
end
local function dial(i,name,x,n,unit,color)
    local y,r,b=118,62,8
    if w==256 then y,r,b=77,40.5,5 elseif w==224 then y,r,b=68,35,4 end
    set(name,'Text',(n and round(n) or '—')..(w<320 and '' or ' ')..unit)
    local stroke=' | Fill Color 00000000 | StrokeWidth '..b..' | Stroke Color '..color
    local function num(v) return (tostring(v):gsub(',','.')) end
    local s
    if n and n>=100 then s='Ellipse '..x..','..y..','..num(r)..stroke
    elseif n and n>0 then
        local a=math.pi*n/50
        local function dec(v) return (fmt('%.3f',v):gsub(',','.')) end
        s=fmt('Arc %d,%s,%s,%s,%s,%s,0,0,%d,0',x,num(y-r),dec(x+r*math.sin(a)),dec(y-r*math.cos(a)),num(r),num(r),n>50 and 1 or 0)..stroke..' | StrokeStartCap Round | StrokeEndCap Round'
    end
    shape('Rings',i,s)
end
local function plot(now,base)
    local px,py,index=nil,nil,0
    for t=now-60,now do
        local v=history[t]
        if v then
            local x=pad+round((t-now+60)*(w-2*pad)/60)
            local y=base-round(v*(w==256 and .20 or w==224 and .16 or .32))
            index=index+1
            local s=px and fmt('Line %d,%d,%d,%d | StrokeWidth 2 | Stroke Color ',px,py,x,y) or fmt('Ellipse %d,%d,1 | StrokeWidth 0 | Fill Color ',x,y)
            shape('Plot',index,s..ice)
            px,py=x,y
        else px=nil end
    end
    for i=index+1,61 do shape('Plot',i) end
end
local page,numbers=0,false
local function snapshot(now)
    local ts,temp,mhz,power,count,list=read('Snapshot'):match('^(%d+)|([^|]+)|([^|]+)|([^|]+)|(%d+)|([^|]*)$')
    if not ts or tonumber(ts)>now or now-tonumber(ts)>3 then return {} end
    local data={temp=number(temp,200),mhz=number(mhz,99999),power=number(power,99999)}
    count=tonumber(count)
    if count<1 or count>128 then return data end
    local cores={}
    for token in (list..','):gmatch('(.-),') do
        local kind,value=token:match('^([PEN]):([^:]+)$')
        if not kind then return data end
        cores[#cores+1]={kind=kind,value=number(value,100)}
    end
    if #cores==count then data.cores=cores end
    return data
end
local function rect(x,y,b,h,r,c)
    return fmt('Rectangle %d,%d,%d,%d,%d | StrokeWidth 0 | Fill Color ',x,y,b,h,r)..c
end
local function visible(m,yes)
    set(m,'Hidden',yes and 0 or 1)
    if not yes then set(m,'Y',0) end
end
local function grid(cores)
    local count=#cores
    local small=w<320
    local capacity=small and 16 or 32
    local top=w==256 and 125 or 109
    local paged=count>capacity
    page=math.max(0,math.min(page,math.ceil(count/capacity)-1))
    local first,stop=page*capacity+1,math.min(count,(page+1)*capacity)
    visible('Missing',count==0);visible('Mode',small or count>0)
    if count==0 then set('Missing','Y',small and top+39 or 251) end
    if small or count>0 then set('Mode','Y',small and top+13 or 218) end
    local action=numbers and (small and 'Полосы' or 'Компактно') or 'Числа'
    set('Mode','Text',action)
    if small then set('Mode','ToolTipText','Показать: '..action) end
    for _,m in ipairs({'Prev','Range','Next'}) do
        visible(m,paged);if paged then set(m,'Y',small and top+13 or 257) end
    end
    local range=first..'–'..stop..' из '..count
    set('Range','Text',small and (page+1)..'/'..math.ceil(count/capacity) or range)
    if small and paged then set('Range','ToolTipText',range) end
    set('Prev','FontColor',first==1 and 'FFFFFF60' or ice)
    set('Next','FontColor',stop==count and 'FFFFFF60' or ice)
    local y=count>32 and 287 or 239
    local step=numbers and 42 or 25
    if small then y=top+24;step=19 end
    -- Both M/S modes share physical order; never split a row on type changes.
    local groups={P={},E={},N={}}
    for i=first,stop do
        local group=groups[small and 'N' or cores[i].kind];group[#group+1]=i
    end
    local row,slot=0,0
    local margin=pad+(w==400 and 12 or 8)
    -- Keep eight 26px cells for two-digit IDs; reserve space for E 121–128.
    local short=w==320 and stop<100
    local gap=short and 2 or (w==400 and 5 or 4)
    local x0=margin+(short and 58 or 79)
    local limit=(short or w==400) and 8 or 6
    if small then
        margin=pad+6;gap=1
        x0=margin+16;limit=8
    end
    for _,kind in ipairs({'P','E','N'}) do
        local ids=groups[kind]
        local pos=1
        for remaining=math.ceil(#ids/limit),1,-1 do
            local cells=small and math.min(limit,#ids-pos+1) or math.ceil((#ids-pos+1)/remaining)
            local a,b=ids[pos],ids[pos+cells-1]
            local labelKind=kind
            if small then
                labelKind=cores[a].kind
                for id=a+1,b do if cores[id].kind~=labelKind then labelKind='·';break end end
            end
            local prefix=labelKind=='N' and '' or labelKind..' '
            local consecutive=b-a+1==cells
            row=row+1
            local label='Row'..row
            visible(label,true);set(label,'Y',y+(small and 8 or math.floor((step-8)/2)))
            set(label,'Text',small and labelKind or prefix..(consecutive and (a==b and a or a..'–'..b) or '· '..cells..' шт.'))
            local span=w-margin-x0+gap
            local cols=small and limit or cells
            for j=0,cells-1 do
                local id=ids[pos];pos=pos+1;slot=slot+1
                local v=cores[id].value
                local x=x0+round(j*span/cols)
                local cw=x0+round((j+1)*span/cols)-gap-x
                local name='Cell'..slot
                visible(name,true);set(name,'X',x+math.floor(cw/2));set(name,'Y',y)
                set(name,'W',cw);set(name,'H',small and 17 or step-8)
                local exact=v and (small and tostring(v) or fmt('%.2f',v):gsub('0+$',''):gsub('[.,]$',''))
                local pct=exact and exact:gsub('%.',',')..' %' or 'нет данных'
                local actual=cores[id].kind
                set(name,'ToolTipText',(actual=='N' and 'Ядро ' or actual..' ')..id..' · '..pct)
                set(name,'Text',not v and '—' or numbers and round(v) or ' ')
                local by=y+(numbers and 24 or 4)
                if small and numbers then v=nil end
                shape('Bars',slot*2-1,v and rect(x,by,cw,9,4,'FFFFFF26'))
                shape('Bars',slot*2,v and v>0 and rect(x,by,math.max(1,round(cw*v/100)),9,4,ice) or nil)
            end
            y=y+step
        end
    end
    for i=row+1,8 do visible('Row'..i,false) end
    for i=slot+1,32 do visible('Cell'..i,false);shape('Bars',2*i-1);shape('Bars',2*i) end
    if small then return top+62 end
    return count>0 and y+4 or 276
end
local function layout(bottom)
    if w<320 then
        local medium=w==256
        local top=medium and 125 or 109
        local h=bottom+(medium and 89 or 77)
        local base=h-(medium and 10 or 8)
        local dy=medium and 10 or 8
        for _,m in ipairs({'Glass','Bars','Plot'}) do set(m,'H',h) end
        shape('Glass',1,fmt('Rectangle 1,1,%d,%d,15 | Fill LinearGradient Tint | StrokeWidth 1 | Stroke Color FFFFFF45',w-2,h-2))
        shape('Glass',2,rect(pad,top,w-2*pad,bottom-top,9,'050A124D'))
        shape('Glass',3,rect(pad,bottom+(medium and 5 or 4),w-2*pad,medium and 32 or 28,12,'050A124D'))
        for _,m in ipairs({'Power','Clock'}) do set(m,'Y',bottom+(medium and 21 or 18)) end
        for _,m in ipairs({'History','Scale'}) do set(m,'Y',base-2*dy-9) end
        for i=0,2 do
            local y=base-i*dy
            shape('Glass',4+i,fmt('Line %d,%d,%d,%d | Stroke Color FFFFFF30',pad,y,w-pad,y))
            local x=pad+round((w-2*pad)*(i+1)/4)
            shape('Glass',7+i,fmt('Line %d,%d,%d,%d | Stroke Color FFFFFF30',x,base-2*dy,x,base))
        end
        return base
    end
    local base=bottom+130
    local h=base+18
    for _,m in ipairs({'Glass','Bars','Plot'}) do set(m,'H',h) end
    shape('Glass',1,fmt('Rectangle 1,1,%d,%d,18 | Fill LinearGradient Tint | StrokeWidth 1 | Stroke Color FFFFFF45',w-2,h-2))
    shape('Glass',2,rect(pad,196,w-2*pad,bottom-196,12,'050A124D'))
    shape('Glass',3,rect(pad,bottom+12,w-2*pad,48,12,'050A124D'))
    for _,m in ipairs({'Power','Clock'}) do set(m,'Y',bottom+36) end
    for _,m in ipairs({'History','Scale'}) do set(m,'Y',bottom+80) end
    for i=0,2 do
        local y=base-i*16
        shape('Glass',4+i,fmt('Line %d,%d,%d,%d | Stroke Color FFFFFF30',pad,y,w-pad,y))
        local x=pad+(w-2*pad)*(i+1)/4
        shape('Glass',7+i,fmt('Line %d,%d,%d,%d | Stroke Color FFFFFF30',x,base-32,x,base))
    end
    return base
end
local function render(now,n)
    local brand=read('Brand')
    local model=brand:gsub('^%d+th Gen ',''):gsub('%(R%)',''):gsub('%(TM%)',''):gsub('%s+',' '):match('^%s*(.-)%s*$')
    set('Model','Text',(model=='' or model=='0') and 'Процессор' or model)
    set('Model','ToolTipText',brand)
    dial(1,'Load',left,n,'%',ice)
    local data=snapshot(now)
    dial(2,'Temp',right,data.temp,'°C',heat)
    set('Clock','Text',(data.mhz and fmt('%.2f',data.mhz/1000):gsub('%.',',') or '—')..' ГГц')
    set('Power','Text',(data.power and round(data.power) or '—')..' Вт')
    plot(now,layout(grid(data.cores or {})))
end
local function refresh()
    if not last then return end
    render(last,history[last])
    SKIN:Bang('!UpdateMeter','*');SKIN:Bang('!Redraw')
end
function Toggle() numbers=not numbers;refresh() end
function Page(delta) page=page+delta;refresh() end
function Update()
    local now=os.time()
    local m=SKIN:GetMeasure('Total')
    local n=m and number(m:GetValue(),100)
    if last and now<last then history={} end
    for t in pairs(history) do if t<now-60 then history[t]=nil end end
    history[now],last=n,now
    render(now,n)
    return 0
end
