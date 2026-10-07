// Fixed stand actions; all mutations go through the same VP handlers as legacy P1.
struct Action {
    int seq, turn, player, unit, x, y;
    std::string phase, type, checkpoint;
};

static bool actionTypeKey(const std::string& key, const char* prefix) {
    return key.size() > strlen(prefix) && key.compare(0, strlen(prefix), prefix) == 0 &&
        key.size() <= 96 && key.find_first_not_of("ABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789_") == std::string::npos;
}

static bool parseAction(const std::string& line, int next, bool humanPhase,
                        const std::vector<Action>& history, Action& a, std::string& err) {
    std::string extra;
    std::istringstream in(line);
    if (!(in >> a.seq >> a.turn >> a.phase >> a.player >> a.unit >> a.type >> a.x >> a.y >> a.checkpoint) || (in >> extra)) {
        err = "action must have exactly 9 fields"; return false;
    }
    if (a.seq != next || a.turn < 0 || a.player < 0 || a.player >= MAX_PLAYERS ||
        (a.phase != "initial" && a.phase != "human_active") ||
        (a.type != "checkpoint" && a.type != "skip" && a.type != "move" && a.type != "end_turn" &&
         a.type != "found" && a.type != "research" && a.type != "production" && a.type != "policy_branch" &&
         a.type != "train" && a.type != "build")) {
        err = "invalid action sequence, turn, player, phase or type"; return false;
    }
    bool parameters = false;
    if (a.type == "research") parameters = a.unit == -1 && a.x == -1 && a.y == -1 && actionTypeKey(a.checkpoint, "TECH_");
    else if (a.type == "policy_branch") parameters = a.unit == -1 && a.x == -1 && a.y == -1 && actionTypeKey(a.checkpoint, "POLICY_BRANCH_");
    else if (a.type == "production") parameters = a.unit >= -1 && a.x >= 0 && a.y >= 0 && actionTypeKey(a.checkpoint, "BUILDING_");
    else if (a.type == "train") parameters = a.unit >= -1 && a.x >= 0 && a.y >= 0 && actionTypeKey(a.checkpoint, "UNIT_");
    else if (a.type == "build") parameters = a.unit >= 0 && a.x >= 0 && a.y >= 0 && a.checkpoint == "BUILD_FARM";
    else parameters = (a.type == "move" || (a.x == -1 && a.y == -1)) &&
        ((a.type == "checkpoint" || a.type == "end_turn") ? a.unit == -1 : a.unit >= 0) &&
        (a.type == "checkpoint" ? (!a.checkpoint.empty() && a.checkpoint.size() <= 48 && a.checkpoint.find_first_not_of("abcdefghijklmnopqrstuvwxyz0123456789_") == std::string::npos) : a.checkpoint == "-");
    if (!parameters || (a.phase == "initial" && a.type != "checkpoint")) {
        err = "invalid action parameters"; return false;
    }
    if (a.phase == "initial" && humanPhase) { err = "initial phase after human activation"; return false; }
    if (a.type == "checkpoint") {
        if (a.checkpoint == "initial" || a.checkpoint == "final" || a.checkpoint == "after_command" || a.checkpoint == "loaded" || a.checkpoint == "post_load" || a.checkpoint.compare(0, 5, "step_") == 0) { err = "reserved checkpoint name"; return false; }
        for (size_t i = 0; i < history.size(); ++i)
                if (history[i].type == "checkpoint" && history[i].checkpoint == a.checkpoint) { err = "duplicate checkpoint"; return false; }
    }
    return true;
}

// Branch info has no ICv getter. Read only this category from the matched gameplay database.
static bool actionBranch(Database::Connection* db, const std::string& symbol, int& id, std::string& opener) {
    Database::Results row;
    if (!db || !db->Execute(row, "SELECT b.ID,p.Type FROM PolicyBranchTypes b JOIN Policies p ON p.Type=b.FreePolicy WHERE b.Type=?") ||
        !row.Bind(1, symbol.c_str()) || !row.Step()) return false;
    id = row.GetInt(0); opener = row.GetText(1);
    return !row.Step();
}

