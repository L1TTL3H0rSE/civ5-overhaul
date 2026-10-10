// R5 own-side display data; no gameplay setters or foreign economy queries.
#pragma once

static bool canContinueMission(ICvGameContext1* ctx, ICvUnit1* unit) {
    if (!unit || unit->IsBusy() || unit->MovesLeft() <= 0) return false;
    ICvMissionData1* mission = unit->GetHeadMissionData();
    bool ready = mission && mission->GetMissionType() == infoType(ctx, "MISSION_MOVE_TO");
    if (mission) mission->Destroy();
    return ready;
}

static std::string observationRiverEdges(lua_State* L, const std::string& plot, DiagnosticCoverage& coverage) {
    return "{\"east\":" + diagnosticLua(L, plot + ":IsWOfRiver()", "plots.river_edges.east", coverage)
        + ",\"southeast\":" + diagnosticLua(L, plot + ":IsNWOfRiver()", "plots.river_edges.southeast", coverage)
        + ",\"southwest\":" + diagnosticLua(L, plot + ":IsNEOfRiver()", "plots.river_edges.southwest", coverage) + "}";
}

static std::string observationSymbols(ICvGameContext1* ctx, int terrain, int feature, int resource, int improvement) {
    return "{\"terrain\":" + diagnosticType(ctx->GetTerrainInfo((TerrainTypes)terrain))
        + ",\"feature\":" + (feature < 0 ? "null" : diagnosticType(ctx->GetFeatureInfo((FeatureTypes)feature)))
        + ",\"resource\":" + (resource < 0 ? "null" : diagnosticType(ctx->GetResourceInfo((ResourceTypes)resource)))
        + ",\"improvement\":" + (improvement < 0 ? "null" : diagnosticType(ctx->GetImprovementInfo((ImprovementTypes)improvement))) + "}";
}

