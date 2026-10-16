// Loaded-session getters only; menu setters remain outside this bridge.
namespace {
#define CL6_PREGAME_READERS(X) \
 X(GetCivilization, civilization(p), integer, true) \
 X(GetLeaderType, leaderHead(p), integer, true) \
 X(GetTeam, teamType(p), integer, true) \
 X(GetHandicap, handicap(p), integer, true) \
 X(GetCivilizationColor, playerColor(p), integer, true) \
 X(GetSlotClaim, slotClaim(p), integer, true) \
 X(GetSlotStatus, slotStatus(p), integer, true) \
 X(GetNickName, nicknameDisplayed(p).c_str(), text, true) \
 X(GetLeaderName, leaderName(p).c_str(), text, true) \
 X(GetLeaderKey, leaderKey(p).c_str(), text, true) \
 X(IsLeaderKeyAvailable, leaderKeyAvailable(p), boolean, true) \
 X(GetCivilizationDescription, civilizationDescription(p).c_str(), text, true) \
 X(GetCivilizationShortDescription, civilizationShortDescription(p).c_str(), text, true) \
 X(GetCivilizationAdjective, civilizationAdjective(p).c_str(), text, true) \
 X(GetCivilizationKey, civilizationKey(p).c_str(), text, true) \
 X(IsCivilizationKeyAvailable, civilizationKeyAvailable(p), boolean, true) \
 X(IsReady, isReady(p), boolean, true) \
 X(GetMultiplayerAIEnabled, multiplayerAIEnabled(), boolean, false) \
 X(GetMapScript, mapScriptName().c_str(), text, false) \
 X(GetLoadWBScenario, loadWBScenario(), boolean, false) \
 X(GetOverrideScenarioHandicap, overrideScenarioHandicap(), boolean, false) \
 X(IsRandomMapScript, randomMapScript(), boolean, false) \
 X(IsRandomWorldSize, randomWorldSize(), boolean, false) \
 X(GetGameSpeed, gameSpeed(), integer, false) \
 X(GetWorldSize, worldSize(), integer, false) \
 X(GetLoadFileName, loadFileName().c_str(), text, false) \
 X(GetMaxTurns, maxTurns(), integer, false) \
 X(GetEra, era(), integer, false) \
 X(GetNumMinorCivs, numMinorCivs(), integer, false) \
 X(IsPrivateGame, privateGame(), boolean, false) \
 X(GetPersistSettings, GetPersistSettings(), boolean, false) \
 X(CanReadyLocalPlayer, canReadyLocalPlayer(), boolean, false) \
 X(IsInternetGame, isInternetGame(), boolean, false) \
 X(IsMultiplayerGame, isNetworkMultiplayerGame(), boolean, false) \
 X(IsHotSeatGame, isHotSeatGame(), boolean, false) \
 X(GetGameType, gameType(), integer, false) \
 X(GetQuickCombat, quickCombat(), boolean, false) \
 X(GetQuickMovement, quickMovement(), boolean, false) \
 X(GameStarted, gameStarted(), boolean, false) \
 X(GetMapSeed, mapRandomSeed(), number, false) \
 X(GetSyncSeed, syncRandomSeed(), number, false) \
 X(GetTurnTimer, turnTimer(), integer, false) \
 X(GetEndTurnTimerLength, endTurnTimerLength(), number, false)

enum PgQuery {
#define PG_ENUM(name, member, type, slot) PG_##name,
    CL6_PREGAME_READERS(PG_ENUM)
#undef PG_ENUM
    PG_GetGameOption, PG_GetMapOption, PG_GetPitbossTurnTime, PG_IsVictory
};
bool cl10PregameRead(PgQuery query) {
    // Exact selected-source closure in host/cl10_probe/audit.md, not a Get/Is rule.
    switch(query) {
    case PG_GetCivilization: case PG_GetCivilizationColor:
    case PG_GetCivilizationShortDescription: case PG_GetGameSpeed:
    case PG_GetLeaderName: case PG_IsInternetGame:
    case PG_IsMultiplayerGame: case PG_IsVictory: return true;
    default: return false;
    }
}
int pregameQuery(lua_State* L) {
    int kind = (int)lua_tointeger(L, lua_upvalueindex(2));
    int integer = 0, type = 'i'; bool boolean = false, failed = false, found = true;
    double number = 0; std::string text;
    bool usesSlot = false;
    switch (kind) {
#define PG_SLOT(name, member, type, slot) case PG_##name: usesSlot = slot; break;
        CL6_PREGAME_READERS(PG_SLOT)
#undef PG_SLOT
    }
    int player = usesSlot ? lua_tointeger(L, 1) : 0;
    bool numericOption = kind == PG_GetGameOption && lua_isnumber(L, 1);
    int option = numericOption ? lua_tointeger(L, 1) : 0;
    const char* key = (kind == PG_GetMapOption || (kind == PG_GetGameOption && !numericOption)) ? luaL_checkstring(L, 1) : NULL;
    try {
        checkClientLua(bridgeHandle(L), L, cl10PregameRead((PgQuery)kind));
        requireCore(!usesSlot || (player >= 0 && player < MAX_PLAYERS), "PreGame slot outside loaded player domain");
        PlayerTypes p = (PlayerTypes)player;
        CvInterfacePtr<ICvPreGame1> pre(core->context->GetPreGame());
        requireCore(pre.get() != NULL, "loaded PreGame interface unavailable");
        switch (kind) {
#define PG_READ(name, member, field, slot) case PG_##name: field = pre->member; type = #field[0]; break;
            CL6_PREGAME_READERS(PG_READ)
#undef PG_READ
        case PG_IsVictory: {
            int victory=lua_tointeger(L,1);
            requireCore(lua_gettop(L)==1 && lua_type(L,1)==LUA_TNUMBER && lua_tonumber(L,1)==victory
                && victory>=0 && victory<core->context->GetNumVictoryInfos(),"PreGame victory outside loaded registry");
            boolean=pre->isVictory((VictoryTypes)victory); type='b'; break;
        }
        case PG_GetGameOption:
            if (numericOption) {
                requireCore(option >= 0 && option < core->context->GetNumGameOptionInfos(), "PreGame option enum outside loaded registry");
                found = pre->GetGameOption((GameOptionTypes)option, integer);
            } else found = pre->GetGameOption(key, integer);
            break;
        case PG_GetMapOption: found = pre->GetMapOption(key, integer); break;
        case PG_GetPitbossTurnTime: {
            // CvDllPreGame::QueryInterface aliases this non-refcounted object; release only pre.
            ICvPreGame2* extended = (ICvPreGame2*)pre->QueryInterface(ICvPreGame2::GetInterfaceId());
            found = extended != NULL;
            if (found) integer = extended->pitBossTurnTime();
            break;
        }
        default: throw std::runtime_error("unknown PreGame query");
        }
    } catch (const std::exception& error) { coreError = error.what(); failed = true; }
    if (failed) return luaL_error(L, "%s", coreError.c_str());
    if (!found) return 0;
    if (type == 't') lua_pushlstring(L, text.data(), text.size());
    else if (type == 'b') lua_pushboolean(L, boolean);
    else if (type == 'n') lua_pushnumber(L, number);
    else lua_pushinteger(L, integer);
    return 1;
}
void pregameMethod(lua_State* L, const char* name, PgQuery query) {
    civ5core_handle* id = (civ5core_handle*)lua_newuserdata(L, sizeof *id); *id = core->id;
    lua_pushinteger(L, query); lua_pushcclosure(L, pregameQuery, 2); lua_setfield(L, -2, name);
}
int installPregame(lua_State* L) {
    lua_getglobal(L, "PreGame");
    if (lua_isnil(L, -1)) { lua_pop(L, 1); lua_newtable(L); lua_pushvalue(L, -1); lua_setglobal(L, "PreGame"); }
    if (!lua_istable(L, -1)) return luaL_error(L, "PreGame root must be a table or absent");
#define PG_INSTALL(name, member, type, slot) pregameMethod(L, #name, PG_##name);
    CL6_PREGAME_READERS(PG_INSTALL)
#undef PG_INSTALL
    pregameMethod(L, "GetGameOption", PG_GetGameOption);
    pregameMethod(L, "GetMapOption", PG_GetMapOption);
    pregameMethod(L, "GetPitbossTurnTime", PG_GetPitbossTurnTime);
    pregameMethod(L, "IsVictory", PG_IsVictory);
    return 0;
}
std::string pregameOptions(ICvPreGame1* pre, bool map) {
    unsigned count = map ? pre->GetMapOptionCount() : pre->GetGameOptionCount();
    std::string result = "[";
    for (unsigned i = 0; i < count; ++i) {
        char name[1024] = {}; int value = 0;
        bool found = map ? pre->GetMapOption(i, name, sizeof name, value) : pre->GetGameOption(i, name, sizeof name, value);
        requireCore(found && memchr(name, 0, sizeof name), "PreGame option enumeration failed");
        if (i) result += ",";
        result += "{\"index\":" + num(i) + ",\"name\":" + jstr(name) + ",\"value\":" + num(value) + "}";
    }
    return result + "]";
}
std::string pregameVictories(ICvPreGame1* pre) {
    std::string result="[";
    for(int i=0;i<core->context->GetNumVictoryInfos();++i)
        result+=std::string(i?",":"")+"{\"index\":"+num(i)+",\"enabled\":"+cl3events::boolean(pre->isVictory((VictoryTypes)i))+"}";
    return result+"]";
}
}

