#include "sv.h"
#include "c6_world.h"
#include "c5t_world.h"
namespace c3 {
static const char *globals[] = {"ToggleStrategicView", "SetStrategicViewIconSetting",
    "StrategicViewShowFeatures", "StrategicViewShowFogOfWar", "SetStrategicViewOverlay",
    "MouseOverStrategicViewResource", "ProcessStrategicViewMouseClick", "SetGameViewRenderType"};
void svInitialize(LuaHost &lua) {
    lua.providerState["sv"] = parseJson("{\"icons\":{\"units\":true,\"resources\":true,\"improvements\":true,\"split\":true},"
        "\"features\":true,\"fog_drawing\":true,\"overlay\":1,\"mouse_grid\":[0,0],\"mouse_cube\":[0,0,0]}");
    lua.providerState["loaded_state"]["game_view_present"] = true;
    lua.providerState["loaded_state"]["render_mode"] = 1;
    lua.providerState["loaded_state"]["native_overlay_mode"] = 0;
    lua.providerState["water_resources_present"] = false; // This renderer creates no native water resource.
}
bool svHover(LuaHost &lua, const J &rawGrid, bool enabled) {
    if (!enabled) return false;
    require(rawGrid.a.size()==2,"C4-WORLDHUD raw picker coordinates required");
    if (lua.ui.vfs.profile["play"].boolean() && !lua.backgroundCallbacksReady()) {
        lua.providerState["sv"]["hover_deferred"]=true;return false;
    }
    lua.providerState["sv"].o.erase("hover_deferred");
    J cube=c6Cube((int)rawGrid[0].num(),(int)rawGrid[1].num()),&sv=lua.providerState["sv"];
    if (cube.dump()==sv["mouse_cube"].dump()) return false;
    sv["mouse_cube"]=cube;
    sv["mouse_grid"]=numbers((int)(short)(int)rawGrid[0].num(),(int)(short)(int)rawGrid[1].num());
    PendingEvent event;event.name="Events.SerialEventMouseOverHex";event.args=sv["mouse_grid"];lua.pending.push_back(event);
    return true;
}
bool LuaHost::svProvider(const std::string &name) {
    for (int i = 0; i < sizeof(globals)/sizeof(*globals); ++i) if (name == globals[i]) return true;
    return name=="UI.GetMouseOverHex";
}
void LuaHost::svEnvironment(lua_State *L, Node *n) {
    if (!providerState.has("sv")) return;
    for (int i = 0; i < sizeof(globals)/sizeof(*globals); ++i) {
        closure(L, n, globals[i]); lua_setfield(L, -2, globals[i]);
    }
}
void svViewEvent(LuaHost &lua, bool strategic, bool showCityBanners) {
    PendingEvent event; event.name = "Events.StrategicViewStateChanged";
    event.args = J::array(); event.args.add(strategic); event.args.add(showCityBanners);
    lua.pending.push_back(event);
}
bool LuaHost::svEvent(lua_State *L,Node *n,const std::string &event,const std::string &method) {
    if (!providerState.has("sv") || event!="Events.StrategicViewStateChanged") return false;
    int first=method=="__call" ? 2 : 1;
    if (lua_gettop(L)-first+1!=2) { ui.issue(event,"two strategic booleans required",n);return true; }
    J args=J::array();args.add(lua_toboolean(L,first)!=0);args.add(lua_toboolean(L,first+1)!=0);
    if (method=="CallImmediate") dispatchEvent(event,args);
    else { PendingEvent pendingEvent;pendingEvent.name=event;pendingEvent.args=args;pending.push_back(pendingEvent); }
    return true;
}
int LuaHost::svCall(lua_State *L, Node *n, const std::string &name) {
    if (!providerState.has("sv") || !svProvider(name)) return -1;
    if (name=="UI.GetMouseOverHex") {
        const J &grid=providerState["sv"]["mouse_grid"];
        require(grid.a.size()==2,"MEASURE-C6-PICK: no qualified screen-to-hex result");
        lua_pushinteger(L,(int)grid[0].num());lua_pushinteger(L,(int)grid[1].num());return 2;
    }
    bool resourceHit=name=="MouseOverStrategicViewResource", click=name=="ProcessStrategicViewMouseClick";
    int arity = name == "ToggleStrategicView" || resourceHit || click ? 0 : 1;
    if (lua_gettop(L) != arity) { ui.issue(name, "invalid arity; zero results, no state change", n); return 0; }
    J &sv = providerState["sv"], &view = providerState["loaded_state"];
    if (resourceHit || click) {
        if (resourceHit && (!view["game_view_present"].boolean() || view["render_mode"].num()!=2)) { lua_pushboolean(L,0);return 1; }
        bool ownHit=false;
        if(resourceHit && c5tResourceHit(*this,ownHit)) { lua_pushboolean(L,ownHit);return 1; }
        const J &hit=sv[resourceHit ? "resource_hit" : "click_consumed"];
        require(hit.type==J::Bool,"MEASURE-C6-PICK: native hit/click result unavailable");push(L,hit);return 1;
    }
    if (name == "ToggleStrategicView" || name == "SetGameViewRenderType") {
        if (!view["game_view_present"].boolean()) return 0;
        int oldMode = (int)view["render_mode"].num();
        int mode = name == "ToggleStrategicView" ? (oldMode == 2 ? 1 : 2) : (int)lua_tointeger(L, 1);
        sv["requested_mode"] = mode;
        view["render_mode"] = mode;
        PendingEvent changed; changed.name = "Events.GameViewTypeChanged";
        changed.args = J::array(); changed.args.add(mode); pending.push_back(changed);
        if (nativeEnabled()) pending.back().args.add(oldMode);
        // The second flag's native producer is UNKNOWN: emit only explicitly supplied state.
        if (sv.has("show_city_banners")) svViewEvent(*this, mode == 2, sv["show_city_banners"].boolean());
        else ui.issue(name, "MEASURE-C6-EVENTS: second strategic flag producer unavailable", n);
    } else if (name == "SetStrategicViewIconSetting") {
        int index = (int)lua_tointeger(L, 1);
        if (index >= 1 && index <= 5) {
            sv["icons"]["units"] = index == 1 || index == 3;
            sv["icons"]["resources"] = index == 1 || index == 4;
            sv["icons"]["improvements"] = index == 1 || index == 5;
            sv["icons"]["split"] = index == 1;
        }
    } else if (name == "SetStrategicViewOverlay") {
        int index = (int)lua_tointeger(L, 1);
        if (index >= 1 && index <= 9) {
            const int modes[] = {0,2,9,3,4,5,6,8,7};
            sv["overlay"] = index; view["native_overlay_mode"] = modes[index-1];
        }
    } else sv[name == "StrategicViewShowFeatures" ? "features" : "fog_drawing"] = lua_toboolean(L, 1) != 0;
    return 0;
}
}
