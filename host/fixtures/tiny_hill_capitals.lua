-- P2.5 separate fixture: same 16x10 layout as tiny_map, with both starting plots made hills.
-- This is a different world, not an original-client reference or a replacement for tiny_map.
-- Grassland inside a one-plot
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
    Map.GetPlot(3, 3):SetPlotType(PlotTypes.PLOT_HILLS, false, false)
    Map.GetPlot(12, 6):SetPlotType(PlotTypes.PLOT_HILLS, false, false)
    Map.RecalculateAreas()
    Players[0]:SetStartingPlot(Map.GetPlot(3, 3))
    Players[1]:SetStartingPlot(Map.GetPlot(12, 6))
end

