-- B4 s5_production: independent map fixture; never modifies the pinned maps.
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
    local city = assert(Players[0]:GetCapitalCity(), "B4 capital missing")
    city:ClearOrderQueue()
    city:SetPopulation(4, true)
    city:SetNumRealBuilding(GameInfoTypes.BUILDING_MONUMENT, 1)
    Teams[0]:SetHasTech(GameInfoTypes.TECH_POTTERY, true, 0, false, false)
end)