extern "C" int civ5core_lua_install_pregame(civ5core_handle id, lua_State* L) {
    coreError.clear();
    try {
        checkClientLua(id, L); requireCore(core->attached == L, "install PreGame on the attached root");
        CvInterfacePtr<ICvPreGame1> pre(core->context->GetPreGame());
        requireCore(pre.get() != NULL, "loaded PreGame interface unavailable");
        if (lua_cpcall(L, installPregame, NULL)) {
            coreError = lua_tostring(L, -1) ? lua_tostring(L, -1) : "PreGame installation failed";
            lua_pop(L, 1); return 0;
        }
        return 1;
    } catch (const std::exception& error) { coreError = error.what(); return 0; }
}

extern "C" const char* civ5core_pregame(civ5core_handle id) {
    coreError.clear();
    try {
        checkLoaded(id);
        CvInterfacePtr<ICvPreGame1> pre(core->context->GetPreGame());
        requireCore(pre.get() != NULL, "loaded PreGame interface unavailable");
        // CvDllPreGame::QueryInterface aliases this non-refcounted object; release only pre.
        ICvPreGame2* extended = (ICvPreGame2*)pre->QueryInterface(ICvPreGame2::GetInterfaceId());
        coreJson = "{\"available\":true,\"extension_available\":" + cl3events::boolean(extended != NULL)
            + ",\"pitboss_turn_time\":" + (extended ? num(extended->pitBossTurnTime()) : "null")
            + ",\"active_player\":" + num(pre->activePlayer()) + ",\"game_turn\":" + num(pre->gameTurn())
            + ",\"map_seed\":" + cl3events::integer(pre->mapRandomSeed()) + ",\"sync_seed\":" + cl3events::integer(pre->syncRandomSeed())
            + ",\"map_script\":" + jstr(pre->mapScriptName().c_str()) + ",\"game_type\":" + num(pre->gameType())
            + ",\"multiplayer\":" + cl3events::boolean(pre->isNetworkMultiplayerGame())
            + ",\"hotseat\":" + cl3events::boolean(pre->isHotSeatGame()) + ",\"internet\":" + cl3events::boolean(pre->isInternetGame())
            + ",\"game_started\":" + cl3events::boolean(pre->gameStarted()) + ",\"turn_timer\":" + num(pre->turnTimer())
            + ",\"end_turn_timer_length\":" + num(pre->endTurnTimerLength())
            + ",\"game_options\":" + pregameOptions(pre.get(), false) + ",\"map_options\":" + pregameOptions(pre.get(), true)
            + ",\"victories\":" + pregameVictories(pre.get())
            + ",\"slots\":[";
        for (int i = 0; i < MAX_PLAYERS; ++i) {
            PlayerTypes p = (PlayerTypes)i;
            if (i) coreJson += ",";
            coreJson += "{\"player\":" + num(i) + ",\"claim\":" + num(pre->slotClaim(p)) + ",\"status\":" + num(pre->slotStatus(p))
                + ",\"nickname\":" + jstr(pre->nickname(p).c_str()) + ",\"nickname_displayed\":" + jstr(pre->nicknameDisplayed(p).c_str())
                + ",\"civilization\":" + num(pre->civilization(p)) + ",\"leader\":" + num(pre->leaderHead(p)) + ",\"team\":" + num(pre->teamType(p))
                + ",\"human\":" + cl3events::boolean(pre->isHuman(p)) + ",\"playable\":" + cl3events::boolean(pre->isPlayable(p))
                + ",\"ready\":" + cl3events::boolean(pre->isReady(p)) + "}";
        }
        coreJson += "]}";
        return coreJson.c_str();
    } catch (const std::exception& error) { coreError = error.what(); return NULL; }
}
#undef CL6_PREGAME_READERS
