-- Only real patched functions run; engine and database boundaries are stubbed.
print = function() end
include = function() end
Events = nil
IsCulDivActive = function() return false end
MAJOR_PLACEMENT, MINOR_PLACEMENT = 1, 2
MAJOR_TSL_ONLY, MAJOR_TSL_RANDOM, MAJOR_ALL_RANDOM = 1, 2, 3
MINOR_TSL_ONLY, MINOR_TSL_RANDOM, MINOR_ALL_RANDOM = 1, 2, 3
SlotStatus = { SS_TAKEN = 1, SS_COMPUTER = 2, SS_CLOSED = 3, SS_OBSERVER = 4 }
GameDefines = { MAX_MAJOR_CIVS = 24, MAX_CIV_PLAYERS = 29 }
local data, options, statuses, civs, writes, minorCount, seed
local function rows(items)
    local indexed = {}
    for _, row in ipairs(items) do
        if row.ID then indexed[row.ID] = row end
        if row.Type then indexed[row.Type] = row end
    end
    return setmetatable(indexed, { __call = function(_, filter)
        local i = 0
        return function()
            repeat
                i = i + 1
                local row = items[i]
                if not row then return end
                if not filter or not row.MapPrefix or filter:find("'" .. row.MapPrefix .. "'", 1, true) then return row end
            until false
        end
    end })
end
local majorRows, majorStarts, dropdownRows = {}, {}, {}
for id = 0, 21 do
    table.insert(majorRows, { ID = id, Type = 'CIV_' .. id })
    table.insert(dropdownRows, { CivID = id, ShortDescription = 'Civ ' .. id })
    if id < 20 then table.insert(majorStarts, { Type = 'CIV_' .. id }) end
end
table.insert(dropdownRows, dropdownRows[1]) -- multiple leaders must not duplicate a civilization
GameInfo = {
    Civilizations = rows(majorRows), Civilizations_TestStartPosition = rows(majorStarts),
    Civilizations_OtherStartPosition = rows({ { Type = 'CIV_21' } }),
    Civilizations_YnAEMP = rows({ { CivilizationType = 'CIV_20', MapPrefix = 'Test' } }),
    MinorCivilizations = rows({ { ID=0, Type='MINOR_A' }, { ID=1, Type='MINOR_B' },
        { ID=2, Type='MINOR_C' }, { ID=3, Type='MINOR_D' }, { ID=4, Type='MINOR_E' }, { ID=5, Type='MINOR_F' } }),
    MinorCiv_TestStartPosition = rows({ { Type='MINOR_A' }, { Type='MINOR_B' }, { Type='MINOR_A' } }),
    MinorCiv_OtherStartPosition = rows({}),
    MinorCivilizations_YnAEMP = rows({ { MinorCivType='MINOR_C', MapPrefix='Test' },
        { MinorCivType='MINOR_D', MapPrefix='Test' }, { MinorCivType='MINOR_A', MapPrefix='Test' } }),
}
DB = { Query = function() return rows(dropdownRows)() end }
g_MapList = { { TablePrefix = 'Test' }, { TablePrefix = 'Other' } }
modUserData = { GetValue = function(k) return data[k] end, SetValue = function(k,v) data[k]=v end }
PreGame = {
    GetMapOption = function(k) return options[k] end,
    GetSlotStatus = function(i) return statuses[i] end,
    GetCivilization = function(i) return civs[i] end,
    SetCivilization = function(i,v) civs[i]=v; writes=writes+1 end,
    SetNumMinorCivs = function(n) minorCount=n end,
}
Network = { GetMapRandSeed = function() return seed end }
assert(loadstring(functions, '=YnaemFunctions'))()
assert(loadstring(pulldown, '=pulldown'))()
assert(loadstring(selection, '=selection'))()
assert(loadstring(maxminor, '=GetMaxMinor'))()
local function reset()
    data = { MapID=1, NumMinorCivs=3, MajorPlacement=1, MinorPlacement=1, ToRemove='.' }
    options, statuses, civs = {1,1}, {}, {}
    for i=0,23 do statuses[i]=SlotStatus.SS_CLOSED; civs[i]=-1 end
    statuses[0]=SlotStatus.SS_TAKEN
    writes, minorCount, seed = 0, 99, 12345
