#include "lua_host.h"
namespace c3 {
static std::string identifier(const std::string &value) {
    require(!value.empty(), "empty SQL identifier");
    std::string result = "\"";
    for (size_t i = 0; i < value.size(); ++i) result += value[i] == '"' ? "\"\"" : value.substr(i, 1);
    return result + "\"";
}
Database &LuaHost::dataView() {
    if (!data) {
        const J &snapshot = ui.vfs.profile["database"];
        std::string path = snapshot["file"].str();
        require(!path.empty(), "profile error: declared read-only database required");
        requireOutputPath(path);
        require(hash(readFile(path)) == snapshot["sha256"].str(), "profile error: database snapshot hash mismatch");
        data = new Database(path);
    }
    return *data;
}
int LuaHost::rowIndex(lua_State *L) {
    LuaHost *h = (LuaHost *)lua_touserdata(L, lua_upvalueindex(1));
    Node *n = (Node *)lua_touserdata(L, lua_upvalueindex(2));
    lua_getmetatable(L, 1); lua_getfield(L, -1, "__columns");
    lua_pushvalue(L, 2); lua_rawget(L, -2);
    if (lua_isnil(L, -1)) h->ui.issue("DB.Row", "unknown column: " + h->get(L, 2).dump(), n);
    lua_pushnil(L); return 1;
}
void LuaHost::row(lua_State *L, Node *n, const J &value, const J &columns, int table) {
    if (table >= 0) {
        lua_rawgeti(L, LUA_REGISTRYINDEX, infoTables[table].cache);
        const J &key = value["ID"].type != J::Null ? value["ID"] : value["Type"];
        if (key.type != J::Null) {
            push(L, key); lua_rawget(L, -2);
            if (!lua_isnil(L, -1)) { lua_remove(L, -2); return; }
            lua_pop(L, 1);
        }
        lua_pop(L, 1);
    }
    push(L, value);
    lua_newtable(L); push(L, columns); lua_setfield(L, -2, "__columns");
    closure(L, n, "DB.Row", rowIndex); lua_setfield(L, -2, "__index");
    lua_pushcfunction(L, readOnly); lua_setfield(L, -2, "__newindex"); lua_setmetatable(L, -2);
    if (table >= 0) {
        lua_rawgeti(L, LUA_REGISTRYINDEX, infoTables[table].cache);
        const char *keys[] = {"ID", "Type"};
        for (int i = 0; i < 2; ++i) if (value[keys[i]].type != J::Null) {
            push(L, value[keys[i]]); lua_pushvalue(L, -3); lua_rawset(L, -3);
        }
        lua_pop(L, 1);
    }
}
int LuaHost::database(lua_State *L, Node *n, const std::string &name) {
    if (name == "DB.Query" || name == "DB.CreateQuery") {
        require(lua_type(L, 1) == LUA_TSTRING, "Lua argument error: SQL string required");
        Statement *query = new Statement(dataView(), lua_tostring(L, 1));
        int id = (int)queries.size(); queries.push_back(QueryCursor(query));
        if (name == "DB.Query") {
            J args = J::array(); for (int i = 2; i <= lua_gettop(L); ++i) args.add(get(L, i));
            query->bind(args);
        }
        closure(L, n, (name == "DB.Query" ? "DBIterator." : "DBBinder.") + J(id).dump()); return 1;
    }
    if (name.substr(0, 9) == "DBBinder.") {
        size_t id = (size_t)atoi(name.substr(9).c_str()); require(id < queries.size(), "query binder expired");
        J args = J::array(); for (int i = 1; i <= lua_gettop(L); ++i) args.add(get(L, i));
        queries[id].statement->bind(args); queries[id].exhausted = false;
        closure(L, n, "DBIterator." + J((int)id).dump()); return 1;
    }
    if (name.substr(0, 11) == "DBIterator.") {
        size_t id = (size_t)atoi(name.substr(11).c_str()); require(id < queries.size(), "query cursor expired");
        QueryCursor &cursor = queries[id]; J value;
        if (!cursor.exhausted && cursor.statement->next(value)) row(L, n, value, cursor.statement->columns, cursor.table);
        else {
            if (cursor.reusable) cursor.statement->reset();
            else { delete cursor.statement; cursor.statement = NULL; cursor.exhausted = true; }
            lua_pushnil(L);
        }
        return 1;
    }
    if (name == "GameInfo.lookup") {
        require(lua_type(L, 2) == LUA_TSTRING, "GameInfo table name must be string");
        std::string table = lua_tostring(L, 2); J args = J::array(); args.add(table);
        J exists = dataView().query("SELECT name FROM sqlite_master WHERE type='table' AND name=?", args);
        if (exists.a.empty()) { lua_pushnil(L); return 1; }
        InfoTable info; info.name = table;
        Statement schema(dataView(), "SELECT * FROM " + identifier(table) + " LIMIT 0"); info.columns = schema.columns;
        lua_newtable(L); info.cache = luaL_ref(L, LUA_REGISTRYINDEX);
        int id = (int)infoTables.size(); infoTables.push_back(info);
        *(int *)lua_newuserdata(L, sizeof(int)) = id;
        lua_newtable(L); lua_pushlstring(L, table.data(), table.size()); lua_setfield(L, -2, "__info_table");
        const char *ops[] = {"index", "call", "len"};
        for (int i = 0; i < 3; ++i) {
            closure(L, n, "GameInfoTable." + J(id).dump() + "." + ops[i]); lua_setfield(L, -2, (std::string("__") + ops[i]).c_str());
        }
        lua_pushcfunction(L, readOnly); lua_setfield(L, -2, "__newindex"); lua_setmetatable(L, -2);
        lua_pushvalue(L, 2); lua_pushvalue(L, -2); lua_rawset(L, 1); return 1;
    }
    if (name == "GameDefines.lookup") {
        require(lua_type(L, 2) == LUA_TSTRING, "GameDefines name must be string");
        J args = J::array(); args.add(get(L, 2));
        J values = dataView().query("SELECT Value FROM Defines WHERE Name=?", args);
        push(L, values.a.empty() ? J() : values[0]["Value"]);
        if (!lua_isnil(L, -1)) { lua_pushvalue(L, 2); lua_pushvalue(L, -2); lua_rawset(L, 1); }
        return 1;
    }
    if (name.substr(0, 14) == "GameInfoTable.") {
        size_t end = name.find('.', 14); int id = atoi(name.substr(14, end - 14).c_str());
        require(id >= 0 && id < (int)infoTables.size(), "GameInfo table expired");
        const InfoTable &info = infoTables[id]; std::string op = name.substr(end + 1), where;
        J args = J::array();
        if (op == "len") {
            push(L, dataView().query("SELECT COUNT(*) AS n FROM " + identifier(info.name))[0]["n"]); return 1;
        }
        if (op == "index") {
            int type = lua_type(L, 2);
            require(type == LUA_TNUMBER || type == LUA_TSTRING, "GameInfo index requires ID number or Type string");
            const char *column = type == LUA_TNUMBER ? "ID" : "Type";
            require(info.columns.has(column), "profile/schema error: unavailable GameInfo index " + info.name + "." + column);
            lua_rawgeti(L, LUA_REGISTRYINDEX, info.cache); lua_pushvalue(L, 2); lua_rawget(L, -2);
            if (!lua_isnil(L, -1)) { lua_remove(L, -2); return 1; }
            lua_pop(L, 2); where = std::string(" WHERE ") + column + "=?"; args.add(get(L, 2));
        } else if (lua_gettop(L) >= 2 && !lua_isnil(L, 2)) {
            if (lua_type(L, 2) == LUA_TSTRING) where = std::string(" WHERE ") + lua_tostring(L, 2);
            else {
                require(lua_istable(L, 2), "GameInfo filter requires string or table");
                lua_pushnil(L);
                while (lua_next(L, 2)) {
                    require(lua_type(L, -2) == LUA_TSTRING, "GameInfo filter column must be string");
                    std::string column = lua_tostring(L, -2);
                    bool known = false;
                    for (auto i = info.columns.o.begin(); i != info.columns.o.end(); ++i) known |= lower(i->first) == lower(column);
                    require(known, "profile/schema error: unknown filter column " + column);
                    require(!lua_isboolean(L, -1), "UNKNOWN boolean GameInfo table-filter coercion (C2-DB-13)");
                    where += (where.empty() ? " WHERE " : " AND ") + identifier(column) + "=?";
                    args.add(get(L, -1)); lua_pop(L, 1);
                }
            }
        }
        Statement *query = new Statement(dataView(), "SELECT * FROM " + identifier(info.name) + where);
        int cursor = (int)queries.size(); queries.push_back(QueryCursor(query, id)); query->bind(args);
        if (op == "index") {
            J value; if (query->next(value)) row(L, n, value, query->columns, id); else lua_pushnil(L);
            delete query; queries[cursor].statement = NULL; queries[cursor].exhausted = true;
        } else closure(L, n, "DBIterator." + J(cursor).dump());
        return 1;
    }
    return -1;
}
}