static int actionInfo(ICvGameContext1* ctx, const Action& a, Database::Connection* db) {
    if (a.type == "policy_branch") { int id = -1; std::string opener; return actionBranch(db, a.checkpoint, id, opener) ? id : -1; }
    int id = ctx->GetInfoTypeForString(a.checkpoint.c_str(), true);
    if (id < 0) return -1;
    std::string type;
    if (a.type == "research") {
        if (id >= ctx->GetNumTechInfos()) return -1;
        ICvTechInfo1* info = ctx->GetTechInfo((TechTypes)id);
        if (info) { type = info->GetType(); info->Destroy(); }
    } else if (a.type == "train") {
        if (id >= ctx->GetNumUnitInfos()) return -1;
        ICvUnitInfo1* info = ctx->GetUnitInfo((UnitTypes)id);
        if (info) { type = info->GetType(); info->Destroy(); }
    } else if (a.type == "build") {
        if (id >= ctx->GetNumBuildInfos()) return -1;
        ICvBuildInfo1* info = ctx->GetBuildInfo((BuildTypes)id);
        if (info) { type = info->GetType(); info->Destroy(); }
    } else {
        if (id >= ctx->GetNumBuildingInfos()) return -1;
        ICvBuildingInfo1* info = ctx->GetBuildingInfo((BuildingTypes)id);
        if (info) { type = info->GetType(); info->Destroy(); }
    }
    return type == a.checkpoint ? id : -1;
}

// The batch action file can name the new city by its exact coordinates. Live requests must carry its ID.
static bool resolveActionCity(ICvGameContext1* ctx, Action& a, std::string& err) {
    if ((a.type != "production" && a.type != "train") || a.unit != -1) return true;
    ICvPlayer1* player = ctx->GetGame()->GetPlayer((PlayerTypes)a.player);
    int it = 0, matches = 0;
    for (ICvCity1* city = player->FirstCity(&it); city; city = player->NextCity(&it)) {
        if (city->GetOwner() == a.player && city->GetX() == a.x && city->GetY() == a.y) { a.unit = city->GetID(); ++matches; }
        city->Destroy();
    }
    player->Destroy();
    if (matches != 1) { err = "production requires exactly one owned city at the requested coordinates"; return false; }
    return true;
}

static bool readActions(const char* path, std::vector<Action>& actions, std::string& err) {
    std::ifstream f(path);
    if (!f) { err = "cannot read actions"; return false; }
    std::string line;
    bool humanPhase = false;
    while (std::getline(f, line)) {
        Action a;
        if (!parseAction(line, int(actions.size()) + 1, humanPhase, actions, a, err)) return false;
        if ((a.type == "production" || a.type == "train") && a.unit != -1) { err = "batch production requires coordinate selector (unit -1)"; return false; }
        humanPhase = humanPhase || a.phase == "human_active";
        actions.push_back(a);
    }
    if (actions.empty()) { err = "empty actions"; return false; }
    return true;
}

