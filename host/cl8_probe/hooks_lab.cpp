// Explicitly gated test calls to the real ICvEngineScriptSystem1 adapter.
namespace {
int cl8Float32(lua_State* L) { volatile float value=(float)lua_tonumber(L,1); lua_pushnumber(L,value); return 1; }
int cl8IntegerValue(lua_State* L) { lua_pushinteger(L,lua_tointeger(L,1)); return 1; }
int cl8ProbeText(lua_State* L) {
    const char* key=luaL_checkstring(L,1); int count=lua_gettop(L)-1;
    if(count>32) return luaL_error(L,"too many text arguments");
    civ5core_text_argument args[32]; memset(args,0,sizeof args);
    for(int i=0;i<count;++i) {
        if(lua_type(L,i+2)==LUA_TNUMBER) { args[i].type=3; args[i].decimal=lua_tonumber(L,i+2); }
        else if(lua_type(L,i+2)==LUA_TSTRING) { args[i].type=4; args[i].text=lua_tostring(L,i+2); }
        else return luaL_error(L,"invalid text argument");
    }
    typedef const char* (*Localize)(const char*,const civ5core_text_argument*,uint32_t,int);
    Localize localize=(Localize)GetProcAddress(core->module,"Civ5CL7Localize");
    const char* value=localize?localize(key,args,count,1):NULL;
    if(!value) return luaL_error(L,"native text refused");
    lua_pushstring(L,value); return 1;
}
}
extern "C" CIV5CORE_API const char* civ5core_cl8_probe_hooks(civ5core_handle id,int operation) {
    coreError.clear();
    try {
        checkLoaded(id);
        requireCore(getenv("CIV5_CL8_HOOK_LAB") && !strcmp(getenv("CIV5_CL8_HOOK_LAB"),"1"),"CL8 hook lab is disabled");
        requireCore(core->attached && core->attachmentReady,"hook lab requires attached root");
        if(operation==0) {
            lua_pushcfunction(core->attached,cl8Float32); lua_setglobal(core->attached,"CL8Float32");
            lua_pushcfunction(core->attached,cl8IntegerValue); lua_setglobal(core->attached,"CL8Integer");
            lua_pushcfunction(core->attached,cl8ProbeText); lua_setglobal(core->attached,"CL8TextKey");
            coreJson="{\"status\":\"installed_probe_numeric_conversions\"}"; return coreJson.c_str();
        }
        requireCore(operation==1 && core->engine.hooks.root,"hook lab requires connected runtime and operation 1");
        Args args; args.Push(true); args.Push("typed",5); args.Push(17); args.Push(1.5f); args.PushNULL();
        ICvEngineScriptSystem1* script=core->engine.GetScriptSystem();
        bool b=true,handled=false; int integer=7; float decimal=10.0f;
        coreJson="[";
        const char* names[]={"Call","TestAll","TestAny","AccumulateINT","Accumulate"};
        for(int i=0;i<5;++i) {
            b=i!=2;
            if(i==0) handled=script->CallHook("CL8Fixture",&args,b);
            else if(i==1) handled=script->CallTestAll("CL8Fixture",&args,b);
            else if(i==2) handled=script->CallTestAny("CL8Fixture",&args,b);
            else if(i==3) handled=script->CallAccumulator("CL8Fixture",&args,integer);
            else handled=script->CallAccumulator("CL8Fixture",&args,decimal);
            coreJson+=std::string(i?",":"")+"{\"dispatch\":"+jstr(names[i])+",\"handled\":"+cl3events::boolean(handled)
                +",\"value\":"+(i<3?cl3events::boolean(b):i==3?num(integer):cl3events::number(decimal))+"}";
        }
        coreJson+="]"; return coreJson.c_str();
    } catch(const std::exception& error) { coreError=error.what(); return NULL; }
}
