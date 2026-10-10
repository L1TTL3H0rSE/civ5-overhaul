// Isolated projection scenario, included only in check_r6_details.py's generated host.
static bool r6DetailsScenario(ICvGameContext1* ctx, Engine& engine, std::string& err) {
    ICvPlayer1* player = CvInterfacePtr<ICvGame1>(ctx->GetGame())->GetPlayer((PlayerTypes)0);
    int it = 0; ICvCity1* city = player->FirstCity(&it);
    if (!city) { player->Destroy(); err = "R6 details scenario requires a founded city"; return false; }
    std::string lc = "Players[0]:GetCityByID(" + num(city->GetID()) + ")";
    city->Destroy(); player->Destroy();
    // Scenario inputs enter the real city/player APIs; never assign a display result or unhappiness cache.
    std::string code = "Teams[0]:Meet(1,false); Players[0]:ChangeWarWeariness(1,100000); "
        + lc + ":SetPopulation(40,true); " + lc + ":ChangeFood(7); ";
    Database::Results yields;
    if (!engine.db->Execute(yields, "SELECT ID FROM Yields ORDER BY ID")) { err = "R6 yield registry unavailable"; return false; }
    while (yields.Step()) code += lc + ":ChangeBaseYieldRateFromMisc(" + num(yields.GetInt(0)) + "," + num(100 + yields.GetInt(0)) + "); ";
    lua_State* L = engine.script.state(); int top = lua_gettop(L);
    bool ok = luaL_loadstring(L, code.c_str()) == 0 && lua_pcall(L, 0, 0, 0) == 0;
    if (!ok) err = std::string("R6 scenario native setup: ") + lua_tostring(L, -1);
    lua_settop(L, top); if (!ok) return false;
    engine.update(ctx->GetGame());
    int unhappy = -1;
    if (!readOnlyScalar(L, "Players[0]:GetUnhappiness()", unhappy) || unhappy <= 0) {
        err = "R6 scenario failed to produce native positive unhappiness"; return false;
    }
    if (!writeObservationFile("r6-scenario.json", "{\"setup_lua\":" + jstr(code) + ",\"native_unhappiness\":" + num(unhappy) + "}\n")) return false;
    return snapshot(ctx, "r6_nonzero");
}
