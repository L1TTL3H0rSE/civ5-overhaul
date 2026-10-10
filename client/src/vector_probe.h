#pragma once
#include "tests.h"
namespace c3 {
struct MenuProbe {
    UI &ui;
    LuaHost lua;
    Node *context, *subject;
    J results, arities;
    std::vector<Node *> returned;
    int serial;
    MenuProbe(UI &u) : ui(u), lua(u), context(NULL), subject(NULL), results(J::array()), arities(J::array()), serial(0) {}
    void start() {
        lua.environment(context);
        lua.evaluate(context, "__handler_calls=0; return nil");
    }
    void global(const std::string &name, const J &value) {
        lua.environment(context); lua_State *L = lua.contexts[context].thread;
        lua.push(L, value); lua_setglobal(L, name.c_str());
    }
    J run(const std::string &source) {
        lua_State *L = lua.contexts[context].thread;
        int base = lua_gettop(L);
        std::string code = "return " + source;
        int rc = luaL_loadbuffer(L, code.data(), code.size(), "C2b vector stimulus");
        if (!rc) rc = lua_pcall(L, 0, LUA_MULTRET, 0);
        if (rc) {
            std::string error = lua_tostring(L, -1); lua_settop(L, base); throw std::runtime_error(error);
        }
        int count = lua_gettop(L) - base;
        J values = J::array();
        for (int i = base + 1; i <= lua_gettop(L); ++i) {
            J value = lua.typed(L, i);
            if (value["type"].str() == "table" && value["value"].type == J::Object && value["value"].o.empty())
                value["value"] = J::array();
            values.add(value);
        }
        returned.push_back(count ? luaControl(L, base + 1) : NULL);
        if (count) {
            lua_pushvalue(L, base + 1); lua_setglobal(L, "__last");
            if (lua_type(L, base + 1) == LUA_TUSERDATA) { lua_pushvalue(L, base + 1); lua_setglobal(L, "__store"); }
            if (lua_type(L, base + 1) == LUA_TFUNCTION) { lua_pushvalue(L, base + 1); lua_setglobal(L, "__iterator"); }
        } else { lua_pushnil(L); lua_setglobal(L, "__last"); }
        lua_settop(L, base); results.add(values); arities.add(count); return values;
    }
    J call(const std::string &callee, const J &args) {
        global("__args", args); std::string source = callee + "(";
        for (size_t i = 0; i < args.a.size(); ++i) source += (i ? "," : "") + std::string("__args[") + J((int)i + 1).dump() + "]";
        return run(source + ")");
    }
    double handlers() { return lua.evaluate(context, "return __handler_calls").num(); }
};
}
