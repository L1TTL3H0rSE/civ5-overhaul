// Explicit viewer projection, separate from diagnostics. See diagnostics.md for sources and limits.
#pragma once
#include "observation_choices.h"
#include "observation_details.h"

static std::string observationTerminal(ICvGameContext1* ctx, lua_State* L, int viewer,
                                        bool& restricted, bool& active, DiagnosticCoverage& coverage) {
    ICvGame1* game = ctx->GetGame(); ICvPlayer1* player = game->GetPlayer((PlayerTypes)viewer);
    int team = player->GetTeam(), winner = -2, victory = -2;
    bool observer = false;
    for (int p = 0; p < MAX_PLAYERS; ++p) {
        ICvPlayer1* member = game->GetPlayer((PlayerTypes)p);
        if (member && member->GetTeam() == team) {
            int value = -1;
            if (!readOnlyScalar(L, "Players[" + num(p) + "]:IsObserver()", value))
                coverage.absent("terminal.observer", "observer getter unavailable");
            observer = observer || value == 1;
        }
        if (member) member->Destroy();
    }
    if (!readOnlyScalar(L, "Game.GetWinner()", winner) || !readOnlyScalar(L, "Game.GetVictory()", victory)
        || winner < -1 || winner >= MAX_TEAMS || victory < -1 || victory >= ctx->GetNumVictoryInfos()) {
        player->Destroy(); game->Destroy();
        return coverage.absent("terminal.reason", "winner/victory getter unavailable");
    }
    bool alive = player->IsAlive();
    std::string state = observer ? "observer" : !alive ? "defeated" : winner == team ? "victory" : winner >= 0 ? "defeated" : "alive";
    restricted = observer || !alive; active = state == "alive";
    std::string out = "{\"state\":" + jstr(state) + ",\"reason\":{\"alive\":" + (alive ? "true" : "false")
        + ",\"observer\":" + (observer ? "true" : "false") + ",\"game_state\":" + num(game->GetGameState())
        + ",\"winner_team\":" + num(winner) + ",\"victory\":"
        + (victory == -1 ? "null" : diagnosticType(ctx->GetVictoryInfo((VictoryTypes)victory))) + "}}";
    player->Destroy(); game->Destroy();
    return out;
}

static std::string observationOwner(int owner, int viewer, const std::map<int, int>& contacts) {
    return owner == NO_PLAYER || owner == viewer || contacts.count(owner) ? num(owner) : "null";
}

static std::string observationPromotions(ICvGameContext1* ctx, lua_State* L, const std::string& unit, DiagnosticCoverage& coverage) {
    int top = lua_gettop(L);
    std::string script = "local u=" + unit + " local t={} for i=0," + num(ctx->GetNumPromotionInfos()-1)
        + " do if u:IsHasPromotion(i) then t[#t+1]=i end end return t";
    bool ok = luaL_loadbuffer(L, script.data(), script.size(), "observation") == 0 && lua_pcall(L, 0, 1, 0) == 0 && lua_istable(L, -1);
    std::string out = "[";
    if (ok) for (size_t i = 1; i <= lua_objlen(L, -1); ++i) {
        lua_rawgeti(L, -1, (int)i);
        int id = (int)lua_tointeger(L, -1);
        ok = lua_type(L, -1) == LUA_TNUMBER && id >= 0 && id < ctx->GetNumPromotionInfos();
        lua_pop(L, 1);
        if (!ok) break;
        out += std::string(i > 1 ? "," : "") + diagnosticType(ctx->GetPromotionInfo((PromotionTypes)id));
    }
    lua_settop(L, top);
    return ok ? out + "]" : coverage.absent("own.unit.promotions", "promotion getter unavailable");
}

static std::string observationCity(ICvCity1* city, lua_State* L, DiagnosticCoverage& coverage) {
    std::string path = "Players[" + num(city->GetOwner()) + "]:GetCityByID(" + num(city->GetID()) + ")";
    return "\"id\":" + num(city->GetID()) + ",\"x\":" + num(city->GetX()) + ",\"y\":" + num(city->GetY())
        + ",\"name\":" + jstr(city->GetName()) + ",\"pop\":" + num(city->GetPopulation())
        + ",\"damage\":" + diagnosticLua(L, path + ":GetDamage()", "city.damage", coverage)
        + ",\"max_hp\":" + num(city->GetMaxHitPoints());
}

