// Fixed stand actions; all mutations go through the same VP handlers as legacy P1.
struct Action {
    int seq, turn, player, unit, x, y, targetPlayer, targetUnit;
    std::string phase, type, checkpoint;
};
#include "cl5_commands.h"
#include "cl7_commands.h"
#include "player_move.h"
#include "city_attack.h"
#include "cl8_city_select.h"

static bool productionAction(const std::string& type) { return type == "production" || type == "train" || type == "project" || type == "process"; }
static bool promotionAction(const std::string& type) { return type == "promote" || type == "promotion"; }
static bool attackAction(const std::string& type) { return type == "attack" || type == "ranged_attack"; }
static const char* unitOrderMission(const std::string& type) {
    return type=="fortify"?"MISSION_FORTIFY":type=="sleep"?"MISSION_SLEEP":type=="alert"?"MISSION_ALERT":type=="heal"?"MISSION_HEAL":type=="pillage"?"MISSION_PILLAGE":NULL;
}
static bool unitOrderAction(const std::string& type) { return unitOrderMission(type) || type=="wake" || type=="upgrade"; }
static bool plotWorkState(lua_State* L, const std::string& plot, std::vector<int>& values) {
    const char* fields[]={":GetImprovementType()",":GetRouteType()",":GetFeatureType()",":IsImprovementPillaged()",":IsRoutePillaged()"};
    for(int i=0;i<5;++i) { int value=-1; if(!readOnlyScalar(L,plot+fields[i],value)) return false; values.push_back(value); }
    return true;
}
static OrderTypes productionOrder(const std::string& type) { return type == "train" ? ORDER_TRAIN : type == "project" ? ORDER_CREATE : type == "process" ? ORDER_MAINTAIN : ORDER_CONSTRUCT; }
static const char* productionGetter(const std::string& type) { return type == "train" ? ":GetProductionUnit()" : type == "project" ? ":GetProductionProject()" : type == "process" ? ":GetProductionProcess()" : ":GetProductionBuilding()"; }

static bool actionTypeKey(const std::string& key, const char* prefix) {
    return key.size() > strlen(prefix) && key.compare(0, strlen(prefix), prefix) == 0 &&
        key.size() <= 96 && key.find_first_not_of("ABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789_") == std::string::npos;
}
#include "cl29_commands.h"

