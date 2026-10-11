-- Loaded-copy control: identical visible corridor, with/without an unrevealed enemy city.
local case=assert(os.getenv('CIV5_R12_LAB_CASE'))
assert(case=='baseline' or case=='city')
local p=Players[0]
local unit=assert(p:GetUnitByID(1002))
local center
local _,height=Map.GetGridSize()
for i=0,Map.GetNumPlots()-1 do
    local plot=Map.GetPlotByIndex(i)
    if plot:GetY()>8 and plot:GetY()<height-8 and not plot:IsWater() and not plot:IsMountain() and not plot:IsRevealed(p:GetTeam(),false) then
        local clean=true
        for dx=-6,6 do for dy=-6,6 do
            local q=Map.PlotXYWithRangeCheck(plot:GetX(),plot:GetY(),dx,dy,6)
            if q and (q:IsCity() or q:GetNumUnits()>0) then clean=false end
        end end
        if clean then center=plot; break end
    end
end
assert(center,'no isolated city control site')
local start=assert(Map.PlotDirection(center:GetX(),center:GetY(),0))
local target=assert(Map.PlotDirection(center:GetX(),center:GetY(),1))
for i=0,Map.GetNumPlots()-1 do
    local q=Map.GetPlotByIndex(i)
    if Map.PlotDistance(center:GetX(),center:GetY(),q:GetX(),q:GetY())<=3 then
        q:SetPlotType(PlotTypes.PLOT_LAND,false,false)
        q:SetTerrainType(GameInfoTypes.TERRAIN_GRASS,false,false)
        q:SetFeatureType(-1,-1)
        q:SetRouteType(-1)
        q:SetImprovementType(-1)
        q:SetResourceType(-1,0)
        q:SetOwner(-1)
        if (q:GetX()~=center:GetX() or q:GetY()~=center:GetY()) then q:ChangeVisibilityCount(p:GetTeam(),1,-1,false,false) end
    end
end
Teams[Players[16]:GetTeam()]:DeclareWar(p:GetTeam(),false,1)
if case=='city' then assert(Players[16]:InitCity(center:GetX(),center:GetY())) end
for i=0,Map.GetNumPlots()-1 do
    local q=Map.GetPlotByIndex(i)
    if (q:GetX()~=center:GetX() or q:GetY()~=center:GetY()) and Map.PlotDistance(center:GetX(),center:GetY(),q:GetX(),q:GetY())<=3 then q:SetOwner(-1) end
end
unit:SetXY(start:GetX(),start:GetY())
unit:SetActivityType(ActivityTypes.ACTIVITY_AWAKE)
unit:SetMoves(unit:MaxMoves())
assert(not Game.IsCustomModOption('CORE_DELAYED_VISIBILITY'),'requires declared laboratory database option')
center:ChangeVisibilityCount(p:GetTeam(),-center:GetVisibilityCount(p:GetTeam()),-1,false,false)
center:SetRevealed(p:GetTeam(),false,0,-1)
assert(not center:IsVisible(p:GetTeam(),false) and not center:IsRevealed(p:GetTeam(),false))
assert(start:IsVisible(p:GetTeam(),false) and target:IsVisible(p:GetTeam(),false))
local f=assert(io.open('r12-fog-city-control.json','wb'))
f:write(string.format('{"city":%s,"hidden":true,"unit":%d,"center":[%d,%d],"start":[%d,%d],"target":[%d,%d]}\n',
    tostring(center:IsCity()),unit:GetID(),center:GetX(),center:GetY(),start:GetX(),start:GetY(),target:GetX(),target:GetY()))
assert(f:close())
