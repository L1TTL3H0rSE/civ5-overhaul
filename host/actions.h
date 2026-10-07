// Fixed stand actions; all mutations go through the same VP handlers as legacy P1.
struct Action {
    int seq, turn, player, unit, x, y;
    std::string phase, type, checkpoint;
};

static bool readActions(const char* path, std::vector<Action>& actions, std::string& err) {
    std::ifstream f(path);
    if (!f) { err = "cannot read actions"; return false; }
    std::string line;
    bool humanPhase = false;
    while (std::getline(f, line)) {
        Action a; std::string extra;
        std::istringstream in(line);
        if (!(in >> a.seq >> a.turn >> a.phase >> a.player >> a.unit >> a.type >> a.x >> a.y >> a.checkpoint) || (in >> extra)) {
            err = "action must have exactly 9 fields at line " + num(actions.size() + 1); return false;
        }
        if (a.seq != int(actions.size()) + 1 || a.turn < 0 || a.player < 0 || a.player >= MAX_PLAYERS ||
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
        humanPhase = humanPhase || a.phase == "human_active";
        if (a.type == "checkpoint") {
            if (a.checkpoint == "initial" || a.checkpoint == "final" || a.checkpoint == "after_command" || a.checkpoint == "loaded" || a.checkpoint == "post_load") { err = "reserved checkpoint name"; return false; }
            for (size_t i = 0; i < actions.size(); ++i)
                if (actions[i].checkpoint == a.checkpoint) { err = "duplicate checkpoint"; return false; }
        }
        actions.push_back(a);
    }
    if (actions.empty()) { err = "empty actions"; return false; }
    return true;
}

static bool runActions(ICvGameContext1* ctx, Engine& engine, const std::vector<Action>& actions, std::string& err) {
    ICvGame1* game = ctx->GetGame();
    for (size_t i = 0; i < actions.size(); ++i) {
        const Action& a = actions[i];
        stageBegin(a.type == "end_turn" ? "turn" : "command");
        if (game->GetGameTurn() != a.turn || game->GetActivePlayer() != a.player) {
            err = "action " + num(a.seq) + ": wrong turn or active player"; return stageEnd(false, err);
        }
        if (a.phase == "human_active" && !activateHuman(ctx, err)) return stageEnd(false, err);
        ICvPlayer1* pl = game->GetPlayer((PlayerTypes)a.player);
        if (a.phase == "human_active" && (!pl->IsHuman() || !pl->IsTurnActive() || game->GetGameTurn() != a.turn))
            return stageEnd(false, "action phase is not human_active");
        if (a.type == "checkpoint") {
            if (!journal(ctx, a.phase.c_str(), a.player, -1, "checkpoint", "{\"name\":" + jstr(a.checkpoint) + "}")) return stageEnd(false);
            if (!snapshot(ctx, a.checkpoint.c_str())) return stageEnd(false, "checkpoint write failed");
        } else if (a.type == "end_turn") {
            if (!playTurn(ctx, engine, err, false)) return stageEnd(false, err);
        } else {
            ICvUnit1* u = pl->GetUnit(a.unit);
            if (!u || !u->ReadyToSelect() || u->IsBusy() || u->MovesLeft() <= 0) return stageEnd(false, "unit missing or command not applicable");
            int before = u->MovesLeft();
            if (a.type == "move") {
                ICvPlot1* to = ctx->GetMap()->GetPlot(a.x, a.y);
                if (!to || !u->CanMoveInto(to)) return stageEnd(false, "move destination not applicable");
            }
            if (!journal(ctx, a.phase.c_str(), a.player, a.unit, a.type.c_str(), a.type == "move" ? "{\"x\":" + num(a.x) + ",\"y\":" + num(a.y) + "}" : "{}")) return stageEnd(false);
            ctx->GetNetMessageHandler()->ResponsePushMission((PlayerTypes)a.player, a.unit,
                (MissionTypes)infoType(ctx, a.type == "move" ? "MISSION_MOVE_TO" : "MISSION_SKIP"), a.x, a.y, 0, false);
            // One frame between GUI actions, then only drain a real busy mission.
            game->Update();
            for (int frame = 0; frame < 200 && pl->GetUnit(a.unit) && pl->GetUnit(a.unit)->IsBusy(); ++frame) game->Update();
            u = pl->GetUnit(a.unit);
            if (!u || u->IsBusy()) return stageEnd(false, "unit missing or busy after command");
            if (a.type == "skip" && u->ReadyToSelect()) return stageEnd(false, "skip did not put unit on hold");
            if (a.type == "move" && (u->GetX() != a.x || u->GetY() != a.y || u->MovesLeft() >= before)) return stageEnd(false, "move did not reach requested plot and spend moves");
            if (a.type == "move") { g.movedUnit = a.unit; g.movesAfterCommand = u->MovesLeft(); }
        }
        if (!stageEnd(true)) return false;
    }
    stageBegin("command");
    return stageEnd(snapshot(ctx, "after_command"), "snapshot after actions failed");
}
