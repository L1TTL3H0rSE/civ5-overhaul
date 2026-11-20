#include "m2.h"
#include "play3d.h"
#include "m3.h"
#include "sv_gate.h"
#include "../../host/core/civ5core64.h"
namespace c3 {
void m2Trace(LuaHost &host, const std::string &stage, const J &value);
int preGamePlayers(LuaHost &host, lua_State *L, const J &slots);
template<class T> static T bridge(const char *name) {
    T result = (T)GetProcAddress(GetModuleHandleA("civ5core64.dll"), name);
    require(result != NULL, std::string("CL4 export missing: ") + name);
    return result;
}
static void accepted(int result) {
    if (!result) throw std::runtime_error(bridge<decltype(&civ5core_last_error)>("civ5core_last_error")());
}
static J copied(const char *json) { accepted(json != NULL); return parseJson(json); }
int cl6ProviderCall(LuaHost &host, lua_State *L, const std::string &name) {
    if (!host.coreHandle) return -1;
    if (name == "UI.LookAt" && (host.camera3d.connected || (play3d() && host.providerState["play3d"].boolean()))) return c6LookAt(host,L);
    if (name == "UI.LookAt" || name == "UI.LookAtSelectionPlot") {
        // CL18: camera requests of the map line (client-provided). The M3 HUD has no map camera: recorded, move NOT RUN.
        J row = J::object(); row["api"] = name; row["argc"] = lua_gettop(L); row["camera_move"] = "NOT RUN: no map camera in the M3 HUD";
        if (host.effects["c5n_camera_requests"].type != J::Array) host.effects["c5n_camera_requests"] = J::array();
        host.effects["c5n_camera_requests"].add(row); return 0;
    }
    const char *key = name == "Network.GetSynchRandSeed" ? "sync_seed" :
        name == "Network.GetMapRandSeed" ? "map_seed" : name == "getEndTurnTimerLength" ? "end_turn_timer_length" : NULL;
    if (!key && name != "Matchmaking.GetPlayerList") return -1;
    J pregame = copied(bridge<decltype(&civ5core_pregame)>("civ5core_pregame")(host.coreHandle));
    if (name == "Matchmaking.GetPlayerList") return preGamePlayers(host, L, pregame["slots"]);
    require(pregame[key].type == J::Number, "CL6 PreGame numeric read unavailable");
    lua_pushnumber(L, name == "getEndTurnTimerLength" ? (float)pregame[key].num() : pregame[key].num()); return 1;
}
J ordinaryResearchFields(const J &legal, const J &tuple) {
    require(tuple["discover"].num(-1) == 0 && tuple["stealFrom"].num() == -1 &&
        tuple["shift"].type == J::Bool && !tuple["shift"].boolean(), "R12-RESEARCH-TUPLE required for free/theft/queued research");
    require(legal["phase"].str() == "human_active", "ordinary research requires current human-active legal boundary");
    const char *keys[] = {"next_sequence", "turn", "player"};
    for (int i = 0; i < 3; ++i) require(legal[keys[i]].type == J::Number && legal[keys[i]].num() >= (i == 0 ? 1 : 0) &&
        legal[keys[i]].num() == floor(legal[keys[i]].num()), "ordinary research legal envelope integer required");
    std::string symbol = tuple["tech_symbol"].str();
    require(symbol.substr(0, 5) == "TECH_" && symbol.find_first_not_of("ABCDEFGHIJKLMNOPQRSTUVWXYZ_0123456789") == std::string::npos,
        "qualified technology symbol required");
    J fields = J::array(); fields.add("1"); fields.add(legal["next_sequence"].dump()); fields.add(legal["turn"].dump());
    fields.add(legal["phase"]); fields.add(legal["player"].dump()); fields.add("-1"); fields.add("research");
    fields.add("-1"); fields.add("-1"); fields.add(symbol); return fields;
}
void LuaHost::sendResearch(const J &tuple) {
    if (nativeEnabled()) {
        require(tuple.a.size() == 4, "CL-C4G-GAMECORE-SURFACE: four research fields required");
        J technology = dataRow("Technologies", tuple[0]);
        std::string symbol = tuple[0].num() == -1 ? "NO_TECH" : technology["Type"].str();
        require(!symbol.empty(), "research technology ID is absent from the loaded database");
        coreCommand("research_choice", tuple[3].boolean() ? 1 : 0, (int)tuple[1].num(), (int)tuple[2].num(), symbol);
        return;
    }
    require(tuple.a.size() == 4 && tuple[1].num() == 0 && tuple[2].num() == -1 && !tuple[3].boolean(),
        "R12-RESEARCH-TUPLE required for free/theft/queued research; no reduced command sent");
    require(coreHandle != 0, "NOT RUN: live CL3 research provider absent");
    require(coreFailure.empty(), coreFailure);
    J technology = dataRow("Technologies", tuple[0]), input = J::object();
    input["tech_symbol"] = technology["Type"]; input["discover"] = tuple[1]; input["stealFrom"] = tuple[2]; input["shift"] = tuple[3];
    const char *raw = bridge<decltype(&civ5core_legal_commands)>("civ5core_legal_commands")(coreHandle);
    if (!raw) { coreFailure = bridge<decltype(&civ5core_last_error)>("civ5core_last_error")(); throw std::runtime_error(coreFailure); }
    J legal = parseJson(raw), fields = ordinaryResearchFields(legal, input); std::string request;
    for (size_t i = 0; i < fields.a.size(); ++i) request += (i ? " " : "") + fields[i].str();
    int matches = 0;
    for (size_t i = 0; i < legal["commands"].a.size(); ++i) if (legal["commands"][i]["request"].str() == request) ++matches;
    require(matches == 1, "research intent absent/ambiguous in current exact CL3 legal commands");
    svDiskGate("C4f ordinary research native audit snapshots");
    raw = bridge<decltype(&civ5core_submit)>("civ5core_submit")(coreHandle, request.c_str());
    J reply = raw ? parseJson(raw) : J();
    J record = J::object(); record["tuple"] = tuple; record["request"] = request; record["reply"] = reply;
    effects["research_commands"].add(record);
    if (!raw || reply["status"].str() == "error")
        coreFailure = raw ? reply["error"].str("CL3 research failed") : bridge<decltype(&civ5core_last_error)>("civ5core_last_error")();
    if (!coreFailure.empty()) effects["core_failure"] = coreFailure;
    writeJson("client/out/m2-research.json", effects);
    require(coreFailure.empty(), coreFailure);
    require(reply["status"].str() == "ok", "CL3 research refused: " + reply.dump());
}
J LuaHost::coreCommand(const std::string &type, int unit, int x, int y, const std::string &symbol) {
    require(coreHandle && coreFailure.empty(), "CL-C4G-GAMECORE-SURFACE: shared healthy core required " + coreFailure);
    require(!providerState["command_inflight"].boolean(), "C5b recursive command submission refused");
    J legal = copied(bridge<decltype(&civ5core_legal_commands)>("civ5core_legal_commands")(coreHandle));
    J stamp = commandStamp(legal, coreHandle);
    if (providerState["command_input"].type != J::Null) stamp = providerState["command_input"]["stamp"];
    std::string request = commandRequest(legal, stamp, coreHandle, type, unit, x, y, symbol);
    require(providerState["last_command_request"].str() != request, "C5b duplicate command envelope refused");
    svDiskGate("CL5 client command audit snapshots");
    if (effects["cl5_commands"].type == J::Null) effects["cl5_commands"] = J::array();
    J record = J::object(); record["request"] = request; record["stamp"] = stamp;
    record["origin"] = providerState["command_origin"].str("original Lua provider");
    record["input"] = providerState["command_input"]; record["before_ui"] = copied(bridge<decltype(&civ5core_ui_state)>("civ5core_ui_state")(coreHandle));
    for (size_t i = calls.a.size(); i > 0; --i) if (!calls[i-1].has("exit_sequence")) { record["provider"] = calls[i-1]; break; }
    // Interactive end-turn consumes its one player_v1 envelope inside the shared core.
    require(type != "end_turn" || providerState["core_owner_thread"].num() == GetCurrentThreadId(), "C5b end turn requires the opening thread");
    providerState["command_inflight"] = true;
    record["transport"] = type == "end_turn" ? "civ5core_end_turn_interactive" : "civ5core_submit";
    const char *raw = type == "end_turn" ?
        bridge<decltype(&civ5core_end_turn_interactive)>("civ5core_end_turn_interactive")(coreHandle, 90000) :
        bridge<decltype(&civ5core_submit)>("civ5core_submit")(coreHandle, request.c_str());
    // Copy either the borrowed reply or error before any other ABI call.
    std::string result = raw ? raw : bridge<decltype(&civ5core_last_error)>("civ5core_last_error")();
    providerState["command_inflight"] = false; providerState["last_command_request"] = request;
    J reply;
    if (raw) try { reply = parseJson(result); }
    catch (const std::exception &e) { coreFailure = std::string("CL5 malformed reply: ") + e.what(); record["raw_reply"] = result; }
    record["reply"] = reply;
    if (!raw) record["last_error"] = result;
    record["outcome"] = !raw ? J("NULL") : coreFailure.empty() ? reply["status"] : J("INVALID_JSON");
    if (coreFailure.empty()) coreFailure = m3ReplyFailure(reply, raw == NULL, result, type == "end_turn");
    if (coreFailure.empty()) {
        providerState["m3_pending"] = reply["status"].str() == "pending_decision";
        providerState["m3_decision_kind"] = reply["decision_kind"];
        providerState["m3_blocking_type"] = reply["blocking_type"];  // C5r: which chooser answers a returned mandatory choice
        record["after_legal"] = copied(bridge<decltype(&civ5core_legal_commands)>("civ5core_legal_commands")(coreHandle));
        record["after_ui"] = copied(bridge<decltype(&civ5core_ui_state)>("civ5core_ui_state")(coreHandle));
        if (providerState["command_input"].type != J::Null && !providerState["m3_pending"].boolean())
            providerState["command_input"]["stamp"] = commandStamp(record["after_legal"], coreHandle);
    }
    if (!coreFailure.empty()) record["terminal_error"] = coreFailure;
    effects["cl5_commands"].add(record);
    writeJson("client/out/m3-commands.json", effects["cl5_commands"]);
    require(coreFailure.empty(), coreFailure);
    // C5j: End Turn may return the next turn's mandatory choice (H130); that is the boundary, not a failure.
    if (type == "end_turn" && providerState["m3_pending"].boolean() && reply["decision_kind"].str() == "mandatory_choice" &&
        providerState["c5j_end_turn_boundary"].boolean()) return reply;
    // C5o M4: any returned decision ends the click; the M4 loop names the state (answer or stop).
    if (type == "end_turn" && providerState["m3_pending"].boolean() && providerState["c5o_m4"].boolean()) return reply;
    require(!providerState["m3_pending"].boolean(), "C5B-PENDING: native decision retained without an answer; original popup/read bridge required; ordinary Lua is idle-only on CL6");
    require(reply["status"].str() == "ok", "CL5 command refused: " + reply.dump());
    refreshCoreUI(); return reply;
}
void LuaHost::refreshCoreUI() {
    require(coreHandle != 0, "CL-C4G-UI-SELECTION: no shared core");
    J read = copied(bridge<decltype(&civ5core_ui_read)>("civ5core_ui_read")(coreHandle));
    providerState["cl5_ui"] = copied(bridge<decltype(&civ5core_ui_state)>("civ5core_ui_state")(coreHandle));
    providerState["cl5_timer"] = copied(bridge<decltype(&civ5core_turn_timer)>("civ5core_turn_timer")(coreHandle));
    effects["cl6_hud_readback"] = copied(bridge<decltype(&civ5core_hud_ui)>("civ5core_hud_ui")(coreHandle));
    J &loaded = providerState["loaded_state"];
    loaded["selected_unit"] = read["unit"]; loaded["selected_city"] = read["city"];
    const char *fields[] = {"interface_mode", "interface_mode_value", "city_screen_up"};
    for (int i = 0; i < 3; ++i) { require(read.has(fields[i]), "CL5 UI field missing"); loaded[fields[i]] = read[fields[i]]; }
    effects["cl5_ui_readback"] = providerState["cl5_ui"]; effects["cl5_timer_readback"] = providerState["cl5_timer"];
}
J notificationArgs(const J &row) {
    const char *keys[] = {"id", "type", "text", "summary", "data", "extra", "player"};
    J fields = J::object(), args = J::array();
    for (size_t i = 0; i < row["payload"].a.size(); ++i) fields[row["payload"][i]["name"].str()] = row["payload"][i]["value"];
    // C5m: the engine names ui.RemoveNotification's payload after ICvUserInterface2::RemoveNotification(int iID, PlayerTypes ePlayer).
    if (row["name"].str() == "ui.RemoveNotification" && !fields.has("id")) { fields["id"] = fields["iID"]; fields["player"] = fields["ePlayer"]; }
    require(fields["id"].type == J::Number && fields["player"].type == J::Number, "CL4 notification ID/player payload contract");
    if (row["name"].str() == "ui.AddNotification") {
        for (int i = 0; i < 7; ++i) {
            require(fields.has(keys[i]), "CL4 notification field missing: " + std::string(keys[i]));
            require(fields[keys[i]].type == (i == 2 || i == 3 ? J::String : J::Number), "CL4 notification scalar type");
            args.add(fields[keys[i]]);
        }
    } else {
        require(row["name"].str() == "ui.RemoveNotification", "CL4 notification event name");
        args.add(fields["id"]); args.add(fields["player"]);
    }
    return args;
}
// C5n: resume rows are delivered ONLY from this table, transcribed from a bundle's CONTRACT (CL18 INTERIM).
// Entry: {"callback": engine name, "match": {payload field: value, all equal}, "event": Lua event,
// "args": [payload field names in Lua argument order], "source": contract row}. Unmatched rows stay NOT RUN.
// CL18 INTERIM resume contract (host/CONTRACT.md "CL18", core 005f3b0d): the direct rows. setDirty, setInterfaceMode,
// the cycle counter and native selection changes are frame rules (pumpCoreCallbacks), not table rows.
static const char *const RESUME_CONTRACT = "["
    "{\"callback\":\"ui.PublishActivePlayerTurnStart\",\"match\":{},\"event\":\"Events.ActivePlayerTurnStart\",\"args\":[],\"source\":\"CL18\"},"
    "{\"callback\":\"ui.PublishActivePlayerTurnEnd\",\"match\":{},\"event\":\"Events.ActivePlayerTurnEnd\",\"args\":[],\"source\":\"CL18\"},"
    "{\"callback\":\"ui.SetEndTurnBlockingChanged\",\"match\":{},\"event\":\"Events.EndTurnBlockingChanged\",\"args\":[\"ePrevBlockingType\",\"eNewBlockingType\"],\"source\":\"CL18\"},"
    "{\"callback\":\"ui.UpdateEndTurn\",\"match\":{},\"event\":\"Events.SerialEventEndTurnDirty\",\"args\":[],\"source\":\"CL18\"},"
    "{\"callback\":\"ui.PublishEndTurnDirty\",\"match\":{},\"event\":\"Events.SerialEventEndTurnDirty\",\"args\":[],\"source\":\"CL18\"},"
    "{\"callback\":\"engine.GameplayUnitShouldDimFlag\",\"match\":{},\"event\":\"Events.UnitShouldDimFlag\",\"args\":[\"pThisUnit.player\",\"pThisUnit.id\",\"bDim\"],\"source\":\"CL18\"}"
    "]";
// CL18 dirty-bit transports (CvEnums.h InterfaceDirtyBits declaration order); other bits have no installed subscriber.
static const char *dirtyTransport(int bit) {
    switch (bit) {
        case 8: return "Events.SerialEventResearchDirty"; case 11: return "Events.SerialEventGameDataDirty";
        case 12: return "Events.SerialEventScoreDirty"; case 13: return "Events.SerialEventTurnTimerDirty";
        case 18: return "Events.SerialEventCityInfoDirty"; case 19: return "Events.SerialEventUnitInfoDirty";
        case 21: return "Events.SerialEventCityScreenDirty"; case 34: return "Events.SerialEventEspionageScreenDirty";
        case 35: return "Events.SerialEventLeagueScreenDirty"; case 36: return "Events.SerialEventGreatWorksScreenDirty";
    }
    return NULL;
}
static J payloadFields(const J &row) {
    J fields = J::object();
    for (size_t i = 0; i < row["payload"].a.size(); ++i) fields[row["payload"][i]["name"].str()] = row["payload"][i]["value"];
    return fields;
}
static const J &resumeContract() { static const J table = parseJson(RESUME_CONTRACT); return table; }
static const J *resumeEntry(const J &table, const J &row) {
    J fields = payloadFields(row);
    for (size_t i = 0; i < table.a.size(); ++i) {
        const J &entry = table[i]; bool match = entry["callback"].str() == row["name"].str();
        for (auto f = entry["match"].o.begin(); match && f != entry["match"].o.end(); ++f)
            match = fields.has(f->first) && fields[f->first].dump() == f->second.dump();
        if (match) return &entry;
    }
    return NULL;
}
void LuaHost::deliverResumeRow(J &row, const std::string &event, const J &args) {
    row["lua_event"] = event; row["lua_args"] = args; row["listeners"] = (int)subscribers[event].size();
    size_t first = calls.a.size();
    try { dispatchEvent(event, args); row["disposition"] = "delivered"; }
    catch (const std::exception &e) { row["disposition"] = "delivery failed"; row["error"] = e.what(); }
    row["callbacks"] = J::array();  // per-listener receipt: completed/failed with handler file:line
    for (size_t c = first; c < calls.a.size(); ++c) if (calls[c]["api"].str() == "Lua.callback") {
        J call = J::object(); const char *keys[] = {"context", "handler_source", "handler_line", "completed", "diagnostic"};
        for (int k = 0; k < 5; ++k) call[keys[k]] = calls[c][keys[k]];
        row["callbacks"].add(call);
    }
    if (effects["c5n_resume_rows"].type != J::Array) effects["c5n_resume_rows"] = J::array();
    effects["c5n_resume_rows"].add(row);
}
// C5o: the CL19 table (host/CONTRACT.md "CL19 resume contract", core 802c7421), used only when the core exports
// civ5core_ui_enable_c5p_stream. Returns false for rows this table leaves to the shared branches (notifications, CL6,
// CL4 minimap and the CL18 direct rows 1-4, 18, 19 that CL19 keeps BINARY).
static const J *payloadValue(const J &fields, const char *a, const char *b = NULL) {
    if (fields.has(a)) return &fields[a];
    return b && fields.has(b) ? &fields[b] : NULL;
}
static bool cl19Row(LuaHost &host, J &row) {
    std::string name = row["name"].str(); J fields = payloadFields(row), args = J::array();
    if (name == "ui.setDirty") {
        int bit = (int)fields["e"].num(-1);
        require(fields["e"].type == J::Number && fields["b"].type == J::Bool, "CL19 setDirty payload (e, b)");
        if (bit == 12) host.deliverResumeRow(row, "Events.SerialEventScoreDirty", args);  // row 7: at its stream position
        else row["disposition"] = fields["b"].boolean() ? "live dirty set; event from civ5core_ui_flush_dirty (CL19 row 5)" : "cancels before the flush (CL19 row 6)";
    } else if (name == "CL19.InterfaceModeChanged") {  // row 11: (old, new) in payload order
        for (size_t i = 0; i < row["payload"].a.size(); ++i) args.add(row["payload"][i]["value"]);
        require(args.a.size() == 2, "CL19.InterfaceModeChanged payload (old, new)");
        host.deliverResumeRow(row, "Events.InterfaceModeChanged", args);
    } else if (name == "CL19.UnitSelectionCleared") host.deliverResumeRow(row, "Events.UnitSelectionCleared", args);  // row 16
    else if (name == "ui.setCanEndTurn") host.deliverResumeRow(row, "Events.SerialEventEndTurnDirty", args);  // row 21
    else if (name == "ui.PublishRemotePlayerTurnStart") host.deliverResumeRow(row, "Events.RemotePlayerTurnStart", args);  // row 23
    else if (name == "ui.PublishRemotePlayerTurnEnd") host.deliverResumeRow(row, "Events.RemotePlayerTurnEnd", args);
    else if (name == "ui.PublishPlayerTurnStatus") {  // row 22: 0 started, 1 ended, else nothing
        const J *status = payloadValue(fields, "eStatus", "status"), *player = payloadValue(fields, "ePlayer", "player"),
            *tag = payloadValue(fields, "pszTag", "tag");
        require(status && player && status->type == J::Number && player->type == J::Number, "CL19 PublishPlayerTurnStatus payload");
        int s = (int)status->num();
        if (s == 0 || s == 1) {
            args.add(*player); args.add(tag && tag->type == J::String ? J(tag->str().substr(0, 63)) : J(""));
            host.deliverResumeRow(row, s == 0 ? "Events.AIProcessingStartedForPlayer" : "Events.AIProcessingEndedForPlayer", args);
        } else row["disposition"] = "status " + J(s).dump() + ": no event (CL19 row 22)";
    } else if (name == "ui.SetSpecificCityInfoDirty") {  // row 24: eUpdateType as passed
        const J *city = payloadValue(fields, "pCity"), *type = payloadValue(fields, "eUpdateType");
        const J *owner = city ? payloadValue(*city, "player", "owner") : NULL, *id = city ? payloadValue(*city, "id") : NULL;
        if (!owner || !id || !type) row["disposition"] = "NOT RUN: no city in the payload (CL19 row 24: 1 per record with a city)";
        else { args.add(*owner); args.add(*id); args.add(*type); host.deliverResumeRow(row, "Events.SpecificCityInfoDirty", args); }
    } else if (name == "ui.updateCityScreen" || name == "ui.makeInterfaceDirty" || name == "ui.setInterfaceMode" ||
               name == "ui.selectUnit" || name == "ui.ClearSelectionList" || name == "ui.setNoSelectionListCycle" || name == "ui.makeSelectionListDirty" ||
               name == "ui.setCycleSelectionCounter" || name == "ui.changeCycleSelectionCounter") {
        row["disposition"] = "no direct event; nested records carry it (CL19 rows 10-16, 20)";
    } else return false;
    return true;
}
void resumeContractSelfTest() {
    require(resumeContract().type == J::Array, "C5n resume contract table shape");
    J table = parseJson("[{\"callback\":\"ui.setDirty\",\"match\":{\"e\":3,\"b\":true},\"event\":\"Events.X\",\"args\":[]}]");
    J row = parseJson("{\"name\":\"ui.setDirty\",\"payload\":[{\"name\":\"e\",\"value\":3},{\"name\":\"b\",\"value\":true}]}");
    require(resumeEntry(table, row) == &table[0], "C5n contract row match");
    row["payload"][1]["value"] = false; require(!resumeEntry(table, row), "C5n contract match is exact");
    row["name"] = "ui.UpdateEndTurn"; require(!resumeEntry(table, row), "C5n contract callback name");
}
static J rootRead(LuaHost &host, const char *code) {
    lua_State *L = host.state; int top = lua_gettop(L);
    int rc = luaL_loadstring(L, code);
    if (!rc) rc = lua_pcall(L, 0, 1, 0);
    std::string error = rc ? lua_tostring(L, -1) : "";
    J result = rc ? J() : host.get(L, -1); lua_settop(L, top);
    require(rc == 0, "CL4 client bridge check: " + error); return result;
}
void LuaHost::installCL6Providers() {
    LuaHost &host = *this;
    require(host.coreHandle && host.contexts.empty() && !host.services.count("PreGame"), "CL6 install before context capture");
    lua_State *L = host.state;
    lua_newtable(L); lua_newtable(L); host.closure(L, NULL, "PreGame", LuaHost::providerIndex);
    lua_setfield(L, -2, "__index"); lua_setmetatable(L, -2);
    lua_pushvalue(L, -1); host.services["PreGame"] = luaL_ref(L, LUA_REGISTRYINDEX); lua_setglobal(L, "PreGame");
    accepted(bridge<decltype(&civ5core_lua_install_pregame)>("civ5core_lua_install_pregame")(host.coreHandle, L));
    accepted(bridge<decltype(&civ5core_lua_install_hud_ui)>("civ5core_lua_install_hud_ui")(host.coreHandle, L));
    host.coreGlobals.insert("PreGame");
    J report = J::object();
    report["pregame"] = copied(bridge<decltype(&civ5core_pregame)>("civ5core_pregame")(host.coreHandle));
    report["combat_json"] = copied(bridge<decltype(&civ5core_unit_combat_infos)>("civ5core_unit_combat_infos")(host.coreHandle));
    int top = lua_gettop(L);
    accepted(bridge<decltype(&civ5core_lua_push_unit_combat_infos)>("civ5core_lua_push_unit_combat_infos")(host.coreHandle, L));
    require(lua_gettop(L) == top + 1 && lua_istable(L, -1), "CL6 combat array stack contract");
    host.providerState["cl6_unit_combat_infos"] = report["combat_lua"] = host.get(L, -1); lua_pop(L, 1);
    report["art_diagnostics"] = copied(bridge<decltype(&civ5core_art_data)>("civ5core_art_data")(host.coreHandle));
    report["engine_mod_registry"] = copied(bridge<decltype(&civ5core_mod_registry)>("civ5core_mod_registry")(host.coreHandle));
    report["hud"] = copied(bridge<decltype(&civ5core_hud_ui)>("civ5core_hud_ui")(host.coreHandle));
    report["pregame_methods"] = rootRead(host, "local t={} for k,v in pairs(PreGame) do if type(v)=='function' then t[#t+1]=k end end table.sort(t) return t");
    report["boundary"] = "CL6-02 ArtDefine diagnostics are not ArtInfo; CL6-03 engine mods are not the nine-mod UI activation/include order";
    host.providerState["engine_mod_registry"] = report["engine_mod_registry"];
    writeText("client/out/m2-cl6-providers.json", report.dump() + "\n");
}
void setCoreCityScreen(LuaHost &host, bool up) {
    int result = bridge<decltype(&civ5core_ui_set_city_screen)>("civ5core_ui_set_city_screen")(host.coreHandle, up ? 1 : 0);
    accepted(result); require(result == 1 || result == 2, "CL6 city-screen result contract");
    J row = J::object(); row["up"] = up; row["result"] = result;
    row["native"] = copied(bridge<decltype(&civ5core_hud_ui)>("civ5core_hud_ui")(host.coreHandle));
    row["timer"] = copied(bridge<decltype(&civ5core_turn_timer)>("civ5core_turn_timer")(host.coreHandle));
    if (!host.effects.has("cl6_city_requests")) host.effects["cl6_city_requests"] = J::array();
    host.effects["cl6_city_requests"].add(row); host.refreshCoreUI();
}
void LuaHost::checkCL6Providers() {
    LuaHost &host = *this;
    J report = J::object(); report["scope"] = "disposable core-only copy; actual CL6 providers and city/popup transitions";
    report["pregame_lua"] = rootRead(host, "local t={} for p=0,63 do t[#t+1]={slot=p,civ=PreGame.GetCivilization(p),claim=PreGame.GetSlotClaim(p),status=PreGame.GetSlotStatus(p),nickname=PreGame.GetNickName(p)} end return t");
    report["invalid_slots"] = rootRead(host, "return {pcall(PreGame.GetCivilization,-1),pcall(PreGame.GetCivilization,64)}");
    report["date"] = rootRead(host, "return Game.GetTurnString()");
    report["seeds_timer"] = J::array();
    const char *reads[] = {"Network.GetSynchRandSeed", "Network.GetMapRandSeed", "getEndTurnTimerLength"};
    for (int i = 0; i < 3; ++i) {
        host.closure(host.state, NULL, reads[i]);
        if (lua_pcall(host.state, 0, 1, 0)) throw std::runtime_error(lua_tostring(host.state, -1));
        report["seeds_timer"].add(host.get(host.state, -1)); lua_pop(host.state, 1);
    }
    report["options"] = rootRead(host, "return {zero_count=select('#',PreGame.GetGameOption('GAMEOPTION_RAGING_BARBARIANS')),zero_value=PreGame.GetGameOption('GAMEOPTION_RAGING_BARBARIANS'),missing_count=select('#',PreGame.GetGameOption('C4I_ABSENT_OPTION'))}");
    report["timer_before"] = copied(bridge<decltype(&civ5core_turn_timer)>("civ5core_turn_timer")(host.coreHandle));
    report["before"] = copied(bridge<decltype(&civ5core_hud_ui)>("civ5core_hud_ui")(host.coreHandle));
    rootRead(host, "UI.incTurnTimerSemaphore(); UI.incTurnTimerSemaphore(); return UI.IsPopupUp()");
    report["popup_two"] = copied(bridge<decltype(&civ5core_hud_ui)>("civ5core_hud_ui")(host.coreHandle));
    report["timer_popup_two"] = copied(bridge<decltype(&civ5core_turn_timer)>("civ5core_turn_timer")(host.coreHandle));
    rootRead(host, "UI.decTurnTimerSemaphore(); UI.decTurnTimerSemaphore(); UI.decTurnTimerSemaphore(); return UI.IsPopupUp()");
    report["popup_zero"] = copied(bridge<decltype(&civ5core_hud_ui)>("civ5core_hud_ui")(host.coreHandle));
    report["timer_popup_zero"] = copied(bridge<decltype(&civ5core_turn_timer)>("civ5core_turn_timer")(host.coreHandle));
    rootRead(host, "UI.SetCityScreenUp(true); UI.SetCityScreenUp(true); UI.SetCityScreenUp(false); return true");
    report["city_requests"] = host.effects["cl6_city_requests"];
    report["callbacks"] = copied(bridge<decltype(&civ5core_ui_drain_callbacks)>("civ5core_ui_drain_callbacks")(host.coreHandle));
    typedef int (__cdecl *SelectionLab)(int);
    SelectionLab lab = (SelectionLab)GetProcAddress(GetModuleHandleA("CvGameCore_Expansion2.dll"), "Civ5CL6SelectionLab");
    require(lab && lab(1) == 1, "CL6 copied-session city-block laboratory unavailable");
    rootRead(host, "UI.SetCityScreenUp(true); return true");
    report["blocked_request"] = host.effects["cl6_city_requests"].a.back();
    report["blocked_callbacks"] = copied(bridge<decltype(&civ5core_ui_drain_callbacks)>("civ5core_ui_drain_callbacks")(host.coreHandle));
    require(lab(0) == 1, "CL6 copied-session city-block reset failed");
    J previous = host.providerState["loaded_state"];
    host.providerState["loaded_state"]["native_overlay_mode"] = 6;
    host.closure(host.state, NULL, "GetOverlayLegend");
    if (lua_pcall(host.state, 0, 1, 0)) throw std::runtime_error(lua_tostring(host.state, -1));
    report["mode6_legend"] = host.get(host.state, -1); lua_pop(host.state, 1);
    host.providerState["loaded_state"] = previous;
    report["after"] = copied(bridge<decltype(&civ5core_hud_ui)>("civ5core_hud_ui")(host.coreHandle));
    report["timer_after"] = copied(bridge<decltype(&civ5core_turn_timer)>("civ5core_turn_timer")(host.coreHandle));
    host.ui.bootstrapTooltips();
    report["players"] = host.evaluate(host.ui.tooltipContext, "return Matchmaking.GetPlayerList()");
    report["context_slots"] = host.evaluate(host.ui.tooltipContext, "return {SlotClaim.SLOTCLAIM_UNASSIGNED,SlotClaim.SLOTCLAIM_RESERVED,SlotClaim.SLOTCLAIM_ASSIGNED,SlotStatus.SS_OPEN,SlotStatus.SS_COMPUTER,SlotStatus.SS_CLOSED,SlotStatus.SS_TAKEN,SlotStatus.SS_OBSERVER,PreGame.GetCivilization(0),PreGame.GetSlotClaim(0)}");
    host.ui.destroy(host.ui.tooltipContext);
    writeText("client/out/m2-cl6-provider-check.json", report.dump() + "\n");
}
void LuaHost::checkCL5Commands() {
    J report = J::object(); report["scope"] = "disposable resumed T129 copy; actual Lua adapters and native replies; no HUD capture";
    report["attempts"] = J::array();
    const char *types[] = {"unit_cycle", "research_choice", "production_push", "policy", "notification_activate", "notification_dismiss"};
    for (int i = 0; i < 6; ++i) {
        J row = J::object(); row["type"] = types[i];
        if (!coreFailure.empty()) { row["status"] = "NOT RUN"; row["reason"] = coreFailure; report["attempts"].add(row); continue; }
        J legal = copied(bridge<decltype(&civ5core_legal_commands)>("civ5core_legal_commands")(coreHandle)), candidate;
        for (size_t j = 0; j < legal["commands"].a.size(); ++j)
            if (legal["commands"][j]["type"].str() == types[i]) { candidate = legal["commands"][j]; break; }
        row["phase"] = legal["phase"]; row["turn"] = legal["turn"];
        if (candidate.type == J::Null) { row["status"] = "NOT RUN"; row["reason"] = "no native legal example at this measured state"; report["attempts"].add(row); continue; }
        row["candidate"] = candidate;
        J args = J::array(); std::string api;
        int x = (int)candidate["x"].num(), y = (int)candidate["y"].num(), unit = (int)candidate["unit"].num();
        if (i == 0) { api = "Game.CycleUnits"; args.add(true); args.add(x != 0); args.add(y != 0); }
        if (i == 1) { api = "Network.SendResearch"; args.add(dataRow("Technologies", candidate["symbol"])["ID"]); args.add(x); args.add(y); args.add(unit != 0); }
        if (i == 3) { api = "Network.SendUpdatePolicies"; args.add(dataRow("Policies", candidate["symbol"])["ID"]); args.add(true); args.add(true); }
        if (i >= 4) { api = i == 4 ? "UI.ActivateNotification" : "UI.RemoveNotification"; args.add(x); }
        int top = lua_gettop(state); size_t before = effects["cl5_commands"].a.size();
        try {
            row["before_ui"] = copied(bridge<decltype(&civ5core_ui_state)>("civ5core_ui_state")(coreHandle));
            if (i == 2) {
                const char *tables[] = {"Units", "Buildings", "Projects", "Processes"}; require(x >= 0 && x < 4, "legal production domain");
                J data = dataRow(tables[x], candidate["symbol"]); require(data["ID"].type == J::Number, "legal production symbol missing");
                std::string code = "local c=assert(Players[Game.GetActivePlayer()]:GetCityByID(" + J(unit).dump() + ")); Game.CityPushOrder(c," +
                    J(x).dump() + "," + data["ID"].dump() + "," + (y & 1 ? "true" : "false") + "," + (y & 2 ? "true" : "false") + "," + (y & 4 ? "true" : "false") + "); return true";
                row["lua"] = code; rootRead(*this, code.c_str());
            } else {
                row["api"] = api; row["args"] = args; closure(state, NULL, api);
                for (size_t j = 0; j < args.a.size(); ++j) push(state, args[j]);
                if (lua_pcall(state, (int)args.a.size(), LUA_MULTRET, 0)) throw std::runtime_error(lua_tostring(state, -1));
                require(lua_gettop(state) == top, "command wrapper changed zero-result contract");
            }
            require(effects["cl5_commands"].a.size() == before + 1, "command adapter did not submit exactly once");
            row["command"] = effects["cl5_commands"].a.back();
            require(row["command"]["request"].str() == candidate["request"].str(), "Lua tuple differs from selected native legal example");
            row["after_ui"] = copied(bridge<decltype(&civ5core_ui_state)>("civ5core_ui_state")(coreHandle));
            row["status"] = "EXECUTED";
        } catch (const std::exception &e) { row["status"] = "FAILED"; row["error"] = e.what(); }
        lua_settop(state, top); report["attempts"].add(row);
        writeText("client/out/m2-cl5-command-check.json", report.dump() + "\n");
    }
    report["semantics"] = "EXECUTED means exact legal tuple accepted through the adapter; native effects are retained, wider gameplay conformance is not asserted";
    writeText("client/out/m2-cl5-command-check.json", report.dump() + "\n");
}
void LuaHost::checkCoreBridges() {
    J report = J::object();
    report["before"] = copied(bridge<decltype(&civ5core_ui_read)>("civ5core_ui_read")(coreHandle));
    require(report["before"]["unit"].type == J::Null && report["before"]["city"].type == J::Null,
        "bridge check requires fresh unselected UI");
    const J &savedState = providerState;
    bool hadInput = savedState.has("native_ui"); J previousInput = savedState["native_ui"];
    Node *previousFocus = ui.focus;
    Node focusedWidget("EditBox"); // M2 checks this before the InGame root exists.
    auto restoreInput = [&]() {
        ui.focus = previousFocus;
        if (hadInput) providerState["native_ui"] = previousInput; else providerState.o.erase("native_ui");
        syncCoreInput();
    };
    report["focus_input"] = J::array();
    try {
        for (int foreground = 0; foreground < 2; ++foreground) for (int widget = 0; widget < 2; ++widget) {
            providerState["native_ui"]["focused"] = foreground != 0; ui.focus = widget ? &focusedWidget : NULL;
            syncCoreInput();
            J actual = copied(bridge<decltype(&civ5core_ui_read)>("civ5core_ui_read")(coreHandle));
            require(actual["focused"].boolean() == (widget != 0) && actual["focused_widget"].boolean() == (widget != 0),
                "CL4 input focus belongs to a UI widget, independent of window foreground");
            J row = J::object(); row["window_foreground"] = foreground != 0; row["widget_focus"] = widget != 0; row["readback"] = actual;
            report["focus_input"].add(row);
            actual["focused"] = report["before"]["focused"]; actual["focused_widget"] = report["before"]["focused_widget"];
            require(actual.dump() == report["before"].dump(), "CL4 focus check changed other input or selection state");
        }
    } catch (...) { restoreInput(); throw; }
    restoreInput();
    require(copied(bridge<decltype(&civ5core_ui_read)>("civ5core_ui_read")(coreHandle)).dump() == report["before"].dump(),
        "CL4 focus check must restore original input");
    report["scratch"] = rootRead(*this, "local a=UI.GetScratchDeal(); local b=UI.GetScratchDeal(); return {same=rawequal(a,b), type=type(a), instance_type=a and type(rawget(a,'__instance'))}");
    report["nil_selection"] = rootRead(*this, "return {unit=UI.GetHeadSelectedUnit()==nil, city=UI.GetHeadSelectedCity()==nil, raw_unit_id=UI.GetSelectedUnitID()}");
    report["minimap_returns"] = rootRead(*this, "return {dot=select('#',UI.RequestMinimapBroadcast()), colon=select('#',UI:RequestMinimapBroadcast())}");
    report["minimap_metadata"] = copied(bridge<decltype(&civ5core_ui_request_minimap)>("civ5core_ui_request_minimap")(coreHandle));
    require(report["minimap_returns"]["dot"].num(-1) == 0 && report["minimap_returns"]["colon"].num(-1) == 0 &&
        report["minimap_metadata"]["texture_handle"].type == J::Null, "CL4 minimap request contract");
    J objects = rootRead(*this, "local id=Game.GetActivePlayer(); local p=Players[id]; local r={player=id}; for u in p:Units() do r.unit=u:GetID(); r.x=u:GetX(); r.y=u:GetY(); break end; for c in p:Cities() do r.city=c:GetID(); break end; return r");
    int player = (int)objects["player"].num();
    try {
        if (objects.has("unit")) {
            accepted(bridge<decltype(&civ5core_ui_select_unit)>("civ5core_ui_select_unit")(coreHandle, player, (int)objects["unit"].num()));
            report["live_unit"] = rootRead(*this, "local u=UI.GetHeadSelectedUnit(); return {id=u and u:GetID(), raw_id=UI.GetSelectedUnitID()}");
            require(report["live_unit"]["id"].num(-1) == objects["unit"].num(), "CL4 selected unit identity");
            accepted(bridge<decltype(&civ5core_ui_select_plot)>("civ5core_ui_select_plot")(coreHandle, (int)objects["x"].num(), (int)objects["y"].num()));
            report["plot"] = copied(bridge<decltype(&civ5core_ui_read)>("civ5core_ui_read")(coreHandle))["plot"];
        }
        if (objects.has("city")) {
            accepted(bridge<decltype(&civ5core_ui_select_city)>("civ5core_ui_select_city")(coreHandle, player, (int)objects["city"].num()));
            report["live_city"] = rootRead(*this, "local c=UI.GetHeadSelectedCity(); return {id=c and c:GetID()}");
            require(report["live_city"]["id"].num(-1) == objects["city"].num(), "CL4 selected city identity");
        }
    } catch (const std::exception &e) { report["failure"] = e.what(); }
    accepted(bridge<decltype(&civ5core_ui_select_unit)>("civ5core_ui_select_unit")(coreHandle, -1, -1));
    accepted(bridge<decltype(&civ5core_ui_select_city)>("civ5core_ui_select_city")(coreHandle, -1, -1));
    accepted(bridge<decltype(&civ5core_ui_select_plot)>("civ5core_ui_select_plot")(coreHandle, -1, -1));
    report["after"] = copied(bridge<decltype(&civ5core_ui_read)>("civ5core_ui_read")(coreHandle));
    report["delayed_death"] = "NOT RUN: no qualified dying-unit fixture; no gameplay mutation";
    effects["cl4_bridge_check"] = report;
    writeText("client/out/m2-bridge-check.json", report.dump() + "\n");
}
void LuaHost::initializeCoreFramework() {
    require(coreHandle && contexts.empty(), "CL4 framework requires attached root before contexts");
    providerState["core_owner_thread"] = (double)GetCurrentThreadId();
    // Public CvLuaGame tuples enter the same guarded human-command boundary as Network.
    lua_getglobal(state, "Game");
    const char *gameMethods[] = {"CanHandleAction", "CanDoControl", "HandleAction", "DoControl"};
    for (int i = 0; i < 4; ++i) {
        std::string name = std::string("Game.") + gameMethods[i];
        if (i < 2) {
            lua_getfield(state, -1, gameMethods[i]); require(lua_isfunction(state, -1), "C5b native Game predicate missing");
            services["C5b.native." + name] = luaL_ref(state, LUA_REGISTRYINDEX);
        }
        closure(state, NULL, name); lua_setfield(state, -2, gameMethods[i]);
    }
    if(ui.vfs.profile["play"].boolean() && ui.vfs.profile["m2"].boolean() && !ui.vfs.profile["private_saves"]["root"].str().empty()) {
        closure(state,NULL,"Game.SelectionListGameNetMessage");lua_setfield(state,-2,"SelectionListGameNetMessage");
    }
    closure(state, NULL, "Game.CycleUnits"); lua_setfield(state, -2, "CycleUnits");
    // C5j: CL9 wraps these natives for civ5core_lua_choice_response; keep them for answers inside it.
    lua_pushliteral(state, "CityPushOrder"); lua_rawget(state, -2); require(lua_iscfunction(state, -1), "CL9 Game.CityPushOrder missing");
    services["C5j.native.Game.CityPushOrder"] = luaL_ref(state, LUA_REGISTRYINDEX);
    closure(state, NULL, "Game.CityPushOrder"); lua_setfield(state, -2, "CityPushOrder");
    lua_pop(state, 1);
    lua_getglobal(state, "LuaTypes"); lua_getfield(state, -1, "Player");
    require(lua_istable(state, -1), "C5b native Player method table required");
    closure(state, NULL, "Player.EndTurnsForReadyUnits"); lua_setfield(state, -2, "EndTurnsForReadyUnits");
    lua_pop(state, 2);
    lua_getglobal(state, "UI");
    const char *clientSetters[] = {"SetInterfaceMode", "SetInterfaceModeValue", "SetCityScreenUp", "ActivateNotification", "RemoveNotification"};
    for (int i = 3; i < 5; ++i) {
        lua_pushstring(state, clientSetters[i]); lua_rawget(state, -2); require(lua_iscfunction(state, -1), "CL9 notification native missing");
        services[std::string("C5j.native.UI.") + clientSetters[i]] = luaL_ref(state, LUA_REGISTRYINDEX);
    }
    for (int i = 0; i < sizeof(clientSetters)/sizeof(*clientSetters); ++i) { closure(state, NULL, std::string("UI.") + clientSetters[i]); lua_setfield(state, -2, clientSetters[i]); }
    lua_pop(state, 1);
    lua_newtable(state); lua_setglobal(state, "Threads");
    J includes = J::array();
    for (size_t i = 0; i < ui.vfs.includeList.size(); ++i) includes.add(ui.vfs.includeList[i]);
    push(state, includes); lua_setglobal(state, "IncludeFileList");
    lua_newtable(state); lua_pushvalue(state, -1);
    services["MapModData"] = luaL_ref(state, LUA_REGISTRYINDEX);
    lua_setglobal(state, "MapModData");
    // The native framework captures this real EXE database provider at bootstrap.
    lua_newtable(state); lua_newtable(state); closure(state, NULL, "GameInfo.lookup");
    lua_setfield(state, -2, "__index"); lua_setmetatable(state, -2);
    lua_pushvalue(state, -1); services["GameInfo"] = luaL_ref(state, LUA_REGISTRYINDEX);
    lua_setglobal(state, "GameInfo");
    lua_newtable(state);
    for (auto i = coreGlobals.begin(); i != coreGlobals.end(); ++i) {
        lua_getglobal(state, i->c_str()); lua_setfield(state, -2, i->c_str());
    }
    lua_getglobal(state, "MapModData"); lua_setfield(state, -2, "MapModData");
    lua_setglobal(state, "GameCore");
    accepted(bridge<decltype(&civ5core_lua_init_framework)>("civ5core_lua_init_framework")(coreHandle, state));
    frameworkReady = true;
    // C5o: CL19's opt-in, once at load after the CL4/CL6 install; a core without the export keeps CL18's stream.
    typedef int (__cdecl *EnableStream)(civ5core_handle);
    if (EnableStream enable = (EnableStream)GetProcAddress(GetModuleHandleA("civ5core64.dll"), "civ5core_ui_enable_c5p_stream")) {
        accepted(enable(coreHandle)); providerState["c5o_c5p_stream"] = true;
    }
    effects["cl4_framework"] = "registered on client root; VPUI context loading recorded separately";
    effects["cl4_callbacks"] = J::array();
    effects["cl4_inputs"] = J::array();
    effects["cl4_minimap"] = J::array();
    syncCoreInput();
}
void LuaHost::registerCoreContext(Node *n) {
    LuaContext &context = contexts[n];
    lua_State *L = context.thread;
    std::string name = n->id.empty() ? n->instance.substr(n->instance.find_last_of("/\\") + 1) : n->id;
    lua_pushlstring(L, name.data(), name.size()); lua_setglobal(L, "StateName");
    // VP observes registration before the client's already-built service values are published.
    const char *registration =
        "local threads,thread,env=...; local keys={'ContextPtr','Events','LuaEvents','UI','Matchmaking','PreGame','Controls'}; "
        "local values={}; for i,k in ipairs(keys) do values[i]=rawget(env,k); rawset(env,k,nil) end; "
        "threads[thread]=env; for i,k in ipairs(keys) do env[k]=values[i] end; "
        "for i,k in ipairs(keys) do env[k]=values[i] end; "
        "return {environment_identity=rawequal(rawget(env,'_ENV'),env),listener_pending=getmetatable(env)~=nil,"
        "route='Matchmaking, PreGame, Controls'}";
    int top = lua_gettop(state);
    require(luaL_loadstring(state, registration) == 0, "framework registration compile");
    lua_getglobal(state, "Threads");
    lua_rawgeti(state, LUA_REGISTRYINDEX, context.threadRef);
    lua_rawgeti(state, LUA_REGISTRYINDEX, context.environment);
    int rc = lua_pcall(state, 3, 1, 0);
    std::string error = rc ? lua_tostring(state, -1) : "";
    J registered = rc ? J() : get(state, -1);
    lua_settop(state, top);
    require(rc == 0, "CL4 context registration: " + error);
    if (!effects.has("framework_registrations")) effects["framework_registrations"] = J::array();
    registered["context"] = n->instance; registered["environment_ref"] = context.environment;
    registered["support"] = name == "ToolTips" || name == "VPUI_loader";
    registered["framework_ignored_tooltips"] = name == "ToolTips";
    registered["completed"] = (name == "ToolTips" || registered["environment_identity"].boolean()) && !registered["listener_pending"].boolean();
    effects["framework_registrations"].add(registered);
    m2Trace(*this, "context registration", registered);
}
void LuaHost::syncCoreInput() {
    if (!coreHandle) return;
    require(coreFailure.empty(), coreFailure);
    J current = copied(bridge<decltype(&civ5core_ui_read)>("civ5core_ui_read")(coreHandle));
    civ5core_ui_input input = {sizeof(input)};
    input.interface_mode = (int)current["interface_mode"].num();
    input.interface_mode_value = (int)current["interface_mode_value"].num();
    const J &local = providerState["native_ui"];
    if (local.has("interface_mode")) input.interface_mode = (int)local["interface_mode"].num();
    if (local.has("interface_mode_value")) input.interface_mode_value = (int)local["interface_mode_value"].num();
    // Native focus blocks game controls while a UI widget owns keyboard input, not while the window is foreground.
    input.focused = input.focused_widget = ui.focus != NULL;
    input.alt = local["alt"].boolean(); input.shift = local["shift"].boolean(); input.ctrl = local["ctrl"].boolean();
    // CL6 owns city/popup transitions; raw input updates preserve both native flags.
    input.popup_up = current["popup_up"].boolean();
    input.city_screen_up = current["city_screen_up"].boolean();
    accepted(bridge<decltype(&civ5core_ui_set_input)>("civ5core_ui_set_input")(coreHandle, &input));
    J after = copied(bridge<decltype(&civ5core_ui_read)>("civ5core_ui_read")(coreHandle));
    effects["cl4_inputs"].add(after);
}
void LuaHost::pumpCoreCallbacks(bool update) {
    if (!coreHandle) return;
    // C5j: a returned mandatory choice keeps the engine operation open; raw input and
    // notification updates are idle operations there, the copied callback drain is not.
    bool choice = providerState["m3_pending"].boolean() && providerState["m3_decision_kind"].str() == "mandatory_choice";
    bool timed=providerState.has("c6_focus_pump_iteration");
    if(timed && effects["c6_focus_pump_timings"].a.size()>=400) {effects["c6_focus_pump_timing_truncated"]=true;timed=false;}
    J timing;double marked=0;size_t firstCall=0;
    if(timed) {
        timing=J::object();timing["iteration"]=providerState["c6_focus_pump_iteration"];timing["generation"]=camera3d.generation;
        timing["update_requested"]=update;timing["seconds"]=J::object();timing["counts"]=J::object();
        timing["count_semantics"]="operation attempts; returned callback/flush records; invoked Lua callbacks";
        const char *counts[]={"input_sync","notification_gate","notification_abi","cycle","drain","callback_records","flush","flush_events","notification_cache","effects_write"};
        for(size_t i=0;i<sizeof(counts)/sizeof(*counts);++i) timing["counts"][counts[i]]=0;
        marked=camera3d.clock.sample();timing["started_qpc"]=marked;firstCall=calls.a.size();
    }
    auto timedStage=[&](const char *name) {
        if(!timed) return;
        double now=camera3d.clock.sample();std::string previous=timing["active_stage"].str();
        if(!previous.empty()) timing["seconds"][previous]=timing["seconds"][previous].num()+now-marked;
        timing["active_stage"]=name;marked=now;
    };
    auto counted=[&](const char *name,unsigned count=1) {if(timed) timing["counts"][name]=timing["counts"][name].num()+count;};
    auto finishTiming=[&](const char *error) {
        if(!timed) return;
        if(error) {timing["failed_stage"]=timing["active_stage"];timing["error"]=error;}
        timedStage("");timing["total_seconds"]=marked-timing["started_qpc"].num();
        unsigned callbacks=0,failed=0;
        for(size_t i=firstCall;i<calls.a.size();++i) if(calls[i]["api"].str()=="Lua.callback") {++callbacks;if(!calls[i]["completed"].boolean()) ++failed;}
        timing["counts"]["lua_callbacks"]=callbacks;timing["counts"]["failed_callbacks"]=failed;
        timing["outcome"]=error ? "exception" : failed ? "completed with callback errors" : "completed";
        if(effects["c6_focus_pump_timings"].type==J::Null) effects["c6_focus_pump_timings"]=J::array();
        // The timed write has returned; existing final M2 diagnostics persist this completed row too.
        if(effects["c6_focus_pump_timings"].a.size()<400) effects["c6_focus_pump_timings"].add(timing);
        else effects["c6_focus_pump_timing_truncated"]=true;
    };
    std::string stage = "update";
    try {
    timedStage("input_sync");
    if (choice) update = false; else {counted("input_sync");syncCoreInput();}
    if(timed) timing["update_effective"]=update;
    timedStage("initial_callbacks");
    if (update && !effects.has("cl4_initial_rebroadcast") && !effects.has("c5k_active_player")) {
        // CL16 interim contract: the load's Events.GameplaySetActivePlayer(active, previous), delivered once after
        // the contexts exist and before the initial rebroadcast. The client never originates it.
        typedef const char *(__cdecl *LoadActive)(civ5core_handle);
        LoadActive load = (LoadActive)GetProcAddress(GetModuleHandleA("civ5core64.dll"), "civ5core_load_active_player");
        J row = J::object(); effects["c5k_active_player"] = J::array();
        if (!load) row["disposition"] = "NOT RUN: civ5core_load_active_player absent from this core";
        else {
            stage = "civ5core_load_active_player"; J reply = copied(load(coreHandle));
            require(reply["event"].str() == "Events.GameplaySetActivePlayer" && reply["args"].type == J::Array &&
                reply["args"].a.size() == 2, "CL16 load active-player reply shape");
            row["reply"] = reply; row["lua_event"] = reply["event"]; row["lua_args"] = reply["args"];
            row["listeners"] = (int)subscribers[reply["event"].str()].size();
            size_t first = calls.a.size();
            try { dispatchEvent(reply["event"].str(), reply["args"]); row["disposition"] = "delivered"; }
            catch (const std::exception &e) { row["disposition"] = "delivery failed"; row["error"] = e.what(); }
            row["callbacks"] = J::array();
            for (size_t c = first; c < calls.a.size(); ++c) if (calls[c]["api"].str() == "Lua.callback") {
                J call = J::object(); const char *keys[] = {"context", "handler_source", "handler_line", "completed", "diagnostic"};
                for (int k = 0; k < 5; ++k) call[keys[k]] = calls[c][keys[k]];
                row["callbacks"].add(call);
            }
        }
        effects["c5k_active_player"].add(row);
    }
    if (update && !effects.has("cl4_initial_rebroadcast")) {
        accepted(bridge<decltype(&civ5core_ui_rebroadcast_notifications)>("civ5core_ui_rebroadcast_notifications")(coreHandle));
        effects["cl4_initial_rebroadcast"] = "client request after lifecycle consumers; actual native Update follows; native timing NOT VERIFIED";
    }
    if (update) {
        timedStage("notification_disk_gate");counted("notification_gate");
        svDiskGate("CL4 notification update audit snapshots");
        timedStage("notification_abi");counted("notification_abi");
        accepted(bridge<decltype(&civ5core_ui_update_notifications)>("civ5core_ui_update_notifications")(coreHandle));
    }
    timedStage("remaining_cycle_drain_flush_dispatch");
    if (!choice && providerState["c5o_city_screen_down"].boolean()) {
        // C5o: CL17 client item 3 (CL6 transition when CityView closes), outside any returned choice. The exit itself
        // already reached its listeners from Lua, so the echoed CL6.CityScreenChanged(false) is retained, not re-delivered.
        providerState["c5o_city_screen_down"] = false; stage = "civ5core_ui_set_city_screen(0)";
        if (copied(bridge<decltype(&civ5core_ui_read)>("civ5core_ui_read")(coreHandle))["city_screen_up"].boolean()) {
            providerState["c5o_exit_echo"] = true; setCoreCityScreen(*this, false);
        }
    }
    std::vector<int> dirty;  // CL18: this frame's pending true bits, in first-set order
    bool c5p = providerState["c5o_c5p_stream"].boolean();
    if (providerState["c5n_interface_mode"].type != J::Number)
        providerState["c5n_interface_mode"] = copied(bridge<decltype(&civ5core_ui_read)>("civ5core_ui_read")(coreHandle))["interface_mode"];
    auto cycleFrame = [&](std::string &stage) {
        // CL18: one cycle frame per idle frame with the user's AutoUnitCycle; what it publishes is the next frame.
        typedef const char *(__cdecl *Cycle)(civ5core_handle, int);
        Cycle cycle = (Cycle)GetProcAddress(GetModuleHandleA("civ5core64.dll"), "civ5core_ui_cycle_frame");
        J row = J::object();
        if (!cycle) row["disposition"] = "NOT RUN: civ5core_ui_cycle_frame absent from this core";
        else {
            // The same value OptionsManager.GetAutoUnitCycle() answers the installed Lua (options.cpp, owner UserSettings).
            J option = providerState[providerState.has("current_options") ? "current_options" : "committed_options"]["GetAutoUnitCycle"];
            require(option.type == J::Bool || option.type == J::Number, "CL18 AutoUnitCycle option read");
            int automatic = option.type == J::Bool ? (option.boolean() ? 1 : 0) : (option.num() != 0 ? 1 : 0);
            stage = "civ5core_ui_cycle_frame"; counted("cycle");row = copied(cycle(coreHandle, automatic)); row["auto_unit_cycle_option"] = option;
        }
        if (effects["c5n_cycle_frames"].type != J::Array) effects["c5n_cycle_frames"] = J::array();
        if (effects["c5n_cycle_frames"].a.size() < 64) effects["c5n_cycle_frames"].add(row);
    };
    // CL19 F1: drain until [], [idle: cycle frame, drain again], flush. CL18: drain, flush, cycle (published next frame).
    // A returned diplomacy keeps the engine operation open: drain only; the live dirty set waits for the next flush.
    bool diplomacy = providerState["m3_pending"].boolean() && !choice;
    for (int pass = 0; pass < (c5p && !choice && !diplomacy ? 2 : 1); ++pass) {
    if (pass) cycleFrame(stage);
    for (;;) {
        J batch;
        if (effects["cl4_deferred_callbacks"].type == J::Array && !effects["cl4_deferred_callbacks"].a.empty()) {
            batch = effects["cl4_deferred_callbacks"]; effects["cl4_deferred_callbacks"] = J::array(); // AI-frame rows first, in order
        } else { stage = "civ5core_ui_drain_callbacks"; counted("drain");batch = copied(bridge<decltype(&civ5core_ui_drain_callbacks)>("civ5core_ui_drain_callbacks")(coreHandle)); }
        require(batch.type == J::Array, "CL4 callback array required");
        if (batch.a.empty()) break;
        counted("callback_records",(unsigned)batch.a.size());
        for (size_t i = 0; i < batch.a.size(); ++i) {
            J row = batch[i];
            m2Trace(*this, "CL4 callback dequeue", row);
            row["client_sequence"] = sequence++;
            row["disposition"] = "NOT RUN: callback-to-Lua mapping/visibility requires contract";
            std::string name = row["name"].str();
            if (c5p && cl19Row(*this, row)) {
            } else if (name == "ui.AddNotification" || name == "ui.RemoveNotification") {
                J args = notificationArgs(row);
                bool add = name == "ui.AddNotification";
                // C5j: the cache read is refused inside a returned mandatory choice; the legal envelope names the player.
                // C5z keeps its existing legal-envelope source in play; the notifications cache read itself does not snapshot.
                bool envelope = choice || providerState["c5z_play"].boolean();
                stage = envelope ? "civ5core_legal_commands (player)" : "civ5core_ui_notifications (occurrence)";
                J current = envelope ? copied(bridge<decltype(&civ5core_legal_commands)>("civ5core_legal_commands")(coreHandle)) :
                    copied(bridge<decltype(&civ5core_ui_notifications)>("civ5core_ui_notifications")(coreHandle));
                if (args.a.back().num() != current["player"].num()) row["disposition"] = "filtered: another player's notification";
                else {
                    // Copy each occurrence: a later Add/Remove can already have changed the native cache.
                    row["lua_event"] = add ? "Events.NotificationAdded" : "Events.NotificationRemoved";
                    row["lua_args"] = args; row["listeners"] = (int)subscribers[row["lua_event"].str()].size();
                    if (add && choice) row["current_cache_push_count"] = "NOT RUN: cache push refused in a mandatory choice; copied occurrence payload delivered";
                    if (add && !choice) {
                        int top = lua_gettop(state);
                        stage = "civ5core_lua_push_notification"; int count = bridge<decltype(&civ5core_lua_push_notification)>("civ5core_lua_push_notification")(
                            coreHandle, state, (int)args[0].num());
                        require(count == 0 || (count == 7 && lua_gettop(state) == top + 7), "CL4 seven-scalar push contract");
                        J pushed = J::array();
                        for (int j = 0; j < count; ++j) pushed.add(get(state, top + j + 1));
                        lua_settop(state, top);
                        row["current_cache_push_count"] = count;
                        row["current_cache_matches_occurrence"] = count == 7 && pushed.dump() == args.dump();
                        if (count == 7 && pushed.dump() == args.dump()) args = pushed;
                    }
                    try { dispatchEvent(row["lua_event"].str(), args); row["disposition"] = "delivered"; }
                    catch (const std::exception &e) { row["disposition"] = "delivery failed"; row["error"] = e.what(); }
                }
            } else if (name == "CL6.CityScreenChanged") {
                J fields = J::object();
                for (size_t j = 0; j < row["payload"].a.size(); ++j) fields[row["payload"][j]["name"].str()] = row["payload"][j]["value"];
                require(fields["up"].type == J::Bool, "CL6 city transition boolean payload");
                if (!fields["up"].boolean() && providerState["c5o_exit_echo"].boolean()) {
                    providerState["c5o_exit_echo"] = false;
                    row["disposition"] = "retained: the Lua-fired SerialEventExitCityScreen already reached its listeners (CL17)";
                } else {
                row["lua_event"] = fields["up"].boolean() ? "Events.SerialEventEnterCityScreen" : "Events.SerialEventExitCityScreen";
                row["lua_args"] = J::array(); row["listeners"] = (int)subscribers[row["lua_event"].str()].size();
                dispatchEvent(row["lua_event"].str(), row["lua_args"]); row["disposition"] = "delivered";
                }
            } else if (name == "ui.AddPopup" && row["payload"].a.size() == 1 && row["payload"][0]["value"].type == J::Object) {
                // C5k: the engine's CvPopupInfo reaches Events.SerialEventGameMessagePopup as one table. Only the
                // fields the info carries are set; Choice1..3, Data4/5 and Priority defaults are UNKNOWN (left nil).
                const J &info = row["payload"][0]["value"]; J popup = J::object();
                popup["Type"] = info["eButtonPopupType"]; popup["Data1"] = info["iData1"]; popup["Data2"] = info["iData2"];
                popup["Data3"] = info["iData3"]; popup["Option1"] = info["bOption1"]; popup["Option2"] = info["bOption2"];
                popup["Text"] = info["szText"];
                for (auto i = popup.o.begin(); i != popup.o.end(); ++i) require(i->second.type != J::Null, "C5k CvPopupInfo field missing: " + i->first);
                row["lua_event"] = "Events.SerialEventGameMessagePopup"; row["lua_args"] = J::array(); row["lua_args"].add(popup);
                row["unset_fields"] = "Choice1 Choice2 Choice3 Data4 Data5 Priority (defaults UNKNOWN)";
                if (c5p) {  // CL19 row 25: Data4 = iFlags, Data5 = 0, Priority = 10000; Choice1..3 stay absent (INTERIM)
                    require(info["iFlags"].type == J::Number, "CL19 CvPopupInfo iFlags missing");
                    J &lua = row["lua_args"][0]; lua["Data4"] = info["iFlags"]; lua["Data5"] = 0; lua["Priority"] = 10000;
                    row["unset_fields"] = "Choice1 Choice2 Choice3 (CL19 row 25 INTERIM)";
                }
                row["listeners"] = (int)subscribers[row["lua_event"].str()].size();
                try { dispatchEvent(row["lua_event"].str(), row["lua_args"]); row["disposition"] = "delivered"; }
                catch (const std::exception &e) { row["disposition"] = "delivery failed"; row["error"] = e.what(); }
            } else if (name == "ui.updateCityScreen") {
                // CL17 interim contract: in stream order (after CL6.CityScreenChanged), deliver the refresh request as
                // Events.SerialEventCityScreenDirty() with no arguments; CityView's own context update runs next frame.
                row["lua_event"] = "Events.SerialEventCityScreenDirty"; row["lua_args"] = J::array();
                row["listeners"] = (int)subscribers[row["lua_event"].str()].size();
                try { dispatchEvent(row["lua_event"].str(), row["lua_args"]); row["disposition"] = "delivered"; }
                catch (const std::exception &e) { row["disposition"] = "delivery failed"; row["error"] = e.what(); }
                if (!effects.has("cl6_city_refresh")) effects["cl6_city_refresh"] = J::array();
                effects["cl6_city_refresh"].add(row);
            } else if (name == "CL4.RequestMinimapBroadcast") {
                row["disposition"] = "pending renderer; no texture event";
                effects["cl4_minimap"].add(row);
            } else if (const J *entry = resumeEntry(resumeContract(), row)) {
                J fields = payloadFields(row), args = J::array();
                for (size_t a = 0; a < (*entry)["args"].a.size(); ++a) {
                    std::string path = (*entry)["args"][a].str(); size_t dot = path.find('.');
                    std::string field = path.substr(0, dot);
                    require(fields.has(field) && (dot == std::string::npos || fields[field].has(path.substr(dot+1))), "C5n contract payload field missing: " + path);
                    args.add(dot == std::string::npos ? fields[field] : fields[field][path.substr(dot+1)]);
                }
                row["contract"] = *entry; deliverResumeRow(row, (*entry)["event"].str(), args);
            } else if (name == "ui.setDirty") {
                J fields = payloadFields(row); int bit = (int)fields["e"].num(-1);
                require(fields["e"].type == J::Number && fields["b"].type == J::Bool, "CL18 setDirty payload (e, b)");
                std::vector<int>::iterator at = std::find(dirty.begin(), dirty.end(), bit);
                if (fields["b"].boolean()) { if (at == dirty.end()) dirty.push_back(bit); row["disposition"] = dirtyTransport(bit) ? "coalesced (CL18)" : "no transport (CL18)"; }
                else { if (at != dirty.end()) dirty.erase(at); row["disposition"] = "cancels a pending true (CL18)"; }
            } else if (name == "ui.selectUnit" || name == "ui.ClearSelectionList") {
                if (std::find(dirty.begin(), dirty.end(), 19) == dirty.end()) dirty.push_back(19);
                row["disposition"] = "native selection change: UnitInfo dirty (CL18)";
            } else if (name == "ui.setInterfaceMode") {
                J fields = payloadFields(row); require(fields["m"].type == J::Number, "CL18 setInterfaceMode payload");
                J old = providerState["c5n_interface_mode"]; providerState["c5n_interface_mode"] = fields["m"];
                if (old.type == J::Number && old.num() != fields["m"].num()) {
                    J args = J::array(); args.add(old); args.add(fields["m"]); deliverResumeRow(row, "Events.InterfaceModeChanged", args);
                } else row["disposition"] = "mode unchanged: nothing (CL18)";
            } else if (name == "ui.setCycleSelectionCounter" || name == "ui.changeCycleSelectionCounter") {
                row["disposition"] = "consumed by civ5core_ui_cycle_frame at idle (CL18)";
            }
            effects["cl4_callbacks"].add(row);
        }
    }
    }
    if (c5p && diplomacy) {
        if (effects["c5o_flushes"].type != J::Array) effects["c5o_flushes"] = J::array();
        effects["c5o_flushes"].add("deferred: returned diplomacy (engine operation open)");
    } else if (c5p) {
        // CL19 rows 5, 8, 9: the engine's per-frame flush on its live dirty set, events in the returned order.
        typedef const char *(__cdecl *Flush)(civ5core_handle);
        Flush flush = (Flush)GetProcAddress(GetModuleHandleA("civ5core64.dll"), "civ5core_ui_flush_dirty");
        require(flush != NULL, "CL19 civ5core_ui_flush_dirty export missing");
        stage = "civ5core_ui_flush_dirty"; counted("flush");J result = copied(flush(coreHandle));
        require(result["events"].type == J::Array, "CL19 flush events array");
        counted("flush_events",(unsigned)result["events"].a.size());
        for (size_t i = 0; i < result["events"].a.size(); ++i) {
            J row = J::object(); row["name"] = "civ5core_ui_flush_dirty"; row["bit"] = result["events"][i]["bit"];
            std::string event = result["events"][i]["event"].str();  // the flush names the bare Lua event
            row["client_sequence"] = sequence++; deliverResumeRow(row, event.compare(0, 7, "Events.") ? "Events." + event : event, J::array());
        }
        result.o.erase("events"); if (effects["c5o_flushes"].type != J::Array) effects["c5o_flushes"] = J::array();
        if (effects["c5o_flushes"].a.size() < 256) effects["c5o_flushes"].add(result);
    } else {
        for (size_t i = 0; i < dirty.size(); ++i) if (dirtyTransport(dirty[i])) {
            J row = J::object(); row["name"] = "ui.setDirty (frame)"; row["bit"] = dirty[i]; row["client_sequence"] = sequence++;
            deliverResumeRow(row, dirtyTransport(dirty[i]), J::array());
        }
        if (!choice) cycleFrame(stage);
    }
    timedStage("final_notification_cache");
    stage = "civ5core_ui_notifications (cache)"; if (!choice && !providerState["c5z_play"].boolean()) {
        counted("notification_cache");effects["cl4_notifications"] = copied(bridge<decltype(&civ5core_ui_notifications)>("civ5core_ui_notifications")(coreHandle));
    }
    timedStage("effects_write_json_including_gate");
    if (!providerState["c5z_play"].boolean()) {counted("effects_write");writeJson("client/out/m2-bridges.json", effects);} // Existing per-pump audit, unchanged.
    finishTiming(NULL);
    } catch (const std::exception &e) {
        if(timed) timing["operation_stage"]=stage;
        finishTiming(e.what());
        if (!choice) throw;
        throw std::runtime_error(std::string("C5j pending pump ") + stage + ": " + e.what());
    } catch(...) {finishTiming("non-standard exception");throw;}
}
}
