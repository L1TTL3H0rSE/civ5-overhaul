// Native experiment: normal turns accrue progress, then real network commands replace selections.
static bool r5MeasureRules(ICvGameContext1* ctx, Engine& engine, std::string& err) {
    lua_State* L = engine.script.state();
    const int pottery = infoType(ctx, "TECH_POTTERY"), mining = infoType(ctx, "TECH_MINING");
    const int monument = infoType(ctx, "BUILDING_MONUMENT"), warrior = infoType(ctx, "UNIT_WARRIOR");
    ICvPlayer1* player = CvInterfacePtr<ICvGame1>(ctx->GetGame())->GetPlayer((PlayerTypes)0);
    int it = 0; ICvCity1* city = player->FirstCity(&it);
    if (!city) { player->Destroy(); err = "rules experiment requires city"; return false; }
    int cityId = city->GetID(); city->Destroy(); player->Destroy();
    std::string c = "Players[0]:GetCityByID(" + num(cityId) + ")";
    std::string out = "[";
    for (int step = 0; step < 5; ++step) {
        if (step) {
            int tech = step % 2 ? mining : pottery;
            int order = step % 2 ? ORDER_TRAIN : ORDER_CONSTRUCT;
            int item = step % 2 ? warrior : monument;
            int legal = 0;
            std::string predicate = "Players[0]:CanResearch(" + num(tech) + ",0) and " + c + (order == ORDER_TRAIN ? ":CanTrain(" : ":CanConstruct(") + num(item) + ",0,0,0,0)";
            if (!readOnlyScalar(L, predicate, legal) || !legal) { err = "rules replacement preflight refused"; return false; }
            ctx->GetNetMessageHandler()->ResponseResearch((PlayerTypes)0, (TechTypes)tech, 0, false);
            ctx->GetNetMessageHandler()->ResponseCityPushOrder((PlayerTypes)0, cityId, (OrderTypes)order, item, false, true, true);
            engine.update(ctx->GetGame());
            if (step == 1 && !playTurn(ctx, engine, err, true)) return false;
        }
        const char* names[] = { "pottery100", "mining100", "active_tech", "production100", "monument", "warrior", "active_building", "active_unit" };
        std::string getters[] = { "Players[0]:GetResearchProgressTimes100(" + num(pottery) + ")", "Players[0]:GetResearchProgressTimes100(" + num(mining) + ")", "Players[0]:GetCurrentResearch()", c + ":GetProductionTimes100()", c + ":GetBuildingProduction(" + num(monument) + ")", c + ":GetUnitProduction(" + num(warrior) + ")", c + ":GetProductionBuilding()", c + ":GetProductionUnit()" };
        out += std::string(step ? "," : "") + "{\"step\":" + num(step);
        for (int i = 0; i < 8; ++i) {
            int value = 0;
            if (!readOnlyScalar(L, getters[i], value)) { err = "rules getter unavailable: " + getters[i]; return false; }
            out += "," + jstr(names[i]) + ":" + num(value);
        }
        out += "}";
        if (!snapshot(ctx, ("replacement_" + num(step)).c_str())) return false;
    }
    if (!writeObservationFile("replacement-measurements.json", out + "]\n")) return false;
    out = "[";
    for (int step = 0; step <= 11; ++step) {
        if (step) {
            int current = -1;
            if (!readOnlyScalar(L, "Players[0]:GetCurrentResearch()", current)) return false;
            if (current < 0) {
                for (int tech = 0; tech < ctx->GetNumTechInfos(); ++tech) {
                    int legal = 0;
                    if (!readOnlyScalar(L, "Players[0]:CanResearch(" + num(tech) + ",0)", legal)) return false;
                    if (legal) { ctx->GetNetMessageHandler()->ResponseResearch((PlayerTypes)0, (TechTypes)tech, 0, false); break; }
                }
            }
            if (!playTurn(ctx, engine, err, true)) return false;
        }
        int amount = -1, turns = -1;
        if (!readOnlyScalar(L, c + ":GetOrderProductionTimes100(0," + num(warrior) + ")", amount)
            || !readOnlyScalar(L, c + ":GetOrderProductionDecayTurns(0," + num(warrior) + ")", turns)) return false;
        out += std::string(step ? "," : "") + "{\"step\":" + num(step) + ",\"turn\":" + num(CvInterfacePtr<ICvGame1>(ctx->GetGame())->GetGameTurn()) + ",\"warrior100\":" + num(amount) + ",\"inactive_turns\":" + num(turns) + "}";
        if (!snapshot(ctx, ("decay_" + num(step)).c_str())) return false;
    }
    return writeObservationFile("decay-measurements.json", out + "]\n");
}
