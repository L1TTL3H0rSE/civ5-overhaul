namespace {
struct SelectionPush { ICvScriptSystemUtility1* scripts; ICvUnknown* object; int kind; };
int pushSelection(lua_State* L) {
    SelectionPush* call = (SelectionPush*)lua_touserdata(L, 1);
    if (call->kind == 0 || call->kind == 3) call->scripts->PushCvUnitInstance(L, (ICvUnit1*)call->object);
    else if (call->kind == 1) call->scripts->PushCvCityInstance(L, (ICvCity1*)call->object);
    else call->scripts->PushCvPlotInstance(L, (ICvPlot1*)call->object);
    return 1;
}
int pushSelected(civ5core_handle id, lua_State* L, int kind) {
    coreError.clear();
    try {
        // CL17: the head and last-selected units too (CityView exit listener, CityView.lua:2762-2764), UI selection reads like the city.
        // CL25 (item 2): the head unit also in the leader/reply window outside a response (the client's sv_snapshot.lua selection).
        bool leader = kind==0 && core && core->busy && core->turnFiber && core->pendingDiplomacy && GetCurrentFiber()==core->callerFiber
            && (g.diplomacyFrom>=0 || core->engine.replyPlayer>=0) && !core->engine.response.active;  // cl8Suspended() and the leader or reply window
        checkClientLua(id, L, (kind!=2 && cl9ChoiceWindow()) || leader);
        core->engine.ui.clientUiEnabled = true;
        ICvUnknown* object = NULL;
        if (kind == 0) {
            ICvUnit1* unit = core->engine.ui.GetHeadSelectedUnit();
            if (unit && unit->IsDelayedDeathExported()) { unit->Destroy(); unit = NULL; }
            object = unit;
        } else if (kind == 3) {
            ICvUnit1* unit = core->engine.ui.getLastSelectedUnit();
            if (unit && unit->IsDelayedDeathExported()) { unit->Destroy(); unit = NULL; }
            object = unit;
        } else if (kind == 1) object = core->engine.ui.getHeadSelectedCity();
        else object = core->engine.ui.getSelectionPlot();
        CvInterfacePtr<ICvUnknown> owned(object);
        SelectionPush call = {core->context->GetScriptSystemUtility(), object, kind};
        lua_pushcfunction(L, pushSelection); lua_pushlightuserdata(L, &call);
        if (lua_pcall(L, 1, 1, 0)) {
            coreError = lua_tostring(L, -1) ? lua_tostring(L, -1) : "native selection push failed";
            lua_pop(L, 1); return 0;
        }
        if(core->engine.choiceLuaEnabled) cl8WrapTypes(L);
        return 1;
    } catch (const std::exception& error) { coreError = error.what(); return 0; }
}
void checkUi(civ5core_handle id, bool pending=false) {
    checkLoaded(id,pending);
    requireCore(core->engine.ui.clientUiEnabled, "install CL4 UI before setting client input");
}
void checkPlayer(int player) {
    CvInterfacePtr<ICvGame1> game(core->context->GetGame());
    requireCore(player >= 0 && player < MAX_PLAYERS && player == game->GetActivePlayer(), "selection requires the active player");
    CvInterfacePtr<ICvPlayer1> owner(game->GetPlayer((PlayerTypes)player));
    requireCore(owner->IsHuman(), "selection requires an active human");
}
int uiHeadUnit(lua_State* L) {
    if (!civ5core_lua_push_head_unit(bridgeHandle(L), L)) return luaL_error(L, "%s", civ5core_last_error());
    return 1;
}
int uiLastUnit(lua_State* L) {
    if (!pushSelected(bridgeHandle(L), L, 3)) return luaL_error(L, "%s", civ5core_last_error());
    return 1;
}
int uiHeadCity(lua_State* L) {
    if (!civ5core_lua_push_head_city(bridgeHandle(L), L)) return luaL_error(L, "%s", civ5core_last_error());
    return 1;
}
int uiSelectionPlot(lua_State* L) {
    if (!civ5core_lua_push_selection_plot(bridgeHandle(L), L)) return luaL_error(L, "%s", civ5core_last_error());
    return 1;
}
enum UiQuery { SelectedUnitID, InterfaceMode, CityScreenUp, InterfaceModeValue };
int uiStateQuery(lua_State* L) {
    int value = 0, kind = (int)lua_tointeger(L, lua_upvalueindex(2));
    bool failed = false;
    try {
        // CL19: GetSelectedUnitID also in the returned choice (EUI UnitPanel ribbon, UnitPanel.lua:487, in the R129 frame).
        checkClientLua(bridgeHandle(L), L, (kind==CityScreenUp && core && core->pendingDiplomacy && g.diplomacyFrom<0)
            || ((kind==SelectedUnitID || kind==InterfaceMode) && core && cl15ChoiceIdle()));  // CL20: GetInterfaceMode (InGame.lua:926, Bombardment.lua:267)
        Cl4UserInterface& ui = core->engine.ui;
        if (kind == SelectedUnitID) { CvInterfacePtr<ICvUnit1> unit(ui.GetHeadSelectedUnit()); value = unit ? unit->GetID() : -1; }
        else if (kind == InterfaceMode) value = ui.getInterfaceMode();
        else if (kind == CityScreenUp) value = ui.isCityScreenUp();
        else value = ui.GetInterfaceModeValue();
    } catch (const std::exception& error) { coreError = error.what(); failed = true; }
    if (failed) return luaL_error(L, "%s", coreError.c_str());
    if (kind == CityScreenUp) lua_pushboolean(L, value); else lua_pushinteger(L, value);
    return 1;
}
int uiSelectUnit(lua_State* L) {
    int player = -1, unitID = -1;
    bool failed = false;
    bool staged = false;
    // Only the shared host's replacement selection has a qualified effect path. CL18: C5-SELECT-02 converts
    // argument 2 with Lua boolean conversion and defaults 3/4 (toggle, sound) to 0. The installed callers
    // pass the unit alone (CP ActionInfoPanel Actions.SelectUnit, EUI CityView exit listener 2766), i.e.
    // bClear false; this engine's selection list holds at most one unit, so that is the same replacement
    // (interim: group selection is not measured). Toggle and sound modes still refuse.
    if (luaL_optint(L, 3, 0) || luaL_optint(L, 4, 0))
        return luaL_error(L, "CL4 SelectUnit requires (unit[,clear],0,0); toggle/sound modes need player_v1 support");
    try {
        // CL18 (CL17 Q7): inside a returned-choice response the selection is staged and applied only after
        // the staged answer returns ok (as ClearSelectedCities), and only when no unit is head-selected.
        staged = cl9ChoiceWindow() && core->engine.choiceResponseActive;
        checkClientLua(bridgeHandle(L), L, staged);
        requireCore(lua_istable(L, 1) != 0, "SelectUnit requires a native Unit");
        requireCore(lua_getmetatable(L, 1) != 0, "SelectUnit requires a native Unit metatable");
        lua_getglobal(L, "LuaTypes"); lua_getfield(L, -1, "Unit");
        bool valid = lua_rawequal(L, -1, -3) != 0; lua_pop(L, 3);
        requireCore(valid, "SelectUnit requires the native Unit metatable");
        CvInterfacePtr<ICvUnit1> unit(core->context->GetScriptSystemUtility()->GetCvUnitInstance(L, 1, false));
        requireCore(unit.get() != NULL, "SelectUnit requires a live native Unit");
        player = unit->GetOwner(); unitID = unit->GetID();
        if (staged) {
            CvInterfacePtr<ICvUnit1> head(core->engine.ui.GetHeadSelectedUnit());
            requireCore(!head && player == core->player && !unit->IsDelayedDeathExported(),
                "CL18 SelectUnit inside a choice response requires no head unit and a live unit of the active human");
            core->engine.choiceSelectPlayer = player; core->engine.choiceSelectUnit = unitID;
        }
    } catch (const std::exception& error) {
        if (staged && core) core->engine.choiceResponseInvalid = true;
        coreError = error.what(); failed = true;
    }
    if (failed) return luaL_error(L, "%s", coreError.c_str());
    if (staged) return 0;
    // CL19 (C5P-SELECT-03): the exe forwards bClear unchanged; without it CvGame::selectUnit keeps the list (no ClearSelectionList).
    core->engine.ui.selectKeepList = lua_toboolean(L, 2) == 0;
    int selected = civ5core_ui_select_unit(bridgeHandle(L), player, unitID);
    core->engine.ui.selectKeepList = false;
    if (!selected) return luaL_error(L, "%s", civ5core_last_error());
    return 0;
}
int uiSetMode(lua_State* L) {
    lua_Number value = luaL_checknumber(L, 1);
    bool failed = false;
    if (!_finite(value) || value < 0 || value >= NUM_INTERFACEMODE_TYPES || value != (int)value)
        return luaL_error(L, "invalid interface mode");
    try {
        checkClientLua(bridgeHandle(L), L);
        core->engine.ui.setInterfaceMode((InterfaceModeTypes)(int)value);
    } catch (const std::exception& error) { coreError = error.what(); failed = true; }
    if (failed) return luaL_error(L, "%s", coreError.c_str());
    return 0;
}
// CL17: EUI CityView's exit listener (CityView.lua:2757, after the selection list's auto-close) clears the
// engine's selected city. Inside a returned mandatory-choice response it is staged and applied only when
// the staged answer is accepted; at the returned boundary it applies directly; other busy states refuse.
int uiClearSelectedCities(lua_State* L) {
    bool failed = false;
    try {
        checkClientLua(bridgeHandle(L), L, true);
        requireCore(lua_gettop(L) == 0, "ClearSelectedCities takes no arguments");
        if (core->engine.choiceResponseActive) core->engine.choiceClearCities = true;
        else {
            requireCore(!core->busy || cl15ChoiceIdle(), "CL17 ClearSelectedCities refused during native execution");
            core->engine.ui.clearSelectedCities();
        }
    } catch (const std::exception& error) {
        if (core && core->engine.choiceResponseActive) core->engine.choiceResponseInvalid = true;
        coreError = error.what(); failed = true;
    }
    if (failed) return luaL_error(L, "%s", coreError.c_str());
    return 0;
}
// CL20 (C5o Q11), CL21 (C6o Q1, C6O selection rules): UI.CanSelectionListWork / CanSelectionListFound are true iff
// at least one resolvable entry of the entire engine selection list answers ICvUnit1::CanWork / CanFound (VP:
// CvUnit::IsWork, WorkRate > 0 / CvUnit::isFound). List order, first true wins; an owner outside 0..63 or a stale unit
// ID resolves to no unit and is skipped; an empty or unresolved list is false. No movement, busy, current-plot or
// founding-legality test; Lua arguments are ignored (no arity check). This engine's selection list holds at most one
// entry (UserInterface::selectedPlayer/selectedUnit, see selectUnit), so the scan has length 0 or 1. Read-admission
// unchanged since CL20: idle and the returned choice (cl15ChoiceIdle).
int uiSelectionListCan(lua_State* L) {
    bool failed = false, value = false;
    try {
        checkClientLua(bridgeHandle(L), L, core && cl15ChoiceIdle());
        bool work = lua_toboolean(L, lua_upvalueindex(2)) != 0;
        Cl4UserInterface& ui = core->engine.ui;
        if (ui.selectedUnit >= 0 && ui.selectedPlayer >= 0 && ui.selectedPlayer <= 63) {   // the list's only entry
            CvInterfacePtr<ICvGame1> game(ui.ctx->GetGame());
            CvInterfacePtr<ICvPlayer1> player(game->GetPlayer((PlayerTypes)ui.selectedPlayer));
            CvInterfacePtr<ICvUnit1> unit(player ? player->GetUnit(ui.selectedUnit) : NULL);
            value = unit && (work ? unit->CanWork() : unit->CanFound());
        }
    } catch (const std::exception& error) { coreError = error.what(); failed = true; }
    if (failed) return luaL_error(L, "%s", coreError.c_str());
    lua_pushboolean(L, value); return 1;
}
void installUiState(lua_State* L) {
    const char* can[] = {"CanSelectionListFound", "CanSelectionListWork"};
    for (int i = 0; i < 2; ++i) {
        civ5core_handle* id = (civ5core_handle*)lua_newuserdata(L, sizeof(civ5core_handle)); *id = core->id;
        lua_pushboolean(L, i); lua_pushcclosure(L, uiSelectionListCan, 2); lua_setfield(L, -2, can[i]);
    }
    uiMethod(L, "GetHeadSelectedUnit", uiHeadUnit);
    uiMethod(L, "GetHeadSelectedCity", uiHeadCity);
    uiMethod(L, "GetSelectionPlot", uiSelectionPlot);
    uiMethod(L, "SelectUnit", uiSelectUnit);
    uiMethod(L, "SetInterfaceMode", uiSetMode);
    uiMethod(L, "ClearSelectedCities", uiClearSelectedCities);
    uiMethod(L, "GetLastSelectedUnit", uiLastUnit);
    const char* names[] = {"GetSelectedUnitID", "GetInterfaceMode", "IsCityScreenUp", "GetInterfaceModeValue"};
    for (int i = 0; i < 4; ++i) {
        civ5core_handle* id = (civ5core_handle*)lua_newuserdata(L, sizeof(civ5core_handle)); *id = core->id;
        lua_pushinteger(L, i); lua_pushcclosure(L, uiStateQuery, 2); lua_setfield(L, -2, names[i]);
    }
}
std::string readUiState() {
    Cl4UserInterface& ui = core->engine.ui;
    if (!ui.clientUiEnabled) return ",\"client_ui_enabled\":false";
    CvInterfacePtr<ICvUnit1> unit(ui.GetHeadSelectedUnit());
    CvInterfacePtr<ICvCity1> city(ui.getHeadSelectedCity());
    CvInterfacePtr<ICvPlot1> plot(ui.getSelectionPlot());
    return ",\"client_ui_enabled\":true,\"unit\":" + cl3events::unit(unit.get())
        + ",\"head_unit\":" + cl3events::unit(unit && !unit->IsDelayedDeathExported() ? unit.get() : NULL)
        + ",\"city\":" + cl3events::city(city.get()) + ",\"plot\":" + cl3events::plot(plot.get())
        + ",\"interface_mode\":" + num(ui.getInterfaceMode()) + ",\"interface_mode_value\":" + num(ui.GetInterfaceModeValue())
        + ",\"focused\":" + cl3events::boolean(ui.isFocused()) + ",\"focused_widget\":" + cl3events::boolean(ui.isFocusedWidget())
        + ",\"popup_up\":" + cl3events::boolean(ui.isPopupUp()) + ",\"city_screen_up\":" + cl3events::boolean(ui.isCityScreenUp())
        + ",\"alt\":" + cl3events::boolean(core->engine.altKey()) + ",\"shift\":" + cl3events::boolean(core->engine.shiftKey())
        + ",\"ctrl\":" + cl3events::boolean(core->engine.ctrlKey());
}
}

