#include "vector_probe.h"
namespace c3 {
static J one(const J &value) { J a = J::array(); a.add(value); return a; }
static J values(const J &typed) { J a = J::array(); for (size_t i = 0; i < typed.a.size(); ++i) a.add(typed[i]["value"]); return a; }
static std::string fixturePath() { static int serial = 0; return "client/out/c4h-provider-" + J((int)GetCurrentProcessId()).dump() + "-" + J(serial++).dump() + ".db"; }
static void registry(MenuProbe &p, const J &in, bool versions) {
    std::string path = fixturePath(); Database db(path, true, true);
    if (versions) {
        db.query("CREATE TABLE Mods(ModID TEXT,Version INTEGER,Activated INTEGER)");
        for (size_t i = 0; i < in["activated_versions"].a.size(); ++i) { J args = one(in["activated_versions"][i]); db.query("INSERT INTO Mods VALUES('id',?,1)", args); }
    } else {
        db.query("CREATE TABLE ModProperties(ModID TEXT,Version INTEGER,Name TEXT,Value TEXT)");
        for (size_t i = 0; i < in["provider_rows"].a.size(); ++i) { J args = one(in["provider_rows"][i]["Value"]); db.query("INSERT INTO ModProperties VALUES('id',1,'p',?)", args); }
    }
    p.lua.providerState["mods_database"] = path;
}
static void store(MenuProbe &p, bool user = false) {
    std::string path = fixturePath(), key = basename(path.substr(0, path.size() - 3));
    if (user) path = "client/out/" + key + "-1.db";
    { Database db(path, true, true); db.query("CREATE TABLE SimpleValues(Name TEXT PRIMARY KEY,Value boolean)"); db.query("INSERT INTO SimpleValues VALUES('key',0)"); }
    if (user) { p.lua.providerState["userdata_root"] = "client/out"; p.global("store_key", key); p.run("Modding.OpenUserData(store_key,1,true)"); return; }
    p.lua.providerState["save_data_provider"]["available"] = true; p.lua.providerState["save_data_provider"]["path"] = path;
    p.run("Modding.OpenSaveData()");
}
J c4gProtocolsVector(MenuProbe &p, const std::string &id, const J &in) {
    int rule = atoi(id.substr(id.find(".r") + 2).c_str()); J out = J::object(); J &session = p.lua.providerState["session_provider"];
    if (rule == 1) { J before = p.lua.effects; p.lua.evaluate(p.context, "local captured=Network." + in["member"].str() + "; assert(type(captured)=='function'); return nil"); out["provider_calls"] = p.lua.effects.dump() == before.dump() ? 0 : 1; return out; }
    if (rule == 2) {
        session["turn_slices"][in["player"].dump()] = in["provider"]; out["results"] = values(p.call("Network.GetLocalTurnSliceInfo", one(in["player"])));
        out["forwarded_player"] = p.lua.effects["turn_slice_player"]; return out;
    }
    if (rule == 3 || rule == 7 || rule == 16) {
        session["request_sink"] = true; out["results"] = values(p.call(in["operations"][0]["call"].str(), in["operations"][0]["args"]));
        if (rule == 3) out["forwarded_slot"] = p.lua.effects["session_request"]["value"];
        if (rule == 16) out["existence_checked"] = p.lua.effects.has("cloud_query"); return out;
    }
    if (rule == 4) {
        session["friends_service_present"] = in["service"]; session["friends"] = J::array();
        for (size_t i = 0; i < in["friends"].a.size(); ++i) { J row = in["friends"][i]; row["playerName"] = row["name"]; row["steamID"] = row["id"]; session["friends"].add(row); }
        out["results"] = values(p.run("Matchmaking.GetFriendList()")); return out;
    }
    if (rule == 5) { session["request_sink"] = true; session["status"] = in["native_status"]; out["results"] = values(p.run("Matchmaking.HostHotSeatGame()")); return out; }
    if (rule == 6) { session["session_present"] = !in["no_session"].boolean(); out["results"] = values(p.run("Matchmaking." + in["call"].str() + "()")); return out; }
    if (rule == 8) { out["results"] = values(p.run(in["call"].str() + "()")); out["cloud_written"] = p.lua.effects.has("cloud_write"); return out; }
    if (rule == 9 || rule == 13) {
        registry(p, in, rule == 13); out["results"] = values(p.run(rule == 13 ? "Modding.GetActivatedModVersion('id')" : "Modding.GetModProperty('id',1,'p')")); return out;
    }
    if (rule == 10) {
        std::string receiver = in["receiver"].str(); if (receiver != "DB") store(p, receiver == "UserData");
        p.call(receiver == "DB" ? "DB.Query" : "__store.Query", one(in["sql"]));
        out["explicit_arguments"] = one(in["sql"]); out["receiver_injected"] = false;
        out["returns"] = p.lua.evaluate(p.context, "return type(__iterator)=='function'").boolean() ? "retained iterator" : "invalid";
        p.lua.evaluate(p.context, "__store=nil; collectgarbage('collect'); assert(__iterator()~=nil); return nil"); return out;
    }
    if (rule == 11) { out["omit_registration"] = !p.lua.evaluate(p.context, "return type(" + in["area"].str() + ")== 'table'").boolean(); return out; }
    if (rule == 14) {
        store(p);
        if (in["action"].str() == "GetValue") out["results"] = values(p.run("__store.GetValue('key')"));
        else if (in["action"].str() == "Query.step") { p.run("__store.Query('SELECT Value FROM SimpleValues WHERE 0')"); out["results"] = values(p.run("__iterator()")); out["statement_reset"] = p.lua.effects["store_statement_reset"]; }
        else { p.global("invalid", in["value"]); bool error = false; try { p.run("__store.SetValue('key',invalid)"); } catch (const std::exception &) { error = true; } out["lua_error"] = error; } return out;
    }
    if (rule == 15) { p.lua.providerState["save_metadata"]["readable"] = in["readable"]; out["results"] = values(p.run(in["kind"].str().find("cloud") == 0 ? "Modding.GetCloudSaveRequirements(0)" : "Modding.GetSavedGameRequirements('fixture')")); return out; }
    if (rule == 17) {
        J &tracker = p.lua.providerState["memory_tracker"]; tracker["exists"] = in["tracker_exists"]; tracker["available"] = in["available"]; tracker["enabled"] = in["enabled"];
        out["IsEnabled"] = p.run("MemTracker.IsEnabled()")[0]["value"]; return out;
    }
    if (rule == 18) {
        p.lua.providerState["ordinary_includes"] = in["ordinary_includes"]; p.lua.providerState["active_includes"] = in["active_includes"];
        p.lua.push(p.lua.state, in["old_dense"]); lua_pushvalue(p.lua.state, -1); lua_setglobal(p.lua.state, "IncludeFileList");
        lua_State *L = p.lua.contexts[p.context].thread; lua_xmove(p.lua.state, L, 1); lua_setglobal(L, "T");
        p.run("RefreshIncludeFileList()"); out["result_count"] = p.arities.a.back();
        lua_getglobal(p.lua.state, "IncludeFileList"); lua_xmove(p.lua.state, L, 1); lua_setglobal(L, "refreshed");
        out["table_identity"] = p.lua.evaluate(p.context, "return T==refreshed").boolean() ? in["existing_table"] : J();
        out["dense"] = values(p.run("T"))[0]; if (out["dense"].type == J::Object && out["dense"].o.empty()) out["dense"] = J::array(); return out;
    }
    if (rule == 19) {
        p.lua.providerState["http_provider"]["chunks"] = in["queued_chunks"]; p.lua.providerState["http_provider"]["finished"] = false;
        p.run("Network.HttpRequest('fixture://no-network')"); p.lua.evaluate(p.context, "request=__last; return nil");
        out["results"] = values(p.run("request.PopReceivedData()")); out["chunks_remaining"] = (int)p.lua.providerState["http_objects"][0]["chunks"].a.size(); return out;
    }
    if (rule == 20) { out["results"] = values(p.run(in["call"].str() + "()")); out["filesystem_access"] = p.lua.effects.has("filesystem_access"); return out; }
    throw std::runtime_error("NOT RUN: protocol runtime stimulus absent");
}
}
