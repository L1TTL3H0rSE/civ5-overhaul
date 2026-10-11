#include "lua_host.h"
namespace c3 {
void LuaHost::storeClosure(lua_State *L, Node *node, const std::string &name, int owner) {
    if (owner < 0 && owner > LUA_REGISTRYINDEX) owner = lua_gettop(L) + owner + 1;
    lua_pushlightuserdata(L, this); lua_pushlightuserdata(L, node); lua_pushlstring(L, name.data(), name.size());
    lua_pushvalue(L, owner); lua_pushcclosure(L, call, 4);
}
void LuaHost::pushStore(lua_State *L, Node *node, Database *db) {
    int id = (int)stores.size(); stores.push_back(db); *(int *)lua_newuserdata(L, sizeof(int)) = id; int owner = lua_gettop(L);
    std::string prefix = "NativeStore." + J(id).dump() + ".";
    lua_newtable(L); lua_pushboolean(L, 1); lua_setfield(L, -2, "__store"); closure(L, node, prefix + "__gc"); lua_setfield(L, -2, "__gc"); lua_newtable(L);
    const char *methods[] = {"GetValue", "SetValue", "Query"};
    for (int i = 0; i < 3; ++i) { storeClosure(L, node, prefix + methods[i], owner); lua_setfield(L, -2, methods[i]); }
    lua_setfield(L, -2, "__index"); lua_setmetatable(L, owner);
}
int nativeStoreCall(LuaHost &host, lua_State *L, Node *node, const std::string &name) {
    size_t dot = name.find('.', 12); int id = atoi(name.substr(12, dot - 12).c_str()); std::string method = name.substr(dot + 1);
    require(id >= 0 && id < (int)host.stores.size(), "retained store identity expired");
    if (method == "__gc") {
        for (size_t i = 0; i < host.queries.size(); ++i) if (host.queries[i].store == id) { delete host.queries[i].statement; host.queries[i].statement = NULL; }
        delete host.stores[id]; host.stores[id] = NULL; return 0;
    }
    require(host.stores[id] != NULL, "retained store already released");
    require(lua_gettop(L) <= 2 || method == "Query", "Lua argument error: at most two explicit store arguments");
    size_t length; const char *raw = luaL_checklstring(L, 1, &length); std::string key(raw, length); J args = J::array(); args.add(key);
    if (method == "GetValue") {
        Statement query(*host.stores[id], "SELECT Value FROM SimpleValues WHERE Name=?"); query.bind(args); J row;
        host.push(L, query.next(row) ? row["Value"] : J()); return 1;
    }
    if (method == "SetValue") {
        int type = lua_type(L, 2); require(type == LUA_TNIL || type == LUA_TBOOLEAN || type == LUA_TNUMBER || type == LUA_TSTRING, "Lua argument error: unsupported store value");
        args.add(host.get(L, 2)); bool success = false;
        try { host.stores[id]->query("INSERT OR REPLACE INTO SimpleValues(Name,Value) VALUES(?,?)", args); success = true; }
        catch (const std::exception &e) { host.effects["last_store_error"] = e.what(); }
        if (success) host.effects["store_writes"].add(args); lua_pushboolean(L, success); return 1;
    }
    return -1;
}
}
