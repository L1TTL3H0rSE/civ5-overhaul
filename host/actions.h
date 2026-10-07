// Fixed stand actions; all mutations go through the same VP handlers as legacy P1.
struct Action {
    int seq, turn, player, unit, x, y;
    std::string phase, type, checkpoint;
};

static bool parseAction(const std::string& line, int next, bool humanPhase,
                        const std::vector<Action>& history, Action& a, std::string& err) {
    std::string extra;
    std::istringstream in(line);
    if (!(in >> a.seq >> a.turn >> a.phase >> a.player >> a.unit >> a.type >> a.x >> a.y >> a.checkpoint) || (in >> extra)) {
        err = "action must have exactly 9 fields"; return false;
    }
    if (a.seq != next || a.turn < 0 || a.player < 0 || a.player >= MAX_PLAYERS ||
        (a.phase != "initial" && a.phase != "human_active") ||
        (a.type != "checkpoint" && a.type != "skip" && a.type != "move" && a.type != "end_turn")) {
        err = "invalid action sequence, turn, player, phase or type"; return false;
    }
    if ((a.phase == "initial" && a.type != "checkpoint") ||
        (a.type != "move" && (a.x != -1 || a.y != -1)) ||
        ((a.type == "checkpoint" || a.type == "end_turn") ? a.unit != -1 : a.unit < 0) ||
        (a.type == "checkpoint" ? (a.checkpoint.empty() || a.checkpoint.size() > 48 || a.checkpoint.find_first_not_of("abcdefghijklmnopqrstuvwxyz0123456789_") != std::string::npos) : a.checkpoint != "-")) {
        err = "invalid action parameters"; return false;
    }
    if (a.phase == "initial" && humanPhase) { err = "initial phase after human activation"; return false; }
    if (a.type == "checkpoint") {
        if (a.checkpoint == "initial" || a.checkpoint == "final" || a.checkpoint == "after_command" || a.checkpoint == "loaded" || a.checkpoint == "post_load" || a.checkpoint.compare(0, 5, "step_") == 0) { err = "reserved checkpoint name"; return false; }
        for (size_t i = 0; i < history.size(); ++i)
            if (history[i].checkpoint == a.checkpoint) { err = "duplicate checkpoint"; return false; }
    }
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
        humanPhase = humanPhase || a.phase == "human_active";
        actions.push_back(a);
    }
    if (actions.empty()) { err = "empty actions"; return false; }
    return true;
}

// Preflight does not call Game::Update or dispatch a mission. UpdateTestEndTurn refreshes
// the engine's UI readiness, but cannot advance the game turn.
static bool checkAction(ICvGameContext1* ctx, Engine& engine, const Action& a, std::string& err, bool singleStep = false) {
    ICvGame1* game = ctx->GetGame();
    if (game->GetGameTurn() != a.turn || game->GetActivePlayer() != a.player) {
        err = "action " + num(a.seq) + ": wrong turn or active player"; return false;
    }
    ICvPlayer1* pl = game->GetPlayer((PlayerTypes)a.player);
    if (a.phase == "human_active" && (!pl->IsHuman() || !pl->IsTurnActive())) {
        err = "action phase is not human_active"; return false;
    }
    if (a.type == "move" || a.type == "skip") {
        ICvUnit1* u = pl->GetUnit(a.unit);
        if (!u || !u->ReadyToSelect() || u->IsBusy() || u->MovesLeft() <= 0) { err = "unit missing or command not applicable"; return false; }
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
        game->UpdateTestEndTurn();
        if (!engine.ui.endTurn) { err = "end_turn is not applicable: orders or another choice are still required"; return false; }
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
    } else {
        ICvUnit1* u = pl->GetUnit(a.unit);
        int before = u->MovesLeft();
        if (!journal(ctx, a.phase.c_str(), a.player, a.unit, a.type.c_str(), a.type == "move" ? "{\"x\":" + num(a.x) + ",\"y\":" + num(a.y) + "}" : "{}")) return false;
        ctx->GetNetMessageHandler()->ResponsePushMission((PlayerTypes)a.player, a.unit,
            (MissionTypes)infoType(ctx, a.type == "move" ? "MISSION_MOVE_TO" : "MISSION_SKIP"), a.x, a.y, 0, false);
        // One frame between GUI actions, then only drain a real busy mission.
        game->Update();
        for (int frame = 0; frame < 200 && pl->GetUnit(a.unit) && pl->GetUnit(a.unit)->IsBusy(); ++frame) game->Update();
        u = pl->GetUnit(a.unit);
        if (!u || u->IsBusy()) { err = "unit missing or busy after command"; return false; }
        if (a.type == "skip" && u->ReadyToSelect()) { err = "skip did not put unit on hold"; return false; }
        if (a.type == "move" && (u->GetX() != a.x || u->GetY() != a.y || u->MovesLeft() >= before)) { err = "move did not reach requested plot and spend moves"; return false; }
        if (a.type == "move") { g.movedUnit = a.unit; g.movesAfterCommand = u->MovesLeft(); }
    }
    return true;
}

static bool runActions(ICvGameContext1* ctx, Engine& engine, const std::vector<Action>& actions, std::string& err) {
    for (size_t i = 0; i < actions.size(); ++i) {
        const Action& a = actions[i];
        stageBegin(a.type == "end_turn" ? "turn" : "command");
        if (ctx->GetGame()->GetGameTurn() != a.turn || ctx->GetGame()->GetActivePlayer() != a.player)
            return stageEnd(false, "action " + num(a.seq) + ": wrong turn or active player");
        if (a.phase == "human_active" && !activateHuman(ctx, err)) return stageEnd(false, err);
        bool ok = checkAction(ctx, engine, a, err) && executeAction(ctx, engine, a, err);
        if (!stageEnd(ok, err)) return false;
    }
    stageBegin("command");
    return stageEnd(snapshot(ctx, "after_command"), "snapshot after actions failed");
}
