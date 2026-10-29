// Explicit suspended-diplomacy surface. Never infer permission from a Get/Is prefix.
namespace {
bool cl9ReadAllowed(const std::string&,const char*);
bool cl9NativeAnswerName(const std::string&,const char*);
int cl9NativeAnswer(lua_State*,const std::string&,const char*);
// CL29 (lua_bridge_cl29.cpp): the blocking long-game windows' reads and answers.
bool cl29ChoiceRead(lua_State*,const char*,const char*);
bool cl29LeaderRead(lua_State*,const char*,const char*);
bool cl29NativeAnswerName(const std::string&,const char*);
int cl29NativeAnswer(lua_State*,const std::string&,const char*);
void cl29InstallNetwork(lua_State*);
void cl29AfterResponse(bool,std::string&,bool);
extern int cl29ChooseProductionCity;
void cl29ChoiceOperations(std::string&);
bool cl29UiName(const char*);
extern const char* cl29LeaderReadNames;
struct Cl8ReadList { const char* type; const char* names; };
const Cl8ReadList cl8Reads[] = {
    {"Game", " IsNetworkMultiPlayer GetActivePlayer GetActiveTeam GetGameTurn GetGameState GetGameSpeedType GetDealDuration GetPeaceDuration GetNumActiveLeagues GetActiveLeague GetSpyThreshold GetVassalageEnabledEra IsGameMultiPlayer IsHotSeat IsInternetGame IsOption IsUnitedNationsActive IsVictoryValid GetMinimumVassalTurns GetMinimumVoluntaryVassalTurns GetResearchAgreementCost GetRenewDeal GetRenewDealGoldPerTurn GetRenewDealResourceCount IsExeWantForceResyncAvailable "},
    {"Player", " IsTurnActive GetDominantPolicyBranchForTitle GetID GetTeam GetName GetNameKey GetNickName GetCivilizationType GetCivilizationShortDescription GetCivilizationShortDescriptionKey GetCivilizationDescription GetCivilizationAdjective GetLeaderType GetPlayerColor GetCurrentEra GetApproachTowardsUsGuess GetMilitaryStrengthComparedToUs GetEconomicStrengthComparedToUs GetNumTurnsLockedIntoWar GetTreatyWillingToOffer GetWarDamageValue GetWarDuration GetWarScore GetWarWearinessPercent GetHighestWarWearinessPercent GetNumUnassignedSpies GetSpyPoints GetGold GetGoldPerTurn CalculateGoldRate GetNumResourceAvailable GetResourceExport GetResourceImport GetAlly IsAlive IsEverAlive IsHuman IsMajorCiv IsMinorCiv IsBarbarian IsDenouncingPlayer IsDenouncedPlayer IsDoF IsWantsPeaceWithPlayer IsAITeammateOfHuman WasResurrectedThisTurnBy CalculateDefensivePactLimit GetCachedValueOfPeaceWithHuman GetDealMyValue GetWLTKDResourceTT GetDiplomacyOpinionTable GetDiplomacyOpinion GetApproachTowardsUsGuess CanCommitVote GetCommitVoteDetails IsCurrentDealOfferChanged IsTradeSanctioned IsResearch IsShowImports Cities GetCityByID GetNumCities GetNumUnits GetScore "},
    {"Team", " GetID GetName GetMaster IsAtWar IsHasMet IsForcePeace IsWarBlockedByPeaceTreaty IsVassal IsVassalOfSomeone IsVassalLockedIntoWar CanChangeWarPeace CanDeclareWar CanSetVassalTax HasEmbassyAtTeam IsResearch IsTechTrading IsDefensivePactTradingAllowed IsAllowsOpenBordersToTeam "},
    {"Deal", " GetFromPlayer GetToPlayer GetOtherPlayer GetStartTurn GetDuration GetEndTurn GetNumItems ResetIterator GetNextItem GetGoldAvailable GetReasonsItemUntradeable GetSurrenderingPlayer IsPossibleToTradeItem BlockTemporaryForPermanentTrade "},
    {"City", " GetID GetName GetX GetY GetPopulation "},
    {"League", " GetID IsInSession GetTurnsUntilSession GetTurnsUntilVictorySession GetCoreVotesForMember GetPotentialVotesForMember GetEnactProposals GetRepealProposals GetResolutionName GetChoicesForDecision GetTextForChoice "}
};
bool cl8ReadAllowed(const std::string& type, const char* name) {
    for (unsigned i=0; i<sizeof cl8Reads/sizeof *cl8Reads; ++i)
        if (type == cl8Reads[i].type && strstr(cl8Reads[i].names, (" "+std::string(name)+" ").c_str())) return true;
    return false;
}
bool cl10CacheRead(const std::string& type,const char* name) {
    return (type=="Player" && (!strcmp(name,"GetTotalValueToMe") || !strcmp(name,"GetTotalValueToMeNormal")
        || !strcmp(name,"IsTradeItemValuedImpossible") || !strcmp(name,"GetUnhappinessForecast")
        || !strcmp(name,"CanMajorBullyGold") || !strcmp(name,"GetMajorBullyValue")
        || !strcmp(name,"CanMajorStartProtection") || !strcmp(name,"CountAggressiveMilitaryScore")
        || !strcmp(name,"GetFriendshipChangePerTurnTimes100")))
        || (type=="Deal" && !strcmp(name,"GetRenewDealMessage"))
        || (type=="Game" && !strcmp(name,"SetAdvisorRecommenderCity"));
}
bool cl20LeaderNotTrade(int state) {
    static const int trades[]={DIPLO_UI_STATE_TRADE,DIPLO_UI_STATE_TRADE_AI_MAKES_DEMAND,DIPLO_UI_STATE_TRADE_AI_MAKES_REQUEST,
        DIPLO_UI_STATE_TRADE_HUMAN_OFFERS_CONCESSIONS,DIPLO_UI_STATE_TRADE_AI_MAKES_OFFER,DIPLO_UI_STATE_TRADE_AI_ACCEPTS_OFFER,
        DIPLO_UI_STATE_TRADE_AI_REJECTS_OFFER,DIPLO_UI_STATE_HUMAN_DEMAND,DIPLO_UI_STATE_TRADE_AI_MAKES_GENEROUS_OFFER};
    if(state<0 || state>=NUM_DIPLO_UI_STATES) return false;
    for(unsigned i=0;i<sizeof trades/sizeof *trades;++i) if(state==trades[i]) return false;
    return true;
}
bool cl8Suspended() {
    return core && core->turnFiber && core->pendingDiplomacy && GetCurrentFiber() == core->callerFiber;
}
bool cl11OpinionRead(const char* type,const char* name) {
    return !strcmp(type,"Player") && !strcmp(name,"GetOpinionTable");
}
// Observed NotificationPanel.UpdateCivListNow continuation, audited in CL12.
// These reads do not inherit the broader progress/hook permissions of cl8Reads.
const Cl8ReadList cl12CallbackReads[] = {
    {"Game"," GetResourceUsageType GetTutorialLevel IsStaticTutorialActive IsPaused "},
    {"Map"," PlotDistance "},
    {"Team"," GetNumMembers GetScore IsDefensivePact IsHasResearchAgreement IsHuman "},
    {"Player"," GetCapitalCity GetExcessHappiness GetMajorCivApproach GetMinorCivFriendshipWithMajor GetQuestData1 IsAllies IsFriends IsGlobalQuest IsMarried IsMinorCivDisplayedQuestForPlayer IsPersonalQuest IsProtectingMinor IsProxyWarActiveForMajor IsQuestInfluenceDisabled IsThreateningBarbariansEventActiveForPlayer "}
};
bool cl12CallbackRead(const char* type,const char* name) {
    for(unsigned i=0;i<sizeof cl12CallbackReads/sizeof *cl12CallbackReads;++i)
        if(!strcmp(type,cl12CallbackReads[i].type) && strstr(cl12CallbackReads[i].names,(" "+std::string(name)+" ").c_str())) return true;
    return false;
}
// CL16: reads of the original per-frame/idle refreshes at the returned mandatory choice (outside an
// answer transaction): NotificationPanel UpdateCivListNow (the CL12 callback reads, the active player's
// GetEspionageSpies at 1403) and the TopPanel update (TopPanel.lua:3142 -> UpdateTopPanelNow).
const Cl8ReadList cl16WindowReads[] = {
    {"Game"," GetTurnString "},
    {"Player"," CalculateGoldRateTimes100 GetExcessHealth GetFaithPurchaseIndex GetFaithPurchaseType GetGAPFromCitiesTimes100 GetGAPFromReligion GetGAPFromTraits GetGoldenAgeProgressMeterTimes100 GetGoldenAgeProgressThreshold GetGoldenAgeTurns GetHappinessForGAP GetHappinessFromCitizenNeeds GetUnhappinessFromCitizenNeeds GetMayaCalendarLongString GetMayaCalendarString IsUsingMayaCalendar GetMinimumFaithNextGreatProphet GetNumInternationalTradeRoutesAvailable GetNumInternationalTradeRoutesUsed GetNumResourceTotal GetNumResourceUsed GetNumUnitsSupplied GetNumUnitsToSupply GetScienceFromBudgetDeficitTimes100 GetTotalFaithPerTurnTimes100 GetTourism IsResourceCityTradeable IsResourceRevealed"
        // TopPanel ScanGP (266-407), reached from UpdateTopPanelNow.
        " GetGoldenAgeGreatArtistRateModifier GetGoldenAgeGreatDiplomatRateModifier GetGoldenAgeGreatEngineerRateModifier GetGoldenAgeGreatMerchantRateModifier GetGoldenAgeGreatMusicianRateModifier GetGoldenAgeGreatScientistRateModifier GetGoldenAgeGreatWriterRateModifier GetGreatArtistRateModifier GetGreatDiplomatRateModifier GetGreatEngineerRateModifier GetGreatMerchantRateModifier GetGreatMusicianRateModifier GetGreatPeopleRateModifier GetGreatScientistRateModifier GetGreatWriterRateModifier GetMonopolyGreatPersonRateChange GetMonopolyGreatPersonRateModifier GetPolicyGreatArtistRateModifier GetPolicyGreatEngineerRateModifier GetPolicyGreatMerchantRateModifier GetPolicyGreatMusicianRateModifier GetPolicyGreatPeopleRateModifier GetPolicyGreatScientistRateModifier GetPolicyGreatWriterRateModifier GetTraitGreatScientistRateModifier "},
    {"League"," GetArtsyGreatPersonRateModifier GetScienceyGreatPersonRateModifier "},
    // CL19: EUI UnitPanel's ribbon refresh (UnitPanel.lua:486 updateItem) in the delivered R129 frame;
    // CvLuaPlayer::lGetUnitByID pushes CvPlayer::getUnit(id), a getter. IsObserver: EUI TopPanel OnAIPlayerChanged
    // (TopPanel.lua:3183), the AIProcessingStartedForPlayer listener (C5P-TURN-05) in the same frame; CvPlayer::isObserver.
    {"Player"," GetUnitByID IsObserver "},
    // CL19: the ribbon's updateSmallUnitIcons (UnitPanel.lua:415-481) on each ribbon unit; CvUnit/CvPlot const getters.
    {"Unit"," GetMaxHitPoints MovesLeft MaxMoves IsCombatUnit IsOutOfAttacks GetDamage GetBuildType GetPlot IsEmbarked IsAutomated IsWork IsTrade GetActivityType IsEverFortifyable IsDead GetID "},
    // CL20: IsDead (UnitMemberOverlay.lua:568 OnDimEvent, UnitShouldDimFlag in the R129 frame; C5o Q6) and GetID
    // (EUI UnitPanel.lua:2002 update, the T130 returned-choice frame; C5o Q1 b'): CvUnit::IsDead / GetID, const getters.
    {"Plot"," GetBuildProgress GetBuildTime GetBuildTurnsLeft "},
    // CL21 item 2: EUI UnitPanel UpdateDisplayNow (UnitPanel.lua:1988) in the T130 returned choice with head unit 1003: after
    // GetID (2002) the next read is Game.CanHandleAction (UpdateUnitActions, 1044; CvGame::canHandleAction, a query of the
    // head unit's CanStartMission/canDoCommand/CanDoInterfaceMode), then UpdateUnitPortrait/Promotions/Stats/HealthBar
    // (1171-1545): CvUnit const getters, CvUnit::isActionRecommended, Game.GetReligionName/GetTradeRoute, Plot
    // GetImprovementType, City GetName (UpdateCityPortrait). Census state21-01; measured equal state in state21-02.
    {"Game"," CanHandleAction GetReligionName GetTradeRoute GetGameTurn "},
    {"Unit"," GetX GetY ExperienceNeeded GetBaseCombatStrength GetBaseRangedCombatStrength GetBuilderStrength GetChargesLeft GetCivilizationType GetConversionStrength GetDomainType GetExperience GetLevel GetName GetNameKey GetNameNoDesc GetOwner GetPromotionDuration GetReligion GetSpreadsLeft GetTourismBlastLength GetTourismBlastStrength GetTradeRouteIndex GetTurnPromotionGained GetUnitType HasName IsActionRecommended IsGreatPerson IsHasPromotion IsRecalledTrader Range "},
    {"Plot"," GetImprovementType "},
    {"City"," GetName "},
    // CL21 item 4: CityBannerManager.lua:1597 (SpecificCityInfoDirty listener; CvPlot::GetPlotIndex) and CultureOverview
    // (VP Overrides, SerialEventCityInfoDirty / GreatWorksScreenDirty; 1679 GetSwappableGreatWriting): census state21-01.
    {"Plot"," GetPlotIndex "},
    {"Game"," GetNumArchaeologySites "},
    {"Player"," GetGreatWorks GetSwappableGreatWriting GetSwappableGreatArt GetSwappableGreatArtifact GetSwappableGreatMusic "},
    // CL21 item 4, second census (state21-03): TechHelpInclude.lua:677 (CP TechPanel, SerialEventGameDataDirty) HasTech;
    // CultureOverview's next reads; InfoAddictLib.lua:298 GetPlayerColors and InfoAddictFactBook.lua:105-117 (their
    // ActivePlayerTurnStart listeners). InfoAddictDataManager.lua:354's chain is NOT admitted: the same listener writes
    // Player.SetReplayDataValue, a state write, so its window behaviour needs a contract decision first.
    {"Player"," HasTech GetPlayerColors GetRealPopulation GetNumPlots "},
    {"City"," GetNumGreatWorks GetTotalSlotsTooltip "},
    {"City"," GetUnitFaithPurchaseCost GetBuildingFaithPurchaseCost GetExtraSpecialistPoints GetGreatPeopleRateModifier GetSpecialistCityModifier "},
    // CL22 item 2 (row 49): InfoAddictDataManager.lua SavePlayerDataTurnEnd (350-372, the SerialEventEndTurnDirty listener
    // EndTurnDetector, 491-518) and updateReplayDataCache/updateHistoricalDataTable (143, 226-234). CvPlayer/CvTreasury/
    // CvTeamTechs getters; GetMilitaryMight refreshes VP's lazy might cache (CvPlayer::updateMightStatistics, at most once
    // per turn) exactly as the original's call does - measured in the window (CL22 evidence).
    {"Game"," GetStartTurn "},
    {"Player"," CalculateGrossGold GetMilitaryMight GetReplayData CalculateGoldRate GetExcessHappiness GetTotalJONSCulturePerTurn GetScience GetScore CalculateTotalYield GetNumCities GetNumWorldWonders GetNumPolicies GetGold GetFaith GetFaithPerTurnFromCities GetFaithPerTurnFromMinorCivs GetFaithPerTurnFromReligion GetNumInternationalTradeRoutesUsed GetNumGreatWorks GetNumCivsInfluentialOn GetTourism IsEverAlive IsAlive "},
    {"Team"," GetTeamTechs "},
    {"TeamTech"," GetNumTechsKnown "},
    // CL23 item 2: InfoAddictHistoricalData's ActivePlayerTurnStart listener (turnStartHandler, 1468 -> DrawGraph) reaches
    // InfoAddictLib.lua:350 Game.GetTurnYear(turn): CvGame::getTurnYear -> getTurnYearForGame, arithmetic over the game speed's
    // turn increments and the Months count (no index from the argument, no state write).
    {"Game"," GetTurnYear "},
    // CL24 (row 54, C5s Q5 requests 4-7, 9, 10): CityBannerManager.lua:981/1833 Map.GetPlotByIndex (CvMap::plotByIndex, NULL
    // outside 0..numPlots-1), PlotHelpManager.lua:1225 / YieldIconManager.lua:523/552 Map.GetPlot / Map.PlotXYWithRangeCheck
    // (CvMap::plot / plotXYWithRangeCheck, NULL off the map or out of range), CultureOverview.lua:1796 DisplayOthersWorks
    // Player.GetOthersGreatWorks (a table built from const culture getters), CP Destination.lua:59 Unit.LastMissionPlot and
    // Squads.lua:438 Unit.GetSquadNumber (const getters); EUI TechTree's corporation button TechButtonInclude.lua:224
    // Game.IsCorporationFounded (a list scan, no index).
    {"Map"," GetPlotByIndex GetPlot PlotXYWithRangeCheck "},
    {"Player"," GetOthersGreatWorks "},
    {"Unit"," LastMissionPlot GetSquadNumber "},
    {"Game"," IsCorporationFounded "},
    // CL25 (item 3): CP TechPanel's building tooltip (InfoTooltipInclude.lua:1536 GetHelpTextForBuilding):
    // Player.GetTradeBuildingModifier -> CvPlayerTraits::GetTradeBuildingModifier, a const getter, no argument.
    {"Player"," GetTradeBuildingModifier "},
    // CL25 (item 3, the tooltip's next read, census state25-02): InfoTooltipInclude.lua:1882 Game.GetStartEra -> CvGame::getStartEra.
    {"Game"," GetStartEra "}
};
// CL25 (item 2, C5t Q1 "stale_in_decision"): the client's team-knowledge snapshot (C5t client/src/sv_snapshot.lua), read
// inside a returned decision. Const getters only; reads that index per-team arrays with the argument unchecked
// (CvPlot isRevealed/isVisible/getRevealed*/getResourceType, CvUnit::isInvisible) are checked by cl25SnapshotRead.
const Cl8ReadList cl25SnapshotReads[] = {
    {"Game"," GetActivePlayer GetActiveTeam IsDebugMode GetGameTurn GetGameTurnYear "},
    {"Player"," GetTeam IsHuman IsObserver GetCapitalCity IsTurnActive GetPlayerColor IsMinorCiv "},
    {"Map"," GetGridSize IsWrapX IsWrapY GetPlotByIndex "},
    {"Plot"," GetX GetY GetPlotType GetTerrainType GetFeatureType IsNEOfRiver IsWOfRiver IsNWOfRiver GetRiverEFlowDirection GetRiverSEFlowDirection GetRiverSWFlowDirection GetNumUnits GetUnit GetPlotCity "},
    {"Unit"," IsDelayedDeath GetOwner GetID GetUnitType GetX GetY IsCombatUnit IsTrade IsEmbarked IsGarrisoned GetDomainType IsBusy GetActivityType GetCurrHitPoints GetMaxHitPoints "},
    {"City"," GetX GetY GetID GetOwner GetName GetPopulation "}
};
const char* cl25SnapshotChecked=",\"Plot.IsRevealed\",\"Plot.IsVisible\",\"Plot.GetRevealedOwner\",\"Plot.GetRevealedImprovementType\",\"Plot.GetRevealedRouteType\",\"Plot.GetResourceType\",\"Unit.IsInvisible\"";
bool cl25SnapshotRead(lua_State* L,const char* type,const char* name) {
    // (team, debug=false): a team slot 0..MAX_TEAMS-1; no debug (all-seeing) form.
    if((!strcmp(type,"Plot") && (!strcmp(name,"IsRevealed") || !strcmp(name,"IsVisible") || !strcmp(name,"GetRevealedOwner")
            || !strcmp(name,"GetRevealedImprovementType") || !strcmp(name,"GetRevealedRouteType") || !strcmp(name,"GetResourceType")))
        || (!strcmp(type,"Unit") && !strcmp(name,"IsInvisible"))) {
        int top=lua_gettop(L);
        if(top<2 || top>4 || lua_type(L,2)!=LUA_TNUMBER) return false;
        double team=lua_tonumber(L,2);
        if(team<0 || team>=MAX_TEAMS || team!=(int)team) return false;
        if(top>=3 && !(lua_isboolean(L,3) && !lua_toboolean(L,3)) && !lua_isnil(L,3)) return false;
        return top<4 || !strcmp(name,"IsInvisible");
    }
    for(unsigned i=0;i<sizeof cl25SnapshotReads/sizeof *cl25SnapshotReads;++i)
        if(!strcmp(type,cl25SnapshotReads[i].type) && strstr(cl25SnapshotReads[i].names,(" "+std::string(name)+" ").c_str())) return true;
    return false;
}
// CL24: an int32 argument that is an ID row of the given table (VP indexes its arrays with a lower-bound test only).
bool cl24TableId(lua_State* L,int index,const char* table) {
    if(lua_type(L,index)!=LUA_TNUMBER) return false;
    double id=lua_tonumber(L,index);
    if(id<0 || id>INT_MAX || id!=(int)id) return false;
    Database::Results rows;
    return core->db.Execute(rows,(std::string("SELECT 1 FROM ")+table+" WHERE ID=?").c_str()) && rows.Bind(1,(int)id) && rows.Step();
}
// CL22 item 2 (row 49): the one write of that listener, InfoAddictDataManager.lua:428-431, Player.SetReplayDataValue(dataset,
// turn, value) -> CvPlayer::setReplayDataValue (the player's replay data map only). Admitted in the returned choice outside
// a transaction, where the original's SerialEventEndTurnDirty delivery runs it; the state hash includes the replay data.
bool cl22ReplayWrite(lua_State* L,const char* type,const char* name) {
    return cl15ChoiceIdle() && !strcmp(type,"Player") && !strcmp(name,"SetReplayDataValue")
        && lua_gettop(L)==4 && lua_type(L,2)==LUA_TSTRING && lua_type(L,3)==LUA_TNUMBER && lua_type(L,4)==LUA_TNUMBER;
}
bool cl16WindowRead(lua_State* L,const char* type,const char* name) {
    if(!cl15ChoiceIdle()) return false;
    if(cl12CallbackRead(type,name) || cl25SnapshotRead(L,type,name) || cl29ChoiceRead(L,type,name)) return true;
    // CL25 (item 3): InfoTooltipInclude.lua:1535 Game.IsWorldWonderClass(buildingClass) -> GC.getBuildingClassInfo
    // (bounds-checked, with a PRECONDITION) -> a BuildingClasses ID.
    if(!strcmp(type,"Game") && !strcmp(name,"IsWorldWonderClass"))
        return lua_gettop(L)==1 && cl24TableId(L,1,"BuildingClasses");
    // InfoTooltipInclude.lua:1667/3749 Player.GetNumTimesAccomplishmentCompleted(accomplishment) -> CvPlayer reads
    // m_aiAccomplishments[accomplishment] unchecked -> an Accomplishments ID.
    if(!strcmp(type,"Player") && !strcmp(name,"GetNumTimesAccomplishmentCompleted"))
        return lua_gettop(L)==2 && cl24TableId(L,2,"Accomplishments");
    if(!strcmp(type,"Player") && !strcmp(name,"GetEspionageSpies")) {
        if(lua_gettop(L)!=1) return false;
        lua_getglobal(L,"Players");lua_rawgeti(L,-1,core->player);bool active=lua_rawequal(L,1,-1)!=0;lua_pop(L,2);
        return active;
    }
    // CL17: EUI CityView SetupSelectionList (CityView.lua:1298) advisor marks after Game.SetAdvisorRecommenderCity.
    // CvAdvisorRecommender::Is*Recommended index m_aRecommendedBuilds[advisor] unchecked: the advisor must be in range.
    if(!strcmp(type,"Game") && (!strcmp(name,"IsUnitRecommended") || !strcmp(name,"IsBuildingRecommended") || !strcmp(name,"IsProjectRecommended"))) {
        if(lua_gettop(L)!=2 || lua_type(L,1)!=LUA_TNUMBER || lua_type(L,2)!=LUA_TNUMBER) return false;
        double advisor=lua_tonumber(L,2);
        return advisor>=0 && advisor<NUM_ADVISOR_TYPES && advisor==(int)advisor;
    }
    // CL21 item 4: CultureOverview's great-work reads; CvGameCulture indexes its vector by the argument after an upper-bound
    // test only, so the index must be a nonnegative int32.
    if(!strcmp(type,"Game") && (!strcmp(name,"GetGreatWorkCreator") || !strcmp(name,"GetGreatWorkEraShort"))) {
        if(lua_gettop(L)!=1 || lua_type(L,1)!=LUA_TNUMBER) return false;
        double index=lua_tonumber(L,1);
        return index>=0 && index<=INT_MAX && index==(int)index;
    }
    // CL24 (row 54, C5s Q4/Q5 requests 1, 2, 8): EUI TechTree's CHOOSETECH display (TechButtonInclude.lua:154/455
    // AddSmallButtonsToTechButton, 242 SetupBuildingButton) and CP TechPanel (TechButtonInclude.lua:381), CityView.lua:1865.
    // GetCivilizationBuilding: CvCivilizationInfo::getCivilizationBuildings tests only i >= 0 -> a BuildingClasses ID.
    if(!strcmp(type,"Player") && !strcmp(name,"GetCivilizationBuilding"))
        return lua_gettop(L)==2 && cl24TableId(L,2,"BuildingClasses");
    // AnyoneHasWonder -> CvCity::HasBuilding indexes per-building arrays unchecked -> a Buildings ID.
    if(!strcmp(type,"Game") && !strcmp(name,"AnyoneHasWonder"))
        return lua_gettop(L)==1 && cl24TableId(L,1,"Buildings");
    // GetSpecificUnitType(type[, civOnly]): GC.getInfoTypeForString resolves any info type, then indexes the civilization's
    // unit-class array with it -> only a string naming a UnitClasses row.
    if(!strcmp(type,"Player") && !strcmp(name,"GetSpecificUnitType")) {
        int top=lua_gettop(L);
        if(top<2 || top>3 || lua_type(L,2)!=LUA_TSTRING || (top==3 && !lua_isboolean(L,3) && !lua_isnil(L,3))) return false;
        Database::Results rows;
        return core->db.Execute(rows,"SELECT 1 FROM UnitClasses WHERE Type=?") && rows.Bind(1,lua_tostring(L,2)) && rows.Step();
    }
    // CL24 (row 56, request 2's next reads): CP TechPanel's unit tooltip (InfoTooltipInclude GetHelpTextForUnit) after
    // GetSpecificUnitType: Player/City GetUnitProductionNeeded(unit) and Player GetUnitUpgradeCost(from, to) - const cost
    // computations that dereference GC.getUnitInfo(unit) unchecked -> Units IDs only.
    if((!strcmp(type,"Player") || !strcmp(type,"City")) && !strcmp(name,"GetUnitProductionNeeded"))
        return lua_gettop(L)==2 && cl24TableId(L,2,"Units");
    // CL26 (row 59's remainder): the building tooltip's production section (InfoTooltipInclude.lua:1889/1890, 1944/1945).
    // Player/City GetBuildingProductionNeeded(building): const costs that dereference GC.getBuildingInfo(building)
    // unchecked -> Buildings IDs; Player GetBuildingClassCount/GetBuildingClassMaking(class) read
    // m_paiBuildingClass*[class] behind PRECONDITIONs only -> BuildingClasses IDs.
    if((!strcmp(type,"Player") || !strcmp(type,"City")) && !strcmp(name,"GetBuildingProductionNeeded"))
        return lua_gettop(L)==2 && cl24TableId(L,2,"Buildings");
    if(!strcmp(type,"Player") && (!strcmp(name,"GetBuildingClassCount") || !strcmp(name,"GetBuildingClassMaking")))
        return lua_gettop(L)==2 && cl24TableId(L,2,"BuildingClasses");
    // CL27 (row 59): the building tooltip's yield and national-population lines. Game GetBuildingYieldChange/Modifier(building,
    // yield): GC.getBuildingInfo/getYieldInfo then CvBuildingEntry::GetYieldChange/GetYieldModifier(yield) index per-yield arrays
    // -> Buildings and Yields IDs; Player GetScalingNationalPopulationRequired(building) reads the building's info -> a Buildings ID.
    if(!strcmp(type,"Game") && (!strcmp(name,"GetBuildingYieldChange") || !strcmp(name,"GetBuildingYieldModifier")))
        return lua_gettop(L)==2 && cl24TableId(L,1,"Buildings") && cl24TableId(L,2,"Yields");
    if(!strcmp(type,"Player") && !strcmp(name,"GetScalingNationalPopulationRequired"))
        return lua_gettop(L)==2 && cl24TableId(L,2,"Buildings");
    // CL30 (row 59, the last TechPanel refusal): InfoTooltipInclude.lua:3713 Player.HasReachedEra(iNumEras - 1), iNumEras =
    // #GameInfo.Eras (file line 19; the raw length of a GameInfo table, 0 in the client's Lua -> -1). CvPlayer::HasReachedEra
    // only compares the team's current era with the argument (no index) -> any int32.
    if(!strcmp(type,"Player") && !strcmp(name,"HasReachedEra")) {
        if(lua_gettop(L)!=2 || lua_type(L,2)!=LUA_TNUMBER) return false;
        const double era=lua_tonumber(L,2);
        return era>=INT_MIN && era<=INT_MAX && era==(int)era;
    }
    if(!strcmp(type,"Player") && !strcmp(name,"GetUnitUpgradeCost"))
        return lua_gettop(L)==3 && cl24TableId(L,2,"Units") && cl24TableId(L,3,"Units");
    // IsVisibleEnemyUnit(player): CvPlot::isVisibleEnemyUnit reads GET_PLAYER(player) unchecked -> a player slot.
    if(!strcmp(type,"Plot") && !strcmp(name,"IsVisibleEnemyUnit")) {
        if(lua_gettop(L)!=2 || lua_type(L,2)!=LUA_TNUMBER) return false;
        double player=lua_tonumber(L,2);
        return player>=0 && player<MAX_PLAYERS && player==(int)player;
    }
    for(unsigned i=0;i<sizeof cl16WindowReads/sizeof *cl16WindowReads;++i)
        if(!strcmp(type,cl16WindowReads[i].type) && strstr(cl16WindowReads[i].names,(" "+std::string(name)+" ").c_str())) return true;
    return false;
}
bool cl8HookRead(const std::string& type,const char* name) {
    if(cl8ReadAllowed(type,name)) return true;
    const Cl8ReadList extra[]={
        {"Game"," GetResourceUsageType "},
        {"Map"," GetPlot "},
        {"Plot"," GetPlotCity GetWorkingCity GetResourceType GetPlotIndex "},
        {"City"," GetOwner GetName GetGameTurnAcquired IsPuppet IsResistance "},
        {"Player"," GetCityByID AddNotification "}
    };
    for(unsigned i=0;i<sizeof extra/sizeof *extra;++i)
        if(type==extra[i].type && strstr(extra[i].names,(" "+std::string(name)+" ").c_str())) return true;
    return false;
}
bool cl8AnswerName(const std::string& type, const char* name) {
    return (type=="Game" && !strcmp(name,"DoFromUIDiploEvent"))
        || (type=="Player" && !strcmp(name,"DoTradeScreenClosed"))
        || (type=="Deal" && (!strcmp(name,"AddGoldTrade") || !strcmp(name,"ChangeGoldTrade")
            || !strcmp(name,"AddGoldPerTurnTrade") || !strcmp(name,"ChangeGoldPerTurnTrade")
            || !strcmp(name,"AddAllowEmbassy") || !strcmp(name,"AddOpenBorders") || !strcmp(name,"RemoveByType")));
}
void cl8Answer(const char* type, int choice, int giver = -1) {
    requireCore(cl8Suspended() && g.diplomacyFrom>=0, "CL8 answer requires returned interactive diplomacy");
    if(cl8StageAnswer(type,choice,giver)) return;
    const std::string request="1 "+num(core->sequence+1)+" "+num(CvInterfacePtr<ICvGame1>(core->context->GetGame())->GetGameTurn())
        +" diplomacy "+num(core->player)+" -1 "+type+" "+num(g.diplomacyFrom)+" "+num(choice)+" "+(giver<0?"-":num(giver));
    std::deque<Cl8LeaderMessage>& queue=core->engine.leaderMessages;
    const size_t queued=queue.size(); const int speaker=g.diplomacyFrom;
    const char* reply=civ5core_submit(core->id,request.c_str());
    requireCore(reply!=NULL,coreError.c_str());
    requireCore(strstr(reply,"\"status\":\"ok\"")!=NULL,reply);
    if(g.diplomacyFrom<0) {
        // CL22 (row 48): the answer completed the decision. The speaker's leader messages posted inside it (VP's reply,
        // e.g. DIPLO_UI_STATE_BLANK_DISCUSSION "Fantastic.") are the original DiscussionDialog's next screen: they open the
        // reply window instead of leaving the leader view; the window's BackButton (UI.RequestLeaveLeader) leaves it.
        int replies=0;
        for(size_t i=queued;i<queue.size();++i) replies+=queue[i].player==speaker;
        cl3events::Event check("engine","CL22.AnswerCompleted");
        check.arg("speaker","PlayerTypes",cl3events::integer(speaker));
        check.arg("queued_before","int",cl3events::integer((int)queued));
        check.arg("queued_after","int",cl3events::integer((int)queue.size()));
        check.arg("replies","int",cl3events::integer(replies)); check.emit();
        if(replies) {
            // CL23 item 4: the other shapes - entries already queued before the answer, or other players' entries posted
            // inside it. The speaker's entries are the current screen's continuation, so they move to the FIFO head in
            // posting order; every other entry keeps its order behind them and is dispatched after the close (CL8).
            std::deque<Cl8LeaderMessage> own;
            for(size_t i=queue.size();i-- >queued;)
                if(queue[i].player==speaker) { own.push_front(queue[i]); queue.erase(queue.begin()+i); }
            queue.insert(queue.begin(),own.begin(),own.end());
            core->engine.replyPlayer=speaker; core->engine.replyState=-1; core->engine.replyPending=replies;
            cl3events::Event event("engine","CL22.LeaderReplyOpened");
            event.arg("player","PlayerTypes",cl3events::integer(speaker));
            event.arg("count","int",cl3events::integer(replies)); event.emit();
            return;
        }
        core->engine.leaderRootUp=false;
        cl3events::Event("engine","CL8.LeavingLeaderViewMode").emit();
    }
}
// CL22 (row 48): the reply window - the answered-but-suspended boundary after an answer whose speaker replied.
bool cl22ReplyWindow() {
    return cl8Suspended() && g.diplomacyFrom<0 && core->engine.replyPlayer>=0;
}
// Leaves the reply window: delivered (its BackButton) or, never delivered, retired at the continuation.
void cl22CloseReply(const char* how) {
    Cl4Engine& engine=core->engine;
    for(;engine.replyPending>0;--engine.replyPending) {
        requireCore(!engine.leaderMessages.empty() && engine.leaderMessages.front().player==engine.replyPlayer,
            "CL22 reply entries are not at the leader FIFO head");
        engine.leaderMessages.pop_front();
    }
    cl3events::Event event("engine","CL22.LeaderReplyClosed");
    event.arg("player","PlayerTypes",cl3events::integer(engine.replyPlayer));
    event.arg("how","const char*",cl3events::string(how)); event.emit();
    engine.replyPlayer=engine.replyState=-1; engine.leaderRootUp=false;
    cl3events::Event("engine","CL8.LeavingLeaderViewMode").emit();
}
int cl8Integer(lua_State* L,int index) {
    requireCore(lua_type(L,index)==LUA_TNUMBER,"CL8 answer argument must be an integer");
    double n=lua_tonumber(L,index);
    requireCore(n>=INT_MIN && n<=INT_MAX && n==(int)n,"CL8 answer argument must be an int32");
    return (int)n;
}
void cl8NativeAnswer(lua_State* L,const std::string& type,const char* name) {
    requireCore(cl8Suspended() && g.diplomacyFrom>=0,"CL8 answer requires returned interactive diplomacy");
    if(type=="Game") {
        requireCore(lua_gettop(L)==4,"DoFromUIDiploEvent requires four arguments");
        int event=cl8Integer(L,1),speaker=cl8Integer(L,2),a=cl8Integer(L,3),b=cl8Integer(L,4),choice=-1;
        requireCore(speaker==g.diplomacyFrom,"diplomacy speaker differs from pending description");
        if(event==FROM_UI_DIPLO_EVENT_WORK_WITH_US_RESPONSE && g.diplomacyState==DIPLO_UI_STATE_DISCUSS_WORK_WITH_US && b==0) choice=a;
        if(event==FROM_UI_DIPLO_EVENT_COOP_WAR_RESPONSE && g.diplomacyState==DIPLO_UI_STATE_DISCUSS_COOP_WAR && b==g.diplomacyTarget) choice=a;
        if(event==FROM_UI_DIPLO_EVENT_MEAN_RESPONSE && g.diplomacyState==DIPLO_UI_STATE_BLANK_DISCUSSION_MEAN_HUMAN && a==0 && b==0) choice=2;
        // CL31 (state31-03 T170): EUI TradeLogic OnBack refusing an AI generous offer (TradeLogic.lua:553-559) -> the R6 row's
        // refusal (choice 0); the core recomputes the deal value on the cleared scratch deal (trade.h), as OnBack does.
        if(event==FROM_UI_DIPLO_EVENT_REQUEST_HUMAN_REFUSAL && g.diplomacyState==DIPLO_UI_STATE_TRADE_AI_MAKES_GENEROUS_OFFER && b==0) choice=0;
        requireCore(choice>=0,"original diplomacy event is not an offered pending answer");
        cl8Answer("diplomacy_choice",choice); return;
    }
    if(type=="Player") {
        requireCore(lua_gettop(L)==2 && lua_isboolean(L,2) && lua_toboolean(L,2),"pending DoTradeScreenClosed requires true (refuse offer)");
        lua_getglobal(L,"Players"); lua_rawgeti(L,-1,g.diplomacyFrom);
        bool current=lua_rawequal(L,1,-1)!=0; lua_pop(L,2);
        requireCore(current && g.diplomacyState==DIPLO_UI_STATE_TRADE_AI_MAKES_OFFER,"trade close is not the pending offer");
        cl8Answer("diplomacy_choice",0); return;
    }
    requireCore(g.diplomacyState==DIPLO_UI_STATE_TRADE_AI_MAKES_OFFER,"deal edits require the pending editable offer");
    CvInterfacePtr<ICvDeal1> scratch(core->engine.ui.GetScratchDeal());
    core->context->GetScriptSystemUtility()->PushCvDealInstance(L,scratch.get());
    bool current=lua_rawequal(L,1,-1)!=0; lua_pop(L,1);
    requireCore(current,"pending edit requires the scratch deal");
    int giver=cl8Integer(L,2);
    if(!strcmp(name,"RemoveByType")) {
        int owner=cl8Integer(L,3),index=-1;
        std::string value;
        requireCore(core->engine.scratchCall("deal:ResetIterator(); local n=0; while true do local t,d,f,x,y,z,b,p=deal:GetNextItem(); if not t then break end; if t=="+num(giver)+" and p=="+num(owner)+" then return tostring(n) end; n=n+1 end; return '-1'",&value),"cannot locate pending trade item");
        index=atoi(value.c_str()); requireCore(index>=0,"pending trade item absent"); cl8Answer("deal_remove",index); return;
    }
    bool gold=!strcmp(name,"AddGoldTrade") || !strcmp(name,"ChangeGoldTrade");
    bool gpt=!strcmp(name,"AddGoldPerTurnTrade") || !strcmp(name,"ChangeGoldPerTurnTrade");
    int amount=gold || gpt?cl8Integer(L,3):0;
    if(gpt || !strcmp(name,"AddOpenBorders")) {
        int duration=0; requireCore(readOnlyScalar(core->engine.script.state(),"Game.GetDealDuration()",duration),"deal duration unavailable");
        requireCore(cl8Integer(L,gpt?4:3)==duration,"pending edit requires the native deal duration");
    }
    cl8Answer(gold?"deal_gold":gpt?"deal_gpt":!strcmp(name,"AddAllowEmbassy")?"deal_embassy":"deal_open_borders",amount,giver);
}
void cl8WrapTypes(lua_State* L);
int cl8NativeCall(lua_State* L) {
    typedef int (*ReadScope)(int);ReadScope readScope=NULL;
    bool failed=false,opinion=false;
    try {
        checkClientLua(bridgeHandle(L),L,true);
        const char* type=lua_tostring(L,lua_upvalueindex(3));
        const char* name=lua_tostring(L,lua_upvalueindex(4));
        bool windowRead=core->engine.choiceLuaEnabled && core->busy && cl16WindowRead(L,type,name);
        bool cl29Read=core->engine.choiceLuaEnabled && core->busy && cl9ChoiceWindow() && cl29ChoiceRead(L,type,name);
        if(core->engine.choiceLuaEnabled && (!core->busy || cl9ChoiceWindow()) && (cl9ReadAllowed(type,name) || windowRead || cl29Read)) {
            readScope=(ReadScope)GetProcAddress(core->module,"Civ5CL9ReadOnlyYieldCache");
            requireCore(readScope!=NULL,"CL9 read-cache patch is absent");
        }
        if(core->engine.choiceResponseActive) {
            requireCore(cl9ChoiceWindow(),"CL9 answer requires the returned mandatory-choice window");
            if(cl9NativeAnswerName(type,name)) return cl9NativeAnswer(L,type,name);
            if(cl29NativeAnswerName(type,name)) return cl29NativeAnswer(L,type,name);
            requireCore(cl9ReadAllowed(type,name) || cl10CacheRead(type,name) || cl29Read,"CL9 operation refused inside a mandatory-choice response");
        } else if(core->engine.choiceLuaEnabled && cl9NativeAnswerName(type,name)) {
            requireCore(false,"CL9 choice answer requires civ5core_lua_choice_response");
        }
        if(core->engine.progressExecuting) {
            requireCore(cl8ReadAllowed(type,name) || (!strcmp(type,"Game") && !strcmp(name,"GetNumGameTurnActive")),
                        "CL8 operation refused inside an AI-progress callback");
        } else if(core->engine.hooks.executing) {
            requireCore(cl8HookRead(type,name),"CL8 operation refused inside a synchronous GameEvents hook");
            requireCore(!core->engine.opinionRead || strcmp(type,"Player") || strcmp(name,"AddNotification"),
                        "CL11 notification mutation refused during opinion callbacks");
        } else if(core->busy && core->pendingDiplomacy && g.diplomacyFrom<0 && !cl22ReplyWindow()) {
            // CL30 (state30-04 T141): the CL29 popup reads also inside the click's response (cl29Read; windowRead is idle-only).
            requireCore((cl9ChoiceWindow() && (cl9ReadAllowed(type,name) || cl10CacheRead(type,name) || windowRead || cl29Read
                    || (core->engine.choiceLuaEnabled && cl22ReplayWrite(L,type,name)))) || (!strcmp(type,"City") && !strcmp(name,"Plot"))
                || (!strcmp(type,"Player") && !strcmp(name,"GetCityByID")),
                "CL8 operation refused during a mandatory human choice");
        } else if(core->busy) {
            requireCore(cl8Suspended() && (g.diplomacyFrom>=0 || cl22ReplyWindow()),"CL8 Lua unavailable during native execution");
            // CL22 (row 48): in the reply window the delivered reply is the leader screen's message (same reads).
            const bool reply=g.diplomacyFrom<0;
            const int speaker=reply?core->engine.replyPlayer:g.diplomacyFrom, recipient=reply?core->player:g.diplomacyTo;
            const int leaderState=reply?core->engine.replyState:g.diplomacyState;
            // CL14: a staged ClearItems now runs natively below (the original order), with a backup.
            if(cl8StageClear(L,type,name)) goto admitted;
            // After the clear only the refusal mutates; non-Deal reads and pure reads of the cleared
            // scratch deal (receiver or argument) observe what the original's nested chain observes.
            if(core->engine.response.active && core->engine.response.clear)
                requireCore((!strcmp(type,"Player") && !strcmp(name,"DoTradeScreenClosed"))
                    || (g.diplomacyState==DIPLO_UI_STATE_TRADE_AI_MAKES_GENEROUS_OFFER && !strcmp(type,"Game") && !strcmp(name,"DoFromUIDiploEvent"))
                    || (strcmp(type,"Deal") ? (cl8ReadAllowed(type,name) || cl12CallbackRead(type,name)
                        || (!strcmp(type,"Player") && (!strcmp(name,"GetEspionageSpies")
                            // CL14: CityStateStatusHelper.lua:203 (civ-list minor rows); a CL10 cache read
                            // admitted in the state-12 response; no Deal receiver or argument.
                            || !strcmp(name,"CanMajorBullyGold")))) : cl14ClearedDealRead(L,name)),
                    "a staged ClearItems permits only the matching offer-refusal call and reads of the cleared scratch deal");
            if(cl8AnswerName(type,name)) { cl8NativeAnswer(L,type,name); return 0; }
            opinion=cl11OpinionRead(type,name);
            bool spies=!strcmp(type,"Player") && !strcmp(name,"GetEspionageSpies");
            // CL20 (C5o Q12): the CL12-CL14 rule extended to every leader state that is not a trade. EUI TradeLogic's
            // LeaderMessageHandler clears its scratch deal (UI.GetScratchDeal, TradeLogic.lua:48) and hides itself in
            // these states (TradeLogic.lua:401); the trade states are those its handler opens the trade screen for.
            bool clear=!strcmp(type,"Deal") && !strcmp(name,"ClearItems")
                && cl20LeaderNotTrade(leaderState) && !core->engine.response.active;
            // CL31: installed TradeLogic.lua:285,296-297 prepares the same UI scratch parties for a generous offer.
            bool parties=!strcmp(type,"Deal") && (!strcmp(name,"SetFromPlayer") || !strcmp(name,"SetToPlayer"))
                && (leaderState==DIPLO_UI_STATE_TRADE_AI_MAKES_OFFER || leaderState==DIPLO_UI_STATE_TRADE_AI_MAKES_GENEROUS_OFFER)
                && !core->engine.response.active;
            // CL25 (item 2): the client's snapshot reads outside a response transaction (the leader/reply window as returned).
            bool snapshot=!core->engine.response.active && cl25SnapshotRead(L,type,name);
            requireCore(cl8ReadAllowed(type,name) || cl10CacheRead(type,name) || opinion || spies || clear || parties || cl12CallbackRead(type,name) || snapshot || cl29LeaderRead(L,type,name),"CL8 operation refused while pending");
            if(spies) {
                requireCore(lua_gettop(L)==1,"CL12 espionage read requires only the pending recipient receiver");
                lua_getglobal(L,"Players");lua_rawgeti(L,-1,recipient);
                bool current=lua_rawequal(L,1,-1)!=0;lua_pop(L,2);
                requireCore(current,"CL12 espionage receiver must be the pending recipient");
            }
            if(clear || parties) {
                requireCore(lua_gettop(L)==(parties?2:1),"CL12 scratch operation has the wrong argument count");
                if(parties) requireCore(cl8Integer(L,2)==(!strcmp(name,"SetFromPlayer")?recipient:speaker),
                    "CL12 scratch parties must match the current message recipient and speaker");
                CvInterfacePtr<ICvDeal1> scratch(core->engine.ui.GetScratchDeal());
                core->context->GetScriptSystemUtility()->PushCvDealInstance(L,scratch.get());
                bool current=lua_rawequal(L,1,-1)!=0;lua_pop(L,1);
                requireCore(current,"CL12 scratch operation requires the UI scratch deal");
            }
            if(opinion) {
                requireCore((lua_gettop(L)==2 || lua_gettop(L)==3) && cl8Integer(L,2)==recipient
                    && (lua_gettop(L)==2 || lua_isboolean(L,3)),"CL11 opinion requires the pending target and optional boolean debug mode");
                lua_getglobal(L,"Players");lua_rawgeti(L,-1,speaker);
                bool current=lua_rawequal(L,1,-1)!=0;lua_pop(L,2);
                requireCore(current,"CL11 opinion receiver must be the pending speaker");
            }
        }
    } catch(const std::exception& error) {
        if(core && core->engine.response.active) core->engine.response.invalid=true;
        if(core && core->engine.choiceResponseActive) core->engine.choiceResponseInvalid=true;
        coreError=error.what(); failed=true;
    }
admitted:
    if(failed) return luaL_error(L,"%s",coreError.c_str());
    int count=lua_gettop(L);
    lua_pushvalue(L,lua_upvalueindex(2)); lua_insert(L,1);
    int previousReadScope=readScope?readScope(1):0;
    bool previousOpinion=core->engine.opinionRead;
    if(opinion) core->engine.opinionRead=true;
    int error=lua_pcall(L,count,LUA_MULTRET,0);
    core->engine.opinionRead=previousOpinion;
    if(readScope) readScope(previousReadScope); // Also restore after a protected Lua failure.
    if(error) {
        if(core && core->engine.choiceResponseActive) core->engine.choiceResponseInvalid=true;
        return lua_error(L);
    }
    cl8WrapTypes(L);
    return lua_gettop(L);
}
void cl8WrapTable(lua_State* L,int table,const char* type) {
    table=table<0?lua_gettop(L)+table+1:table;
    lua_pushnil(L);
    while(lua_next(L,table)) {
        if(lua_type(L,-2)==LUA_TSTRING && lua_iscfunction(L,-1) && lua_tocfunction(L,-1)!=cl8NativeCall) {
            const char* name=lua_tostring(L,-2);
            if(strncmp(name,"__",2)) {
                civ5core_handle* id=(civ5core_handle*)lua_newuserdata(L,sizeof(civ5core_handle)); *id=core->id;
                lua_pushvalue(L,-2); lua_pushstring(L,type); lua_pushstring(L,name); lua_pushcclosure(L,cl8NativeCall,4);
                lua_pushvalue(L,-3); lua_pushvalue(L,-2); lua_rawset(L,table); lua_pop(L,1);
            }
        }
        lua_pop(L,1);
    }
}
void cl8WrapTypes(lua_State* L) {
    lua_getglobal(L,"LuaTypes");
    if(lua_istable(L,-1)) {
        lua_pushnil(L);
        while(lua_next(L,-2)) {
            if(lua_istable(L,-1) && lua_type(L,-2)==LUA_TSTRING) cl8WrapTable(L,-1,lua_tostring(L,-2));
            lua_pop(L,1);
        }
    }
    lua_pop(L,1);
}
int cl8UiAnswer(lua_State* L) {
    bool failed=false;
    try {
        checkClientLua(bridgeHandle(L),L,true);
        requireCore(!core->engine.opinionRead,"CL11 UI answer refused during opinion callbacks");
        const char* name=lua_tostring(L,lua_upvalueindex(2));
        if(cl22ReplyWindow() && !core->engine.replyPending && core->engine.replyState>=0 && !strcmp(name,"RequestLeaveLeader")) {
            // CL22 (row 48): DiscussionDialog OnBack on the delivered reply leaves the leader view; no command.
            requireCore(lua_gettop(L)==0,"RequestLeaveLeader takes no arguments");
            cl22CloseReply("RequestLeaveLeader"); return 0;
        }
        requireCore(cl8Suspended() && g.diplomacyFrom>=0,"CL8 UI answer requires returned interactive diplomacy");
        if(!strcmp(name,"RequestLeaveLeader")) {
            if(cl8FollowupLeave()) return 0;
            requireCore(g.diplomacyState==DIPLO_UI_STATE_BLANK_DISCUSSION || g.diplomacyIntroduction
                || g.diplomacyState==DIPLO_UI_STATE_BLANK_DISCUSSION_MEAN_HUMAN,"leave cannot answer this pending decision");
            cl8Answer("diplomacy_choice",g.diplomacyState==DIPLO_UI_STATE_BLANK_DISCUSSION_MEAN_HUMAN?1:0);
        } else {
            requireCore(g.diplomacyState==DIPLO_UI_STATE_TRADE_AI_MAKES_OFFER
                || (!strcmp(name,"DoProposeDeal") && g.diplomacyState==DIPLO_UI_STATE_TRADE_AI_MAKES_GENEROUS_OFFER),
                "deal answer is not offered by this pending decision");
            cl8Answer("diplomacy_choice",!strcmp(name,"DoEqualizeDealWithHuman")?2:1);
        }
    } catch(const std::exception& error) {
        if(core && core->engine.response.active) core->engine.response.invalid=true;
        coreError=error.what(); failed=true;
    }
    if(failed) return luaL_error(L,"%s",coreError.c_str());
    return 0;
}
int cl8LeaderRoot(lua_State* L) {
    bool failed=false,value=false;
    try {
        checkClientLua(bridgeHandle(L),L,true);
        if(lua_toboolean(L,lua_upvalueindex(2))) {
            requireCore(!core->engine.opinionRead,"CL11 leader mutation refused during opinion callbacks");
            requireCore(lua_gettop(L)==1 && lua_isboolean(L,1),"SetLeaderHeadRootUp requires a boolean");
            core->engine.leaderRootUp=lua_toboolean(L,1)!=0;
        }
        value=core->engine.leaderRootUp;
    } catch(const std::exception& error) { coreError=error.what(); failed=true; }
    if(failed) return luaL_error(L,"%s",coreError.c_str());
    if(lua_toboolean(L,lua_upvalueindex(2))) return 0;
    lua_pushboolean(L,value); return 1;
}
int cl8InstallPending(lua_State* L) {
    const char* globals[]={"Game","Map","Fractal"};
    for(unsigned i=0;i<sizeof globals/sizeof *globals;++i) {
        lua_getglobal(L,globals[i]); if(lua_istable(L,-1)) cl8WrapTable(L,-1,globals[i]); lua_pop(L,1);
    }
    cl8WrapTypes(L);
    lua_getglobal(L,"UI");
    cl8InstallResponseUi(L);
    const char* answers[]={"RequestLeaveLeader","DoEqualizeDealWithHuman","DoProposeDeal"};
    for(unsigned i=0;i<sizeof answers/sizeof *answers;++i) {
        civ5core_handle* id=(civ5core_handle*)lua_newuserdata(L,sizeof(civ5core_handle)); *id=core->id;
        lua_pushstring(L,answers[i]); lua_pushcclosure(L,cl8UiAnswer,2); lua_setfield(L,-2,answers[i]);
    }
    for(int i=0;i<2;++i) {
        civ5core_handle* id=(civ5core_handle*)lua_newuserdata(L,sizeof(civ5core_handle)); *id=core->id;
        lua_pushboolean(L,i); lua_pushcclosure(L,cl8LeaderRoot,2); lua_setfield(L,-2,i?"SetLeaderHeadRootUp":"GetLeaderHeadRootUp");
    }
    return 0;
}
}

