#pragma once

// Opt-in ICvEngineScriptSystem1 transport into the client's retained root.
// The client owns the C4l named-event factory and its callback aggregation.
struct Cl8ScriptSystem : ScriptSystem {
    lua_State* root;
    unsigned executing;
    std::map<lua_State*,int> threads;
    Cl8ScriptSystem() : root(NULL), executing(0) {}
    struct Dispatch {
        const char* name;
        const char* how;
        Args* args;
        bool handled, boolean;
        lua_Integer integer;
        lua_Number number;
        Dispatch(const char* n,const char* h,ICvEngineScriptSystemArgs1* a)
            : name(n), how(h), args((Args*)a), handled(false), boolean(false), integer(0), number(0) {}
    };
    static int dispatch(lua_State* L) {
        Dispatch* call=(Dispatch*)lua_touserdata(L,1);
        lua_pushcfunction(L,cl3events::recordLua);
        lua_pushstring(L,"GameEvents"); lua_pushstring(L,call->name); lua_pushstring(L,call->how);
        if(call->args) call->args->pushAll(L);
        lua_call(L,3+(call->args?(int)call->args->v.size():0),0);
        lua_getglobal(L,"GameEvents"); lua_getfield(L,-1,call->name); lua_getfield(L,-1,call->how);
        if(call->args) call->args->pushAll(L);
        lua_call(L,call->args?(int)call->args->v.size():0,1);
        call->handled=!lua_isnil(L,-1);
        call->boolean=lua_toboolean(L,-1)!=0;
        call->integer=lua_tointeger(L,-1); call->number=lua_tonumber(L,-1);
        return 0;
    }
    bool invoke(Dispatch& call) {
        CL9_SCOPE(AttachedLua)
        if(!root) return false;
        const int top=lua_gettop(root);
        lua_State* thread=lua_newthread(root);
        ++executing;
        int error=lua_cpcall(thread,dispatch,&call);
        --executing;
        if(error) {
            cl3events::Event event("engine","CL8.GameEventsError");
            event.arg("name","string",jstr(call.name)); event.arg("dispatch","string",jstr(call.how));
            event.arg("error","string",jstr(lua_tostring(thread,-1)?lua_tostring(thread,-1):"non-string Lua error")); event.emit();
        }
        lua_settop(root,top);
        return !error && call.handled;
    }
    bool CallHook(const char* name,ICvEngineScriptSystemArgs1* args,bool& value) override {
        R1_ICV("script.CallHook")
        value=false; Dispatch call(name,"Call",args); bool handled=invoke(call);
        if(handled) value=call.boolean; return handled;
    }
    bool CallTestAll(const char* name,ICvEngineScriptSystemArgs1* args,bool& value) override {
        R1_ICV("script.CallTestAll")
        Dispatch call(name,"TestAll",args); bool handled=invoke(call);
        if(handled) value=call.boolean; return handled;
    }
    bool CallTestAny(const char* name,ICvEngineScriptSystemArgs1* args,bool& value) override {
        R1_ICV("script.CallTestAny")
        Dispatch call(name,"TestAny",args); bool handled=invoke(call);
        if(handled) value=call.boolean; return handled;
    }
    bool CallAccumulator(const char* name,ICvEngineScriptSystemArgs1* args,int& value) override {
        R1_ICV("script.CallAccumulator")
        Dispatch call(name,"AccumulateINT",args); bool handled=invoke(call);
        if(handled) value+=(int)call.integer; return handled;
    }
    bool CallAccumulator(const char* name,ICvEngineScriptSystemArgs1* args,float& value) override {
        R1_ICV("script.CallAccumulator")
        Dispatch call(name,"Accumulate",args); bool handled=invoke(call);
        if(handled) value+=(float)call.number; return handled;
    }
    lua_State* CreateLuaThread(const char* name) override {
        if(!root) throw std::runtime_error("CL8 script runtime is disconnected");
        lua_State* thread=lua_newthread(root);
        threads[thread]=luaL_ref(root,LUA_REGISTRYINDEX);
        lua_newtable(thread); lua_newtable(thread);
        lua_pushvalue(thread,LUA_GLOBALSINDEX); lua_setfield(thread,-2,"__index");
        lua_setmetatable(thread,-2); lua_replace(thread,LUA_GLOBALSINDEX);
        return thread;
    }
    void FreeLuaThread(lua_State* thread) override {
        std::map<lua_State*,int>::iterator found=threads.find(thread);
        if(found==threads.end()) throw std::runtime_error("CL8 unknown script thread");
        luaL_unref(root,LUA_REGISTRYINDEX,found->second); threads.erase(found);
    }
    void disconnect(bool closing=false) {
        if(executing) throw std::runtime_error("cannot disconnect inside a GameEvents callback");
        if(root && !closing)
            for(std::map<lua_State*,int>::iterator it=threads.begin();it!=threads.end();++it)
                luaL_unref(root,LUA_REGISTRYINDEX,it->second);
        threads.clear(); root=NULL;
    }
};
