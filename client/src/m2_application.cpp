#include "lua_host.h"
namespace c3 {
int nativeStoreCall(LuaHost &, lua_State *, Node *, const std::string &);
int LuaHost::nativeApplicationCall(lua_State *L, Node *node, const std::string &name) {
    if (!nativeEnabled()) return -1;
    if (name == "where") { luaL_where(L, (int)luaL_optinteger(L, 1, 0)); return 1; }
    if (name == "Network.HttpRequest") {
        const char *url = lua_tostring(L, 1); require(url != NULL, "MEASURE-C4G-SERVICE: null HTTP URL");
        require(providerState["http_provider"].type == J::Object, "CL-C4G-SESSION: HTTP provider absent; no connection opened");
        effects["http_request"]["url"] = url;
        if (!providerState.has("http_objects")) providerState["http_objects"] = J::array();
        int id = (int)providerState["http_objects"].a.size(); providerState["http_objects"].add(providerState["http_provider"]);
        std::string prefix = "RetainedHTTP." + J(id).dump() + ".";
        *(int *)lua_newuserdata(L, sizeof(int)) = id; int owner = lua_gettop(L); lua_newtable(L);
        closure(L, node, prefix + "__gc"); lua_setfield(L, -2, "__gc"); lua_setmetatable(L, owner);
        lua_newtable(L); const char *methods[] = {"PopReceivedData", "Finished"};
        for (int i = 0; i < 2; ++i) { storeClosure(L, node, prefix + methods[i], owner); lua_setfield(L, -2, methods[i]); }
        lua_remove(L, owner); return 1;
    }
    if (name.substr(0, 13) == "RetainedHTTP.") {
        size_t dot = name.find('.', 13); int id = atoi(name.substr(13, dot - 13).c_str()); std::string method = name.substr(dot + 1);
        J &objects = providerState["http_objects"]; require(id >= 0 && id < (int)objects.a.size(), "retained HTTP identity expired"); J &request = objects[id];
        if (method == "__gc") { request = J(); return 0; }
        require(request.type == J::Object, "CL-C4G-SESSION: retained HTTP request unavailable");
        if (method == "Finished") { require(request["finished"].type == J::Bool, "HTTP completion state unavailable"); push(L, request["finished"]); return 1; }
        require(method == "PopReceivedData", "HTTP method not exposed");
        J &chunks = request["chunks"]; require(chunks.type == J::Array, "HTTP chunk queue unavailable"); if (chunks.a.empty()) return 0;
        std::string bytes; for (size_t i = 0; i < chunks.a.size(); ++i) { require(chunks[i].type == J::String, "HTTP byte chunk required"); bytes += chunks[i].str(); }
        chunks = J::array(); lua_pushlstring(L, bytes.data(), bytes.size()); return 1;
    }
    if (name == "RefreshIncludeFileList") {
        J paths = J::array();
        if (providerState.has("ordinary_includes")) {
            paths = providerState["ordinary_includes"];
            J extra = providerState.has("additional_include_index") ? providerState["additional_include_index"] : providerState["active_includes"];
            if (providerState.has("additional_include_index") && extra.type == J::Null) extra = paths;
            for (size_t i = 0; i < extra.a.size(); ++i) paths.add(extra[i]);
        } else { ui.vfs.refreshIncludes(); for (size_t i = 0; i < ui.vfs.includeList.size(); ++i) paths.add(ui.vfs.includeList[i]); }
        if (ui.vfs.profile.has("c4j_vfs") && !providerState.has("additional_include_index") && !ui.vfs.profile.has("c4m_secondary_include_index"))
            effects["include_refresh_status"] = "PARTIAL: ordinary prefix supplied; MEASURE-C4J-INCLUDE-SECOND-PASS remains UNKNOWN";
        else effects["include_refresh_status"] = "complete supplied global and secondary enumeration; duplicates retained";
        int top = lua_gettop(state); lua_getglobal(state, "IncludeFileList");
        if (lua_isnil(state, -1)) { lua_pop(state, 1); lua_newtable(state); lua_pushvalue(state, -1); lua_setglobal(state, "IncludeFileList"); }
        require(lua_istable(state, -1), "IncludeFileList shared table required"); size_t length = lua_objlen(state, -1);
        for (size_t i = 1; i <= length; ++i) { lua_pushnil(state); lua_rawseti(state, -2, (int)i); }
        for (size_t i = 0; i < paths.a.size(); ++i) { push(state, paths[i]); lua_rawseti(state, -2, (int)i + 1); }
        lua_settop(state, top); effects["include_refresh_count"] = (int)paths.a.size(); return 0;
    }
    if (name == "MemTracker.IsEnabled" || name == "MemTracker.Enable") {
        J &tracker = providerState["memory_tracker"]; require(tracker["exists"].type == J::Bool, "CL-C4G-APPLICATION: tracker presence unavailable");
        if (name == "MemTracker.Enable") { if (tracker["exists"].boolean()) tracker["enabled"] = lua_toboolean(L, 1) != 0; return 0; }
        lua_pushboolean(L, tracker["exists"].boolean() && tracker["available"].boolean() && tracker["enabled"].boolean()); return 1;
    }
    if (name == "Profiler.GetEngineInfoRowString") {
        const J &result = providerState["profiler_engine_row"]; require(result["success"].type == J::Bool && result["text"].type == J::String, "CL-C4G-APPLICATION: profiler row provider unavailable");
        push(L, result["success"]); push(L, result["text"]); return 2;
    }
    if (name == "Modding.GetActivatedModVersion") {
        J args = J::array(); args.add(luaL_checkstring(L, 1)); J rows = modRows("SELECT Version FROM Mods WHERE Activated=1 AND ModID=?", args);
        for (size_t i = 0; i < rows.a.size();)
            if (clientModExcluded(ui.vfs.profile, args[0], rows[i]["Version"])) rows.a.erase(rows.a.begin() + i);
            else ++i;
        push(L, rows.a.empty() ? J() : rows.a.back()["Version"]); return 1;
    }
    if (name == "Modding.OpenSaveData") {
        const J &save = providerState["save_data_provider"]; require(save["available"].type == J::Bool, "CL-C4G-DATABASE: save-data provider unavailable");
        if (!save["available"].boolean()) return 0;
        std::string path = save["path"].str(); requireOutputPath(path); Database *db = new Database(path, true);
        try { db->query("SELECT Name,Value FROM SimpleValues LIMIT 0"); } catch (...) { delete db; throw; }
        db->modWrites = save["mod_writes"].boolean();
        pushStore(L, node, db); return 1;
    }
    if (name.substr(0, 12) == "NativeStore.") {
        size_t dot = name.find('.', 12); int id = atoi(name.substr(12, dot - 12).c_str()); std::string method = name.substr(dot + 1);
        if (method != "Query") return nativeStoreCall(*this, L, node, name);
        require(id >= 0 && id < (int)stores.size() && stores[id], "retained store expired");
        size_t length; const char *sql = luaL_checklstring(L, 1, &length); Statement *statement = NULL;
        J args = J::array(); for (int i = 2; i <= lua_gettop(L); ++i) args.add(get(L, i));
        try { statement = new Statement(*stores[id], std::string(sql, length)); statement->bind(args); }
        catch (const std::exception &e) { delete statement; statement = NULL; effects["last_store_query_error"] = e.what(); }
        QueryCursor cursor(statement); cursor.store = id; int query = (int)queries.size(); queries.push_back(cursor);
        storeClosure(L, node, "StoreIterator." + J(query).dump(), lua_upvalueindex(4)); return 1;
    }
    if (name.substr(0, 14) == "StoreIterator.") {
        int id = atoi(name.substr(14).c_str()); require(id >= 0 && id < (int)queries.size(), "retained query expired"); QueryCursor &cursor = queries[id];
        require(cursor.statement != NULL, "Lua argument error: failed store query object"); J value;
        if (cursor.statement->next(value)) push(L, value); else { cursor.statement->reset(); effects["store_statement_reset"] = true; lua_pushnil(L); } return 1;
    }
    if (name == "UI.SaveFileList") {
        luaL_checktype(L, 1, LUA_TTABLE); int kind = (int)lua_tointeger(L, 2); bool automatic = lua_toboolean(L, 3) != 0, additional = lua_toboolean(L, 4) != 0;
        J plan = J::array();
        if (kind == 0) plan = parseJson(automatic ? (additional ? "[[7,29,true],[15,16,true]]" : "[[7,29,true]]") : (additional ? "[[6,-1,false],[8,-1,false],[14,-1,false],[17,-1,false]]" : "[[6,-1,false],[8,-1,false]]"));
        if (kind == 1) plan = parseJson(automatic ? "[[5,28,true]]" : "[[4,-1,false],[4,-1,true]]");
        if (kind == 2) plan = parseJson(automatic ? "[[3,27,true]]" : "[[2,-1,false]]");
        effects["save_file_query_plan"] = plan; int count = 0;
        const J &groups = providerState["save_file_groups"]; require(plan.a.empty() || (groups.type == J::Array && groups.a.size() == plan.a.size()), "CL-C4G-FILES: ordered category enumeration unavailable");
        for (size_t i = 0; i < plan.a.size(); ++i) for (size_t j = 0; j < groups[i].a.size(); ++j) {
            require(groups[i][j].type == J::String, "save filename provider string required"); push(L, groups[i][j]); lua_rawseti(L, 1, count++);
        }
        lua_pushinteger(L, count); return 1;
    }
    if (name == "Modding.GetSavedGameRequirements" || name == "Modding.GetCloudSaveRequirements") {
        bool cloud = name == "Modding.GetCloudSaveRequirements"; J key = cloud ? J((int)luaL_checkinteger(L, 1)) : J(luaL_checkstring(L, 1));
        effects["save_requirements_query"] = key; const J &metadata = providerState["save_metadata"];
        require(metadata["readable"].type == J::Bool, "CL-C4G-FILES: save metadata provider unavailable");
        require(!cloud || !metadata["allocation_failed"].boolean(), "cloud metadata allocation failed"); J packages = J::array(), mods = J::array();
        if (metadata["readable"].boolean()) {
            const J &p = metadata["packages"], &m = metadata["mods"]; require(p.type == J::Array && m.type == J::Array, "save requirement arrays required");
            for (size_t i = 0; i < p.a.size(); ++i) { J row = J::object(); row["Version"] = p[i]["Version"]; row["Title"] = p[i]["Title"]; if (!cloud) row["DescriptionKey"] = p[i]["DescriptionKey"]; packages.add(row); }
            for (size_t i = 0; i < m.a.size(); ++i) { J row = J::object(); row["ID"] = m[i]["ID"]; row["Version"] = m[i]["Version"]; row["Title"] = m[i]["Title"]; mods.add(row); }
        }
        push(L, packages); push(L, mods); return 2;
    }
    return -1;
}
}
