#include "lua_host.h"
namespace c3 {
static J invokeService(LuaHost &host, lua_State *L, const char *service, const std::string &method, const J &args, int results) {
    int top = lua_gettop(L); lua_getglobal(L, service); lua_getfield(L, -1, method.c_str());
    for (size_t i = 0; i < args.a.size(); ++i) host.push(L, args[i]);
    if (lua_pcall(L, (int)args.a.size(), results, 0)) {
        std::string error = lua_tostring(L, -1); lua_settop(L, top); throw std::runtime_error(error);
    }
    J result = results ? host.get(L, -1) : J(); lua_settop(L, top); return result;
}
int LuaHost::nativeYieldCall(lua_State *L, Node *, const std::string &name) {
    if (!nativeEnabled() || name.substr(0, 3) != "UI.") return -1;
    std::string method = name.substr(3), option;
    bool grid = method == "ToggleGridVisibleMode" || method == "SetGridVisibleMode";
    bool resource = method == "ToggleResourceVisibleMode" || method == "SetResourceVisibleMode";
    bool yield = method == "ToggleYieldVisibleMode" || method == "SetYieldVisibleMode" || method == "RefreshYieldVisibleMode";
    if (!grid && !resource && !yield) return -1;
    option = grid ? "GridOn" : resource ? "ResourceOn" : "YieldOn";
    bool toggle = method.substr(0, 6) == "Toggle", refresh = method == "RefreshYieldVisibleMode";
    bool value = lua_toboolean(L, 1) != 0;
    if (toggle || refresh) {
        J current = invokeService(*this, L, "OptionsManager", "Get" + option, J::array(), 1);
        require(current.type == J::Bool, "yield visibility current option must be boolean"); value = toggle ? !current.boolean() : current.boolean();
    }
    if (toggle) {
        J args = J::array(); args.add(value); invokeService(*this, L, "OptionsManager", "Set" + option + "_Cached", args, 0);
        args[0] = false; invokeService(*this, L, "OptionsManager", "CommitGameOptions", args, 0);
    }
    std::string event = grid ? (value ? "SerialEventHexGridOn" : "SerialEventHexGridOff") : "RequestYieldDisplay";
    int top = lua_gettop(L); lua_getglobal(L, "Events"); lua_getfield(L, -1, event.c_str()); lua_getfield(L, -1, "Call");
    if (!grid) lua_pushinteger(L, resource ? (value ? 2 : 3) : (value ? 0 : 1));
    int result = lua_pcall(L, grid ? 0 : 1, 0, 0); std::string error = result ? lua_tostring(L, -1) : ""; lua_settop(L, top);
    require(result == 0, error); return 0;
}
}
