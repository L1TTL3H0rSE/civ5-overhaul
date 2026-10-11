-- Explicit laboratory copy of the owner's T139. No result here is an organic occurrence.
local case = assert(os.getenv('CIV5_R12_LAB_CASE'))
local p, team = Players[0], Teams[Players[0]:GetTeam()]
local warrior, worker = assert(p:GetUnitByID(1002)), assert(p:GetUnitByID(1628))
assert(Game.GetGameTurn()==139 and warrior:GetUnitType()==GameInfoTypes.UNIT_WARRIOR)
for unit in p:Units() do unit:SetMoves(unit:MaxMoves()); unit:SetActivityType(ActivityTypes.ACTIVITY_AWAKE) end
if case=='heal' then
    warrior:SetDamage(40)
elseif case=='upgrade' then
    team:SetHasTech(GameInfoTypes.TECH_BRONZE_WORKING,true,0,false,false)
    team:SetHasTech(GameInfoTypes.TECH_IRON_WORKING,true,0,false,false)
    p:ChangeGold(10000)
    p:ChangeNumResourceTotal(GameInfoTypes.RESOURCE_IRON,10)
    warrior:SetXY(65,33)
elseif case=='found' then
    local unit=assert(p:GetUnitByID(3531))
    local found=false
    for i=0,Map.GetNumPlots()-1 do
        local plot=Map.GetPlotByIndex(i)
        if plot:IsVisible(p:GetTeam(),false) and plot:GetNumUnits()==0 and unit:CanFound(plot,0) then
            unit:SetXY(plot:GetX(),plot:GetY()); found=true; break
        end
    end
    assert(found,'no visible native CanFound lab site')
elseif string.sub(case,1,6)=='build_' then
    local symbol=case=='build_remove' and 'BUILD_REMOVE_ROUTE' or string.upper(case)
    assert(GameInfoTypes[symbol],'unknown native build')
    local techs={BUILD_ROAD='THE_WHEEL',BUILD_RAILROAD='RAILROAD',BUILD_FARM='AGRICULTURE',BUILD_MINE='MINING',
        BUILD_TRADING_POST='CURRENCY',BUILD_LUMBERMILL='METAL_CASTING',BUILD_PASTURE='ANIMAL_HUSBANDRY',BUILD_CAMP='TRAPPING',
        BUILD_PLANTATION='CALENDAR',BUILD_QUARRY='MASONRY',BUILD_WELL='DYNAMITE',BUILD_FORT='ENGINEERING',
        BUILD_REMOVE_JUNGLE='TRAPPING',BUILD_REMOVE_MARSH='MASONRY',BUILD_REMOVE_FOREST='MINING',BUILD_VILLA='ENGINEERING'}
    if techs[symbol] then team:SetHasTech(GameInfoTypes['TECH_'..techs[symbol]],true,0,false,false) end
    if case=='build_villa' then
        local placed=false
        for i=0,Map.GetNumPlots()-1 do
            local candidate=Map.GetPlotByIndex(i)
            if candidate:IsVisible(p:GetTeam(),false) and not candidate:IsWater() and not candidate:IsMountain()
                and not candidate:IsCity() and candidate:GetNumUnits()==0 then
                local adjacentCity=false
                for d=0,5 do
                    local next=Map.PlotDirection(candidate:GetX(),candidate:GetY(),d)
                    if next and next:IsCity() then adjacentCity=true end
                end
                if not adjacentCity then worker:SetXY(candidate:GetX(),candidate:GetY()); placed=true; break end
            end
        end
        assert(placed,'no visible non-city-adjacent villa laboratory site')
    end
    local plot=worker:GetPlot()
    plot:SetOwner(0,p:GetCapitalCity():GetID())
    plot:SetPlotType(PlotTypes.PLOT_LAND,false,false)
    plot:SetTerrainType(GameInfoTypes.TERRAIN_GRASS,false,false)
    plot:SetFeatureType(-1,-1)
    plot:SetResourceType(-1,0)
    plot:SetImprovementType(case=='build_repair' and GameInfoTypes.IMPROVEMENT_FARM or -1)
    plot:SetRouteType(case=='build_remove' and GameInfoTypes.ROUTE_ROAD or -1)
    if case=='build_repair' then plot:SetImprovementPillaged(true) end
    if case=='build_mine' then plot:SetPlotType(PlotTypes.PLOT_HILLS,false,false) end
    local features={build_lumbermill='FEATURE_FOREST',build_remove_forest='FEATURE_FOREST',
        build_remove_jungle='FEATURE_JUNGLE',build_remove_marsh='FEATURE_MARSH',build_scrub_fallout='FEATURE_FALLOUT'}
    if features[case] then plot:SetFeatureType(GameInfoTypes[features[case]],-1) end
    local resources={build_pasture='RESOURCE_SHEEP',build_camp='RESOURCE_DEER',build_plantation='RESOURCE_COTTON',
        build_quarry='RESOURCE_STONE',build_well='RESOURCE_OIL'}
    if resources[case] then
        if case=='build_quarry' then team:SetHasTech(GameInfoTypes.TECH_THE_WHEEL,true,0,false,false) end
        plot:SetResourceType(assert(GameInfoTypes[resources[case]]),2)
    end
