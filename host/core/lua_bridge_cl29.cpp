// CL29 (decision 163, project rows 70-78 of CL28): providers for the blocking long-game windows. Reads are the popups' own
// const getters, argument-checked where VP indexes with the argument unchecked; mutations are only the native command of
// the returned decision, staged inside the original handler's transaction (CL9) like UI.SelectCity in row 60.
namespace {
bool cl29Integer(lua_State* L,int index,double low,double high) {
    if(lua_type(L,index)!=LUA_TNUMBER) return false;
    double n=lua_tonumber(L,index);
    return n>=low && n<high && n==(int)n;
}
bool cl29Native(lua_State* L,int index,const char* type) {
    if(!lua_istable(L,index) || !lua_getmetatable(L,index)) return false;
    lua_getglobal(L,"LuaTypes");lua_getfield(L,-1,type);bool same=lua_rawequal(L,-1,-3)!=0;lua_pop(L,3);
    return same;
}
// CL30 (state30-01, T141): CvPlayerEspionage::GetSpyByID / GetNumTurnsSpyActiveMissionsBlocked / GetNetworkPointsStored carry a
// PRECONDITION on the spy index (fatal in this build) before their bounds return -> the index must be one of the owner's spies:
// 0 <= spy < Player.GetNumSpies(), read through the unwrapped native (the window wrapper's upvalue 2).
bool cl30OwnSpy(lua_State* L,int owner,int index) {
    if(!cl29Integer(L,index,0,INT_MAX)) return false;
    const int spy=(int)lua_tonumber(L,index);
    lua_getglobal(L,"Players");lua_rawgeti(L,-1,owner);
    if(!lua_istable(L,-1)) {lua_pop(L,2);return false;}
    lua_getfield(L,-1,"GetNumSpies");
    if(lua_tocfunction(L,-1)==cl8NativeCall) {lua_getupvalue(L,-1,2);lua_remove(L,-2);}
    lua_pushvalue(L,-2);
    if(!lua_isfunction(L,-2) || lua_pcall(L,1,1,0)) {lua_pop(L,3);return false;}
    const bool own=lua_type(L,-1)==LUA_TNUMBER && spy<lua_tonumber(L,-1);
    lua_pop(L,3);return own;
}
bool cl29Is(const char* type,const char* name,const char* wantType,const char* names) {
    return !strcmp(type,wantType) && strstr(names,(" "+std::string(name)+" ").c_str())!=NULL;
}
// Rows 70-77: the blocking popups' reads in the returned mandatory choice (as delivered and inside the answer).
// CL31 (rows 80-82, 84): the informational windows' reads (CL28 gaps: EUI NotificationPanel, CityStateDiploPopup, DeclareWarPopup,
// NotificationLogPopup, WhosWinningPopup), measured in the returned choice and inside the answer (host/cl31_probe/cl29.py INFO).
// CvMinorCivAI / CvDiplomacyAI per-major getters index MAX_MAJOR_CIVS arrays with the argument unchecked -> a major slot;
// quest getters take a MinorCivQuestTypes value (38 types, CvMinorCivAI.h); CvNotifications index getters compute
// (begin + index) % MaxNotifications (a negative index reads outside) -> 0 <= index < Player.GetNumNotifications().
bool cl31Below(lua_State* L,const char* count,int index) {
    if(!cl29Integer(L,index,0,INT_MAX)) return false;
    const int value=(int)lua_tonumber(L,index);
    lua_getfield(L,1,count);
    if(lua_tocfunction(L,-1)==cl8NativeCall) {lua_getupvalue(L,-1,2);lua_remove(L,-2);}
    lua_pushvalue(L,1);
    if(!lua_isfunction(L,-2) || lua_pcall(L,1,1,0)) {lua_pop(L,1);return false;}
    const bool below=lua_type(L,-1)==LUA_TNUMBER && value<lua_tonumber(L,-1);
    lua_pop(L,1);return below;
}
bool cl31InfoRead(lua_State* L,const char* type,const char* name) {
    const int top=lua_gettop(L);
    const bool major=top>=2 && cl29Integer(L,2,0,MAX_MAJOR_CIVS);
    if(cl29Is(type,name,"Player"," CanMajorWithdrawProtection GetTurnLastPledgedProtectionByMajor CanMajorBuyout CanMajorGiftTileImprovement CanMajorMarry GetBuyoutCost GetGiftTileImprovementCost GetIncomingUnitCountdown GetMajorBullyAnnexDetails GetMajorBullyGoldDetails GetMajorBullyUnitDetails GetMarriageCost GetPledgeProtectionInvalidReason GetRestingPointChange IsMinorCivUnitSpawningDisabled IsProtectedByMajor GetDoFCounter GetDenouncedPlayerCounter IsMinorWarQuestWithMajorActive "))
        return top==2 && major;
    // GetActiveQuestForPlayer(major) is VP's IsMinorCivActiveQuestForPlayer reading the quest type from the absent argument 3 (0).
    if(!strcmp(type,"Player") && !strcmp(name,"GetActiveQuestForPlayer")) return top==2 && major;
    if(cl29Is(type,name,"Player"," IsMinorCivActiveQuestForPlayer GetQuestData2 ")) return top==3 && major && cl29Integer(L,3,0,38);
    if(!strcmp(type,"Player") && !strcmp(name,"CanMajorBullyUnit")) return major && (top==2 || (top==3 && cl29Integer(L,3,INT_MIN,INT_MAX)));
    if(!strcmp(type,"Player") && !strcmp(name,"GetMinorCivBullyGoldAmount")) return major && (top==2 || (top==3 && lua_isboolean(L,3)));
    if(!strcmp(type,"Player") && !strcmp(name,"GetFriendshipFromGoldGift")) return top==3 && major && cl29Integer(L,3,0,INT_MAX);
    if(!strcmp(type,"Player") && !strcmp(name,"GetFriendshipFromUnitGift")) return top==4 && major && lua_isboolean(L,3) && lua_isboolean(L,4);
    if(cl29Is(type,name,"Player"," GetMinorCivType GetAlliedTurns GetMinorCivTrait GetPersonality IsAbleToAnnexCityStates IsBullyAnnex IsDiplomaticMarriage GetScoreFromCities GetScoreFromPopulation GetScoreFromLand GetScoreFromWonders GetScoreFromTechs GetScoreFromFutureTech GetScoreFromVassals GetScoreFromMinorAllies GetScoreFromMilitarySize GetScoreFromReligion GetScoreFromPolicies GetScoreFromGreatWorks IsConnected IsPotentiallyAlive GetCivilizationDescriptionKey GetTradeRoutes GetTradeRoutesToYou GetNumNotifications "))
        return top==1;
    // IsPeaceBlocked(team) -> a team slot; IsHasDefensivePactWithPlayer(player): GET_PLAYER unchecked -> a player slot.
    if(!strcmp(type,"Player") && !strcmp(name,"IsPeaceBlocked")) return top==2 && cl29Integer(L,2,0,MAX_TEAMS);
    if(!strcmp(type,"Player") && !strcmp(name,"IsHasDefensivePactWithPlayer")) return top==2 && cl29Integer(L,2,0,MAX_PLAYERS);
    if(cl29Is(type,name,"Player"," GetNotificationStr GetNotificationIndex GetNotificationTurn GetNotificationDismissed ")) return top==2 && cl31Below(L,"GetNumNotifications",2);
    if(!strcmp(type,"Player") && !strcmp(name,"IsInstantYieldNotificationDisabled")) return top==2 && cl29Integer(L,2,0,NUM_INSTANT_YIELD_TYPES);
    if(cl29Is(type,name,"Team"," GetNameKey IsMinorCiv ")) return top==1;
    if(cl29Is(type,name,"Team"," IsOpenBordersTradingAllowedWithTeam GetNumTurnsLockedIntoWar ")) return top==2 && cl29Integer(L,2,0,MAX_TEAMS);
    if(cl29Is(type,name,"Plot"," GetTeam IsCity GetNumResource ")) return top==1;
    if(!strcmp(type,"Map") && !strcmp(name,"GetPlotXY")) return top==4 && cl29Integer(L,1,INT_MIN,INT_MAX) && cl29Integer(L,2,INT_MIN,INT_MAX) && cl29Integer(L,3,-64,64) && cl29Integer(L,4,-64,64);
    if(cl29Is(type,name,"Game"," GetRelationshipDuration GetNumWorldWonders ")) return top==0;
    return false;
}
bool cl29ChoiceRead(lua_State* L,const char* type,const char* name) {
    const int top=lua_gettop(L);
    // Row 70 LeagueOverview.lua:1039 IsProcessingMessages (gDLL getter); row 79 CP TechPanel GetObserverUIOverridePlayer.
    if(cl29Is(type,name,"Game"," IsProcessingMessages GetObserverUIOverridePlayer ")) return top==0;
    // Row 72 ChooseArchaeologyPopup.lua:116 GetArtifactName(plot): CultureHelpers::GetArtifact dereferences the plot and, for a
    // plot without an archaeological record, writes one (AddArchaeologicalRecord) -> a native Plot whose record exists (the dig
    // plot). Its pick is SQL Random() over GreatWorks, not the game RNG.
    if(!strcmp(type,"Game") && !strcmp(name,"GetArtifactName")) {
        if(top!=1 || !cl29Native(L,1,"Plot")) return false;
        lua_getfield(L,1,"GetArchaeologyArtifactType");lua_pushvalue(L,1);
        if(lua_pcall(L,1,1,0)) {lua_pop(L,1);return false;}
        bool record=lua_type(L,-1)==LUA_TNUMBER && lua_tonumber(L,-1)>=0;lua_pop(L,1);return record;
    }
    // Row 72 (CvPlayerCulture getters), row 75 (CvPlayerTraits getters): receiver only.
    if(cl29Is(type,name,"Player"," GetNextDigCompletePlot GetWrittenArtifactCulture GetNumMayaBoosts IsFreeMayaGreatPersonChoice IsProphetValid ")) return top==1;
    // Row 72 :97-98 HasAvailableGreatWorkSlot(slot) -> a GreatWorkSlots ID; row 75 ChooseMayaBonus.lua:42 GetUnitBaktun(unit) -> a Units ID.
    if(!strcmp(type,"Player") && !strcmp(name,"HasAvailableGreatWorkSlot")) return top==2 && cl24TableId(L,2,"GreatWorkSlots");
    if(!strcmp(type,"Player") && !strcmp(name,"GetUnitBaktun")) return top==2 && cl24TableId(L,2,"Units");
    // Row 71 PuppetCityPopup.lua:56/72: (owner, city, [isCapital | active player], [to player]); GET_PLAYER(owner) unchecked
    // -> a civ slot; the city must be native; the optional receiver argument 5 is NO_PLAYER or a civ slot.
    if(!strcmp(type,"Player") && (!strcmp(name,"GetLiberationPreviewString") || !strcmp(name,"GetWarmongerPreviewString"))) {
        if(top<3 || top>5 || !cl29Integer(L,2,0,MAX_CIV_PLAYERS) || !cl29Native(L,3,"City")) return false;
        if(top>=4 && !lua_isboolean(L,4) && !lua_isnil(L,4) && !cl29Integer(L,4,-1,MAX_CIV_PLAYERS)) return false;
        return top<5 || lua_isnil(L,5) || cl29Integer(L,5,-1,MAX_CIV_PLAYERS);
    }
    if(!strcmp(type,"City") && !strcmp(name,"GetPreviousOwner")) return top==1;
    // Row 72: CvPlot archaeological-record getters and HasWrittenArtifact.
    if(cl29Is(type,name,"Plot"," GetArchaeologyArtifactEra GetArchaeologyArtifactPlayer1 GetArchaeologyArtifactPlayer2 GetArchaeologyArtifactType GetArchaeologyArtifactWork HasWrittenArtifact ")) return top==1;
    // Row 74 CP EspionageChoicePopup: IsCityEventChoiceValidEspionage(choice, event, spy, spyOwner) -> GET_PLAYER(spyOwner)
    // unchecked (a civ slot), the choice/event looked up by ID (table rows; event -1 = find the parent), the spy by a
    // bounds-checked GetSpyByID; GetEspionageValues(event, spy) likewise (event -1 = none).
    // CL30: the spy must be one of the spy owner's (receiver's) spies (cl30OwnSpy); with event -1 GetEspionageValues reads no spy.
    if(!strcmp(type,"City") && !strcmp(name,"IsCityEventChoiceValidEspionage"))
        return top==5 && cl24TableId(L,2,"CityEventChoices") && (cl29Integer(L,3,-1,0) || cl24TableId(L,3,"CityEvents"))
            && cl29Integer(L,5,0,MAX_CIV_PLAYERS) && cl30OwnSpy(L,(int)lua_tonumber(L,5),4);
    if(!strcmp(type,"Player") && !strcmp(name,"GetEspionageValues")) {
        if(top!=3 || !cl29Integer(L,3,-1,INT_MAX)) return false;
        if(cl29Integer(L,2,-1,0)) return true;
        if(!cl24TableId(L,2,"CityEvents")) return false;
        lua_getfield(L,1,"GetID");
        if(lua_tocfunction(L,-1)==cl8NativeCall) {lua_getupvalue(L,-1,2);lua_remove(L,-2);}
        lua_pushvalue(L,1);
        if(lua_pcall(L,1,1,0)) {lua_pop(L,1);return false;}
        const int owner=lua_type(L,-1)==LUA_TNUMBER?(int)lua_tonumber(L,-1):-1;lua_pop(L,1);
        return owner>=0 && cl30OwnSpy(L,owner,3);
    }
    // Row 76 DiploVotePopup.lua:42/53: CvTeam getters.
    if(cl29Is(type,name,"Team"," GetLeaderID IsEverAlive ")) return top==1;
    return cl31InfoRead(L,type,name);
}
// Row 78: the leader window's reads of VP DiscussionDialog / EUI LeaderHeadRoot branches not met on T130-T140. CvDiplomacyAI
// per-player getters index MAX_MAJOR_CIVS arrays with the argument -> a major slot; CvPlayerEspionage intrigue reads carry a
// PRECONDITION 0..MAX_MAJOR_CIVS; the coop-war target is any civ slot; CvTeam::GetNumTurnsLockedIntoWar(team) a team slot.
bool cl29LeaderRead(lua_State* L,const char* type,const char* name) {
    const int top=lua_gettop(L);
    if(cl29Is(type,name,"Game"," GetBorderPromiseDuration GetExpansionPromiseDuration GetMilitaryPromiseDuration ")) return top==0;
    if(cl29Is(type,name,"Player"," GetNegativeArchaeologyPoints GetNegativeReligiousConversionPoints GetRecentIntrigueInfo HasRecentIntrigueAbout IsActHostileTowardsHuman IsAskedToStopConverting IsAskedToStopDigging IsDenounceMessageTooSoon IsDoFMessageTooSoon IsDontSettleMessageTooSoon IsStopSpyingMessageTooSoon MoveRequestTooSoon "))
        return top==2 && cl29Integer(L,2,0,MAX_MAJOR_CIVS);
    if(!strcmp(type,"Player") && !strcmp(name,"CanRequestCoopWar")) return top==3 && cl29Integer(L,2,0,MAX_MAJOR_CIVS) && cl29Integer(L,3,0,MAX_CIV_PLAYERS);
    if(!strcmp(type,"Player") && !strcmp(name,"OwnsReligion")) return top==1;
    if(!strcmp(type,"Team") && !strcmp(name,"GetNumTurnsLockedIntoWar")) return top==2 && cl29Integer(L,2,0,MAX_TEAMS);
    return false;
}
const char* cl29ChoiceReadNames=" City.IsCityEventChoiceValidEspionage Player.GetEspionageValues Game.IsProcessingMessages Game.GetObserverUIOverridePlayer Game.GetArtifactName Player.GetNextDigCompletePlot Player.GetWrittenArtifactCulture Player.GetNumMayaBoosts Player.IsFreeMayaGreatPersonChoice Player.IsProphetValid Player.HasAvailableGreatWorkSlot Player.GetUnitBaktun Player.GetLiberationPreviewString Player.GetWarmongerPreviewString City.GetPreviousOwner Plot.GetArchaeologyArtifactEra Plot.GetArchaeologyArtifactPlayer1 Plot.GetArchaeologyArtifactPlayer2 Plot.GetArchaeologyArtifactType Plot.GetArchaeologyArtifactWork Plot.HasWrittenArtifact Team.GetLeaderID Team.IsEverAlive "
    // CL31 (rows 80-82, 84)
    " Player.CanMajorWithdrawProtection Player.GetTurnLastPledgedProtectionByMajor Player.CanMajorBuyout Player.CanMajorGiftTileImprovement Player.CanMajorMarry Player.GetBuyoutCost Player.GetGiftTileImprovementCost Player.GetIncomingUnitCountdown Player.GetMajorBullyAnnexDetails Player.GetMajorBullyGoldDetails Player.GetMajorBullyUnitDetails Player.GetMarriageCost Player.GetPledgeProtectionInvalidReason Player.GetRestingPointChange Player.IsMinorCivUnitSpawningDisabled Player.IsProtectedByMajor Player.GetDoFCounter Player.GetDenouncedPlayerCounter Player.IsMinorWarQuestWithMajorActive Player.GetActiveQuestForPlayer Player.IsMinorCivActiveQuestForPlayer Player.GetQuestData2 Player.CanMajorBullyUnit Player.GetMinorCivBullyGoldAmount Player.GetFriendshipFromGoldGift Player.GetFriendshipFromUnitGift Player.GetMinorCivType Player.GetAlliedTurns Player.GetMinorCivTrait Player.GetPersonality Player.IsAbleToAnnexCityStates Player.IsBullyAnnex Player.IsDiplomaticMarriage Player.GetScoreFromCities Player.GetScoreFromPopulation Player.GetScoreFromLand Player.GetScoreFromWonders Player.GetScoreFromTechs Player.GetScoreFromFutureTech Player.GetScoreFromVassals Player.GetScoreFromMinorAllies Player.GetScoreFromMilitarySize Player.GetScoreFromReligion Player.GetScoreFromPolicies Player.GetScoreFromGreatWorks Player.IsConnected Player.IsPotentiallyAlive Player.GetCivilizationDescriptionKey Player.GetTradeRoutes Player.GetTradeRoutesToYou Player.GetNumNotifications Player.IsPeaceBlocked Player.IsHasDefensivePactWithPlayer Player.GetNotificationStr Player.GetNotificationIndex Player.GetNotificationTurn Player.GetNotificationDismissed Player.IsInstantYieldNotificationDisabled Team.GetNameKey Team.IsMinorCiv Team.IsOpenBordersTradingAllowedWithTeam Team.GetNumTurnsLockedIntoWar Plot.GetTeam Plot.IsCity Plot.GetNumResource Map.GetPlotXY Game.GetRelationshipDuration Game.GetNumWorldWonders ";
const char* cl29LeaderReadNames=" Game.GetBorderPromiseDuration Game.GetExpansionPromiseDuration Game.GetMilitaryPromiseDuration Player.GetNegativeArchaeologyPoints Player.GetNegativeReligiousConversionPoints Player.GetRecentIntrigueInfo Player.HasRecentIntrigueAbout Player.IsActHostileTowardsHuman Player.IsAskedToStopConverting Player.IsAskedToStopDigging Player.IsDenounceMessageTooSoon Player.IsDoFMessageTooSoon Player.IsDontSettleMessageTooSoon Player.IsStopSpyingMessageTooSoon Player.MoveRequestTooSoon Player.CanRequestCoopWar Player.OwnsReligion Team.GetNumTurnsLockedIntoWar ";

// Rows 71/72/74/77: UI.LookAt (ChooseArchaeology, EventChoicePopupCity, EspionageChoicePopup: the camera, as row 60's
// LookAtSelectionPlot) and UI.SetCityScreenViewingMode (PuppetCityPopup, CityView: the city screen's view mode), client
// presentation without game state.
bool cl29UiName(const char* name) { return !strcmp(name,"LookAt") || !strcmp(name,"SetCityScreenViewingMode"); }
// Row 77 (EUI CityView purchase buttons) and row 71 (PuppetCityPopup.lua:64 after the annex): Game/City answers.
bool cl29NativeAnswerName(const std::string& type,const char* name) {
    return (type=="Game" && (!strcmp(name,"CityPurchaseUnit") || !strcmp(name,"CityPurchaseBuilding") || !strcmp(name,"CityPurchaseProject")))
        || (type=="City" && !strcmp(name,"ChooseProduction"));
}
int cl29ChooseProductionCity=-1;  // the city whose staged annex PuppetCityPopup follows with ChooseProduction
bool cl29AnnexStaged(int city) {
    for(size_t i=0;i<core->engine.choiceRequests.size();++i)
        if(core->engine.choiceRequests[i].find(" "+num(city)+" city_annex ")!=std::string::npos) return true;
    return false;
}
int cl29NativeAnswer(lua_State* L,const std::string& type,const char* name) {
    requireCore(cl9ChoiceWindow() && core->engine.choiceResponseActive,"CL29 answer requires an original handler transaction");
    int city=cl9City(L,1);
    if(type=="City") {
        // CvCity::chooseProduction posts the production notification for the human; it runs after the staged annex is applied.
        requireCore(lua_gettop(L)==1 && cl29AnnexStaged(city) && cl29ChooseProductionCity<0,"ChooseProduction only follows a staged annex of the same city");
        cl29ChooseProductionCity=city;return 0;
    }
    // Game.CityPurchaseUnit/Building(city, type, yield) -> the CL7 city_purchase (x 0 unit / 1 building, y the yield).
    requireCore(lua_gettop(L)==3,"city purchase requires city,type,yield");
    requireCore(strcmp(name,"CityPurchaseProject")!=0,"project purchase has no shared command (CL7 city_purchase: units and buildings)");
    bool unit=!strcmp(name,"CityPurchaseUnit");int yield=cl8Integer(L,3);
    requireCore(yield==YIELD_GOLD || yield==YIELD_FAITH,"purchase yield must be gold or faith");
    cl9Stage("city_purchase",city,unit?0:1,yield,cl9Symbol(unit?"Units":"Buildings",cl8Integer(L,2)));
    return 0;
}
// Rows 71, 72, 75, 76, 77: the window's Network answers. In the returned mandatory choice they are staged inside the
// original handler's transaction as one shared command each; elsewhere the caller's provider (if any) runs unchanged.
int cl29Network(lua_State* L) {
    bool failed=false,window=false;
    try {
        checkClientLua(bridgeHandle(L),L,true);window=cl9ChoiceWindow();
        if(window) {
            requireCore(core->engine.choiceResponseActive,"CL29 Network answer requires an original handler transaction");
            const char* name=lua_tostring(L,lua_upvalueindex(2));int count=lua_gettop(L);
            if(!strcmp(name,"SendArchaeologyChoice")) {
                // ChooseArchaeologyPopup.lua:359 (player, unit index, choice); the exe sends (player, choice).
                requireCore(count==2 || count==3,"SendArchaeologyChoice requires player[,unit],choice");cl9Player(L,1);
                cl9Stage("archaeology_choice",-1,cl8Integer(L,count));
            } else if(!strcmp(name,"SendMayaBonusChoice")) {
                requireCore(count==2,"SendMayaBonusChoice requires player,unit");cl9Player(L,1);
                cl9Stage("maya_bonus_choice",-1,-1,-1,cl9Symbol("Units",cl8Integer(L,2)));
            } else if(!strcmp(name,"SendDiploVote")) {
                requireCore(count==1,"SendDiploVote requires the voted player");cl9Stage("diplo_vote",-1,cl8Integer(L,1));
            } else if(!strcmp(name,"SendLiberateMinor")) {
                requireCore(count==2,"SendLiberateMinor requires player,city");cl9Stage("city_liberate",cl8Integer(L,2),cl8Integer(L,1));
            } else if(!strcmp(name,"SendCityBuyPlot")) {
                requireCore(count==3,"SendCityBuyPlot requires city,x,y");cl9Stage("tile_purchase",cl8Integer(L,1),cl8Integer(L,2),cl8Integer(L,3));
            } else if(!strcmp(name,"SendSetCityAIFocus")) {
                requireCore(count==2,"SendSetCityAIFocus requires city,focus");cl9Stage("city_focus",cl8Integer(L,1),cl8Integer(L,2));
            } else if(!strcmp(name,"SendSetCityAvoidGrowth")) {
                requireCore(count==2,"SendSetCityAvoidGrowth requires city,avoid");cl9Stage("city_avoid_growth",cl8Integer(L,1),cl9Bool(L,2));
            } else if(!strcmp(name,"SendSellBuilding")) {
                requireCore(count==2,"SendSellBuilding requires city,building");cl9Stage("city_sell_building",cl8Integer(L,1),-1,-1,cl9Symbol("Buildings",cl8Integer(L,2)));
            } else {
                // SendDoTask(city, task, data1, data2, option, alt, shift, ctrl): the tasks with a shared CL7 command.
                requireCore(count==8,"SendDoTask requires eight arguments");
                int city=cl8Integer(L,1),task=cl8Integer(L,2),data1=cl8Integer(L,3),data2=cl8Integer(L,4);bool option=cl9Bool(L,5)!=0;
                requireCore(!cl9Bool(L,6) && !cl9Bool(L,7) && !cl9Bool(L,8),"SendDoTask modifiers have no shared command");
                if(task==TASK_ANNEX_PUPPET || task==TASK_CREATE_PUPPET || task==TASK_RAZE) {
                    requireCore(data1==-1 && data2==-1 && !option,"capture task takes no data");
                    cl9Stage(task==TASK_ANNEX_PUPPET?"city_annex":task==TASK_CREATE_PUPPET?"city_puppet":"city_raze",city);
                } else if(task==TASK_CHANGE_WORKING_PLOT) {requireCore(data2==-1 && !option,"working plot task takes the plot index only");cl9Stage("worked_tile",city,data1);}
                else if(task==TASK_NO_AUTO_ASSIGN_SPECIALISTS) {requireCore(data1==-1 && data2==-1,"specialist automation takes the option only");cl9Stage("specialist_auto",city,option?0:1);}
                else if(task==TASK_ADD_SPECIALIST || task==TASK_REMOVE_SPECIALIST) {
                    requireCore(!option,"specialist task takes no option");  // doTask reads iData2 (the building) only
                    cl9Stage(task==TASK_ADD_SPECIALIST?"specialist_add":"specialist_remove",city,-1,-1,cl9Symbol("Buildings",data2));
                } else requireCore(false,"SendDoTask task has no shared command");
            }
            return 0;
        }
    } catch(const std::exception& error) {
        if(core && core->engine.choiceResponseActive) core->engine.choiceResponseInvalid=true;
        coreError=error.what();failed=true;
    }
    if(failed) return luaL_error(L,"%s",coreError.c_str());
    if(!lua_isfunction(L,lua_upvalueindex(3))) return luaL_error(L,"%s","Network operation has no provider outside the choice window");
    int count=lua_gettop(L);lua_pushvalue(L,lua_upvalueindex(3));lua_insert(L,1);
    if(lua_pcall(L,count,LUA_MULTRET,0)) return lua_error(L);
    return lua_gettop(L);
}
const char* cl29NetworkNames[]={"SendArchaeologyChoice","SendMayaBonusChoice","SendDiploVote","SendLiberateMinor","SendCityBuyPlot",
    "SendSetCityAIFocus","SendSetCityAvoidGrowth","SendSellBuilding","SendDoTask"};
// Called with the Network table on the stack top (cl9InstallChoices); keeps the existing entry as the outside-window provider.
void cl29InstallNetwork(lua_State* L) {
    for(unsigned i=0;i<sizeof cl29NetworkNames/sizeof *cl29NetworkNames;++i) {
        civ5core_handle* id=(civ5core_handle*)lua_newuserdata(L,sizeof *id);*id=core->id;
        lua_pushstring(L,cl29NetworkNames[i]);lua_getfield(L,-3,cl29NetworkNames[i]);
        lua_pushcclosure(L,cl29Network,3);lua_setfield(L,-2,cl29NetworkNames[i]);
    }
}
// civ5core_choice_lua_operations (additive keys).
void cl29ChoiceOperations(std::string& json) {
    json+="],\"cl29_reads\":[";
    std::istringstream names(cl29ChoiceReadNames);std::string n;bool first=true;
    while(names>>n) {json+=(first?"":",")+jstr(n);first=false;}
    json+=",\"UI.LookAt\",\"UI.SetCityScreenViewingMode\"],\"cl29_answers\":[\"Game.CityPurchaseUnit\",\"Game.CityPurchaseBuilding\",\"City.ChooseProduction (after a staged annex)\"";
    for(unsigned i=0;i<sizeof cl29NetworkNames/sizeof *cl29NetworkNames;++i) json+=","+jstr(std::string("Network.")+cl29NetworkNames[i]);
}
// After an accepted response: PuppetCityPopup's ChooseProduction once the staged annex applied (native, as the original).
void cl29AfterResponse(bool accepted,std::string& replies,bool comma) {
    int city=cl29ChooseProductionCity;cl29ChooseProductionCity=-1;
    if(city<0 || !accepted) return;
    lua_State* E=core->engine.script.state();int top=lua_gettop(E);
    bool ok=!luaL_loadstring(E,("Players["+num(core->player)+"]:GetCityByID("+num(city)+"):ChooseProduction()").c_str()) && !lua_pcall(E,0,0,0);
    lua_settop(E,top);
    replies+=std::string(comma?",":"")+"{\"request\":\"City.ChooseProduction "+num(city)+"\",\"reply\":{\"status\":"+(ok?"\"ok\"":"\"refused\"")+"}}";
}
}