static std::string observationDetails(ICvGameContext1* ctx, lua_State* L, Database::Connection* db,
                                      int viewer, DiagnosticCoverage& coverage) {
    ICvGame1* game = ctx->GetGame();
    ICvPlayer1* player = game->GetPlayer((PlayerTypes)viewer);
    std::string lp = "Players[" + num(viewer) + "]";
    std::string out = "{\"version\":1,\"player\":" + num(viewer) + ",\"economy\":{";
    const char* keys[] = { "treasury100", "gross_income100", "expenses", "net_income100", "happiness", "unhappiness", "excess_happiness" };
    const char* getters[] = { "GetGoldTimes100()", "CalculateGrossGoldTimes100()", "CalculateInflatedCosts()", "CalculateGoldRateTimes100()",
        "GetHappiness()", "GetUnhappiness()", "GetExcessHappiness()" };
    for (int k = 0; k < 7; ++k)
        out += std::string(k ? "," : "") + jstr(keys[k]) + ":" + diagnosticLua(L, lp + ":" + getters[k], "own.details." + std::string(keys[k]), coverage);
    out += ",\"citizen_needs\":{\"happiness\":"
        + diagnosticLua(L, lp + ":GetHappinessFromCitizenNeeds()", "own.details.citizen_needs.happiness", coverage)
        + ",\"unhappiness\":" + diagnosticLua(L, lp + ":GetUnhappinessFromCitizenNeeds()", "own.details.citizen_needs.unhappiness", coverage)
        + ",\"raw_ratio_percent\":" + diagnosticLua(L, lp + ":GetHappinessRatioRawPercent()", "own.details.citizen_needs.raw_ratio_percent", coverage)
        + ",\"cities\":[";
    std::map<int, ICvCity1*> cities; int it = 0;
    for (ICvCity1* c = player->FirstCity(&it); c; c = player->NextCity(&it)) cities[c->GetID()] = c;
    const char* needKeys[] = { "total", "local_happiness", "occupation", "empire", "distress", "poverty", "illiteracy", "boredom",
        "isolation", "religious_unrest", "pillaged_tiles", "famine", "buildings", "specialists" };
    const char* needGetters[] = { "GetUnhappinessAggregated()", "GetLocalHappiness()", "GetUnhappinessFromOccupation()", "GetUnhappinessFromEmpire()",
        "GetUnhappinessFromYield(YieldTypes.YIELD_PRODUCTION)", "GetUnhappinessFromYield(YieldTypes.YIELD_GOLD)",
        "GetUnhappinessFromYield(YieldTypes.YIELD_SCIENCE)", "GetUnhappinessFromYield(YieldTypes.YIELD_CULTURE)",
        "GetUnhappinessFromIsolation()", "GetUnhappinessFromReligiousUnrest()", "GetUnhappinessFromPillagedTiles()",
        "GetUnhappinessFromFamine()", "GetUnhappinessFromBuildings()", "getUnhappinessFromSpecialists()" };
    for (std::map<int, ICvCity1*>::iterator i = cities.begin(); i != cities.end(); ++i) {
        std::string lc = lp + ":GetCityByID(" + num(i->first) + ")";
        out += std::string(i == cities.begin() ? "" : ",") + "{\"city\":" + num(i->first);
        for (int k = 0; k < 14; ++k)
            out += "," + jstr(needKeys[k]) + ":" + diagnosticLua(L, lc + ":" + needGetters[k], "own.details.citizen_needs." + std::string(needKeys[k]), coverage);
        out += "}";
    }
    out += "]}";
    out += "},\"units\":[";
    std::map<int, ICvUnit1*> units;
    for (ICvUnit1* u = player->FirstUnit(&it); u; u = player->NextUnit(&it)) units[u->GetID()] = u;
    for (std::map<int, ICvUnit1*>::iterator i = units.begin(); i != units.end(); ++i) {
        std::string lu = lp + ":GetUnitByID(" + num(i->first) + ")";
        out += std::string(i == units.begin() ? "" : ",") + "{\"id\":" + num(i->first)
            + ",\"needs_order\":" + (i->second->ReadyToSelect() && !i->second->IsBusy() && i->second->MovesLeft() > 0 ? "true" : "false")
            + ",\"can_continue_mission\":" + (canContinueMission(ctx, i->second) ? "true" : "false")
            + ",\"activity\":" + diagnosticLua(L, lu + ":GetActivityType()", "own.details.activity", coverage)
            + ",\"automated\":" + diagnosticLua(L, lu + ":IsAutomated()", "own.details.automated", coverage) + ",\"mission\":";
        ICvMissionData1* mission = i->second->GetHeadMissionData();
        if (mission) {
            out += "{\"type\":" + num(mission->GetMissionType()) + ",\"data1\":" + num(mission->GetData1())
                + ",\"data2\":" + num(mission->GetData2()) + ",\"flags\":" + num(mission->GetFlags()) + ",\"push_turn\":" + num(mission->GetPushTurn()) + "}";
            mission->Destroy();
        } else out += "null"; // The engine reports an empty queue.
        out += "}"; i->second->Destroy();
    }
    out += "],\"cities\":[";
    for (std::map<int, ICvCity1*>::iterator i = cities.begin(); i != cities.end(); ++i) {
        std::string lc = lp + ":GetCityByID(" + num(i->first) + ")";
        out += std::string(i == cities.begin() ? "" : ",") + "{\"id\":" + num(i->first)
            + ",\"food100\":" + diagnosticLua(L, lc + ":GetFoodTimes100()", "own.details.food100", coverage)
            + ",\"growth_threshold\":" + diagnosticLua(L, lc + ":GrowthThreshold()", "own.details.growth_threshold", coverage)
            + ",\"growth_turns\":" + diagnosticLua(L, lc + ":GetFoodTurnsLeft()", "own.details.growth_turns", coverage) + ",\"yields\":[";
        Database::Results yields; bool first = true;
        if (!db || !db->Execute(yields, "SELECT ID,Type FROM Yields ORDER BY ID")) coverage.absent("own.details.yields", "yield registry unavailable");
        else while (yields.Step()) {
            out += std::string(first ? "" : ",") + "{\"type\":" + jstr(yields.GetText(1)) + ",\"rate100\":"
                + diagnosticLua(L, lc + ":GetYieldRateTimes100(" + num(yields.GetInt(0)) + ")", "own.details.yield", coverage) + "}";
            first = false;
        }
        if (first) coverage.absent("own.details.yields", "empty yield registry");
        out += "]}"; i->second->Destroy();
    }
    player->Destroy(); game->Destroy();
    return out + "]}";
}
