#pragma once
#include "ui.h"
extern "C" {
#include <lauxlib.h>
#include <lua.h>
#include <lualib.h>
}
namespace c3 {
struct LuaContext {
    lua_State *thread;
    int threadRef, environment;
};
struct Subscription {
    Node *node;
    int ref;
};
struct PendingEvent {
    std::string name;
    J args;
};
class LuaHost : public Hooks {
    std::map<Node *, int> handles;
    static int call(lua_State *L);
    static int controlIndex(lua_State *L);
    static int providerIndex(lua_State *L);
    static int eventIndex(lua_State *L);
    static int readOnly(lua_State *L);
    int dispatch(lua_State *L, Node *node, const std::string &name);
    void closure(lua_State *L, Node *node, const std::string &name, lua_CFunction fn = call);
    void proxy(lua_State *L, const char *library);

  public:
    UI &ui;
    lua_State *state;
    std::map<Node *, LuaContext> contexts;
    int managerRef;
    std::map<std::string, int> services;
    std::map<std::string, std::vector<Subscription>> subscribers;
    std::vector<PendingEvent> pending;
    J calls;
    J executed;
    bool closeRequested;
    // In-memory instrumentation chunks supplied only by the headless vector driver.
    std::map<std::string, std::string> includeFixtures;
    explicit LuaHost(UI &ui);
    ~LuaHost();
    void push(lua_State *L, const J &value);
    J get(lua_State *L, int index);
    void control(lua_State *L, Node *node);
    void environment(Node *node);
    bool execute(Node *node, const std::string &bytes, const std::string &name);
    J evaluate(Node *node, const std::string &source);
    J invoke(Node *node, int ref, const J &args);
    void initialize(Node *node);
    void cleanup(Node *node);
    void dispatchEvent(const std::string &name, const J &args);
    void pump();
    J include(Node *node, const std::string &pattern, bool all);
};
} // namespace c3
