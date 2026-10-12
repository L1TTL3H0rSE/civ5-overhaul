extern "C" int civ5core_lua_connect_gameevents(civ5core_handle id,lua_State* L) {
    coreError.clear();
    try {
        checkClientLua(id,L);
        requireCore(core->attached==L,"connect GameEvents on the attached root");
        requireCore(core->engine.pendingLuaEnabled,"install CL8 native guards before connecting GameEvents");
        lua_getglobal(L,"GameEvents"); bool available=lua_istable(L,-1)!=0; lua_pop(L,1);
        requireCore(available,"client must supply its C4l GameEvents namespace before connecting");
        requireCore(!core->engine.hooks.root || core->engine.hooks.root==L,"another GameEvents runtime is connected");
        core->engine.hooks.root=L; return 1;
    } catch(const std::exception& error) { coreError=error.what(); return 0; }
}
extern "C" int civ5core_lua_disconnect_gameevents(civ5core_handle id) {
    coreError.clear();
    try { checkLoaded(id); core->engine.hooks.disconnect(); return 1; }
    catch(const std::exception& error) { coreError=error.what(); return 0; }
}

#include "../cl8_probe/hooks_lab.cpp"