static bool parseAction(const std::string& line, int next, bool humanPhase,
                        const std::vector<Action>& history, Action& a, std::string& err) {
    std::string extra;
    a.targetPlayer = -1; a.targetUnit = -1;
    std::istringstream in(line);
    if (!(in >> a.seq >> a.turn >> a.phase >> a.player >> a.unit >> a.type >> a.x >> a.y >> a.checkpoint) || (in >> extra)) {
        err = "action must have exactly 9 fields"; return false;
    }
    if (a.seq != next || a.turn < 0 || a.player < 0 || a.player >= MAX_PLAYERS ||
        (a.phase != "initial" && a.phase != "human_active") ||
        (a.type != "checkpoint" && a.type != "skip" && a.type != "move" && a.type != "continue_mission" && a.type != "end_turn" &&
         a.type != "found" && a.type != "research" && a.type != "production" && a.type != "policy_branch" &&
         a.type != "train" && a.type != "build" && a.type != "attack" && a.type != "promote" && a.type != "policy" && a.type != "project" && a.type != "process" && a.type != "promotion" && a.type != "ranged_attack" && a.type != "event_choice" && a.type != "league_enact" && a.type != "league_repeal" && a.type != "city_select" && a.type != "city_update_citizens" && !unitOrderAction(a.type) && !playerMoveAction(a.type) && !cityAttackAction(a.type) && !cl5Action(a.type) && !cl7Action(a.type) && !cl29Action(a.type))) {
        err = "invalid action sequence, turn, player, phase or type"; return false;
    }
    bool parameters = false;
    if(a.type=="city_select") parameters=a.unit>=0 && a.x>=0 && a.y>=0 && a.checkpoint=="-";
    else if(a.type=="city_update_citizens") parameters=a.unit>=0 && a.x==-1 && a.y==-1 && a.checkpoint=="-";
    else if(cl29Action(a.type)) parameters=cl29Parameters(a);
    else if(cl5Action(a.type) || cl7Action(a.type)) parameters=a.checkpoint.size()<=(a.type=="religion_found"?320:96) && a.checkpoint.find_first_not_of("ABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789_:@-")==std::string::npos;
    else if(playerMoveAction(a.type)) parameters=a.unit>=0 && a.x>=0 && a.y>=0 && a.checkpoint=="-";
    else if (a.type == "league_enact" || a.type == "league_repeal") parameters = a.unit == -1 && a.x >= 0 && (a.type == "league_enact" ? a.y >= -1 : a.y == -1) && a.checkpoint == "-";
    else if (a.type == "event_choice") parameters = a.unit == -1 && a.x >= 0 && a.y >= 0 && a.checkpoint == "-";
    else if (a.type == "research") parameters = a.unit == -1 && a.x == -1 && a.y == -1 && actionTypeKey(a.checkpoint, "TECH_");
    else if (a.type == "policy_branch") parameters = a.unit == -1 && a.x == -1 && a.y == -1 && actionTypeKey(a.checkpoint, "POLICY_BRANCH_");
    else if (a.type == "policy") parameters = a.unit == -1 && a.x == -1 && a.y == -1 && actionTypeKey(a.checkpoint, "POLICY_");
    else if (a.type == "project" || a.type == "process") parameters = a.unit >= -1 && a.x >= 0 && a.y >= 0 && actionTypeKey(a.checkpoint, a.type == "project" ? "PROJECT_" : "PROCESS_");
    else if (a.type == "promotion") parameters = a.unit >= 0 && a.x == -1 && a.y == -1 && actionTypeKey(a.checkpoint, "PROMOTION_");
    else if (a.type == "production") parameters = a.unit >= -1 && a.x >= 0 && a.y >= 0 && actionTypeKey(a.checkpoint, "BUILDING_");
    else if (a.type == "train") parameters = a.unit >= -1 && a.x >= 0 && a.y >= 0 && actionTypeKey(a.checkpoint, "UNIT_");
    else if (a.type == "build") parameters = a.unit >= 0 && a.x >= 0 && a.y >= 0 && actionTypeKey(a.checkpoint,"BUILD_");
    else if (a.type == "promote") parameters = a.unit >= 0 && a.x == -1 && a.y == -1 &&
        (a.checkpoint == "PROMOTION_SHOCK_1" || a.checkpoint == "PROMOTION_DRILL_1");
    else if (attackAction(a.type) || cityAttackAction(a.type)) {
        size_t split = a.checkpoint.find(':');
        if (split != std::string::npos && split > 0 && split + 1 < a.checkpoint.size() &&
            a.checkpoint.find(':', split + 1) == std::string::npos) {
            std::string p = a.checkpoint.substr(0, split), u = a.checkpoint.substr(split + 1);
            std::istringstream pi(p), ui(u);
            parameters = p.find_first_not_of("0123456789") == std::string::npos && u.find_first_not_of("0123456789") == std::string::npos &&
                (pi >> a.targetPlayer) && (ui >> a.targetUnit) && a.targetPlayer < MAX_PLAYERS && a.targetPlayer != a.player &&
                a.targetUnit >= 0 && a.unit >= 0 && a.x >= 0 && a.y >= 0;
        }
    }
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
    if (a.type == "project" || a.type == "process" || a.type == "policy") {
        Database::Results row;
        std::string sql = std::string("SELECT ID FROM ") + (a.type == "project" ? "Projects" : a.type == "process" ? "Processes" : "Policies") + " WHERE Type=?";
        if (!db || !db->Execute(row, sql.c_str()) || !row.Bind(1, a.checkpoint.c_str()) || !row.Step()) return -1;
        int id = row.GetInt(0); return row.Step() ? -1 : id;
    }
    int id = ctx->GetInfoTypeForString(a.checkpoint.c_str(), true);
    if (id < 0) return -1;
    std::string type;
    if (a.type == "research") {
        if (id >= ctx->GetNumTechInfos()) return -1;
        ICvTechInfo1* info = ctx->GetTechInfo((TechTypes)id);
        if (info) { type = info->GetType(); info->Destroy(); }
    } else if (promotionAction(a.type)) {
        if (id >= ctx->GetNumPromotionInfos()) return -1;
        ICvPromotionInfo1* info = ctx->GetPromotionInfo((PromotionTypes)id);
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
    if (!productionAction(a.type) || a.unit != -1) return true;
    ICvPlayer1* player = CvInterfacePtr<ICvGame1>(ctx->GetGame())->GetPlayer((PlayerTypes)a.player);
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
        if (productionAction(a.type) && a.unit != -1) { err = "batch production requires coordinate selector (unit -1)"; return false; }
        humanPhase = humanPhase || a.phase == "human_active";
        actions.push_back(a);
    }
    if (actions.empty()) { err = "empty actions"; return false; }
    return true;
}

