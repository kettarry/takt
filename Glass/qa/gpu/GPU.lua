local w,pad,left,right,history,last,cache
local ice,heat='9CE3F2','FFD09C'
local blank='Rectangle 0,0,1,1 | Fill Color 00000000 | StrokeWidth 0'
local fmt=string.format
local function round(x) return math.floor(x+0.5) end
local function set(m,k,v)
    cache[m]=cache[m] or {}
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
        -- Rainmeter: rotation, clockwise=0, large, open=0.
        s=fmt('Arc %d,%s,%s,%s,%s,%s,0,0,%d,0',x,num(y-r),dec(x+r*math.sin(a)),dec(y-r*math.cos(a)),num(r),num(r),n>50 and 1 or 0)..stroke..' | StrokeStartCap Round | StrokeEndCap Round'
    end
    shape('Rings',i,s)
end
local function snapshot(now)
    local m=SKIN:GetMeasure('Snapshot')
    local line=m and m:GetStringValue() or ''
    local f={}
    for value in (line..'|'):gmatch('(.-)|') do f[#f+1]=value end
    if line=='' then return {},'Нужен источник Takt.dll' end
    if #f~=11 or not f[1]:match('^%d+$') or not f[2]:match('^[%w_][%w_.:-]*$') or f[3]:find('[%c%[%]#%%]') then
        return {},'Некорректный кадр GPU'
    end
    local ts=tonumber(f[1])
    if ts>now or now-ts>3 then return {},'Нет свежих данных GPU' end
    local used,total=number(f[8],16777216),number(f[9],16777216)
    if not total or total==0 or not used or used>total then used=nil end
    return {ts=ts,id=f[2],name=f[3],load=number(f[4],100),temp=number(f[5],200),
        clock=number(f[6],99999),power=number(f[7],99999),used=used,total=total,
        hot=number(f[10],200),rpm=number(f[11],99999)},'Канал недоступен'
end
local function decimal(n) return (fmt('%.2f',n):gsub('%.',',')) end
local device
local function plot(now,d)
    if (last and now<last) or (d.id and device~=d.id) then history={} end
    last=now
    if d.id then device=d.id; history[d.ts]=d.load end
    for t in pairs(history) do if t<now-60 then history[t]=nil end end
    local px,py,index=nil,nil,0
    for t=now-60,now do
        local v=history[t]
        if v then
            local x=pad+round((t-now+60)*(w-2*pad)/60)
            local y=w==256 and 272-round(v*.20) or w==224 and 248-round(v*.16) or 438-round(v*.32)
            index=index+1
            local s=px and fmt('Line %d,%d,%d,%d | StrokeWidth 2 | Stroke Color ',px,py,x,y) or fmt('Ellipse %d,%d,1 | StrokeWidth 0 | Fill Color ',x,y)
            shape('Plot',index,s..ice)
            px,py=x,y
        else px=nil end
    end
    for i=index+1,61 do shape('Plot',i) end
end
function Update()
    local now=os.time()
    local d,reason=snapshot(now)
    plot(now,d)
    local function tip(m,v,t) set(m,'ToolTipText',v and t or t..' · '..reason) end
    local model=(d.name or ''):gsub('^NVIDIA ','')
    set('Model','Text',(model=='' or model=='-') and 'Видеокарта' or model)
    set('Model','ToolTipText',d.name or reason)
    dial(1,'Load',left,d.load,'%',ice)
    dial(2,'Temp',right,d.temp,'°C',heat)
    tip('Load',d.load,'Загрузка выбранного GPU')
    tip('Temp',d.temp,'Температура чипа · шкала 0–100 °C')
    set('Clock','Text',(d.clock and decimal(d.clock/1000) or '—')..' ГГц')
    set('Power','Text',(d.power and round(d.power) or '—')..' Вт')
    set('Hot','Text',(d.hot and round(d.hot) or '—')..' °C')
    set('Fans','Text',(d.rpm and round(d.rpm) or '—')..' об/мин')
    tip('Clock',d.clock,'Частота графического ядра')
    tip('Power',d.power,'Мощность платы')
    tip('Hot',d.hot,'Hot Spot · отдельный датчик чипа')
    tip('Fans',d.rpm,'Средние обороты по тахометрам, не процент PWM')
    tip('Memory',d.used,'Видеопамять без резерва · занято / всего (ГиБ)')
    local memory=d.used and decimal(d.used/1024)..' / '..decimal(d.total/1024)..' ГБ' or '— / — ГБ'
    local x=pad+(w==400 and 12 or 8)
    local y,h=232,8
    if w<320 then
        local function gb(n) return (fmt('%.1f',n/1024):gsub('[.,]0$',''):gsub('%.',',')) end
        if d.used then
            set('Memory','ToolTipText','Видеопамять без резерва · '..memory..' (ГиБ)')
            memory=gb(d.used)..' / '..gb(d.total)..' ГБ'
        end
        set('MemoryLabel','Text',#memory-#' ГБ'>(w==224 and 10 or 12) and 'VRAM' or 'VRAM · занято')
        x,y,h=pad+6,w==256 and 146 or 131,7
    end
    set('Memory','Text',memory)
    local len=d.used and math.max(1,round((w-2*x)*d.used/d.total))
    shape('Bar',1,d.used and d.used>0 and fmt('Rectangle %d,%d,%d,%d,4 | StrokeWidth 0 | Fill Color ',x,y,len,h)..ice or nil)
    return 0
end
