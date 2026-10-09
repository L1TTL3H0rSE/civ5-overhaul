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

-- Initialize injury before the first observation; later damage requires real combat evidence.
local prepared = false
GameEvents.UnitSetXY.Add(function(player, unitID)
    if prepared or player ~= 0 then return end
    local scout = Players[0]:GetUnitByID(unitID)
    if not scout or scout:GetUnitType() ~= GameInfoTypes.UNIT_SHOSHONE_PATHFINDER then return end
    prepared = true
    scout:SetXY(5,3)
    scout:SetDamage(40)
    assert(not scout:IsPromotionReady(), "B4 unexpected promotion")
end)

-- Introduce the opponent after the preparation turn so it has not attacked yet.
local spawned = false
GameEvents.PlayerDoTurn.Add(function(player)
    if spawned or player ~= 0 or Game.GetGameTurn() ~= 1 then return end
    spawned = true
    local barbarian = Players[63]:InitUnit(GameInfoTypes.UNIT_BARBARIAN_WARRIOR,6,3)
    assert(barbarian, "B4 barbarian creation failed")
    barbarian:SetDamage(80)
end)
