namespace {
int cl8SelectCityAtPlot(lua_State* L) {
    bool failed=false; int x=-1,y=-1;
    try {
        checkClientLua(bridgeHandle(L),L,true);
        requireCore(!core->busy || (core->pendingDiplomacy && g.diplomacyFrom<0),"city selection refused during diplomacy or native execution");
        requireCore(lua_gettop(L)==1 && lua_istable(L,1) && lua_getmetatable(L,1),"DoSelectCityAtPlot requires one native Plot");
        lua_getglobal(L,"LuaTypes"); lua_getfield(L,-1,"Plot");
        bool valid=lua_rawequal(L,-1,-3)!=0; lua_pop(L,3);
        requireCore(valid,"DoSelectCityAtPlot requires the native Plot metatable");
        CvInterfacePtr<ICvPlot1> plot(core->context->GetScriptSystemUtility()->GetCvPlotInstance(L,1,false));
        requireCore(plot.get()!=NULL,"DoSelectCityAtPlot requires a live Plot"); plot->GetPosition(x,y);
    } catch(const std::exception& error) { coreError=error.what(); failed=true; }
    if(failed) return luaL_error(L,"%s",coreError.c_str());
    const char* reply=civ5core_ui_select_city_at_plot(bridgeHandle(L),x,y);
    if(!reply) return luaL_error(L,"%s",coreError.c_str());
    if(!strstr(reply,"\"status\":\"ok\"")) return luaL_error(L,"%s",reply);
    return 0;
}
int cl8InstallCitySelect(lua_State* L) {
    lua_getglobal(L,"UI"); if(!lua_istable(L,-1)) return luaL_error(L,"CL4 UI table missing");
    uiMethod(L,"DoSelectCityAtPlot",cl8SelectCityAtPlot); return 0;
}
}
extern "C" const char* civ5core_ui_select_city_at_plot(civ5core_handle id,int x,int y) {
    coreError.clear();
    try {
        checkLoaded(id,true);
        requireCore(!core->busy || (core->pendingDiplomacy && g.diplomacyFrom<0),"city selection refused during diplomacy or native execution");
        requireCore(core->engine.ui.clientUiEnabled && core->engine.ui.hudUiEnabled,"city selection requires CL4 and CL6 HUD UI");
        CvInterfacePtr<ICvMap1> map(core->context->GetMap());
        requireCore(x>=0 && x<map->GetGridWidth() && y>=0 && y<map->GetGridHeight(),"city selection plot outside map");
        CvInterfacePtr<ICvPlot1> plot(map->GetPlot(x,y));
        CvInterfacePtr<ICvCity1> city(plot->GetPlotCity()); requireCore(city.get()!=NULL,"city selection plot has no city");
        CvInterfacePtr<ICvGame1> game(core->context->GetGame());
        std::string wire="1 "+num(core->sequence+1)+" "+num(game->GetGameTurn())+" human_active "+num(core->player)
            +" "+num(city->GetID())+" city_select "+num(x)+" "+num(y)+" -";
        return civ5core_submit(id,wire.c_str());
    } catch(const std::exception& error) { coreError=error.what(); return NULL; }
}
extern "C" int civ5core_lua_install_city_select(civ5core_handle id,lua_State* L) {
    coreError.clear();
    try {
        checkClientLua(id,L); checkHudUi(id); requireCore(core->attached==L,"install city selection on the attached root");
        if(lua_cpcall(L,cl8InstallCitySelect,NULL)) {
            coreError=lua_tostring(L,-1)?lua_tostring(L,-1):"city selection registration failed"; lua_pop(L,1); return 0;
        }
        return 1;
    } catch(const std::exception& error) { coreError=error.what(); return 0; }
}
