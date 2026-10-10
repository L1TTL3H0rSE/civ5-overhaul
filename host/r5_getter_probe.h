// Test-only: included by check_r5_native.py's generated host, never by the shipped host.
static bool r5ReadGetters(ICvGameContext1* ctx, lua_State* L, Database::Connection* db, const char* checkpoint) {
    ICvPlayer1* player = CvInterfacePtr<ICvGame1>(ctx->GetGame())->GetPlayer((PlayerTypes)0);
    std::string out = "["; bool first = true, valid = true;
    struct Row {
        static void add(std::string& out, bool& first, const std::string& path, const std::string& getter, const std::string& value) {
            out += std::string(first ? "" : ",") + "{\"path\":" + jstr(path) + ",\"getter\":" + jstr(getter) + ",\"value\":" + value + "}";
            first = false;
        }
    };
    const char* economy[] = { "treasury100", "gross_income100", "expenses", "net_income100", "happiness", "unhappiness", "excess_happiness" };
    const char* getters[] = { "GetGoldTimes100()", "CalculateGrossGoldTimes100()", "CalculateInflatedCosts()", "CalculateGoldRateTimes100()", "GetHappiness()", "GetUnhappiness()", "GetExcessHappiness()" };
    for (int k = 0; k < 7; ++k) {
        int value = -1; std::string expression = std::string("Players[0]:") + getters[k];
        valid = readOnlyScalar(L, expression, value) && valid;
        Row::add(out, first, std::string("economy/") + economy[k], expression, num(value));
    }
    int it = 0;
    for (ICvUnit1* u = player->FirstUnit(&it); u; u = player->NextUnit(&it)) {
        std::string path = "units/" + num(u->GetID()) + "/", expression = "Players[0]:GetUnitByID(" + num(u->GetID()) + ")";
        int activity = -1, automated = -1;
        valid = readOnlyScalar(L, expression + ":GetActivityType()", activity) && valid;
        valid = readOnlyScalar(L, expression + ":IsAutomated()", automated) && valid;
        Row::add(out, first, path + "activity", expression + ":GetActivityType()", num(activity));
        Row::add(out, first, path + "automated", expression + ":IsAutomated()", automated ? "true" : "false");
        ICvMissionData1* m = u->GetHeadMissionData();
        if (!m) Row::add(out, first, path + "mission", "ICvUnit1::GetHeadMissionData", "null");
        else {
            const char* names[] = { "type", "data1", "data2", "flags", "push_turn" };
            const char* methods[] = { "GetMissionType", "GetData1", "GetData2", "GetFlags", "GetPushTurn" };
            int values[] = { m->GetMissionType(), m->GetData1(), m->GetData2(), m->GetFlags(), m->GetPushTurn() };
            for (int k = 0; k < 5; ++k) Row::add(out, first, path + "mission/" + names[k], std::string("ICvMissionData1::") + methods[k], num(values[k]));
            m->Destroy();
        }
        u->Destroy();
    }
    for (ICvCity1* c = player->FirstCity(&it); c; c = player->NextCity(&it)) {
        std::string path = "cities/" + num(c->GetID()) + "/", expression = "Players[0]:GetCityByID(" + num(c->GetID()) + ")";
        const char* names[] = { "food100", "growth_threshold", "growth_turns" };
        const char* methods[] = { "GetFoodTimes100()", "GrowthThreshold()", "GetFoodTurnsLeft()" };
        for (int k = 0; k < 3; ++k) {
            int value = -1; valid = readOnlyScalar(L, expression + ":" + methods[k], value) && valid;
            Row::add(out, first, path + names[k], expression + ":" + methods[k], num(value));
        }
        Database::Results yields;
        valid = db->Execute(yields, "SELECT ID,Type FROM Yields ORDER BY ID") && valid;
        while (yields.Step()) {
            int value = -1; std::string getter = expression + ":GetYieldRateTimes100(" + num(yields.GetInt(0)) + ")";
            valid = readOnlyScalar(L, getter, value) && valid;
            Row::add(out, first, path + "yields/" + yields.GetText(1), getter, num(value));
        }
        c->Destroy();
    }
    int team = player->GetTeam(); player->Destroy();
    ICvMap1* map = ctx->GetMap();
    for (int i = 0; i < map->NumPlots(); ++i) {
        ICvPlot1* p = map->GetPlotByIndex(i);
        int x, y; p->GetPosition(x, y);
        std::string plot = "Map.GetPlot(" + num(x) + "," + num(y) + ")";
        int visible = -1; valid = readOnlyScalar(L, plot + ":IsVisible(" + num(team) + ",false)", visible) && valid;
        if (visible) {
            const char* names[] = { "terrain", "feature", "resource", "improvement" };
            const char* tables[] = { "Terrains", "Features", "Resources", "Improvements" };
            std::string methods[] = { "GetTerrainType()", "GetFeatureType()", "GetResourceType(" + num(team) + ")", "GetRevealedImprovementType(" + num(team) + ",false)" };
            for (int k = 0; k < 4; ++k) {
                int id = -1; valid = readOnlyScalar(L, plot + ":" + methods[k], id) && valid;
                std::string symbol = "null";
                if (id >= 0) {
                    Database::Results row;
                    std::string sql = std::string("SELECT Type FROM ") + tables[k] + " WHERE ID=" + num(id);
                    if (!db->Execute(row, sql.c_str()) || !row.Step()) valid = false;
                    else symbol = jstr(row.GetText(0));
                }
                Row::add(out, first, "plots/" + num(x) + "," + num(y) + "/" + names[k], plot + ":" + methods[k] + " + matched DB registry", symbol);
            }
        }
        p->Destroy();
    }
    map->Destroy();
    if (!valid) { fail("R5 independent native getter unavailable"); return false; }
    return writeObservationFile("getters_" + std::string(checkpoint) + ".json", out + "]\n");
}

