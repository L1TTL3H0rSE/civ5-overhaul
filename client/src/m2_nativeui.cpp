#include "lua_host.h"
namespace c3 {
static void namedContexts(Node *node, const std::string &name, std::vector<Node *> &found) {
    if (!node || !node->alive) return;
    std::string file = node->source.substr(node->source.find_last_of("/\\") + 1);
    size_t dot = file.find_last_of('.'); if (dot != std::string::npos) file.resize(dot);
    if (node->isContext() && lower(file) == lower(name)) found.push_back(node);
    for (size_t i = 0; i < node->children.size(); ++i) namedContexts(node->children[i], name, found);
}
static void queue(LuaHost &host, const std::string &name, const J &args = J::array()) {
    PendingEvent event; event.name = "Events." + name; event.args = args; host.pending.push_back(event);
}
static J field(J &state, const std::string &key) {
    require(state.has(key), "CL-C4G-UI-SELECTION: state field unavailable: " + key); return state[key];
}
int LuaHost::nativeUICall(lua_State *L, Node *node, const std::string &name) {
    if (!nativeEnabled()) return -1;
    J &local = providerState["native_ui"], &loaded = providerState["loaded_state"];
    if (name == "UIManager.GetNamedContextCount" || name == "UIManager.GetNamedContextByIndex" || name == "UIManager.GetVisibleNamedContext") {
        std::vector<Node *> matches; std::string query = luaL_checkstring(L, 2);
        namedContexts(ui.root, query, matches); namedContexts(ui.tooltipContext, query, matches);
        if (name == "UIManager.GetNamedContextCount") { lua_pushinteger(L, matches.size()); return 1; }
        if (name == "UIManager.GetVisibleNamedContext") {
            for (size_t i = 0; i < matches.size(); ++i) if (matches[i]->visible()) { control(L, matches[i]); return 1; }
            return 0;
        }
        int index = (int)lua_tointeger(L, 3); if (index < 0 || index >= (int)matches.size()) return 0;
        control(L, matches[index]); return 1;
    }
    if (name == "UIManager.PushModal" || name == "UIManager.PopModal" || name == "UIManager.IsModal" || name == "UIManager.IsTopModal") {
        Node *target = luaControl(L, 2); require(target && target->alive, "modal needs live control handle");
        bool found = std::find(ui.modals.begin(), ui.modals.end(), target) != ui.modals.end();
        if (name == "UIManager.IsModal" || name == "UIManager.IsTopModal") {
            lua_pushboolean(L, name == "UIManager.IsModal" ? found : !ui.modals.empty() && ui.modals.back() == target); return 1;
        }
        bool hiding = name == "UIManager.PopModal";
        if (!hiding) ui.modals.push_back(target); else if (found) ui.pendingModalRemoval.push_back(target);
        target->modal = !hiding; target->consume = !hiding;
        if (target->handlers.count("SetShowHideHandler")) {
            J args = J::array(); args.add(hiding); args.add(false); invoke(target, target->handlers["SetShowHideHandler"], args);
        }
        if (hiding) ui.issue(name, "MEASURE-C4G-UI-PHASE: removal queued; native drain phase not qualified", target);
        return 0;
    }
    const char *inputNames[] = {"UIManager.GetControl", "UIManager.GetAlt", "UIManager.GetShift", "UIManager.GetNumPointers", "UI.CtrlKeyDown", "UI.AltKeyDown", "UI.ShiftKeyDown", "UI.IsFocused"};
    const char *inputKeys[] = {"ctrl", "alt", "shift", "num_pointers", "ctrl", "alt", "shift", "focused"};
    for (int i = 0; i < 8; ++i) if (name == inputNames[i]) { push(L, field(local, inputKeys[i])); return 1; }
    if (name == "UIManager.GetMousePos" || name == "UIManager.GetMouseDelta") {
        J value = field(local, name == "UIManager.GetMousePos" ? "mouse_pos" : "mouse_delta");
        require(value.a.size() == 2, "CL-C4G-WORLD-C6: logical mouse pair unavailable");
        lua_pushnumber(L, (float)value[0].num()); lua_pushnumber(L, (float)value[1].num()); return 2;
    }
    if (name == "UI.IsPopupUp") { lua_pushboolean(L, field(local, "popup_counter").num() > 0); return 1; }
    if (name == "UI.incTurnTimerSemaphore" || name == "UI.decTurnTimerSemaphore") {
        // CL5 exports timer readback, but no semaphore mutation command.
        require(!coreHandle && local["game_semaphore"].type == J::Number, "CL-C4G-UI-SELECTION: real turn semaphore mutation bridge unavailable");
        int delta = name == "UI.incTurnTimerSemaphore" ? 1 : -1;
        local["game_semaphore"] = local["game_semaphore"].num() + delta;
        local["popup_counter"] = std::max(0., field(local, "popup_counter").num() + delta); return 0;
    }
    if (name == "UI.IsDiploOrPopupWaiting") {
        int active = (int)field(local, "active_player").num();
        lua_pushboolean(L, active != -1 && (field(local, "popup_counter").num() > 0 || field(loaded, "application_state").num() != 9 || field(local, "diplo_wait").boolean())); return 1;
    }
    const char *empty[] = {"ChangePlotListColumn", "ClearEventMessages", "ExitingToMainMenu", "LookAtCityOffset", "ReleaseLockedCamera", "SetBusy", "SetDiplomacyLocked", "SetFlashing", "SetForcePopup", "SetInAdvancedStart", "VerifyPlotListColumn"};
    for (int i = 0; i < 11; ++i) if (name == std::string("UI.") + empty[i]) return 0;
    const char *falseQueries[] = {"IsDiploLocked", "IsDiplomacyLocked", "IsFlashing", "IsForcePopup", "IsInAdvancedStart", "IsPopupQueued"};
    for (int i = 0; i < 6; ++i) if (name == std::string("UI.") + falseQueries[i]) { lua_pushboolean(L, 0); return 1; }
    if (name == "UI.GetPlotListColumn" || name == "UI.GetPlotListOffset") { lua_pushinteger(L, 0); return 1; }
    if (name == "UI.UpdateCursorType") { lua_pushboolean(L, 1); return 1; }
    const char *stems[] = {"CityScreenViewingMode", "MultiplayerLobbyMode", "EndTurnCounter", "CycleSelectionCounter", "RepeatActionPlayer", "StartDiploRepeatCount", "OfferTradeRepeatCount", "HasMovedUnit", "NoSelectionListCycle", "ForceDiscussionModeQuitOnBack", "DontShowPopups", "CanEndTurn", "CombatFocus"};
    const char *keys[] = {"city_screen_viewing_mode", "multiplayer_lobby_mode", "end_turn_counter", "cycle_selection_counter", "repeat_action_player", "start_diplo_repeat_count", "offer_trade_repeat_count", "has_moved_unit", "no_selection_list_cycle", "force_discussion_mode_quit_on_back", "dont_show_popups", "can_end_turn", "combat_focus"};
    for (int i = 0; i < 13; ++i) {
        std::string stem = stems[i], key = keys[i];
        if (name == "UI.Get" + stem || name == "UI.Is" + stem || name == "UI." + stem) {
            J result = field(local, key);
            if (i == 10) {
                if (coreHandle) {
                    int top = lua_gettop(L); lua_getglobal(L, "Game"); lua_getfield(L, -1, "IsPaused");
                    if (lua_pcall(L, 0, 1, 0)) { std::string error = lua_tostring(L, -1); lua_settop(L, top); throw std::runtime_error(error); }
                    bool paused = lua_toboolean(L, -1) != 0; lua_settop(L, top); result = result.boolean() || paused;
                } else result = result.boolean() || field(local, "game_paused").boolean();
            }
            push(L, result); return 1;
        }
        bool set = name == "UI.Set" + stem, change = name == "UI.Change" + stem;
        if (!set && !change) continue;
        J value = i == 0 || i >= 7 ? J(lua_toboolean(L, 1) != 0) : J((int)lua_tointeger(L, 1));
        if (change) value = field(local, key).num() + value.num();
        if (i == 3) {
            if (field(local, "active_player").num() == -1 || (!field(local, "active_player_turn_active").boolean() && field(local, "network_multiplayer").boolean())) return 0;
        }
        if (i == 4 && value.dump() != field(local, key).dump()) { local["start_diplo_repeat_count"] = 0; local["offer_trade_repeat_count"] = 0; }
        bool changed = !local.has(key) || local[key].dump() != value.dump(); local[key] = value;
        if (changed && i == 11) queue(*this, "EndTurnDirty");
        if (changed && i == 12) { local["dirty"]["2"] = true; local["dirty"]["18"] = true; }
        return 0;
    }
    if (name == "UI.IsDirty") { lua_pushboolean(L, local["dirty"][J((int)lua_tointeger(L, 1)).dump()].boolean()); return 1; }
    if (name == "UI.SetDirty") { local["dirty"][J((int)lua_tointeger(L, 1)).dump()] = lua_toboolean(L, 2) != 0; return 0; }
    if (name == "UI.MakeInterfaceDirty") {
        for (int i = 3; i <= 22; ++i) if (i <= 15 || i == 19 || i >= 21) local["dirty"][J(i).dump()] = true; return 0;
    }
    if (name == "UI.SetInterfaceModeValue") {
        loaded["interface_mode_value"] = (int)lua_tointeger(L, 1);
        local["interface_mode_value"] = loaded["interface_mode_value"];
        if (coreHandle) { syncCoreInput(); refreshCoreUI(); } return 0;
    }
    if (name == "UI.SetInterfaceMode") {
        int oldMode = (int)field(loaded, "interface_mode").num(), mode = (int)lua_tointeger(L, 1);
        if (mode == oldMode) mode = 1;
        if (mode != oldMode) {
            loaded["interface_mode"] = mode; loaded["interface_mode_value"] = -1;
            local["interface_mode"] = mode; local["interface_mode_value"] = -1;
            int kinds[] = {10,14,6,17,23,24,18}; effects["interface_dirty_kinds"] = J::array();
            for (int i = 0; i < 7; ++i) { local["dirty"][J(kinds[i]).dump()] = true; effects["interface_dirty_kinds"].add(kinds[i]); }
            J args = J::array(); args.add(oldMode); args.add(mode); queue(*this, "InterfaceModeChanged", args);
            if (coreHandle) { syncCoreInput(); refreshCoreUI(); }
        }
        return 0;
    }
    if (name == "UI.SetCityScreenUp") {
        require(!coreHandle, "CL-C4G-UI-SELECTION: city blocking/semaphore/refresh mutation bridge unavailable");
        if (field(local, "city_screen_blocked").boolean()) return 0;
        bool value = lua_toboolean(L, 1) != 0, old = field(loaded, "city_screen_up").boolean();
        if (value != old) {
            local["game_semaphore"] = field(local, "game_semaphore").num() + (value ? 1 : -1);
            loaded["city_screen_up"] = value; queue(*this, value ? "SerialEventEnterCityScreen" : "SerialEventExitCityScreen");
        }
        effects["city_screen_refresh_requested"] = true; return 0;
    }
    if (name == "UI.ActivateNotification" || name == "UI.RemoveNotification") {
        coreCommand(name == "UI.ActivateNotification" ? "notification_activate" : "notification_dismiss", -1, (int)lua_tointeger(L, 1), -1, "-"); return 0;
    }
    if (name == "Network.SendUpdatePolicies") {
        int id = (int)lua_tointeger(L, 1); bool policy = lua_toboolean(L, 2) != 0, adopt = lua_toboolean(L, 3) != 0;
        require(adopt, "CL-C4G-GAMECORE-SURFACE: policy removal tuple unsupported by CL5");
        J row = dataRow(policy ? "Policies" : "PolicyBranchTypes", id); require(row["Type"].type == J::String, "policy ID absent");
        coreCommand(policy ? "policy" : "policy_branch", -1, -1, -1, row["Type"].str()); return 0;
    }
    return -1;
}
}
