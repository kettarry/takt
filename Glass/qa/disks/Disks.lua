local function set(m,k,v)
    SKIN:Bang('!SetOption',m,k,tostring(v))
end

local function number(key)
    local m=SKIN:GetMeasure(key)
    local n=m and m:GetValue()
    if n and n>=0 and n<math.huge then return n end
end

local function gb(n)
    if n>0 and n<2^30 then return '<1' end
    return tostring(math.floor(n/2^30+0.5))
end

local function matched(key,drive,verified)
    local m=SKIN:GetMeasure(key)
    if m and m:GetStringValue()==drive then
        local n=number(key)
        if n and (n>0 or verified) then return n end
    end
end

local function fmt(n)
    if not n then return '—' end
    if n>0 and n<0.1 then return '<0,1' end
    if n>=100 then return tostring(math.floor(n+0.5)) end
    return (string.format('%.1f',n):gsub('%.',','):gsub(',0$',''))
end

local function speed(mb,small)
    if small then
        if mb and mb>=99999.5 then return (string.format('%.1e',mb):gsub('e%+0*','e'):gsub('%.',',')) end
        return fmt(mb)
    end
    local units={'МБ/с','ГБ/с','ТБ/с','ПБ/с','ЭБ/с'}
    local u=1
    while mb and mb>=999.5 and u<#units do mb=mb/1024; u=u+1 end
    return fmt(mb)..' '..units[u]
end

local function row(i,width)
    local drive=SKIN:GetVariable('Volume'..i)
    local valid=drive and drive:match('^[A-Z]:$')
    set('Letter'..i,'Text',valid and drive or '—')
    local f,t=number('Free'..i),number('Total'..i)
    local ok=valid and number('Kind'..i)==4 and t and t>0 and f and f<=t and SKIN:GetMeasure('Free'..i):GetMaxValue()==t
    local used=ok and t-f
    local space=ok and gb(used)..' / '..gb(t)..' ГБ' or '— / — ГБ'
    if width then
        set('Space'..i,'ToolTipText','Полоса показывает занятое место. '..space)
        if ok and t>=99999.5*2^30 then
            local divisor,unit=2^40,'ТБ'
            if t>=99999.5*divisor then divisor,unit=2^50,'ПБ' end
            space=fmt(used/divisor)..' / '..fmt(t/divisor)..' '..unit
        end
    end
    set('Space'..i,'Text',space)
    set('Bar'..i,'Hidden',ok and used>0 and 0 or 1)
    if ok and used>0 then
        local w=math.max(1,math.floor(used/t*tonumber(SKIN:GetVariable('Span'))+0.5))
        set('Bar'..i,'Shape','Rectangle 0,0,'..w..','..(width and 7 or 12)..','..math.min(4,math.floor(w/2))..' | Fill Color 9CE3F2 | StrokeWidth 0')
    end
    -- UsageMonitor exposes no PDH status. Never trust a bare zero.
    local verified=number('Verified'..i)==1
    local idle=ok and matched('Idle'..i,drive,verified)
    local active=idle and idle<=100 and 100-idle
    set('Active'..i,'Text',(active and idle>0 and idle<=0.05 and '>99,9' or fmt(active))..' %')
    for key,meter in pairs({Read='Reading',Write='Writing'}) do
        local bytes=ok and matched(key..i,drive,verified)
        local mb=bytes and bytes/2^20
        local full=fmt(mb)..' МБ/с'
        if width then
            local label=key=='Read' and 'Чтение' or 'Запись'
            set(meter..i,'ToolTipText',label..': '..full..'. Прочерк — нет подтверждённых данных.')
        end
        set(meter..i,'Text',width and speed(mb,width==224) or full)
    end
    local temp=ok and matched('Thermal'..i,drive,true)
    set('Temp'..i,'Text',(temp and temp<=150 and tostring(math.floor(temp+0.5)) or '—')..' °C')
    return ok and matched('SSD'..i,drive,false)==1
end

function Update()
    local all=true
    local width=tonumber(SKIN:GetVariable('CompactWidth'))
    for i=1,math.min(3,math.max(1,tonumber(SKIN:GetVariable('Count')) or 1)) do all=row(i,width) and all end
    set('Media','Text',(all and 'SSD' or '—')..(width==224 and ' · МБ/с' or ''))
    return 0
end