extern "C" int civ5core_lua_push_head_unit(civ5core_handle id, lua_State* L) { return pushSelected(id, L, 0); }
extern "C" int civ5core_lua_push_head_city(civ5core_handle id, lua_State* L) { return pushSelected(id, L, 1); }
extern "C" int civ5core_lua_push_selection_plot(civ5core_handle id, lua_State* L) { return pushSelected(id, L, 2); }

extern "C" int civ5core_ui_select_unit(civ5core_handle id, int player, int unitID) {
    coreError.clear();
    try {
        checkUi(id);
        if (player == -1 && unitID == -1) { core->engine.ui.ClearSelectionList(); return 1; }
        checkPlayer(player); requireCore(unitID >= 0, "invalid unit ID");
        CvInterfacePtr<ICvPlayer1> owner(CvInterfacePtr<ICvGame1>(core->context->GetGame())->GetPlayer((PlayerTypes)player));
        CvInterfacePtr<ICvUnit1> unit(owner->GetUnit(unitID));
        requireCore(unit && !unit->IsDelayedDeathExported(), "selected unit is absent or delayed-death");
        core->engine.ui.selectUnit(unit.get(), true, false, false);
        requireCore(g.status != "fail", g.errMsg.c_str());
        return 1;
    } catch (const std::exception& error) { coreError = error.what(); return 0; }
}
// CL18: one native frame of the exe's selection-cycle counter (ICvUserInterface2 get/set/change
// CycleSelectionCounter). The DLL sets the counter to ask for an automatic selection (CvPlayer.cpp:34053 at
// turn activation with nothing selected, CvGame.cpp:1035, CvUnit/CvUnitMission after moves). Interim
// contract (the exe is not inspected): the client calls this once per frame while the counter is positive;
// the frame that brings it to 0 calls ICvGame1::UpdateSelectionList (CvDllGame.cpp:500 ->
// CvGame::updateSelectionList), which returns at once unless the user's AutoUnitCycle option (passed here)
// is on, and otherwise cycles to CvMap::findUnit(0,0,active,ready) through CvGame::selectUnit. Idle only.
extern "C" const char* civ5core_ui_cycle_frame(civ5core_handle id, int auto_unit_cycle) {
    coreError.clear();
    try {
        checkUi(id);
        requireCore(auto_unit_cycle == 0 || auto_unit_cycle == 1, "AutoUnitCycle option must be 0 or 1");
        Cl4UserInterface& ui = core->engine.ui;
        int before = ui.cycle; bool updated = false, blocked = false, testEndTurn = false;
        CvInterfacePtr<ICvGame1> game(core->context->GetGame());
        if (ui.c5pStream) {
            // CL19 (C5P-SELECT-02): the exe's auto cycle runs only outside focus, the city screen, diplomacy/popups,
            // PLACE_UNIT mode and a city selection; a counter <= 0 runs UpdateTestEndTurn; setNoSelectionListCycle(true)
            // holds the counter; at 0 SetSelectedUnitRevealingNewPlots(false) precedes UpdateSelectionList, and a still
            // empty head with a busy unit re-arms 1. (The exe's event-queue predicate: the client calls with the queue drained.)
            blocked = ui.isFocused() || ui.isCityScreenUp() || ui.isDiploActive() || ui.isPopupUp() || ui.getInterfaceMode() == 15 || ui.isCitySelection();
            if (!blocked && ui.cycle <= 0) { game->UpdateTestEndTurn(); testEndTurn = true; requireCore(g.status != "fail", g.errMsg.c_str()); }
            else if (!blocked && !ui.noCycle && --ui.cycle == 0) {
                ui.SetSelectedUnitRevealingNewPlots(false);
                ui.autoUnitCycle = auto_unit_cycle;
                try { game->UpdateSelectionList(); } catch (...) { ui.autoUnitCycle = -1; throw; }
                ui.autoUnitCycle = -1; updated = true;
                requireCore(g.status != "fail", g.errMsg.c_str());
                CvInterfacePtr<ICvUnit1> head(ui.GetHeadSelectedUnit());
                CvInterfacePtr<ICvPlayer1> active(game->GetPlayer(game->GetActivePlayer()));
                if (!head && active->HasBusyUnit()) ui.setCycleSelectionCounter(1);
            }
        } else if (ui.cycle > 0 && --ui.cycle == 0) {
            ui.autoUnitCycle = auto_unit_cycle;
            try { game->UpdateSelectionList(); } catch (...) { ui.autoUnitCycle = -1; throw; }
            ui.autoUnitCycle = -1; updated = true;
            requireCore(g.status != "fail", g.errMsg.c_str());
        }
        CvInterfacePtr<ICvUnit1> unit(ui.GetHeadSelectedUnit());
        coreJson = "{\"counter_before\":" + num(before) + ",\"counter_after\":" + num(ui.cycle)
            + ",\"update_selection_list\":" + cl3events::boolean(updated) + ",\"auto_unit_cycle\":" + num(auto_unit_cycle)
            + ",\"blocked\":" + cl3events::boolean(blocked) + ",\"update_test_end_turn\":" + cl3events::boolean(testEndTurn)
            + ",\"head_unit\":" + cl3events::unit(unit.get()) + "}";
        return coreJson.c_str();
    } catch (const std::exception& error) { coreError = error.what(); return NULL; }
}
// CL19: opt in to the exe UI internals C5p established (lua_bridge_adapters.h c5pStream). From here the callback
// stream also carries the nested records those internals produce, and civ5core_ui_flush_dirty runs the exe's flush.
extern "C" int civ5core_ui_enable_c5p_stream(civ5core_handle id) {
    coreError.clear();
    try {
        checkUi(id, cl15ChoiceIdle());
        Cl4UserInterface& ui = core->engine.ui;
        if (!ui.c5pStream) { ui.c5pStream = true; ui.flushTurn = CvInterfacePtr<ICvGame1>(core->context->GetGame())->GetGameTurn(); }
        return 1;
    } catch (const std::exception& error) { coreError = error.what(); return 0; }
}
// CL19 (C5P-DIRTY-01/02/03, EXE-C5P-FLUSH): the dirty part of the exe's per-frame interface update. Handled bits are
// tested and cleared in the exe's order, one event each; bit 18 (dispatched immediately) clears 21 in the same pass;
// 31 and 33 are consumed natively (borders, plot data). Bit 12 is never flushed (setDirty posts ScoreDirty itself).
// When the game turn differs from the previous flush's, every still-set bit is dropped without an event.
// Returns {"paused","turn","turn_changed","look_at_selection_plot","events":[{"bit","event"}],"native":[],"suppressed":[],"dropped":[]}.
extern "C" const char* civ5core_ui_flush_dirty(civ5core_handle id) {
    coreError.clear();
    try {
        checkUi(id, cl15ChoiceIdle());
        Cl4UserInterface& ui = core->engine.ui;
        requireCore(ui.c5pStream, "civ5core_ui_flush_dirty requires civ5core_ui_enable_c5p_stream");
        CvInterfacePtr<ICvGame1> game(core->context->GetGame());
        if (game->IsPaused()) { coreJson = "{\"paused\":true}"; return coreJson.c_str(); }
        // C5P-SELECT-02: before the bits, a set SelectionCamera bit with the active player's turn active is the exe's
        // lookAtSelectionPlot(false), which clears it (a camera request of the client renderer).
        bool camera = false;
        if (ui.dirty[0]) {
            CvInterfacePtr<ICvPlayer1> active(game->GetPlayer(game->GetActivePlayer()));
            if (active->IsTurnActive()) { ui.dirty[0] = false; camera = true; }
        }
        static const int order[] = {31, 18, 21, 22, 19, 8, 11, 13, 24, 32, 33, 34, 35, 36};
        static const char* const names[] = {NULL, "SerialEventCityInfoDirty", "SerialEventCityScreenDirty",
            "SerialEventInfoPaneDirty", "SerialEventUnitInfoDirty", "SerialEventResearchDirty", "SerialEventGameDataDirty",
            "SerialEventTurnTimerDirty", "SerialEventCityHexHighlightDirty", "EventPoliciesDirty", NULL,
            "SerialEventEspionageScreenDirty", "SerialEventLeagueScreenDirty", "SerialEventGreatWorksScreenDirty"};
        std::string events, native, suppressed, dropped;
        for (unsigned i = 0; i < sizeof order / sizeof *order; ++i) {
            int bit = order[i];
            if (!ui.dirty[bit]) continue;
            ui.dirty[bit] = false;
            if (bit == 18 && ui.dirty[21]) { ui.dirty[21] = false; suppressed += (suppressed.empty() ? "" : ",") + num(21); }
            if (!names[i]) { native += (native.empty() ? "" : ",") + num(bit); continue; }
            events += std::string(events.empty() ? "" : ",") + "{\"bit\":" + num(bit) + ",\"event\":\"" + names[i] + "\"}";
        }
        int turn = game->GetGameTurn(); bool changed = turn != ui.flushTurn;
        if (changed)
            for (int bit = 0; bit < NUM_INTERFACE_DIRTY_BITS; ++bit)
                if (ui.dirty[bit]) { ui.dirty[bit] = false; dropped += (dropped.empty() ? "" : ",") + num(bit); }
        ui.flushTurn = turn;
        coreJson = "{\"paused\":false,\"turn\":" + num(turn) + ",\"turn_changed\":" + cl3events::boolean(changed)
            + ",\"look_at_selection_plot\":" + cl3events::boolean(camera)
            + ",\"events\":[" + events + "],\"native\":[" + native + "],\"suppressed\":[" + suppressed + "],\"dropped\":[" + dropped + "]}";
        return coreJson.c_str();
    } catch (const std::exception& error) { coreError = error.what(); return NULL; }
}
extern "C" int civ5core_ui_select_city(civ5core_handle id, int player, int cityID) {
    coreError.clear();
    try {
        checkUi(id);
        if (player == -1 && cityID == -1) { core->engine.ui.clearSelectedCities(); return 1; }
        checkPlayer(player); requireCore(cityID >= 0, "invalid city ID");
        CvInterfacePtr<ICvPlayer1> owner(CvInterfacePtr<ICvGame1>(core->context->GetGame())->GetPlayer((PlayerTypes)player));
        CvInterfacePtr<ICvCity1> city(owner->GetCity(cityID));
        requireCore(city.get() != NULL, "selected city is absent");
        core->engine.ui.selectCity(city.get(), false);
        return 1;
    } catch (const std::exception& error) { coreError = error.what(); return 0; }
}
extern "C" int civ5core_ui_select_plot(civ5core_handle id, int x, int y) {
    coreError.clear();
    try {
        checkUi(id);
        CvInterfacePtr<ICvMap1> map(core->context->GetMap());
        requireCore((x == -1 && y == -1) || (x >= 0 && x < map->GetGridWidth() && y >= 0 && y < map->GetGridHeight()), "selection plot out of bounds");
        core->engine.ui.plotX = x; core->engine.ui.plotY = y; core->engine.ui.explicitPlot = true;
        return 1;
    } catch (const std::exception& error) { coreError = error.what(); return 0; }
}
extern "C" const char* civ5core_ui_pathfinder_updates(civ5core_handle id, int x, int y) {
    coreError.clear();
    try {
        checkUi(id);
        CoreOperation operation;
        coreJson = "[]";
        CvInterfacePtr<ICvGame1> game(core->context->GetGame());
        int active = game->GetActivePlayer();
        if (active < 0 || active >= MAX_PLAYERS || core->engine.ui.selectedPlayer != active || g.diplomacyFrom >= 0) return coreJson.c_str();
        CvInterfacePtr<ICvPlayer1> player(game->GetPlayer((PlayerTypes)active));
        CvInterfacePtr<ICvUnit1> unit(core->engine.ui.GetHeadSelectedUnit());
        if (!player || !player->IsHuman() || !player->IsTurnActive() || !unit || unit->GetOwner() != active || unit->IsDelayedDeathExported()) return coreJson.c_str();
        CvInterfacePtr<ICvMap1> map(core->context->GetMap());
        if (x < 0 || y < 0 || x >= map->GetGridWidth() || y >= map->GetGridHeight()) return coreJson.c_str();
        CvInterfacePtr<ICvPlot1> from(map->GetPlot(unit->GetX(), unit->GetY())), to(map->GetPlot(x, y));
        if (!from || !to || !from->IsVisible(player->GetTeam(), false) || !to->IsVisible(player->GetTeam(), false)) return coreJson.c_str();
        bool same = unit->GetX() == x && unit->GetY() == y;
        if (!same) {
            if (!from->IsAdjacent(to.get())) return coreJson.c_str();
            // The same visible-information candidate and preflight used by an adjacent legal move offer.
            std::vector<PlayerMovePath> paths; std::string error;
            bool pathsRead = playerMovePaths(core->engine, active, unit->GetID(), paths, error);
            requireCore(pathsRead, error.c_str());
            Action action = {}; action.turn = game->GetGameTurn();
            action.player = active; action.unit = unit->GetID(); action.x = x; action.y = y;
            action.phase = "human_active"; action.type = "move"; action.checkpoint = "-";
            bool allowed = checkAction(core->context, core->engine, action, error, true, &paths);
            requireCore(g.errMsg.empty(), g.errMsg.c_str());
            if (!allowed) return coreJson.c_str();
        }
        CvInterfacePtr<ICvEnumerator> updates(core->context->TEMPCalculatePathFinderUpdates(unit.get(), x, y));
        requireCore(g.status != "fail", g.errMsg.c_str());
        if (!updates) return coreJson.c_str(); // SDK NULL means no path.
        std::string rows = "["; int count = 0;
        while (updates->MoveNext()) {
            CvInterfacePtr<ICvUnknown> current(updates->GetCurrent());
            requireCore(current.get() != NULL, "native pathfinder enumerator has no current row");
            CvInterfacePtr<ICvPathFinderUpdate1> row(current->QueryInterface<ICvPathFinderUpdate1>());
            requireCore(row.get() != NULL, "native pathfinder row interface missing");
            // shortcut: SDK flags=0 may route around hidden blockers; publish only the qualified direct segment.
            if (count > (same ? 0 : 1) || row->GetX() != (count ? x : unit->GetX()) || row->GetY() != (count ? y : unit->GetY())) return coreJson.c_str();
            rows += std::string(count++ ? "," : "") + "{\"x\":" + num(row->GetX()) + ",\"y\":" + num(row->GetY()) + ",\"turn\":" + num(row->GetTurnNumber()) + "}";
        }
        if (count == (same ? 1 : 2)) coreJson = rows + "]";
        return coreJson.c_str();
    } catch (const std::exception& error) { coreError = error.what(); return NULL; }
}
extern "C" int civ5core_ui_set_input(civ5core_handle id, const civ5core_ui_input* input) {
    coreError.clear();
    try {
        checkUi(id,cl15ChoiceIdle());
        requireCore(input && input->size == sizeof *input, "invalid UI input size");
        requireCore(input->interface_mode >= 0 && input->interface_mode < NUM_INTERFACEMODE_TYPES, "invalid interface mode");
        const int flags[] = {input->focused, input->focused_widget, input->popup_up, input->city_screen_up, input->alt, input->shift, input->ctrl};
        for (int i = 0; i < 7; ++i) requireCore(flags[i] == 0 || flags[i] == 1, "UI input booleans must be 0 or 1");
        Cl4UserInterface& ui = core->engine.ui;
        // A snapshot replay is not a repeated imperative toggle (CL19 setInterfaceMode).
        if (ui.getInterfaceMode() != (InterfaceModeTypes)input->interface_mode)
            ui.setInterfaceMode((InterfaceModeTypes)input->interface_mode);
        ui.modeValue = input->interface_mode_value;
        ui.focused = input->focused != 0; ui.focusedWidget = input->focused_widget != 0;
        ui.popupUp = input->popup_up != 0; ui.cityScreenUp = input->city_screen_up != 0;
        ui.alt = input->alt != 0; ui.shift = input->shift != 0; ui.ctrl = input->ctrl != 0;
        return 1;
    } catch (const std::exception& error) { coreError = error.what(); return 0; }
}
