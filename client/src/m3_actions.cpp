#include "m3.h"
#include "lua_host.h"
namespace c3 {
static J rootRead(LuaHost &host, lua_State *L, const char *code) {
    int top = lua_gettop(L), rc = luaL_loadstring(L, code);
    if (!rc) rc = lua_pcall(L, 0, 1, 0);
    std::string error = rc ? lua_tostring(L, -1) : "";
    J value = rc ? J() : host.get(L, -1); lua_settop(L, top);
    require(rc == 0, "C5b native read: " + error); return value;
}
int m3HandleAction(LuaHost &host,lua_State *L) {
    int id = (int)lua_tointeger(L, 1);
    const J &input = host.providerState["native_ui"];
    lua_getglobal(L, "GameInfoActions"); lua_rawgeti(L, -1, id);
    J action = host.get(L, -1); lua_pop(L, 2);
    J control;std::string toggle;
    if(host.ui.vfs.profile["play"].boolean() && host.ui.vfs.profile["m2"].boolean() &&
       !host.ui.vfs.profile["private_saves"]["root"].str().empty() &&
       action["ControlType"].type==J::Number && action["ControlType"].num()>=0) {
        control=host.dataRow("Controls",action["ControlType"]);
        if(control["Type"].str()=="CONTROL_YIELDS") toggle="ToggleYieldVisibleMode";
        if(control["Type"].str()=="CONTROL_RESOURCE_ALL") toggle="ToggleResourceVisibleMode";
    }
    // Preserve the legacy mission modifier refusal even when CanHandleAction would return false.
    if(toggle.empty()) require(!input["alt"].boolean() && !input["shift"].boolean() && !input["ctrl"].boolean(),
        "C5B-ACTION: modified fortify is not qualified");
    require(action.type == J::Object, "C5b action ID absent from native GameInfoActions");
    if(!toggle.empty()) {
        require(action["Type"].str()==control["Type"].str() && control["ID"].dump()==action["ControlType"].dump(),
            "PLAY map action must match its loaded Controls row");
        const char *fields[]={"AltDown","ShiftDown","CtrlDown"},*flags[]={"alt","shift","ctrl"};
        for(int i=0;i<3;++i) {
            require(control[fields[i]].type==J::Number && (control[fields[i]].num()==0 || control[fields[i]].num()==1) &&
                action[fields[i]].type==J::Bool && action[fields[i]].boolean()==(control[fields[i]].num()!=0),
                "PLAY map action modifiers differ from loaded Controls");
            require(input[flags[i]].boolean()==action[fields[i]].boolean(),"PLAY map action modifier mismatch");
        }
    }
    lua_getglobal(L, "Game"); lua_getfield(L, -1, "CanHandleAction");
    lua_pushinteger(L, id); lua_pushnil(L); lua_pushboolean(L, 0);
    if (lua_pcall(L, 3, 1, 0)) throw std::runtime_error(lua_tostring(L, -1));
    bool allowed = lua_toboolean(L, -1) != 0; lua_pop(L, 2);
    if (!allowed) return 0;
    if(!toggle.empty()) {
        if(L==host.state) {
            // Root hotkeys have no OptionsManager/Events globals; use the loaded UI context.
            require(host.ui.root && host.ui.root->alive && host.contexts.count(host.ui.root),"PLAY map action requires loaded UI context");
            host.evaluate(host.ui.root,"UI."+toggle+"();return true");
        } else rootRead(host,L,("UI."+toggle+"();return true").c_str());
        J trace=J::object();trace["action_id"]=id;trace["control"]=control["Type"];trace["scope"]="own PLAY map display only";
        if(!host.effects.has("play_map_actions")) host.effects["play_map_actions"]=J::array();
        host.effects["play_map_actions"].add(trace);return 0;
    }
    if(action["InterfaceModeType"].type==J::Number && action["InterfaceModeType"].num()>=0) {
        J mode=host.dataRow("InterfaceModes",action["InterfaceModeType"]);
        require(mode["Type"].str()=="INTERFACEMODE_MOVE_TO" && action["Type"].str()==mode["Type"].str() &&
            mode["ID"].dump()==action["InterfaceModeType"].dump() && mode["Mission"].str()=="MISSION_MOVE_TO" &&
            mode["SelectAll"].type==J::Number && mode["SelectAll"].num()==0 &&
            mode["SelectType"].type==J::Number && mode["SelectType"].num()==0 &&
            action["MissionType"].type==J::Number && action["MissionType"].num()==-1 &&
            action["ConfirmCommand"].type==J::Bool && !action["ConfirmCommand"].boolean(),
            "C5B-ACTION: only the loaded single-unit move interface mode is qualified");
        std::string id=action["InterfaceModeType"].dump();
        // M chooses a target mode; the original WorldView submits the mission after the tile click.
        rootRead(host,L,("if UI.CanDoInterfaceMode("+id+") then UI.SetInterfaceMode("+id+") end return true").c_str());
        return 0;
    }
    J mission = host.dataRow("Missions", action["MissionType"]);
    std::string command = m3MissionCommand(action, mission);
    J selected = rootRead(host, L, "local u=assert(UI.GetHeadSelectedUnit()); assert(u:GetOwner()==Game.GetActivePlayer() and not u:IsDelayedDeath()); return {id=u:GetID(),owner=u:GetOwner()} ");
    J trace = J::object(); trace["action_id"] = id; trace["action"] = action;
    trace["selection"] = selected; trace["mission_alt"] = false; trace["mission_shift"] = false;
    if (!host.effects.has("m3_actions")) host.effects["m3_actions"] = J::array();
    host.effects["m3_actions"].add(trace);
    host.coreCommand(command, (int)selected["id"].num(), -1, -1, "-");
    rootRead(host, L, "UI.SetInterfaceMode(InterfaceModeTypes.INTERFACEMODE_SELECTION); return true");
    return 0;
}
int m3ActionCall(LuaHost &host, lua_State *L, const std::string &name) {
    if (!host.coreHandle) return -1;
    if (name == "Game.CanHandleAction" || name == "Game.CanDoControl") {
        host.syncCoreInput();
        require(host.services.count("C5b.native." + name) != 0, "C5b original predicate missing");
        int argc = lua_gettop(L);
        lua_rawgeti(L, LUA_REGISTRYINDEX, host.services["C5b.native." + name]); lua_insert(L, 1);
        if (lua_pcall(L, argc, LUA_MULTRET, 0)) throw std::runtime_error(lua_tostring(L, -1));
        return lua_gettop(L);
    }
    if (name == "Game.HandleAction") {host.syncCoreInput();return m3HandleAction(host,L);}
    if (name == "Player.EndTurnsForReadyUnits") {
        int top = lua_gettop(L); require(top >= 1 && lua_istable(L, 1), "C5b native Player receiver required");
        lua_getfield(L, 1, "__instance"); void *instance = lua_touserdata(L, -1); lua_pop(L, 1);
        require(instance != NULL, "C5b Player instance required");
        J active = rootRead(host, L, "return Game.GetActivePlayer()");
        lua_getglobal(L, "Players"); lua_rawgeti(L, -1, (int)active.num()); lua_getfield(L, -1, "__instance");
        bool same = lua_touserdata(L, -1) == instance; lua_pop(L, 3);
        require(same, "C5b end-ready helper requires the native active Player");
        bool linked = lua_toboolean(L, 2) != 0; host.refreshCoreUI();
        const J &units = host.providerState["cl5_ui"]["native"]["units"]; bool candidate = false;
        require(units.type == J::Array, "C5b ready-unit native readback missing");
        for (size_t i = 0; i < units.a.size(); ++i) {
            require(units[i]["ready"].type == J::Number && units[i]["linked"].type == J::Number,
                "C5b ready/linked native flags missing");
            candidate |= units[i]["ready"].num() != 0 && (!linked || units[i]["linked"].num() != 0);
        }
        if (candidate) host.coreCommand("end_ready_units", -1, linked ? 1 : 0, -1, "-");
        else {
            J row = J::object(); row["provider"] = name; row["linked_only"] = linked;
            row["outcome"] = "native helper no-op: no ready unit in requested set";
            if (!host.effects.has("m3_helpers")) host.effects["m3_helpers"] = J::array(); host.effects["m3_helpers"].add(row);
        }
        lua_settop(L, top); return 1; // CvLuaPlayer preserves the existing top value, including omitted-argument arity.
    }
    if (name == "Game.DoControl") {
        int id = (int)lua_tointeger(L, 1); host.syncCoreInput();
        J expected = rootRead(host, L, "return GameInfoTypes.CONTROL_ENDTURN");
        require(expected.type == J::Number && id == expected.num(), "C5B-CONTROL: only canonical CONTROL_ENDTURN is qualified");
        lua_getglobal(L, "Game"); lua_getfield(L, -1, "CanDoControl"); lua_pushinteger(L, id);
        if (lua_pcall(L, 1, 1, 0)) throw std::runtime_error(lua_tostring(L, -1));
        bool allowed = lua_toboolean(L, -1) != 0; lua_pop(L, 2);
        if (allowed) host.coreCommand("end_turn", -1, -1, -1, "-");
        return 0;
    }
    return -1;
}
}