extern "C" int civ5core_lua_install_pending(civ5core_handle id,lua_State* L) {
    coreError.clear();
    try {
        checkClientLua(id,L); checkUi(id);
        requireCore(core->attached==L,"install pending surface on the attached root before contexts");
        if(core->engine.pendingLuaEnabled) return 1;
        if(lua_cpcall(L,cl8InstallPending,NULL)) {
            coreError=lua_tostring(L,-1)?lua_tostring(L,-1):"CL8 pending registration failed"; lua_pop(L,1); return 0;
        }
        core->engine.pendingLuaEnabled=true; return 1;
    } catch(const std::exception& error) { coreError=error.what(); return 0; }
}
extern "C" int civ5core_lua_dispatch_pending(civ5core_handle id,lua_State* L,int callback) {
    coreError.clear();
    try {
        checkClientLua(id,L,true);
        requireCore(!core->engine.opinionRead,"CL11 pending dispatch refused during opinion callbacks");
        requireCore(core->engine.pendingLuaEnabled && cl8Suspended(),"dispatch requires installed returned interactive diplomacy");
        requireCore(lua_isfunction(L,callback)!=0,"AILeaderMessage dispatcher must be a function");
        std::deque<Cl8LeaderMessage>& queue=core->engine.leaderMessages;
        if(cl22ReplyWindow()) {
            // CL22 (row 48): deliver the answered speaker's reply, one entry per dispatch; 0 once all are delivered.
            if(!core->engine.replyPending) return 0;
            requireCore(!queue.empty() && queue.front().player==core->engine.replyPlayer,"queued leader event is not the answered speaker's reply");
            core->engine.replyState=queue.front().state; --core->engine.replyPending;
        } else {
            if(queue.empty()) return 0;
            requireCore(queue.front().player==g.diplomacyFrom && queue.front().state==g.diplomacyState,"queued leader event is not the current pending decision");
        }
        Cl8LeaderMessage message=queue.front();
        queue.pop_front(); core->engine.leaderRootUp=true;
        lua_pushvalue(L,callback); lua_pushinteger(L,message.player); lua_pushinteger(L,message.state);
        lua_pushlstring(L,message.text.data(),message.text.size()); lua_pushinteger(L,message.animation); lua_pushinteger(L,message.data);
        if(lua_pcall(L,5,0,0)) {
            coreError=lua_tostring(L,-1)?lua_tostring(L,-1):"AILeaderMessage callback failed"; lua_pop(L,1); return -1;
        }
        return 1;
    } catch(const std::exception& error) { coreError=error.what(); return -1; }
}
extern "C" const char* civ5core_pending_lua_operations(civ5core_handle id) {
    coreError.clear();
    try {
        checkLoaded(id,true); requireCore(core->engine.pendingLuaEnabled,"pending surface not installed");
        coreJson="{\"callback_reads\":[\"Player.GetOpinionTable\",\"Player.GetEspionageSpies\",\"UI.HasMadeProposal\",\"UI.IsAIRequestingConcessions\"";
        for(unsigned i=0;i<sizeof cl12CallbackReads/sizeof *cl12CallbackReads;++i) {
            std::istringstream names(cl12CallbackReads[i].names);std::string name;
            while(names>>name) coreJson+=","+jstr(std::string(cl12CallbackReads[i].type)+"."+name);
        }
        coreJson+="],\"response_reads\":[\"UI.HasMadeProposal\",\"UI.IsAIRequestingConcessions\"],"
            "\"after_staged_clear\":\"Player.DoTradeScreenClosed, non-Deal reads/callback_reads and pure reads of the eagerly cleared scratch deal; Player.CanMajorBullyGold\"";
        coreJson+=",\"callback_effects\":[{\"operation\":\"Deal.ClearItems\",\"state\":12,\"receiver\":\"UI scratch\"},"
            "{\"operation\":\"Deal.SetFromPlayer\",\"state\":4,\"receiver\":\"UI scratch\",\"argument\":\"recipient\"},"
            "{\"operation\":\"Deal.SetToPlayer\",\"state\":4,\"receiver\":\"UI scratch\",\"argument\":\"speaker\"},"
            "{\"operation\":\"Deal.SetFromPlayer\",\"state\":41,\"receiver\":\"UI scratch\",\"argument\":\"recipient\"},"
            "{\"operation\":\"Deal.SetToPlayer\",\"state\":41,\"receiver\":\"UI scratch\",\"argument\":\"speaker\"}],\"reads\":[";
        for(unsigned i=0;i<sizeof cl8Reads/sizeof *cl8Reads;++i) {
            std::istringstream names(cl8Reads[i].names); std::string name;
            while(names>>name) { if(coreJson[coreJson.size()-1]!='[') coreJson+=","; coreJson+=jstr(std::string(cl8Reads[i].type)+"."+name); }
        }
        // CL25 (additive): the client's snapshot reads admitted in the leader/reply window outside a response (team-checked ones listed too).
        coreJson+="],\"decision_snapshot_reads\":[\"Game.GetActivePlayer\""+std::string(cl25SnapshotChecked);
        for(unsigned i=0;i<sizeof cl25SnapshotReads/sizeof *cl25SnapshotReads;++i) {
            std::istringstream names(cl25SnapshotReads[i].names);std::string name;
            while(names>>name) coreJson+=","+jstr(std::string(cl25SnapshotReads[i].type)+"."+name);
        }
        // CL29 (additive, row 78): the leader window's argument-checked branch reads.
        coreJson+="],\"cl29_leader_reads\":[";{std::istringstream names(cl29LeaderReadNames);std::string n;bool first=true;while(names>>n){coreJson+=(first?"":",")+jstr(n);first=false;}}
        coreJson+="],\"cache_reads\":[\"Player.GetTotalValueToMe\",\"Player.GetTotalValueToMeNormal\",\"Player.IsTradeItemValuedImpossible\",\"Deal.GetRenewDealMessage\",\"Player.GetUnhappinessForecast\",\"Game.SetAdvisorRecommenderCity\",\"Player.CanMajorBullyGold\",\"Player.GetMajorBullyValue\",\"Player.CanMajorStartProtection\",\"Player.CountAggressiveMilitaryScore\",\"Player.GetFriendshipChangePerTurnTimes100\"],\"answers\":[\"UI.RequestLeaveLeader\",\"Game.DoFromUIDiploEvent\",\"Player.DoTradeScreenClosed\",\"UI.DoProposeDeal\",\"UI.DoEqualizeDealWithHuman\",\"Deal.AddGoldTrade\",\"Deal.ChangeGoldTrade\",\"Deal.AddGoldPerTurnTrade\",\"Deal.ChangeGoldPerTurnTrade\",\"Deal.AddAllowEmbassy\",\"Deal.AddOpenBorders\",\"Deal.RemoveByType\"],\"ui\":[\"UI.GetScratchDeal\",\"UI.GetLeaderHeadRootUp\",\"UI.SetLeaderHeadRootUp\",\"UI.GetOfferTradeRepeatCount\"],\"response_only\":[\"Deal.ClearItems\",\"UI.SetOfferTradeRepeatCount(0)\",\"UI.RequestLeaveLeader after offer refusal\"],\"pregame_if_installed\":[\"PreGame.GetCivilization\",\"PreGame.GetCivilizationColor\",\"PreGame.GetCivilizationShortDescription\",\"PreGame.GetGameSpeed\",\"PreGame.GetLeaderName\",\"PreGame.IsInternetGame\",\"PreGame.IsMultiplayerGame\",\"PreGame.IsVictory\"],\"locale_if_installed\":[\"Locale.ConvertTextKey\",\"Locale.ToNumber\",\"Locale.ToUpper\",\"Locale.ToLower\"],\"mandatory_choice\":[\"Player.GetCityByID\",\"City.Plot\",\"UI.DoSelectCityAtPlot\",\"UI.IsCityScreenUp\"]}";
        return coreJson.c_str();
    } catch(const std::exception& error) { coreError=error.what(); return NULL; }
}
