namespace {
int cl10DealPlayer(lua_State* L,int index) {
    requireCore(lua_type(L,index)==LUA_TNUMBER,"deal player must be an integer");
    double value=lua_tonumber(L,index);
    requireCore(value>=0 && value<MAX_PLAYERS && value==int(value),"deal player is outside the native player slots");
    return int(value);
}
int cl10Proposal(lua_State* L) {
    bool failed=false;
    try {
        checkClientLua(bridgeHandle(L),L);
        requireCore(!core->engine.hooks.executing && !core->engine.progressExecuting,"CL10 proposal queries require idle UI outside hooks and progress");
        bool exists=lua_toboolean(L,lua_upvalueindex(2))!=0;
        requireCore(lua_gettop(L)==(exists?2:1),"proposal query has the wrong argument count");
        int from=cl10DealPlayer(L,1),to=exists?cl10DealPlayer(L,2):-1;
        CvInterfacePtr<ICvGame1> game(core->context->GetGame());
        CvInterfacePtr<ICvGameDeals1> deals(game->GetGameDeals());
        requireCore(deals.get()!=NULL,"native game deals unavailable");
        if(exists) lua_pushboolean(L,deals->ProposedDealExists((PlayerTypes)from,(PlayerTypes)to));
        else lua_pushinteger(L,deals->HasMadeProposal((PlayerTypes)from));
    } catch(const std::exception& error) { coreError=error.what();failed=true; }
    if(failed) return luaL_error(L,"%s",coreError.c_str());
    return 1;
}
void installCl10Deals(lua_State* L) {
    for(int i=0;i<2;++i) {
        civ5core_handle* id=(civ5core_handle*)lua_newuserdata(L,sizeof *id);*id=core->id;
        lua_pushboolean(L,i);lua_pushcclosure(L,cl10Proposal,2);
        lua_setfield(L,-2,i?"ProposedDealExists":"HasMadeProposal");
    }
}
}
