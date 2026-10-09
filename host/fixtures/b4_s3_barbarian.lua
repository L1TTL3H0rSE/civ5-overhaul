-- B4 s3_barbarian: independent map fixture; never modifies the pinned maps.
function GetMapInitData(worldSize)
    return { Width = 16, Height = 10, WrapX = false, WrapY = false }
end

function GenerateMap()
    local w, h = Map.GetGridSize()
    for y = 0, h - 1 do
        for x = 0, w - 1 do
            local plot = Map.GetPlot(x, y)
            if x == 0 or y == 0 or x == w - 1 or y == h - 1 then
                plot:SetPlotType(PlotTypes.PLOT_OCEAN, false, false)
                plot:SetTerrainType(TerrainTypes.TERRAIN_COAST, false, false)
            else
                plot:SetPlotType(PlotTypes.PLOT_LAND, false, false)
                plot:SetTerrainType(TerrainTypes.TERRAIN_GRASS, false, false)
            end
        end
    end
    Map.RecalculateAreas()
    Players[0]:SetStartingPlot(Map.GetPlot(3, 3))
    Players[1]:SetStartingPlot(Map.GetPlot(12, 6))
end

-- Apply once at the first normal player turn after the scripted capital founding.
local prepared = false
GameEvents.PlayerDoTurn.Add(function(player)
    if prepared or player ~= 0 or Game.GetGameTurn() ~= 1 then return end
    prepared = true
    local scout
    for unit in Players[0]:Units() do
        if unit:GetUnitType() == GameInfoTypes.UNIT_SHOSHONE_PATHFINDER then scout = unit end
    end
    assert(scout, "B4 pathfinder missing")
    scout:SetXY(5,3)
    scout:SetDamage(40)
    assert(not scout:IsPromotionReady(), "B4 unexpected promotion")
    local barbarian = Players[63]:InitUnit(GameInfoTypes.UNIT_BARBARIAN_WARRIOR,6,3)
    assert(barbarian, "B4 barbarian creation failed")
    barbarian:SetDamage(80)
end)
