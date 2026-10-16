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