// Preflight reads readiness at the last accepted action boundary; a rejection must not refresh caches.
static bool checkAction(ICvGameContext1* ctx, Engine& engine, const Action& a, std::string& err, bool singleStep = false) {
    ICvGame1* game = ctx->GetGame();
    if (game->GetGameTurn() != a.turn || game->GetActivePlayer() != a.player) {
        err = "action " + num(a.seq) + ": wrong turn or active player"; return false;
    }
    ICvPlayer1* pl = game->GetPlayer((PlayerTypes)a.player);
    if (a.phase == "human_active" && (!pl->IsHuman() || !pl->IsTurnActive())) {
        err = "action phase is not human_active"; return false;
    }
    std::string lp = "Players[" + num(a.player) + "]";
    if (a.type == "research" || a.type == "production" || a.type == "policy_branch" || a.type == "train") {
        int id = actionInfo(ctx, a, engine.db), allowed = 0;
        if (id < 0) { err = "unknown technology/building/policy branch/unit type"; return false; }
        std::string predicate;
        if (a.type == "research") predicate = lp + ":GetCurrentResearch()==-1 and " + lp + ":GetNumFreeTechs()==0 and " + lp + ":CanResearch(" + num(id) + ",0)";
        else if (a.type == "policy_branch") predicate = "not " + lp + ":IsPolicyBranchUnlocked(" + num(id) + ") and " + lp + ":CanUnlockPolicyBranch(" + num(id) + ")";
        else {
            ICvCity1* city = a.unit < 0 ? NULL : pl->GetCity(a.unit);
            if (!city || city->GetOwner() != a.player || city->GetX() != a.x || city->GetY() != a.y) { err = "production city missing, foreign, or coordinates mismatch"; return false; }
            std::string lc = lp + ":GetCityByID(" + num(a.unit) + ")";
            predicate = lc + ":GetOrderQueueLength()==0 and " + lc + (a.type == "train" ? ":CanTrain(" : ":CanConstruct(") + num(id) + ",0,0,0,0)";
            city->Destroy();
        }
        if (!readOnlyScalar(engine.script.state(), predicate, allowed)) { err = "cannot observe command applicability"; return false; }
        if (!allowed) { err = "research/production/policy branch command not applicable"; return false; }
    }
    if (a.type == "move" || a.type == "skip" || a.type == "found" || a.type == "build") {
        ICvUnit1* u = pl->GetUnit(a.unit);
        if (!u || !u->ReadyToSelect() || u->IsBusy() || u->MovesLeft() <= 0) { err = "unit missing or command not applicable"; return false; }
        if (a.type == "build") {
            int id = actionInfo(ctx, a, engine.db), allowed = 0;
            if (id < 0 || u->GetUnitType() != infoType(ctx, "UNIT_WORKER") || u->GetX() != a.x || u->GetY() != a.y ||
                !readOnlyScalar(engine.script.state(), lp + ":GetUnitByID(" + num(a.unit) + "):CanBuild(Map.GetPlot(" + num(a.x) + "," + num(a.y) + ")," + num(id) + ",0,1)", allowed) || !allowed) {
                err = "build requires a ready owned Worker on the applicable target"; return false;
            }
        }
        if (a.type == "found") {
            int allowed = 0;
            if (!readOnlyScalar(engine.script.state(), lp + ":GetUnitByID(" + num(a.unit) + "):CanFound(Map.GetPlot(" + num(u->GetX()) + "," + num(u->GetY()) + "),0)", allowed) || !allowed) {
                err = "found command not applicable"; return false;
            }
        }
        if (a.type == "move") {
            if (a.x < 0 || a.y < 0 || a.x >= ctx->GetMap()->GetGridWidth() || a.y >= ctx->GetMap()->GetGridHeight()) {
                err = "move destination not applicable: outside map"; return false;
            }
            ICvPlot1* to = ctx->GetMap()->GetPlot(a.x, a.y);
            if (!to || (u->GetX() == a.x && u->GetY() == a.y) || !u->CanMoveInto(to)) {
                err = "move destination not applicable"; return false;
            }
            // P2 accepts one adjacent step, not a partially executed multi-turn route.
            if (singleStep) {
                ICvPlot1* from = ctx->GetMap()->GetPlot(u->GetX(), u->GetY());
                if (!from->IsAdjacent(to)) { err = "session move requires an adjacent destination"; return false; }
            }
        }
    }
    if (a.type == "end_turn") {
        int blocking = -1;
        if (!readOnlyScalar(engine.script.state(), lp + ":GetEndTurnBlockingType()", blocking)) { err = "cannot observe end-turn readiness"; return false; }
        if (!engine.ui.endTurn || blocking != -1) {
            err = "end_turn is not applicable: orders or another choice are still required (blocking=" + num(blocking) + ")"; return false;
        }
    }
    return g.errMsg.empty();
}

