#pragma once
// CL29 (decision 163, rows 72/75/76/77): answers of the blocking long-game windows with no CL5/CL7 command, each one VP
// net-message response as the exe sends it (ICvNetMessageHandler1-3). Applicability is the original popup's own test,
// read through the engine Lua (no state write); the blocking type must be the window's.
static bool cl29Action(const std::string& type) {
    return type=="archaeology_choice" || type=="maya_bonus_choice" || type=="diplo_vote" || type=="city_sell_building";
}
static bool cl29Parameters(const Action& a) {
    if(a.type=="archaeology_choice") return a.unit==-1 && a.x>=ARCHAEOLOGY_LANDMARK && a.x<=ARCHAEOLOGY_ARTIFACT_WRITING && a.y==-1 && a.checkpoint=="-";
    if(a.type=="diplo_vote") return a.unit==-1 && a.x>=0 && a.x<MAX_CIV_PLAYERS && a.y==-1 && a.checkpoint=="-";
    if(a.type=="maya_bonus_choice") return a.unit==-1 && a.x==-1 && a.y==-1 && actionTypeKey(a.checkpoint,"UNIT_");
    return a.unit>=0 && a.x==-1 && a.y==-1 && actionTypeKey(a.checkpoint,"BUILDING_");  // city_sell_building
}
static int cl29TypeId(Engine& engine,const char* table,const std::string& type) {
    Database::Results rows;
    if(!engine.db || !engine.db->Execute(rows,(std::string("SELECT ID FROM ")+table+" WHERE Type=?").c_str()) || !rows.Bind(1,type.c_str()) || !rows.Step()) return -1;
    return rows.GetInt(0);
}
static bool cl29Command(ICvGameContext1* ctx,Engine& engine,const Action& a,bool execute,std::string& err) {
    const std::string lp="Players["+num(a.player)+"]";int allowed=0,id=-1;std::string predicate;
    if(a.type=="archaeology_choice") {
        // ChooseArchaeologyPopup.lua:90-130: landmark always; artifacts need a free artifact slot; the writing needs a written
        // artifact and a free literature slot; the culture boost always.
        int art=cl29TypeId(engine,"GreatWorkSlots","GREAT_WORK_SLOT_ART_ARTIFACT"),lit=cl29TypeId(engine,"GreatWorkSlots","GREAT_WORK_SLOT_LITERATURE");
        if(art<0 || lit<0) { err="great work slot registry unavailable"; return false; }
        predicate=lp+":GetEndTurnBlockingType()=="+num(ENDTURN_BLOCKING_CHOOSE_ARCHAEOLOGY)+" and "+lp+":GetNextDigCompletePlot()~=nil";
        if(a.x==ARCHAEOLOGY_ARTIFACT_PLAYER1 || a.x==ARCHAEOLOGY_ARTIFACT_PLAYER2) predicate+=" and "+lp+":HasAvailableGreatWorkSlot("+num(art)+")";
        if(a.x==ARCHAEOLOGY_ARTIFACT_WRITING) predicate+=" and "+lp+":GetNextDigCompletePlot():HasWrittenArtifact() and "+lp+":HasAvailableGreatWorkSlot("+num(lit)+")";
    } else if(a.type=="diplo_vote") {
        // DiploVotePopup.lua:36-60: the ever-alive teams' leaders.
        predicate=lp+":GetEndTurnBlockingType()=="+num(ENDTURN_BLOCKING_DIPLO_VOTE)+" and Players["+num(a.x)+"]:IsEverAlive() and Teams[Players["+num(a.x)+"]:GetTeam()]:GetLeaderID()=="+num(a.x);
    } else if(a.type=="maya_bonus_choice") {
        // VP ChooseMayaBonus.lua:30-60: a great person not yet taken this cycle (baktun 0) or a free choice; prophets only if valid.
        id=cl29TypeId(engine,"Units",a.checkpoint);
        if(id<0) { err="unknown unit type"; return false; }
        predicate=lp+":GetEndTurnBlockingType()=="+num(ENDTURN_BLOCKING_MAYA_LONG_COUNT)+" and "+lp+":GetNumMayaBoosts()>0 and ("+lp+":IsFreeMayaGreatPersonChoice() or "+lp+":GetUnitBaktun("+num(id)+")==0)";
        Database::Results rows;
        if(!engine.db->Execute(rows,"SELECT Special,Class FROM Units WHERE ID=?") || !rows.Bind(1,id) || !rows.Step()) { err="unit registry unavailable"; return false; }
        const char* special=rows.GetText(0); const char* unitClass=rows.GetText(1);
        if(!special || strcmp(special,"SPECIALUNIT_PEOPLE")) { err="maya bonus requires a great person"; return false; }
        if(unitClass && !strcmp(unitClass,"UNITCLASS_PROPHET")) predicate+=" and "+lp+":IsProphetValid()";
    } else {
        id=cl29TypeId(engine,"Buildings",a.checkpoint);
        if(id<0) { err="unknown building type"; return false; }
        // EUI CityView.lua sell button: IsBuildingSellable (VP: owned, sellable, nothing sold this turn).
        predicate=lp+":GetCityByID("+num(a.unit)+")~=nil and not "+lp+":GetCityByID("+num(a.unit)+"):IsPuppet() and "+lp+":GetCityByID("+num(a.unit)+"):IsBuildingSellable("+num(id)+")";
    }
    if(!readOnlyScalar(engine.script.state(),predicate,allowed)) { err="cannot observe "+a.type+" applicability"; return false; }
    if(allowed!=1) { err="native "+a.type+" applicability refused"; return false; }
    if(!execute) return true;
    ICvNetMessageHandler1* net=ctx->GetNetMessageHandler();
    if(a.type=="archaeology_choice") {
        ICvNetMessageHandler3* net3=net->QueryInterface<ICvNetMessageHandler3>();
        if(!net3) { err="ICvNetMessageHandler3 archaeology interface unavailable"; return false; }
        net3->ResponseArchaeologyChoice((PlayerTypes)a.player,(ArchaeologyChoiceType)a.x);
    } else if(a.type=="maya_bonus_choice") {
        ICvNetMessageHandler2* net2=net->QueryInterface<ICvNetMessageHandler2>();
        if(!net2) { err="ICvNetMessageHandler2 Maya interface unavailable"; return false; }
        net2->ResponseMayaBonusChoice((PlayerTypes)a.player,(UnitTypes)id);
    } else if(a.type=="diplo_vote") net->ResponseDiploVote((PlayerTypes)a.player,(PlayerTypes)a.x);
    else net->ResponseSellBuilding((PlayerTypes)a.player,a.unit,(BuildingTypes)id);
    return true;
}
// Legal offers only while the window's blocker is up (the cheap blocking read first).
template<class List> static void cl29Candidates(List& list,Engine& engine,int player) {
    int blocking=-1;
    if(!readOnlyScalar(engine.script.state(),"Players["+num(player)+"]:GetEndTurnBlockingType()",blocking)) throw std::runtime_error("blocking type unavailable");
    if(blocking==ENDTURN_BLOCKING_CHOOSE_ARCHAEOLOGY) for(int c=ARCHAEOLOGY_LANDMARK;c<=ARCHAEOLOGY_ARTIFACT_WRITING;++c) list.add("archaeology_choice",-1,c);
    if(blocking==ENDTURN_BLOCKING_DIPLO_VOTE) for(int p=0;p<MAX_CIV_PLAYERS;++p) list.add("diplo_vote",-1,p);
    if(blocking==ENDTURN_BLOCKING_MAYA_LONG_COUNT) list.registry("maya_bonus_choice","Units");
}