// Preflight reads readiness at the last accepted action boundary; a rejection must not refresh caches.
static bool checkAction(ICvGameContext1* ctx, Engine& engine, const Action& a, std::string& err, bool singleStep = false, const std::vector<PlayerMovePath>* paths=NULL) {
    CvInterfacePtr<ICvGame1> game(ctx->GetGame());
    if (game->GetGameTurn() != a.turn || game->GetActivePlayer() != a.player) {
        err = "action " + num(a.seq) + ": wrong turn or active player"; return false;
    }
    CvInterfacePtr<ICvPlayer1> pl(game->GetPlayer((PlayerTypes)a.player));
    if (a.phase == "human_active" && (!pl->IsHuman() || !pl->IsTurnActive())) {
        err = "action phase is not human_active"; return false;
    }
    if(a.type=="group_move_to" && !checkPlayerMove(ctx,engine,a,err,paths)) return false;
    if(cl5Action(a.type)) return cl5Command(a,false,err);
    if(cl7Action(a.type)) return cl7Command(a,false,err);
    if(cl29Action(a.type)) return cl29Command(ctx,engine,a,false,err);
    if(a.type=="city_select") return cl8CitySelect(ctx,engine,a,false,err);
    // CL20 (C5o Q5): CityView's enter listener (EUI CityView.lua:2733-2736) sends Network.SendUpdateCityCitizens for the
    // head city when it is not a puppet; the DLL answers with ResponseUpdateCityCitizens (DoVerifyWorkingPlots, DoReallocateCitizens).
    if(a.type=="city_update_citizens") {
        CvInterfacePtr<ICvCity1> city(pl->GetCity(a.unit));
        if(!city || city->GetOwner()!=a.player) { err="city_update_citizens requires an owned city"; return false; }
        return true;
    }
    std::string lp = "Players[" + num(a.player) + "]";
    if(playerMoveAction(a.type) && !checkPlayerMove(ctx,engine,a,err,paths)) return false;
    if(a.type=="move" && paths && !checkPlayerMove(ctx,engine,a,err,paths)) return false;
    if(cityAttackAction(a.type) && !checkCityAttack(ctx,engine,a,err)) return false;
    if(unitOrderAction(a.type)) {
        CvInterfacePtr<ICvUnit1> unit(pl->GetUnit(a.unit));
        if(!unit || unit->IsBusy()) { err="unit order requires an owned non-busy unit"; return false; }
        std::string lu=lp+":GetUnitByID("+num(a.unit)+")", predicate;
        if(a.type=="wake") predicate="not "+lu+":IsAutomated() and ("+lu+":GetActivityType()==ActivityTypes.ACTIVITY_HOLD or "+lu+":GetActivityType()==ActivityTypes.ACTIVITY_SLEEP or "+lu+":GetActivityType()==ActivityTypes.ACTIVITY_HEAL or "+lu+":GetActivityType()==ActivityTypes.ACTIVITY_SENTRY)";
        else if(a.type=="upgrade") predicate=lu+":CanDoCommand("+num(COMMAND_UPGRADE)+",-1,-1,0,1)";
        else predicate=lu+":CanStartMission("+num(infoType(ctx,unitOrderMission(a.type)))+",-1,-1,nil,0)";
        int allowed=0;
        if(!readOnlyScalar(engine.script.state(),predicate,allowed)) { err="native unit order applicability unavailable"; return false; }
        if(!allowed || (a.type!="wake" && unit->MovesLeft()<=0)) { err="native "+std::string(a.type=="wake"?"activity is not wakeable":a.type=="upgrade"?"CanDoCommand(UPGRADE) refused":"CanStartMission refused")+": "+a.type; return false; }
    }
    if (a.type == "continue_mission") {
        ICvUnit1* unit = pl->GetUnit(a.unit);
        bool ready = canContinueMission(ctx, unit);
        if (unit) unit->Destroy();
        if (!ready) { err = "continue_mission requires an owned non-busy unit with movement and a saved MOVE_TO"; return false; }
    }
    if (a.type == "research" || productionAction(a.type) || a.type == "policy_branch" || a.type == "policy") {
        int id = actionInfo(ctx, a, engine.db), allowed = 0;
        if (id < 0) { err = "unknown technology/building/policy branch/unit type"; return false; }
        std::string predicate;
        if (a.type == "research") predicate = lp + ":GetNumFreeTechs()==0 and " + lp + ":CanResearch(" + num(id) + ",0)";
        else if (a.type == "policy") predicate = lp + ":CanAdoptPolicy(" + num(id) + ",false)";
        else if (a.type == "policy_branch") predicate = "not " + lp + ":IsPolicyBranchUnlocked(" + num(id) + ") and " + lp + ":CanUnlockPolicyBranch(" + num(id) + ")";
        else {
            CvInterfacePtr<ICvCity1> city(a.unit < 0 ? NULL : pl->GetCity(a.unit));
            if (!city || city->GetOwner() != a.player || city->GetX() != a.x || city->GetY() != a.y) { err = "production city missing, foreign, or coordinates mismatch"; return false; }
            std::string lc = lp + ":GetCityByID(" + num(a.unit) + ")";
            predicate = lc + (a.type == "train" ? ":CanTrain(" : a.type == "project" ? ":CanCreate(" : a.type == "process" ? ":CanMaintain(" : ":CanConstruct(") + num(id) + (a.type == "project" ? ",0,0)" : a.type == "process" ? ",0)" : ",0,0,0,0)");
        }
        if (!readOnlyScalar(engine.script.state(), predicate, allowed)) { err = "cannot observe command applicability"; return false; }
        if (!allowed) { err = "research/production/policy branch command not applicable"; return false; }
    }
    if (a.type == "event_choice") {
        Database::Results row;
        std::string sql = "SELECT c.ID FROM EventChoices c JOIN Event_ParentEvents p ON p.EventChoiceType=c.Type JOIN Events e ON e.Type=p.EventType WHERE e.ID=" + num(a.x) + " AND c.ID=" + num(a.y);
        int allowed = -1;
        if (!engine.db->Execute(row, sql.c_str()) || !row.Step()
            || !readOnlyScalar(engine.script.state(), lp + ":IsEventActive(" + num(a.x) + ") and " + lp + ":IsEventChoiceValid(" + num(a.y) + "," + num(a.x) + ")", allowed) || allowed != 1) {
            err = "event choice not applicable: native event activity, parent or legality check refused"; return false;
        }
    }
    if (a.type == "league_enact" || a.type == "league_repeal") {
        int allowed = -1;
        if (a.type == "league_enact") {
            Database::Results row;
            std::string sql = "SELECT ID FROM Resolutions WHERE ID=" + num(a.x);
            if (!engine.db->Execute(row, sql.c_str()) || !row.Step()) { err = "league proposal not applicable: unknown resolution ID"; return false; }
        }
        std::string league = "Game.GetActiveLeague()";
        std::string predicate = league + "~=nil and " + league + ":CanPropose(" + num(a.player) + ") and " + league
            + (a.type == "league_enact" ? ":CanProposeEnact(" + num(a.x) + "," + num(a.player) + "," + num(a.y) + ")" : ":CanProposeRepeal(" + num(a.x) + "," + num(a.player) + ")");
        if (!readOnlyScalar(engine.script.state(), predicate, allowed) || allowed != 1) {
            err = "league proposal not applicable: native CanPropose/CanProposeEnact/CanProposeRepeal refused"; return false;
        }
    }
    if (promotionAction(a.type)) {
        CvInterfacePtr<ICvUnit1> u(pl->GetUnit(a.unit)); int id = actionInfo(ctx, a, engine.db), allowed = 0;
        if (!u || u->IsBusy() || id < 0 || !readOnlyScalar(engine.script.state(), lp + ":GetUnitByID(" + num(a.unit) + "):CanPromote(" + num(id) + ",-1)", allowed) || !allowed) {
            err = "promotion not applicable to the owned unit"; return false;
        }
    }
    if (a.type == "move" || a.type == "skip" || a.type == "found" || a.type == "build" || attackAction(a.type)) {
        CvInterfacePtr<ICvUnit1> u(pl->GetUnit(a.unit));
        if (a.type == "move" ? !moveHeadReady(engine, a.player, u.get()) : (!u || !u->ReadyToSelect() || u->IsBusy() || u->MovesLeft() <= 0)) { err = "unit missing or command not applicable"; return false; }
        if (attackAction(a.type)) {
            CvInterfacePtr<ICvPlayer1> enemy(game->GetPlayer((PlayerTypes)a.targetPlayer));
            CvInterfacePtr<ICvUnit1> target(enemy ? enemy->GetUnit(a.targetUnit) : NULL);
            CvInterfacePtr<ICvTeam1> team(ctx->GetTeam(pl->GetTeam()));
            bool hostile = target && team->IsAtWar(target->GetTeam());
            if (!target || !target->IsCombatUnit() || !hostile || target->GetX() != a.x || target->GetY() != a.y) {
                err = "attack target missing, noncombat, not at war, or coordinates mismatch"; return false;
            }
            CvInterfacePtr<ICvMap1> map(ctx->GetMap());
            CvInterfacePtr<ICvPlot1> from(map->GetPlot(u->GetX(), u->GetY()));
            CvInterfacePtr<ICvPlot1> to(map->GetPlot(a.x, a.y));
            int allowed = 0;
            std::string lu = lp + ":GetUnitByID(" + num(a.unit) + ")";
            if (!to || to->IsCity() || !to->IsVisible(pl->GetTeam(), false) || target->IsInvisible(pl->GetTeam(), false) || (a.type == "attack" && !from->IsAdjacent(to.get())) ||
                !readOnlyScalar(engine.script.state(), a.type == "ranged_attack" ? lu + ":CanRangeStrikeAt(" + num(a.x) + "," + num(a.y) + ",true,false)" : lu + ":IsCanAttackWithMoveNow() and not " + lu + ":IsCanAttackRanged() and " + lu + ":CanMoveOrAttackInto(Map.GetPlot(" + num(a.x) + "," + num(a.y) + "),0,1)", allowed) || !allowed) {
                err = "attack requires a visible legal destination (adjacent for melee)"; return false;
            }
            // One enemy combat unit, so the mission cannot silently choose a different defender.
            int defenders = 0;
            for (int i = 0; i < to->GetNumUnits(); ++i) {
                ICvUnit1* other = to->GetUnitByIndex(i);
                if (other && other->IsCombatUnit()) ++defenders;
                if (other) other->Destroy();
            }
            if (defenders != 1) { err = "attack requires exactly one combat unit on target"; return false; }
        }
        if (a.type == "build") {
            int id = actionInfo(ctx, a, engine.db), allowed = 0;
            if (id < 0 || u->GetX() != a.x || u->GetY() != a.y ||
                !readOnlyScalar(engine.script.state(), lp + ":GetUnitByID(" + num(a.unit) + "):CanBuild(Map.GetPlot(" + num(a.x) + "," + num(a.y) + ")," + num(id) + ",0,1)", allowed) || !allowed) {
                err = "build requires an owned ready builder at the target and native CanBuild=true"; return false;
            }
        }
        if (a.type == "found") {
            int allowed = 0;
            if (!readOnlyScalar(engine.script.state(), lp + ":GetUnitByID(" + num(a.unit) + "):CanFound(Map.GetPlot(" + num(u->GetX()) + "," + num(u->GetY()) + "),0)", allowed) || !allowed) {
                err = "found command not applicable"; return false;
            }
        }
        if (a.type == "move" && !paths) {
            CvInterfacePtr<ICvMap1> map(ctx->GetMap());
            if (a.x < 0 || a.y < 0 || a.x >= map->GetGridWidth() || a.y >= map->GetGridHeight()) {
                err = "move destination not applicable: outside map"; return false;
            }
            CvInterfacePtr<ICvPlot1> to(map->GetPlot(a.x, a.y));
            // The mission pathfinder treats the requested tile as a destination, including stacking/territory rules.
            if (!to || (u->GetX() == a.x && u->GetY() == a.y) || !u->CanMoveInto(to.get(), CvUnit::MOVEFLAG_DESTINATION)) {
                err = "move destination not applicable: cannot end movement on target"; return false;
            }
            int canStart = -1;
            std::string lu = lp + ":GetUnitByID(" + num(a.unit) + ")";
            if (!readOnlyScalar(engine.script.state(), lu + ":CanStartMission(" + num(infoType(ctx, "MISSION_MOVE_TO"))
                + "," + num(a.x) + "," + num(a.y) + ",nil,0)", canStart) || canStart != 1) {
                err = "move mission not applicable to the owned unit"; return false;
            }
            // P2 accepts one adjacent step, not a partially executed multi-turn route.
            if (singleStep) {
                CvInterfacePtr<ICvPlot1> from(map->GetPlot(u->GetX(), u->GetY()));
                bool adjacent = from->IsAdjacent(to.get());
                if (!adjacent) { err = "session move requires an adjacent destination"; return false; }
#ifdef CIV5_HOST_X64
                int firstPlot = -2;
                if (!readOnlyScalar(engine.script.state(), lu + ":GetMoveMissionFirstPlot(Map.GetPlot(" + num(a.x) + "," + num(a.y) + "))", firstPlot)) {
                    err = "native move path preview unavailable"; return false;
                }
                if (firstPlot != a.y * map->GetGridWidth() + a.x) {
                    err = "move mission refused: native path first plot=" + num(firstPlot)
                        + " differs from adjacent destination=" + num(a.y * map->GetGridWidth() + a.x); return false;
                }
#endif
            }
        }
    }
    if (a.type == "end_turn") {
        int it = 0;
        for (ICvUnit1* unit = pl->FirstUnit(&it); unit; unit = pl->NextUnit(&it)) {
            int id = unit->GetID(); bool pending = canContinueMission(ctx, unit); unit->Destroy();
            if (pending) { err = "end_turn requires continue_mission for unit " + num(id) + ": saved MOVE_TO can execute and return control"; return false; }
        }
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
    if(a.type=="city_select") {
        if(!journal(ctx,a.phase.c_str(),a.player,a.unit,a.type.c_str(),"{\"x\":"+num(a.x)+",\"y\":"+num(a.y)+"}")) return false;
        if(!cl8CitySelect(ctx,engine,a,true,err)) return false;
    } else if(a.type=="city_update_citizens") {
        if(!journal(ctx,a.phase.c_str(),a.player,a.unit,a.type.c_str(),"{}")) return false;
        ctx->GetNetMessageHandler()->ResponseUpdateCityCitizens((PlayerTypes)a.player,a.unit);
    } else if(cl29Action(a.type)) {
        if(!journal(ctx,a.phase.c_str(),a.player,a.unit,a.type.c_str(),"{\"x\":"+num(a.x)+",\"symbol\":"+jstr(a.checkpoint)+"}")) return false;
        if(!cl29Command(ctx,engine,a,true,err)) return false;
        engine.update(game);
    } else if (cl5Action(a.type) || cl7Action(a.type)) {
        bool trackedUnit=false;
        if(cl7Action(a.type) && g.movedUnit==a.unit) {
            CvInterfacePtr<ICvUnit1> unit(pl->GetUnit(a.unit));
            trackedUnit=unit && !unit->IsDelayedDeathExported();
        }
        if(!journal(ctx,a.phase.c_str(),a.player,a.unit,a.type.c_str(),"{\"x\":"+num(a.x)+",\"y\":"+num(a.y)+",\"symbol\":"+jstr(a.checkpoint)+"}")) return false;
        if(!(cl7Action(a.type)?cl7Command(a,true,err):cl5Command(a,true,err))) return false;
        engine.update(game);
        if(trackedUnit) {
            CvInterfacePtr<ICvUnit1> unit(pl->GetUnit(a.unit));
            if(!unit || unit->IsDelayedDeathExported()) { g.movedUnit=-1; g.movesAfterCommand=-1; }
        }
    } else if (a.type == "checkpoint") {
        if (!journal(ctx, a.phase.c_str(), a.player, -1, "checkpoint", "{\"name\":" + jstr(a.checkpoint) + "}")) return false;
        if (!snapshot(ctx, a.checkpoint.c_str())) { err = "checkpoint write failed"; return false; }
    } else if (a.type == "end_turn") {
        if (!playTurn(ctx, engine, err, false)) return false;
    } else if (a.type == "continue_mission") {
        if (!journal(ctx, a.phase.c_str(), a.player, a.unit, "continue_mission", "{}")) return false;
        ctx->GetNetMessageHandler()->ResponseAutoMission((PlayerTypes)a.player, a.unit);
        for (int frame = 0; frame < 200; ++frame) {
            ICvUnit1* unit = pl->GetUnit(a.unit);
            bool busy = unit && unit->IsBusy();
            if (unit) unit->Destroy();
            if (!busy) break;
            engine.update(game);
        }
    } else if(cityAttackAction(a.type)) {
        if(!executeCityAttack(ctx,engine,a,err)) return false;
    } else if(playerMoveAction(a.type)) {
        CvInterfacePtr<ICvUnit1> before(pl->GetUnit(a.unit));
        int x=before->GetX(),y=before->GetY(),moves=before->MovesLeft();
        if(!journal(ctx,a.phase.c_str(),a.player,a.unit,a.type.c_str(),"{\"x\":"+num(a.x)+",\"y\":"+num(a.y)+",\"mission_flags\":0}")) return false;
        ctx->GetNetMessageHandler()->ResponsePushMission((PlayerTypes)a.player,a.unit,(MissionTypes)infoType(ctx,"MISSION_MOVE_TO"),a.x,a.y,0,false);
        for(int frame=0;frame<200;++frame) {
            engine.update(game);
            CvInterfacePtr<ICvUnit1> unit(pl->GetUnit(a.unit));
            if(!unit || !unit->IsBusy()) break;
        }
        CvInterfacePtr<ICvUnit1> unit(pl->GetUnit(a.unit));
        if(!unit || unit->IsBusy() || ((unit->GetX()==x && unit->GetY()==y) || unit->MovesLeft()>=moves)) { err="native MOVE_TO did not advance; current engine route differs from visible-information preview"; return false; }
        if(a.type!="move_to") {
            int embarked=-1;
            if(!readOnlyScalar(engine.script.state(),"Players["+num(a.player)+"]:GetUnitByID("+num(a.unit)+"):IsEmbarked()",embarked)
                || unit->GetX()!=a.x || unit->GetY()!=a.y || embarked!=(a.type=="embark"?1:0)) { err="native embark/disembark effect mismatch"; return false; }
        }
        g.movedUnit=a.unit; g.movesAfterCommand=unit->MovesLeft();
    } else if (unitOrderAction(a.type)) {
        CvInterfacePtr<ICvUnit1> beforeUnit(pl->GetUnit(a.unit));
        int x=beforeUnit->GetX(),y=beforeUnit->GetY(),moves=beforeUnit->MovesLeft(),upgrade=-1;
        std::string lu="Players["+num(a.player)+"]:GetUnitByID("+num(a.unit)+")";
        std::string plot="Map.GetPlot("+num(x)+","+num(y)+")";
        std::vector<int> beforePlot,afterPlot;
        std::vector<int> beforeUnits;
        if(a.type=="upgrade") {
            int iterator=0;
            for(ICvUnit1* u=pl->FirstUnit(&iterator); u; u=pl->NextUnit(&iterator)) { beforeUnits.push_back(u->GetID()); u->Destroy(); }
        }
        if(a.type=="pillage" && !plotWorkState(engine.script.state(),plot,beforePlot)) { err="pillage plot state unavailable"; return false; }
        if(a.type=="upgrade" && !readOnlyScalar(engine.script.state(),lu+":GetUpgradeUnitType()",upgrade)) { err="native upgrade target unavailable"; return false; }
        if(!journal(ctx,a.phase.c_str(),a.player,a.unit,a.type.c_str(),"{}")) return false;
        if(a.type=="wake") {
            lua_State* L=engine.script.state(); int top=lua_gettop(L);
            std::string code=lu+":SetActivityType(ActivityTypes.ACTIVITY_AWAKE)";
            bool ok=luaL_loadstring(L,code.c_str())==0 && lua_pcall(L,0,0,0)==0;
            lua_settop(L,top); if(!ok) { err="native wake failed"; return false; }
        } else if(a.type=="upgrade") ctx->GetNetMessageHandler()->ResponseDoCommand((PlayerTypes)a.player,a.unit,COMMAND_UPGRADE,-1,-1,false);
        else ctx->GetNetMessageHandler()->ResponsePushMission((PlayerTypes)a.player,a.unit,(MissionTypes)infoType(ctx,unitOrderMission(a.type)),-1,-1,0,false);
        engine.update(game);
        CvInterfacePtr<ICvUnit1> afterUnit(pl->GetUnit(a.unit));
        if(a.type=="upgrade") {
            int iterator=0, replacements=0;
            for(ICvUnit1* u=pl->FirstUnit(&iterator); u; u=pl->NextUnit(&iterator)) {
                if(std::find(beforeUnits.begin(),beforeUnits.end(),u->GetID())==beforeUnits.end() && u->GetUnitType()==upgrade && u->GetX()==x && u->GetY()==y) ++replacements;
                u->Destroy();
            }
            if(afterUnit || replacements!=1) { err="upgrade did not replace the unit with one native upgrade"; return false; }
        } else if(!afterUnit || afterUnit->IsBusy() || afterUnit->GetX()!=x || afterUnit->GetY()!=y) { err="unit order lost or moved the unit"; return false; }
        else if(a.type=="pillage") {
            if(!plotWorkState(engine.script.state(),plot,afterPlot) || beforePlot==afterPlot) { err="pillage did not change native improvement/route state"; return false; }
        } else {
            int activity=-1,expected=a.type=="wake"?ACTIVITY_AWAKE:a.type=="heal"?ACTIVITY_HEAL:a.type=="alert"?ACTIVITY_SENTRY:ACTIVITY_SLEEP;
            if(!readOnlyScalar(engine.script.state(),lu+":GetActivityType()",activity) || activity!=expected || afterUnit->MovesLeft()!=moves) { err="native unit activity or movement effect mismatch"; return false; }
        }
    } else if (a.type == "policy") {
        int id = actionInfo(ctx, a, engine.db), applied = 0;
        if (!journal(ctx, a.phase.c_str(), a.player, -1, "policy", "{\"policy\":" + jstr(a.checkpoint) + "}")) return false;
        ctx->GetNetMessageHandler()->ResponseUpdatePolicies((PlayerTypes)a.player, true, id, true);
        engine.update(game);
        if (!readOnlyScalar(engine.script.state(), "Players[" + num(a.player) + "]:HasPolicy(" + num(id) + ")", applied) || !applied) { err = "policy was not adopted by VP"; return false; }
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
    } else if (a.type == "league_enact" || a.type == "league_repeal") {
        int league = -1, before = -1, after = -1; lua_State* L = engine.script.state();
        std::string count = "Game.GetActiveLeague():GetRemainingProposalsForMember(" + num(a.player) + ")";
        if (!readOnlyScalar(L, "Game.GetActiveLeague():GetID()", league) || !readOnlyScalar(L, count, before) || before < 1) { err = "native proposal budget unavailable"; return false; }
        ICvNetMessageHandler3* net = ctx->GetNetMessageHandler()->QueryInterface<ICvNetMessageHandler3>();
        if (!net) { err = "unsupported: ICvNetMessageHandler3 league proposal interface unavailable"; return false; }
        if (!journal(ctx, a.phase.c_str(), a.player, -1, a.type.c_str(), "{\"resolution\":" + num(a.x) + ",\"choice\":" + num(a.y) + "}")) { net->Destroy(); return false; }
        if (a.type == "league_enact") net->ResponseLeagueProposeEnact((LeagueTypes)league, (ResolutionTypes)a.x, (PlayerTypes)a.player, a.y);
        else net->ResponseLeagueProposeRepeal((LeagueTypes)league, a.x, (PlayerTypes)a.player);
        net->Destroy();
        engine.update(game);
        if (!readOnlyScalar(L, count, after) || after != before - 1) { err = "native league proposal did not consume exactly one proposal"; return false; }
    } else if (a.type == "event_choice") {
        if (!journal(ctx, a.phase.c_str(), a.player, -1, "event_choice", "{\"event\":" + num(a.x) + ",\"choice\":" + num(a.y) + "}")) return false;
        lua_State* L = engine.script.state(); int top = lua_gettop(L);
        std::string lp = "Players[" + num(a.player) + "]";
        std::string code = lp + ":DoEventChoice(" + num(a.y) + "," + num(a.x) + ")";
        bool called = luaL_loadstring(L, code.c_str()) == 0 && lua_pcall(L, 0, 0, 0) == 0;
        if (!called) err = std::string("event choice native call failed: ") + lua_tostring(L, -1);
        lua_settop(L, top); if (!called) return false;
        engine.update(game);
        int active = -1;
        if (!readOnlyScalar(L, lp + ":IsEventActive(" + num(a.x) + ")", active) || active != 0) {
            err = "event choice did not consume the native active event"; return false;
        }
    } else if (a.type == "research" || productionAction(a.type)) {
        int id = actionInfo(ctx, a, engine.db);
        std::string params = a.type == "research" ? "{\"tech\":" + jstr(a.checkpoint) + "}" :
            "{\"city\":" + num(a.unit) + ",\"x\":" + num(a.x) + ",\"y\":" + num(a.y) + ",\"" + (a.type == "train" ? "unit_type" : a.type == "project" ? "project" : a.type == "process" ? "process" : "building") + "\":" + jstr(a.checkpoint) + "}";
        if (!journal(ctx, a.phase.c_str(), a.player, -1, a.type.c_str(), params)) return false;
        if (a.type == "research") ctx->GetNetMessageHandler()->ResponseResearch((PlayerTypes)a.player, (TechTypes)id, 0, false);
        else ctx->GetNetMessageHandler()->ResponseCityPushOrder((PlayerTypes)a.player, a.unit, productionOrder(a.type), id, false, true, true);
        engine.update(game);
        int selected = -1;
        std::string lp = "Players[" + num(a.player) + "]";
        std::string getter = a.type == "research" ? lp + ":GetCurrentResearch()" : lp + ":GetCityByID(" + num(a.unit) + ")" + productionGetter(a.type);
        if (!readOnlyScalar(engine.script.state(), getter, selected) || selected != id) { err = "choice was not applied by VP"; return false; }
    } else if (promotionAction(a.type)) {
        int id = actionInfo(ctx, a, engine.db), applied = 0;
        Database::Results metadata;
        std::string query = "SELECT InstaHeal FROM UnitPromotions WHERE ID=" + num(id);
        if (!engine.db->Execute(metadata, query.c_str()) || !metadata.Step()) { err = "promotion metadata unavailable"; return false; }
        bool instantHeal = metadata.GetInt(0) != 0;
        int beforeLevel = 0;
        std::string lu = "Players[" + num(a.player) + "]:GetUnitByID(" + num(a.unit) + ")";
        if (!readOnlyScalar(engine.script.state(), lu + ":GetLevel()", beforeLevel)) { err = "promotion level unavailable"; return false; }
        if (!journal(ctx, a.phase.c_str(), a.player, a.unit, a.type.c_str(), "{\"promotion\":" + jstr(a.checkpoint) + "}")) return false;
        ctx->GetNetMessageHandler()->ResponseDoCommand((PlayerTypes)a.player, a.unit, COMMAND_PROMOTION, id, -1, false);
        engine.update(game);
        if (!readOnlyScalar(engine.script.state(), instantHeal ? lu + ":GetLevel()==" + num(beforeLevel + 1) : lu + ":IsHasPromotion(" + num(id) + ")", applied) || !applied) {
            err = "promotion ownership was not applied"; return false;
        }
    } else if (attackAction(a.type)) {
        ICvPlayer1* enemy = game->GetPlayer((PlayerTypes)a.targetPlayer);
        ICvUnit1* attacker = pl->GetUnit(a.unit); ICvUnit1* defender = enemy->GetUnit(a.targetUnit);
        int seq = g.combatSequence, damageA = attacker->GetDamage(), damageD = defender->GetDamage(), maxA = 0, maxD = 0;
        if (!readOnlyScalar(engine.script.state(), "Players[" + num(a.player) + "]:GetUnitByID(" + num(a.unit) + "):GetMaxHitPoints()", maxA) ||
            !readOnlyScalar(engine.script.state(), "Players[" + num(a.targetPlayer) + "]:GetUnitByID(" + num(a.targetUnit) + "):GetMaxHitPoints()", maxD)) { err = "combat hit points unavailable"; return false; }
        attacker->Destroy(); defender->Destroy();
        std::string params = "{\"x\":" + num(a.x) + ",\"y\":" + num(a.y) + ",\"target_player\":" + num(a.targetPlayer) + ",\"target_unit\":" + num(a.targetUnit) + "}";
        if (!journal(ctx, a.phase.c_str(), a.player, a.unit, a.type.c_str(), params)) return false;
        ctx->GetNetMessageHandler()->ResponsePushMission((PlayerTypes)a.player, a.unit, (MissionTypes)infoType(ctx, a.type == "ranged_attack" ? "MISSION_RANGE_ATTACK" : "MISSION_MOVE_TO"), a.x, a.y, a.type == "ranged_attack" ? 0 : CvUnit::MOVEFLAG_ATTACK, false);
        engine.update(game);
        for (int i = 0; i < 200 && pl->GetUnit(a.unit) && pl->GetUnit(a.unit)->IsBusy(); ++i) engine.update(game);
        attacker = pl->GetUnit(a.unit); defender = enemy->GetUnit(a.targetUnit);
        // GenerateRangedCombatInfo leaves its attacker final-damage slot at zero; HP stays unchanged.
        int expectedA = a.type == "ranged_attack" ? damageA : g.combatFinalAttacker;
        bool actualA = attacker ? !attacker->IsBusy() && attacker->GetDamage() == expectedA : expectedA >= maxA;
        if (a.type == "ranged_attack" && g.combatFinalAttacker != 0) actualA = false;
        bool actualD = defender ? !defender->IsBusy() && defender->GetDamage() == g.combatFinalDefender : g.combatFinalDefender >= maxD;
        if (g.combatSequence != seq + 1 || g.combatAttackerPlayer != a.player || g.combatAttackerUnit != a.unit ||
            g.combatDefenderPlayer != a.targetPlayer || g.combatDefenderUnit != a.targetUnit || !actualA || !actualD ||
            (g.combatFinalAttacker <= damageA && g.combatFinalDefender <= damageD)) { err = "attack did not resolve the requested combat and damage"; return false; }
        if (attacker) attacker->Destroy(); if (defender) defender->Destroy(); enemy->Destroy();
        if (g.movedUnit == a.unit) { g.movedUnit = -1; g.movesAfterCommand = -1; }
    } else if (a.type == "build") {
        int id = actionInfo(ctx, a, engine.db), before = -1, progress = -1;
        std::string plot = "Map.GetPlot(" + num(a.x) + "," + num(a.y) + ")";
        std::vector<int> beforePlot,afterPlot;
        if(!plotWorkState(engine.script.state(),plot,beforePlot)) { err="build plot state unavailable"; return false; }
        if (!readOnlyScalar(engine.script.state(), plot + ":GetBuildProgress(" + num(id) + ")", before)) { err = "build progress unavailable"; return false; }
        if (!journal(ctx, a.phase.c_str(), a.player, a.unit, "build", "{\"x\":" + num(a.x) + ",\"y\":" + num(a.y) + ",\"build\":" + jstr(a.checkpoint) + "}")) return false;
        ctx->GetNetMessageHandler()->ResponsePushMission((PlayerTypes)a.player, a.unit, (MissionTypes)infoType(ctx, "MISSION_BUILD"), id, -1, 0, false);
        engine.update(game);
        if (!readOnlyScalar(engine.script.state(), plot + ":GetBuildProgress(" + num(id) + ")", progress) ||
            !plotWorkState(engine.script.state(),plot,afterPlot) ||
            (beforePlot==afterPlot && progress <= before)) { err = "build neither advanced nor changed the native improvement/route/feature state"; return false; }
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
        if (CvInterfacePtr<ICvGame1>(ctx->GetGame())->GetGameTurn() != a.turn || CvInterfacePtr<ICvGame1>(ctx->GetGame())->GetActivePlayer() != a.player)
            return stageEnd(false, "action " + num(a.seq) + ": wrong turn or active player");
        if (a.phase == "human_active" && !activateHuman(ctx, engine, err)) return stageEnd(false, err);
        bool ok = resolveActionCity(ctx, a, err) && checkAction(ctx, engine, a, err) && executeAction(ctx, engine, a, err);
        if (!stageEnd(ok, err)) return false;
    }
    stageBegin("command");
    return stageEnd(snapshot(ctx, "after_command"), "snapshot after actions failed");
}