elseif case=='pillage' then
    local plot=worker:GetPlot()
    worker:SetXY(65,33)
    plot:SetOwner(-1,-1)
    plot:SetRouteType(-1)
    plot:SetImprovementType(GameInfoTypes.IMPROVEMENT_FARM)
    plot:SetPlayerThatBuiltImprovement(-1)
    plot:SetImprovementPillaged(false)
    warrior:SetXY(plot:GetX(),plot:GetY())
elseif case=='embark' or case=='disembark' then
    warrior:SetHasPromotion(GameInfoTypes.PROMOTION_EMBARKATION,true)
    local placed=false
    for i=0,Map.GetNumPlots()-1 do
        local plot=Map.GetPlotByIndex(i)
        if plot:IsVisible(p:GetTeam(),false) and plot:GetNumUnits()==0 and plot:IsWater()==(case=='disembark') then
            for direction=0,5 do
                local next=Map.PlotDirection(plot:GetX(),plot:GetY(),direction)
                if next and next:IsVisible(p:GetTeam(),false) and next:GetNumUnits()==0 and next:IsWater()~=(case=='disembark') then
                    warrior:SetXY(plot:GetX(),plot:GetY())
                    warrior:SetEmbarked(case=='disembark')
                    warrior:SetMoves(warrior:MaxMoves())
                    local legal=case=='embark' and warrior:CanEmbarkOnto(plot,next,false) or case=='disembark' and warrior:CanDisembarkOnto(next,false)
                    if legal then placed=true; break end
                end
            end
        end
        if placed then break end
    end
    assert(placed,'no native coastal transition in lab copy')
elseif case=='ranged_attack' or case=='city_ranged_attack' then
    local target=Map.GetPlot(66,33)
    assert(target:GetNumUnits()==0)
    Players[63]:InitUnit(GameInfoTypes.UNIT_BARBARIAN_WARRIOR,66,33)
    if case=='ranged_attack' then p:InitUnit(GameInfoTypes.UNIT_ARCHER,65,33) end
elseif case=='attack_city' or case=='ranged_attack_city' then
    local enemy=Players[1]
    Teams[enemy:GetTeam()]:DeclareWar(p:GetTeam(),false,1)
    local city=assert(enemy:GetCapitalCity())
    local placed=false
    for direction=0,5 do
        local plot=Map.PlotDirection(city:GetX(),city:GetY(),direction)
        if plot and not plot:IsWater() and not plot:IsMountain() and plot:GetNumUnits()==0 then
            local unit=p:InitUnit(GameInfoTypes[case=='attack_city' and 'UNIT_SWORDSMAN' or 'UNIT_ARCHER'],plot:GetX(),plot:GetY())
            assert(unit); placed=true; break
        end
    end
    assert(placed,'no free enemy city approach')
end
