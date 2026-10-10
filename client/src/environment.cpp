#include "lua_host.h"
namespace c3 {
bool LuaHost::environmentProvider(const std::string &name) {
    const char *methods[] = {"GetFileName", "GetFileNameWithoutExtension", "GetDirectoryName", "GetExtension",
        "UsesExtension", "NormalizePath", "GetAltDirectorySeparatorChar", "GetDirectorySeparatorChar",
        "GetExtensionSeparatorChar", "GetPathSeparatorChar", "GetVolumeSeparatorChar"};
    for (size_t i = 0; i < sizeof(methods) / sizeof(*methods); ++i)
        if (name == std::string("Path.") + methods[i]) return true;
    return name == "InStrategicView";
}
int LuaHost::environmentCall(lua_State *L, const std::string &name) {
    if (!environmentProvider(name)) return -1;
    if (name == "InStrategicView") {
        require(providerState["cold_frontend"].boolean() || providerState.has("game_view"),
                "UNKNOWN InStrategicView outside declared cold/no-view profile");
        require(providerState["game_view"].type == J::Null, "UNKNOWN active-game strategic view");
        lua_pushboolean(L, 0); return 1;
    }
    std::string method = name.substr(5);
    const char *getters[] = {"GetAltDirectorySeparatorChar", "GetDirectorySeparatorChar",
        "GetExtensionSeparatorChar", "GetPathSeparatorChar", "GetVolumeSeparatorChar"};
    const char *values[] = {"/", "\\", ".", ";", ":"};
    for (int i = 0; i < 5; ++i) if (method == getters[i]) { lua_pushstring(L, values[i]); return 1; }
    size_t length; const char *bytes = luaL_checklstring(L, 1, &length);
    std::string path(bytes, length), result;
    require(path.find('\0') == std::string::npos, "UNKNOWN embedded NUL in Path argument");
    size_t slash = path.find_last_of("/\\"), dot = path.find_last_of('.');
    if (method == "GetFileName" || method == "GetFileNameWithoutExtension") {
        result = path.substr(slash == std::string::npos ? 0 : slash + 1);
        if (method == "GetFileNameWithoutExtension") {
            size_t extension = result.find_last_of('.');
            if (extension != std::string::npos) result.resize(extension);
        }
    } else if (method == "GetDirectoryName") {
        if (path.empty() || slash == path.size() - 1) result = path;
        else if (slash != std::string::npos) result = path.substr(0, slash);
    } else if (method == "GetExtension" || method == "UsesExtension") {
        result = dot == std::string::npos ? "" : path.substr(dot);
        if (method == "UsesExtension") {
            std::string extension = luaL_checkstring(L, 2);
            for (size_t i = 0; i < result.size(); ++i) require((unsigned char)result[i] < 128, "UNKNOWN non-ASCII extension comparison");
            for (size_t i = 0; i < extension.size(); ++i) require((unsigned char)extension[i] < 128, "UNKNOWN non-ASCII extension comparison");
            lua_pushboolean(L, lower(result) == lower(extension)); return 1;
        }
    } else if (method == "NormalizePath") {
        if (path.empty()) return 0;
        result = path; std::replace(result.begin(), result.end(), '/', '\\');
    }
    lua_pushlstring(L, result.data(), result.size()); return 1;
}
}
