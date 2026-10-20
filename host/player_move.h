// Native visible-information paths. Execution remains the ordinary MOVE_TO handler.
struct PlayerMovePath { int x,y,turns,firstX,firstY; std::string plots; };
static bool playerMoveAction(const std::string& type) { return type=="move_to" || type=="embark" || type=="disembark"; }
static bool playerMovePaths(Engine& engine, int player, int unit, std::vector<PlayerMovePath>& paths, std::string& error) {
#ifdef CIV5_HOST_X64
    lua_State* L=engine.script.state(); int top=lua_gettop(L);
    std::string code="return Players["+num(player)+"]:GetUnitByID("+num(unit)+"):GetPlayerMovePaths()";
    if(luaL_loadstring(L,code.c_str()) || lua_pcall(L,0,1,0) || lua_type(L,-1)!=LUA_TTABLE) {
        error="native visible move paths unavailable"; lua_settop(L,top); return false;
    }
    for(int i=1;i<=(int)lua_objlen(L,-1);++i) {
        lua_rawgeti(L,-1,i); lua_getfield(L,-1,"turns");
        PlayerMovePath path; path.turns=(int)lua_tointeger(L,-1); path.firstX=path.firstY=-1; lua_pop(L,1);
        lua_getfield(L,-1,"plots"); path.plots="[";
        for(int j=1;j<=(int)lua_objlen(L,-1);++j) {
            lua_rawgeti(L,-1,j); int values[4];
            for(int k=0;k<4;++k) { lua_rawgeti(L,-1,k+1); values[k]=(int)lua_tointeger(L,-1); lua_pop(L,1); }
            path.x=values[0]; path.y=values[1];
            if(j==2) { path.firstX=values[0]; path.firstY=values[1]; }
            path.plots+=std::string(j==1?"":",")+"["+num(values[0])+","+num(values[1])+","+num(values[2])+","+num(values[3])+"]";
            lua_pop(L,1);
        }
        path.plots+="]"; paths.push_back(path); lua_pop(L,2);
    }
    lua_settop(L,top); return true;
#else
    error="native visible move paths require the x64 profile"; return false;
#endif
}
// CL25 (C5t Q4, row 57): the selection-list move head. VP CvGame::selectionListMove / selectionListGameNetMessage need
// only an own, not busy head; PushMission(MISSION_MOVE_TO) clears the queue, so a sleeping/fortified (ACTIVITY_SLEEP) or
// alert (ACTIVITY_SENTRY) unit is woken by the move. Otherwise ReadyToSelect's conditions (moves, empty queue, not
// automated, not delayed death, not a linked follower). Heal and other activities stay excluded.
static bool moveHeadReady(Engine& engine, int player, ICvUnit1* unit) {
    if(!unit || unit->IsBusy() || unit->MovesLeft()<=0) return false;
    if(unit->ReadyToSelect()) return true;
    CvInterfacePtr<ICvMissionData1> head(unit->GetHeadMissionData());
    if(head) return false;
    std::string lu="Players["+num(player)+"]:GetUnitByID("+num(unit->GetID())+")";
    int ok=0;
    return readOnlyScalar(engine.script.state(),"(function(u) local a=u:GetActivityType() return (a==ActivityTypes.ACTIVITY_SLEEP or a==ActivityTypes.ACTIVITY_SENTRY)"
        " and u:CanMove() and not u:IsAutomated() and not u:IsDelayedDeath() and not (u:IsLinked() and not u:IsLinkedLeader()) end)("+lu+")",ok) && ok==1;
}
static bool checkPlayerMove(ICvGameContext1* ctx, Engine& engine, const Action& a, std::string& error, const std::vector<PlayerMovePath>* candidates=NULL) {
    CvInterfacePtr<ICvPlayer1> player(CvInterfacePtr<ICvGame1>(ctx->GetGame())->GetPlayer((PlayerTypes)a.player));
    CvInterfacePtr<ICvUnit1> unit(player->GetUnit(a.unit));
    if(!moveHeadReady(engine,a.player,unit.get())) { error="move_to requires an owned ready (or sleeping/fortified/alert) unit with movement"; return false; }
    std::vector<PlayerMovePath> paths;
    if(!candidates && !playerMovePaths(engine,a.player,a.unit,paths,error)) return false;
    const std::vector<PlayerMovePath>& native=candidates?*candidates:paths;
    bool found=false;
    for(size_t i=0;i<native.size();++i) if(native[i].x==a.x && native[i].y==a.y
        && (a.type!="move" || (native[i].firstX==a.x && native[i].firstY==a.y))) found=true;
    if(!found) { error="native visible pathfinder has no non-attacking path to target; unseen plots are not previewed"; return false; }
    int allowed=0;
    std::string lu="Players["+num(a.player)+"]:GetUnitByID("+num(a.unit)+")";
    std::string predicate=lu+":CanStartMission("+num(infoType(ctx,"MISSION_MOVE_TO"))+","+num(a.x)+","+num(a.y)+",nil,0)";
    if(a.type=="embark" || a.type=="disembark") {
        CvInterfacePtr<ICvMap1> map(ctx->GetMap());
        CvInterfacePtr<ICvPlot1> from(map->GetPlot(unit->GetX(),unit->GetY())),to(map->GetPlot(a.x,a.y));
        if(!to || !from->IsAdjacent(to.get())) { error="embark/disembark requires an adjacent native transition"; return false; }
        predicate+=" and "+lu+(a.type=="embark"?":CanEmbarkOnto(Map.GetPlot("+num(unit->GetX())+","+num(unit->GetY())+"),":":CanDisembarkOnto(")+"Map.GetPlot("+num(a.x)+","+num(a.y)+"),false)";
    }
    if(!readOnlyScalar(engine.script.state(),predicate,allowed)) { error="native movement mission validation unavailable"; return false; }
    if(!allowed) { error="native CanStartMission or embark/disembark transition refused"; return false; }
    return true;
}
