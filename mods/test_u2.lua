-- Load the entire installed file; stub engine boundaries, not the resource/initialization flow.
include = function() end
assert(loadstring(loading, '=YnaemLoading.lua'))()
local messages, placed, queries, extensionCalls, stages, data
print = function(message)
    messages[#messages+1] = message
    if message == 'Ynaem pre-load setup finished' then stages[#stages+1] = 'finished' end
end
modUserData = {
    GetValue = function(key) return data[key] end,
    SetValue = function(key, value) data[key] = value end,
}
g_MapList = { { TablePrefix = 'Test' } }
g_BosphorusPlot, g_NaturalWonderPlacement = {}, {}
GameDefines = { MAX_CIV_PLAYERS = 5 }
MAX_REQUESTED_RESOURCE = 2
CheckMap = function() return true end
PopulateWorld = function() stages[#stages+1] = 'populate' end
ResourceExist = function(name) return GameInfo.Resources[name] ~= nil end
local plot = {
    GetX = function() return 11 end,
    GetY = function() return 22 end,
    SetResourceType = function(_, id, yield) placed[#placed+1] = id .. ':' .. yield end,
}
CheckVicinity = function(radius, kind, resource, y, x)
    assert(radius == 3 and kind == 'RequestedResource' and y == 22 and x == 11)
    return {plot}, false
end
Players = {}
for id = 0, 4 do
    local playerID = id
    Players[id] = {
        IsAlive = function() return playerID ~= 3 end,
        IsMinorCiv = function() return playerID == 2 end,
        GetCivilizationType = function() return playerID end,
        GetMinorCivType = function() return playerID end,
        GetStartingPlot = function() if playerID ~= 4 then return plot end end,
    }
end
local function iterator(items)
    local i = 0
    return function() i = i + 1; return items[i] end
end
local function check(tableState, enabled)
    messages, placed, queries, extensionCalls, stages = {}, {}, {}, 0, {}
    data = { LoadingYnaem = 'true', MapID = 1, ResourceRequested = enabled,
        ResourceDeposit = 1, ResourceGeo = 1 }
    GameInfo = {
        Civilizations = { [0] = {Type='CIV_A'}, [1] = {Type='CIV_B'}, [4] = {Type='NO_START'} },
        MinorCivilizations = { [2] = {Type='MINOR_C'} },
        Resources = { RESOURCE_BASE = {ID=10}, RESOURCE_EXTENSION = {ID=20} },
        Civilizations_TestRequestedResource = function(filter)
            queries[#queries+1] = filter
            return iterator({ {Req1='RESOURCE_BASE', Yield1=2} })
        end,
        -- Execute the real AddDeposit; an empty table marks entry without modeling terrain.
        Resource_TestGisementPosition = function()
            stages[#stages+1] = 'deposit'
            return iterator({})
        end,
    }
    if tableState ~= 'absent' then
        GameInfo.Civilizations_YnAEMPRequestedResources = setmetatable({}, {__call=function(_, filter)
            assert(filter == "MapPrefix ='Test'")
            extensionCalls = extensionCalls + 1
            return iterator(tableState == 'populated' and {{Req1='RESOURCE_EXTENSION', Yield1=3}} or {})
        end})
    end
    AddResourcesForWorldBuilderMap = function() stages[#stages+1] = 'world resources' end
    local ok, err = pcall(InitializeYnaem)
    assert(ok, err)
    assert(data.LoadingYnaem == 'false' and data.MapChecked == 'true')
    assert(table.concat(stages, ',') == 'populate,deposit,world resources,finished')
    local warnings = 0
    for _, message in ipairs(messages) do
        if message:find('requested-resources table absent, skipped', 1, true) then warnings = warnings + 1 end
    end
    assert(warnings == (enabled == 1 and tableState == 'absent' and 1 or 0), 'log once per initialization')
    if enabled == 0 then
        assert(#queries == 0 and #placed == 0 and extensionCalls == 0)
    else
        assert(table.concat(queries, ',') == "Type = 'CIV_A',Type = 'CIV_B',Type = 'MINOR_C'")
        assert(extensionCalls == (tableState == 'absent' and 0 or 3))
        local expected = tableState == 'populated' and '10:2,20:3,10:2,20:3,10:2,20:3' or '10:2,10:2,10:2'
        assert(table.concat(placed, ',') == expected, 'base and existing extension placement must survive')
    end
end
for _, state in ipairs({'absent', 'populated', 'empty'}) do
    check(state, 1)
    check(state, 0)
end