static bool r5AutomateWorker(ICvGameContext1* ctx, Engine& engine, std::string& err) {
    ICvPlayer1* player = CvInterfacePtr<ICvGame1>(ctx->GetGame())->GetPlayer((PlayerTypes)0);
    int it = 0, id = -1;
    for (ICvUnit1* u = player->FirstUnit(&it); u; u = player->NextUnit(&it)) {
        if (u->GetUnitType() == infoType(ctx, "UNIT_WORKER")) id = u->GetID();
        u->Destroy();
    }
    player->Destroy();
    if (id < 0) { err = "native getter scenario did not train a Worker"; return false; }
    int allowed;
    if (!readOnlyScalar(engine.script.state(), "Players[0]:GetUnitByID(" + num(id) + "):CanAutomate(0)", allowed) || !allowed) {
        err = "native automation preflight refused"; return false;
    }
    ctx->GetNetMessageHandler()->ResponseDoCommand((PlayerTypes)0, id, COMMAND_AUTOMATE, AUTOMATE_BUILD, -1, false);
    engine.update(ctx->GetGame());
    if (!snapshot(ctx, "automated")) return false;
    ctx->GetNetMessageHandler()->ResponseDoCommand((PlayerTypes)0, id, COMMAND_STOP_AUTOMATION, -1, -1, false);
    ctx->GetNetMessageHandler()->ResponseDoCommand((PlayerTypes)0, id, COMMAND_CANCEL_ALL, -1, -1, false);
    const int mission = infoType(ctx, "MISSION_MOVE_TO"), flags = CvUnit::MOVEFLAG_IGNORE_DANGER;
    std::string unit = "Players[0]:GetUnitByID(" + num(id) + ")";
    for (int y = 0; y < 7; ++y) for (int x = 0; x < 8; ++x) {
        int allowed = 0;
        std::string predicate = "Map.GetPlot(" + num(x) + "," + num(y) + "):IsVisible(0,false) and " + unit
            + ":CanStartMission(" + num(mission) + "," + num(x) + "," + num(y) + ",nil,0)";
        if (!readOnlyScalar(engine.script.state(), predicate, allowed)) { err = "flagged mission preflight unavailable"; return false; }
        if (!allowed) continue;
        ctx->GetNetMessageHandler()->ResponsePushMission((PlayerTypes)0, id, (MissionTypes)mission, x, y, flags, false);
        ICvPlayer1* owner = CvInterfacePtr<ICvGame1>(ctx->GetGame())->GetPlayer((PlayerTypes)0);
        ICvUnit1* worker = owner->GetUnit(id); ICvMissionData1* head = worker->GetHeadMissionData();
        bool queued = head && (head->GetFlags() & flags) == flags;
        if (head) head->Destroy(); worker->Destroy(); owner->Destroy();
        if (queued) return snapshot(ctx, "flagged_mission");
    }
    err = "no legal flagged mission remained queued"; return false;
}
