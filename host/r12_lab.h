// Explicit test setup on a loaded copy; the normal owner load has no setup script.
static bool r12LoadedCopySetup(Engine& engine, std::string& error) {
    char cl9[80]; DWORD cl9Length=GetEnvironmentVariableA("CIV5_CL9_LAB_CASE",cl9,sizeof cl9);
    if(cl9Length) {
        if(cl9Length>=sizeof cl9) {error="CL9 lab case too long";return false;}
        typedef const char* (*Lab)(const char*);
        Lab lab=(Lab)GetProcAddress(GetModuleHandleA("CvGameCore_Expansion2.dll"),"Civ5CL9Lab");
        if(!lab) {error="CL9 lab export missing";return false;}
        r1_call("cl9.marked_loaded_copy_setup",jstr(cl9).c_str());
        const char* reason=lab(cl9);if(reason) {error=reason;return false;}
    }
    char cl7[80]; DWORD cl7Length=GetEnvironmentVariableA("CIV5_CL7_LAB_CASE",cl7,sizeof cl7);
    if(cl7Length) {
        if(cl7Length>=sizeof cl7) { error="CL7 lab case too long"; return false; }
        typedef const char* (*Lab)(const char*);
        Lab lab=(Lab)GetProcAddress(GetModuleHandleA("CvGameCore_Expansion2.dll"),"Civ5CL7Lab");
        if(!lab) { error="CL7 lab export missing"; return false; }
        r1_call("cl7.loaded_copy_setup",jstr(cl7).c_str());
        const char* reason=lab(cl7);
        if(reason) { error=reason; return false; }
    }
    char test[80]; DWORD testLength=GetEnvironmentVariableA("CIV5_CL5_LAB_CASE",test,sizeof test);
    if(testLength) {
        if(testLength>=sizeof test) { error="CL5 lab case too long"; return false; }
        typedef const char* (*Lab)(const char*);
        Lab lab=(Lab)GetProcAddress(GetModuleHandleA("CvGameCore_Expansion2.dll"),"Civ5CL5Lab");
        if(!lab) { error="CL5 lab export missing"; return false; }
        r1_call("cl5.loaded_copy_setup",jstr(test).c_str());
        const char* reason=lab(test);
        if(reason) { error=reason; return false; }
    }
    // The caller can unset this between loads; VC90 getenv keeps its own stale environment copy.
    char file[32768]; DWORD length=GetEnvironmentVariableA("CIV5_R12_LAB_SCRIPT",file,sizeof file);
    if(!length) return true;
    if(length>=sizeof file) { error="R12 setup path exceeds Windows path bound"; return false; }
    lua_State* L=engine.script.state(); int top=lua_gettop(L);
    r1_call("r12.loaded_copy_setup",jstr(file).c_str());
    bool ok=luaL_loadfile(L,file)==0 && lua_pcall(L,0,0,0)==0;
    if(!ok) error=std::string("R12 loaded-copy setup failed: ")+(lua_tostring(L,-1)?lua_tostring(L,-1):"unknown Lua error");
    lua_settop(L,top); return ok;
}
