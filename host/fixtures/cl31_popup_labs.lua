-- CL31 (item 1): explicit laboratory copy of the owner's T139 for the blocking popups not met on the long game (LG1 map).
-- No result here is an organic occurrence; the input save is unchanged (loaded copy only).
local case = assert(os.getenv('CIV5_R12_LAB_CASE'))
local p, team = Players[0], Teams[Players[0]:GetTeam()]
assert(Game.GetGameTurn()==139)
local capital = assert(p:GetCapitalCity())

local function freeOwnPlot()
    for i=0,Map.GetNumPlots()-1 do
        local plot=Map.GetPlotByIndex(i)
        if plot:GetOwner()==0 and not plot:IsWater() and not plot:IsMountain() and not plot:IsCity() and plot:GetNumUnits()==0
            and plot:GetImprovementType()==-1 and plot:GetResourceType(-1)==-1 and plot:GetFeatureType()==-1 then return plot end
    end
end

if case=='capture' then
    -- Row 71 by combat: the R12 attack_city setup (Players[1] at war, a melee unit beside its capital), the capital at 1 HP
    -- and its garrison removed, so one attack_city captures it (CvPlayer::acquireCity -> CHOOSE_CITY_FATE for the human).
    local enemy=Players[1]
    Teams[enemy:GetTeam()]:DeclareWar(p:GetTeam(),false,1)
    local city=assert(enemy:GetCapitalCity())
    local plot=city:Plot()
    for i=plot:GetNumUnits()-1,0,-1 do local u=plot:GetUnit(i); if u then u:Kill(false,-1) end end
    city:SetDamage(city:GetMaxHitPoints()-1)
    local placed=false
    for direction=0,5 do
        local near=Map.PlotDirection(city:GetX(),city:GetY(),direction)
        if near and not near:IsWater() and not near:IsMountain() and near:GetNumUnits()==0 then
            local unit=assert(p:InitUnit(GameInfoTypes.UNIT_SWORDSMAN,near:GetX(),near:GetY()))
            unit:SetMoves(unit:MaxMoves()); placed=true; break
        end
    end
    assert(placed,'no free enemy city approach')
elseif case=='archaeology' then
    -- Row 72: TECH_ARCHAEOLOGY, an artifact record + RESOURCE_ARTIFACTS on a free own plot, an archaeologist on it, the dig's
    -- progress one short of completion (the dig itself is the probe's build command; it completes in the next turn).
    team:SetHasTech(GameInfoTypes.TECH_ARCHAEOLOGY,true,0,false,false)
    local plot=assert(freeOwnPlot(),'no free own plot')
    plot:SetResourceType(GameInfoTypes.RESOURCE_ARTIFACTS,1)
    plot:SetArchaeologicalRecord(GameInfoTypes.ARTIFACT_ANCIENT_RUIN,GameInfoTypes.ERA_ANCIENT,1,-1)
    local unit=assert(p:InitUnit(GameInfoTypes.UNIT_ARCHAEOLOGIST,plot:GetX(),plot:GetY()))
    unit:SetMoves(unit:MaxMoves())
    local dig=GameInfoTypes.BUILD_ARCHAEOLOGY_DIG
    plot:ChangeBuildProgress(dig,math.max(plot:GetBuildTime(dig,0)-1,0),0)
    print('CL31 lab archaeology plot',plot:GetX(),plot:GetY(),'unit',unit:GetID(),'progress',plot:GetBuildProgress(dig),'time',plot:GetBuildTime(dig,0))
elseif case=='player_event' then
    -- Row 74: a VP player event with at least two valid choices (CvPlayer::DoStartEvent -> NOTIFICATION_EVENT_CHOICE).
    local chosen
    for event in GameInfo.Events() do
        local valid=0
        for choice in GameInfo.EventChoices() do if p:IsEventChoiceValid(choice.ID,event.ID) then valid=valid+1 end end
        if valid>=2 then chosen=event; break end
    end
    assert(chosen,'no player event with two valid choices')
    print('CL31 lab player event',chosen.Type)
    p:DoStartEvent(chosen.ID)
elseif case=='espionage_event' then
    -- Row 74 (espionage): after the CL7 espionage lab (a spy, every major met), the spy-mission notification VP's popup
    -- handles (CvNotifications -1608954742 -> BUTTONPOPUP_MODDER_12: data = the EspionageSetup city event, extra = the spy)
    -- on the first other major's capital. VP adds it from no C++ site; this lab raises it through Player:AddNotification.
    local setup
    for row in GameInfo.CityEvents{EspionageSetup=1} do setup=row end
    assert(setup,'no EspionageSetup city event')
    local target
    for other=1,62 do local x=Players[other] if x and x:IsAlive() and x:IsMajorCiv() and x:GetCapitalCity() then target=x:GetCapitalCity(); break end end
    assert(target and p:GetNumSpies()>0,'no target city or spy')
    print('CL31 lab espionage event',setup.Type,'city',target:GetName(),'spies',p:GetNumSpies())
    p:AddNotification(-1608954742,'CL31 MARKED loaded-copy espionage event','CL31 MARKED loaded-copy espionage event',target:GetX(),target:GetY(),setup.ID,0)
else
    error('unknown CL31 lab case '..case)
end
