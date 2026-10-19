namespace {
void cl8ProgressLimit(lua_State* L,lua_Debug*) { luaL_error(L,"CL8 AI-progress callback exceeded 100000 Lua instructions"); }
int cl8ProgressCall(lua_State* L) {
    const char* json=(const char*)lua_touserdata(L,1);
    lua_rawgeti(L,LUA_REGISTRYINDEX,core->engine.progressRef);
    lua_pushstring(L,json); lua_call(L,1,0); return 0;
}
void cl8AiProgress(void*,const char* json) {
    CL9_SCOPE(Progress)
    if(!core->attached || core->engine.progressRef==LUA_NOREF) return;
    lua_State* root=core->attached; int top=lua_gettop(root);
    lua_State* thread=lua_newthread(root);
    lua_sethook(thread,cl8ProgressLimit,LUA_MASKCOUNT,100000);
    core->engine.progressExecuting=true;
    int error=lua_cpcall(thread,cl8ProgressCall,(void*)json);
    core->engine.progressExecuting=false;
    lua_sethook(thread,NULL,0,0);
    if(error) {
        cl3events::Event event("engine","CL8.AIProgressError");
        event.arg("error","string",jstr(lua_tostring(thread,-1)?lua_tostring(thread,-1):"non-string Lua error")); event.emit();
    }
    lua_settop(root,top);
}
}
extern "C" int civ5core_lua_set_ai_progress(civ5core_handle id,lua_State* L,int callback) {
    coreError.clear();
    try {
        checkClientLua(id,L);
        requireCore(core->attached==L && core->engine.pendingLuaEnabled,"AI progress requires the guarded attached root");
        requireCore(lua_isfunction(L,callback) || lua_isnil(L,callback),"AI progress callback must be a function or nil");
        lua_pushvalue(L,callback); int reference=lua_isnil(L,-1)?LUA_NOREF:luaL_ref(L,LUA_REGISTRYINDEX);
        if(reference==LUA_NOREF) lua_pop(L,1);
        if(core->engine.progressRef!=LUA_NOREF) luaL_unref(L,LUA_REGISTRYINDEX,core->engine.progressRef);
        core->engine.progressRef=reference; return 1;
    } catch(const std::exception& error) { coreError=error.what(); return 0; }
}
// CL20 (C5o Q4, C4-STATE-08): the native core-busy predicate for the attached client. The original's game core is busy while
// the AI turns run; this engine runs them between native frames and calls the client only through the AI-progress callback,
// so the predicate is 1 exactly inside that callback and 0 at every other client call (idle, returned choice/diplomacy,
// responses). NotificationPanel's UpdateCivListNow (EUI NotificationPanel.lua:1394) then returns before its reads in AI frames
// and runs at the first non-busy frame, as in the original. -1 on error.
namespace {
int cl20CoreBusy() { return core->engine.progressExecuting && !core->engine.hooks.executing ? 1 : 0; }
int cl20LuaCoreBusy(lua_State* L) {
    bool failed=false;int value=0;
    try {
        checkClientLua(bridgeHandle(L),L,true);checkLoaded(bridgeHandle(L),true,true);
        if(lua_gettop(L)!=0) return 0;   // CL21 (C6O-BUSY-01): nonzero arity returns zero Lua results, no error
        value=cl20CoreBusy();
    } catch(const std::exception& error) {coreError=error.what();failed=true;}
    if(failed) return luaL_error(L,"%s",coreError.c_str());
    lua_pushboolean(L,value);return 1;
}
}
extern "C" int civ5core_ui_core_busy(civ5core_handle id) {
    coreError.clear();
    try { checkLoaded(id,true,true); return cl20CoreBusy(); }
    catch(const std::exception& error) { coreError=error.what(); return -1; }
}
extern "C" int civ5core_lua_install_core_busy(civ5core_handle id,lua_State* L) {
    coreError.clear();
    try {
        checkClientLua(id,L);requireCore(core->attached==L,"install IsGameCoreBusy on the attached root");
        civ5core_handle* handle=(civ5core_handle*)lua_newuserdata(L,sizeof *handle);*handle=id;
        lua_pushcclosure(L,cl20LuaCoreBusy,1);lua_setglobal(L,"IsGameCoreBusy");return 1;
    } catch(const std::exception& error) { coreError=error.what(); return 0; }
}
