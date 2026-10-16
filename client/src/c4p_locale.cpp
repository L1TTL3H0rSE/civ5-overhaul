#include "lua_host.h"
#include "../../host/core/civ5core64.h"
#include <float.h>
namespace c3 {
void m2Trace(LuaHost &host, const std::string &stage, const J &value);
static int numberFormat(lua_State *L) {
    LuaHost &host = *(LuaHost *)lua_touserdata(L, lua_upvalueindex(2));
    double value = luaL_checknumber(L, 1);
    size_t length; const char *bytes = luaL_checklstring(L, 2, &length);
    std::string pattern(bytes, length);
    const char *audited[] = {"#,##0", "#,##0.00", "#,###,###,###", "#", "#'%'", "#,##0.###"};
    bool covered = false;
    for (int i = 0; i < 6; ++i) covered |= pattern == audited[i];
    // The general C ABI is idle-only; CL8 owns its separate pending permission.
    if (!covered || host.providerState["m3_pending"].boolean()) {
        int count = lua_gettop(L); lua_pushvalue(L, lua_upvalueindex(1)); lua_insert(L, 1);
        lua_call(L, count, LUA_MULTRET); return lua_gettop(L);
    }
    try {
        require(_finite(value), "C4o finite Locale.ToNumber value required");
        std::string key = "{1: number \"" + pattern + "\"}";
        typedef const char *(__cdecl *Format)(civ5core_handle, const char *, const civ5core_text_argument *, uint32_t, int);
        typedef const char *(__cdecl *Error)();
        HMODULE library = GetModuleHandleA("civ5core64.dll");
        Format format = (Format)GetProcAddress(library, "civ5core_localize");
        Error error = (Error)GetProcAddress(library, "civ5core_last_error");
        require(format && error && host.coreHandle, "C4o loaded native formatter required");
        civ5core_text_argument arg = {}; arg.type = 3; arg.decimal = value;
        const char *borrowed = format(host.coreHandle, key.c_str(), &arg, 1, 1);
        if (!borrowed) throw std::runtime_error(error());
        std::string result(borrowed);
        J row = J::object(); row["value"] = value; row["pattern"] = pattern; row["key"] = key;
        row["argument_type"] = 3; row["count"] = 1; row["form"] = 1; row["result"] = result;
        lua_Debug caller;
        for (int level = 1; lua_getstack(L, level, &caller); ++level)
            if (lua_getinfo(L, "Sl", &caller) && caller.currentline > 0) {
                row["source"] = caller.source ? caller.source : ""; row["line"] = caller.currentline; break;
            }
        m2Trace(host, "C4p Locale.ToNumber", row);
        lua_pushlstring(L, result.data(), result.size()); return 1;
    } catch (const std::exception &e) { return luaL_error(L, "%s", e.what()); }
}
void c4pInstallNumberFormat(LuaHost &host) {
    lua_State *L = host.state;
    lua_getglobal(L, "Locale"); lua_getfield(L, -1, "ToNumber");
    lua_pushlightuserdata(L, &host); lua_pushcclosure(L, numberFormat, 2);
    lua_setfield(L, -2, "ToNumber"); lua_pop(L, 1);
}
}
