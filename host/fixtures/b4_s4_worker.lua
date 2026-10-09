-- B4 s4_worker: independent map fixture; never modifies the pinned maps.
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
    Map.GetPlot(4,3):SetPlotType(PlotTypes.PLOT_HILLS, false, false)
    Map.GetPlot(3,4):SetResourceType(GameInfoTypes.RESOURCE_COW, 1)
    Map.RecalculateAreas()
    Players[0]:SetStartingPlot(Map.GetPlot(3, 3))
    Players[1]:SetStartingPlot(Map.GetPlot(12, 6))
end

-- Apply once at the first normal player turn after the scripted capital founding.
local prepared = false
GameEvents.PlayerDoTurn.Add(function(player)
    if prepared or player ~= 0 or Game.GetGameTurn() ~= 1 then return end
    prepared = true
    assert(Players[0]:InitUnit(GameInfoTypes.UNIT_WORKER,3,3), "B4 worker creation failed")
    for _, tech in ipairs({"TECH_MINING", "TECH_ANIMAL_HUSBANDRY"}) do
        Teams[0]:SetHasTech(GameInfoTypes[tech], true, 0, false, false)
    end
end)
