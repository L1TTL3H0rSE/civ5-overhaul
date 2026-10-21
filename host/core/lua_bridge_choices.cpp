// CL9 original mandatory-choice calls. Raw mutators are never the fallback.
namespace {
const Cl8ReadList cl9Reads[]={
    {"Game"," IsDebugMode GetGameTurnYear IsNetworkMultiPlayer GetNumReligionsStillToFound GetAvailablePantheonBeliefs GetAvailableFounderBeliefs GetAvailableFollowerBeliefs GetAvailableEnhancerBeliefs GetAvailableBonusBeliefs GetAvailableReformationBeliefs GetReligionName GetBeliefsInReligion GetHolyCityForReligion GetMinimumFaithNextPantheon GetNumReligionsFounded GetBuildingClassCreatedCount GetProjectCreatedCount GetUnitClassCreatedCount GetNumActiveLeagues GetActiveLeague GetLeague GetNumFreePolicies GetNumYieldTypes GetVotesNeededForDiploVictory IsUnitedNationsActive GetGreatWorkTooltip GetGreatWorkType ScoreBelief "},
    {"Player"," GetCivilizationAdjectiveKey IsMyDiplomatVisitingThem IsTurnActive GetGoldTimes100 GetCapitalCity GetNumFreeTechs GetNumTechsToSteal GetCurrentResearch GetResearchCost GetResearchProgress GetResearchTurnsLeft CanResearch CanResearchForFree CanEverResearch GetNumFreePolicies GetNumFreeTenets GetNextPolicyCost GetJONSCulture CanAdoptPolicy CanUnlockPolicyBranch HasPolicy IsPolicyBranchUnlocked IsPolicyBranchFinished GetLateGamePolicyTree CanAdoptIdeology GetPublicOpinionPreferredIdeology GetPublicOpinionUnhappiness GetPublicOpinionType GetAnarchyNumTurns IsAnarchy GetFaith GetFaithTimes100 GetNumFreeGreatPeople GetNumFaithGreatPeople CanTrain HasCreatedPantheon HasCreatedReligion GetReligionCreatedByPlayer CanCreatePantheon GetBeliefInPantheon IsEventActive IsEventChoiceValid GetEventChoiceCooldown GetEndTurnBlockingType GetEndTurnBlockingNotificationIndex GetNumPolicyBranchesFinished GetNumPolicies GetTotalJONSCulturePerTurn GetScienceTimes100 GetLengthResearchQueue GetQueuePosition GetResearchProgressTimes100 GetOverflowResearchTimes100 GetAvailableTenets GetTenet GetNumPoliciesInBranch GetJONSCultureTimes100 GetTotalJONSCulturePerTurnTimes100 GetPublicOpinionTooltip GetPublicOpinionUnhappinessTooltip IsPolicyBlocked IsPolicyBranchBlocked GetDominantPolicyBranchForTitle GetOwnedReligion OwnsReligion IsTraitBonusReligiousBelief GetDisabledTooltip GetScaledEventChoiceValue GetCapitalUnhappinessMod GetCultureCityModifier GetCultureWonderMultiplier GetExtraBuildingHappinessFromPolicies GetPlayerBuildingClassHappiness GetTraitPopUnhappinessMod GetUnhappiness GetUnhappinessMod IsCapitalConnectedToCity IsCapitalIndustrialConnectedToCity IsCarnaval IsGPWLTKD IsHalfSpecialistUnhappiness MayNotAnnex CanRaze "},
    {"Team"," GetTeamTechs IsHasTech GetCurrentEra IsHasMet "},
    {"TeamTech"," HasTech GetResearchProgress GetResearchCost GetNumTechsKnown GetLastTechAcquired "},
    {"City"," GetCityUnhappinessBreakdown GetUnhappinessAggregated GetYieldRateTooltip GetYieldRateTimes100 GetProductionTurnsLeft GetUnitProductionTurnsLeft GetBuildingProductionTurnsLeft GetProjectProductionTurnsLeft Plot GetOwner IsPuppet IsRazing IsResistance GetProduction GetProductionNameKey GetProductionUnit GetProductionBuilding GetProductionProject GetProductionProcess GetProductionNeeded GetOrderQueueLength GetOrderFromQueue CanTrain CanConstruct CanCreate CanMaintain IsCanPurchase GetUnitPurchaseCost GetBuildingPurchaseCost IsCityEventChoiceValid GetDisabledTooltip GetScaledEventChoiceValue CanTrainTooltip CanConstructTooltip CanCreateTooltip GetPurchaseUnitTooltip GetPurchaseBuildingTooltip GetFaithPurchaseUnitTooltip GetFaithPurchaseBuildingTooltip GetProductionTimes100 GetOverflowProduction GetTotalOverflowProductionTimes100 GetFeatureProduction GetBuildingInvestment GetBaseYieldRateModifier GetFood GetFoodTurnsLeft GrowthThreshold GetLocalHappiness GetResistanceTurns GetRazingTurns GetDamage GetMaxHitPoints GetTeam GetNameKey GetNumCityPlots GetCityIndexPlot FoodConsumptionSpecialistTimes100 GetBuildingGreatWork GetBuildingYieldRateTimes100 GetBuyablePlotList GetCultureRateModifier GetEventGPPFromSpecialists GetFocusType GetGameTurnFounded GetJONSCultureStoredTimes100 GetJONSCultureThreshold GetNumForcedSpecialistsInBuilding GetNumForcedWorkingPlots GetNumFreeBuilding GetNumHiddenBuildings GetNumSpecialistsAllowedByBuilding GetNumSpecialistsInBuilding GetPlotsBoostedByBuilding GetReligionBuildingClassHappiness GetRemainingFreeSpecialists GetResourceDemanded GetSappedTurns GetSellBuildingRefund GetSpecialistCount GetSpecialistGreatPersonProgressTimes100 GetSpecialistRate GetSpecialistUpgradeThreshold GetSpecialistYield GetSpecialistYieldChange GetStrengthValue GetThemingBonus GetThemingTooltip GetTotalBaseBuildingMaintenance GetWeLoveTheKingDayCounter IsBuildingHidden IsBuildingSellable IsCanAddSpecialistToBuilding IsCapital IsForcedAvoidGrowth IsForcedWorkingPlot IsHasBuilding IsIgnoreCityForHappiness IsNoAutoAssignSpecialists IsNoOccupiedUnhappiness IsOccupied IsPlotBlockaded IsProductionAutomated IsProductionProcess IsThemingBonusPossible IsWorkingPlot IsBlockaded CanBuyPlotAt CanWork GetNumWorldWonders GetBuyPlotCost "},
    // CL15: GetWorkingCity, CityView UpdateWorkingHexesNow (CvPlot::getWorkingCity, a pure getter).
    {"Plot"," GetX GetY GetPlotCity GetOwner GetWorkingCity "},
    // CL18 (CL17 Q7): CityView's exit listener (CityView.lua:2765) reads the last selected unit's moves inside the
    // Library response; CvLuaUnit::lMovesLeft returns CvUnit::movesLeft(), a getter.
    {"Unit"," MovesLeft "},
    {"League"," IsMember CanVote CanPropose GetRemainingVotesForMember GetRemainingProposalsForMember GetActiveResolutions GetInactiveResolutions GetEnactProposals GetRepealProposals GetMemberDetails GetHostMember GetName GetResolutionDetails CanProposeEnact CanProposeRepeal GetChoicesForDecision GetTextForChoice GetSpentVotesForMember GetEnactProposalsOnHold GetRepealProposalsOnHold GetResolutionName IsInSession IsInSpecialSession GetTurnsUntilSession GetTurnsUntilVictorySession GetCurrentEffectsSummary CanChangeCustomName CanProposeEnactAnyChoice CalculateStartingVotesForMember "}
};
bool cl9ReadAllowed(const std::string& type,const char* name) {
    if(cl8ReadAllowed(type,name)) return true;
    for(unsigned i=0;i<sizeof cl9Reads/sizeof *cl9Reads;++i)
        if(type==cl9Reads[i].type && strstr(cl9Reads[i].names,(" "+std::string(name)+" ").c_str())) return true;
    return false;
}
bool cl9NativeAnswerName(const std::string& type,const char* name) {
    return (type=="Game" && !strcmp(name,"CityPushOrder"))
        || (type=="Player" && !strcmp(name,"DoEventChoice")) || (type=="City" && !strcmp(name,"DoCityEventChoice"));
}
std::string cl9Symbol(const char* table,int id) {
    Database::Results rows;
    requireCore(core->db.Execute(rows,(std::string("SELECT Type FROM ")+table+" WHERE ID=?").c_str())
        && rows.Bind(1,id) && rows.Step(),"choice registry ID is absent");
    const char* value=rows.GetText(0); requireCore(value && *value,"choice registry Type is absent");return value;
}
void cl9Player(lua_State* L,int index) { requireCore(cl8Integer(L,index)==core->player,"choice player is not the active human"); }
int cl9Bool(lua_State* L,int index) { requireCore(lua_isboolean(L,index)!=0,"choice argument must be boolean");return lua_toboolean(L,index)!=0; }
void cl9Stage(const char* type,int entity=-1,int x=-1,int y=-1,const std::string& symbol="-") {
    requireCore(cl9ChoiceWindow() && core->engine.choiceResponseActive,"choice requires an original handler transaction");
    requireCore(core->engine.choiceRequests.size()<256 && core->sequence<INT_MAX-256,"choice handler command bound exceeded");
    core->engine.choiceRequests.push_back("1 "+num(core->sequence+1+(int)core->engine.choiceRequests.size())+" "+num(CvInterfacePtr<ICvGame1>(core->context->GetGame())->GetGameTurn())
        +" human_active "+num(core->player)+" "+num(entity)+" "+type+" "+num(x)+" "+num(y)+" "+symbol);
}
int cl9City(lua_State* L,int index) {
    requireCore(lua_istable(L,index) && lua_getmetatable(L,index),"choice requires a native City");
    lua_getglobal(L,"LuaTypes");lua_getfield(L,-1,"City");bool valid=lua_rawequal(L,-1,-3)!=0;lua_pop(L,3);
    requireCore(valid,"choice requires the native City metatable");
    CvInterfacePtr<ICvCity1> city(core->context->GetScriptSystemUtility()->GetCvCityInstance(L,index,false));
    requireCore(city && city->GetOwner()==core->player,"choice city is absent or foreign");return city->GetID();
}
int cl9NativeAnswer(lua_State* L,const std::string& type,const char* name) {
    int count=lua_gettop(L);
    if(type=="Player") {
        requireCore(count==3,"DoEventChoice requires choice and explicit parent event");
        lua_getglobal(L,"Players");lua_rawgeti(L,-1,core->player);bool same=lua_rawequal(L,1,-1)!=0;lua_pop(L,2);
        requireCore(same,"event choice receiver is not the active human");cl9Stage("event_choice",-1,cl8Integer(L,3),cl8Integer(L,2));return 1;
    }
    int city=cl9City(L,1);
    if(type=="City") {
        requireCore(count==2,"DoCityEventChoice only supports ordinary city choice without spy arguments");
        int choice=cl8Integer(L,2),parent=-1,matches=0;typedef const char* (*Candidates)(int);
        Candidates candidates=(Candidates)GetProcAddress(core->module,"Civ5CL5CandidateTuples");requireCore(candidates!=NULL,"city event candidates unavailable");
        const char* value=candidates(core->player);requireCore(value!=NULL,"city event candidates unavailable");
        std::istringstream tuples(value);std::string kind,symbol;int entity,x,y;
        while(tuples>>kind>>entity>>x>>y>>symbol) if(kind=="city_event_choice" && entity==city && y==choice) {parent=x;++matches;}
        requireCore(matches==1,"city event choice requires exactly one current native parent");cl9Stage("city_event_choice",city,parent,choice);return 1;
    }
    requireCore(count==6,"CityPushOrder requires city,order,item,alt,shift,ctrl");int order=cl8Integer(L,2);
    requireCore(order>=0 && order<=3,"production order outside native range");const char* tables[]={"Units","Buildings","Projects","Processes"};
    cl9Stage("production_push",city,order,cl9Bool(L,4)+2*cl9Bool(L,5)+4*cl9Bool(L,6),cl9Symbol(tables[order],cl8Integer(L,3)));
    return 0;
}
const char* cl9NetworkNames[]={"SendResearch","SendUpdatePolicies","SendIdeologyChoice","SendChangeIdeology","SendFoundPantheon",
    "SendFoundReligion","SendEnhanceReligion","SendGreatPersonChoice","SendFaithGreatPersonChoice",
    "SendLeagueVoteEnact","SendLeagueVoteRepeal","SendLeagueVoteAbstain","SendLeagueProposeEnact","SendLeagueProposeRepeal"};
// CL15: CityView reads in the choice window: handleBuildOrder key state (client input snapshot) and
// the refresh's unit portrait / head-unit reads (presentation; no game state).
const char* cl9UiNames=" GetHeadSelectedCity DoSelectCityAtPlot IsCityScreenUp SetCityScreenUp IsPopupUp incTurnTimerSemaphore decTurnTimerSemaphore AltKeyDown ShiftKeyDown CtrlKeyDown GetUnitPortraitIcon GetUnitFlagIcon GetHeadSelectedUnit ClearSelectedCities GetLastSelectedUnit GetSelectedUnitID GetInterfaceMode CanSelectionListWork CanSelectionListFound LookAtSelectionPlot ";
// CL26 (C5u Q3): LookAtSelectionPlot is the camera (EUI CityView.lua:1190 after UI.SelectCity); the client records it, no game state.
// CL20: GetInterfaceMode (CP InGame.lua:926 OnActivePlayerTurnStart, Bombardment.lua:267 OnCityInfoDirty) and the selection-list
// queries (CP InGame.lua:1036/1049 OnUnitSelectionCleared, C5o Q11) are reads of the engine UI state in the returned choice.
// CL19: GetSelectedUnitID is read by EUI UnitPanel's ribbon refresh (UnitPanel.lua updateItem) in the delivered R129 frame (the CL4 selected unit).
int cl9UiCall(lua_State* L) {
    bool failed=false;
    try {
        checkClientLua(bridgeHandle(L),L,true);
        const char* name=lua_tostring(L,lua_upvalueindex(3));
        if(cl9ChoiceWindow()) {
            if(!strcmp(name,"ActivateNotification") || !strcmp(name,"RemoveNotification")) {
                requireCore(lua_gettop(L)==1,"notification action requires one lookup ID");
                cl9Stage(!strcmp(name,"ActivateNotification")?"notification_activate":"notification_dismiss",-1,cl8Integer(L,1));return 0;
            }
            // CL16: NotificationPanel UpdateCivListNow HasMadeProposal (active player, checked below) and the original
            // leave after an accepted answer (LeaderHeadRoot OnLeavingLeader:370, OnClose:361)
            // at the returned boundary. The engine already left (leaderRootUp false), so clearing it changes nothing.
            bool leave=(!strcmp(name,"HasMadeProposal") && cl15ChoiceIdle()) || !strcmp(name,"GetLeaderHeadRootUp") || (!strcmp(name,"SetLeaderHeadRootUp") && cl15ChoiceIdle()
                && lua_gettop(L)==1 && lua_isboolean(L,1) && !lua_toboolean(L,1) && !core->engine.leaderRootUp)
                // CL18 (CL17 Q7): the CityView exit listener's re-selection inside the answer; uiSelectUnit stages it.
                || (!strcmp(name,"SelectUnit") && core->engine.choiceResponseActive)
                // CL22 (row 48): the reply window's leader screen (LeaderHeadRoot root state) and, once the reply is
                // delivered, DiscussionDialog's BackButton leave; cl8UiAnswer/cl8LeaderRoot apply their own rules.
                || (cl22ReplyWindow() && (!strcmp(name,"GetLeaderHeadRootUp") || !strcmp(name,"SetLeaderHeadRootUp")
                    || (!strcmp(name,"RequestLeaveLeader") && !core->engine.replyPending && core->engine.replyState>=0)));
            requireCore(leave || strstr(cl9UiNames,(" "+std::string(name)+" ").c_str())!=NULL || cl29UiName(name),"CL9 UI operation refused during a mandatory human choice");
            requireCore(!core->engine.choiceResponseActive || strcmp(name,"DoSelectCityAtPlot"),"city selection must precede the answer handler");
        }
    } catch(const std::exception& error) {
        if(core && core->engine.choiceResponseActive) core->engine.choiceResponseInvalid=true;
        coreError=error.what();failed=true;
    }
    if(failed) return luaL_error(L,"%s",coreError.c_str());
    int count=lua_gettop(L);lua_pushvalue(L,lua_upvalueindex(2));lua_insert(L,1);
    if(lua_pcall(L,count,LUA_MULTRET,0)) {
        if(core && core->engine.choiceResponseActive) core->engine.choiceResponseInvalid=true;
        return lua_error(L);
    }
    cl8WrapTypes(L);return lua_gettop(L);
}
int cl9Network(lua_State* L) {
    bool failed=false;
    try {
        checkClientLua(bridgeHandle(L),L,true);
        requireCore(cl9ChoiceWindow() && core->engine.choiceResponseActive,"CL9 Network choice requires an original handler transaction");
        const char* name=lua_tostring(L,lua_upvalueindex(2));int count=lua_gettop(L);
        if(!strcmp(name,"SendResearch")) {
            requireCore(count==4,"SendResearch requires tech,free,steal,shift");int tech=cl8Integer(L,1);
            cl9Stage("research_choice",cl9Bool(L,4),cl8Integer(L,2),cl8Integer(L,3),tech==-1?"NO_TECH":cl9Symbol("Technologies",tech));
        } else if(!strcmp(name,"SendUpdatePolicies")) {
            requireCore(count==3 && cl9Bool(L,3),"SendUpdatePolicies requires id,isPolicy,true");bool policy=cl9Bool(L,2)!=0;
            cl9Stage(policy?"policy":"policy_branch",-1,-1,-1,cl9Symbol(policy?"Policies":"PolicyBranchTypes",cl8Integer(L,1)));
        } else if(!strcmp(name,"SendChangeIdeology")) {
            requireCore(count==0,"SendChangeIdeology takes no arguments");cl9Stage("ideology_switch");
        } else if(!strcmp(name,"SendIdeologyChoice")) {
            requireCore(count==2,"SendIdeologyChoice requires player,branch");cl9Player(L,1);
            cl9Stage("ideology_choice",-1,-1,-1,cl9Symbol("PolicyBranchTypes",cl8Integer(L,2)));
        } else if(!strcmp(name,"SendFoundPantheon")) {
            requireCore(count==2,"SendFoundPantheon requires player,belief");cl9Player(L,1);std::string symbol=cl9Symbol("Beliefs",cl8Integer(L,2));
            Database::Results row;requireCore(core->db.Execute(row,"SELECT Reformation FROM Beliefs WHERE Type=?") && row.Bind(1,symbol.c_str()) && row.Step(),"belief domain unavailable");
            cl9Stage(row.GetInt(0)?"reformation":"pantheon",-1,-1,-1,symbol);
        } else if(!strcmp(name,"SendFoundReligion") || !strcmp(name,"SendEnhanceReligion")) {
            bool founding=!strcmp(name,"SendFoundReligion");requireCore(count==(founding?9:7),"religion tuple arity differs");cl9Player(L,1);
            std::string beliefs=num(cl8Integer(L,4))+":"+num(cl8Integer(L,5));
            if(founding) {
                beliefs+=":"+num(cl8Integer(L,6))+":"+num(cl8Integer(L,7));
                if(!lua_isnil(L,3)) {
                    requireCore(lua_type(L,3)==LUA_TSTRING,"religion name must be string or nil");size_t size=0;const char* text=lua_tolstring(L,3,&size);
                    requireCore(size>0 && size<=127,"custom religion name length refused");beliefs+='@';const char* hex="0123456789ABCDEF";
                    for(size_t i=0;i<size;++i) {unsigned char byte=(unsigned char)text[i];beliefs+=hex[byte>>4];beliefs+=hex[byte&15];}
                }
            } else requireCore(lua_isnil(L,3),"enhancement does not rename the religion");
            cl9Stage(founding?"religion_found":"religion_enhance",cl8Integer(L,2),cl8Integer(L,founding?8:6),cl8Integer(L,founding?9:7),beliefs);
        } else if(!strcmp(name,"SendGreatPersonChoice") || !strcmp(name,"SendFaithGreatPersonChoice")) {
            requireCore(count==2,"great-person choice requires player,unit");cl9Player(L,1);
            cl9Stage(!strcmp(name,"SendGreatPersonChoice")?"great_person_choice":"faith_great_person_choice",-1,-1,-1,cl9Symbol("Units",cl8Integer(L,2)));
        } else if(!strcmp(name,"SendLeagueVoteAbstain")) {
            requireCore(count==3,"abstention requires league,player,votes");cl9Player(L,2);cl9Stage("league_vote_abstain",cl8Integer(L,1),-1,cl8Integer(L,3));
        } else if(!strcmp(name,"SendLeagueProposeEnact") || !strcmp(name,"SendLeagueProposeRepeal")) {
            bool enact=!strcmp(name,"SendLeagueProposeEnact");requireCore(count==(enact?4:3),"proposal tuple arity differs");cl9Player(L,3);
            int league=-1;requireCore(readOnlyScalar(core->engine.script.state(),"Game.GetActiveLeague():GetID()",league)
                && league==cl8Integer(L,1),"proposal league is not the active league");
            cl9Stage(enact?"league_enact":"league_repeal",-1,cl8Integer(L,2),enact?cl8Integer(L,4):-1);
        } else {
            requireCore(count==5,"vote requires league,proposal,player,votes,choice");cl9Player(L,3);
            cl9Stage(!strcmp(name,"SendLeagueVoteEnact")?"league_vote_enact":"league_vote_repeal",cl8Integer(L,1),cl8Integer(L,2),cl8Integer(L,4),num(cl8Integer(L,5)));
        }
    } catch(const std::exception& error) {if(core && core->engine.choiceResponseActive) core->engine.choiceResponseInvalid=true;coreError=error.what();failed=true;}
    if(failed) return luaL_error(L,"%s",coreError.c_str());return 0;
}
int cl9OtherNetwork(lua_State* L) {
    bool failed=false;
    try {
        checkClientLua(bridgeHandle(L),L,true);
        requireCore(!cl9ChoiceWindow(),"CL9 Network operation refused during a mandatory human choice");
    } catch(const std::exception& error) {
        if(core && core->engine.choiceResponseActive) core->engine.choiceResponseInvalid=true;
        coreError=error.what();failed=true;
    }
    if(failed) return luaL_error(L,"%s",coreError.c_str());
    int count=lua_gettop(L);lua_pushvalue(L,lua_upvalueindex(2));lua_insert(L,1);
    if(lua_pcall(L,count,LUA_MULTRET,0)) return lua_error(L);
    return lua_gettop(L);
}
// CL20 (C5o Q5): EUI CityView's enter listener (CityView.lua:2733-2736) -> city_update_citizens CITY -1 -1 -
// (ResponseUpdateCityCitizens). Staged inside a choice transaction; at the returned choice outside one and at idle it is
// one audited command, submitted at the call as the exe sends its net message at the call. Refused in other busy states.
int cl20UpdateCitizens(lua_State* L) {
    bool failed=false;
    try {
        checkClientLua(bridgeHandle(L),L,true);
        requireCore(lua_gettop(L)==1,"SendUpdateCityCitizens requires one city ID");
        int city=cl8Integer(L,1);
        CvInterfacePtr<ICvPlayer1> owner(CvInterfacePtr<ICvGame1>(core->context->GetGame())->GetPlayer((PlayerTypes)core->player));
        CvInterfacePtr<ICvCity1> native(owner->GetCity(city));
        requireCore(native.get()!=NULL,"SendUpdateCityCitizens requires a city of the active human");
        if(core->engine.choiceResponseActive) cl9Stage("city_update_citizens",city);
        else {
            requireCore(!core->busy || cl15ChoiceIdle(),"CL20 SendUpdateCityCitizens refused during native execution");
            requireCore(!core->engine.progressExecuting && !core->engine.hooks.executing,"CL20 SendUpdateCityCitizens refused in callbacks");
            std::string request="1 "+num(core->sequence+1)+" "+num(CvInterfacePtr<ICvGame1>(core->context->GetGame())->GetGameTurn())
                +" human_active "+num(core->player)+" "+num(city)+" city_update_citizens -1 -1 -";
            const char* reply=civ5core_submit(core->id,request.c_str());
            requireCore(reply!=NULL,coreError.c_str());
            requireCore(strstr(reply,"\"status\":\"ok\"")!=NULL,reply);
        }
    } catch(const std::exception& error) {
        if(core && core->engine.choiceResponseActive) core->engine.choiceResponseInvalid=true;
        coreError=error.what();failed=true;
    }
    if(failed) return luaL_error(L,"%s",coreError.c_str());
    return 0;
}
// CL26 (C5u Q3, row 60): UI.SelectCity(city), EUI CityView.lua:1187-1189 after handleBuildOrder in a CHOOSEPRODUCTION popup
// (the next own city with an empty queue). Inside a returned-choice response it is staged and applied only after the
// staged answer returns ok, as the shared city_select (DoSelectCityAtPlot's command: head-selected city, city screen,
// the native production prompt for an empty queue); elsewhere it is that command now. Own, non-puppet cities only.
int cl26SelectCity(lua_State* L) {
    bool failed=false,staged=false;int x=-1,y=-1;
    try {
        staged=cl9ChoiceWindow() && core->engine.choiceResponseActive;
        checkClientLua(bridgeHandle(L),L,true);
        requireCore(lua_gettop(L)==1,"SelectCity requires one native City");int id=cl9City(L,1);
        CvInterfacePtr<ICvCity1> city(CvInterfacePtr<ICvPlayer1>(CvInterfacePtr<ICvGame1>(core->context->GetGame())->GetPlayer((PlayerTypes)core->player))->GetCity(id));
        requireCore(city && !city->IsPuppet(),"SelectCity requires an own, non-puppet city");x=city->GetX();y=city->GetY();
        if(staged) {requireCore(core->engine.choiceSelectCity<0,"SelectCity is staged once per choice response");core->engine.choiceSelectCity=id;}
    } catch(const std::exception& error) {
        if(staged && core) core->engine.choiceResponseInvalid=true;
        coreError=error.what();failed=true;
    }
    if(failed) return luaL_error(L,"%s",coreError.c_str());
    if(staged) return 0;
    const char* reply=civ5core_ui_select_city_at_plot(bridgeHandle(L),x,y);
    if(!reply) return luaL_error(L,"%s",coreError.c_str());
    if(!strstr(reply,"\"status\":\"ok\"")) return luaL_error(L,"%s",reply);
    return 0;
}
int cl9InstallChoices(lua_State* L) {
    lua_getglobal(L,"UI");if(!lua_istable(L,-1)) return luaL_error(L,"CL9 requires the native UI table");
    lua_pushnil(L);
    while(lua_next(L,-2)) {
        if(lua_type(L,-2)==LUA_TSTRING && lua_iscfunction(L,-1)) {
            civ5core_handle* id=(civ5core_handle*)lua_newuserdata(L,sizeof *id);*id=core->id;
            lua_pushvalue(L,-2);lua_pushvalue(L,-4);lua_pushcclosure(L,cl9UiCall,3);
            lua_pushvalue(L,-3);lua_pushvalue(L,-2);lua_rawset(L,-6);lua_pop(L,1);
        }
        lua_pop(L,1);
    }
    uiMethod(L,"SelectCity",cl26SelectCity);  // CL26: replaces the client's provider-less entry (C4-NATIVEUI-10)
    lua_pop(L,1);
    lua_getglobal(L,"Network");if(lua_isnil(L,-1)) {lua_pop(L,1);lua_newtable(L);lua_pushvalue(L,-1);lua_setglobal(L,"Network");}
    if(!lua_istable(L,-1)) return luaL_error(L,"Network must be a table");
    // Preserve caller providers outside the choice window, but do not let an
    // already installed Network method bypass the explicit pending answer list.
    lua_pushnil(L);
    while(lua_next(L,-2)) {
        if(lua_type(L,-2)==LUA_TSTRING && lua_isfunction(L,-1)) {
            civ5core_handle* id=(civ5core_handle*)lua_newuserdata(L,sizeof *id);*id=core->id;
            lua_pushvalue(L,-2);lua_pushcclosure(L,cl9OtherNetwork,2);
            lua_pushvalue(L,-3);lua_pushvalue(L,-2);lua_rawset(L,-6);lua_pop(L,1);
        }
        lua_pop(L,1);
    }
    for(unsigned i=0;i<sizeof cl9NetworkNames/sizeof *cl9NetworkNames;++i) {
        civ5core_handle* id=(civ5core_handle*)lua_newuserdata(L,sizeof *id);*id=core->id;
        lua_pushstring(L,cl9NetworkNames[i]);lua_pushcclosure(L,cl9Network,2);lua_setfield(L,-2,cl9NetworkNames[i]);
    }
    cl29InstallNetwork(L);  // CL29: the blocking windows' Network answers (staged in the window, the caller's provider outside)
    civ5core_handle* citizens=(civ5core_handle*)lua_newuserdata(L,sizeof *citizens);*citizens=core->id;
    lua_pushcclosure(L,cl20UpdateCitizens,1);lua_setfield(L,-2,"SendUpdateCityCitizens");
    return 0;
}
}
extern "C" int civ5core_lua_install_choices(civ5core_handle id,lua_State* L) {
    coreError.clear();
    try {
        checkClientLua(id,L);checkHudUi(id);requireCore(core->attached==L && core->engine.pendingLuaEnabled,"CL9 choices require the CL8 guarded attached root");
        if(core->engine.choiceLuaEnabled) return 1;
        requireCore(GetProcAddress(core->module,"Civ5CL9ReadOnlyYieldCache")!=NULL,"CL9 read-cache patch is absent");
        if(lua_cpcall(L,cl9InstallChoices,NULL)) {coreError=lua_tostring(L,-1)?lua_tostring(L,-1):"choice registration failed";lua_pop(L,1);return 0;}
        core->engine.choiceLuaEnabled=true;return 1;
    } catch(const std::exception& error) {coreError=error.what();return 0;}
}
// exact>0 (CL15 pending_response in a returned mandatory choice): the handler must stage
// exactly that many original answer calls; otherwise nothing is submitted.
const char* cl9ChoiceResponse(civ5core_handle id,lua_State* L,int callback,size_t exact) {
    coreError.clear();bool entered=false;
    try {
        checkClientLua(id,L,true);requireCore(cl9ChoiceWindow(),"choice response requires returned mandatory choice");
        if(core->engine.choiceResponseActive) core->engine.choiceResponseInvalid=true;
        requireCore(!core->engine.choiceResponseActive && !core->engine.response.active,"nested choice response refused");
        requireCore(lua_isfunction(L,callback)!=0,"choice callback must be a function");
        core->engine.choiceResponseActive=true;core->engine.choiceResponseInvalid=false;core->engine.choiceClearCities=false;core->engine.choiceSelectPlayer=core->engine.choiceSelectUnit=core->engine.choiceSelectCity=-1;core->engine.choiceRequests.clear();cl29ChooseProductionCity=-1;entered=true;
        lua_pushvalue(L,callback);
        if(lua_pcall(L,0,0,0)) {std::string error=lua_tostring(L,-1)?lua_tostring(L,-1):"choice handler failed";lua_pop(L,1);throw std::runtime_error(error);}
        requireCore(!core->engine.choiceResponseInvalid && !core->engine.choiceRequests.empty(),"choice response was refused or did not select an answer");
        requireCore(!exact || core->engine.choiceRequests.size()==exact,"a pending response may submit exactly one command");
        std::vector<std::string> requests;requests.swap(core->engine.choiceRequests);
        core->engine.choiceResponseActive=false;entered=false;
        // Congress and multi-reward handlers make several original calls. Each call is
        // one audited command, in order; a refusal stops the remaining sequence.
        std::string replies="[",last;size_t submitted=0;
        for(size_t i=0;i<requests.size();++i) {
            int sequence=core->sequence;const char* reply=civ5core_submit(id,requests[i].c_str());
            requireCore(reply && core->sequence==sequence+1,"choice call did not submit exactly once");last=reply;
            if(submitted++) replies+=',';replies+="{\"request\":"+jstr(requests[i])+",\"reply\":"+last+"}";
            if(last.find("\"status\":\"ok\"")==std::string::npos) break;
        }
        // CL17: the staged ClearSelectedCities follows an accepted answer only.
        bool clear=core->engine.choiceClearCities;core->engine.choiceClearCities=false;
        if(clear && last.find("\"status\":\"ok\"")!=std::string::npos) core->engine.ui.clearSelectedCities();
        // CL18 (CL17 Q7): so does the CityView exit listener's re-selection of the last unit (CityView.lua:2762-2767).
        int selectPlayer=core->engine.choiceSelectPlayer,selectUnit=core->engine.choiceSelectUnit;core->engine.choiceSelectPlayer=core->engine.choiceSelectUnit=-1;
        if(selectUnit>=0 && last.find("\"status\":\"ok\"")!=std::string::npos) {
            CvInterfacePtr<ICvPlayer1> owner(CvInterfacePtr<ICvGame1>(core->context->GetGame())->GetPlayer((PlayerTypes)selectPlayer));
            CvInterfacePtr<ICvUnit1> unit(owner->GetUnit(selectUnit));
            if(unit && !unit->IsDelayedDeathExported()) {
                // CL19: the listener passes the unit alone (bClear false, C5P-SELECT-03).
                core->engine.ui.selectKeepList=true;core->engine.ui.selectUnit(unit.get(),true,false,false);core->engine.ui.selectKeepList=false;
                requireCore(g.status!="fail",g.errMsg.c_str());}
        }
        // CL26 (C5u Q3): the staged UI.SelectCity follows an accepted answer only, as one more audited city_select.
        int selectCity=core->engine.choiceSelectCity;core->engine.choiceSelectCity=-1;
        if(selectCity>=0 && last.find("\"status\":\"ok\"")!=std::string::npos) {
            CvInterfacePtr<ICvCity1> city(CvInterfacePtr<ICvPlayer1>(CvInterfacePtr<ICvGame1>(core->context->GetGame())->GetPlayer((PlayerTypes)core->player))->GetCity(selectCity));
            const char* reply=city?civ5core_ui_select_city_at_plot(id,city->GetX(),city->GetY()):NULL;
            replies+=std::string(submitted?",":"")+"{\"request\":\"UI.SelectCity "+num(selectCity)+"\",\"reply\":"+(reply?std::string(reply):"{\"status\":\"refused\",\"error\":"+jstr(city?coreError:"city absent")+"}")+"}";
        }
        cl29AfterResponse(last.find("\"status\":\"ok\"")!=std::string::npos,replies,submitted>0 || selectCity>=0);
        replies+=']';requireCore(!last.empty() && last[last.size()-1]=='}',"invalid choice command response");
        coreJson=last.substr(0,last.size()-1)+",\"choice_commands\":"+replies+",\"unsubmitted\":"+num((int)(requests.size()-submitted))+"}";return coreJson.c_str();
    } catch(const std::exception& error) {
        if(entered) {core->engine.choiceResponseActive=false;core->engine.choiceRequests.clear();}
        if(core) {core->engine.choiceClearCities=false;core->engine.choiceSelectPlayer=core->engine.choiceSelectUnit=core->engine.choiceSelectCity=-1;}
        coreError=error.what();return NULL;
    }
}
extern "C" const char* civ5core_lua_choice_response(civ5core_handle id,lua_State* L,int callback) {
    return cl9ChoiceResponse(id,L,callback,0);
}
// CL15: civ5core_lua_pending_response during a returned mandatory choice. The original handler
// (NotificationPanel GenericLeftClick, CityView handleBuildOrder) runs as a CL9 choice transaction
// that stages exactly one original answer call; 1 = submitted and accepted.
int cl15PendingChoice(civ5core_handle id,lua_State* L,int callback) {
    const char* reply=cl9ChoiceResponse(id,L,callback,1);
    if(!reply) return 0;
    if(!strstr(reply,"\"status\":\"ok\"")) {coreError=reply;return 0;}
    return 1;
}
extern "C" const char* civ5core_choice_lua_operations(civ5core_handle id) {
    coreError.clear();
    try {
        checkLoaded(id,true);requireCore(core->engine.choiceLuaEnabled,"CL9 choices not installed");coreJson="{\"reads\":[";
        for(int group=0;group<2;++group) {
            const Cl8ReadList* rows=group?cl9Reads:cl8Reads;unsigned count=group?sizeof cl9Reads/sizeof *cl9Reads:sizeof cl8Reads/sizeof *cl8Reads;
            for(unsigned i=0;i<count;++i) {std::istringstream names(rows[i].names);std::string name;
                while(names>>name) {if(coreJson[coreJson.size()-1]!='[') coreJson+=',';coreJson+=jstr(std::string(rows[i].type)+"."+name);}
            }
        }
        coreJson+="],\"cache_reads\":[\"Player.GetTotalValueToMe\",\"Player.GetTotalValueToMeNormal\",\"Player.IsTradeItemValuedImpossible\",\"Deal.GetRenewDealMessage\",\"Player.GetUnhappinessForecast\",\"Game.SetAdvisorRecommenderCity\",\"Player.CanMajorBullyGold\",\"Player.GetMajorBullyValue\",\"Player.CanMajorStartProtection\",\"Player.CountAggressiveMilitaryScore\",\"Player.GetFriendshipChangePerTurnTimes100\"],\"answers\":[\"Game.CityPushOrder\",\"Player.DoEventChoice\",\"City.DoCityEventChoice\",\"UI.ActivateNotification\",\"UI.RemoveNotification\"";
        for(unsigned i=0;i<sizeof cl9NetworkNames/sizeof *cl9NetworkNames;++i) coreJson+=","+jstr(std::string("Network.")+cl9NetworkNames[i]);
        coreJson+=",\"Network.SendUpdateCityCitizens\"";
        coreJson+="],\"ui\":[\"UI.GetHeadSelectedCity\",\"UI.DoSelectCityAtPlot\",\"UI.IsCityScreenUp\",\"UI.SetCityScreenUp\",\"UI.IsPopupUp\",\"UI.incTurnTimerSemaphore\",\"UI.decTurnTimerSemaphore\",\"UI.SelectCity\",\"UI.LookAtSelectionPlot\"],\"optional\":[\"Locale.ConvertTextKey\",\"Locale.ToNumber\",\"Locale.ToUpper\",\"Locale.ToLower\",\"PreGame.GetCivilization\",\"PreGame.GetCivilizationColor\",\"PreGame.GetCivilizationShortDescription\",\"PreGame.GetGameSpeed\",\"PreGame.GetLeaderName\",\"PreGame.IsInternetGame\",\"PreGame.IsMultiplayerGame\",\"PreGame.IsVictory\"]";
        // CL18 (additive): the reads cl16WindowRead admits in the returned choice outside a transaction (CL16/CL17),
        // listed so refusal inventories know them; the receiver/argument-checked ones refuse other forms.
        coreJson+=",\"window_reads\":[\"Player.GetEspionageSpies\",\"Game.IsUnitRecommended\",\"Game.IsBuildingRecommended\",\"Game.IsProjectRecommended\",\"Player.GetCivilizationBuilding\",\"Game.AnyoneHasWonder\",\"Player.GetSpecificUnitType\",\"Plot.IsVisibleEnemyUnit\",\"Player.GetUnitProductionNeeded\",\"City.GetUnitProductionNeeded\",\"Player.GetUnitUpgradeCost\"";
        // CL25: IsWorldWonderClass (BuildingClasses IDs); CL26: the tooltip production reads (Buildings / BuildingClasses IDs); CL27: the yield/national-population reads (Buildings / Yields IDs); CL30: HasReachedEra (any int32, a comparison); and the client's snapshot reads (cl25SnapshotRead; the team-checked ones).
        coreJson+=",\"Game.IsWorldWonderClass\",\"Player.GetNumTimesAccomplishmentCompleted\",\"Player.GetBuildingProductionNeeded\",\"City.GetBuildingProductionNeeded\",\"Player.GetBuildingClassCount\",\"Player.GetBuildingClassMaking\",\"Game.GetBuildingYieldChange\",\"Game.GetBuildingYieldModifier\",\"Player.GetScalingNationalPopulationRequired\",\"Player.HasReachedEra\""+std::string(cl25SnapshotChecked);
        for(int group=0;group<3;++group) {
            const Cl8ReadList* rows=group==2?cl25SnapshotReads:group?cl16WindowReads:cl12CallbackReads;
            unsigned count=group==2?sizeof cl25SnapshotReads/sizeof *cl25SnapshotReads:group?sizeof cl16WindowReads/sizeof *cl16WindowReads:sizeof cl12CallbackReads/sizeof *cl12CallbackReads;
            for(unsigned i=0;i<count;++i) {std::istringstream names(rows[i].names);std::string name;
                while(names>>name) coreJson+=","+jstr(std::string(rows[i].type)+"."+name);
            }
        }
        // CL29 (additive, rows 70-77): the blocking popups' reads (idle and inside the answer) and their staged answers.
        cl29ChoiceOperations(coreJson);
        coreJson+="],\"window_writes\":[\"Player.SetReplayDataValue\"]}";return coreJson.c_str();
    } catch(const std::exception& error) {coreError=error.what();return NULL;}
}
