-- Bounded x86 name test: tiny_map geometry, three named Venetian merchants on turn one.
function GetMapInitData(worldSize)
    return { Width = 16, Height = 10, WrapX = false, WrapY = false }
end

function GenerateMap()
    local w, h = Map.GetGridSize()
    for y = 0, h - 1 do
        for x = 0, w - 1 do
            local plot = Map.GetPlot(x, y)
            local border = x == 0 or y == 0 or x == w - 1 or y == h - 1
            plot:SetPlotType(border and PlotTypes.PLOT_OCEAN or PlotTypes.PLOT_LAND, false, false)
            plot:SetTerrainType(border and TerrainTypes.TERRAIN_COAST or TerrainTypes.TERRAIN_GRASS, false, false)
        end
    end
    Map.RecalculateAreas()
    Players[0]:SetStartingPlot(Map.GetPlot(3, 3))
    Players[1]:SetStartingPlot(Map.GetPlot(12, 6))
end

local prepared = false
GameEvents.PlayerDoTurn.Add(function(player)
    if prepared or player ~= 0 or Game.GetGameTurn() ~= 1 then return end
    prepared = true
    for i = 1, 3 do
        local unit = assert(Players[0]:InitUnit(GameInfoTypes.UNIT_VENETIAN_MERCHANT, 3+i, 3))
        -- The unfixed DLL can lose the whole name; record it and let the V3 runner reject it.
        for lookup = 1, 3 do
            assert(unit:GetName() ~= "", "name localization returned empty")
        end
        print("V3_NAMED_UNIT " .. unit:GetID() .. " key=" .. unit:GetNameNoDesc())
    end
end)
