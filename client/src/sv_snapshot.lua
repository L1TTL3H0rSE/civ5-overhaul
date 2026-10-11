-- Read-only active-team projection. No world event, private snapshot or mutating binding is consumed.
local active = Game.GetActivePlayer()
local player = assert(Players[active])
local team = player:GetTeam()
assert(team >= 0 and Teams[team] and team == Game.GetActiveTeam())
assert(player:IsHuman() and not player:IsObserver() and not Game.IsDebugMode(), 'normal active human required')
local width, height = Map.GetGridSize()
local result = {active_player=active, team=team, turn=Game.GetGameTurn(),
    width=width, height=height, wrap_x=Map.IsWrapX(), wrap_y=Map.IsWrapY(), plot_batches={},
    counts={unexplored=0, revealed=0, visible=0, resources=0, improvements=0, routes=0, cities=0, units=0, river_edges=0}}
local capital = player:GetCapitalCity()
local owners = {}
local selected = UI.GetHeadSelectedUnit()
result.selection = selected and {owner=selected:GetOwner(), id=selected:GetID()} or nil
result.owner_colors = {}
result.type_ids={}
for name,id in pairs(GameInfoTypes) do
    if name:match('^RESOURCE_') or name:match('^TERRAIN_') or name:match('^FEATURE_') or name:match('^IMPROVEMENT_') or name:match('^UNIT_') then
        result.type_ids[name]=id
    end
end
result.checkpoint = {turn=result.turn, year=Game.GetGameTurnYear(), active_player=active, team=team,
    human=player:IsHuman(), turn_active=player:IsTurnActive()}
if capital then result.capital={x=capital:GetX(),y=capital:GetY(),id=capital:GetID()} end
for index=0,width*height-1 do
    local plot = assert(Map.GetPlotByIndex(index))
    local p = {index=index,x=plot:GetX(),y=plot:GetY(),revealed=plot:IsRevealed(team,false),visible=plot:IsVisible(team,false)}
    p.fog = not p.revealed and 1 or (p.visible and 0 or 2)
    if p.revealed then
        result.counts.revealed=result.counts.revealed+1
        p.owner=plot:GetRevealedOwner(team,false)
        if p.owner>=0 then owners[p.owner]=true end
        p.improvement=plot:GetRevealedImprovementType(team,false)
        p.route=plot:GetRevealedRouteType(team,false)
        if p.improvement>=0 then result.counts.improvements=result.counts.improvements+1 end
        if p.route>=0 then result.counts.routes=result.counts.routes+1 end
        if p.visible then
            result.counts.visible=result.counts.visible+1
            p.plot_type=plot:GetPlotType()
            p.terrain=plot:GetTerrainType()
            p.feature=plot:GetFeatureType()
            p.resource=plot:GetResourceType(team)
            if p.resource>=0 then result.counts.resources=result.counts.resources+1 end
            p.river={ne=plot:IsNEOfRiver(),w=plot:IsWOfRiver(),nw=plot:IsNWOfRiver(),
                e_flow=plot:GetRiverEFlowDirection(),se_flow=plot:GetRiverSEFlowDirection(),sw_flow=plot:GetRiverSWFlowDirection()}
            for _,edge in ipairs({'ne','w','nw'}) do
                if p.river[edge] then result.counts.river_edges=result.counts.river_edges+1 end
            end
            p.units={}
            for n=0,plot:GetNumUnits()-1 do
                local u=plot:GetUnit(n)
                if u and not u:IsDelayedDeath() and not u:IsInvisible(team,false,1) then
                    p.units[#p.units+1]={owner=u:GetOwner(),id=u:GetID(),type=u:GetUnitType(),x=u:GetX(),y=u:GetY(),
                        combat=u:IsCombatUnit(),trade=u:IsTrade(),embarked=u:IsEmbarked(),garrisoned=u:IsGarrisoned(),
                        air=u:GetDomainType()==DomainTypes.DOMAIN_AIR,busy=u:IsBusy(),
                        awake=u:GetActivityType()==ActivityTypes.ACTIVITY_AWAKE,
                        hp=u:GetCurrHitPoints(),max_hp=u:GetMaxHitPoints(),
                        selected=selected and selected:GetOwner()==u:GetOwner() and selected:GetID()==u:GetID() or false}
                    owners[u:GetOwner()]=true
                    result.counts.units=result.counts.units+1
                end
            end
            local city=plot:GetPlotCity()
            if city then
                p.city={owner=city:GetOwner(),id=city:GetID(),name=city:GetName(),population=city:GetPopulation()}
                owners[city:GetOwner()]=true
                result.counts.cities=result.counts.cities+1
            end
        end
    else result.counts.unexplored=result.counts.unexplored+1 end
    local batch=math.floor(index/1024)+1
    if not result.plot_batches[batch] then result.plot_batches[batch]={} end
    local plots=result.plot_batches[batch]
    plots[#plots+1]=p
end
for id=0,127 do
    if owners[id] then
        local owner=assert(Players[id])
        result.owner_colors[#result.owner_colors+1]={player=id,player_color=owner:GetPlayerColor(),minor=owner:IsMinorCiv()}
    end
end
return result
