namespace {
struct Cl6CombatInfo {
    int index;
    std::string type, description;
};
std::vector<Cl6CombatInfo> combatInfos() {
    std::vector<Cl6CombatInfo> rows;
    const int count = core->context->GetNumUnitCombatClassInfos();
    for (int i = 0; i < count; ++i) {
        CvInterfacePtr<ICvUnitCombatClassInfo1> info(core->context->GetUnitCombatClassInfo((UnitCombatTypes)i));
        if (!info) continue;
        requireCore(info->GetType() && info->GetDescription(), "unit-combat provider returned null text");
        Cl6CombatInfo row; row.index = i; row.type = info->GetType(); row.description = info->GetDescription();
        rows.push_back(row);
    }
    return rows;
}
int pushCombatInfos(lua_State* L) {
    const std::vector<Cl6CombatInfo>& rows = *(const std::vector<Cl6CombatInfo>*)lua_touserdata(L, 1);
    lua_createtable(L, (int)rows.size(), 0);
    for (size_t i = 0; i < rows.size(); ++i) {
        const Cl6CombatInfo& row = rows[i]; lua_newtable(L);
        lua_pushinteger(L, row.index); lua_setfield(L, -2, "ID");
        lua_pushinteger(L, row.index); lua_setfield(L, -2, "ProviderIndex");
        lua_pushstring(L, row.type.c_str()); lua_setfield(L, -2, "Type");
        lua_pushstring(L, row.description.c_str()); lua_setfield(L, -2, "Description");
        lua_rawseti(L, -2, (int)i + 1);
    }
    return 1;
}
std::string artRows(const char* table) {
    Database::Results rows;
    std::string sql = "SELECT rowid AS database_rowid,* FROM "; sql += table; sql += " ORDER BY rowid";
    requireCore(core->db.Execute(rows, sql.c_str()), "loaded art table unavailable");
    std::string result = "["; int count = 0;
    while (rows.Step()) {
        if (count++) result += ","; result += "{";
        for (int column = 0; column < rows.ColumnCount(); ++column) {
            if (column) result += ",";
            result += jstr(rows.ColumnName(column)) + ":";
            int kind = rows.ColumnType(column);
            if (kind == 5) result += "null";
            else if (kind == 1) result += cl3events::integer(rows.GetInt64(column));
            else if (kind == 2) result += cl3events::number(rows.GetDouble(column));
            else {
                requireCore(kind == 3, "unexpected art database value type");
                result += jstr(rows.GetText(column));
            }
        }
        result += "}";
    }
    requireCore(core->db.ErrorCode() == 101, "loaded art table read failed");
    return result + "]";
}
}

extern "C" const char* civ5core_unit_combat_infos(civ5core_handle id) {
    coreError.clear();
    try {
        checkLoaded(id); std::vector<Cl6CombatInfo> rows = combatInfos();
        coreJson = "{\"available\":true,\"provider_count\":" + num(core->context->GetNumUnitCombatClassInfos()) + ",\"rows\":[";
        for (size_t i = 0; i < rows.size(); ++i) {
            if (i) coreJson += ",";
            const Cl6CombatInfo& row = rows[i];
            coreJson += "{\"ID\":" + num(row.index) + ",\"ProviderIndex\":" + num(row.index) + ",\"Type\":" + jstr(row.type)
                + ",\"Description\":" + jstr(row.description) + "}";
        }
        coreJson += "]}"; return coreJson.c_str();
    } catch (const std::exception& error) { coreError = error.what(); return NULL; }
}
extern "C" int civ5core_lua_push_unit_combat_infos(civ5core_handle id, lua_State* L) {
    coreError.clear();
    try {
        checkClientLua(id, L); std::vector<Cl6CombatInfo> rows = combatInfos();
        lua_pushcfunction(L, pushCombatInfos); lua_pushlightuserdata(L, &rows);
        if (lua_pcall(L, 1, 1, 0)) {
            coreError = lua_tostring(L, -1) ? lua_tostring(L, -1) : "unit-combat push failed";
            lua_pop(L, 1); return 0;
        }
        return 1;
    } catch (const std::exception& error) { coreError = error.what(); return 0; }
}
extern "C" const char* civ5core_art_data(civ5core_handle id) {
    coreError.clear();
    try {
        checkLoaded(id);
        coreJson = "{\"native_registry_available\":false,\"native_registry\":null,\"gap\":\"CL6-02\","
            "\"reason\":\"Open DLL exposes no native art service or index map; SQL rowid is not renderer registry order\","
            "\"database_order\":\"rowid; provenance only\",\"tables\":{";
        const char* tables[] = {"ArtDefine_UnitInfos", "ArtDefine_UnitInfoMemberInfos", "ArtDefine_UnitMemberInfos",
            "ArtDefine_LandmarkTypes", "ArtDefine_Landmarks"};
        for (int i = 0; i < 5; ++i) {
            if (i) coreJson += ",";
            coreJson += jstr(tables[i]) + ":" + artRows(tables[i]);
        }
        coreJson += "}}"; return coreJson.c_str();
    } catch (const std::exception& error) { coreError = error.what(); return NULL; }
}
