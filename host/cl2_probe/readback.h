static bool cl2Readback(lua_State* L, const std::string& out) {
    const char* script = getenv("CIV5_CL2_HUD_SCRIPT");
    if (!script || !*script) { fail("CIV5_CL2_HUD_SCRIPT is required by the reference probe"); return false; }
    int top = lua_gettop(L);
    if (luaL_loadfile(L, script) || lua_pcall(L, 0, 1, 0)) {
        std::string error = lua_tostring(L, -1); lua_settop(L, top); fail(error); return false;
    }
    if (!lua_istable(L, -1)) { lua_settop(L, top); fail("HUD script must return values"); return false; }
    std::string json = "{"; bool first = true;
    lua_pushnil(L);
    while (lua_next(L, -2)) {
        if (lua_type(L, -2) != LUA_TSTRING || (lua_type(L, -1) != LUA_TSTRING && lua_type(L, -1) != LUA_TNUMBER)) {
            lua_settop(L, top); fail("HUD values must be string/number fields"); return false;
        }
        if (!first) json += ','; first = false;
        json += jstr(lua_tostring(L, -2)) + ":";
        if (lua_type(L, -1) == LUA_TSTRING) json += jstr(lua_tostring(L, -1));
        else { char value[64]; sprintf(value, "%.17g", lua_tonumber(L, -1)); json += value; }
        lua_pop(L, 1);
    }
    lua_settop(L, top); json += "}\n";
    std::ofstream file((out + "\\cl2-values.json").c_str(), std::ios::binary);
    file << json; file.close();
    if (file.fail()) { fail("cannot write CL2 readback"); return false; }
    return true;
}
