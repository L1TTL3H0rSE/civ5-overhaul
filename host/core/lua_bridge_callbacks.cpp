namespace {
CvInterfacePtr<ICvPlayer1> notificationPlayer() {
    CvInterfacePtr<ICvGame1> game(core->context->GetGame());
    checkPlayer(game->GetActivePlayer());
    return CvInterfacePtr<ICvPlayer1>(game->GetPlayer(game->GetActivePlayer()));
}
int uiRebroadcast(lua_State* L) {
    if (!civ5core_ui_rebroadcast_notifications(bridgeHandle(L))) return luaL_error(L, "%s", civ5core_last_error());
    return 0;
}
int uiMinimap(lua_State* L) {
    if (!civ5core_ui_request_minimap(bridgeHandle(L))) return luaL_error(L, "%s", civ5core_last_error());
    return 0;
}
int uiNotificationAction(lua_State* L) {
    luaL_checkinteger(L, 1);
    return luaL_error(L, "CL4 notification activation/dismissal requires a shared player_v1 entry point (R12 dependency)");
}
void installUiCallbacks(lua_State* L) {
    uiMethod(L, "RebroadcastNotifications", uiRebroadcast);
    uiMethod(L, "RequestMinimapBroadcast", uiMinimap);
    uiMethod(L, "ActivateNotification", uiNotificationAction);
    uiMethod(L, "RemoveNotification", uiNotificationAction);
}
int pushNotification(lua_State* L) {
    const Cl4Notification& row = *(const Cl4Notification*)lua_touserdata(L, 1);
    lua_pushnumber(L, row.id); lua_pushnumber(L, row.type);
    lua_pushlstring(L, row.text.data(), row.text.size()); lua_pushlstring(L, row.summary.data(), row.summary.size());
    lua_pushnumber(L, row.data); lua_pushnumber(L, row.extra); lua_pushnumber(L, row.player);
    return 7;
}
}

extern "C" const char* civ5core_ui_drain_callbacks(civ5core_handle id) {
    coreError.clear();
    try {
        requireCore(core && id && core->id == id, "invalid or closed core handle");
        requireCore(core->thread == GetCurrentThreadId(), "core must be used on its opening thread");
        core->engine.ui.enableCallbacks();
        coreJson = core->engine.ui.callbacks->drain();
        return coreJson.c_str();
    } catch (const std::exception& error) { coreError = error.what(); return NULL; }
}
extern "C" const char* civ5core_ui_notifications(civ5core_handle id) {
    coreError.clear();
    try {
        checkUi(id,cl15ChoiceIdle());
        int player = CvInterfacePtr<ICvGame1>(core->context->GetGame())->GetActivePlayer();
        coreJson = "{\"source\":\"native_callback_cache\",\"player\":" + num(player)
            + ",\"native_updates\":" + num(core->engine.ui.notificationUpdates) + ",\"items\":[";
        bool first = true;
        const std::map<std::pair<int, int>, Cl4Notification>& rows = core->engine.ui.notifications;
        for (std::map<std::pair<int, int>, Cl4Notification>::const_iterator it = rows.begin(); it != rows.end(); ++it) {
            if (it->second.player != player) continue;
            coreJson += (first ? "" : ",") + it->second.json(); first = false;
        }
        coreJson += "]}";
        return coreJson.c_str();
    } catch (const std::exception& error) { coreError = error.what(); return NULL; }
}
extern "C" int civ5core_ui_rebroadcast_notifications(civ5core_handle id) {
    coreError.clear();
    try {
        checkUi(id,cl15ChoiceIdle()); CvInterfacePtr<ICvPlayer1> player(notificationPlayer());
        player->RebroadcastNotifications(); return 1;
    } catch (const std::exception& error) { coreError = error.what(); return 0; }
}
extern "C" int civ5core_ui_update_notifications(civ5core_handle id) {
    coreError.clear();
    bool entered = false;
    try {
        checkUi(id,cl15ChoiceIdle()); CvInterfacePtr<ICvPlayer1> player(notificationPlayer());
        typedef void (*Update)(int);
        Update update = (Update)GetProcAddress(core->module, "Civ5CL4UpdateNotifications");
        requireCore(update != NULL, "CL4 native notification export missing; use the matching DLL bundle");
        CoreOperation operation; entered = true;
        update(CvInterfacePtr<ICvGame1>(core->context->GetGame())->GetActivePlayer());
        requireCore(g.status != "fail", g.errMsg.c_str());
        std::string boundary = "ui_notifications_" + num(++core->engine.ui.notificationUpdates);
        if (!core->uiIdleAuditDeferred)
            requireCore(snapshot(core->context, boundary.c_str()), "notification update audit failed");
        requireCore(g.errMsg.empty(), g.errMsg.c_str());
        if (!core->uiIdleAuditDeferred) core->boundary = boundary;
        return 1;
    } catch (const std::exception& error) { if (entered) core->failed = true; coreError = error.what(); return 0; }
}
extern "C" int civ5core_notification_can_dismiss(civ5core_handle id, int lookup) {
    coreError.clear();
    try {
        checkUi(id,cl15ChoiceIdle()); requireCore(lookup >= 0, "notification lookup ID must be nonnegative");
        CvInterfacePtr<ICvPlayer1> player(notificationPlayer());
        return player->MayUserDismissNotification(lookup) ? 1 : 0;
    } catch (const std::exception& error) { coreError = error.what(); return -1; }
}
extern "C" int civ5core_lua_push_notification(civ5core_handle id, lua_State* L, int lookup) {
    coreError.clear();
    try {
        checkClientLua(id, L, cl15ChoiceIdle()); checkUi(id,cl15ChoiceIdle());
        int player = CvInterfacePtr<ICvGame1>(core->context->GetGame())->GetActivePlayer();
        const std::map<std::pair<int, int>, Cl4Notification>& rows = core->engine.ui.notifications;
        std::map<std::pair<int, int>, Cl4Notification>::const_iterator it = rows.find(std::make_pair(player, lookup));
        requireCore(it != rows.end(), "no current native notification callback for that lookup ID");
        lua_pushcfunction(L, pushNotification); lua_pushlightuserdata(L, (void*)&it->second);
        if (lua_pcall(L, 1, 7, 0)) {
            coreError = lua_tostring(L, -1) ? lua_tostring(L, -1) : "notification push failed";
            lua_pop(L, 1); return 0;
        }
        return 7;
    } catch (const std::exception& error) { coreError = error.what(); return 0; }
}
extern "C" const char* civ5core_ui_request_minimap(civ5core_handle id) {
    coreError.clear();
    try {
        checkUi(id);
        CvInterfacePtr<ICvMap1> map(core->context->GetMap());
        coreJson = "{\"status\":\"pending_renderer\",\"map_width_cells\":" + num(map->GetGridWidth())
            + ",\"map_height_cells\":" + num(map->GetGridHeight())
            + ",\"texture_handle\":null,\"texture_width\":null,\"texture_height\":null,\"padding_x\":null}";
        cl3events::Event event("ui", "CL4.RequestMinimapBroadcast");
        event.arg("metadata", "CL4 renderer request", coreJson); event.emit();
        return coreJson.c_str();
    } catch (const std::exception& error) { coreError = error.what(); return NULL; }
}
