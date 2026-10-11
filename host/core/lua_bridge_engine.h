#pragma once

struct Cl4FrameworkScript : ScriptSystem {
    lua_State* root;
    int threadRef;
    std::string failure;
    Cl4FrameworkScript() : root(NULL), threadRef(LUA_NOREF) {}
    lua_State* CreateLuaThread(const char* name) override {
        if (!root || strcmp(name, "VP_LUAAPI")) throw std::runtime_error("unexpected CL4 framework thread");
        lua_State* thread = lua_newthread(root);
        threadRef = luaL_ref(root, LUA_REGISTRYINDEX);
        lua_newtable(thread); lua_newtable(thread);
        lua_pushvalue(thread, LUA_GLOBALSINDEX); lua_setfield(thread, -2, "__index");
        lua_setmetatable(thread, -2); lua_replace(thread, LUA_GLOBALSINDEX);
        return thread;
    }
    void FreeLuaThread(lua_State* thread) override {
        // InitLuaFramework ignores luaL_dostring's code, so retain its actual stack error.
        if (lua_gettop(thread)) failure = lua_tostring(thread, -1) ? lua_tostring(thread, -1) : "VP framework left a non-string error";
        release();
    }
    void release() {
        if (root && threadRef != LUA_NOREF) luaL_unref(root, LUA_REGISTRYINDEX, threadRef);
        threadRef = LUA_NOREF;
    }
};

struct Cl4Engine : Engine {
    Cl4FrameworkScript framework;
    bool frameworkActive;
    Cl4Engine() : frameworkActive(false) {}
    ICvEngineScriptSystem1* GetScriptSystem() override {
        return frameworkActive ? &framework : Engine::GetScriptSystem();
    }
    bool altKey() override { return ui.clientUiEnabled ? ui.alt : Engine::altKey(); }
    bool shiftKey() override { return ui.clientUiEnabled ? ui.shift : Engine::shiftKey(); }
    bool ctrlKey() override { return ui.clientUiEnabled ? ui.ctrl : Engine::ctrlKey(); }
    void AutoSave(bool initial, bool postTurn) override {
        if (ui.clientUiEnabled) {
            cl3events::Event event("engine", "engine.AutoSave");
            event.arg("initial", "bool", cl3events::boolean(initial));
            event.arg("postTurn", "bool", cl3events::boolean(postTurn)); event.emit();
        }
        Engine::AutoSave(initial, postTurn);
    }
};
