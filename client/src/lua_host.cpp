#include "lua_host.h"
#include "m2_surface.h"
#include "m3.h"
#include "m4.h"
#include "play_pathfinder.h"
namespace c3 {
int cl6ProviderCall(LuaHost &host, lua_State *L, const std::string &name);
int m2Control(LuaHost &host, lua_State *L, Node *node, const std::string &method);
void traceCoreThread(lua_State *L);
void stopCoreTrace(LuaHost &host);
void c4lGameEventsNamespace(LuaHost &host, lua_State *L);
void c4pInstallNumberFormat(LuaHost &host);
void m2Trace(LuaHost &host, const std::string &stage, const J &value);
static void callsite(lua_State *L, J &record) {
    lua_Debug where;
    for (int level = 1; lua_getstack(L, level, &where); ++level)
        if (lua_getinfo(L, "Sl", &where) && where.currentline > 0) {
            record["source"] = where.source ? where.source : ""; record["line"] = where.currentline;
            return;
        }
}
void LuaHost::unresolvedZ(lua_State *L, Node *n, const std::string &api, const std::string &stage) {
    J row = J::object(); row["context"] = n ? n->instance : ""; row["api"] = api; row["stage"] = stage; callsite(L, row);
    J &entry = effects["unresolved_z"][row.dump()];
    if (entry.type == J::Null) { entry = row; entry["count"] = 0; entry["first_sequence"] = sequence; }
    entry["count"] = entry["count"].num() + 1;
}
Node *luaControl(lua_State *L, int i) {
    if (!lua_istable(L, i) || !lua_getmetatable(L, i)) return NULL;
    lua_getfield(L, -1, "__node");
    Node *node = (Node *)lua_touserdata(L, -1);
    lua_pop(L, 2);
    return node;
}
LuaHost::LuaHost(UI &u)
    : ui(u), state(luaL_newstate()), callbackThread(NULL), managerRef(LUA_NOREF), calls(J::array()), executed(J::array()),
      data(NULL), closeRequested(false), sequence(0) {
    coreHandle = 0; frameworkReady = false;
    require(state != NULL, "Lua allocation");
    luaL_openlibs(state);
    lua_newtable(state); lua_newtable(state); lua_pushliteral(state, "k");
    lua_setfield(state, -2, "__mode"); lua_setmetatable(state, -2);
    instanceTableRoots = luaL_ref(state, LUA_REGISTRYINDEX);
    ui.hooks = this;
    const J &profile = ui.vfs.profile;
    providerState = profile["provider_state"];
    pregame = profile["initial_pregame"];
    if (providerState.type == J::Null) providerState = J::object();
    effects = J::object();
    const char *empty[] = {"events", "state_changes", "activation_requests", "store_writes", "backend_calls", "downloads_started", "resolution_changes"};
    for (size_t i = 0; i < sizeof(empty) / sizeof(*empty); ++i) effects[empty[i]] = J::array();
    effects["create_attempts"] = 0;
    effects["pregame_loads"] = J::array();
    effects["unknown_global_reads"] = J::array();
    try { initializePlayMapPreferences(); }
    catch(...) { ui.hooks=NULL;lua_close(state);state=NULL;throw; }
    nativeRuntime();
}
LuaHost::~LuaHost() {
    ui.hooks = NULL;
    if (coreHandle && providerState["synchronous_gameevents_bridge"].boolean()) {
        typedef int (__cdecl *Disconnect)(unsigned long long);
        typedef const char *(__cdecl *Error)();
        HMODULE library = GetModuleHandleA("civ5core64.dll");
        Disconnect disconnect = (Disconnect)GetProcAddress(library, "civ5core_lua_disconnect_gameevents");
        Error error = (Error)GetProcAddress(library, "civ5core_last_error");
        J row = J::object(); row["explicit_disconnect"] = disconnect && disconnect(coreHandle) != 0;
        if (!row["explicit_disconnect"].boolean()) {
            row["error"] = error ? error() : "CL8 disconnect export missing";
            row["fallback"] = "CL8 attached Lua-close hook disconnects before native teardown; no further client dispatch";
        }
        try { writeText("client/out/m2-cl8-teardown.json", row.dump()+"\n"); }
        catch (const std::exception &e) { fprintf(stderr, "CL8 teardown receipt: %s\n", e.what()); }
    }
    if (ui.vfs.profile["m2"].boolean()) stopCoreTrace(*this);
    lua_close(state);
    for (size_t i = 0; i < queries.size(); ++i) delete queries[i].statement;
    delete data;
    for (size_t i = 0; i < stores.size(); ++i) delete stores[i];
}
void LuaHost::push(lua_State *L, const J &v) {
    switch (v.type) {
    case J::Null:
        lua_pushnil(L);
        break;
    case J::Bool:
        lua_pushboolean(L, v.n != 0);
        break;
    case J::Number:
        lua_pushnumber(L, v.n);
        break;
    case J::String:
        lua_pushlstring(L, v.s.data(), v.s.size());
        break;
    case J::Array:
        lua_newtable(L);
        for (size_t i = 0; i < v.a.size(); ++i) {
            push(L, v.a[i]);
            lua_rawseti(L, -2, (int)i + 1);
        }
        break;
    case J::Object:
        lua_newtable(L);
        for (std::map<std::string, J>::const_iterator i = v.o.begin(); i != v.o.end(); ++i) {
            push(L, i->second);
            lua_setfield(L, -2, i->first.c_str());
        }
        break;
    }
}
J LuaHost::get(lua_State *L, int i, int depth) {
    return value(L, i, depth, false);
}
J LuaHost::value(lua_State *L, int i, int depth, bool diagnostic) {
    if (i < 0) i = lua_gettop(L) + i + 1;
    int t = lua_type(L, i);
    if (t == LUA_TNIL || t == LUA_TNONE)
        return J();
    if (t == LUA_TBOOLEAN)
        return J(lua_toboolean(L, i) != 0);
    if (t == LUA_TNUMBER) {
        // Decision 130: the unresolved-Z sentinel is NaN in Lua; it is recorded, never turned into a number.
        double value = lua_tonumber(L, i);
        return value == value ? J(value) : J("UNRESOLVED-Z");
    }
    if (t == LUA_TSTRING) {
        size_t n;
        const char *s = lua_tolstring(L, i, &n);
        return J(std::string(s, n));
    }
    if (t == LUA_TUSERDATA) {
        if (!lua_getmetatable(L, i)) {
            J out = J::object(); out["opaque_userdata"] = true; return out;
        }
        lua_getfield(L, -1, "__info_table");
        if (lua_isstring(L, -1)) {
            J out = J::object(); out["gameinfo_table"] = lua_tostring(L, -1); lua_pop(L, 2); return out;
        }
        lua_pop(L, 1);
        lua_getfield(L, -1, "__store");
        bool store = lua_toboolean(L, -1) != 0;
        lua_pop(L, 2);
        if (store) {
            J out = J::object(); out["store"] = *(int *)lua_touserdata(L, i); return out;
        }
        J out = J::object();
        out["opaque_userdata"] = true;
        return out;
    }
    if (t == LUA_TTABLE && depth < 8) {
        Node *node = luaControl(L, i);
        if (node) { J out = J::object(); out["control"] = node->id; return out; }
        size_t length = lua_objlen(L, i);
        // Diagnostic limits must not interrupt delivery of the original Lua table.
        if (diagnostic && length > 16384) {
            J out = J::object(); out["lua_type"] = "table"; out["lua_objlen"] = (double)length;
            out["trace_omitted"] = "array exceeds 16384 entries"; return out;
        }
        J out = length ? J::array() : J::object();
        if (length) {
            require(length <= 16384, "Lua trace table too large");
            for (size_t k = 1; k <= length; ++k) {
                lua_rawgeti(L, i, (int)k); out.add(value(L, -1, depth + 1, diagnostic)); lua_pop(L, 1);
            }
        } else {
            lua_pushnil(L);
            while (lua_next(L, i)) {
                if (lua_type(L, -2) == LUA_TSTRING) out[lua_tostring(L, -2)] = value(L, -1, depth + 1, diagnostic);
                lua_pop(L, 1);
            }
        }
        return out;
    }
    J out = J::object();
    out["unsupported_lua_type"] = lua_typename(L, t);
    return out;
}
J LuaHost::typed(lua_State *L, int i) {
    J result = J::object();
    int t = lua_type(L, i);
    result["type"] = lua_typename(L, t);
    if (t != LUA_TFUNCTION && t != LUA_TUSERDATA) result["value"] = value(L, i, 0, true);
    if (t == LUA_TUSERDATA) {
        J value = get(L, i);
        if (value.has("store")) {
            result["methods"] = J::array(); result["methods"].add("GetValue"); result["methods"].add("SetValue");
        } else result["value"] = value;
    }
    return result;
}
void LuaHost::closure(lua_State *L, Node *node, const std::string &name, lua_CFunction fn) {
    lua_pushlightuserdata(L, this);
    lua_pushlightuserdata(L, node);
    lua_pushlstring(L, name.data(), name.size());
    lua_pushcclosure(L, fn, 3);
}
int LuaHost::readOnly(lua_State *L) {
    return luaL_error(L, "read-only UI library");
}
void LuaHost::proxy(lua_State *L, const char *lib) {
    lua_newtable(L);
    lua_newtable(L);
    lua_getglobal(state, lib);
    if (L != state)
        lua_xmove(state, L, 1);
    if (nativeEnabled() && std::string(lib) != "debug") {
        lua_newtable(L);
        const J &entries = nativeSurface()["entries"];
        for (auto i = entries.o.begin(); i != entries.o.end(); ++i) if (i->second["receiver_or_namespace"].str() == lib) {
            std::string key = i->second["name"].str(); lua_getfield(L, -2, key.c_str()); lua_setfield(L, -2, key.c_str());
        }
        const char *constants[] = {"pi", "huge"};
        if (std::string(lib) == "math") for (int i = 0; i < 2; ++i) { lua_getfield(L, -2, constants[i]); lua_setfield(L, -2, constants[i]); }
        lua_remove(L, -2);
    } else if (std::string(lib) == "os") {
        lua_newtable(L);
        const char *keys[] = {"clock", "date", "difftime", "time", "tmpname"};
        for (int i = 0; i < 5; ++i) {
            lua_getfield(L, -2, keys[i]);
            lua_setfield(L, -2, keys[i]);
        }
        lua_remove(L, -2);
    }
    lua_setfield(L, -2, "__index");
    lua_pushcfunction(L, readOnly);
    lua_setfield(L, -2, "__newindex");
    lua_pushboolean(L, 0);
    lua_setfield(L, -2, "__metatable");
    lua_setmetatable(L, -2);
}
void LuaHost::control(lua_State *L, Node *n) {
    if (!n) {
        lua_pushnil(L);
        return;
    }
    if (handles.count(n)) {
        lua_rawgeti(L, LUA_REGISTRYINDEX, handles[n]);
        return;
    }
    lua_newtable(L);
    lua_newtable(L);
    lua_pushlightuserdata(L, n);
    lua_setfield(L, -2, "__node");
    if (nativeEnabled()) {
        if (!services.count("ControlHandle.__eq")) { closure(L, NULL, "ControlHandle.__eq"); services["ControlHandle.__eq"] = luaL_ref(L, LUA_REGISTRYINDEX); }
        lua_rawgeti(L, LUA_REGISTRYINDEX, services["ControlHandle.__eq"]); lua_setfield(L, -2, "__eq");
    }
    closure(L, n, "control", controlIndex);
    lua_setfield(L, -2, "__index");
    if (nativeEnabled()) { lua_pushstring(L, nativeControlType(n).c_str()); lua_setfield(L, -2, "CTypeName"); }
    else { lua_pushboolean(L, 0); lua_setfield(L, -2, "__metatable"); }
    lua_setmetatable(L, -2);
    lua_pushvalue(L, -1);
    handles[n] = luaL_ref(L, LUA_REGISTRYINDEX);
}
void LuaHost::fillInstance(lua_State *L, int table, Node *n) {
    if (table < 0) table += lua_gettop(L) + 1;
    if (n->type == "ScrollPanel") {
        Node *chrome[] = {n->bar, n->up, n->down};
        for (int i = 0; i < 3; ++i) if (chrome[i]) fillInstance(L, table, chrome[i]);
    }
    if (!n->id.empty()) { control(L, n); lua_setfield(L, table, n->id.c_str()); }
    for (size_t i = 0; i < n->children.size(); ++i) fillInstance(L, table, n->children[i]);
}
int LuaHost::controlIndex(lua_State *L) {
    if (lua_type(L, 2) != LUA_TSTRING) { lua_pushnil(L); return 1; }
    LuaHost *h = (LuaHost *)lua_touserdata(L, lua_upvalueindex(1));
    Node *n = (Node *)lua_touserdata(L, lua_upvalueindex(2));
    const char *key = luaL_checkstring(L, 2);
    if (h->nativeEnabled() && strcmp(key, "CData") == 0) {
        if (n && n->alive) lua_pushlightuserdata(L, n); else lua_pushnil(L); return 1;
    }
    if (h->nativeEnabled() && nativeControlEntry(n, key).type == J::Null) { lua_pushnil(L); return 1; }
    h->closure(L, n, std::string("Control.") + key);
    return 1;
}
int LuaHost::providerIndex(lua_State *L) {
    LuaHost *h = (LuaHost *)lua_touserdata(L, lua_upvalueindex(1));
    Node *n = (Node *)lua_touserdata(L, lua_upvalueindex(2));
    for (std::map<Node *, LuaContext>::const_iterator i = h->contexts.begin(); i != h->contexts.end(); ++i)
        if (i->second.thread == L) { n = i->first; break; }
    std::string table = lua_tostring(L, lua_upvalueindex(3));
    const char *key = lua_tostring(L, 2);
    if (!key)
        return luaL_error(L, "absent provider indexed by non-string");
    std::string name = table + "." + key;
    bool known = name == "Locale.ConvertTextKey" || name == "Locale.Lookup" || name == "Locale.HasTextKey" ||
                 name == "TTManager.RegisterBasicControls" || name == "TTManager.GetTypeControlTable" ||
                 name == "UIManager.GetScreenSizeVal" || name == "UI.GetScreenSizeVal" ||
                 name == "UIManager.QueuePopup" || name == "UIManager.DequeuePopup" || menuProvider(name) || pregameProvider(name) || optionsProvider(name) || environmentProvider(name) || localeProvider(name) ||
                 ((h->ui.vfs.profile["m2"].boolean() || h->providerState.has("loaded_state")) && loadedProvider(name)) ||
                 playPathfinderProvider(*h,name) ||
                 (h->ui.vfs.profile.has("private_saves") && m4ProviderKnown(name)) ||
                 (h->providerState.has("sv") && svProvider(name));
    if (h->nativeEnabled()) known = nativeEntry(table == "TTManager" ? "ToolTipManager." + std::string(key) : name).type != J::Null || known;
    if (!known) {
        J record = J::object(); record["api"] = name; record["context"] = n ? n->instance : "";
        record["stage"] = "member lookup"; record["diagnostic"] = "UNKNOWN provider member: contract has no default";
        callsite(L, record);
        h->calls.add(record);
        m2Trace(*h, "member lookup", record);
        h->ui.issue(name,
                    table == "Game" || table == "Players" || table == "Map"
                        ? "ABSENT GAMECORE: M3 provider required"
                        : "UNKNOWN provider member: contract has no default",
                    n);
        return luaL_error(L, "UNKNOWN provider member %s", name.c_str());
    }
    if (name == "UI.GetHeadSelectedCity" || name == "UI.GetNumCurrentDeals" || name == "UI.LoadCurrentDeal") {
        J record = J::object(); record["api"] = name; record["context"] = n ? n->instance : "";
        record["stage"] = "member capture"; record["value_type"] = "function"; record["sequence"] = h->sequence++;
        callsite(L, record);
        h->calls.add(record);
        m2Trace(*h, "member capture", record);
    }
    h->closure(L, n, name);
    return 1;
}
int LuaHost::eventIndex(lua_State *L) {
    LuaHost *h = (LuaHost *)lua_touserdata(L, lua_upvalueindex(1));
    Node *n = (Node *)lua_touserdata(L, lua_upvalueindex(2));
    std::string prefix = lua_tostring(L, lua_upvalueindex(3));
    std::string name = prefix + "." + luaL_checkstring(L, 2);
    if (h->nativeEnabled() && prefix == "Events") {
        if (nativeEntry(name).type == J::Null) { lua_pushnil(L); return 1; }
        lua_newtable(L);
        const J &methods = nativeEntry(name)["operations"];
        for (size_t i = 0; i < methods.a.size(); ++i) if (methods[i].str() != "__call") {
            h->closure(L, n, name + "." + methods[i].str()); lua_setfield(L, -2, methods[i].str().c_str());
        }
        lua_newtable(L); h->closure(L, n, name + ".__call"); lua_setfield(L, -2, "__call"); lua_setmetatable(L, -2);
        lua_pushvalue(L, -1); lua_setfield(L, 1, lua_tostring(L, 2)); return 1;
    }
    lua_newtable(L);
    const char *methods[] = {"Add", "Remove", "Call", "Count", "RemoveAll", "CallImmediate"};
    for (int i = 0; i < 6; ++i) {
        bool c4 = name == "Events.SequenceGameInitComplete" || name == "Events.LoadScreenClose" || name == "Events.NotificationAdded";
        if (prefix == "LuaEvents" ? i == 5 : (i >= 2 && i <= 4 && !(c4 && i == 2))) continue;
        h->closure(L, n, name + "." + methods[i]);
        lua_setfield(L, -2, methods[i]);
    }
    lua_newtable(L);
    h->closure(L, n, name + ".__call");
    lua_setfield(L, -2, "__call");
    lua_setmetatable(L, -2);
    lua_pushvalue(L, -1);
    lua_setfield(L, 1, lua_tostring(L, 2));
    return 1;
}
void LuaHost::prepareCoreUI() {
    require(contexts.empty() && !services.count("UI"), "CL4 UI must precede context creation");
    lua_newtable(state);
    lua_newtable(state);
    closure(state, NULL, "UI", providerIndex);
    lua_setfield(state, -2, "__index");
    lua_setmetatable(state, -2);
    lua_pushvalue(state, -1);
    services["UI"] = luaL_ref(state, LUA_REGISTRYINDEX);
    lua_setglobal(state, "UI");
}
static int checkedLocaleKey(lua_State *L) {
    // C4o's first argument uses Lua checked-string coercion. CL8 itself
    // requires a string; numeric values after the key remain untouched.
    int count = lua_gettop(L);
    luaL_checkstring(L, 1);
    lua_pushvalue(L, lua_upvalueindex(1)); lua_insert(L, 1);
    lua_call(L, count, LUA_MULTRET);
    return lua_gettop(L);
}
void LuaHost::installCL8Providers() {
    require(coreHandle && contexts.empty() && !services.count("Locale"), "CL8 install must precede context capture");
    // Keep the established non-number Locale receivers beside the native formatter.
    lua_newtable(state); lua_newtable(state);
    closure(state, NULL, "Locale", providerIndex);
    lua_setfield(state, -2, "__index"); lua_setmetatable(state, -2);
    lua_pushvalue(state, -1); services["Locale"] = luaL_ref(state, LUA_REGISTRYINDEX);
    lua_setglobal(state, "Locale");
    typedef int (__cdecl *Install)(unsigned long long, lua_State *);
    typedef const char *(__cdecl *Error)();
    HMODULE library = GetModuleHandleA("civ5core64.dll");
    Error error = (Error)GetProcAddress(library, "civ5core_last_error");
    const char *names[] = {"civ5core_lua_install_pending", "civ5core_lua_install_locale", "civ5core_lua_install_city_select"};
    effects["cl8_install_order"] = J::array();
    for (int i = 0; i < 3; ++i) {
        Install install = (Install)GetProcAddress(library, names[i]);
        require(install && error, std::string("CL8 installer missing: ") + names[i]);
        if (!install(coreHandle, state)) throw std::runtime_error(error());
        effects["cl8_install_order"].add(names[i]);
    }
    lua_getglobal(state, "Locale"); lua_getfield(state, -1, "ConvertTextKey");
    lua_pushcclosure(state, checkedLocaleKey, 1); lua_setfield(state, -2, "ConvertTextKey"); lua_pop(state, 1);
    c4pInstallNumberFormat(*this);
    providerState["cl8_installed"] = true;
    c4lGameEventsNamespace(*this, state); lua_setglobal(state, "GameEvents");
    Install connect = (Install)GetProcAddress(library, "civ5core_lua_connect_gameevents");
    require(connect != NULL, "CL8 GameEvents connection missing");
    if (!connect(coreHandle, state)) throw std::runtime_error(error());
    providerState["synchronous_gameevents_bridge"] = true;
    effects["cl8_install_order"].add("civ5core_lua_connect_gameevents");
    require(!services.count("Modding"), "CL10 Modding install must precede context capture");
    lua_newtable(state); lua_newtable(state);
    closure(state, NULL, "Modding", providerIndex);
    lua_setfield(state, -2, "__index"); lua_setmetatable(state, -2);
    lua_pushvalue(state, -1); services["Modding"] = luaL_ref(state, LUA_REGISTRYINDEX);
    lua_setglobal(state, "Modding");
}
void LuaHost::environment(Node *n) {
    if (contexts.count(n))
        return;
    require(!callbackThread, "CL8 bounded AI progress cannot create another Lua context thread");
    LuaContext c;
    c.thread = lua_newthread(state);
    c.threadRef = luaL_ref(state, LUA_REGISTRYINDEX);
    lua_State *L = c.thread;
    traceCoreThread(L);
    lua_newtable(L);
    const char *base[] = {"assert",   "collectgarbage", "error", "getmetatable", "ipairs",   "loadstring",
                          "next",     "pairs",          "pcall", "print",        "select",   "setmetatable",
                          "tonumber", "tostring",       "type",  "unpack",       "_VERSION", "xpcall"};
    for (size_t i = 0; i < sizeof(base) / sizeof(*base); ++i) {
        lua_getglobal(state, base[i]);
        lua_xmove(state, L, 1);
        lua_setfield(L, -2, base[i]);
    }
    const char *libs[] = {"coroutine", "string", "table", "math", "os"};
    for (int i = 0; i < 5; ++i) {
        proxy(L, libs[i]);
        lua_setfield(L, -2, libs[i]);
    }
    control(L, n);
    lua_setfield(L, -2, "ContextPtr");
    lua_newtable(L);
    for (std::map<std::string, Node *>::iterator i = n->controls.begin(); i != n->controls.end(); ++i) {
        control(L, i->second);
        lua_setfield(L, -2, i->first.c_str());
    }
    lua_setfield(L, -2, "Controls");
    J all = menuConstants();
    if (nativeEnabled()) {
        // C4-SESSION-05 and public CvEnums.h slot values consumed by the loaded UI.
        all["SlotClaim"] = parseJson("{\"SLOTCLAIM_UNASSIGNED\":0,\"SLOTCLAIM_RESERVED\":1,\"SLOTCLAIM_ASSIGNED\":2}");
        all["SlotStatus"] = parseJson("{\"SS_OPEN\":0,\"SS_COMPUTER\":1,\"SS_CLOSED\":2,\"SS_TAKEN\":3,\"SS_OBSERVER\":4}");
    }
    for (std::map<std::string, J>::const_iterator i = all.o.begin(); i != all.o.end(); ++i) {
        push(L, i->second);
        lua_setfield(L, -2, i->first.c_str());
    }
    const char *providers[] = {"UIManager",     "UI",
                               "Locale",        "PreGame", "Path", "TTManager",
                               "Modding",       "ContentManager",
                               "Network",       "Matchmaking",
                               "Steam",         "OptionsManager",
                               "Game",          "Players",
                               "Map",           "GameInfo",
                               "GameInfoTypes", "DB",
                               "GameDefines"};
    for (size_t i = 0; i < sizeof(providers) / sizeof(*providers); ++i) {
        std::string service = providers[i];
        if (coreGlobals.count(service)) continue;
        if (providerState["cold_frontend"].boolean() && (service == "Game" || service == "Map" || service == "Players" || service == "Teams"))
            continue;
        if (services.count(service)) {
            lua_rawgeti(L, LUA_REGISTRYINDEX, services[service]);
            lua_setfield(L, -2, providers[i]);
            continue;
        }
        lua_newtable(L);
        if (std::string(providers[i]) == "Game" || std::string(providers[i]) == "Players" ||
            std::string(providers[i]) == "Map") {
            lua_pushboolean(L, 1);
            lua_setfield(L, -2, "__absent_gamecore");
        }
        lua_newtable(L);
        closure(L, n, service == "GameInfo" || service == "GameDefines" ? service + ".lookup" : service,
                service == "GameInfo" || service == "GameDefines" ? call : providerIndex);
        lua_setfield(L, -2, "__index");
        lua_setmetatable(L, -2);
        if (service == "Network" && coreHandle) {
            // C5r/CL20 row 30: the engine's own Network.SendUpdateCityCitizens (installed with the CL9 choices), not a client stand-in.
            lua_getglobal(state, "Network"); lua_xmove(state, L, 1);
            if (lua_istable(L, -1)) {
                lua_getfield(L, -1, "SendUpdateCityCitizens");
                if (lua_isfunction(L, -1)) lua_setfield(L, -3, "SendUpdateCityCitizens"); else lua_pop(L, 1);
            }
            lua_pop(L, 1);
        }
        if (service == "UI" && coreHandle) {
            // C5v (CONTRACT row 60, CL26+): the engine's own UI.SelectCity (installed with the CL9 choices; staged inside a
            // returned production choice), replacing the provider-less entry (C4-NATIVEUI-10). Older bundles lack it.
            lua_getglobal(state, "UI"); lua_xmove(state, L, 1);
            if (lua_istable(L, -1)) {
                lua_getfield(L, -1, "SelectCity");
                if (lua_iscfunction(L, -1)) lua_setfield(L, -3, "SelectCity"); else lua_pop(L, 1);
            }
            lua_pop(L, 1);
        }
        lua_pushvalue(L, -1);
        services[service] = luaL_ref(L, LUA_REGISTRYINDEX);
        if (service == "UIManager") managerRef = services[service];
        lua_setfield(L, -2, providers[i]);
    }
    // M2 shares the installed scripts' MapModData guards; M1 retains its C2 profile identity.
    if (ui.vfs.profile["m2"].boolean() && services.count("MapModData"))
        lua_rawgeti(L, LUA_REGISTRYINDEX, services["MapModData"]);
    else {
        lua_newtable(L);
        if (ui.vfs.profile["m2"].boolean()) { lua_pushvalue(L, -1); services["MapModData"] = luaL_ref(L, LUA_REGISTRYINDEX); }
    }
    lua_setfield(L, -2, "MapModData");
    const char *events[] = {"Events", "LuaEvents", "GameEvents"};
    for (int i = 0; i < 3; ++i) {
        if (i == 2 && nativeEnabled()) { c4lGameEventsNamespace(*this, L); lua_setfield(L, -2, events[i]); continue; }
        lua_newtable(L);
        lua_newtable(L);
        closure(L, n, events[i], eventIndex);
        lua_setfield(L, -2, "__index");
        lua_setmetatable(L, -2);
        if (i == 0 && nativeEnabled()) {
            const J &entries = nativeSurface()["entries"];
            for (auto e = entries.o.begin(); e != entries.o.end(); ++e) if (e->second["receiver_or_namespace"].str() == "Events") {
                lua_getfield(L, -1, e->second["name"].str().c_str()); lua_pop(L, 1);
            }
        }
        lua_setfield(L, -2, events[i]);
    }
    closure(L, n, "include");
    lua_setfield(L, -2, "include");
    closure(L, n, "RefreshIncludeFileList");
    lua_setfield(L, -2, "RefreshIncludeFileList");
    closure(L, n, "print");
    lua_setfield(L, -2, "print");
    closure(L, n, "InStrategicView");
    lua_setfield(L, -2, "InStrategicView");
    if (ui.vfs.profile["m2"].boolean() || providerState.has("loaded_state")) {
        const char *globals[] = {"GetGameViewRenderType", "IsGameCoreBusy", "GetStrategicViewOverlays", "GetStrategicViewIconSettings", "GetOverlayLegend", "GridToWorld"};
        for (size_t i = 0; i < sizeof(globals)/sizeof(*globals); ++i) { closure(L, n, globals[i]); lua_setfield(L, -2, globals[i]); }
    }
    svEnvironment(L, n);
    for (std::set<std::string>::const_iterator i = coreGlobals.begin(); i != coreGlobals.end(); ++i) {
        lua_getglobal(state, i->c_str()); lua_xmove(state, L, 1); lua_setfield(L, -2, i->c_str());
    }
    const char *audio[] = {"GetVolumeKnobIDFromName", "GetVolumeKnobValue"};
    for (int i = 0; i < 2; ++i) { closure(L, n, audio[i]); lua_setfield(L, -2, audio[i]); }
    nativeEnvironment(L, n);
    lua_pushvalue(L, -1);
    c.environment = luaL_ref(L, LUA_REGISTRYINDEX);
    lua_replace(L, LUA_GLOBALSINDEX);
    contexts[n] = c;
    if (frameworkReady) registerCoreContext(n);
}
bool LuaHost::execute(Node *n, const std::string &bytes, const std::string &name) {
    require(!callbackThread, "CL8 bounded AI progress cannot enter a chunk on another Lua thread");
    environment(n);
    J entry = J::object(); entry["context"] = n->instance; entry["source"] = name;
    entry["sequence"] = ui.vfs.profile["m2"].boolean() ? sequence++ : sequence;
    m2Trace(*this, "chunk enter", entry);
    lua_State *L = contexts[n].thread;
    int base = lua_gettop(L);
    int rc = luaL_loadbuffer(L, bytes.data(), bytes.size(), name.c_str());
    std::string stage = rc ? "Lua compile" : "Lua top-level execution";
    if (!rc)
        rc = lua_pcall(L, 0, 0, 0);
    require(coreFailure.empty(), coreFailure);
    if (rc) {
        std::string message = lua_tostring(L, -1) ? lua_tostring(L, -1) : "nonstring Lua error";
        lastFailure = J::object(); lastFailure["stage"] = stage; lastFailure["error"] = message;
        ui.issue("Lua.execute", name + ": " + message, n);
        lua_settop(L, base);
        entry["completed"] = false; entry["failure"] = lastFailure; m2Trace(*this, "chunk exit", entry);
        return false;
    }
    lua_settop(L, base);
    lastFailure = J();
    entry["completed"] = true; m2Trace(*this, "chunk exit", entry);
    return true;
}
J LuaHost::evaluate(Node *n, const std::string &source) {
    require(!callbackThread, "CL8 bounded AI progress cannot evaluate on another Lua thread");
    environment(n);
    lua_State *L = contexts[n].thread;
    int base = lua_gettop(L);
    int rc = luaL_loadbuffer(L, source.data(), source.size(), "C3 synthetic test fixture");
    if (!rc)
        rc = lua_pcall(L, 0, 1, 0);
    require(coreFailure.empty(), coreFailure);
    if (rc) {
        std::string error = lua_tostring(L, -1);
        lua_settop(L, base);
        throw std::runtime_error(error);
    }
    J result = get(L, -1);
    lua_settop(L, base);
    return result;
}
void LuaHost::initialize(Node *n) {
    environment(n);
    J init = J::object(); init["context"] = n->instance; init["source"] = n->luaSource;
    init["environment_ref"] = contexts[n].environment; init["sequence"] = nativeEnabled() ? sequence++ : sequence;
    m2Trace(*this, "initialization enter", init);
    if (!n->luaSource.empty()) {
        Bytes bytes = ui.vfs.read(n->luaSource);
        J r = J::object();
        r["context"] = n->instance;
        r["path"] = n->luaSource;
        r["sha256"] = hash(bytes);
        r["xml"] = n->source; r["xml_sha256"] = n->source.empty() ? J() : J(hash(ui.vfs.read(n->source))); r["generation"] = 0;
        r["support_context"] = n == ui.tooltipContext;
        r["environment_ref"] = contexts[n].environment;
        bool completed = execute(n, std::string(bytes.begin(), bytes.end()), "@" + n->luaSource);
        n->luaFailed = !completed;
        r["completed"] = completed;
        r["failure"] = completed ? J() : lastFailure;
        r["failure_stage"] = completed ? J() : lastFailure["stage"];
        executed.add(r);
    }
    init["completed"] = !n->luaFailed; init["sequence"] = nativeEnabled() ? sequence++ : sequence;
    m2Trace(*this, "initialization exit", init);
}
J LuaHost::invoke(Node *n, int ref, const J &args) {
    J trace = J::object(); trace["api"] = "Lua.callback"; trace["context"] = n->instance;
    trace["control"] = n->id; trace["control_source"] = n->source;
    trace["enter_sequence"] = sequence++;
    trace["args"] = args; trace["diagnostic"] = J(); trace["phase"] = "callback";
    for (std::map<std::string, int>::const_iterator i = n->handlers.begin(); i != n->handlers.end(); ++i)
        if (i->second == ref) trace["phase"] = i->first;
    size_t index = calls.a.size(); calls.add(trace);
    m2Trace(*this, "callback enter", trace);
    Node *owner = n->isContext() ? n : n->owner;
    if (!owner)
        owner = n;
    environment(owner);
    lua_State *L = callbackThread ? callbackThread : contexts[owner].thread;
    int base = lua_gettop(L);
    lua_rawgeti(L, LUA_REGISTRYINDEX, ref);
    lua_pushvalue(L, -1); lua_Debug source;
    if (lua_getinfo(L, ">S", &source)) {
        calls[index]["handler_source"] = source.source ? source.source : "";
        calls[index]["handler_line"] = source.linedefined;
    }
    for (size_t i = 0; i < args.a.size(); ++i) {
        if (args[i].has("control"))
            control(L, n);
        else
            push(L, args[i]);
    }
    std::string sourceName = basename(owner->source);
    bool leader = sourceName == "leaderheadroot.xml" || sourceName == "discussiondialog.xml" || sourceName == "diplotrade.xml";
    bool terminalKey = args.a.size() >= 2 && args[0].num() == WM_KEYDOWN &&
        (args[1].num() == VK_ESCAPE || (args[1].num() == VK_RETURN && sourceName != "diplotrade.xml"));
    bool interaction = (n->callbacks.count(0) && n->callbacks[0] == ref) ||
        (terminalKey && n->handlers.count("input") && n->handlers["input"] == ref);
    bool choice = coreHandle && interaction && providerState["m3_pending"].boolean() &&
        providerState["m3_decision_kind"].str() == "mandatory_choice" && !providerState["m3_choice_inflight"].boolean() &&
        !providerState["c5x_splash_close"].boolean() &&  // C5x: a splash close (DequeuePopup only) is not a choice answer
        !(providerState["c5z_play"].boolean() && m3PlainInChoice(sourceName, n->id));  // C5z: the same rule for the owner's clicks
    bool answer = coreHandle && leader && interaction && providerState["m3_pending"].boolean() &&
        !providerState["m3_response_inflight"].boolean() && !providerState["cl22_reply_window"].boolean() && !choice;
    bool play = providerState["c5z_play"].boolean() && answer && providerState["command_input"].type == J::Null;
    if (play) m3PlayAnswerInput(*this, n);  // C5z: the owner's click names its own answer (no driver row)
    int callbackResult = answer ? m3PendingCallback(*this, L, (int)args.a.size()) :
        choice ? m3ChoiceCallback(*this, L, (int)args.a.size()) : lua_pcall(L, (int)args.a.size(), LUA_MULTRET, 0);
    if (play) providerState.o.erase("command_input");
    require(coreFailure.empty(), coreFailure);
    if (callbackResult) {
        std::string error = lua_tostring(L, -1) ? lua_tostring(L, -1) : "unknown error";
        calls[index]["diagnostic"] = error; calls[index]["completed"] = false; calls[index]["exit_sequence"] = sequence++;
        ui.issue("Lua.callback", error, n);
        lua_settop(L, base);
        m2Trace(*this, "callback exit", calls[index]);
        return J();
    }
    int count = lua_gettop(L) - base;
    J result = count ? get(L, base + 1) : J(), results = J::array();
    for (int i = base + 1; i <= lua_gettop(L); ++i) results.add(typed(L, i));
    calls[index]["results"] = results; calls[index]["return_arity"] = count;
    calls[index]["result"] = count ? typed(L, base + 1) : J(); calls[index]["completed"] = true;
    calls[index]["exit_sequence"] = sequence++;
    lua_settop(L, base);
    m2Trace(*this, "callback exit", calls[index]);
    return result;
}
void LuaHost::releaseCallback(int ref) {
    luaL_unref(state, LUA_REGISTRYINDEX, ref);
}
void LuaHost::cleanup(Node *n) {
    if (nativeEnabled() && n->isContext()) {
        J row = J::object(); row["context"] = n->instance; row["sequence"] = sequence++;
        row["shutdown_handler_registered"] = n->handlers.count("shutdown") != 0;
        row["failed_source"] = n->luaFailed; m2Trace(*this, "context teardown", row);
    }
    for (std::map<std::string, int>::iterator i = n->handlers.begin(); i != n->handlers.end(); ++i)
        luaL_unref(state, LUA_REGISTRYINDEX, i->second);
    n->handlers.clear();
    for (std::map<int, int>::iterator i = n->callbacks.begin(); i != n->callbacks.end(); ++i)
        luaL_unref(state, LUA_REGISTRYINDEX, i->second);
    n->callbacks.clear();
    for (std::map<std::string, std::vector<Subscription>>::iterator e = subscribers.begin();
         e != subscribers.end(); ++e)
        for (size_t i = e->second.size(); i > 0; --i)
            if (e->second[i - 1].node == n) {
                luaL_unref(state, LUA_REGISTRYINDEX, e->second[i - 1].ref);
                e->second.erase(e->second.begin() + i - 1);
            }
    if (contexts.count(n)) {
        if (frameworkReady) {
            lua_getglobal(state, "Threads");
            lua_rawgeti(state, LUA_REGISTRYINDEX, contexts[n].threadRef);
            lua_pushnil(state); lua_rawset(state, -3); lua_pop(state, 1);
        }
        luaL_unref(state, LUA_REGISTRYINDEX, contexts[n].environment);
        luaL_unref(state, LUA_REGISTRYINDEX, contexts[n].threadRef);
        contexts.erase(n);
    }
}
J LuaHost::include(Node *n, const std::string &pattern, bool all) {
    J matches = J::array();
    if (includeFixtures.empty()) {
        for (size_t i = 0; i < ui.vfs.unresolvedIncludes.a.size(); ++i) {
            const J &conflict = ui.vfs.unresolvedIncludes[i];
            for (size_t c = 0; c < conflict["candidates"].a.size(); ++c) {
                lua_getglobal(state, "string");
                lua_getfield(state, -1, "find");
                lua_remove(state, -2);
                push(state, conflict["candidates"][c]);
                lua_pushlstring(state, pattern.data(), pattern.size());
                int rc = lua_pcall(state, 2, 1, 0);
                bool matched = rc == 0 && !lua_isnil(state, -1);
                lua_pop(state, 1);
                require(rc == 0, "invalid include Lua pattern");
                require(!matched, "UNKNOWN include source winner: " + conflict["key"].str());
            }
        }
    }
    for (size_t i = 0; i < ui.vfs.includeList.size(); ++i) {
        std::string path = ui.vfs.includeList[i];
        std::string matchPath = path;
        if (includeFixtures.empty() && ui.vfs.profile.has("c4j_vfs")) std::replace(matchPath.begin(), matchPath.end(), '/', '\\');
        lua_getglobal(state, "string");
        lua_getfield(state, -1, "find");
        lua_remove(state, -2);
        lua_pushlstring(state, matchPath.data(), matchPath.size());
        lua_pushlstring(state, pattern.data(), pattern.size());
        int rc = lua_pcall(state, 2, 1, 0);
        if (rc) {
            std::string message = lua_tostring(state, -1);
            lua_pop(state, 1);
            throw std::runtime_error(message);
        }
        bool match = !lua_isnil(state, -1);
        lua_pop(state, 1);
        if (!match)
            continue;
        matches.add(path);
        {
            Bytes bytes;
            std::string source = path;
            if (includeFixtures.count(path)) {
                const std::string &synthetic = includeFixtures[path];
                bytes.assign(synthetic.begin(), synthetic.end());
            } else {
                source = ui.vfs.includeSource(path);
                bytes = ui.vfs.read(source);
            }
            J row = J::object();
            row["context"] = n->instance;
            row["path"] = source;
            row["matched_path"] = path;
            row["sha256"] = hash(bytes);
            row["include"] = true;
            bool ok = execute(n, std::string(bytes.begin(), bytes.end()), "@" + source);
            row["completed"] = ok;
            row["failure"] = ok ? J() : lastFailure;
            row["failure_stage"] = ok ? J() : lastFailure["stage"];
            row["generation"] = 0;
            row["environment_ref"] = contexts[n].environment;
            executed.add(row);
            require(ok, "include execution failed " + path);
        }
        if (!all)
            break;
    }
    require(!includeFixtures.empty() || !ui.vfs.profile.has("c4j_vfs") || ui.vfs.profile["c4m_secondary_include_index"].type == J::Array || (!all && !matches.a.empty()),
            "MEASURE-C4J-INCLUDE-SECOND-PASS: additional application include index unavailable; ordinary prefix only");
    return matches;
}
void LuaHost::dispatchEvent(const std::string &name, const J &args) {
    J trace = J::object(); trace["event"] = name; trace["args"] = args;
    trace["stage"] = ui.vfs.profile["m2"].boolean() ? "client event delivery; native order NOT VERIFIED" : "explicit fixture dispatch";
    trace["sequence"] = sequence++;
    trace["call_sequence"] = (int)calls.a.size(); effects["events"].add(trace);
    m2Trace(*this, "event delivery", trace);
    std::vector<Subscription> &list = subscribers[name];
    size_t count = list.size();
    for (size_t i = 0; i < count && i < list.size(); ++i) {
        Subscription current = list[i];
        size_t index = calls.a.size();
        invoke(current.node, current.ref, args);
        calls[index]["event"] = name;
        m2Trace(*this, "native-event callback", calls[index]);
        if (!(nativeEnabled() && name.substr(0, 7) == "Events."))
            require(calls[index]["completed"].boolean(), "event callback failed: " + calls[index]["diagnostic"].str());
    }
}
void LuaHost::dispatchLuaEvent(lua_State *L, const std::string &name, int first, Node *local) {
    c6ObserveLuaEvent(*this,L,name,first);
    int arguments = lua_gettop(L) - first + 1;
    J trace = J::object(); trace["event"] = name; trace["stage"] = "synchronous LuaEvents";
    trace["sequence"] = sequence++; trace["args"] = J::array();
    for (int i = first; i <= lua_gettop(L); ++i) trace["args"].add(value(L, i, 0, true));
    effects["events"].add(trace);
    // C5i H07: registration order across contexts (a shared gather table is read by the last-registered listener);
    // grouping by Node* address ran NotificationPanel before the addins appended their entries.
    std::vector<Subscription> entries;
    const std::vector<Subscription> &all = subscribers[name];
    for (size_t i = 0; i < all.size(); ++i) if (!local || all[i].node == local) entries.push_back(all[i]);
    {
        for (size_t i = 0; i < entries.size(); ++i) {
            Node *node = entries[i].node; lua_State *target = callbackThread ? callbackThread : contexts[node].thread;
            int base = lua_gettop(target);
            J call = J::object(); call["api"] = "Lua.callback"; call["context"] = node->instance;
            call["phase"] = name; call["event"] = name; call["args"] = trace["args"];
            call["enter_sequence"] = sequence++; call["diagnostic"] = J(); size_t at = calls.a.size(); calls.add(call);
            lua_rawgeti(target, LUA_REGISTRYINDEX, entries[i].ref);
            for (int a = 0; a < arguments; ++a) {
                lua_pushvalue(L, first + a); if (target != L) lua_xmove(L, target, 1);
            }
            int rc = lua_pcall(target, arguments, 0, 0);
            calls[at]["completed"] = rc == 0; calls[at]["exit_sequence"] = sequence++;
            if (rc) {
                std::string error = lua_tostring(target, -1) ? lua_tostring(target, -1) : "nonstring LuaEvents callback error";
                calls[at]["diagnostic"] = error; ui.issue("Lua.callback", error, node);
                lua_settop(target, base); throw std::runtime_error(error);
            }
            lua_settop(target, base);
        }
    }
}
void LuaHost::pump() {
    std::vector<PendingEvent> batch;
    batch.swap(pending);
    for (size_t i = 0; i < batch.size(); ++i) {
        if (batch[i].request.type != J::Null) {
            try { consumeNativeEvent(batch[i]); }
            catch (const std::exception &e) {
                if (!nativeEnabled()) throw;
                Node *source = NULL;
                for (auto c = contexts.begin(); c != contexts.end(); ++c) if (c->first->instance == batch[i].request["context"].str()) { source = c->first; break; }
                ui.issue(batch[i].name, e.what(), source); continue;
            }
        }
        if (batch[i].name == "Events.AudioPlay2DSound" && batch[i].request.type != J::Null) {
            ui.issue(batch[i].name, "native-to-Lua AudioPlay2DSound delivery is rejected"); continue;
        }
        dispatchEvent(batch[i].name, batch[i].args);
    }
}
int LuaHost::call(lua_State *L) {
    LuaHost *h = (LuaHost *)lua_touserdata(L, lua_upvalueindex(1));
    Node *n = (Node *)lua_touserdata(L, lua_upvalueindex(2));
    const char *name = lua_tostring(L, lua_upvalueindex(3));
    if (strncmp(name, "Control.", 8) != 0)
        for (std::map<Node *, LuaContext>::const_iterator i = h->contexts.begin(); i != h->contexts.end(); ++i)
            if (i->second.thread == L) { n = i->first; break; }
    J record = J::object();
    record["api"] = name; record["context"] = n ? n->instance : "";
    if (h->coreHandle) callsite(L, record);
    record["enter_sequence"] = h->sequence++;
    record["args"] = J::array(); record["results"] = J::array(); record["diagnostic"] = J();
    for (int i = 1; i <= lua_gettop(L); ++i) {
        if (strcmp(name, "OptionsManager.SetTurnNotifySmtpPassword_Cached") == 0) {
            J arg = J::object(); arg["type"] = lua_typename(L, lua_type(L, i)); arg["redacted"] = true;
            if (lua_type(L, i) == LUA_TSTRING) arg["present"] = lua_objlen(L, i) != 0;
            record["args"].add(arg);
        } else record["args"].add(h->typed(L, i));
    }
    size_t traceIndex = h->calls.a.size();
    h->calls.add(record);
    m2Trace(*h, "provider enter", record);
    try {
        int results = h->dispatch(L, n, name);
        if (h->coreHandle && !h->providerState["m3_pending"].boolean() && !h->providerState["command_inflight"].boolean() &&
            (std::string(name) == "UIManager.QueuePopup" || std::string(name) == "UIManager.DequeuePopup"))
            h->syncCoreInput();
        J values = J::array();
        for (int i = lua_gettop(L) - results + 1; i <= lua_gettop(L); ++i) values.add(h->typed(L, i));
        h->calls[traceIndex]["results"] = values;
        h->calls[traceIndex]["return_arity"] = results;
        h->calls[traceIndex]["exit_sequence"] = h->sequence++;
        m2Trace(*h, "provider exit", h->calls[traceIndex]);
        // Full database rows are already written and flushed to the live trace.
        // Keeping a second object tree for every iterator step consumed >10 GiB
        // before the first C5d frame. Retain identities/counts in the summary.
        if (h->coreHandle && h->providerState["live_trace_enabled"].boolean() &&
            (strncmp(name, "DBIterator.", 11) == 0 || strncmp(name, "GameInfoTable.", 14) == 0)) {
            J &summary = h->calls[traceIndex];
            summary.o.erase("args"); summary.o.erase("results");
            summary["payload_trace"] = "m2-execution.jsonl: provider exit with this enter_sequence";
        }
        return results;
    } catch (const std::exception &e) {
        h->calls[traceIndex]["diagnostic"] = e.what();
        h->calls[traceIndex]["exit_sequence"] = h->sequence++;
        callsite(L, h->calls[traceIndex]);
        h->ui.issue(name, e.what(), n);
        m2Trace(*h, "provider exit", h->calls[traceIndex]);
        lua_pushstring(L, e.what());
    }
    return lua_error(L);
}
static Node *argumentControl(lua_State *L, int at) {
    Node *n = luaControl(L, at);
    require(n && n->alive, "destroyed control");
    return n;
}
static std::string localizedText(LuaHost &host, lua_State *L, Node *node, int at) {
    int top = lua_gettop(L);
    if (host.coreHandle && host.providerState["cl8_installed"].boolean()) {
        // Lookup and control setters share the installed native formatter. Keep
        // the original Lua values, including doubles, rather than reformatting.
        lua_rawgeti(L, LUA_REGISTRYINDEX, host.services["Locale"]);
        lua_getfield(L, -1, "ConvertTextKey"); lua_remove(L, -2);
        for (int i = at; i <= top; ++i) lua_pushvalue(L, i);
        int status = lua_pcall(L, top-at+1, 1, 0);
        std::string value = lua_tostring(L, -1) ? lua_tostring(L, -1) : "CL8 formatter returned no string";
        bool text = lua_type(L, -1) == LUA_TSTRING;
        lua_settop(L, top);
        require(status == 0 && text, value);
        return value;
    }
    J args = J::array();
    for (int i = at+1; i <= top; ++i) args.add(host.get(L, i));
    return host.ui.localize(luaL_checkstring(L, at), args, node);
}
int LuaHost::dispatch(lua_State *L, Node *n, const std::string &name) {
    int persistence = m4Provider(*this, L, n, name);
    if (persistence >= 0) return persistence;
    if (nativeEnabled() && name.substr(0, 8) == "Control.") {
        const J &entry = nativeControlEntry(n, name.substr(8));
        require(entry.type != J::Null, "control receiver does not expose " + name);
        const J &count = entry["arity"]["actual_stack_exact"];
        int lastArgument = 0;
        for (size_t i = 0; i < entry["arguments"].a.size(); ++i) lastArgument = std::max(lastArgument, (int)entry["arguments"][i]["stack_position"].num());
        // Contradictory text/tooltip counts retain their qualified area rules, recorded in c4h-open-questions.
        if (count.num() > 0 && lastArgument <= count.num() && (lua_gettop(L) != count.num() || luaControl(L, 1) != n)) {
            ui.issue(name, "native exact-stack/null receiver diagnostic; operation not invoked", n); return 0;
        }
    }
    int runtime = nativeRuntimeCall(L, n, name);
    if (runtime >= 0) return runtime;
    int signal = nativeEventCall(L, n, name);
    if (signal >= 0) return signal;
    int handle = nativeHandleCall(L, n, name);
    if (handle >= 0) return handle;
    int nativeUI = nativeUICall(L, n, name);
    if (nativeUI >= 0) return nativeUI;
    int settings = nativeSettingsCall(L, name);
    if (settings >= 0) return settings;
    int session = nativeSessionCall(L, name);
    if (session >= 0) return session;
    int cl6 = cl6ProviderCall(*this, L, name);
    if (cl6 >= 0) return cl6;
    int render = nativeRenderCall(L, n, name);
    if (render >= 0) return render;
    int yield = nativeYieldCall(L, n, name);
    if (yield >= 0) return yield;
    int application = nativeApplicationCall(L, n, name);
    if (application >= 0) return application;
    int strategic = svCall(L, n, name);
    if (strategic >= 0) return strategic;
    int hud = hudProviderCall(L, n, name);
    if (hud >= 0) return hud;
    int loaded = loadedCall(L, n, name);
    if (loaded >= 0) return loaded;
    int environmental = environmentCall(L, name);
    if (environmental >= 0) return environmental;
    int unicode = unicodeCall(L, name);
    if (unicode >= 0) return unicode;
    int localized = localeCall(L, name);
    if (localized >= 0) return localized;
    int audio = audioCall(L, name);
    if (audio >= 0) return audio;
    int tooltip = tooltipCall(L, n, name);
    if (tooltip >= 0) return tooltip;
    int dbResult = database(L, n, name);
    if (dbResult >= 0) return dbResult;
    int pregameResult = preGame(L, n, name);
    if (pregameResult >= 0) return pregameResult;
    int optionsResult = options(L, name);
    if (optionsResult >= 0) return optionsResult;
    int provided = menu(L, n, name);
    if (provided >= 0) return provided;
    if (name == "print") return 0; // Lua console messages are retained in calls, never mixed into vector JSON.
    if (name == "include") {
        J result = include(n, luaL_checkstring(L, 1), lua_toboolean(L, 2) != 0);
        push(L, result);
        return 1;
    }
    if (name == "RefreshIncludeFileList") {
        ui.vfs.refreshIncludes();
        return 0;
    }
    if (name.substr(0, 8) == "Control.") {
        require(n && n->alive, "control is destroyed");
        std::string method = name.substr(8);
        int extended = m2Control(*this, L, n, method);
        if (extended >= 0) return extended;
        int at = luaControl(L, 1) ? 2 : 1;
        if (method == "SetPercent" || method == "SetPercents") {
            int count = method == "SetPercent" ? 1 : 2;
            if (lua_gettop(L) != count + 1 || at != 2) {
                ui.issue(name, "invalid arity; setter not called", n); return 0;
            }
            require(count == 1 || n->type == "Meter" || n->type == "TextureBar", "SetPercents receiver type");
            ui.setPercent(n, lua_tonumber(L, 2));
            if (count == 2) ui.setPercent(n, lua_tonumber(L, 3), true);
            return 0;
        }
        if (method == "BuildInstance" || method == "BuildInstanceForControl" || method == "BuildInstanceForControlAtIndex" || method == "BuildEntry") {
            require(lua_istable(L, at + 1), "UNKNOWN malformed instance output table");
            Node *parent = NULL;
            if ((method == "BuildInstanceForControl" || method == "BuildInstanceForControlAtIndex") && !lua_isnil(L, at + 2)) parent = argumentControl(L, at + 2);
            int index = -1;
            if (method == "BuildInstanceForControlAtIndex") {
                double value = luaL_checknumber(L, at + 3);
                require(parent && value >= 0 && value == floor(value) && value <= parent->children.size(),
                        "UNKNOWN invalid indexed-instance arguments; no clamp applied"); index = (int)value;
            }
            Node *root = ui.buildInstance(n, luaL_checkstring(L, at), parent, index);
            fillInstance(L, at + 1, root);
            lua_rawgeti(L, LUA_REGISTRYINDEX, instanceTableRoots);
            lua_pushvalue(L, at + 1); control(L, root); lua_rawset(L, -3); lua_pop(L, 1);
            control(L, root); return 1;
        }
        if (method == "DestroyAllChildren") { ui.destroyChildren(n); return 0; }
        if (method == "DestroyChild") {
            Node *child = luaControl(L, at);
            if (!child && lua_istable(L, at)) {
                lua_rawgeti(L, LUA_REGISTRYINDEX, instanceTableRoots);
                lua_pushvalue(L, at); lua_rawget(L, -2); child = luaControl(L, -1); lua_pop(L, 2);
            }
            require(child && child->alive, "DestroyChild requires live instance/control");
            require(child->parent == n, "DestroyChild requires owned child");
            ui.destroy(child); n->children.erase(std::find(n->children.begin(), n->children.end(), child));
            ui.retired.push_back(child); return 0;
        }
        if (method == "ClearEntries") { require(n->entryStack != NULL, "not a PullDown"); ui.destroyChildren(n->entryStack); return 0; }
        if (method == "GetButton") { require(n->displayButton != NULL, "no embedded button"); control(L, n->displayButton); return 1; }
        if (method == "CalculateInternals") { require(n->type == "PullDown", "not a PullDown"); ui.calculatePullDown(n); return 0; }
        if (method == "CalculateInternalSize") { require(n->type == "ScrollPanel", "not a ScrollPanel"); ui.calculateScroll(n); return 0; }
        if (method == "SetCheck") { ui.setCheck(n, lua_toboolean(L, at) != 0); return 0; }
        if (method == "IsChecked") { lua_pushboolean(L, n->checked); return 1; }
        if (method == "SetValue") { ui.setValue(n, luaL_checknumber(L, at)); return 0; }
        if (method == "SetScrollValue") { ui.setScroll(n, luaL_checknumber(L, at)); return 0; }
        if (method == "GetValue" || method == "GetScrollValue") { lua_pushnumber(L, n->value); return 1; }
        if (method == "RegisterCheckHandler" || method == "RegisterSliderCallback" || method == "RegisterSelectionCallback" ||
            (method == "RegisterCallback" && n->type == "EditBox")) {
            require(lua_gettop(L) == at, "Lua argument error: expected one callback");
            require(lua_isfunction(L, at), "Lua argument error: callback must be function");
            if (n->handlers.count(method)) luaL_unref(L, LUA_REGISTRYINDEX, n->handlers[method]);
            lua_pushvalue(L, at); n->handlers[method] = luaL_ref(L, LUA_REGISTRYINDEX); return 0;
        }
        if (method == "GetID") {
            lua_pushstring(L, n->id.c_str());
            return 1;
        }
        if (method == "GetParent") {
            control(L, n->parent ? n->parent : n);
            return 1;
        }
        if (method == "LookUpControl") {
            control(L, ui.lookup(n, luaL_checkstring(L, at)));
            return 1;
        }
        if (method == "IsHidden" || method == "GetHide") {
            lua_pushboolean(L, n->hidden);
            return 1;
        }
        if (method == "IsHotLoad") {
            lua_pushboolean(L, 0);
            return 1;
        }
        if (method == "SetHide") {
            ui.setHide(n, lua_toboolean(L, at) != 0);
            return 0;
        }
        if (method == "SetDisabled") {
            n->disabled = lua_toboolean(L, at) != 0;
            return 0;
        }
        if (method == "IsDisabled") {
            lua_pushboolean(L, n->disabled);
            return 1;
        }
        if (method == "SetAlpha") {
            n->alpha = luaL_checknumber(L, at);
            return 0;
        }
        if (method == "GetAlpha") {
            lua_pushnumber(L, n->alpha);
            return 1;
        }
        if (method == "SetText" || method == "LocalizeAndSetText") {
            // C4-BUTTONVALUE-02 is specific to ordinary Button, not Label/TextButton.
            if (method == "SetText" && n->type == "Button") {
                require(lua_gettop(L) <= at, "Button:SetText requires one explicit argument");
                if (lua_gettop(L) == at) {
                    const char *value = lua_tostring(L, at); ui.setText(n, value ? value : "");
                }
                return 0;
            }
            // C4-HANDLES-17: SetText converts a nil string to empty (C5l: CityView.lua:2376 CityTaskButton, no task).
            const char *raw = method == "SetText" && lua_isnil(L, at) ? "" : luaL_checkstring(L, at);
            std::string s = raw;
            if (method == "LocalizeAndSetText") s = localizedText(*this, L, n, at);
            ui.setText(n, s);
            return 0;
        }
        if (method == "SetColorByName") {
            std::string palette = luaL_checkstring(L, at);
            require(n->type == "Label" && n->assigned && (nativeEnabled() || palette == "Green_Chat" || palette == "Magenta_Chat"),
                    "UNKNOWN named palette outside initialized C2f label contract");
            if (ui.palettes.count(palette)) {
                require(ui.palettes[palette].size() == 4, "named font palette requires four colors");
                for (int i = 0; i < 4; ++i) n->palette[i] = ui.palettes[palette][i];
            } else {
                // C4o's unchanged loose-XML registrations: miss copies the context default, never a scalar color.
                require(nativeEnabled() && n->owner, "named font palette missing");
                for (int i = 0; i < 4; ++i) n->palette[i] = n->owner->palette[i];
            }
            ui.calculate(n); return 0;
        }
        if (method == "GetText") {
            lua_pushlstring(L, n->text.data(), n->text.size());
            return 1;
        }
        if (method == "SetTexture") {
            n->texture = luaL_checkstring(L, at);
            if (n->type == "Grid" || n->type == "GridButton")
                n->grid.attr["Texture"] = n->texture;
            // C2-TEXTURE-02: a normalized window is relative to the bound texture; IconHookup
            // sets the offset before the atlas. An unresolved name keeps failing at draw time.
            else if (n->textureNormalized) {
                bool resolved = true;
                try { ui.vfs.texture(n->texture); } catch (const std::exception &) { resolved = false; }
                if (resolved) ui.normalizeTexture(n);
            }
            return 0;
        }
        if (method == "UnloadTexture") {
            n->texture.clear();
            if (n->type == "Grid" || n->type == "GridButton")
                n->grid.attr.erase("Texture");
            return 0;
        }
        if (method == "SetTextureOffsetVal") {
            n->textureOffset = Vec(luaL_checknumber(L, at), luaL_checknumber(L, at + 1));
            n->grid.attr["TextureOffset"] = J(n->textureOffset.x).dump() + "," + J(n->textureOffset.y).dump();
            return 0;
        }
        if (method == "SetOffsetVal" || method == "SetSizeVal") {
            Vec value(luaL_checknumber(L, at), luaL_checknumber(L, at + 1));
            if (method == "SetOffsetVal")
                n->offset = Vec(floor(value.x), floor(value.y));
            else
                n->size = value;
            if (method == "SetSizeVal" && n->type == "ScrollPanel") ui.calculateScroll(n);
            if (method == "SetSizeVal" && n->type == "Slider") ui.setValue(n, n->value);
            ui.layout(n);
            return 0;
        }
        if (method == "GetSizeVal" || method == "GetOffsetVal") {
            Vec v = method == "GetSizeVal" ? n->size : n->offset;
            lua_pushnumber(L, v.x);
            lua_pushnumber(L, v.y);
            return 2;
        }
        if (method == "GetSize" || method == "GetOffset") {
            Vec v = method == "GetSize" ? n->size : n->offset;
            lua_newtable(L);
            lua_pushnumber(L, v.x);
            lua_setfield(L, -2, "x");
            lua_pushnumber(L, v.y);
            lua_setfield(L, -2, "y");
            return 1;
        }
        if (method == "GetSizeX" || method == "GetSizeY") {
            lua_pushnumber(L, method == "GetSizeX" ? n->size.x : n->size.y);
            return 1;
        }
        if (method == "SetSizeX" || method == "SetSizeY") {
            if (method == "SetSizeX")
                n->size.x = luaL_checknumber(L, at);
            else
                n->size.y = luaL_checknumber(L, at);
            if (n->type == "ScrollPanel") ui.calculateScroll(n);
            if (n->type == "Slider") ui.setValue(n, n->value);
            ui.layout(n);
            return 0;
        }
        if (method == "SetOffsetX" || method == "SetOffsetY") {
            if (method == "SetOffsetX")
                n->offset.x = floor(luaL_checknumber(L, at));
            else
                n->offset.y = floor(luaL_checknumber(L, at));
            ui.layout(n);
            return 0;
        }
        if (method == "CalculateSize" || method == "ReprocessAnchoring") {
            if (method == "CalculateSize")
                ui.calculate(n);
            ui.layout(n);
            return 0;
        }
        if (method == "SetVoid1" || method == "SetVoid2") {
            if (method == "SetVoid1")
                n->void1 = (int)luaL_checkinteger(L, at);
            else
                n->void2 = (int)luaL_checkinteger(L, at);
            return 0;
        }
        if (method == "GetVoid1" || method == "GetVoid2") {
            lua_pushinteger(L, method == "GetVoid1" ? n->void1 : n->void2);
            return 1;
        }
        if (method == "RegisterCallback") {
            require(lua_gettop(L) == at + 1, "RegisterCallback requires slot and function");
            int slot = n->button() && lua_isnil(L, at) ? 0 : (int)luaL_checkinteger(L, at);
            require(slot >= 0 && slot <= 6, "UNKNOWN callback slot range");
            require(lua_isfunction(L, at + 1) != 0, "callback must be function");
            if (n->callbacks.count(slot))
                luaL_unref(L, LUA_REGISTRYINDEX, n->callbacks[slot]);
            lua_pushvalue(L, at + 1);
            n->callbacks[slot] = luaL_ref(L, LUA_REGISTRYINDEX);
            return 0;
        }
        if (method == "SetShowHideHandler" || method == "SetInputHandler" || method == "SetUpdate" || method == "SetPostInit" ||
            method == "SetShutdown" || method == "SetShutdownHandler" || method == "ClearUpdate") {
            if (method == "SetPostInit") require(lua_isfunction(L, at) != 0, "postinit handler must be function");
            std::string slot = method == "SetShowHideHandler"                     ? "show"
                               : method == "SetInputHandler"                      ? "input"
                               : method == "SetUpdate" || method == "ClearUpdate" ? "update"
                               : method == "SetPostInit"                         ? "postinit" : "shutdown";
            if (n->handlers.count(slot)) {
                luaL_unref(L, LUA_REGISTRYINDEX, n->handlers[slot]);
                n->handlers.erase(slot);
            }
            if (method != "ClearUpdate" && !lua_isnil(L, at)) {
                require(lua_isfunction(L, at) != 0, "handler must be function");
                lua_pushvalue(L, at);
                n->handlers[slot] = luaL_ref(L, LUA_REGISTRYINDEX);
            }
            return 0;
        }
        if (method == "SetFont") {
            n->font = luaL_checkstring(L, at);
            ui.calculate(n);
            ui.layout(n);
            return 0;
        }
        if (method == "SetFontStyle") {
            n->fontStyle = luaL_checkstring(L, at);
            return 0;
        }
        if (method == "LoadNewContext") {
            std::string request = luaL_checkstring(L, at);
            Xml declaration;
            declaration.tag = "LuaContext";
            declaration.attr["ID"] = request;
            declaration.attr["FileName"] = request;
            Node *child = ui.loadContext(n->instance + "/" + request, n, &declaration);
            ui.initialize(child);
            control(L, child);
            return 1;
        }
        if (nativeEnabled()) throw std::runtime_error("MEASURE-C4G-HANDLES / " + nativeControlEntry(n, method)["rule_id"].str() + ": concrete receiver operation unavailable: " + nativeControlType(n) + "." + method);
        throw std::runtime_error("UNKNOWN/unsupported control method " + method);
    }
    if (name == "Locale.ConvertTextKey" || name == "Locale.Lookup") {
        std::string result = localizedText(*this, L, n, 1);
        lua_pushlstring(L, result.data(), result.size());
        return 1;
    }
    if (name == "Locale.HasTextKey") {
        lua_pushboolean(L, ui.locale.has(luaL_checkstring(L, 1)));
        return 1;
    }
    if (name == "UIManager.GetScreenSizeVal" || name == "UI.GetScreenSizeVal") {
        lua_pushnumber(L, ui.screen.x);
        lua_pushnumber(L, ui.screen.y);
        return 2;
    }
    if (name == "UIManager.QueuePopup") {
        int at = lua_istable(L, 1) && !luaControl(L, 1) ? 2 : 1;
        // C2-POPUP-02: lua_tointeger, nil -> 0 (original nil keys GreatWorkPopup, Priority_GreatPersonReward queue at 0; QUIRKS)
        ui.queue(argumentControl(L, at), (unsigned)lua_tointeger(L, at + 1));
        return 0;
    }
    if (name == "UIManager.DequeuePopup") {
        int at = lua_istable(L, 1) && !luaControl(L, 1) ? 2 : 1;
        if (!lua_isnil(L, at))
            ui.dequeue(argumentControl(L, at));
        return 0;
    }
    if (name.substr(0, 7) == "Events." || name.substr(0, 10) == "LuaEvents." ||
        name.substr(0, 11) == "GameEvents.") {
        require(!nativeEnabled() || name.substr(0, 11) != "GameEvents.",
            "CL-C4G-GAMECORE-SURFACE: actual dynamic GameEvents hook/aggregation bridge unavailable; no client-local replacement");
        size_t split = name.find_last_of('.');
        std::string event = name.substr(0, split), method = name.substr(split + 1);
        bool luaEvent = name.substr(0, 10) == "LuaEvents.";
        std::vector<Subscription> &list = subscribers[event];
        if (method == "Add") {
            if (event == "Events.GameplaySetActivePlayer" && lua_gettop(L) == 1 && lua_isnil(L, 1)) {
                lua_pushnil(L); return 1;
            }
            require(lua_isfunction(L, 1) != 0, "event Add function");
            Subscription sub;
            sub.node = n;
            lua_pushvalue(L, 1);
            sub.ref = luaL_ref(L, LUA_REGISTRYINDEX);
            list.push_back(sub);
            if (luaEvent) { lua_pushvalue(L, 1); return 1; }
            return 0;
        }
        if (luaEvent && method == "Count") {
            int count = 0; for (size_t i = 0; i < list.size(); ++i) if (list[i].node == n) ++count;
            lua_pushinteger(L, count); return 1;
        }
        if (luaEvent && method == "RemoveAll") {
            for (size_t i = list.size(); i > 0; --i) if (list[i - 1].node == n) {
                luaL_unref(L, LUA_REGISTRYINDEX, list[i - 1].ref); list.erase(list.begin() + i - 1);
            }
            return 0;
        }
        if (method == "Remove") {
            for (size_t i = 0; i < list.size(); ++i) {
                lua_rawgeti(L, LUA_REGISTRYINDEX, list[i].ref);
                bool equal = lua_rawequal(L, 1, -1) != 0;
                lua_pop(L, 1);
                if (equal && list[i].node == n) {
                    luaL_unref(L, LUA_REGISTRYINDEX, list[i].ref);
                    list.erase(list.begin() + i);
                    break;
                }
            }
            return 0;
        }
        if (event == "Events.UserRequestClose") {
            closeRequested = true;
            return 0;
        }
        if (luaEvent) { dispatchLuaEvent(L, event, method == "__call" ? 2 : 1); return 0; }
        if (svEvent(L, n, event, method)) return 0;
        require(event != "Events.NotificationAdded", "Use UI.AddNotification to produce NotificationAdded");
        // CL17: the Lua-fired SerialEventExitCityScreen (CityView ExitCityScreen) reaches its listeners synchronously.
        if (event == "Events.SerialEventExitCityScreen") {
            J trace = J::object(); trace["event"] = event; trace["stage"] = "synchronous Lua producer (CL17)"; trace["sequence"] = sequence++;
            effects["events"].add(trace); dispatchEvent(event, J::array()); return 0;
        }
        bool emptyPayload = event == "Events.SequenceGameInitComplete" || event == "Events.LoadScreenClose";
        require(emptyPayload || event == "Events.SystemUpdateUI", "UNKNOWN event producer semantics " + event);
        J a = J::array();
        for (int i = method == "__call" ? 2 : 1; !emptyPayload && i <= lua_gettop(L); ++i)
            a.add(get(L, i));
        if (method == "CallImmediate")
            dispatchEvent(event, a);
        else {
            PendingEvent p;
            p.name = event;
            p.args = a;
            pending.push_back(p);
            J trace = J::object(); trace["event"] = event; trace["stage"] = "post"; trace["args"] = a;
            trace["sequence"] = sequence++; effects["events"].add(trace);
        }
        return 0;
    }
    if (name.substr(0, 5) == "Game." || name.substr(0, 8) == "Players." || name.substr(0, 4) == "Map.")
        throw std::runtime_error("ABSENT GAMECORE: M3 must supply " + name);
    if (nativeEnabled()) {
        const J &entry = nativeEntry(name);
        if (entry.type != J::Null) throw std::runtime_error(entry["provider_dependency"].str("MEASURE-C4G-BINDING") +
            ": provider unavailable for " + name + " (" + entry["rule_id"].str() + ")");
    }
    throw std::runtime_error("UNKNOWN external provider; no contract default for " + name);
}
} // namespace c3