end
local function twenty()
    reset()
    for i=1,19 do statuses[i]=SlotStatus.SS_COMPUTER end
    civs[3]=3 -- manual AI
    statuses[7]=SlotStatus.SS_TAKEN; civs[7]=7 -- manual hotseat
    civs[22]=1 -- inactive choice must not reserve CIV_1
    statuses[23]=SlotStatus.SS_OBSERVER
    assert(ResolveTSLSlots())
    local unique, result = {}, {}
    for i=0,19 do
        assert(CivHasTSL(civs[i]) and not unique[civs[i]])
        unique[civs[i]]=true; result[#result+1]=civs[i]
    end
    assert(civs[3]==3 and civs[7]==7 and civs[22]==1 and civs[23]==-1)
    assert(writes==18 and minorCount==3)
    return table.concat(result, ',')
end
local first=twenty()
assert(twenty()==first, 'same engine seed must resolve the same slots')
reset(); civs[0]=21 -- manual non-TSL must survive
assert(ResolveTSLSlots()); assert(civs[0]==21 and writes==0)
reset(); for i=1,21 do statuses[i]=SlotStatus.SS_COMPUTER end
local ok,message=ResolveTSLSlots()
assert(not ok and message:find('unused civilizations') and writes==0 and minorCount==99)
reset(); data.MapID=2; civs[0]=21; statuses[1]=SlotStatus.SS_COMPUTER
assert(not ResolveTSLSlots() and writes==0) -- selected map is authoritative
reset(); data.NumMinorCivs=5
assert(not ResolveTSLSlots() and writes==0 and minorCount==99)
reset(); data.NumMinorCivs=0
assert(ResolveTSLSlots() and minorCount==0)
reset(); assert(GetMaxMinor()==4) -- extension rows included, duplicate starts not counted twice
for _, mode in ipairs({2,3}) do
    reset(); options={mode,mode}
    assert(ResolveTSLSlots() and writes==0 and minorCount==99 and civs[0]==-1)
end
reset(); options={2,1}; assert(ResolveTSLSlots() and writes==0 and minorCount==3)
reset(); options={1,2}; assert(ResolveTSLSlots() and writes==1 and minorCount==99)

-- Native map-load replacement logic. Plots track reservations so subsequent picks cannot overlap.
local changes, blocked, occupied, rng, rngCalls, plotCache
local function getPlot(id)
    if not plotCache[id] then
        plotCache[id] = { SetStartingPlot=function(_, value) occupied[id]=value or nil end }
    end
    return plotCache[id]
end
local function player(id, minorID, start)
    return {
        GetMinorCivType=function() return minorID end,
        GetCivilizationType=function() return -1 end,
        GetStartingPlot=function() return start end,
        SetStartingPlot=function(_, plot)
            start=plot
            if plot then plot:SetStartingPlot(true) end
        end,
        ChangeType=function(new) minorID=new end,
        KillUnits=function() error('must never delete a selected TSL minor') end,
    }
end
GetStartingPositionCiv=function() return false end
GetStartingPositionMinorCiv=function(id)
    if id ~= -1 and MinorCivHasTSL(id) and not blocked[id] and not occupied[id+100] then return getPlot(id+100) end
    return false
end
Map={ Rand=function(n,reason)
    assert(n>0 and reason=='YnAEMP TSL city states')
    rng=(rng*17+13)%997; rngCalls=rngCalls+1
    return rng%n
end }
Game={ ChangeMinorPlayer=function(i,new)
    changes=changes+1; Players[i].ChangeType(new)
end }
assert(loadstring(minor))()
assert(loadstring(populate))()
assert(loadstring(finalizer))()
YnaemRemoveCiv=function() error('must not delete a selected minor') end
local function loadCase(ids)
    reset(); data.NumMinorCivs=#ids
    changes, blocked, occupied, rng, rngCalls, plotCache=0, {}, {}, 91, 0, {}
    Players={}
    for i=0,23 do Players[i]=player(i,-1) end
    for i=24,28 do
        local start=i-23 <= #ids and getPlot(i+1000) or nil
        if start then start:SetStartingPlot(true) end
        Players[i]=player(i,ids[i-23] or -1,start)
    end
end
local function types()
    local result={}
    for i=24,28 do result[#result+1]=Players[i]:GetMinorCivType() end
    return table.concat(result, ',')
end
loadCase({0,4,5})
PopulateWorld()
assert(Players[24]:GetMinorCivType()==0 and changes==2 and rngCalls==2 and data.ToRemove=='')
local seen={}
for i=24,26 do
    local id=Players[i]:GetMinorCivType()
    assert(MinorCivHasTSL(id) and not seen[id] and Players[i]:GetStartingPlot()==getPlot(id+100))
    assert(not occupied[i+1000], 'old minor starting flag must be cleared')
    seen[id]=true
end
FinalizeCityState(3)
local result=types()
loadCase({0,4,5}); PopulateWorld(); assert(types()==result)
loadCase({0,1}); PopulateWorld(); assert(changes==0 and rngCalls==0)
loadCase({}); PopulateWorld(); assert(changes==0 and data.ToRemove=='')
loadCase({0}); data.NumMinorCivs=2
assert(not pcall(PopulateWorld) and changes==0 and occupied[1024] and data.TSLPlacementFailed=='true')
loadCase({0,4}); blocked[0]=true; PopulateWorld()
assert(changes==2 and Players[24]:GetMinorCivType()~=0)
loadCase({0,4,5}); blocked[1]=true; blocked[2]=true; blocked[3]=true
local success, failure=pcall(PopulateWorld)
assert(not success and failure:find('minimum distance') and changes==0)
for i=24,26 do assert(Players[i]:GetStartingPlot()==getPlot(i+1000) and occupied[i+1000]) end
assert(data.TSLPlacementFailed=='true' and not pcall(FinalizeCityState,3))
loadCase({4}); data.MinorPlacement=MINOR_ALL_RANDOM; PopulateWorld()
assert(changes==0 and rngCalls==0 and Players[24]:GetStartingPlot()==getPlot(1024) and data.ToRemove=='.')
loadCase({4}); data.MinorPlacement=MINOR_TSL_RANDOM; PopulateWorld()
assert(changes==0 and rngCalls==0 and Players[24]:GetStartingPlot()==getPlot(1024) and data.ToRemove=='')

-- Real Europe (Giant) data, original distance checker and TSL coordinate lookup.
local fixture=assert(loadstring(europe, '=europe fixture'))()
assert(#fixture.majors==20 and #fixture.minors==35)
local function europeCase()
    reset(); data.NumMinorCivs=20; data.MinorDistance=2
    changes, occupied, rng, rngCalls=0, {}, 91, 0
    GameDefines={MAX_MAJOR_CIVS=43, MAX_CIV_PLAYERS=63}
    GameInfo.Civilizations=rows(fixture.majors)
    GameInfo.Civilizations_TestStartPosition=rows(fixture.majors)
    GameInfo.Civilizations_YnAEMP=rows({})
    GameInfo.MinorCiv_TestStartPosition=rows(fixture.minors)
    GameInfo.MinorCivilizations_YnAEMP=rows({})
    local allMinors={}
    for _, row in ipairs(fixture.minors) do allMinors[#allMinors+1]=row end
    for id=100,119 do allMinors[#allMinors+1]={ID=id,Type='OFFMAP_'..id} end
    GameInfo.MinorCivilizations=rows(allMinors)
    local dropdown={}
    for _, row in ipairs(fixture.majors) do dropdown[#dropdown+1]={CivID=row.ID,ShortDescription=row.Type} end
    DB.Query=function() return rows(dropdown)() end
    for i=0,19 do statuses[i]=SlotStatus.SS_COMPUTER end
    statuses[0]=SlotStatus.SS_TAKEN
    assert(ResolveTSLSlots() and writes==20 and minorCount==20)
    local majorSeen={}
    for i=0,19 do assert(CivHasTSL(civs[i]) and not majorSeen[civs[i]]); majorSeen[civs[i]]=true end
    local grid={}
    Map.GetGridSize=function() return 180,100 end
    Map.IsWrapX=function() return false end
    Map.IsWrapY=function() return false end
    Map.GetPlotXY=function(_,y,x)
        if x<0 or x>=180 or y<0 or y>=100 then return end
        local key=x..','..y
        if not grid[key] then
            grid[key]={SetStartingPlot=function(_,v) occupied[key]=v or nil end,
                IsStartingPlot=function() return occupied[key] end}
        end
        return grid[key]
    end
    g_BosphorusPlot={}
    g_MinorDistanceValue={0,2,4,6,9}
    assert(loadstring(vicinity, '=CheckVicinity'))()
    assert(loadstring(minor_start, '=GetStartingPositionMinorCiv'))()
    Players={}
    for i=0,42 do
        local row=fixture.majors[i+1]
        local plot=row and Map:GetPlotXY(row.Y,row.X)
        if plot then plot:SetStartingPlot(true) end
        Players[i]=player(i,-1,plot)
    end
    for i=43,62 do Players[i]=player(i,i+57) end
    PlaceTSLMinors()
    assert(changes==20 and data.ToRemove=='')
    local seen={}
    for i=43,62 do
        local id=Players[i]:GetMinorCivType()
        assert(MinorCivHasTSL(id) and not seen[id] and Players[i]:GetStartingPlot())
        seen[id]=true
    end
    FinalizeCityState(20)
end
europeCase()
