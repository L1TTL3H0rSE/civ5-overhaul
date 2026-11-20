#include "m3.h"
#include "lua_host.h"
#include "render.h"
#include "sv_gate.h"
#include "c5w_memory.h"
#include "../../host/core/civ5core64.h"
namespace c3 {
template<class T> static T api(const char *name) {
    T fn = (T)GetProcAddress(GetModuleHandleA("civ5core64.dll"), name);
    require(fn != NULL, std::string("CL8 export missing: ")+name); return fn;
}
static std::string error() { return api<decltype(&civ5core_last_error)>("civ5core_last_error")(); }
static J read(const char *name, LuaHost &host) {
    typedef const char *(__cdecl *Read)(civ5core_handle);
    const char *value = api<Read>(name)(host.coreHandle);
    if (!value) throw std::runtime_error(error()); return parseJson(std::string(value));
}
static void array(J &value) { if (value.type == J::Null) value = J::array(); }

void m3LoadDiplomacy(LuaHost &host) {
    UI &ui = host.ui; require(!ui.leaderRoot, "one leader application root");
    J contract = jsonFile("client/spec/c5e-diplo.json"), sources = J::array();
    const char *names[] = {"LeaderHeadRoot", "DiscussionDialog", "DiploTrade", "DiscussLeader"};
    const char *luaAliases[] = {"EUI.Root", "VP.Discussion", "EUI.DiploTrade", ""};
    const char *xmlAliases[] = {"EUI.RootXML", "VP.DiscussionXML", "CP.DiploTradeXML", ""};
    for (int i = 0; i < 4; ++i) {
        J row = J::object(); row["id"] = 1000+i; row["request"] = std::string("Assets/UI/InGame/LeaderHead/")+names[i];
        row["route"] = names[i]; row["phase"] = "C5e leader application startup; outside M2 125";
        row["xml"] = J::array(); row["lua"] = J::array();
        const char *extensions[] = {"xml", "lua"}; const char *aliases[] = {xmlAliases[i], luaAliases[i]};
        for (int kind = 0; kind < 2; ++kind) {
            std::string path = ui.vfs.resolve(std::string(names[i])+"."+extensions[kind]);
            std::string digest = hash(ui.vfs.read(path));
            if (*aliases[kind]) {
                require(path == contract["aliases"][aliases[kind]].str(), "C5e selected leader source differs: "+path);
                bool sealed = false;
                for (size_t f = 0; f < contract["files"].a.size(); ++f)
                    if (contract["files"][f]["alias"].str() == aliases[kind]) sealed = digest == contract["files"][f]["sha256"].str();
                require(sealed, "C5e selected source hash mismatch: "+path);
            } else if (ui.vfs.profile["source_hashes"].has(path))
                require(digest == ui.vfs.profile["source_hashes"][path].str(), "C4j DiscussLeader source changed");
            row[extensions[kind]].add(path); row["source_hashes"][path] = digest;
        }
        ui.vfs.profile["context_manifest"]["contexts"].add(row); sources.add(row);
    }
    std::string trade = ui.vfs.resolve("TradeLogic.lua");
    require(trade == contract["aliases"]["EUI.Trade"].str(), "C5e TradeLogic winner mismatch");
    for (size_t f = 0; f < contract["files"].a.size(); ++f) if (contract["files"][f]["alias"].str() == "EUI.Trade")
        require(hash(ui.vfs.read(trade)) == contract["files"][f]["sha256"].str(), "C5e TradeLogic hash mismatch");
    Xml declaration; declaration.tag = "LuaContext"; declaration.attr["FileName"] = "Assets/UI/InGame/LeaderHead/LeaderHeadRoot";
    declaration.attr["ID"] = "LeaderHeadRoot"; declaration.attr["Hidden"] = "True";
    ui.leaderRoot = ui.loadContext("LeaderHeadRoot", NULL, &declaration);
    host.effects["cl8_leader_sources"] = sources;
    writeText("client/out/m3-leader-sources.json", sources.dump()+"\n");
}
J m3PendingStamp(const J &legal, unsigned long long generation) {
    J envelope = legal; envelope["phase"] = "human_active";
    J stamp = commandStamp(envelope, generation);
    require(legal["phase"].str() == "diplomacy", "C5d original leader input requires current diplomacy");
    require(legal["diplomacy"]["from"].type == J::Number && legal["diplomacy"]["state"].type == J::Number,
            "C5d pending speaker/state absent");
    stamp["phase"] = legal["phase"]; stamp["speaker"] = legal["diplomacy"]["from"]; stamp["state"] = legal["diplomacy"]["state"];
    return stamp;
}
std::string m3PendingRequest(const J &legal, const J &input, unsigned long long generation, const std::string &last) {
    require(m3PendingStamp(legal, generation).dump() == input["stamp"].dump(), "C5d stale generation/speaker/state/sequence input refused");
    std::string request = input["pending_request"].str(); int offered = 0;
    for (size_t i = 0; i < legal["commands"].a.size(); ++i) offered += legal["commands"][i]["request"].str() == request;
    require(!request.empty() && offered == 1 && last != request, "C5d stale/duplicate/unoffered answer refused");
    return request;
}
static int dispatch(lua_State *L) {
    LuaHost &host = *(LuaHost *)lua_touserdata(L, lua_upvalueindex(1));
    try {
        require(lua_gettop(L) == 5, "CL8 five-field AILeaderMessage required");
        J args = J::array(); for (int i = 1; i <= 5; ++i) args.add(host.get(L, i));
        array(host.effects["cl8_pending_messages"]); host.effects["cl8_pending_messages"].add(args);
        size_t first = host.calls.a.size();
        host.dispatchEvent("Events.AILeaderMessage", args);
        std::string failure;
        for (size_t i = first; i < host.calls.a.size(); ++i)
            if (host.calls[i]["api"].str() == "Lua.callback" && !host.calls[i]["completed"].boolean()) {
                array(host.effects["cl8_pending_callback_failures"]);
                host.effects["cl8_pending_callback_failures"].add(host.calls[i]);
                if (failure.empty()) failure = "C5B-RESUME-UI: "+host.calls[i]["context"].str()+": "+host.calls[i]["diagnostic"].str();
            }
        require(failure.empty(), failure);
        return 0;
    } catch (const std::exception &e) { lua_pushstring(L, e.what()); }
    return lua_error(L);
}
static int dispatchOnce(LuaHost &host, std::string &failure) {
    require(host.providerState["m3_pending"].boolean() && host.coreFailure.empty(), "CL8 dispatch needs a healthy returned decision");
    lua_State *L = host.state; int top = lua_gettop(L);
    lua_pushlightuserdata(L, &host); lua_pushcclosure(L, dispatch, 1);
    int result = api<decltype(&civ5core_lua_dispatch_pending)>("civ5core_lua_dispatch_pending")(host.coreHandle, L, -1);
    failure = result < 0 ? error() : "CL8 pending event absent or already consumed";
    lua_settop(L, top);
    J row = J::object(); row["result"] = result; if (result != 1) row["error"] = failure;
    if (host.providerState["cl22_reply"].type == J::Object) row["cl22_reply"] = true;
    array(host.effects["cl8_pending_dispatch"]); host.effects["cl8_pending_dispatch"].add(row);
    return result;
}
void m3DispatchPending(LuaHost &host) {
    std::string failure; require(dispatchOnce(host, failure) == 1, failure);
}
// CL22 (row 48): one reply entry per dispatch (1), 0 once every entry is delivered.
int m3DispatchReply(LuaHost &host) {
    std::string failure; int result = dispatchOnce(host, failure); require(result >= 0, failure); return result;
}
// Copies both engine streams into the effects in order; remembers the engine's leave (stream 0) and
// CL22.LeaderReplyOpened (the ui callbacks, as CONTRACT row 48 names it) for the caller.
static void drainStreams(LuaHost &host) {
    const char *streams[] = {"civ5core_drain_events", "civ5core_ui_drain_callbacks"};
    array(host.effects["cl4_deferred_callbacks"]); array(host.effects["civ5core_ui_drain_callbacks"]);
    J pending = host.effects["cl4_deferred_callbacks"]; host.effects["cl4_deferred_callbacks"] = J::array();
    for (int stream = 0; stream < 2; ++stream) for (;;) {
        J rows = stream == 1 && !pending.a.empty() ? pending : read(streams[stream], host); pending = J::array();
        if (rows.a.empty()) break;
        array(host.effects[streams[stream]]);
        for (size_t i = 0; i < rows.a.size(); ++i) {
            host.effects[streams[stream]].add(rows[i]);
            if (stream == 0 && rows[i]["name"].str() == "CL8.LeavingLeaderViewMode") host.providerState["cl8_leaving"] = true;
            if (stream == 1 && rows[i]["name"].str() == "CL22.LeaderReplyOpened") host.providerState["cl22_reply"] = rows[i];
        }
        // PLAY keeps the same drain boundary without retaining every decoded engine batch.
        if (stream == 0 && host.providerState["c5z_play"].boolean()) c5wSpillCoreEvents(host);
    }
}
J m3ReplyOpened(LuaHost &host) {
    drainStreams(host); J reply = host.providerState["cl22_reply"]; return reply.type == J::Object ? reply : J();
}
// Upvalues retain the original function and its real input arguments. No answer
// is manufactured here: the engine transaction observes the original handler.
static int originalResponse(lua_State *L) {
    int argc = (int)lua_tointeger(L, lua_upvalueindex(2));
    lua_pushvalue(L, lua_upvalueindex(3));
    for (int i = 0; i < argc; ++i) lua_pushvalue(L, lua_upvalueindex(4+i));
    lua_call(L, argc, LUA_MULTRET);
    int results = lua_gettop(L); lua_pushvalue(L, lua_upvalueindex(1)); int table = lua_gettop(L);
    for (int i = 1; i <= results; ++i) { lua_pushvalue(L, i); lua_rawseti(L, table, i); }
    lua_pushinteger(L, results); lua_rawseti(L, table, 0); return 0;
}
// C5z play: the owner's click on a leader control inside a returned diplomacy decision is staged as the M3 driver's click
// stages it (R6/CL8: DiscussionDialog ButtonK -> iButtonID K, Back/Cancel -> 0); a control with no single offered answer
// stages nothing, so the C5d answer gate refuses it.
// C5x Q-010 for the owner's clicks: inside a returned choice, closing an informational splash (CONTRACT row 83) and
// selecting a city-event row (its ConfirmButton answers) are plain callbacks, as the M4 driver sends them.
bool m3PlainInChoice(const std::string &xml, const std::string &id) {
    static const char *splashes[] = {"techawardpopup.xml", "wonderpopup.xml", "neweraPopup.xml", "goldenagepopup.xml", "naturalwonderpopup.xml",
        "greatpersonrewardpopup.xml", "goodyhutpopup.xml", "barbariancamppopup.xml", "textpopup.xml"};
    for (int k = 0; k < 9; ++k) if (lower(xml) == lower(splashes[k])) return true;
    return lower(xml) == "eventchoicepopupcity.xml" && id != "ConfirmButton";
}
void m3PlayAnswerInput(LuaHost &host, Node *control) {
    host.providerState.o.erase("command_input");
    try {
        J before = read("civ5core_legal_commands", host), input = J::object();
        input["stamp"] = m3PendingStamp(before, host.coreHandle);
        // Only the contract-mapped controls answer; any other leader control (trade table items, Accept) stages nothing.
        bool back = control->id == "BackButton" || control->id == "CancelButton";
        bool numbered = control->id.size() > 6 && control->id.compare(0, 6, "Button") == 0 && atoi(control->id.c_str()+6) > 0;
        if (!back && !numbered) return;
        int button = numbered ? atoi(control->id.c_str()+6) : 0, matches = 0;
        for (size_t i = 0; i < before["commands"].a.size(); ++i) {
            const J &c = before["commands"][i];
            if (c["type"].str() == "diplomacy_choice" && c["x"].dump() == before["diplomacy"]["from"].dump() && c["y"].num(-1) == button) {
                input["pending_request"] = c["request"]; ++matches;
            }
        }
        if (matches == 1) host.providerState["command_input"] = input;
    } catch (const std::exception &) {}
}
int m3PendingCallback(LuaHost &host, lua_State *L, int argc) {
    int base = lua_gettop(L)-argc-1; J row = J::object();
    try {
        J before = read("civ5core_legal_commands", host), stamp = m3PendingStamp(before, host.coreHandle);
        const J &input = host.providerState["command_input"];
        row["request"] = m3PendingRequest(before, input, host.coreHandle, host.providerState["last_command_request"].str());
        row["stamp"] = stamp; row["input"] = input;
        row["before_ui"] = read("civ5core_ui_state", host);
        lua_newtable(L); lua_insert(L, base+1); lua_pushinteger(L, argc); lua_insert(L, base+2);
        lua_pushcclosure(L, originalResponse, argc+3);
        svDiskGate("CL8 original answer command audit snapshots");
        host.providerState["m3_response_inflight"] = true;
        int ok = api<decltype(&civ5core_lua_pending_response)>("civ5core_lua_pending_response")(host.coreHandle, L, base+1);
        std::string failure = ok ? "" : error(); host.providerState["m3_response_inflight"] = false;
        row["transport"] = "civ5core_lua_pending_response"; row["reply"]["returned"] = ok;
        row["reply"]["scope"] = "CL8 atomic response result; exact native command reply remains in engine journal";
        require(ok != 0, failure);
        row["after_legal"] = read("civ5core_legal_commands", host); row["after_ui"] = read("civ5core_ui_state", host);
        require(row["after_legal"]["next_sequence"].num() == before["next_sequence"].num()+1, "C5d answer did not consume exactly one native command sequence");
        row["outcome"] = "ok"; array(host.effects["cl5_commands"]); host.effects["cl5_commands"].add(row);
        host.providerState["last_command_request"] = row["request"]; host.providerState["m3_pending_answered"] = true;
        lua_getupvalue(L, base+1, 1); int table = lua_gettop(L);
        lua_rawgeti(L, table, 0); int count = (int)lua_tointeger(L, -1); lua_pop(L, 1);
        for (int i = 1; i <= count; ++i) lua_rawgeti(L, table, i);
        lua_remove(L, table); lua_remove(L, base+1);
        return 0;
    } catch (const std::exception &e) {
        host.providerState["m3_response_inflight"] = false;
        row["outcome"] = "refused"; row["error"] = e.what();
        array(host.effects["cl8_response_refusals"]); host.effects["cl8_response_refusals"].add(row);
        lua_settop(L, base); lua_pushstring(L, e.what()); return LUA_ERRRUN;
    }
}
// C5j: an original click while a returned mandatory choice is pending runs inside
// civ5core_lua_choice_response; each original answer call stages one player_v1 tuple.
bool m3ChoiceResponseAccepted(const J &reply) {
    const J &commands=reply["choice_commands"];
    if(reply["status"].str()!="ok" || reply["unsubmitted"].type!=J::Number || reply["unsubmitted"].num()!=0 ||
        commands.type!=J::Array || commands.a.empty()) return false;
    // The top-level status is the last staged submit; selection/production tails can still refuse afterwards.
    for(size_t i=0;i<commands.a.size();++i)
        if(commands[i]["request"].str().empty() || commands[i]["reply"]["status"].str()!="ok") return false;
    return true;
}
int m3ChoiceCallback(LuaHost &host, lua_State *L, int argc) {
    int base = lua_gettop(L)-argc-1; J row = J::object();size_t responseIndex=0;
    try {
        require(host.choiceCameraRequests.empty(), "choice response has unretired camera requests");
        J before = read("civ5core_legal_commands", host);
        row["input"] = host.providerState["command_input"]; row["before_legal_sequence"] = before["next_sequence"];
        row["before_ui"] = read("civ5core_ui_state", host);
        lua_newtable(L); lua_insert(L, base+1); lua_pushinteger(L, argc); lua_insert(L, base+2);
        lua_pushcclosure(L, originalResponse, argc+3);
        svDiskGate("CL9 original choice answer audit snapshots");
        host.providerState["m3_choice_inflight"] = true;
        const char *value = api<decltype(&civ5core_lua_choice_response)>("civ5core_lua_choice_response")(host.coreHandle, L, base+1);
        std::string reply = value ? value : error(); host.providerState["m3_choice_inflight"] = false;
        row["transport"] = "civ5core_lua_choice_response";
        require(value != NULL, reply);
        row["reply"] = parseJson(reply);
        row["after_legal"] = read("civ5core_legal_commands", host); row["after_ui"] = read("civ5core_ui_state", host);
        const J &staged = row["reply"]["choice_commands"];
        require(staged.type == J::Array, "CL9 choice reply without choice_commands");
        array(host.effects["cl5_commands"]); array(host.effects["c5j_choice_responses"]);
        for (size_t i = 0; i < staged.a.size(); ++i) {
            J command = staged[i]; command["transport"] = "civ5core_lua_choice_response"; command["input"] = row["input"];
            command["choice_response"] = (int)host.effects["c5j_choice_responses"].a.size();
            if (!command.has("outcome") || command["outcome"].type == J::Null) command["outcome"] = command["status"];
            // CL16: a staged choice command carries the core's reply envelope; its status is the outcome.
            if (command["outcome"].type == J::Null && command["reply"].type == J::Object) command["outcome"] = command["reply"]["status"];
            host.effects["cl5_commands"].add(command);
            if (command.has("request")) host.providerState["last_command_request"] = command["request"];
        }
        require(m3ChoiceResponseAccepted(row["reply"]), "CL9 choice response refused or incomplete: "+row["reply"].dump());
        row["outcome"] = "ok";
        if(!host.choiceCameraRequests.empty()) row["camera_deferred_count"]=(int)host.choiceCameraRequests.size();
        responseIndex=host.effects["c5j_choice_responses"].a.size();host.effects["c5j_choice_responses"].add(row);
        lua_getupvalue(L, base+1, 1); int table = lua_gettop(L);
        lua_rawgeti(L, table, 0); int count = (int)lua_tointeger(L, -1); lua_pop(L, 1);
        for (int i = 1; i <= count; ++i) lua_rawgeti(L, table, i);
        lua_remove(L, table); lua_remove(L, base+1);
    } catch (const std::exception &e) {
        host.providerState["m3_choice_inflight"] = false;
        c6FinishChoiceFocus(host,J());
        row["outcome"] = "refused"; row["error"] = e.what();
        array(host.effects["c5j_choice_responses"]); host.effects["c5j_choice_responses"].add(row);
        lua_settop(L, base); lua_pushstring(L, e.what()); return LUA_ERRRUN;
    }
    // Native acceptance is final before presentation reads run; a camera error must not relabel it as refused.
    try {c6FinishChoiceFocus(host,row["reply"]);return 0;}
    catch(const std::exception &e) {
        host.effects["c5j_choice_responses"][responseIndex]["camera_error"]=e.what();
        std::string error=std::string("accepted choice; deferred camera failed: ")+e.what();
        lua_settop(L,base);lua_pushstring(L,error.c_str());return LUA_ERRRUN;
    }
}
void m3ContinueTurn(LuaHost &host) {
    require(host.providerState["m3_pending_answered"].boolean(), "C5d cannot resume before an original answer");
    require(host.providerState["core_owner_thread"].num() == GetCurrentThreadId(), "CL8 continuation opening thread required");
    // Deliver the engine's actual completion event, not an invented scene ack.
    drainStreams(host);
    bool leaving = host.providerState["cl8_leaving"].boolean();
    host.providerState.o.erase("cl8_leaving"); host.providerState.o.erase("cl22_reply");
    svDiskGate("CL8 same-turn continuation audit snapshots");
    host.providerState["command_inflight"] = true;
    const char *value = api<decltype(&civ5core_end_turn_interactive)>("civ5core_end_turn_interactive")(host.coreHandle, 90000);
    std::string failure = value ? "" : error();
    host.providerState["command_inflight"] = false;
    if (!value) { host.coreFailure = failure; throw std::runtime_error(host.coreFailure); }
    J reply = parseJson(std::string(value)); array(host.effects["cl8_continuations"]); host.effects["cl8_continuations"].add(reply);
    host.providerState["m3_pending"] = reply["status"].str() == "pending_decision";
    host.providerState["m3_decision_kind"] = reply["decision_kind"];
    host.providerState["m3_blocking_type"] = reply["blocking_type"];  // C5s: a continuation can return research (1) / city event (26)
    host.providerState["m3_pending_answered"] = false;
    host.providerState["c5s_choice_after_continuation"] = host.providerState["m3_pending"].boolean() && reply["decision_kind"].str() == "mandatory_choice";
    // The answered-but-suspended window refuses UI operations (CL13: LeaderHeadRoot's
    // SetLeaderHeadRootUp -> "refused during a mandatory human choice"), so the copied
    // engine event reaches its original listeners at the returned boundary, before
    // the next leader message is dispatched. Native delivery timing: NOT VERIFIED.
    if (leaving) {
        J row = J::object(); row["event"] = "Events.LeavingLeaderViewMode"; row["delivered_after"] = reply["status"];
        size_t first = host.calls.a.size();
        host.dispatchEvent("Events.LeavingLeaderViewMode", J::array());
        row["listeners"] = J::array();
        for (size_t c = first; c < host.calls.a.size(); ++c) if (host.calls[c]["api"].str() == "Lua.callback") row["listeners"].add(host.calls[c]);
        array(host.effects["c5h_leaving_leader"]); host.effects["c5h_leaving_leader"].add(row);
    }
    require(host.providerState["m3_pending"].boolean() || reply["status"].str() == "ok", "CL8 continuation failed: "+reply.dump());
}
}
