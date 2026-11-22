#include "lua_host.h"
#include "m3.h"
#include "c5t_world.h"
#include "play_pathfinder.h"
namespace c3 {
int preGamePlayers(LuaHost &host, lua_State *L, const J &slots) {
    require(slots.type == J::Array && slots.a.size() == 64, "C4-SESSION-09: complete PreGame slots required");
    J result = J::array(); host.effects["matchmaking_localization_calls"] = J::array();
    for (int player = 0; player < 63; ++player) {
        const J &slot = slots[player];
        require(slot["player"].num(-1) == player && slot["claim"].type == J::Number, "PreGame slot identity/claim required");
        if (slot["claim"].num() != 1 && slot["claim"].num() != 2) continue;
        require(slot["nickname"].type == J::String, "PreGame nickname required");
        J row = J::object(); row["playerID"] = player; row["playerName"] = slot["nickname"];
        if (slot["nickname"].str().empty()) {
            require(slot["status"].type == J::Number, "PreGame fallback-name status required");
            bool human = slot["status"].num() == 3; J args = J::array(); if (human) args.add(player + 1);
            std::string key = human ? "TXT_KEY_MULTIPLAYER_DEFAULT_PLAYER_NAME" : "TXT_KEY_AI_NICKNAME";
            require(host.ui.locale.has(key), "C4-SESSION-09: qualified localized fallback name unavailable");
            J call = J::object(); call["key"] = key; call["args"] = args; host.effects["matchmaking_localization_calls"].add(call);
            row["playerName"] = host.ui.locale.lookup(key, args);
            require(host.ui.locale.diagnostic.empty(), host.ui.locale.diagnostic);
        }
        result.add(row);
    }
    if (result.a.empty()) return 0;
    host.push(L, result); return 1;
}
bool LuaHost::loadedProvider(const std::string &name) {
    const char *names[] = {"Modding.GetActivatedModEntryPoints", "Modding.GetEvaluatedFilePath", "Modding.GetActivatedMods",
        "Network.GetSynchRandSeed", "Network.GetMapRandSeed", "Modding.GetModProperty", "Steam.GetMaxCloudSaves",
        "UI.WaitingForRemotePlayers", "UI.GetMouseOverHex", "PreGame.GetSlotClaim", "Matchmaking.GetPlayerList", "Network.SendResearch",
        "UI.GetHeadSelectedUnit", "UI.GetSelectedUnitID", "UI.GetHeadSelectedCity", "UI.GetScratchDeal",
        "UI.IsLoadedGame", "UI.GetCurrentGameState", "UI.GetInterfaceMode", "UI.IsCityScreenUp",
        "UI.GetUnitPortraitIcon", "UI.GetUnitFlagIcon", "UI.RequestMinimapBroadcast", "UI.RebroadcastNotifications", "UI.LocationSelect", "UI.SendPathfinderUpdate"};
    for (int i = 0; i < sizeof(names)/sizeof(*names); ++i) if (name == names[i]) return true;
    return false;
}
int LuaHost::loadedCall(lua_State *L, Node *n, const std::string &name) {
    if (providerState["cold_frontend"].boolean() && !coreHandle) return -1;
    if (!ui.vfs.profile["m2"].boolean() && !providerState.has("loaded_state")) return -1;
    const J &state = providerState["loaded_state"];
    int at = lua_istable(L, 1) ? 2 : 1;
    if (name == "Modding.GetModProperty") {
        J args = J::array(); args.add(luaL_checkstring(L, 1)); args.add((int)luaL_checkinteger(L, 2)); args.add(luaL_checkstring(L, 3));
        std::string path = providerState["mods_database"].str();
        require(!path.empty(), "UNKNOWN selected ModProperties registry"); requireOutputPath(path);
        Database db(path, false, false, ui.vfs.profile.has("c4j_vfs") ? ui.vfs.profile["core"]["bundle_files"]["r1_sqlite.dll"] : J()); Statement *query = NULL;
        try { query = new Statement(db, "SELECT Value FROM ModProperties WHERE ModID=? AND Version=? AND Name=? LIMIT 1"); }
        catch (const std::exception &) { return 0; }
        J row; bool found;
        try { query->bind(args); found = query->next(row); } catch (...) { delete query; throw; }
        delete query;
        if (!found) return 0;
        require(row["Value"].type == J::String, "UNKNOWN NULL/non-text ModProperties Value");
        push(L, row["Value"]); return 1;
    }
    if (name == "Steam.GetMaxCloudSaves") { lua_pushinteger(L, 10); return 1; }
    if (name == "UI.LocationSelect") return c5tLocationSelect(*this, L);  // C5t: C6f map selection rule only
    if (name == "UI.SendPathfinderUpdate") return playSendPathfinderUpdate(*this, L);
    if (name == "UI.WaitingForRemotePlayers") {
        require(state["waiting_for_remote_players"].type == J::Bool, "UNKNOWN SESSION-REMOTE-WAIT producer");
        push(L, state["waiting_for_remote_players"]); return 1;
    }
    if (name == "UI.GetMouseOverHex") {
        const J &hex = state["mouse_over_hex"];
        require(hex.a.size() == 2 && hex[0].type == J::Number && hex[1].type == J::Number, "UNKNOWN C6 mouse-over coordinate provider");
        lua_pushinteger(L, (int)hex[0].num()); lua_pushinteger(L, (int)hex[1].num()); return 2;
    }
    if (name == "Matchmaking.GetPlayerList") {
        require(!coreHandle && providerState["pregame_provider"]["available"].boolean(), "CL6-PREGAME: current slot/name provider required");
        return preGamePlayers(*this, L, providerState["pregame_provider"]["slots"]);
    }
    if (name == "PreGame.GetSlotClaim")
        throw std::runtime_error("CL6-PREGAME: loaded slot read requires the installed native PreGame table");
    if (name == "Network.SendResearch") {
        J tuple = J::array(); for (int i = 1; i <= 3; ++i) tuple.add((int)lua_tointeger(L, i));
        tuple.add(lua_toboolean(L, 4) != 0);
        if (!effects.has("research_requested_tuples")) effects["research_requested_tuples"] = J::array();
        effects["research_requested_tuples"].add(tuple);
        // C5u (CL24 row 55): inside a returned mandatory choice the engine's own CL9 Network.SendResearch stages
        // research_choice in the response transaction (a plain submit is refused there), as for SendUpdateCityCitizens.
        if (coreHandle && providerState["m3_pending"].boolean() && providerState["m3_decision_kind"].str() == "mandatory_choice") {
            lua_settop(L, 4); lua_getglobal(this->state, "Network"); lua_xmove(this->state, L, 1);
            require(lua_istable(L, -1), "CL9 Network table absent"); lua_getfield(L, -1, "SendResearch"); lua_remove(L, -2);
            require(lua_isfunction(L, -1), "CL9 Network.SendResearch absent"); lua_insert(L, 1);
            lua_call(L, 4, 0); return 0;
        }
        sendResearch(tuple); return 0;
    }
    if (name == "Modding.GetActivatedMods") {
        std::string path = providerState["mods_database"].str();
        require(!path.empty(), "UNKNOWN activated-mod database"); requireOutputPath(path);
        Database db(path, false, false, ui.vfs.profile.has("c4j_vfs") ? ui.vfs.profile["core"]["bundle_files"]["r1_sqlite.dll"] : J()); Statement *query = NULL;
        try { query = new Statement(db, "SELECT ModID, Version from Mods where Mods.Activated = 1"); }
        catch (const std::exception &) { return 0; }
        J rows = J::array(), row;
        try {
            while (query->next(row)) {
                if (clientModExcluded(ui.vfs.profile, row["ModID"], row["Version"])) continue;
                J mod = J::object(); mod["ID"] = row["ModID"]; mod["Version"] = row["Version"]; rows.add(mod);
            }
        } catch (...) { delete query; throw; }
        delete query; push(L, rows); return 1;
    }
    if (name == "Network.GetSynchRandSeed" || name == "Network.GetMapRandSeed")
        throw std::runtime_error("UNKNOWN CL4-PREGAME: supplied core ABI has no valid PreGame seed interface; no zero fallback");
    if (name == "Modding.GetActivatedModEntryPoints") {
        J args = J::array(); args.add(luaL_checkstring(L, 1));
        J rows = modRows(ui.vfs.profile.has("c4j_vfs") ?
            "SELECT * FROM ModEntryPoints inner join Mods on ModEntryPoints.ModID = Mods.ModID and ModEntryPoints.Version = Mods.Version WHERE Mods.Activated = 1 AND ModEntryPoints.Type = ?" :
            "SELECT e.* FROM ModEntryPoints e JOIN Mods m ON e.ModID=m.ModID AND e.Version=m.Version WHERE m.Activated=1 AND e.Type=?", args);
        for (size_t i = 0; i < rows.a.size();)
            if (clientModExcluded(ui.vfs.profile, rows[i]["ModID"], rows[i]["Version"])) rows.a.erase(rows.a.begin() + i);
            else ++i;
        if (nativeEnabled()) effects["addin_declarations"][args[0].str()] = rows;
        int id = (int)iterators.size(); iterators.push_back(rows); iteratorPositions.push_back(0);
        closure(L, n, "ScenarioIterator." + J(id).dump()); return 1;
    }
    if (name == "Modding.GetEvaluatedFilePath") {
        J args = J::array(); args.add(luaL_checkstring(L, 1)); args.add((int)luaL_checkinteger(L, 2)); args.add(luaL_checkstring(L, 3));
        J rows = modRows("SELECT ModID,Version,Path,md5,EvaluatedPath FROM ModFiles WHERE ModID=? AND Version=? AND Path=?", args);
        if (rows.a.empty()) return 0;
        push(L, rows[0]); return 1;
    }
    if (name == "UI.GetHeadSelectedUnit" || name == "UI.GetSelectedUnitID" || name == "UI.GetHeadSelectedCity") {
        std::string key = name == "UI.GetHeadSelectedCity" ? "selected_city" : "selected_unit";
        require(state.has(key), "CL-C4G-UI-SELECTION: selection provider state unavailable");
        const J &selected = state[key];
        if (name == "UI.GetSelectedUnitID") { push(L, selected.type == J::Null ? J(-1) : selected["id"]); return 1; }
        require(selected.type == J::Null || (key == "selected_unit" && selected["delayed_death"].boolean()),
                "UNKNOWN CL2 selected-object push bridge (non-null selection)");
        lua_pushnil(L); return 1;
    }
    if (name == "UI.GetScratchDeal") {
        if (state.has("scratch_deal") && state["scratch_deal"].type == J::Null) { lua_pushnil(L); return 1; }
        throw std::runtime_error("CL-C4G-UI-SELECTION: scratch-deal object push bridge unavailable; cold-menu nil is not loaded state");
    }
    if (name == "InStrategicView" || name == "GetGameViewRenderType" || name == "IsGameCoreBusy") {
        if (lua_gettop(L) != 0) { ui.issue(name, "invalid arity; zero results", n); return 0; }
        if (name == "IsGameCoreBusy") {
            require(state.has("core_busy"), "UNKNOWN core busy provider/thread"); push(L, state["core_busy"]); return 1;
        }
        require(state["game_view_present"].type == J::Bool, "CL-C4G-WORLD-C6: loaded renderer is unwired; native absent-view branch is not applicable");
        int mode = 0;
        if (state["game_view_present"].boolean()) {
            require(state["render_mode"].type == J::Number, "UNKNOWN view render mode"); mode = (int)state["render_mode"].num();
        }
        push(L, name == "InStrategicView" ? J(mode == 2) : J(mode)); return 1;
    }
    const char *queries[] = {"UI.IsLoadedGame", "UI.GetCurrentGameState", "UI.GetInterfaceMode", "UI.IsCityScreenUp"};
    const char *keys[] = {"loaded_game", "application_state", "interface_mode", "city_screen_up"};
    for (int i = 0; i < 4; ++i) if (name == queries[i]) {
        require(state.has(keys[i]), "UNKNOWN loaded-state field: " + std::string(keys[i]));
        push(L, i == 1 && state[keys[i]].type == J::Null ? J(-1) : state[keys[i]]); return 1;
    }
    if (name == "UI.GetUnitPortraitIcon" || name == "UI.GetUnitFlagIcon") {
        int type = -1, owner = -1;
        if (lua_type(L, 1) == LUA_TNUMBER) { type = (int)lua_tointeger(L, 1); if (lua_type(L, 2) == LUA_TNUMBER) owner = (int)lua_tointeger(L, 2); }
        else {
            require(coreHandle && lua_istable(L, 1), "CL-C4G-UI-SELECTION: real core Unit wrapper required");
            lua_getfield(L, 1, "__instance"); bool instance = lua_islightuserdata(L, -1); lua_pop(L, 1);
            require(instance, "CL-C4G-UI-SELECTION: Unit has no live core instance");
            const char *methods[] = {"GetUnitType", "GetOwner"}; int values[2];
            for (int i = 0; i < 2; ++i) {
                lua_getfield(L, 1, methods[i]); lua_pushvalue(L, 1);
                if (lua_pcall(L, 1, 1, 0)) throw std::runtime_error(lua_tostring(L, -1));
                require(lua_type(L, -1) == LUA_TNUMBER, "Unit icon native getter returned nonnumber"); values[i] = (int)lua_tointeger(L, -1); lua_pop(L, 1);
            }
            type = values[0]; owner = values[1];
        }
        if (owner >= 0) {
            if (coreHandle) return m3UnitIcon(*this, L, type, owner, name == "UI.GetUnitPortraitIcon");
            const J &overrides = providerState["unit_icon_overrides"];
            require(overrides.type == J::Object, "CL-C4G-UI-SELECTION: owner art override bridge missing; unit=" + J(type).dump() + " owner=" + J(owner).dump());
            const J &override = overrides[J(owner).dump()][J(type).dump()][name == "UI.GetUnitPortraitIcon" ? "portrait" : "flag"];
            if (override.a.size() == 2 && override[0].num(-1) >= 0) { push(L, override[0]); push(L, override[1]); return 2; }
        }
        J row = dataRow("Units", type);
        bool portrait = name == "UI.GetUnitPortraitIcon";
        push(L, row.type == J::Null ? J(-1) : row[portrait ? "PortraitIndex" : "UnitFlagIconOffset"]);
        push(L, row.type == J::Null ? J("") : row[portrait ? "IconAtlas" : "UnitFlagAtlas"]); return 2;
    }
    if (name == "GetStrategicViewOverlays" || name == "GetStrategicViewIconSettings") {
        const char *overlays[] = {"NONE", "CULTURE", "PASSABLE_TERRAIN", "UNIT_CULTURE", "UNIT_TYPE", "UNIT_DOMAIN", "UNIT_COMBAT_TYPE", "TRADE_ROUTES", "RESOURCES"};
        const char *icons[] = {"ALL", "NONE", "UNITS", "RESOURCES", "IMPROVEMENTS"};
        bool overlay = name == "GetStrategicViewOverlays"; J list = J::array();
        for (int i = 0; i < (overlay ? 9 : 5); ++i) list.add(std::string(overlay ? "TXT_KEY_SV_OVERLAY_" : "TXT_KEY_SV_ICONS_") + (overlay ? overlays[i] : icons[i]));
        push(L, list); return 1;
    }
    if (name == "UI.RequestMinimapBroadcast")
        throw std::runtime_error("UNKNOWN minimap resource/metadata provider; no texture handle created");
    if (name == "UI.RebroadcastNotifications")
        throw std::runtime_error("UNKNOWN CL2 notification rebroadcast/update callback transport");
    return -1;
}
}
