local function get(n,str)
    local m=SKIN:GetMeasure(n)
    if not m then return end
    if str then return m:GetStringValue() end
    local v=m:GetValue()
    if v and v>=0 and v<math.huge then return v end
end
local function set(m,k,v) SKIN:Bang('!SetOption',m,k,v or '—') end
local function text(m,v) set(m,'Text',v) end
local bits={'бит/с','Кбит/с','Мбит/с','Гбит/с','Тбит/с'}
local function fmt(n,units)
    if not n then return end
    local i=1
    while n>=999.5 and i<#units do n=n/1000; i=i+1 end
    local s=string.format(n>=100 and '%.0f' or n>=10 and '%.1f' or '%.2f',n)
    return s:gsub('([.,]%d-)0+$','%1'):gsub('[.,]$',''):gsub('%.',',')..' '..units[i]
end
local last,id,up,series,left,width,probing,height,bases
function Initialize()
    probing=false
    last,id,up,series=nil,nil,false,{In={},Out={}}
    left=tonumber(SKIN:GetVariable('Inset'))
    width=tonumber(SKIN:GetVariable('Span'))
    height=tonumber(SKIN:GetVariable('PlotHeight')) or 32
    bases={In=tonumber(SKIN:GetVariable('InBase')) or 128,Out=tonumber(SKIN:GetVariable('OutBase')) or 228}
end
local blank='Rectangle 0,0,1,1 | StrokeWidth 0 | Fill Color 00000000'
local function plot(side,now,value,base,color)
    local data=series[side]
    data[now]=value
    local peak,scale=0,1
    for t,v in pairs(data) do
        if t<now-60 then data[t]=nil else peak=math.max(peak,v) end
    end
    while scale<peak do scale=scale*2 end
    text(side..'Scale',next(data) and '0–'..fmt(scale,bits))
    local path={left..','..base}
    local function point(x,y) path[#path+1]='LineTo '..x..','..y end
    local px,py,active
    for i=0,60 do
        local v=data[now-60+i]
        local shape=blank
        if v then
            local x=left+math.floor(width*i/60+0.5)
            local y=base-math.floor(height*v/scale+0.5)
            if px then
                if not active then point(px,base);point(px,py) end
                active=true;point(x,y)
                shape=string.format('Line %d,%d,%d,%d | StrokeWidth 2 | Stroke Color %s | StrokeStartCap Round | StrokeEndCap Round',px,py,x,y,color)
            else
                shape=string.format('Ellipse %d,%d,1 | Fill Color %s | StrokeWidth 0',x,y,color)
            end
            px,py=x,y
        else
            if active then point(px,base) end
            px,active=nil,false
        end
        set(side..'Plot',i==0 and 'Shape' or 'Shape'..(i+1),shape)
    end
    if active then point(px,base) end
    if #path>1 then set(side..'Area','Surface',table.concat(path,' | ')..' | ClosePath 1') end
    set(side..'Area','Shape',#path>1 and 'Path Surface | Fill LinearGradient Fade | StrokeWidth 0' or blank)
end
local bytes={'Б','КБ','МБ','ГБ','ТБ','ПБ'}
local compactBytes={'Б','КБ','МБ','ГБ','ТБ','ПБ','ЭБ'}
local function totals(guid)
    local state=get('DayState')
    local valid=guid and (state==1 or state==2) and get('DayGuid',true)==guid
        and get('LocalDate')==tonumber(os.date('%Y%m%d'))
    for _,side in ipairs({'In','Out'}) do
        text('Day'..side,fmt(valid and get(side..'Bytes'),height<32 and compactBytes or bytes))
    end
    local partial=valid and state==2
    if height<32 then
        text('DayNote',partial and 'неполный день' or 'с LAN')
    else
        text('DayNote',partial and 'Включая LAN · неполный день' or 'Включая LAN · местное время')
    end
end
local function latency(online)
    local target=SKIN:GetVariable('PingTarget') or ''
    local off=not target:find('%S')
    local enable=online and target:match('^[%w%.%-:]+$')~=nil or false
    local label=off and 'выключен'
    if probing~=enable then
        probing=enable
        SKIN:Bang('!SetVariable','Reply','0')
        set('Probe','Disabled',enable and '0' or '1')
    elseif enable and SKIN:GetVariable('Reply')=='1' then
        local ms=get('Probe')
        if ms then label=ms==30000 and 'нет ответа' or math.floor(ms)..' мс' end
    end
    text('Latency',label)
end
function Update()
    local now=os.time()
    local link=SKIN:GetVariable('Link') or ''
    local alias,guid=get('Alias',true),get('Guid',true)
    local bound=alias==link and link~='' and not tonumber(link) and link:lower()~='best' and guid and guid~='' and guid~='0'
    local online=bound and get('Status')==1
    text('Adapter',bound and alias)
    if (bound and id~=guid) or (last and now<last) then
        series={In={},Out={}};up=false
    end
    if bound then id=guid end
    local valid=online and up and last==now-1
    for _,side in ipairs({'In','Out'}) do
        local value
        if valid then value=get(side..'Bits')
        elseif last==now and online and up then value=series[side][now] end
        text(side..'Rate',fmt(value,bits))
        plot(side,now,value,bases[side],side=='In' and '9CE3F2' or 'FFC28B')
    end
    totals(bound and guid)
    latency(online and id==guid and (not last or up or not probing))
    last,up=now,online
    return 0
end
