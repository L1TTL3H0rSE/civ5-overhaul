-- B4 s1_settler: independent map fixture; never modifies the pinned maps.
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
    -- Three distinct sites within two adjacent moves of (2,3).
    Map.GetPlot(2,4):SetWOfRiver(true, FlowDirectionTypes.FLOWDIRECTION_NORTH)
    Map.GetPlot(3,3):SetPlotType(PlotTypes.PLOT_HILLS, false, false)
    Map.GetPlot(3,3):SetResourceType(GameInfoTypes.RESOURCE_GOLD, 1)
    Map.RecalculateAreas()
    assert(Map.GetPlot(2,4):IsRiver(), "B4 river site missing")
    assert(Map.GetPlot(1,3):IsCoastalLand(), "B4 coastal site missing")
    assert(Map.GetPlot(3,3):IsHills(), "B4 hills site missing")
    Players[0]:SetStartingPlot(Map.GetPlot(2, 3))
    Players[1]:SetStartingPlot(Map.GetPlot(12, 6))
end
