local tab, pad, span, gpu = 'CPU',18,364,false
local compact
local fmt=string.format
local function set(m,k,v) SKIN:Bang('!SetOption',m,k,v) end
local function valid(n) return n and n>=0 and n<math.huge end
local function real(s) return s and s:find('%S') and s:lower()~='idle' and s:lower()~='_total' end
local function safe(s)
    -- Lua 5.1's locale-dependent %c can split multibyte names. Strip ASCII controls only.
    return (s:gsub('[%z\1-\31\127]',' '):gsub('#','＃'):gsub('%%','％'):gsub('%[','［'):gsub('%]','］'):gsub('"','″'))
end
local function grouped()
    local rows,seen={},{}
    local logical=tonumber(SKIN:GetVariable('Logical'))
    if tab=='CPU' and (not valid(logical) or logical<1) then return rows end
    for i=1,6 do
        local m=SKIN:GetMeasure(tab..i)
        if m then
            local name,v=m:GetStringValue(),m:GetValue()
            if real(name) and valid(v) and not seen[name] then
                seen[name]=true
                -- Percent=0 overrides CPU alias normalization. RawValue=0: formatted PDH.
                rows[#rows+1]={name=safe(name),value=tab=='RAM' and v/1048576 or math.min(v/logical,100),key=name}
            end
        end
    end
    return rows
end
local function paint(rows)
    table.sort(rows,function(a,b) if a.value==b.value then return a.key<b.key end return a.value>b.value end)
    local peak=rows[1] and rows[1].value or 0
    for i=1,6 do
        local r=rows[i]
        local n=r and r.name or '—'
        set('Name'..i,'Text',n)
        set('Name'..i,'ToolTipText',r and (r.tip or n) or ' ')
        local value='—'
        if r then
            value=tab=='RAM' and fmt('%.0f МБ',r.value) or (fmt('%.1f',r.value):gsub('%.0$',''):gsub('%.',','))..' %'
        end
        set('Value'..i,'Text',value)
        local w=r and peak>0 and math.floor(span*r.value/peak+0.5) or 0
        set('Bar'..i,'Shape',w>0 and fmt('Rectangle %d,0,%d,%d,1 | StrokeWidth 0 | Fill Color 9CE3F2',pad,w,compact and 2 or 3) or 'Rectangle 0,0,1,1 | StrokeWidth 0 | Fill Color 00000000')
    end
end
function Initialize()
    local width=tonumber(SKIN:GetVariable('Width'))
    compact=width==224 or width==256
    pad=width==224 and 9 or width==400 and 18 or 12
    span=width-2*pad
end
local function engines(list,card)
    local peak,seen=nil,{}
    if list=='-' or not card:match('^%x+:%d+$') then return nil end
    for token in (list..'+'):gmatch('(.-)%+') do
        local id,engine,p=token:match('^(%x+:%d+):(%d+):([%d%.]+)$')
        p=tonumber(p)
        if not valid(p) or p>100 then return nil end
        if id==card then
            if seen[engine] then return nil end
            seen[engine]=true
            peak=math.max(peak or 0,p)
        end
    end
    return peak
end
local function snapshot()
    local m=SKIN:GetMeasure('Snapshot')
    local s=m and m:GetStringValue() or ''
    local stamp,count,card,data=s:match('^(%d+)|(%d+)|([^|]+)|(.+)$')
    local now=os.time()
    count=tonumber(count)
    if not valid(count) or count<1 or tonumber(stamp)>now or now-tonumber(stamp)>3 then return end
    local lists,seen={CPU={},RAM={},GPU={} },{}
    for row in (data..'|'):gmatch('(.-)|') do
        local pid,start,cpu,ram,eng,name=row:match('^([1-9]%d*),([1-9]%d*),([^,]+),([^,]+),([^,]+),(.+)$')
        if not pid or seen[pid] then return end
        seen[pid]=true
        if real(name) then
            local function add(t,v)
                if valid(v) then
                    local a=lists[t]
                    local title=safe(name)
                    local tip=title..' · PID '..pid
                    a[#a+1]={key=pid..':'..start,name=compact and title or tip,tip=tip,value=v}
                end
            end
            cpu,ram=tonumber(cpu),tonumber(ram)
            if valid(cpu) then add('CPU',math.min(100,cpu/count)) end
            if valid(ram) then add('RAM',ram/1048576) end
            add('GPU',engines(eng,card))
        end
    end
    return lists
end
function Update()
    local lists=snapshot()
    gpu=lists~=nil and #lists.GPU>0
    if not gpu and tab=='GPU' then tab='CPU' end
    local mode=lists and 'по PID' or 'по именам'
    if compact then
        set('Top','ToolTipText',mode..(lists and ' — отдельные процессы' or ' — сумма одноимённых экземпляров'))
    else set('Mode','Text',mode) end
    set('TabGPU','ToolTipText',gpu and 'Максимум движков выбранной карты' or 'Нет подтверждённой привязки PID к выбранной карте. Нужен Takt.dll.')
    set('TabGPU','LeftMouseUpAction',gpu and "[!CommandMeasure Logic \"Select('GPU')\"]" or '')
    for _,t in ipairs({'CPU','RAM','GPU'}) do
        set('Tab'..t,'FontColor',tab==t and '10252E' or (t=='GPU' and not gpu and '85929F' or 'CBD4DE'))
        if not compact then
            set('Tab'..t,'SolidColor',tab==t and '9CE3F2' or 'FFFFFF10')
        elseif t==tab then
            local step=(span-6)/3
            local index=t=='CPU' and 0 or t=='RAM' and 1 or 2
            local x=pad+3+math.floor(index*step+0.5)
            set('Tabs','Shape2',fmt('Rectangle %d,3,%d,24,6 | StrokeWidth 0 | Fill Color E4EDF4',x,math.floor(step)))
        end
    end
    paint(lists and lists[tab] or grouped())
    return 0
end
function Select(t)
    if t=='CPU' or t=='RAM' or (t=='GPU' and gpu) then
        tab=t;Update();SKIN:Bang('!UpdateMeter','*');SKIN:Bang('!Redraw')
    end
end
