// R3: enumerate the engine's loaded type registry, then ask the actual VP legality getters.
#pragma once
#include "observation_events.h"
#include "observation_congress.h"

static std::string observationCandidates(lua_State* L, const std::string& prefix,
                                        const std::string& predicate, bool audit, DiagnosticCoverage& coverage, int* count = NULL) {
    int top = lua_gettop(L);
    lua_getglobal(L, "GameInfoTypes");
    std::map<int, std::string> types;
    bool valid = lua_istable(L, -1) != 0;
    if (valid) {
        lua_pushnil(L);
        while (lua_next(L, -2)) {
            if (lua_type(L, -2) == LUA_TSTRING) {
                std::string symbol = lua_tostring(L, -2);
                if (symbol.compare(0, prefix.size(), prefix) == 0
                    && !(prefix == "POLICY_" && symbol.compare(0, 14, "POLICY_BRANCH_") == 0)) {
                    int id = (int)lua_tointeger(L, -1);
                    if (lua_type(L, -1) != LUA_TNUMBER || id < 0 || types.count(id)) valid = false;
                    types[id] = symbol;
                }
            }
            lua_pop(L, 1);
        }
    }
    lua_settop(L, top);
    if (!valid || types.empty()) return coverage.absent("choices." + prefix, "engine type registry unavailable");
    std::string out = "["; bool first = true;
    for (std::map<int, std::string>::const_iterator i = types.begin(); i != types.end(); ++i) {
        int allowed = -1;
        std::string expression = predicate;
        size_t at = expression.find('$');
        expression.replace(at, 1, num(i->first));
        if (!readOnlyScalar(L, expression, allowed) || (allowed != 0 && allowed != 1))
            return coverage.absent("choices." + prefix, "legality getter unavailable");
        if (allowed && count) ++*count;
        if (audit || allowed) {
            out += std::string(first ? "" : ",") + (audit ? "{\"type\":" : "") + jstr(i->second);
            if (audit) out += std::string(",\"allowed\":") + (allowed ? "true}" : "false}");
            first = false;
        }
    }
    return out + "]";
}

