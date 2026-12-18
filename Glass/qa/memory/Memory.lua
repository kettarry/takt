local G=1073741824
local function read(name)
    local m=SKIN:GetMeasure(name)
    local v=m and m:GetValue()
    if v and v>=0 and v<math.huge then return v end
end
local function set(m,k,value)
    SKIN:Bang('!SetOption',m,k,tostring(value))
end
local function text(m,v) set(m,'Text',v or '—') end
local function gb(n)
    if n>0 and n<0.05 then return '<0,1' end
    return (string.format('%.1f',n):gsub('%.',','))
end
local function amount(n) return n and gb(n/G)..' ГБ' end
local samples,last,total,left,width
local base,plot,bar,big
function Initialize()
    samples,last,total={},nil,nil
    left=tonumber(SKIN:GetVariable('Inset'))
    width=tonumber(SKIN:GetVariable('Span'))
    base=tonumber(SKIN:GetVariable('PlotBase')) or 276
    plot=tonumber(SKIN:GetVariable('PlotHeight')) or 32
    bar=tonumber(SKIN:GetVariable('BarY')) or 110
    big=tonumber(SKIN:GetVariable('BigPt'))
end
local function pagefile()
    local state=read('PageState')
    local used,size=read('PageUsedMiB'),read('PageSizeMiB')
    if state==1 then return 'Отключён' end
    if state==2 and size and size>0 and used and used<=size then
        local capacity=gb(size/1024)
        if big then capacity=capacity:gsub(',0$','') end
        return gb(used/1024)..' / '..capacity..' ГБ'
    end
end
local blank='Rectangle 0,0,1,1 | StrokeWidth 0 | Fill Color 00000000'
local function shape(m,i,s) set(m,i==1 and 'Shape' or 'Shape'..i,s or blank) end
local function history(t,u)
    local now=os.time()
    if t~=total or (last and (now<last or now-last>=60)) then samples={} end
    last,total=now,t
    samples[now]=u
    for sec in pairs(samples) do if sec<=now-60 then samples[sec]=nil end end
    local px,py
    local path={left..','..base}
    local function point(x,y) path[#path+1]='LineTo '..x..','..y end
    local connected=false
    for i=1,60 do
        local v=samples[now-60+i]
        local line
        if v then
            local x=left+math.floor(width*(i-1)/59+0.5)
            local y=base-math.floor(plot*v/t+0.5)
            if px then
                if not connected then point(px,base); point(px,py) end
                point(x,y)
                connected=true
                line=string.format('Line %d,%d,%d,%d | StrokeWidth 2 | Stroke Color 9CE3F2 | StrokeStartCap Round | StrokeEndCap Round',px,py,x,y)
            else
                line=string.format('Ellipse %d,%d,1.5 | Fill Color 9CE3F2 | StrokeWidth 0',x,y)
            end
            px,py=x,y
        else
            if connected then point(px,base) end
            connected=false
            px=nil
        end
        shape('Plot',i,line)
    end
    if connected then point(px,base) end
    if #path>1 then
        set('Area','Surface',table.concat(path,' | ')..' | ClosePath 1')
        shape('Area',1,'Path Surface | Fill LinearGradient Fade | StrokeWidth 0')
    else shape('Area',1,nil) end
end
function Update()
    local t,u,f=read('TotalRAM'),read('UsedRAM'),read('FreeRAM')
    if t==0 then t=nil end
    -- PhysicalMemory measures can read slightly different snapshots.
    if not (t and u and f and u<=t and f<=t and math.abs(u+f-t)<=math.min(t/100,16777216)) then
        u,f=nil,nil
    end
    local cap=t and gb(t/G):gsub(',0$','')..' ГБ'
    text('Capacity',cap)
    text('Used',amount(u))
    text('Free',amount(f))
    local cache=read('CacheBytes')
    -- UsageMonitor has no separate success flag for a zero result.
    local status=read('CacheState')
    text('Cache',cache and (status==1 or (status==2 and cache>0)) and amount(cache))
    local pages=pagefile()
    text('Pages',pages)
    if big then
        local wide=pages and pages:find('/') and #pages>(width<220 and 15 or 18)
        text('PagesLabel',wide and 'Подкачка' or 'Файл подкачки')
        set('Pages','FontSize',wide and #pages>20 and 9 or 10.5)
        local pt=t and t>=1999*G and 15 or big
        set('Used','FontSize',pt); set('Free','FontSize',pt)
    end
    text('Scale',cap and '0–'..cap)
    local stop=u and math.floor(width*u/t+0.5) or 0
    for i=1,32 do
        local x=math.floor(width*(i-1)/32+0.5)
        local edge=math.floor(width*i/32+0.5)-2
        local length=math.min(stop,edge)-x
        shape('Fill',i,length>0 and string.format('Rectangle %d,%d,%d,%d | Fill Color 9CE3F2 | StrokeWidth 0',left+x,bar,length,big and 14 or 22))
    end
    history(t,u)
    return 0
end
