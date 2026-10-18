namespace {
bool cl8Suspended();
int cl10DealPlayer(lua_State* L,int index) {
    requireCore(lua_type(L,index)==LUA_TNUMBER,"deal player must be an integer");
    double value=lua_tonumber(L,index);
    requireCore(value>=0 && value<MAX_PLAYERS && value==int(value),"deal player is outside the native player slots");
    return int(value);
}
int cl10Proposal(lua_State* L) {
    bool failed=false;
    try {
        bool exists=lua_toboolean(L,lua_upvalueindex(2))!=0;
        // CL13: the original Back/Refuse chain reads the recipient's proposal inside the answer transaction.
        bool pending=!exists && cl8Suspended() && g.diplomacyFrom>=0;
        // CL16: NotificationPanel UpdateCivListNow at the returned mandatory choice (active player only).
        bool window=!exists && cl15ChoiceIdle();
        checkClientLua(bridgeHandle(L),L,pending || window);
        requireCore(!core->engine.hooks.executing && !core->engine.progressExecuting && !core->engine.opinionRead,
            "CL10 proposal queries require idle UI outside hooks, opinion and progress callbacks");
        requireCore(lua_gettop(L)==(exists?2:1),"proposal query has the wrong argument count");
        int from=cl10DealPlayer(L,1),to=exists?cl10DealPlayer(L,2):-1;
        requireCore(!pending || from==g.diplomacyTo,"CL12 proposal query requires the pending recipient");
        requireCore(!window || from==core->player,"CL16 proposal query requires the active player");
        CvInterfacePtr<ICvGame1> game(core->context->GetGame());
        CvInterfacePtr<ICvGameDeals1> deals(game->GetGameDeals());
        requireCore(deals.get()!=NULL,"native game deals unavailable");
        if(exists) lua_pushboolean(L,deals->ProposedDealExists((PlayerTypes)from,(PlayerTypes)to));
        else lua_pushinteger(L,deals->HasMadeProposal((PlayerTypes)from));
    } catch(const std::exception& error) {
        if(core && core->engine.response.active) core->engine.response.invalid=true;
        if(core && core->engine.choiceResponseActive) core->engine.choiceResponseInvalid=true;
        coreError=error.what();failed=true;
    }
    if(failed) return luaL_error(L,"%s",coreError.c_str());
    return 1;
}
int cl12Concessions(lua_State* L) {
    bool failed=false;
    try {
        bool pending=cl8Suspended() && g.diplomacyFrom>=0;
        checkClientLua(bridgeHandle(L),L,pending);
        requireCore(!core->engine.hooks.executing && !core->engine.progressExecuting && !core->engine.opinionRead,
            "CL12 concession state requires idle or returned diplomacy UI");
        requireCore(lua_gettop(L)==0,"CL12 concession state takes no arguments");
        lua_pushboolean(L,core->engine.ui.IsAIRequestingConcessions());
    } catch(const std::exception& error) {
        if(core && core->engine.response.active) core->engine.response.invalid=true;
        if(core && core->engine.choiceResponseActive) core->engine.choiceResponseInvalid=true;
        coreError=error.what();failed=true;
    }
    if(failed) return luaL_error(L,"%s",coreError.c_str());
    return 1;
}
void installCl10Deals(lua_State* L) {
    uiMethod(L,"IsAIRequestingConcessions",cl12Concessions);
    for(int i=0;i<2;++i) {
        civ5core_handle* id=(civ5core_handle*)lua_newuserdata(L,sizeof *id);*id=core->id;
        lua_pushboolean(L,i);lua_pushcclosure(L,cl10Proposal,2);
        lua_setfield(L,-2,i?"ProposedDealExists":"HasMadeProposal");
    }
}
}
