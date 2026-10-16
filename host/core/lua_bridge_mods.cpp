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
void cl11ModPropertiesSchema(Database::Connection& db) {
    Database::Results rows;
    requireCore(db.Execute(rows,"SELECT type FROM sqlite_master WHERE name='ModProperties'"),"ModProperties schema prepare failed");
    requireCore(rows.Step() && rows.GetText(0) && !strcmp(rows.GetText(0),"table"),"ModProperties must be a table");
    requireCore(!rows.Step() && db.ErrorCode()==101,"ModProperties schema query failed");
    requireCore(db.Execute(rows,"PRAGMA table_info(ModProperties)"),"ModProperties column query failed");
    const char* names[]={"ModID","Version","Name","Value"};
    unsigned found=0;
    while(rows.Step()) {
        const char* name=rows.GetText(1);const char* type=rows.GetText(2);
        requireCore(name && type,"ModProperties column has no name/type");
        for(unsigned i=0;i<4;++i) if(!strcmp(name,names[i])) {
            requireCore(!(found&(1<<i)) && !_stricmp(type,i==1?"INTEGER":"TEXT"),"ModProperties column type is invalid");
            found|=1<<i;
        }
    }
    requireCore(db.ErrorCode()==101 && found==15,"ModProperties schema is incomplete or unreadable");
}
int cl10AnyModProperty(lua_State* L) {
    bool failed=false,result=false;
    try {
        checkClientLua(bridgeHandle(L),L);
        requireCore(!core->engine.hooks.executing && !core->engine.progressExecuting,"CL10 mod property queries require idle UI outside hooks and progress");
        requireCore(core->modPropertiesReady,"activated mod properties were not supplied");
        requireCore(lua_gettop(L)==2 && lua_isstring(L,1) && lua_isstring(L,2),"mod property and value require two checked strings");
        size_t nameBytes=0,valueBytes=0;
        const char* name=lua_tolstring(L,1,&nameBytes);const char* value=lua_tolstring(L,2,&valueBytes);
        requireCore(!memchr(name,0,nameBytes) && !memchr(value,0,valueBytes),"mod property/value contains NUL");
        Database::Results rows;
        requireCore(core->modProperties.Execute(rows,"SELECT 1 FROM Mods INNER JOIN ModProperties ON Mods.ModID=ModProperties.ModID AND Mods.Version=ModProperties.Version WHERE Mods.Activated=1 AND ModProperties.Name=? AND ModProperties.Value=? LIMIT 1"),"mod property query prepare failed");
        requireCore(rows.Bind(1,name) && rows.Bind(2,value),"mod property query bind failed");
        result=rows.Step();
        requireCore(result || core->modProperties.ErrorCode()==101,"mod property query step failed");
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
        cl11ModPropertiesSchema(core->modProperties);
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
        rows.Release();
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

#include "../cl11_probe/mods_lab.cpp"
