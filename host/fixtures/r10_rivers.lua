-- R10 river visibility fixture, derived from tiny_observation_resources.lua; historical fixtures unchanged.
-- Pinned gameplay DB 91a08161: Iron ID0 requires Bronze Working; Wheat ID6 requires Agriculture.
-- This is a different world, not an original-client reference or a replacement for tiny_map.
-- Grassland inside a one-plot
-- coast border, no features or rivers, two majors at fixed starting plots. Uses only the tables the
-- DLL registers itself (Map, Players, PlotTypes, TerrainTypes), so no engine-side Lua (include, GameInfo) is needed.
-- Coverage boundary: no map-script randomness or AssignStartingPlots. Resource IDs checked by the stand.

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
    Map.GetPlot(4, 3):SetResourceType(0, 2) -- visible plot, Iron unknown before Bronze Working
    Map.GetPlot(4, 4):SetResourceType(6, 1) -- visible Wheat, Agriculture already known
    Map.GetPlot(14, 7):SetResourceType(0, 2) -- initially unexplored by player0
    Map.GetPlot(4, 3):SetWOfRiver(true, FlowDirectionTypes.FLOWDIRECTION_NORTH)
    Map.GetPlot(4, 4):SetNWOfRiver(true, FlowDirectionTypes.FLOWDIRECTION_NORTHEAST)
    Map.GetPlot(5, 3):SetNEOfRiver(true, FlowDirectionTypes.FLOWDIRECTION_NORTHWEST)
    Map.GetPlot(14, 7):SetWOfRiver(true, FlowDirectionTypes.FLOWDIRECTION_NORTH)
    Map.GetPlot(13, 7):SetWOfRiver(true, FlowDirectionTypes.FLOWDIRECTION_NORTH)
    Map.RecalculateAreas()
    Players[0]:SetStartingPlot(Map.GetPlot(3, 3))
    Players[1]:SetStartingPlot(Map.GetPlot(12, 6))
end