static bool playerObservation(ICvGameContext1* ctx, lua_State* L, Database::Connection* db, int viewer,
                              std::string& out, std::string& err) {
    CL9_SCOPE(Observe)
    int debug = -1;
    if (!readOnlyScalar(L, "Game.IsDebugMode()", debug) || debug) { err = "player observation requires non-debug game"; return false; }
    Database::Results flags;
    if (!db || !db->Execute(flags, "SELECT COUNT(*) FROM UnitPromotions WHERE HiddenNationality <> 0 OR AlwaysHostile <> 0")
        || !flags.Step() || flags.GetInt(0) != 0) {
        err = "player observation does not support hidden-nationality/always-hostile metadata"; return false;
    }
    ICvGame1* game = ctx->GetGame();
    ICvPlayer1* own = game->GetPlayer((PlayerTypes)viewer);
    bool v2 = !strcmp(g.arg("observation-version", "1"), "2");
    if (!own || (!v2 && !own->IsAlive())) { if (own) own->Destroy(); game->Destroy(); err = "observation viewer is not alive"; return false; }
    DiagnosticCoverage coverage;
    bool restricted = false, active = true;
    std::string terminal = v2 ? observationTerminal(ctx, L, viewer, restricted, active, coverage) : "";
    TeamTypes teamId = own->GetTeam();
    ICvTeam1* team = ctx->GetTeam(teamId);
    std::map<int, int> contacts, playerTeams;
    std::map<int, bool> observerTeams, everAlive;
    std::string contactJson = "[";
    // A single observer member makes the whole team an observer. Never use IsHasMet's observer bypass.
    bool valid = true;
    for (int p = 0; p < MAX_PLAYERS; ++p) {
        ICvPlayer1* player = game->GetPlayer((PlayerTypes)p);
        if (!player) continue;
        int observer = -1;
        bool known = readOnlyScalar(L, "Players[" + num(p) + "]:IsObserver()", observer);
        if (!known) { valid = false; player->Destroy(); break; }
        playerTeams[p] = player->GetTeam(); everAlive[p] = player->IsEverAlive();
        if (observer) observerTeams[player->GetTeam()] = true;
        player->Destroy();
    }
    valid = valid && (v2 || !observerTeams.count(teamId));
    if (valid && !restricted) for (std::map<int, int>::const_iterator p = playerTeams.begin(); p != playerTeams.end(); ++p) {
        if (p->first == viewer || !everAlive[p->first] || observerTeams.count(p->second) || !team->IsHasMet((TeamTypes)p->second)) continue;
        contactJson += std::string(contacts.empty() ? "" : ",") + "{\"player\":" + num(p->first) + ",\"team\":" + num(p->second)
            + ",\"at_war\":" + (team->IsAtWar((TeamTypes)p->second) ? "true" : "false") + "}";
        contacts[p->first] = p->second;
    }
    team->Destroy();
    if (!valid) { own->Destroy(); game->Destroy(); err = "player observation requires a known non-observer team"; return false; }
    ICvMap1* map = ctx->GetMap();
    out = "{\"version\":" + std::string(g.arg("observation-version", "1")) + ",\"turn\":" + num(game->GetGameTurn()) + ",\"viewer\":{\"player\":" + num(viewer)
        + ",\"team\":" + num(teamId) + ",\"can_issue_commands\":"
        + (active && own->IsHuman() && own->IsTurnActive() && game->GetActivePlayer() == viewer ? "true" : "false")
        + "},\"map\":{\"width\":" + num(map->GetGridWidth()) + ",\"height\":" + num(map->GetGridHeight()) + "},\"own\":{\"units\":[";
    std::map<int, ICvUnit1*> units; int it = 0;
    for (ICvUnit1* u = own->FirstUnit(&it); u; u = own->NextUnit(&it)) units[u->GetID()] = u;
    for (std::map<int, ICvUnit1*>::iterator i = units.begin(); i != units.end(); ++i) {
        ICvUnit1* u = i->second;
        std::string lu = "Players[" + num(viewer) + "]:GetUnitByID(" + num(u->GetID()) + ")";
        out += std::string(i == units.begin() ? "" : ",") + "{\"id\":" + num(u->GetID()) + ",\"type\":" + jstr(typeName(ctx, u->GetUnitType()))
            + ",\"x\":" + num(u->GetX()) + ",\"y\":" + num(u->GetY()) + ",\"moves\":" + num(u->MovesLeft())
            + ",\"damage\":" + num(u->GetDamage()) + ",\"max_hp\":" + num(u->GetMaxHitPoints());
        const char* keys[] = { "experience100", "level", "promotion_ready" };
        const char* getters[] = { "GetExperienceTimes100()", "GetLevel()", "IsPromotionReady()" };
        for (int k = 0; k < 3; ++k) out += "," + jstr(keys[k]) + ":" + diagnosticLua(L, lu + ":" + getters[k], "own.unit." + std::string(keys[k]), coverage);
        out += ",\"promotions\":" + observationPromotions(ctx, L, lu, coverage) + "}";
        u->Destroy();
    }
    out += "],\"cities\":[";
    std::map<int, ICvCity1*> cities;
    for (ICvCity1* c = own->FirstCity(&it); c; c = own->NextCity(&it)) cities[c->GetID()] = c;
    for (std::map<int, ICvCity1*>::iterator i = cities.begin(); i != cities.end(); ++i) {
        out += std::string(i == cities.begin() ? "" : ",") + "{" + observationCity(i->second, L, coverage) + "}";
        i->second->Destroy();
    }
    out += "],\"economy\":" + diagnosticEconomy(ctx, L, db, coverage, viewer, v2);
    if (v2) out += ",\"details\":" + observationDetails(ctx, L, db, viewer, coverage);
    out += "},\"contacts\":" + contactJson + "],\"plots\":[";
    bool first = true;
    for (int i = 0; i < map->NumPlots(); ++i) {
        ICvPlot1* plot = map->GetPlotByIndex(i);
        if (restricted || !plot->IsRevealed(teamId, false)) { plot->Destroy(); continue; }
        int x, y, owner = -1, route = -1; plot->GetPosition(x, y);
        std::string lp = "Map.GetPlotByIndex(" + num(i) + ")";
        if (!readOnlyScalar(L, lp + ":GetRevealedOwner(" + num(teamId) + ",false)", owner)
            || !readOnlyScalar(L, lp + ":GetRevealedRouteType(" + num(teamId) + ",false)", route))
            coverage.absent("plots.cached", "revealed plot getters unavailable");
        bool visible = plot->IsVisible(teamId, false);
        out += std::string(first ? "" : ",") + "{\"x\":" + num(x) + ",\"y\":" + num(y) + ",\"visible\":" + (visible ? "true" : "false")
            + ",\"owner\":" + observationOwner(owner, viewer, contacts) + ",\"improvement\":" + num(plot->GetRevealedImprovementType(teamId, false))
            + ",\"route\":" + num(route) + ",\"current\":";
        if (!visible) out += "null";
        else out += "{\"plot_type\":" + num(plot->GetPlotType()) + ",\"terrain\":" + num(plot->GetTerrainType())
            + ",\"feature\":" + num(plot->GetFeatureType()) + ",\"resource\":" + num(plot->GetResourceType(teamId))
            + ",\"improvement_pillaged\":" + (plot->IsImprovementPillaged() ? "true" : "false")
            + ",\"route_pillaged\":" + (plot->IsRoutePillaged() ? "true" : "false")
            + (v2 ? ",\"symbols\":" + observationSymbols(ctx, plot->GetTerrainType(), plot->GetFeatureType(),
                plot->GetResourceType(teamId), plot->GetRevealedImprovementType(teamId, false))
                + ",\"river_edges\":" + observationRiverEdges(L, lp, coverage) : "") + "}";
        out += "}"; first = false; plot->Destroy();
    }
    std::string foreignUnits = "[", foreignCities = "["; bool firstUnit = true, firstCity = true;
    for (int p = 0; p < MAX_PLAYERS; ++p) {
        if (p == viewer || restricted) continue;
        ICvPlayer1* player = game->GetPlayer((PlayerTypes)p);
        if (!player) continue;
        units.clear(); cities.clear();
        for (ICvUnit1* u = player->FirstUnit(&it); u; u = player->NextUnit(&it)) units[u->GetID()] = u;
        for (std::map<int, ICvUnit1*>::iterator i = units.begin(); i != units.end(); ++i) {
            ICvUnit1* u = i->second; ICvPlot1* plot = u->GetPlot();
            if (plot && plot->IsVisible(teamId, false) && !u->IsInvisible(teamId, false)) {
                foreignUnits += std::string(firstUnit ? "" : ",") + "{\"owner\":" + observationOwner(p, viewer, contacts)
                    + ",\"id\":" + num(u->GetID()) + ",\"type\":" + jstr(typeName(ctx, u->GetUnitType()))
                    + ",\"x\":" + num(u->GetX()) + ",\"y\":" + num(u->GetY()) + ",\"damage\":" + num(u->GetDamage())
                    + ",\"max_hp\":" + num(u->GetMaxHitPoints()) + "}";
                firstUnit = false;
            }
            if (plot) plot->Destroy(); u->Destroy();
        }
        for (ICvCity1* c = player->FirstCity(&it); c; c = player->NextCity(&it)) cities[c->GetID()] = c;
        for (std::map<int, ICvCity1*>::iterator i = cities.begin(); i != cities.end(); ++i) {
            ICvCity1* c = i->second; ICvPlot1* plot = map->GetPlot(c->GetX(), c->GetY());
            if (plot && plot->IsVisible(teamId, false)) {
                foreignCities += std::string(firstCity ? "" : ",") + "{\"owner\":" + observationOwner(p, viewer, contacts)
                    + "," + observationCity(c, L, coverage) + "}";
                firstCity = false;
            }
            if (plot) plot->Destroy(); c->Destroy();
        }
        player->Destroy();
    }
    out += "],\"visible_units\":" + foreignUnits + "],\"visible_cities\":" + foreignCities + "]";
    if (!strcmp(g.arg("observation-version", "1"), "2")) {
        std::string mandatory;
        out += ",\"choices\":" + observationChoices(ctx, L, db, viewer, false, coverage, mandatory);
        out += ",\"mandatory\":" + mandatory;
        out += ",\"terminal\":" + terminal;
    }
    out += "}\n";
    map->Destroy(); own->Destroy(); game->Destroy();
    if (!coverage.missing.empty()) { err = "player observation getter missing: " + coverage.missing.begin()->first; return false; }
    return true;
}

