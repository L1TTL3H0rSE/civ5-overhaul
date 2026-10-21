// Included in civ5core64.cpp to share its handle/thread/error boundary, not the command parser.
namespace {
void cl8WrapTypes(lua_State* L);
bool cl9ChoiceWindow() {
    return core && core->engine.choiceLuaEnabled && core->turnFiber && core->pendingDiplomacy
        && g.diplomacyFrom<0 && GetCurrentFiber()==core->callerFiber
        && !core->engine.hooks.executing && !core->engine.progressExecuting;
}
// CL15: the returned mandatory choice outside an answer transaction. The client's
// R129 refresh (UI read/input, notification cache/update, HUD state) runs here.
bool cl15ChoiceIdle() {
    return cl9ChoiceWindow() && !core->engine.choiceResponseActive && !core->engine.response.active;
}
void checkClientLua(civ5core_handle id, lua_State* L, bool pendingRead = false) {
    checkLoaded(id, pendingRead && core && core->engine.pendingLuaEnabled && core->turnFiber, pendingRead);
    requireCore(L && core->attached && core->attachmentReady, "CL4 requires attached client Lua");
    lua_pushlightuserdata(L, &attachedKey); lua_rawget(L, LUA_REGISTRYINDEX);
    civ5core_handle* marker = (civ5core_handle*)lua_touserdata(L, -1);
    bool sameRoot = marker && *marker == id;
    lua_pop(L, 1);
    requireCore(sameRoot, "CL4 state must share the attached client's registry");
}
struct Cl4Push {
    ICvScriptSystemUtility1* scripts;
    ICvDeal1* deal;
};
int pushDeal(lua_State* L) {
    Cl4Push* call = (Cl4Push*)lua_touserdata(L, 1);
    call->scripts->PushCvDealInstance(L, call->deal);
    return 1;
}
civ5core_handle bridgeHandle(lua_State* L) {
    return *(civ5core_handle*)lua_touserdata(L, lua_upvalueindex(1));
}
int uiScratchDeal(lua_State* L) {
    if (!civ5core_lua_push_scratch_deal(bridgeHandle(L), L))
        return luaL_error(L, "%s", civ5core_last_error());
    return 1;
}
void uiMethod(lua_State* L, const char* name, lua_CFunction function) {
    civ5core_handle* id = (civ5core_handle*)lua_newuserdata(L, sizeof(civ5core_handle));
    *id = core->id;
    lua_pushcclosure(L, function, 1);
    lua_setfield(L, -2, name);
}
void installUiState(lua_State* L);
void installUiCallbacks(lua_State* L);
void installCl10Deals(lua_State* L);
std::string readUiState();
int installUi(lua_State* L) {
    lua_getglobal(L, "UI");
    if (!lua_istable(L, -1)) return luaL_error(L, "CL4 requires the client's UI table");
    uiMethod(L, "GetScratchDeal", uiScratchDeal);
    installCl10Deals(L);
    installUiState(L);
    installUiCallbacks(L);
    return 0;
}
}

extern "C" int civ5core_lua_push_scratch_deal(civ5core_handle id, lua_State* L) {
    coreError.clear();
    try {
        checkClientLua(id, L, true);
        requireCore(!core->engine.opinionRead,"CL11 scratch publication refused during opinion callbacks");
        core->engine.ui.publishScratchDeal();
        CvInterfacePtr<ICvDeal1> deal(core->engine.ui.GetScratchDeal());
        requireCore(deal.get() != NULL, "DLL scratch deal missing after allocation");
        Cl4Push call = {core->context->GetScriptSystemUtility(), deal.get()};
        lua_pushcfunction(L, pushDeal); lua_pushlightuserdata(L, &call);
        int failed = lua_pcall(L, 1, 1, 0);
        if (failed) {
            coreError = lua_tostring(L, -1) ? lua_tostring(L, -1) : "native Deal push failed";
            lua_pop(L, 1); return 0;
        }
        return 1;
    } catch (const std::exception& error) { coreError = error.what(); return 0; }
}

extern "C" int civ5core_lua_install_ui(civ5core_handle id, lua_State* L) {
    coreError.clear();
    try {
        checkClientLua(id, L);
        requireCore(core->attached == L, "install UI on the attached root before creating contexts");
        if (lua_cpcall(L, installUi, NULL)) {
            coreError = lua_tostring(L, -1) ? lua_tostring(L, -1) : "CL4 UI registration failed";
            lua_pop(L, 1); return 0;
        }
        core->engine.ui.enableCallbacks();
        core->engine.ui.clientUiEnabled = true;
        return 1;
    } catch (const std::exception& error) { coreError = error.what(); return 0; }
}

extern "C" const char* civ5core_ui_read(civ5core_handle id) {
    coreError.clear();
    try {
        checkLoaded(id,cl15ChoiceIdle());
        coreJson = "{\"scratch_deal\":";
        if (core->engine.ui.scratchDeal == UINT_MAX) coreJson += "null";
        else {
            CvInterfacePtr<ICvDeal1> deal(core->engine.ui.GetScratchDeal());
            requireCore(deal.get() != NULL, "native scratch deal missing");
            coreJson += "{\"from_player\":" + num(deal->GetFromPlayer())
                + ",\"to_player\":" + num(deal->GetToPlayer()) + ",\"start_turn\":" + cl3events::integer(deal->GetStartTurn())
                + ",\"duration\":" + cl3events::integer(deal->GetDuration()) + ",\"end_turn\":" + cl3events::integer(deal->GetEndTurn()) + "}";
        }
        coreJson += readUiState() + "}";
        return coreJson.c_str();
    } catch (const std::exception& error) { coreError = error.what(); return NULL; }
}

#include "lua_bridge_state.cpp"
#include "lua_bridge_deals.cpp"
#include "lua_bridge_callbacks.cpp"
#include "lua_bridge_framework.cpp"
#include "lua_bridge_pregame.cpp"
#include "lua_bridge_data.cpp"
#include "lua_bridge_mods.cpp"
#include "lua_bridge_hud_ui.cpp"
#include "lua_bridge_response.cpp"
#include "lua_bridge_pending.cpp"
#include "lua_bridge_gameevents.cpp"
#include "lua_bridge_progress.cpp"
#include "lua_bridge_locale.cpp"
#include "lua_bridge_city_select.cpp"
#include "lua_bridge_choices.cpp"
#include "lua_bridge_cl29.cpp"
