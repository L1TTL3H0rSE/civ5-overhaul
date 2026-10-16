#include "m2.h"
#include "sv_gate.h"
namespace c3 {
// CL8 guards share a C entry point; the retained closure, not that code pointer,
// identifies the native method and its captured guard.
static std::map<const void *, J> coreFunctions;
static FILE *coreLog = NULL;
static FILE *luaLog = NULL;
void m2Trace(LuaHost &host, const std::string &stage, const J &value) {
    if (!luaLog || !host.ui.vfs.profile["m2"].boolean()) return;
    J row = J::object(); row["stage"] = stage; row["value"] = value;
    std::string line = row.dump() + "\n";
    if (line.size() >= 1 << 20) svDiskGate("M2 execution journal row");
    require(fwrite(line.data(), 1, line.size(), luaLog) == line.size() && fflush(luaLog) == 0, "M2 live Lua trace write");
}
static void registeredFunctions(lua_State *L, int table, const std::string &path, std::set<const void *> &seen, int depth) {
    if (depth > 4 || !lua_istable(L, table) || !seen.insert(lua_topointer(L, table)).second) return;
    if (table < 0) table += lua_gettop(L) + 1;
    lua_pushnil(L);
    while (lua_next(L, table)) {
        std::string key = lua_type(L, -2) == LUA_TSTRING ? lua_tostring(L, -2) : J(lua_tonumber(L, -2)).dump();
        std::string name = path + "." + key;
        if (lua_iscfunction(L, -1)) {
            J &names = coreFunctions[lua_topointer(L, -1)];
            if (names.type == J::Null) names = J::array();
            names.add(name);
        } else if (lua_istable(L, -1)) registeredFunctions(L, -1, name, seen, depth+1);
        lua_pop(L, 1);
    }
}
static void coreHook(lua_State *L, lua_Debug *where) {
    int top = lua_gettop(L);
    lua_getfield(L, LUA_REGISTRYINDEX, "C4b.core_trace_owner");
    LuaHost *host = (LuaHost *)lua_touserdata(L, -1); lua_pop(L, 1);
    if (!host || !coreLog || !lua_getinfo(L, "nf", where)) return;
    const void *function = lua_iscfunction(L, -1) ? lua_topointer(L, -1) : NULL; lua_pop(L, 1);
    if (!function || !coreFunctions.count(function)) return;
    try {
        J row = J::object(); row["sequence"] = host->sequence++;
        row["stage"] = where->event == LUA_HOOKCALL ? "core enter" : "core return";
        row["registered_aliases"] = coreFunctions[function]; row["called_name"] = where->name ? where->name : "";
        for (auto i = host->contexts.begin(); i != host->contexts.end(); ++i)
            if (i->second.thread == L) row["context"] = i->first->instance;
        lua_Debug caller;
        for (int level = 1; lua_getstack(L, level, &caller); ++level)
            if (lua_getinfo(L, "Sl", &caller) && caller.currentline > 0) {
                row["source"] = caller.source ? caller.source : ""; row["line"] = caller.currentline; break;
            }
        {
            const char *key = where->event == LUA_HOOKCALL ? "arguments" : "stack_at_return";
            row[key] = J::array();
            for (int i = 1; i <= top; ++i) {
                J arg = J::object(); int type = lua_type(L, i); arg["type"] = lua_typename(L, type);
                if (type == LUA_TNUMBER || type == LUA_TSTRING || type == LUA_TBOOLEAN || type == LUA_TNIL) arg["value"] = host->get(L, i);
                row[key].add(arg);
            }
        }
        std::string line = row.dump() + "\n";
        require(fwrite(line.data(), 1, line.size(), coreLog) == line.size() && fflush(coreLog) == 0, "core trace write");
        const std::string bundle = host->ui.vfs.profile["core"]["bundle_files"]["civ5core64.dll"]["sha256"].str();
        bool cl6 = bundle == "399c2bb6bdf26107debff9e5003a6b0b567a69de68754d3562685a539684b3c3";
        bool cl8 = bundle == "742be288a0c64c37b491762d4e9192661600d9a7a8f05103824d80d054baf6a9";
        if (where->event == LUA_HOOKCALL && (cl6 || cl8)) {
            const J &aliases = coreFunctions[function];
            for (size_t i = 0; i < aliases.a.size(); ++i) {
                if (cl8 && aliases[i].str() == "UI.DoSelectCityAtPlot")
                    svDiskGate("CL8 original city-selection command audit snapshots");
                if (cl8 && aliases[i].str() == "Locale.ConvertTextKey" && top == 2 &&
                    lua_type(L, 1) == LUA_TSTRING && std::string(lua_tostring(L, 1)) == "TXT_KEY_AT_WAR_WITH")
                    throw std::runtime_error("C5D-LOCALE-ARG: CL8 exits 78 for original TXT_KEY_AT_WAR_WITH with one argument; frozen template requires 2_Num; no replacement text");
                require(top != 0 || aliases[i].str() != "Game.GetTutorialLevel",
                    "CL-C4O-TUTORIAL: loaded tutorial service remains an engine dependency; C4m exit 78 retained, CL8 does not qualify this service");
                if (cl6 && lua_type(L, 2) == LUA_TNUMBER && lua_tointeger(L, 2) == 6) require(aliases[i].str() != "LuaTypes.City.GetYieldRateTooltip",
                    "CL6-LOCALIZATION-FLOAT: City.GetYieldRateTooltip(6) terminates this CL6 bundle at PushArgument(float); C4i c4i-vfs exit 78 retained");
            }
        }
    } catch (const std::exception &e) { lua_settop(L, top); luaL_error(L, "%s", e.what()); }
    lua_settop(L, top);
}
void traceCoreThread(lua_State *L) { if (coreLog) lua_sethook(L, coreHook, LUA_MASKCALL | LUA_MASKRET, 0); }
void startCoreTrace(LuaHost &host) {
    require(coreLog == NULL, "one core trace per process");
    coreLog = fopen("client/out/m2-core-calls.jsonl", "wb"); require(coreLog != NULL, "open core trace");
    luaLog = fopen("client/out/m2-execution.jsonl", "wb"); require(luaLog != NULL, "open Lua trace");
    std::set<const void *> seen;
    for (auto i = host.coreGlobals.begin(); i != host.coreGlobals.end(); ++i) {
        lua_getglobal(host.state, i->c_str()); registeredFunctions(host.state, -1, *i, seen, 0); lua_pop(host.state, 1);
    }
    const char *installed[] = {"UI", "PreGame", "Locale"};
    for (int i = 0; i < 3; ++i) {
        lua_getglobal(host.state, installed[i]); registeredFunctions(host.state, -1, installed[i], seen, 0); lua_pop(host.state, 1);
    }
    lua_pushlightuserdata(host.state, &host); lua_setfield(host.state, LUA_REGISTRYINDEX, "C4b.core_trace_owner");
    host.providerState["live_trace_enabled"] = true;
    traceCoreThread(host.state);
}
void stopCoreTrace(LuaHost &host) {
    host.providerState["live_trace_enabled"] = false;
    for (auto i = host.contexts.begin(); i != host.contexts.end(); ++i) lua_sethook(i->second.thread, NULL, 0, 0);
    lua_sethook(host.state, NULL, 0, 0);
    if (coreLog) { fclose(coreLog); coreLog = NULL; }
    if (luaLog) { fclose(luaLog); luaLog = NULL; }
    coreFunctions.clear();
}
}
