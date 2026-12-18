local floor, fmt = math.floor, string.format

function Duration(seconds)
    local minutes = floor(seconds / 60)
    local hours = floor(minutes / 60)
    if hours < 1 then return minutes .. ' мин' end
    if hours < 24 then return fmt('%d ч %02d мин', hours, minutes % 60) end
    return fmt('%d д %02d ч', floor(hours / 24), hours % 24)
end

local months = {'января','февраля','марта','апреля','мая','июня','июля','августа','сентября','октября','ноября','декабря'}
local weekdays = {'Воскресенье','Понедельник','Вторник','Среда','Четверг','Пятница','Суббота'}
local lengths = {31,28,31,30,31,30,31,31,30,31,30,31}
local clock, elapsed, lastDay, boot
local values = {}
local function set(m,k,v)
    local key = m .. ':' .. k
    if values[key] ~= v then
        SKIN:Bang('!SetOption',m,k,v)
        values[key] = v
    end
end

local first, step, edge
local function days(y,m)
    if m == 2 and y%4 == 0 and (y%100 ~= 0 or y%400 == 0) then return 29 end
    return lengths[m]
end
local function calendar(y,m,d,w)
    local n = days(y,m)
    local previous = days(y,m==1 and 12 or m-1)
    local gap = (w-d)%7
    local today = gap+d-1
    set('Year','Text',tostring(y))
    set('Date','Text',fmt('%s, %d %s',weekdays[w+1],d,months[m]))
    set('Today','X',fmt('(#Inset#+%d*#Pitch#)',today%7))
    set('Today','Y',tostring((first or 197)+(step or 36)*floor(today/7)))
    set('Today','Hidden','0')
    for i=0,41 do
        local id,day = 'Cell'..i,i-gap+1
        local adjacent = day<1 or day>n
        local shown = day<1 and previous+day or (day>n and day-n or day)
        set(id,'Text',adjacent and not first and '' or tostring(shown))
        set(id,'FontColor',i==today and '101920' or (first and adjacent and 'B2C1CEF0') or (i%7>=5 and 'FFC28B' or 'F6F8FB'))
        set(id,'FontWeight',i==today and '700' or '400')
    end
end

function Initialize()
    first = SKIN.GetVariable and tonumber(SKIN:GetVariable('FirstRow',''))
    step = SKIN.GetVariable and tonumber(SKIN:GetVariable('RowStep',''))
    edge = first and tonumber(SKIN:GetVariable('UpRight',''))
    clock = SKIN:GetMeasure('LocalClock')
    elapsed = SKIN:GetMeasure('Elapsed')
end

function Update()
    local stamp = clock and clock:GetStringValue() or ''
    local valid = #stamp==15 and stamp:match('^%d+$')
    local key = valid and stamp:sub(1,8) or ''
    set('HM','Text',valid and stamp:sub(9,10)..':'..stamp:sub(11,12) or '—')
    set('Sec','Text',valid and ':'..stamp:sub(13,14) or '')
    if key~=lastDay then
        if valid then
            calendar(tonumber(key:sub(1,4)),tonumber(key:sub(5,6)),tonumber(key:sub(7)),tonumber(stamp:sub(15)))
        else
            set('Year','Text','—'); set('Date','Text','—'); set('Today','Hidden','1')
            for i=0,41 do set('Cell'..i,'Text','') end
        end
        lastDay = key
    end

    -- GetTickCount64 seconds are a duration, not a Windows or Unix timestamp.
    -- Subtract before local conversion, including across daylight saving changes.
    local now,up = os.time(),elapsed and elapsed:GetValue()
    local duration,start,tip = '—','—','Время запуска Windows недоступно'
    if now and up and up>0 and up<now then
        duration = Duration(up)
        -- Both samples are truncated to seconds; suppress one-second jitter.
        local candidate = now-floor(up)
        if not boot or math.abs(candidate-boot)>1 then boot=candidate end
        if valid and os.date('%Y%m%d',now)==key then
            start = 'С '..os.date(os.date('%Y%m%d',boot)==key and '%H:%M' or '%d.%m',boot)
            tip = 'С последней перезагрузки Windows: '..os.date('%d.%m.%Y, %H:%M:%S',boot)
        end
    else
        boot=nil
    end
    if edge then
        -- Segoe UI Semibold 13px, tabular digits. Keep a 3px gap after the icon.
        local digits = #(duration:match('^%d+') or '')
        local width = 13
        if digits>0 then
            local suffix = up<3600 and 30 or (up<86400 and 58 or 38)
            width = suffix + math.ceil(7.25*digits)
        end
        set('Power','X',tostring(edge-19-width))
    end
    set('Up','Text',duration)
    set('Start','Text',start)
    set('Hover','ToolTipText',tip)
    return 0
end