static std::string observationChoices(ICvGameContext1* ctx, lua_State* L, Database::Connection* db, int viewer, bool audit,
                                      DiagnosticCoverage& coverage, std::string& mandatory) {
    std::string lp = "Players[" + num(viewer) + "]";
    int researchCount = 0;
    std::string research = observationCandidates(L, "TECH_", lp + ":CanResearch($,0)", audit, coverage, &researchCount);
    std::string out = "{\"research\":" + research + ",\"policy_branches\":"
        + observationCandidates(L, "POLICY_BRANCH_", lp + ":CanUnlockPolicyBranch($)", audit, coverage)
        + ",\"policies\":" + observationCandidates(L, "POLICY_", lp + ":CanAdoptPolicy($,false)", audit, coverage)
        + ",\"production\":[";
    ICvGame1* game = ctx->GetGame(); ICvPlayer1* player = game->GetPlayer((PlayerTypes)viewer);
    std::map<int, ICvCity1*> cities; int it = 0;
    for (ICvCity1* city = player->FirstCity(&it); city; city = player->NextCity(&it)) cities[city->GetID()] = city;
    std::string requiredCities = "["; bool firstRequired = true;
    for (std::map<int, ICvCity1*>::iterator c = cities.begin(); c != cities.end(); ++c) {
        std::string lc = lp + ":GetCityByID(" + num(c->first) + ")";
        out += std::string(c == cities.begin() ? "" : ",") + "{\"city\":" + num(c->first)
            + ",\"buildings\":" + observationCandidates(L, "BUILDING_", lc + ":CanConstruct($,0,0,0,0)", audit, coverage)
            + ",\"units\":" + observationCandidates(L, "UNIT_", lc + ":CanTrain($,0,0,0,0)", audit, coverage)
            + ",\"projects\":" + observationCandidates(L, "PROJECT_", lc + ":CanCreate($,0,0)", audit, coverage)
            + ",\"processes\":" + observationCandidates(L, "PROCESS_", lc + ":CanMaintain($,0)", audit, coverage) + "}";
        int required = -1;
        if (!readOnlyScalar(L, lc + ":GetOrderQueueLength()==0 and not " + lc + ":IsPuppet()", required))
            coverage.absent("mandatory.production", "city queue getter unavailable");
        if (required == 1) { requiredCities += std::string(firstRequired ? "" : ",") + num(c->first); firstRequired = false; }
        c->second->Destroy();
    }
    int blocking = -2, needsResearch = -1;
    if (!readOnlyScalar(L, lp + ":GetEndTurnBlockingType()", blocking)
        || !readOnlyScalar(L, lp + ":GetNumCities()>0 and " + lp + ":GetCurrentResearch()==-1", needsResearch))
        coverage.absent("mandatory", "player readiness getter unavailable");
    mandatory = std::string("{\"research\":") + (needsResearch == 1 && researchCount > 0 ? "true" : "false")
        + ",\"production\":" + requiredCities + "],\"policy\":"
        + (blocking == ENDTURN_BLOCKING_POLICY || blocking == ENDTURN_BLOCKING_FREE_POLICY ? "true" : "false")
        + ",\"blocking_type\":" + num(blocking) + "}";
    out += "],\"promotions\":[";
    std::map<int, ICvUnit1*> units;
    for (ICvUnit1* u = player->FirstUnit(&it); u; u = player->NextUnit(&it)) units[u->GetID()] = u;
    for (std::map<int, ICvUnit1*>::iterator u = units.begin(); u != units.end(); ++u) {
        out += std::string(u == units.begin() ? "" : ",") + "{\"unit\":" + num(u->first) + ",\"promotions\":"
            + observationCandidates(L, "PROMOTION_", lp + ":GetUnitByID(" + num(u->first) + "):CanPromote($,-1)", audit, coverage) + "}";
        u->second->Destroy();
    }
    player->Destroy(); game->Destroy();
    out += "]";
#ifdef CIV5_HOST_X64
    out += ",\"events\":" + observationEvents(db, L, viewer, audit, coverage);
    out += ",\"congress\":" + observationCongress(db, L, viewer, audit, coverage);
    out += ",\"diplomacy\":[";
    if (g.diplomacyFrom >= 0 && g.diplomacyTo == viewer) {
        out += "{\"from\":" + num(g.diplomacyFrom) + ",\"state\":" + num(g.diplomacyState) + ",\"message\":" + jstr(g.diplomacyMessage) + ",\"options\":[";
        const char* keys[] = {"TXT_KEY_DIPLO_DISCUSS_YES_WORK_TOGETHER", "TXT_KEY_DIPLO_DISCUSS_NO_GO_IT_ALONE"};
        if (g.diplomacyState == DIPLO_UI_STATE_DISCUSS_COOP_WAR) {
            const char* keys[]={"TXT_KEY_DIPLO_DISCUSS_SORRY_NO_INTEREST","TXT_KEY_DIPLO_DISCUSS_HOW_DARE_YOU","TXT_KEY_DIPLO_DISCUSS_COOP_WAR_SOON","TXT_KEY_DIPLO_DISCUSS_COOP_WAR_YES"};
            for(int i=0;i<4;++i) out+=std::string(i?",":"")+"{\"id\":"+num(i+1)+",\"text_key\":"+jstr(keys[i])+",\"text\":"+eventLocalized(L,viewer,keys[i],coverage)+"}";
        }
        else if (g.diplomacyState == DIPLO_UI_STATE_BLANK_DISCUSSION_MEAN_HUMAN) {
            const char* key="TXT_KEY_DIPLO_DISCUSS_MESSAGE_SORRY";
            out += "{\"id\":1,\"text_key\":"+jstr(key)+",\"text\":"+eventLocalized(L,viewer,key,coverage)+"}";
            key="TXT_KEY_DIPLO_DISCUSS_MESSAGE_DEAL";
            out += ",{\"id\":2,\"text_key\":"+jstr(key)+",\"text\":"+eventLocalized(L,viewer,key,coverage)+"}";
        }
        else if (g.diplomacyState == DIPLO_UI_STATE_TRADE_AI_MAKES_OFFER || g.diplomacyState == DIPLO_UI_STATE_TRADE_AI_MAKES_GENEROUS_OFFER) {
            const char* tradeKeys[]={"TXT_KEY_DIPLO_REFUSE","TXT_KEY_DIPLO_ACCEPT","TXT_KEY_DIPLO_MAKE_DEAL_WORK"};
            for(int i=0;i<(g.diplomacyState==DIPLO_UI_STATE_TRADE_AI_MAKES_OFFER?3:2);++i) out+=std::string(i?",":"")+"{\"id\":"+num(i)+",\"text_key\":"+jstr(tradeKeys[i])+",\"text\":"+eventLocalized(L,viewer,tradeKeys[i],coverage)+"}";
        }
        else if (g.diplomacyState != DIPLO_UI_STATE_DISCUSS_WORK_WITH_US) {
            const char* key=g.diplomacyState==DIPLO_UI_STATE_TRADE_AI_MAKES_OFFER ? "TXT_KEY_DIPLO_REFUSE" : "TXT_KEY_BACK_BUTTON";
            out += "{\"id\":0,\"text_key\":"+jstr(key)+",\"text\":" + eventLocalized(L,viewer,key,coverage) + "}";
        }
        else for (int i=0;i<2;++i) out += std::string(i ? "," : "") + "{\"id\":" + num(i+1) + ",\"text_key\":" + jstr(keys[i]) + ",\"text\":" + eventLocalized(L,viewer,keys[i],coverage) + "}";
        out += "]}";
    }
    out += "]";
#endif
    return out + "}";
}