// Full-world audit belongs to the verifier, never to the Observation DTO. Its Lua visibility path
// independently checks projection filtering; it still shares the underlying VP getters, not a second engine.
static bool observationAudit(ICvGameContext1* ctx, lua_State* L, Database::Connection* db, std::string& out) {
    DiagnosticCoverage coverage;
    ICvGame1* game = ctx->GetGame(); ICvMap1* map = ctx->GetMap();
    out = "{\"version\":1,\"turn\":" + num(game->GetGameTurn()) + ",\"plots\":[";
    for (int i = 0; i < map->NumPlots(); ++i) {
        ICvPlot1* plot = map->GetPlotByIndex(i); int x, y; plot->GetPosition(x, y);
        out += std::string(i ? "," : "") + "{\"x\":" + num(x) + ",\"y\":" + num(y)
            + ",\"plot_type\":" + num(plot->GetPlotType()) + ",\"terrain\":" + num(plot->GetTerrainType())
            + ",\"feature\":" + num(plot->GetFeatureType()) + ",\"resource\":" + num(plot->GetResourceType())
            + ",\"improvement_pillaged\":" + (plot->IsImprovementPillaged() ? "true" : "false")
            + ",\"route_pillaged\":" + (plot->IsRoutePillaged() ? "true" : "false") + "}";
        plot->Destroy();
    }
    out += "],\"viewers\":[";
    for (size_t v = 0; v < g.observePlayers.size(); ++v) {
        int viewer = g.observePlayers[v]; ICvPlayer1* player = game->GetPlayer((PlayerTypes)viewer);
        int team = player->GetTeam(); player->Destroy();
        out += std::string(v ? "," : "") + "{\"player\":" + num(viewer) + ",\"team\":" + num(team) + ",\"plots\":[";
        for (int i = 0; i < map->NumPlots(); ++i) {
            ICvPlot1* plot = map->GetPlotByIndex(i); int x, y; plot->GetPosition(x, y); plot->Destroy();
            std::string lp = "Map.GetPlotByIndex(" + num(i) + ")";
            out += std::string(i ? "," : "") + "{\"x\":" + num(x) + ",\"y\":" + num(y);
            const char* keys[] = { "revealed", "visible", "owner", "improvement", "route", "resource" };
            const char* getters[] = { "IsRevealed", "IsVisible", "GetRevealedOwner", "GetRevealedImprovementType", "GetRevealedRouteType", "GetResourceType" };
            for (int k = 0; k < 6; ++k)
                out += "," + jstr(keys[k]) + ":" + diagnosticLua(L, lp + ":" + getters[k] + "(" + num(team) + ",false)", "audit.plot." + std::string(keys[k]), coverage);
            if (!strcmp(g.arg("observation-version", "1"), "2")) {
                int visible = -1, terrain = -1, feature = -1, resource = -1, improvement = -1;
                if (!readOnlyScalar(L, lp + ":IsVisible(" + num(team) + ",false)", visible)) coverage.absent("audit.symbols", "visibility unavailable");
                out += ",\"symbols\":";
                if (!visible) out += "null";
                else {
                    if (!readOnlyScalar(L, lp + ":GetTerrainType()", terrain) || !readOnlyScalar(L, lp + ":GetFeatureType()", feature)
                        || !readOnlyScalar(L, lp + ":GetResourceType(" + num(team) + ")", resource)
                        || !readOnlyScalar(L, lp + ":GetRevealedImprovementType(" + num(team) + ",false)", improvement))
                        coverage.absent("audit.symbols", "plot metadata unavailable");
                    out += observationSymbols(ctx, terrain, feature, resource, improvement);
                }
                out += ",\"river_edges\":" + (visible ? observationRiverEdges(L, lp, coverage) : "null");
            }
            out += "}";
        }
        out += "],\"units\":["; bool first = true;
        for (int p = 0; p < MAX_PLAYERS; ++p) {
            player = game->GetPlayer((PlayerTypes)p); if (!player) continue;
            std::map<int, ICvUnit1*> units; int it = 0;
            if (player->IsAlive()) for (ICvUnit1* u = player->FirstUnit(&it); u; u = player->NextUnit(&it)) units[u->GetID()] = u;
            for (std::map<int, ICvUnit1*>::iterator u = units.begin(); u != units.end(); ++u) {
                std::string lu = "Players[" + num(p) + "]:GetUnitByID(" + num(u->first) + ")";
                out += std::string(first ? "" : ",") + "{\"player\":" + num(p) + ",\"id\":" + num(u->first)
                    + ",\"invisible\":" + diagnosticLua(L, lu + ":IsInvisible(" + num(team) + ",false,1)", "audit.unit.invisible", coverage) + "}";
                first = false; u->second->Destroy();
            }
            player->Destroy();
        }
        out += "]";
        if (!strcmp(g.arg("observation-version", "1"), "2")) {
            std::string mandatory;
            out += ",\"choices\":" + observationChoices(ctx, L, db, viewer, true, coverage, mandatory);
            out += ",\"mandatory\":" + mandatory;
            bool restricted, active;
            out += ",\"terminal\":" + observationTerminal(ctx, L, viewer, restricted, active, coverage);
            out += ",\"own_details\":" + observationDetails(ctx, L, db, viewer, coverage);
        }
        out += "}";
    }
    out += "]}\n"; game->Destroy(); map->Destroy();
    if (!coverage.missing.empty()) { fail("observation audit getter unavailable: " + coverage.missing.begin()->first); return false; }
    return true;
}

static bool writeObservationFile(const std::string& file, const std::string& json) {
    FILE* f = fopen((std::string(g.arg("out")) + "\\" + file).c_str(), "wb");
    if (!f) { fail("cannot write observation artifact"); return false; }
    size_t wrote = fwrite(json.data(), 1, json.size(), f); int closed = fclose(f);
    if (wrote != json.size() || closed) { fail("observation artifact write failed"); return false; }
    return true;
}

static bool writePlayerObservations(ICvGameContext1* ctx, lua_State* L, Database::Connection* db, const char* name) {
    for (size_t i = 0; i < g.observePlayers.size(); ++i) {
        std::string json, err;
        if (!playerObservation(ctx, L, db, g.observePlayers[i], json, err)) { fail(err); return false; }
        std::string file = "obs_" + std::string(name) + "_p" + num(g.observePlayers[i]) + ".json";
        if (!writeObservationFile(file, json)) return false;
    }
    if (!g.observePlayers.empty()) {
        std::string audit;
        if (!observationAudit(ctx, L, db, audit) || !writeObservationFile("observation_audit_" + std::string(name) + ".json", audit)) return false;
    }
    return true;
}
