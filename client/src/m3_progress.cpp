#include "m3.h"
#include "lua_host.h"
#include "render.h"
#include "../../host/core/civ5core64.h"
namespace c3 {
static double progressSeconds() {
    LARGE_INTEGER now, frequency; QueryPerformanceCounter(&now); QueryPerformanceFrequency(&frequency);
    return double(now.QuadPart)/frequency.QuadPart;
}
static int progressThread(lua_State *L) {
    lua_State **slot = (lua_State **)lua_touserdata(L, lua_upvalueindex(1));
    lua_State *previous = *slot; *slot = L;
    lua_pushvalue(L, lua_upvalueindex(2)); lua_pushvalue(L, 1);
    int status = lua_pcall(L, 1, 0, 0);
    *slot = previous; // Restore even after the native coroutine budget errors.
    return status ? lua_error(L) : 0;
}
static void bindProgressThread(lua_State *L, lua_State **slot) {
    lua_pushlightuserdata(L, slot); lua_insert(L, -2); lua_pushcclosure(L, progressThread, 2);
}
static int progressScopeProbe(lua_State *L) {
    lua_State **slot = (lua_State **)lua_touserdata(L, lua_upvalueindex(1));
    if (*slot != L) return luaL_error(L, "progress callback escaped its coroutine");
    return 0;
}
static void progressBudgetProbe(lua_State *L, lua_Debug *) { luaL_error(L, "progress test budget exhausted"); }
static const char *progressAdapter =
    "local decode,handlers,draw,record=...; return function(json) "
    "local players=decode(json); local failures={}; for _,p in ipairs(players) do "
    "for i,handler in ipairs(handlers) do local ok,err=pcall(handler,p); record(i,p,ok,err); "
    "if not ok then failures[#failures+1]=tostring(err) end end end; draw(); "
    "if #failures>0 then error(table.concat(failures,'\\n'),0) end end";
static int progressRecord(lua_State *L) {
    LuaHost &host = *(LuaHost *)lua_touserdata(L, lua_upvalueindex(1));
    int index = (int)luaL_checkinteger(L, 1)-1;
    if (index < 0 || index >= (int)host.effects["cl8_ai_handlers"].a.size())
        return luaL_error(L, "AI progress handler identity outside installed list");
    J row = J::object(); row["context"] = host.effects["cl8_ai_handlers"][index];
    row["player"] = (int)luaL_checkinteger(L, 2); row["completed"] = lua_toboolean(L, 3) != 0;
    if (!row["completed"].boolean()) row["error"] = std::string(lua_tostring(L, 4) ? lua_tostring(L, 4) : "non-string Lua error");
    host.effects["cl8_ai_handler_results"].add(row); return 0;
}
static int progressDecode(lua_State *L) {
    LuaHost &host = *(LuaHost *)lua_touserdata(L, lua_upvalueindex(1));
    try {
        require(GetCurrentThreadId() == host.providerState["core_owner_thread"].num(), "CL8 progress opening thread required");
        J value = parseJson(luaL_checkstring(L, 1));
        require(value["active_players"].type == J::Array, "CL8 progress active_players array required");
        host.effects["cl8_ai_progress"].add(value);
        host.push(L, value["active_players"]); return 1;
    } catch (const std::exception &e) { lua_pushstring(L, e.what()); }
    return lua_error(L);
}
static int progressDraw(lua_State *L) {
    LuaHost &host = *(LuaHost *)lua_touserdata(L, lua_upvalueindex(1));
    Renderer &renderer = *(Renderer *)lua_touserdata(L, lua_upvalueindex(2));
    try {
        require(host.callbackThread == L, "AI UI frame must retain the bounded callback coroutine");
        double now = progressSeconds(), delta = now-host.providerState["cl8_progress_clock"].num();
        host.providerState["cl8_progress_clock"] = now;
        size_t first = host.calls.a.size();
        if (delta > 0) host.ui.tick(host.ui.root, delta);
        host.ui.layout(host.ui.root);
        renderer.begin(); host.ui.draw(renderer, host.ui.root);
        int frame = (int)host.effects["cl8_ai_frames_rendered"].num()+1;
        host.effects["cl8_ai_frames_rendered"] = frame;
        // Early callbacks may precede an active nonhuman player. Keep enough
        // bounded captures to observe the original processing panel appearing.
        if (frame <= 16) {
            std::string name = "progress-"+J(frame).dump(), path = "client/out/m3-frame-"+name+".png";
            renderer.screenshot(path);
            J &capture = host.effects["cl8_ai_frames"][name]; capture["path"] = path;
            capture["sha256"] = hash(readFile(path)); capture["physical"] = numbers(renderer.width, renderer.height);
            capture["driver_delta_seconds"] = delta;
            capture["active_players"] = host.effects["cl8_ai_progress"].a.back()["active_players"];
        }
        renderer.present();
        std::string failure;
        for (size_t i = first; i < host.calls.a.size(); ++i)
            if (host.calls[i]["api"].str() == "Lua.callback" && !host.calls[i]["completed"].boolean()) {
                if (host.effects["cl8_ai_update_failures"].type == J::Null) host.effects["cl8_ai_update_failures"] = J::array();
                host.effects["cl8_ai_update_failures"].add(host.calls[i]);
                if (failure.empty()) failure = host.calls[i]["diagnostic"].str();
            }
        require(failure.empty(), failure);
        return 0;
    } catch (const std::exception &e) { lua_pushstring(L, e.what()); }
    return lua_error(L);
}
void m3InstallProgress(LuaHost &host, Renderer &renderer) {
    lua_State *L = host.state; int top = lua_gettop(L);
    // The original functions run on CL8's temporary coroutine. The scoped
    // wrapper keeps nested animation/update/event callbacks on the same budget.
    // Isolate ordinary listener errors as the client event dispatcher does, then
    // rethrow them for CL8.AIProgressError. The same coroutine budget still applies.
    require(luaL_loadstring(L, progressAdapter) == 0, "CL8 progress adapter compile");
    lua_pushlightuserdata(L, &host); lua_pushcclosure(L, progressDecode, 1);
    lua_newtable(L); int count = 0;
    const std::vector<Subscription> &list = host.subscribers["Events.AIProcessingStartedForPlayer"];
    host.effects["cl8_ai_handlers"] = J::array(); host.effects["cl8_ai_progress"] = J::array();
    host.effects["cl8_ai_handler_results"] = J::array();
    for (size_t i = 0; i < list.size(); ++i) {
        lua_rawgeti(L, LUA_REGISTRYINDEX, list[i].ref); lua_rawseti(L, -2, ++count);
        host.effects["cl8_ai_handlers"].add(list[i].node->instance);
    }
    require(count != 0, "original AI processing UI handler absent");
    lua_pushlightuserdata(L, &host); lua_pushlightuserdata(L, &renderer); lua_pushcclosure(L, progressDraw, 2);
    lua_pushlightuserdata(L, &host); lua_pushcclosure(L, progressRecord, 1);
    if (lua_pcall(L, 4, 1, 0)) throw std::runtime_error(lua_tostring(L, -1));
    bindProgressThread(L, &host.callbackThread);
    auto install = (decltype(&civ5core_lua_set_ai_progress))GetProcAddress(GetModuleHandleA("civ5core64.dll"), "civ5core_lua_set_ai_progress");
    auto error = (decltype(&civ5core_last_error))GetProcAddress(GetModuleHandleA("civ5core64.dll"), "civ5core_last_error");
    require(install && error, "CL8 AI progress exports required");
    if (!install(host.coreHandle, L, -1)) throw std::runtime_error(error());
    lua_settop(L, top); host.providerState["cl8_ai_progress_connected"] = true;
    host.providerState["cl8_progress_clock"] = progressSeconds();
}
void m3ProgressSelfTest() {
    lua_State *L = luaL_newstate(); require(L != NULL, "progress test Lua allocation");
    luaL_openlibs(L);
    lua_State *active = NULL;
    try {
        lua_pushlightuserdata(L, &active); lua_pushcclosure(L, progressScopeProbe, 1); lua_setglobal(L, "scopeProbe");
        require(luaL_loadstring(L, progressAdapter) == 0, "progress test compile");
        require(luaL_dostring(L,
            "draws=0; later=0; records=0; return function() return {9} end,"
            "{function() error('listener failure') end,function(p) later=p end},"
            "function() scopeProbe(); draws=draws+1 end,function(i,p,ok) records=records+1; assert(ok==(i==2)) end") == 0,
            "progress test setup");
        require(lua_pcall(L, 4, 1, 0) == 0, "progress test adapter construction");
        bindProgressThread(L, &active);
        lua_pushliteral(L, "progress");
        require(lua_pcall(L, 1, 0, 0) != 0 && std::string(lua_tostring(L,-1)).find("listener failure") != std::string::npos,
            "progress must preserve the original error for the native copied diagnostic");
        lua_pop(L, 1);
        require(active == NULL, "progress coroutine must be restored after callback failure");
        require(luaL_dostring(L, "assert(draws==1 and later==9 and records==2)") == 0,
            "failed progress listener must not skip later original handlers or rendering");
        require(luaL_dostring(L, "return function() scopeProbe(); while true do end end") == 0, "progress budget test setup");
        bindProgressThread(L, &active); lua_pushliteral(L, "budget");
        lua_sethook(L, progressBudgetProbe, LUA_MASKCOUNT, 1000);
        int status = lua_pcall(L, 1, 0, 0); lua_sethook(L, NULL, 0, 0);
        require(status != 0 && active == NULL && std::string(lua_tostring(L,-1)).find("test budget exhausted") != std::string::npos,
            "instruction-budget failure must escape promptly and restore the callback coroutine");
        lua_pop(L, 1);
    } catch (...) { lua_close(L); throw; }
    lua_close(L);
}
}
