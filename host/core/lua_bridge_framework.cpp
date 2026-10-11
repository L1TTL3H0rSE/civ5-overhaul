namespace {
char cl4FrameworkKey;
int initClientFramework(lua_State* L) {
    lua_pushlightuserdata(L, &cl4FrameworkKey); lua_rawget(L, LUA_REGISTRYINDEX);
    if (!lua_isnil(L, -1)) {
        if (!lua_toboolean(L, -1)) return luaL_error(L, "previous framework bootstrap failed; recreate caller Lua");
        return 0;
    }
    lua_pop(L, 1);
    lua_getglobal(L, "Threads");
    if (!lua_istable(L, -1)) return luaL_error(L, "client root must provide Threads before bootstrap");
    if (lua_getmetatable(L, -1)) return luaL_error(L, "client Threads already has a framework metatable");
    lua_pop(L, 1);
    lua_getglobal(L, "IncludeFileList");
    if (!lua_istable(L, -1)) return luaL_error(L, "client root must provide IncludeFileList before bootstrap");
    bool found = false;
    const char* wanted = "VPUI_core.lua";
    for (size_t i = 1; i <= lua_objlen(L, -1); ++i) {
        lua_rawgeti(L, -1, (int)i);
        size_t length = 0; const char* file = lua_tolstring(L, -1, &length);
        if (file && length >= strlen(wanted) && !memcmp(file + length - strlen(wanted), wanted, strlen(wanted))) found = true;
        lua_pop(L, 1);
    }
    if (!found) return luaL_error(L, "IncludeFileList has no VPUI_core.lua; resolve the actual client imports first");
    lua_pop(L, 1);
    lua_getfield(L, LUA_REGISTRYINDEX, "_LOADED");
    if (!lua_istable(L, -1)) return luaL_error(L, "open the standard Lua libraries on the client root first");
    lua_getfield(L, -1, "_G");
    if (!lua_rawequal(L, -1, LUA_GLOBALSINDEX)) return luaL_error(L, "client registry _LOADED._G must be the attached root globals");
    lua_pop(L, 2);
    typedef void (*Initialize)();
    Initialize initialize = (Initialize)GetProcAddress(core->module, "Civ5CL4InitLuaFramework");
    if (!initialize) return luaL_error(L, "CL4 framework export missing; use the matching DLL bundle");
    lua_pushlightuserdata(L, &cl4FrameworkKey); lua_pushboolean(L, 0); lua_rawset(L, LUA_REGISTRYINDEX);
    initialize();
    if (!core->engine.framework.failure.empty()) return luaL_error(L, "%s", core->engine.framework.failure.c_str());
    lua_getglobal(L, "Threads");
    if (!lua_getmetatable(L, -1)) return luaL_error(L, "native framework did not register on client Threads");
    lua_getfield(L, -1, "__newindex");
    if (!lua_isfunction(L, -1)) return luaL_error(L, "native framework thread listener missing");
    lua_pushlightuserdata(L, &cl4FrameworkKey); lua_pushboolean(L, 1); lua_rawset(L, LUA_REGISTRYINDEX);
    return 0;
}
}

extern "C" int civ5core_lua_init_framework(civ5core_handle id, lua_State* L) {
    coreError.clear();
    bool entered = false;
    try {
        checkClientLua(id, L);
        requireCore(core->attached == L, "bootstrap must use the attached client root");
        CoreOperation operation;
        entered = true;
        core->engine.framework.root = L; core->engine.framework.failure.clear();
        core->engine.frameworkActive = true;
        int error = lua_cpcall(L, initClientFramework, NULL);
        core->engine.frameworkActive = false;
        core->engine.framework.release(); core->engine.framework.root = NULL;
        if (error) {
            coreError = lua_tostring(L, -1) ? lua_tostring(L, -1) : "client framework bootstrap failed";
            lua_pop(L, 1); return 0;
        }
        return 1;
    } catch (const std::exception& error) {
        if (entered) {
            core->engine.frameworkActive = false;
            core->engine.framework.release(); core->engine.framework.root = NULL;
        }
        coreError = error.what(); return 0;
    }
}
