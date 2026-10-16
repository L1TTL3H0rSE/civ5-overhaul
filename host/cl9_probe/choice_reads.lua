-- Actual native getters used by the choice contexts. CL9_IDS is copied from the shared DB.
local p=Players[0]
local city=p:GetCapitalCity()
local team=Teams[p:GetTeam()]
local techs=team:GetTeamTechs()
local rows={}
local function pack(...) return {count=select('#',...),values={...}} end
local function read(ns,obj,name,...)
  local result
  if ns=='Game' then result=pack(Game[name](...)) else result=pack(obj[name](obj,...)) end
  assert(result.count>0,ns..'.'..name..' returned no value')
  rows[#rows+1]={name=ns..'.'..name,result=result}
  return unpack(result.values)
end
for _,name in ipairs({'GetCivilizationAdjectiveKey','IsTurnActive','GetGoldTimes100','GetNumFreeTechs','GetCurrentResearch','GetScienceTimes100','GetLengthResearchQueue',
  'GetOverflowResearchTimes100','GetNumFreePolicies','GetNumFreeTenets','GetNextPolicyCost',
  'GetJONSCultureTimes100','GetTotalJONSCulturePerTurnTimes100','GetLateGamePolicyTree',
  'GetPublicOpinionPreferredIdeology','GetPublicOpinionUnhappiness','GetPublicOpinionType',
  'GetPublicOpinionTooltip','GetPublicOpinionUnhappinessTooltip','GetNumPolicies','IsAnarchy',
  'GetFaithTimes100','GetNumFreeGreatPeople','GetNumFaithGreatPeople','HasCreatedPantheon',
  'HasCreatedReligion','GetOwnedReligion','OwnsReligion','IsTraitBonusReligiousBelief','GetBeliefInPantheon'}) do read('Player',p,name) end
for _,name in ipairs({'CanResearch','CanResearchForFree','CanEverResearch','GetQueuePosition',
  'GetResearchCost','GetResearchProgressTimes100'}) do read('Player',p,name,CL9_IDS.tech) end
read('Player',p,'GetResearchTurnsLeft',CL9_IDS.tech,true)
read('Player',p,'CanTrain',CL9_IDS.unit,true,true,true,false)
read('Player',p,'CanAdoptPolicy',CL9_IDS.policy)
for _,name in ipairs({'HasPolicy','IsPolicyBlocked'}) do read('Player',p,name,CL9_IDS.policy) end
for _,name in ipairs({'CanUnlockPolicyBranch','IsPolicyBranchUnlocked','IsPolicyBranchFinished',
  'IsPolicyBranchBlocked','GetNumPoliciesInBranch'}) do read('Player',p,name,CL9_IDS.branch) end
read('Player',p,'GetAvailableTenets',1)
read('Player',p,'GetTenet',CL9_IDS.ideology,1,0)
read('Player',p,'GetScaledEventChoiceValue',CL9_IDS.event_choice)
read('Player',p,'GetDisabledTooltip',CL9_IDS.event_choice)
read('Team',team,'IsHasTech',CL9_IDS.tech)
read('TeamTech',techs,'HasTech',CL9_IDS.tech)
read('TeamTech',techs,'GetResearchProgress',CL9_IDS.tech)
read('TeamTech',techs,'GetResearchCost',CL9_IDS.tech)
read('TeamTech',techs,'GetLastTechAcquired')
read('Player',p,'IsMyDiplomatVisitingThem',1)
for _,name in ipairs({'IsDebugMode','GetGameTurnYear','IsNetworkMultiPlayer'}) do read('Game',nil,name) end
read('Game',nil,'GetNumReligionsStillToFound')
for _,name in ipairs({'GetAvailablePantheonBeliefs','GetAvailableFounderBeliefs','GetAvailableFollowerBeliefs',
  'GetAvailableEnhancerBeliefs','GetAvailableBonusBeliefs','GetAvailableReformationBeliefs'}) do read('Game',nil,name,0) end
read('Game',nil,'ScoreBelief',0,CL9_IDS.belief)
for _,name in ipairs({'GetProduction','GetProductionNameKey','GetProductionUnit','GetProductionBuilding',
  'GetProductionProject','GetProductionProcess','GetProductionNeeded','GetProductionTurnsLeft',
  'GetOrderQueueLength','GetProductionTimes100','GetOverflowProduction','GetFeatureProduction',
  'GetFood','GetFoodTurnsLeft','GrowthThreshold','GetLocalHappiness','GetCityUnhappinessBreakdown','GetUnhappinessAggregated',
  'GetResistanceTurns','GetRazingTurns','GetDamage','GetMaxHitPoints'}) do read('City',city,name) end
for yield=0,6 do read('City',city,'GetYieldRateTooltip',yield) end
rows[#rows+1]={name='CL-C4O-TOURISM',city=city:GetID(),yield=6,
  hundredths=city:GetYieldRateTimes100(6),tooltip=city:GetYieldRateTooltip(6)}
read('City',city,'CanTrain',CL9_IDS.unit)
read('City',city,'CanTrainTooltip',CL9_IDS.unit)
read('City',city,'CanConstruct',CL9_IDS.building)
read('City',city,'CanConstructTooltip',CL9_IDS.building)
read('City',city,'GetScaledEventChoiceValue',CL9_IDS.city_choice)
read('City',city,'GetDisabledTooltip',CL9_IDS.city_choice)
-- CityView population reads; no sale, purchase, citizen or advisor mutation.
for _,name in ipairs({'FoodConsumptionSpecialistTimes100','GetCultureRateModifier','GetEventGPPFromSpecialists',
  'GetFocusType','GetGameTurnFounded','GetJONSCultureStoredTimes100','GetJONSCultureThreshold',
  'GetNumForcedWorkingPlots','GetNumHiddenBuildings','GetRemainingFreeSpecialists','GetResourceDemanded',
  'GetSappedTurns','GetStrengthValue','GetTotalBaseBuildingMaintenance','GetWeLoveTheKingDayCounter',
  'IsCapital','IsForcedAvoidGrowth','IsIgnoreCityForHappiness','IsNoAutoAssignSpecialists',
  'IsNoOccupiedUnhappiness','IsOccupied','IsProductionAutomated','IsProductionProcess','IsBlockaded',
  'GetNumWorldWonders'}) do read('City',city,name) end
for _,name in ipairs({'GetNumForcedSpecialistsInBuilding','GetNumFreeBuilding','GetNumSpecialistsAllowedByBuilding',
  'GetNumSpecialistsInBuilding','GetSellBuildingRefund','IsBuildingHidden','IsBuildingSellable',
  'IsCanAddSpecialistToBuilding','IsHasBuilding'}) do read('City',city,name,CL9_IDS.building) end
for _,name in ipairs({'GetReligionBuildingClassHappiness','GetThemingBonus','GetThemingTooltip',
  'IsThemingBonusPossible'}) do read('City',city,name,CL9_IDS.buildingclass) end
read('City',city,'GetBuildingGreatWork',CL9_IDS.buildingclass,0)
read('City',city,'GetBuildingYieldRateTimes100',CL9_IDS.building,0)
for _,name in ipairs({'GetSpecialistCount','GetSpecialistGreatPersonProgressTimes100','GetSpecialistRate'}) do
  read('City',city,name,CL9_IDS.specialist) end
read('City',city,'GetSpecialistUpgradeThreshold',CL9_IDS.unitclass)
for _,name in ipairs({'GetSpecialistYield','GetSpecialistYieldChange'}) do read('City',city,name,CL9_IDS.specialist,0) end
local plot=city:Plot()
for _,name in ipairs({'CanWork','IsForcedWorkingPlot','IsPlotBlockaded','IsWorkingPlot'}) do read('City',city,name,plot) end
read('City',city,'CanBuyPlotAt',city:GetX(),city:GetY(),false)
read('City',city,'GetBuyPlotCost',city:GetX(),city:GetY())
for _,entry in ipairs({{'GetBuyablePlotList',true},{'GetPlotsBoostedByBuilding',CL9_IDS.building}}) do
  local plots=pack(city[entry[1]](city,entry[2]));local coordinates={}
  for _,p in ipairs(plots.values) do coordinates[#coordinates+1]={p:GetX(),p:GetY()} end
  rows[#rows+1]={name='City.'..entry[1],result={count=plots.count,values=coordinates}}
end
for _,name in ipairs({'GetCapitalUnhappinessMod','GetCultureCityModifier','GetCultureWonderMultiplier',
  'GetTraitPopUnhappinessMod','GetUnhappiness','GetUnhappinessMod','IsCarnaval','IsGPWLTKD',
  'IsHalfSpecialistUnhappiness','MayNotAnnex'}) do read('Player',p,name) end
read('Player',p,'GetExtraBuildingHappinessFromPolicies',CL9_IDS.building)
read('Player',p,'GetPlayerBuildingClassHappiness',CL9_IDS.buildingclass)
for _,name in ipairs({'IsCapitalConnectedToCity','IsCapitalIndustrialConnectedToCity','CanRaze'}) do read('Player',p,name,city) end
local league=Game.GetActiveLeague()
if league then
  for _,name in ipairs({'GetName','GetActiveResolutions','GetInactiveResolutions','GetEnactProposals',
    'GetRepealProposals','GetEnactProposalsOnHold','GetRepealProposalsOnHold','GetHostMember',
    'IsInSession','IsInSpecialSession','GetTurnsUntilSession','GetTurnsUntilVictorySession'}) do read('League',league,name) end
  for _,name in ipairs({'IsMember','CanVote','CanPropose','GetRemainingVotesForMember',
    'GetRemainingProposalsForMember','GetSpentVotesForMember'}) do read('League',league,name,0) end
  read('League',league,'GetMemberDetails',0,0)
end
-- Exercise every raw-yield argument combination covered by the CL9 cache scope.
for yield=0,6 do
  for _,ignoreTrade in ipairs({false,true}) do
    for _,ignoreProcess in ipairs({false,true}) do
      read('City',city,'GetYieldRateTimes100',yield,ignoreTrade,ignoreProcess)
    end
  end
end
read('City',city,'GetUnitProductionTurnsLeft',CL9_IDS.unit,0)
read('City',city,'GetBuildingProductionTurnsLeft',CL9_IDS.building,0)
read('City',city,'GetProjectProductionTurnsLeft',CL9_IDS.project,0)
return rows
