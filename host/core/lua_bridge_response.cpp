// An original button handler stages one answer; native effects happen only on success.
namespace {
void cl8Answer(const char*,int,int);
int cl8Integer(lua_State*,int);
bool cl8ReadAllowed(const std::string&,const char*);
bool cl8StageAnswer(const char* type,int choice,int giver) {
    Cl8PendingResponse& response=core->engine.response;
    if(!response.active) return false;
    requireCore(response.type.empty(),"a pending response may submit exactly one command");
    requireCore(!response.clear || (!strcmp(type,"diplomacy_choice") && choice==0
        && (g.diplomacyState==DIPLO_UI_STATE_TRADE_AI_MAKES_OFFER || g.diplomacyState==DIPLO_UI_STATE_TRADE_AI_MAKES_GENEROUS_OFFER)),
        "staged ClearItems must end in refusal of the pending offer");
    response.type=type; response.choice=choice; response.giver=giver; return true;
}
bool cl8StageClear(lua_State* L,const char* type,const char* name) {
    Cl8PendingResponse& response=core->engine.response;
    if(!response.active || strcmp(type,"Deal") || strcmp(name,"ClearItems")) return false;
    // CL31 (state31-04 T170): EUI TradeLogic OnBack clears the scratch deal first for an AI generous offer too (TradeLogic.lua:530).
    requireCore(!response.clear && response.type.empty() && lua_gettop(L)==1
        && (g.diplomacyState==DIPLO_UI_STATE_TRADE_AI_MAKES_OFFER || g.diplomacyState==DIPLO_UI_STATE_TRADE_AI_MAKES_GENEROUS_OFFER),
        "ClearItems is only an original offer-refusal preparation");
    CvInterfacePtr<ICvDeal1> scratch(core->engine.ui.GetScratchDeal());
    core->context->GetScriptSystemUtility()->PushCvDealInstance(L,scratch.get());
    bool same=lua_rawequal(L,1,-1)!=0; lua_pop(L,1);
    requireCore(same,"ClearItems requires the pending scratch deal");
    // CL14: TradeLogic OnBack clears before DequeuePopup, so the nested chain reads an empty
    // scratch deal. Clear it for real at that point; a refused response restores this copy.
    CvInterfacePtr<ICvGameDeals1> deals(CvInterfacePtr<ICvGame1>(core->context->GetGame())->GetGameDeals());
    response.backup=deals->CreateDeal();
    CvInterfacePtr<ICvDeal1> backup(deals->GetDeal(response.backup));
    requireCore(backup.get()!=NULL,"scratch deal backup allocation failed");
    backup->CopyFrom(scratch.get());
    response.clear=true; return true;
}
// Drop the backup; on refusal first copy it back over the eagerly cleared scratch deal.
void cl14ReleaseBackup(unsigned& index,bool restore) {
    if(index==UINT_MAX) return;
    CvInterfacePtr<ICvGameDeals1> deals(CvInterfacePtr<ICvGame1>(core->context->GetGame())->GetGameDeals());
    if(restore) {
        CvInterfacePtr<ICvDeal1> backup(deals->GetDeal(index));
        CvInterfacePtr<ICvDeal1> scratch(core->engine.ui.GetScratchDeal());
        if(backup.get() && scratch.get()) scratch->CopyFrom(backup.get());
    }
    deals->DestroyDeal(index); index=UINT_MAX;
}
// CL14: after the eager clear, pure Deal reads see the original's empty UI buffer.
bool cl14ClearedDealRead(lua_State* L,const char* name) {
    if(!cl8ReadAllowed("Deal",name) || lua_gettop(L)<1) return false;
    CvInterfacePtr<ICvDeal1> scratch(core->engine.ui.GetScratchDeal());
    core->context->GetScriptSystemUtility()->PushCvDealInstance(L,scratch.get());
    bool same=lua_rawequal(L,1,-1)!=0; lua_pop(L,1);
    return same;
}
bool cl8FollowupLeave() {
    Cl8PendingResponse& response=core->engine.response;
    if(!response.active || response.type.empty()) return false;
    requireCore(response.clear && response.type=="diplomacy_choice" && response.choice==0 && !response.leave,
        "duplicate or unrelated pending response close");
    response.leave=true; return true;
}
int cl8OfferRepeat(lua_State* L) {
    bool failed=false; int value=0;
    try {
        checkClientLua(bridgeHandle(L),L,true);
        if(lua_toboolean(L,lua_upvalueindex(2))) {
            requireCore(!core->engine.opinionRead,"CL11 offer mutation refused during opinion callbacks");
            requireCore(lua_gettop(L)==1,"SetOfferTradeRepeatCount requires one integer");
            value=cl8Integer(L,1);
            if(core->busy) {
                Cl8PendingResponse& response=core->engine.response;
                requireCore(response.active && response.clear && response.type=="diplomacy_choice" && response.choice==0 && value==0,
                    "offer-repeat reset requires an original pending offer-refusal handler");
                response.repeatCount=0;
            } else core->engine.ui.SetOfferTradeRepeatCount(value);
        } else value=core->engine.ui.GetOfferTradeRepeatCount();
    } catch(const std::exception& error) {
        if(core && core->engine.response.active) core->engine.response.invalid=true;
        coreError=error.what(); failed=true;
    }
    if(failed) return luaL_error(L,"%s",coreError.c_str());
    if(lua_toboolean(L,lua_upvalueindex(2))) return 0;
    lua_pushinteger(L,value); return 1;
}
void cl8InstallResponseUi(lua_State* L) {
    for(int i=0;i<2;++i) {
        civ5core_handle* id=(civ5core_handle*)lua_newuserdata(L,sizeof *id); *id=core->id;
        lua_pushboolean(L,i); lua_pushcclosure(L,cl8OfferRepeat,2);
        lua_setfield(L,-2,i?"SetOfferTradeRepeatCount":"GetOfferTradeRepeatCount");
    }
}
}
int cl15PendingChoice(civ5core_handle,lua_State*,int);
extern "C" int civ5core_lua_pending_response(civ5core_handle id,lua_State* L,int callback) {
    coreError.clear(); bool entered=false,rootUp=false; unsigned backup=UINT_MAX;
    try {
        checkClientLua(id,L,true);
        if(core->engine.choiceLuaEnabled && cl9ChoiceWindow()) return cl15PendingChoice(id,L,callback);
        requireCore(!core->engine.opinionRead,"CL11 pending response refused during opinion callbacks");
        requireCore(core->engine.pendingLuaEnabled && core->turnFiber && core->pendingDiplomacy && g.diplomacyFrom>=0,
                    "pending response requires returned interactive diplomacy");
        requireCore(!core->engine.response.active,"nested pending response is refused");
        requireCore(lua_isfunction(L,callback)!=0,"pending response handler must be a function");
        rootUp=core->engine.leaderRootUp;
        core->engine.response=Cl8PendingResponse(); core->engine.response.active=true; entered=true;
        lua_pushvalue(L,callback);
        if(lua_pcall(L,0,0,0)) {
            coreError=lua_tostring(L,-1)?lua_tostring(L,-1):"pending response handler failed";
            lua_pop(L,1); throw std::runtime_error(coreError);
        }
        Cl8PendingResponse response=core->engine.response;
        requireCore(!response.invalid && !response.type.empty(),"pending response was refused or did not select one answer");
        backup=response.backup; core->engine.response=Cl8PendingResponse(); entered=false;
        int sequence=core->sequence;
        cl8Answer(response.type.c_str(),response.choice,response.giver);
        requireCore(core->sequence==sequence+1,"pending response did not submit exactly once");
        cl14ReleaseBackup(backup,false);
        if(response.repeatCount>=0) core->engine.ui.SetOfferTradeRepeatCount(response.repeatCount);
        return 1;
    } catch(const std::exception& error) {
        if(entered) {
            backup=core->engine.response.backup;
            core->engine.leaderRootUp=rootUp; core->engine.response=Cl8PendingResponse();
        }
        try { cl14ReleaseBackup(backup,true); } catch(const std::exception&) {}
        coreError=error.what(); return 0;
    }
}
