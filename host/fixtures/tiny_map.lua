-- Fixture map script for the headless host (CONTRACT.md, --mode new): 16x10, flat grassland inside a one-plot
-- coast border, no features, rivers or resources, two majors at fixed starting plots. Uses only the tables the
-- DLL registers itself (Map, Players, PlotTypes, TerrainTypes), so no engine-side Lua (include, GameInfo) is needed.
-- Coverage boundary: no map-script randomness, no AssignStartingPlots, no resources.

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
