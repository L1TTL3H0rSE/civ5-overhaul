#include "m3.h"
#include "lua_host.h"
#include "render.h"
#include "../../host/core/civ5core64.h"
namespace c3 {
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
        host.ui.layout(host.ui.root);
        renderer.begin(); host.ui.draw(renderer, host.ui.root); renderer.present();
        host.effects["cl8_ai_frames_rendered"] = host.effects["cl8_ai_frames_rendered"].num()+1;
        return 0;
    } catch (const std::exception &e) { lua_pushstring(L, e.what()); }
    return lua_error(L);
}
void m3InstallProgress(LuaHost &host, Renderer &renderer) {
    lua_State *L = host.state; int top = lua_gettop(L);
    // The original functions run on CL8's temporary coroutine, so its instruction
    // budget applies to their bodies. LuaHost::invoke would switch threads.
    const char *adapter = "local decode,handlers,draw=...; return function(json) "
        "local players=decode(json); for _,p in ipairs(players) do "
        "for _,handler in ipairs(handlers) do handler(p) end end; draw() end";
    require(luaL_loadstring(L, adapter) == 0, "CL8 progress adapter compile");
    lua_pushlightuserdata(L, &host); lua_pushcclosure(L, progressDecode, 1);
    lua_newtable(L); int count = 0;
    const std::vector<Subscription> &list = host.subscribers["Events.AIProcessingStartedForPlayer"];
    host.effects["cl8_ai_handlers"] = J::array(); host.effects["cl8_ai_progress"] = J::array();
    for (size_t i = 0; i < list.size(); ++i) {
        lua_rawgeti(L, LUA_REGISTRYINDEX, list[i].ref); lua_rawseti(L, -2, ++count);
        host.effects["cl8_ai_handlers"].add(list[i].node->instance);
    }
    require(count != 0, "original AI processing UI handler absent");
    lua_pushlightuserdata(L, &host); lua_pushlightuserdata(L, &renderer); lua_pushcclosure(L, progressDraw, 2);
    if (lua_pcall(L, 3, 1, 0)) throw std::runtime_error(lua_tostring(L, -1));
    auto install = (decltype(&civ5core_lua_set_ai_progress))GetProcAddress(GetModuleHandleA("civ5core64.dll"), "civ5core_lua_set_ai_progress");
    auto error = (decltype(&civ5core_last_error))GetProcAddress(GetModuleHandleA("civ5core64.dll"), "civ5core_last_error");
    require(install && error, "CL8 AI progress exports required");
    if (!install(host.coreHandle, L, -1)) throw std::runtime_error(error());
    lua_settop(L, top); host.providerState["cl8_ai_progress_connected"] = true;
}
}
