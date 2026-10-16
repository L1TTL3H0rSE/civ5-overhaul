extern "C" const char* civ5core_mod_registry(civ5core_handle id) {
    coreError.clear();
    try {
        checkLoaded(id);
        coreJson = "{\"available\":" + cl3events::boolean(activatedMods.supplied)
            + ",\"source\":\"caller-supplied engine registry; order is JSON input order\","
            "\"ui_registry_available\":false,\"entry_points\":null,\"include_winners\":null,"
            "\"gap\":\"CL6-03\",\"mods\":";
        if (!activatedMods.supplied) coreJson += "null";
        else {
            coreJson += "[";
            for (size_t i = 0; i < activatedMods.ordered.size(); ++i) {
                const ModRegistry::Mod& mod = activatedMods.ordered[i];
                if (i) coreJson += ",";
                coreJson += "{\"id\":" + jstr(mod.id) + ",\"version\":" + num(mod.version) + ",\"name\":" + jstr(mod.name) + "}";
            }
            coreJson += "]";
        }
        coreJson += "}"; return coreJson.c_str();
    } catch (const std::exception& error) { coreError = error.what(); return NULL; }
}

namespace {
int cl10AnyModProperty(lua_State* L) {
    bool failed=false,result=false;
    try {
        checkClientLua(bridgeHandle(L),L);
        requireCore(!core->engine.hooks.executing && !core->engine.progressExecuting,"CL10 mod property queries require idle UI outside hooks and progress");
        requireCore(core->modPropertiesReady,"activated mod properties were not supplied");
        requireCore(lua_gettop(L)==2 && lua_isstring(L,1) && lua_isstring(L,2),"mod property and value require two checked strings");
        Database::Results rows;
        result=core->modProperties.Execute(rows,"SELECT 1 FROM Mods INNER JOIN ModProperties ON Mods.ModID=ModProperties.ModID AND Mods.Version=ModProperties.Version WHERE Mods.Activated=1 AND ModProperties.Name=? AND ModProperties.Value=? LIMIT 1")
            && rows.Bind(1,lua_tostring(L,1)) && rows.Bind(2,lua_tostring(L,2)) && rows.Step();
    } catch(const std::exception& error) { coreError=error.what();failed=true; }
    if(failed) return luaL_error(L,"%s",coreError.c_str());
    lua_pushboolean(L,result);return 1;
}
int cl10InstallModProperties(lua_State* L) {
    lua_getglobal(L,"Modding");
    if(lua_isnil(L,-1)) { lua_pop(L,1);lua_newtable(L);lua_pushvalue(L,-1);lua_setglobal(L,"Modding"); }
    if(!lua_istable(L,-1)) return luaL_error(L,"Modding root must be a table or absent");
    uiMethod(L,"AnyActivatedModsContainPropertyValue",cl10AnyModProperty);return 0;
}
}
extern "C" int civ5core_lua_install_mod_properties(civ5core_handle id,lua_State* L,const char* database) {
    coreError.clear();bool attempted=false;
    try {
        checkClientLua(id,L);
        requireCore(!core->engine.hooks.executing && !core->engine.progressExecuting,"CL10 mod property installation requires idle UI outside hooks and progress");
        requireCore(core->attached==L && database && *database,"mod properties require the attached root and a private database copy");
        requireCore(!core->modPropertiesReady,"mod properties already installed");
        requireCore(activatedMods.supplied,"loaded activated-mod registry is required");
        attempted=true;
        requireCore(core->modProperties.Open(database,Database::OPEN_READONLY),"cannot open private mod properties database");
        Database::Results rows;
        requireCore(core->modProperties.Execute(rows,"SELECT ModID,Version FROM Mods WHERE Activated=1"),"activated mods query failed");
        std::set<std::pair<std::string,int> > expected,actual;
        for(size_t i=0;i<activatedMods.ordered.size();++i)
            expected.insert(std::make_pair(activatedMods.ordered[i].id,activatedMods.ordered[i].version));
        while(rows.Step()) {
            const char* guid=rows.GetText(0);requireCore(guid!=NULL,"activated mod ID is null");
            requireCore(actual.insert(std::make_pair(ModRegistry::guid(guid),rows.GetInt(1))).second,"duplicate activated mod identity");
        }
        // UI-only activated mods are absent from the saved gameplay registry.
        requireCore(core->modProperties.ErrorCode()==101
            && std::includes(actual.begin(),actual.end(),expected.begin(),expected.end()),
            "mod properties activation omits a loaded registry identity");
        if(lua_cpcall(L,cl10InstallModProperties,NULL)) {
            coreError=lua_tostring(L,-1)?lua_tostring(L,-1):"mod properties registration failed";lua_pop(L,1);
            core->modProperties.Close();return 0;
        }
        core->modPropertiesReady=true;return 1;
    } catch(const std::exception& error) {
        if(attempted && !core->modPropertiesReady) core->modProperties.Close();
        coreError=error.what();return 0;
    }
}
