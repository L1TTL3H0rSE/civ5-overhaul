-- Paired loaded-copy controls for the information returned by native move previews.
local case=assert(os.getenv('CIV5_R12_LAB_CASE'))
local p=Players[0]
local unit=assert(p:GetUnitByID(1002))
unit:SetActivityType(ActivityTypes.ACTIVITY_AWAKE)
unit:SetMoves(unit:MaxMoves())
local target
local hidden
for _,path in ipairs(unit:GetPlayerMovePaths()) do
    local last=path.plots[#path.plots]
    local plot=Map.GetPlot(last[1],last[2])
    if plot and plot:IsVisible(p:GetTeam(),false) and plot:GetNumUnits()==0 and not plot:IsWater()
        and not plot:IsInvisibleVisible(p:GetTeam(),GameInfoTypes.INVISIBLE_SUBMARINE)
        and unit:CanMoveOrAttackInto(plot,0,1) then target=plot; break end
end
assert(target,'no visible neutral-stacking control plot')
if case=='hidden' then
    assert(not Teams[p:GetTeam()]:IsAtWar(Players[16]:GetTeam()))
    hidden=assert(Players[16]:InitUnit(GameInfoTypes.UNIT_WARRIOR,target:GetX(),target:GetY()))
    hidden:SetHasPromotion(GameInfoTypes.PROMOTION_INVISIBLE_SUBMARINE,true)
    assert(hidden:IsInvisible(p:GetTeam(),false),'control unit is visible')
elseif case=='unrevealed' then
    local changed=false
    for i=0,Map.GetNumPlots()-1 do
        local plot=Map.GetPlotByIndex(i)
        if not plot:IsRevealed(p:GetTeam(),false) and not plot:IsWater() and not plot:IsCity()
            and Map.PlotDistance(unit:GetX(),unit:GetY(),plot:GetX(),plot:GetY())>10 then
            plot:SetTerrainType(plot:GetTerrainType()==GameInfoTypes.TERRAIN_DESERT and GameInfoTypes.TERRAIN_GRASS or GameInfoTypes.TERRAIN_DESERT,false,false)
            changed=true; break
        end
    end
    assert(changed,'no unrevealed terrain control plot')
else assert(case=='baseline') end
local control=assert(io.open('r12-fog-control.json','wb'))
control:write(string.format('{"x":%d,"y":%d,"ordinary_destination_allowed":%s,"hidden_invisible":%s}\n',
    target:GetX(),target:GetY(),tostring(unit:CanMoveOrAttackInto(target,0,1)),tostring(hidden~=nil and hidden:IsInvisible(p:GetTeam(),false))))
assert(control:close())
