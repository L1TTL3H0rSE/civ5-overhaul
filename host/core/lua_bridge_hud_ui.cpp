namespace {
void checkHudUi(civ5core_handle id, bool pending=false) {
    checkUi(id,pending);
    requireCore(core->engine.ui.hudUiEnabled, "install CL6 HUD UI before using its state");
}
int hudCityScreen(lua_State* L) {
    if (!lua_isboolean(L, 1)) return luaL_error(L, "SetCityScreenUp requires a boolean");
    if (!civ5core_ui_set_city_screen(bridgeHandle(L), lua_toboolean(L, 1)))
        return luaL_error(L, "%s", civ5core_last_error());
    return 0;
}
int hudSemaphore(lua_State* L) {
    bool failed = false;
    try {
        checkClientLua(bridgeHandle(L), L,cl9ChoiceWindow()); checkHudUi(bridgeHandle(L),cl9ChoiceWindow());
        Cl4UserInterface& ui = core->engine.ui;
        CvInterfacePtr<ICvGame1> game(core->context->GetGame());
        if (lua_toboolean(L, lua_upvalueindex(2))) {
            requireCore(ui.popupSemaphore < INT_MAX, "popup semaphore overflow");
            game->EndTurnTimerSemaphoreIncrement(); ++ui.popupSemaphore;
        } else {
            game->EndTurnTimerSemaphoreDecrement();
            if (ui.popupSemaphore) --ui.popupSemaphore;
        }
    } catch (const std::exception& error) { coreError = error.what(); failed = true; }
    if (failed) return luaL_error(L, "%s", coreError.c_str());
    return 0;
}
int hudPopup(lua_State* L) {
    bool value = false, failed = false;
    try {
        // CL16: also inside an AI-progress callback (the TopPanel per-frame update reads this client flag).
        bool progress = core && core->engine.progressExecuting && !core->engine.hooks.executing;
        checkClientLua(bridgeHandle(L), L,cl9ChoiceWindow() || progress);
        if (progress) { checkLoaded(bridgeHandle(L),false,true); requireCore(core->engine.ui.clientUiEnabled && core->engine.ui.hudUiEnabled, "install CL6 HUD UI before using its state"); }
        else checkHudUi(bridgeHandle(L),cl9ChoiceWindow());
        value = core->engine.ui.isPopupUp();
    } catch (const std::exception& error) { coreError = error.what(); failed = true; }
    if (failed) return luaL_error(L, "%s", coreError.c_str());
    lua_pushboolean(L, value); return 1;
}
int installHudUi(lua_State* L) {
    lua_getglobal(L, "UI");
    if (!lua_istable(L, -1)) return luaL_error(L, "CL6 requires the existing UI table");
    uiMethod(L, "SetCityScreenUp", hudCityScreen);
    uiMethod(L, "IsPopupUp", hudPopup);
    const char* names[] = {"decTurnTimerSemaphore", "incTurnTimerSemaphore"};
    for (int i = 0; i < 2; ++i) {
        civ5core_handle* id = (civ5core_handle*)lua_newuserdata(L, sizeof(civ5core_handle)); *id = core->id;
        lua_pushboolean(L, i); lua_pushcclosure(L, hudSemaphore, 2); lua_setfield(L, -2, names[i]);
    }
    return 0;
}
}

extern "C" int civ5core_lua_install_hud_ui(civ5core_handle id, lua_State* L) {
    coreError.clear();
    try {
        checkClientLua(id, L); checkUi(id);
        requireCore(core->attached == L, "install CL6 HUD UI on the attached root");
        requireCore(core->engine.ui.hudUiEnabled || (!core->engine.ui.cityScreenUp && !core->engine.ui.popupUp),
            "install CL6 HUD UI before setting city/popup input flags");
        if (lua_cpcall(L, installHudUi, NULL)) {
            coreError = lua_tostring(L, -1) ? lua_tostring(L, -1) : "CL6 HUD UI registration failed";
            lua_pop(L, 1); return 0;
        }
        core->engine.ui.hudUiEnabled = true; return 1;
    } catch (const std::exception& error) { coreError = error.what(); return 0; }
}
extern "C" int civ5core_ui_set_city_screen(civ5core_handle id, int up) {
    coreError.clear();
    try {
        checkHudUi(id,cl9ChoiceWindow()); requireCore(up == 0 || up == 1, "city screen flag must be 0 or 1");
        CvInterfacePtr<ICvGame1> game(core->context->GetGame());
        if (game->IsCityScreenBlocked()) return 2;
        Cl4UserInterface& ui = core->engine.ui;
        if (ui.cityScreenUp != (up != 0)) {
            if (up) game->EndTurnTimerSemaphoreIncrement(); else game->EndTurnTimerSemaphoreDecrement();
            ui.cityScreenUp = up != 0;
            cl3events::Event event("ui", "CL6.CityScreenChanged");
            event.arg("up", "bool", cl3events::boolean(ui.cityScreenUp)); event.emit();
        }
        ui.updateCityScreen(NULL); return 1;
    } catch (const std::exception& error) { coreError = error.what(); return 0; }
}
extern "C" const char* civ5core_hud_ui(civ5core_handle id) {
    coreError.clear();
    try {
        checkHudUi(id,cl15ChoiceIdle());
        Cl4UserInterface& ui = core->engine.ui;
        CvInterfacePtr<ICvGame1> game(core->context->GetGame());
        coreJson = "{\"city_screen_blocked\":" + cl3events::boolean(game->IsCityScreenBlocked())
            + ",\"city_screen_up\":" + cl3events::boolean(ui.cityScreenUp)
            + ",\"popup_semaphore\":" + num(ui.popupSemaphore)
            + ",\"popup_up\":" + cl3events::boolean(ui.isPopupUp()) + ",\"dirty_bits\":[";
        for (int i = 0; i < NUM_INTERFACE_DIRTY_BITS; ++i)
            coreJson += (i ? "," : "") + cl3events::boolean(ui.dirty[i]);
        coreJson += "]}"; return coreJson.c_str();
    } catch (const std::exception& error) { coreError = error.what(); return NULL; }
}