static bool executeAction(ICvGameContext1* ctx, Engine& engine, const Action& a, std::string& err) {
    ICvGame1* game = ctx->GetGame();
    ICvPlayer1* pl = game->GetPlayer((PlayerTypes)a.player);
    if (a.type == "checkpoint") {
        if (!journal(ctx, a.phase.c_str(), a.player, -1, "checkpoint", "{\"name\":" + jstr(a.checkpoint) + "}")) return false;
        if (!snapshot(ctx, a.checkpoint.c_str())) { err = "checkpoint write failed"; return false; }
    } else if (a.type == "end_turn") {
        if (!playTurn(ctx, engine, err, false)) return false;
    } else if (a.type == "policy_branch") {
        int id = -1, applied = 0; std::string opener;
        if (!actionBranch(engine.db, a.checkpoint, id, opener)) { err = "policy branch metadata unavailable"; return false; }
        if (!journal(ctx, a.phase.c_str(), a.player, -1, "policy_branch", "{\"branch\":" + jstr(a.checkpoint) + "}")) return false;
        ctx->GetNetMessageHandler()->ResponseUpdatePolicies((PlayerTypes)a.player, false, id, true);
        engine.update(game);
        std::string lp = "Players[" + num(a.player) + "]";
        if (!readOnlyScalar(engine.script.state(), lp + ":IsPolicyBranchUnlocked(" + num(id) + ") and " + lp + ":HasPolicy(" + num(infoType(ctx, opener.c_str())) + ")", applied) || !applied) {
            err = "policy branch/opener was not applied by VP"; return false;
        }
    } else if (a.type == "research" || a.type == "production" || a.type == "train") {
        int id = actionInfo(ctx, a, engine.db);
        std::string params = a.type == "research" ? "{\"tech\":" + jstr(a.checkpoint) + "}" :
            "{\"city\":" + num(a.unit) + ",\"x\":" + num(a.x) + ",\"y\":" + num(a.y) + ",\"" + (a.type == "train" ? "unit_type" : "building") + "\":" + jstr(a.checkpoint) + "}";
        if (!journal(ctx, a.phase.c_str(), a.player, -1, a.type.c_str(), params)) return false;
        if (a.type == "research") ctx->GetNetMessageHandler()->ResponseResearch((PlayerTypes)a.player, (TechTypes)id, 0, false);
        else ctx->GetNetMessageHandler()->ResponseCityPushOrder((PlayerTypes)a.player, a.unit, a.type == "train" ? ORDER_TRAIN : ORDER_CONSTRUCT, id, false, true, true);
        engine.update(game);
        int selected = -1;
        std::string lp = "Players[" + num(a.player) + "]";
        std::string getter = a.type == "research" ? lp + ":GetCurrentResearch()" : lp + ":GetCityByID(" + num(a.unit) + ")" + (a.type == "train" ? ":GetProductionUnit()" : ":GetProductionBuilding()");
        if (!readOnlyScalar(engine.script.state(), getter, selected) || selected != id) { err = "choice was not applied by VP"; return false; }
    } else if (a.type == "build") {
        int id = actionInfo(ctx, a, engine.db), before = -1, progress = -1, finished = 0;
        std::string plot = "Map.GetPlot(" + num(a.x) + "," + num(a.y) + ")";
        if (!readOnlyScalar(engine.script.state(), plot + ":GetBuildProgress(" + num(id) + ")", before)) { err = "build progress unavailable"; return false; }
        if (!journal(ctx, a.phase.c_str(), a.player, a.unit, "build", "{\"x\":" + num(a.x) + ",\"y\":" + num(a.y) + ",\"build\":" + jstr(a.checkpoint) + "}")) return false;
        ctx->GetNetMessageHandler()->ResponsePushMission((PlayerTypes)a.player, a.unit, (MissionTypes)infoType(ctx, "MISSION_BUILD"), id, -1, 0, false);
        engine.update(game);
        if (!readOnlyScalar(engine.script.state(), plot + ":GetBuildProgress(" + num(id) + ")", progress) ||
            !readOnlyScalar(engine.script.state(), plot + ":GetImprovementType()==" + num(infoType(ctx, "IMPROVEMENT_FARM")) + " and not " + plot + ":IsImprovementPillaged()", finished) ||
            (!finished && progress <= before)) { err = "build neither advanced nor completed the improvement"; return false; }
        // Work may consume restored movement on later turns; its own progress is the continuation proof.
        if (g.movedUnit == a.unit) { g.movedUnit = -1; g.movesAfterCommand = -1; }
    } else {
        ICvUnit1* u = pl->GetUnit(a.unit);
        int before = u->MovesLeft(), x0 = u->GetX(), y0 = u->GetY(), cityCount = pl->GetNumCities();
        if (!journal(ctx, a.phase.c_str(), a.player, a.unit, a.type.c_str(), a.type == "move" ? "{\"x\":" + num(a.x) + ",\"y\":" + num(a.y) + "}" : "{}")) return false;
        ctx->GetNetMessageHandler()->ResponsePushMission((PlayerTypes)a.player, a.unit,
            (MissionTypes)infoType(ctx, a.type == "move" ? "MISSION_MOVE_TO" : a.type == "found" ? "MISSION_FOUND" : "MISSION_SKIP"), a.x, a.y, 0, false);
        // One frame between GUI actions, then only drain a real busy mission.
        engine.update(game);
        for (int frame = 0; frame < 200 && pl->GetUnit(a.unit) && pl->GetUnit(a.unit)->IsBusy(); ++frame) engine.update(game);
        u = pl->GetUnit(a.unit);
        if (a.type == "found") {
            int it = 0, matches = 0;
            for (ICvCity1* city = pl->FirstCity(&it); city; city = pl->NextCity(&it)) {
                matches += city->GetOwner() == a.player && city->GetX() == x0 && city->GetY() == y0;
                city->Destroy();
            }
            if (u || pl->GetNumCities() != cityCount + 1 || matches != 1) { err = "found did not consume the unit and create the requested city"; return false; }
            if (g.movedUnit == a.unit) { g.movedUnit = -1; g.movesAfterCommand = -1; }
            game->UpdateTestEndTurn();
            return true;
        }
        if (!u || u->IsBusy()) { err = "unit missing or busy after command"; return false; }
        if (a.type == "skip" && u->ReadyToSelect()) { err = "skip did not put unit on hold"; return false; }
        if (a.type == "move" && (u->GetX() != a.x || u->GetY() != a.y || u->MovesLeft() >= before)) { err = "move did not reach requested plot and spend moves"; return false; }
        if (a.type == "move") { g.movedUnit = a.unit; g.movesAfterCommand = u->MovesLeft(); }
    }
    if (a.type != "checkpoint") game->UpdateTestEndTurn();
    return true;
}

static bool runActions(ICvGameContext1* ctx, Engine& engine, const std::vector<Action>& actions, std::string& err) {
    for (size_t i = 0; i < actions.size(); ++i) {
        Action a = actions[i];
        stageBegin(a.type == "end_turn" ? "turn" : "command");
        if (ctx->GetGame()->GetGameTurn() != a.turn || ctx->GetGame()->GetActivePlayer() != a.player)
            return stageEnd(false, "action " + num(a.seq) + ": wrong turn or active player");
        if (a.phase == "human_active" && !activateHuman(ctx, engine, err)) return stageEnd(false, err);
        bool ok = resolveActionCity(ctx, a, err) && checkAction(ctx, engine, a, err) && executeAction(ctx, engine, a, err);
        if (!stageEnd(ok, err)) return false;
    }
    stageBegin("command");
    return stageEnd(snapshot(ctx, "after_command"), "snapshot after actions failed");
}
