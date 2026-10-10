// Included after host.cpp's JSON helpers. Only getters and const RNG serialization; see diagnostics.md.
#pragma once
#include "FCrc32.h"

struct DiagnosticCoverage {
    std::vector<std::string> observed;
    std::map<std::string, std::string> missing;
    std::string seen(const std::string& path, const std::string& json) { observed.push_back(path); return json; }
    std::string absent(const std::string& path, const std::string& why) { missing[path] = why; return "null"; }
    std::string json() {
        std::sort(observed.begin(), observed.end());
        std::string out = "{\"observed\": " + jlist(observed) + ", \"missing\": {";
        for (std::map<std::string, std::string>::const_iterator it = missing.begin(); it != missing.end(); ++it)
            out += (it == missing.begin() ? "" : ", ") + jstr(it->first) + ": " + jstr(it->second);
        return out + "}}";
    }
};

static std::string diagnosticUnsigned(unsigned long long value) { char b[32]; sprintf(b, "%llu", value); return b; }

// CvRandom::Serialize writes exactly uint64 seed, uint32 call count, uint32 reset count on the Windows ABI.
// The seed getter remains authoritative; counters are unknown if the serializer does not match this schema.
struct DiagnosticRandomStream : FDataStream {
    unsigned char bytes[16]; unsigned pos; bool valid;
    DiagnosticRandomStream() : pos(0), valid(true) { memset(bytes, 0, sizeof bytes); }
    unsigned int WriteIt(unsigned int n, const void* data) override {
        if (pos <= sizeof bytes && n <= sizeof bytes - pos) memcpy(bytes + pos, data, n);
        else valid = false;
        pos += n; return n;
    }
    unsigned int ReadIt(unsigned int, void*) override { valid = false; return 0; }
    void Skip(unsigned int n) override { valid = false; pos += n; }
    void Rewind() override { valid = false; }
    bool AtEnd() const override { return true; }
    void FastFwd() override { valid = false; }
    unsigned int GetPosition() const override { return pos; }
    unsigned int GetEOF() const override { return pos; }
    void RaiseException(std::exception&) const override { const_cast<DiagnosticRandomStream*>(this)->valid = false; }
};

static std::string diagnosticRandom(ICvGame1* game, DiagnosticCoverage& coverage) {
    ICvRandom1* rng = game->GetRandomNumberGenerator();
    const std::string path = "diagnostics.rng.sync";
    if (!rng) return coverage.absent(path, "ICvGame1::GetRandomNumberGenerator returned null");
    unsigned long long seed = rng->GetSeed(), serializedSeed = 0;
    unsigned calls = 0, resets = 0;
    DiagnosticRandomStream stream;
    rng->Write(stream);
    bool unchanged = rng->GetSeed() == seed;
    rng->Destroy();
    memcpy(&serializedSeed, stream.bytes, 8);
    memcpy(&calls, stream.bytes + 8, 4);
    memcpy(&resets, stream.bytes + 12, 4);
    bool valid = stream.valid && stream.pos == 16 && serializedSeed == seed && unchanged;
    std::string out = "{\"seed\": " + coverage.seen(path + ".seed", jstr(diagnosticUnsigned(seed)));
    out += ", \"call_count\": " + (valid ? coverage.seen(path + ".call_count", diagnosticUnsigned(calls)) : coverage.absent(path + ".call_count", "CvRandom serialization did not match 16-byte seed/call/reset schema"));
    out += ", \"reset_count\": " + (valid ? coverage.seen(path + ".reset_count", diagnosticUnsigned(resets)) : coverage.absent(path + ".reset_count", "CvRandom serialization did not match 16-byte seed/call/reset schema"));
    return out + "}";
}

// The selected Lua getters return integers, booleans or dense arrays of those, never game objects.
static bool diagnosticLuaValue(lua_State* L, int index, std::string& out, int depth = 0) {
    if (lua_type(L, index) == LUA_TBOOLEAN) { out = lua_toboolean(L, index) ? "true" : "false"; return true; }
    if (lua_type(L, index) == LUA_TNUMBER) { out = num(lua_tointeger(L, index)); return true; }
    if (!lua_istable(L, index) || depth > 3) return false;
    int absolute = index < 0 ? lua_gettop(L) + index + 1 : index;
    size_t count = lua_objlen(L, absolute);
    out = "[";
    for (size_t i = 1; i <= count; ++i) {
        lua_rawgeti(L, absolute, (int)i);
        std::string item;
        bool ok = diagnosticLuaValue(L, -1, item, depth + 1);
        lua_pop(L, 1);
        if (!ok) return false;
        out += (i == 1 ? "" : ", ") + item;
    }
    out += "]";
    return true;
}

static std::string diagnosticLua(lua_State* L, const std::string& expression, const std::string& path, DiagnosticCoverage& coverage) {
    if (!L) return coverage.absent(path, "Lua state unavailable");
    int top = lua_gettop(L);
    std::string script = "return " + expression, value;
    bool ok = luaL_loadbuffer(L, script.data(), script.size(), "diagnostics") == 0 && lua_pcall(L, 0, 1, 0) == 0;
    if (ok) ok = diagnosticLuaValue(L, -1, value);
    lua_settop(L, top);
    return ok ? coverage.seen(path, value) : coverage.absent(path, "read-only Lua getter unavailable or returned an unsupported value");
}

// Read one scalar through a public Lua getter, without leaving stack values behind.
static bool readOnlyScalar(lua_State* L, const std::string& expression, int& value) {
    if (!L) return false;
    int top = lua_gettop(L);
    std::string script = "return " + expression;
    bool ok = luaL_loadbuffer(L, script.data(), script.size(), "observation") == 0 && lua_pcall(L, 0, 1, 0) == 0;
    if (ok && lua_type(L, -1) == LUA_TBOOLEAN) value = lua_toboolean(L, -1);
    else if (ok && lua_type(L, -1) == LUA_TNUMBER) value = lua_tointeger(L, -1);
    else ok = false;
    lua_settop(L, top);
    return ok;
}

template<class T> static std::string diagnosticType(T* info) {
    if (!info) return "null";
    std::string result = jstr(info->GetType()); info->Destroy(); return result;
}

// Additive, versioned economy projection. Only living human players; not a player-safe observation API.
static std::string diagnosticProgressBank(lua_State* L, Database::Connection* db, const std::string& object, bool research, const std::string& path, DiagnosticCoverage& coverage) {
    const char* tables[] = { "Technologies", "Units", "Buildings", "Projects", "Processes" };
    std::string out = "["; bool first = true;
    for (int k = research ? 0 : 1; k < (research ? 1 : 5); ++k) {
        Database::Results rows;
        std::string sql = std::string("SELECT ID,Type FROM ") + tables[k] + " ORDER BY ID";
        if (!db || !db->Execute(rows, sql.c_str())) return coverage.absent(path, "progress registry unavailable");
        while (rows.Step()) {
            int id = rows.GetInt(0), value = 0;
            std::string getter = object + (research ? ":GetResearchProgressTimes100(" : ":GetOrderProductionTimes100(" + num(k - 1) + ",") + num(id) + ")";
            if (!readOnlyScalar(L, getter, value)) return coverage.absent(path, "retained progress getter unavailable");
            out += std::string(first ? "" : ",") + "{\"id\":" + num(id) + ",\"type\":" + jstr(rows.GetText(1)) + ",\"progress100\":" + num(value) + "}";
            first = false;
        }
    }
    return coverage.seen(path, out + "]");
}

static std::string diagnosticEconomy(ICvGameContext1* ctx, lua_State* L, Database::Connection* db, DiagnosticCoverage& coverage, int viewer = -1, bool includeInactive = false) {
    bool retained = !strcmp(g.arg("observation-version", "1"), "2");
    std::string out = "{\"version\":1,\"players\":["; bool first = true;
    ICvGame1* game = ctx->GetGame();
    coverage.seen("diagnostics.economy.version", "");
    for (int p = 0; p < MAX_PLAYERS; ++p) {
        ICvPlayer1* player = game->GetPlayer((PlayerTypes)p);
        if ((!player->IsAlive() && !(includeInactive && p == viewer)) || (viewer < 0 ? !player->IsHuman() : p != viewer)) { player->Destroy(); continue; }
        std::string base = "diagnostics.economy.players[id=" + num(p) + "]", lp = "Players[" + num(p) + "]";
        out += std::string(first ? "" : ",") + "{\"id\":" + num(p);
        out += ",\"blocking_type\":" + diagnosticLua(L, lp + ":GetEndTurnBlockingType()", base + ".blocking_type", coverage);
        const std::string pp = base + ".policies";
        out += ",\"policies\":{\"version\":1,\"culture100\":" + diagnosticLua(L, lp + ":GetJONSCultureTimes100()", pp + ".culture100", coverage);
        out += ",\"next_cost\":" + diagnosticLua(L, lp + ":GetNextPolicyCost()", pp + ".next_cost", coverage);
        out += ",\"free\":" + diagnosticLua(L, lp + ":GetNumFreePolicies()", pp + ".free", coverage);
        std::string owned = "["; bool firstPolicy = true, policiesKnown = true;
        for (int i = 0; i < ctx->GetNumPolicyInfos(); ++i) {
            int has = 0;
            if (!readOnlyScalar(L, lp + ":HasPolicy(" + num(i) + ")", has)) { policiesKnown = false; break; }
            if (has) { owned += std::string(firstPolicy ? "" : ",") + diagnosticType(ctx->GetPolicyInfo((PolicyTypes)i)); firstPolicy = false; }
        }
        out += ",\"owned\":" + (policiesKnown ? coverage.seen(pp + ".owned", owned + "]") : coverage.absent(pp + ".owned", "HasPolicy unavailable"));
        out += ",\"branches\":";
        Database::Results branches;
        if (!db || !db->Execute(branches, "SELECT ID,Type,FreePolicy FROM PolicyBranchTypes ORDER BY ID")) out += coverage.absent(pp + ".branches", "policy branch metadata unavailable");
        else {
            out += "["; bool firstBranch = true;
            while (branches.Step()) {
                int id = branches.GetInt(0); const char* opener = branches.GetText(2);
                out += std::string(firstBranch ? "" : ",") + "{\"id\":" + num(id) + ",\"type\":" + jstr(branches.GetText(1));
                out += ",\"opener\":" + (opener ? jstr(opener) : "null");
                out += ",\"unlocked\":" + diagnosticLua(L, lp + ":IsPolicyBranchUnlocked(" + num(id) + ")", pp + ".branches[id=" + num(id) + "].unlocked", coverage) + "}";
                firstBranch = false;
            }
            out += "]"; coverage.seen(pp + ".branches", "");
        }
        if (retained) {
            out += ",\"finishers\":["; bool firstFinisher = true;
            Database::Results finishers;
            if (!db->Execute(finishers, "SELECT Type,FreeFinishingPolicy FROM PolicyBranchTypes WHERE FreeFinishingPolicy IS NOT NULL ORDER BY ID")) coverage.absent(pp + ".finishers", "finisher metadata unavailable");
            else while (finishers.Step()) {
                Database::Results required;
                if (!db->Execute(required, "SELECT Type FROM Policies WHERE PolicyBranchType=? ORDER BY ID") || !required.Bind(1, finishers.GetText(0))) { coverage.absent(pp + ".finishers", "policy branch members unavailable"); break; }
                out += std::string(firstFinisher ? "" : ",") + "{\"type\":" + jstr(finishers.GetText(1)) + ",\"policies\":[";
                bool firstMember = true;
                while (required.Step()) { out += std::string(firstMember ? "" : ",") + jstr(required.GetText(0)); firstMember = false; }
                out += "]}"; firstFinisher = false;
            }
            out += "]";
        }
        out += "}"; coverage.seen(pp + ".version", "");
        int tech = -1;
        out += ",\"research\":";
        if (!readOnlyScalar(L, lp + ":GetCurrentResearch()", tech)) out += coverage.absent(base + ".research", "GetCurrentResearch unavailable");
        else {
            out += "{\"id\":" + num(tech) + ",\"type\":" + (tech < 0 ? "null" : diagnosticType(ctx->GetTechInfo((TechTypes)tech)));
            out += ",\"progress100\":" + (tech < 0 ? "null" : diagnosticLua(L, lp + ":GetResearchProgressTimes100(" + num(tech) + ")", base + ".research.progress100", coverage));
            out += ",\"cost\":" + (tech < 0 ? "null" : diagnosticLua(L, lp + ":GetResearchCost(" + num(tech) + ")", base + ".research.cost", coverage)) + "}";
            coverage.seen(base + ".research.id", ""); coverage.seen(base + ".research.type", "");
        }
        if (retained) {
            out += ",\"research_bank\":" + diagnosticProgressBank(L, db, lp, true, base + ".research_bank", coverage);
            Database::Results projects;
            if (!db->Execute(projects, "SELECT ID,Type FROM Projects ORDER BY ID")) out += ",\"project_counts\":" + coverage.absent(base + ".project_counts", "project registry unavailable");
            else {
                out += ",\"project_counts\":["; bool firstProject = true;
                while (projects.Step()) {
                    int id = projects.GetInt(0);
                    out += std::string(firstProject ? "" : ",") + "{\"id\":" + num(id) + ",\"type\":" + jstr(projects.GetText(1)) + ",\"count\":"
                        + diagnosticLua(L, "Teams[" + num(player->GetTeam()) + "]:GetProjectCount(" + num(id) + ")", base + ".project_counts", coverage) + "}";
                    firstProject = false;
                }
                out += "]";
            }
        }
        ICvTeam1* team = ctx->GetTeam(player->GetTeam());
        std::vector<TechTypes> techs(ctx->GetNumTechInfos());
        int count = techs.empty() ? 0 : team->GetTechs(&techs[0], (unsigned)techs.size());
        out += ",\"known_techs\":[";
        for (int t = 0; t < count; ++t) out += std::string(t ? "," : "") + diagnosticType(ctx->GetTechInfo(techs[t]));
        team->Destroy(); coverage.seen(base + ".known_techs", "");
        out += "],\"cities\":[";
        std::map<int, ICvCity1*> cities; int it = 0;
        for (ICvCity1* city = player->FirstCity(&it); city; city = player->NextCity(&it)) cities[city->GetID()] = city;
        for (std::map<int, ICvCity1*>::iterator c = cities.begin(); c != cities.end(); ++c) {
            ICvCity1* city = c->second;
            std::string path = base + ".cities[id=" + num(c->first) + "]", lc = lp + ":GetCityByID(" + num(c->first) + ")";
            out += std::string(c == cities.begin() ? "" : ",") + "{\"id\":" + num(c->first) + ",\"owner\":" + num(city->GetOwner());
            out += ",\"x\":" + num(city->GetX()) + ",\"y\":" + num(city->GetY()) + ",\"production\":";
            int building = -1, unit = -1, project = -1, process = -1;
            bool known = readOnlyScalar(L, lc + ":GetProductionBuilding()", building) && readOnlyScalar(L, lc + ":GetProductionUnit()", unit)
                && readOnlyScalar(L, lc + ":GetProductionProject()", project) && readOnlyScalar(L, lc + ":GetProductionProcess()", process);
            if (!known || (!retained && (project >= 0 || process >= 0))) out += coverage.absent(path + ".production", "production getter unavailable or unobserved project/process");
            else {
                int id = building >= 0 ? building : unit >= 0 ? unit : project >= 0 ? project : process;
                std::string type = building >= 0 ? diagnosticType(ctx->GetBuildingInfo((BuildingTypes)building)) : unit >= 0 ? diagnosticType(ctx->GetUnitInfo((UnitTypes)unit)) : "null";
                if (project >= 0 || process >= 0) {
                    Database::Results row;
                    std::string sql = std::string("SELECT Type FROM ") + (project >= 0 ? "Projects" : "Processes") + " WHERE ID=" + num(id);
                    if (!db->Execute(row, sql.c_str()) || !row.Step()) type = coverage.absent(path + ".production.type", "production registry unavailable");
                    else type = jstr(row.GetText(0));
                }
                out += "{\"kind\":" + jstr(building >= 0 ? "building" : unit >= 0 ? "unit" : project >= 0 ? "project" : process >= 0 ? "process" : "none") + ",\"id\":" + num(id);
                out += ",\"type\":" + type;
                out += ",\"progress100\":" + (id < 0 ? "null" : diagnosticLua(L, lc + ":GetProductionTimes100()", path + ".production.progress100", coverage));
                out += ",\"cost\":" + (id < 0 ? "null" : diagnosticLua(L, lc + ":GetProductionNeeded()", path + ".production.cost", coverage)) + "}";
                coverage.seen(path + ".production.kind", ""); coverage.seen(path + ".production.id", ""); coverage.seen(path + ".production.type", "");
            }
            std::string buildings = "["; bool firstBuilding = true, allKnown = true;
            for (int b = 0; b < ctx->GetNumBuildingInfos(); ++b) {
                int amount = 0;
                if (!readOnlyScalar(L, lc + ":GetNumBuilding(" + num(b) + ")", amount)) { allKnown = false; break; }
                if (amount > 0) { buildings += std::string(firstBuilding ? "" : ",") + diagnosticType(ctx->GetBuildingInfo((BuildingTypes)b)); firstBuilding = false; }
            }
            out += ",\"built_buildings\":" + (allKnown ? coverage.seen(path + ".built_buildings", buildings + "]") : coverage.absent(path + ".built_buildings", "GetNumBuilding unavailable"));
            if (retained) out += ",\"production_bank\":" + diagnosticProgressBank(L, db, lc, false, path + ".production_bank", coverage);
            out += "}";
            coverage.seen(path + ".id", ""); coverage.seen(path + ".owner", ""); coverage.seen(path + ".x", ""); coverage.seen(path + ".y", "");
            city->Destroy();
        }
        out += "]}"; coverage.seen(base + ".id", ""); player->Destroy(); first = false;
    }
    game->Destroy();
    return out + "]}";
}

static std::string diagnosticOptions(ICvGameContext1* ctx, DiagnosticCoverage& coverage) {
    ICvPreGame1* pre = ctx->GetPreGame();
    if (!pre) return coverage.absent("diagnostics.options", "ICvPreGame1 unavailable");
    std::map<std::string, int> gameOptions, mapOptions;
    for (int i = 0; i < ctx->GetNumGameOptionInfos(); ++i) {
        ICvGameOptionInfo1* info = ctx->GetGameOptionInfo((GameOptionTypes)i);
        if (!info) { coverage.absent("diagnostics.options.game[" + num(i) + "]", "game option info unavailable"); continue; }
        std::string key = info->GetType();
        int value;
        // The string overload caches absent defaults after turn zero. The hash overload only reads them.
        // FStringHash is a DLL-local wrapper of this already-linked FireWorks CRC (CvGlobals.cpp:73-77).
        if (pre->GetGameOption((GameOptionTypes)g_CRC32.Calc(key.data(), (int)key.size()), value)) gameOptions[key] = value;
        else coverage.absent("diagnostics.options.game." + key, "game option unavailable");
        info->Destroy();
    }
    for (int kind = 0; kind < 2; ++kind) {
        unsigned count = kind ? pre->GetMapOptionCount() : pre->GetGameOptionCount();
        for (unsigned i = 0; i < count; ++i) {
            char key[1024] = {}; int value;
            bool ok = kind ? pre->GetMapOption(i, key, sizeof key - 1, value) : pre->GetGameOption(i, key, sizeof key - 1, value);
            if (ok) (kind ? mapOptions : gameOptions)[key] = value;
            else coverage.absent(std::string("diagnostics.options.") + (kind ? "map" : "game") + "[" + num(i) + "]", "option name/value unavailable");
        }
    }
    std::string out = "{\"game\": " + jmap(gameOptions) + ", \"map\": " + jmap(mapOptions);
    out += ", \"game_speed\": " + num(pre->gameSpeed()) + ", \"start_era\": " + num(pre->era());
    out += ", \"world_size\": " + num(pre->worldSize()) + ", \"game_type\": " + num(pre->gameType());
    out += ", \"map_seed\": " + diagnosticUnsigned(pre->mapRandomSeed()) + ", \"sync_seed\": " + diagnosticUnsigned(pre->syncRandomSeed());
    pre->Destroy();
    return coverage.seen("diagnostics.options", out + "}");
}

static std::string diagnosticMap(lua_State* L, const std::string& teamIds, DiagnosticCoverage& coverage) {
    std::string out = "{\"grid_size\": " + diagnosticLua(L, "{Map.GetGridSize()}", "diagnostics.map.grid_size", coverage);
    out += ", \"team_ids\": " + coverage.seen("diagnostics.map.team_ids", "[" + teamIds + "]");
    // Lua's BasicLuaMethod does not preserve C++ default arguments: explicitly request cached values.
    // IsCoastalLand hardcodes (-1, true, false); IsRevealed(team, false) reads the team's actual bit.
    std::string expression = "(function() local teams={" + teamIds + "} local plots={} "
        "for i=0,Map.GetNumPlots()-1 do local p=Map.GetPlotByIndex(i) local revealed={} "
        "for j,t in ipairs(teams) do revealed[j]=p:IsRevealed(t,false) end "
        "plots[i+1]={i,p:IsFreshWater(true),p:IsLake(true),p:IsCoastalLand(),revealed} end "
        "return plots end)()";
    return out + ", \"plots\": " + diagnosticLua(L, expression, "diagnostics.map.plots", coverage) + "}";
}

// Bounded work observation: owned plots and plots occupied by a living human's units.
// Cached yields and raw work thresholds; never CanBuild/CalculateYield or lazy unit build selection.
static std::string diagnosticWork(ICvGameContext1* ctx, lua_State* L, DiagnosticCoverage& coverage) {
    int build = ctx->GetInfoTypeForString("BUILD_FARM", true);
    ICvBuildInfo1* info = build < 0 ? NULL : ctx->GetBuildInfo((BuildTypes)build);
    if (!info || std::string(info->GetType()) != "BUILD_FARM") {
        if (info) info->Destroy();
        return coverage.absent("diagnostics.work", "BUILD_FARM metadata unavailable");
    }
    int improvement = info->GetImprovement(); info->Destroy();
    std::string improvementType = diagnosticType(ctx->GetImprovementInfo((ImprovementTypes)improvement));
    if (improvementType != "\"IMPROVEMENT_FARM\"") return coverage.absent("diagnostics.work", "farm improvement metadata unavailable");
    std::vector<int> humans; std::map<int, bool> occupied;
    ICvMap1* map = ctx->GetMap();
    for (int p = 0; p < MAX_PLAYERS; ++p) {
        ICvPlayer1* player = CvInterfacePtr<ICvGame1>(ctx->GetGame())->GetPlayer((PlayerTypes)p);
        if (!player) continue;
        if (player->IsAlive() && player->IsHuman()) {
            humans.push_back(p); int it = 0;
            for (ICvUnit1* u = player->FirstUnit(&it); u; u = player->NextUnit(&it)) {
                occupied[map->PlotNum(u->GetX(), u->GetY())] = true; u->Destroy();
            }
        }
        player->Destroy();
    }
    std::string out = "{\"version\":1,\"build\":{\"id\":" + num(build) + ",\"type\":\"BUILD_FARM\",\"improvement_id\":" + num(improvement) + ",\"improvement_type\":" + improvementType + "},\"plots\":[";
    bool first = true;
    for (int i = 0; i < map->NumPlots(); ++i) {
        ICvPlot1* plot = map->GetPlotByIndex(i);
        int owner = plot->GetOwner();
        if (!occupied.count(i) && std::find(humans.begin(), humans.end(), owner) == humans.end()) { plot->Destroy(); continue; }
        int x, y; plot->GetPosition(x, y);
        int imp = plot->GetImprovementType();
        std::string base = "diagnostics.work.plots[index=" + num(i) + "]", lp = "Map.GetPlotByIndex(" + num(i) + ")";
        out += std::string(first ? "" : ",") + "{\"index\":" + num(i) + ",\"x\":" + num(x) + ",\"y\":" + num(y) + ",\"owner\":" + num(owner);
        out += ",\"improvement_id\":" + num(imp) + ",\"improvement_type\":" + (imp < 0 ? "null" : diagnosticType(ctx->GetImprovementInfo((ImprovementTypes)imp)));
        out += ",\"pillaged\":" + std::string(plot->IsImprovementPillaged() ? "true" : "false");
        out += ",\"yields\":" + diagnosticLua(L, "{" + lp + ":GetYield(0)," + lp + ":GetYield(1)," + lp + ":GetYield(2)}", base + ".yields", coverage);
        out += ",\"progress\":" + num(plot->GetBuildProgress((BuildTypes)build)) + ",\"build_time\":[";
        for (size_t p = 0; p < humans.size(); ++p)
            out += std::string(p ? "," : "") + "{\"player\":" + num(humans[p]) + ",\"value\":" + num(plot->GetBuildTime((BuildTypes)build, (PlayerTypes)humans[p])) + "}";
        out += "]}"; coverage.seen(base, ""); first = false; plot->Destroy();
    }
    map->Destroy(); coverage.seen("diagnostics.work", "");
    return out + "]}";
}

static std::string diagnosticCombat(ICvGameContext1* ctx, lua_State* L, Database::Connection* db, DiagnosticCoverage& coverage) {
    std::string out = "{\"version\":1,\"promotion_types\":[";
    const char* types[] = {"PROMOTION_SHOCK_1", "PROMOTION_DRILL_1"};
    for (int i = 0; i < 2; ++i) {
        int id = ctx->GetInfoTypeForString(types[i], true);
        if (id < 0) return coverage.absent("diagnostics.combat", "supported promotion metadata unavailable");
        out += std::string(i ? "," : "") + "{\"id\":" + num(id) + ",\"type\":" + jstr(types[i]) + "}";
    }
    out += "]";
    if (!strcmp(g.arg("observation-version", "1"), "2")) {
        Database::Results rows;
        if (!db || !db->Execute(rows, "SELECT ID,Type,InstaHeal,Leader,MaxHitPointsChange,MaxHitPointsModifier FROM UnitPromotions ORDER BY ID"))
            return coverage.absent("diagnostics.combat", "promotion catalog unavailable");
        out += ",\"promotion_catalog\":["; bool firstType = true;
        while (rows.Step()) {
            if (rows.GetInt(5)) return coverage.absent("diagnostics.combat", "unqualified promotion max HP modifier");
            out += std::string(firstType ? "" : ",") + "{\"id\":" + num(rows.GetInt(0)) + ",\"type\":" + jstr(rows.GetText(1))
                + ",\"insta_heal\":" + (rows.GetInt(2) ? "true" : "false") + ",\"leader\":" + (rows.GetInt(3) ? "true" : "false")
                + ",\"max_hp_change\":" + num(rows.GetInt(4)) + "}";
            firstType = false;
        }
        out += "]";
    }
    out += ",\"units\":["; bool first = true;
    for (int p = 0; p < MAX_PLAYERS; ++p) {
        ICvPlayer1* player = CvInterfacePtr<ICvGame1>(ctx->GetGame())->GetPlayer((PlayerTypes)p);
        if (!player) continue;
        int it = 0; std::vector<ICvUnit1*> units;
        if (player->IsAlive()) for (ICvUnit1* u = player->FirstUnit(&it); u; u = player->NextUnit(&it)) units.push_back(u);
        std::sort(units.begin(), units.end(), ById());
        for (size_t index = 0; index < units.size(); ++index) {
            int id = units[index]->GetID(); units[index]->Destroy();
            std::string lu = "Players[" + num(p) + "]:GetUnitByID(" + num(id) + ")", base = "diagnostics.combat.units[player=" + num(p) + ",id=" + num(id) + "]";
            out += std::string(first ? "" : ",") + "{\"player\":" + num(p) + ",\"id\":" + num(id);
            const char* names[] = {"max_hp", "experience100", "level", "promotion_ready", "in_combat"};
            const char* methods[] = {"GetMaxHitPoints", "GetExperienceTimes100", "GetLevel", "IsPromotionReady", "IsInCombat"};
            for (int k = 0; k < 5; ++k) out += "," + jstr(names[k]) + ":" + diagnosticLua(L, lu + ":" + methods[k] + "()", base + "." + names[k], coverage);
            std::string owned = "(function() local u=" + lu + " local t={} for i=0," + num(ctx->GetNumPromotionInfos() - 1) + " do if u:IsHasPromotion(i) then t[#t+1]=i end end return t end)()";
            out += ",\"promotions\":" + diagnosticLua(L, owned, base + ".promotions", coverage) + "}";
            first = false;
        }
        player->Destroy();
    }
    coverage.seen("diagnostics.combat", "");
    out += "],\"events\":[";
    for (size_t i = 0; i < g.combatEvents.size(); ++i) out += std::string(i ? "," : "") + g.combatEvents[i];
    return out + "],\"last_event\":" + g.lastCombat + "}";
}

static std::string diagnosticCityHealth(ICvGameContext1* ctx, lua_State* L, DiagnosticCoverage& coverage) {
    std::string out = "{\"version\":1,\"cities\":["; bool first = true;
    for (int p = 0; p < MAX_PLAYERS; ++p) {
        ICvPlayer1* player = CvInterfacePtr<ICvGame1>(ctx->GetGame())->GetPlayer((PlayerTypes)p);
        if (!player) continue;
        std::map<int, ICvCity1*> cities; int it = 0;
        if (player->IsAlive()) for (ICvCity1* c = player->FirstCity(&it); c; c = player->NextCity(&it)) cities[c->GetID()] = c;
        for (std::map<int, ICvCity1*>::iterator c = cities.begin(); c != cities.end(); ++c) {
            std::string path = "diagnostics.city_health.cities[player=" + num(p) + ",id=" + num(c->first) + "]";
            out += std::string(first ? "" : ",") + "{\"player\":" + num(p) + ",\"id\":" + num(c->first);
            out += ",\"damage\":" + diagnosticLua(L, "Players[" + num(p) + "]:GetCityByID(" + num(c->first) + "):GetDamage()", path + ".damage", coverage);
            out += ",\"max_hp\":" + num(c->second->GetMaxHitPoints());
            if (!strcmp(g.arg("observation-version", "1"), "2")) {
                out += ",\"max_hp_components\":[";
                for (int k = 0; k < 3; ++k) out += std::string(k ? "," : "") + diagnosticLua(L,
                    "Players[" + num(p) + "]:GetCityByID(" + num(c->first) + "):GetMaxHitPointsComponent(" + num(k) + ")", path + ".max_hp_components", coverage);
                out += "]";
            }
            out += "}";
            coverage.seen(path + ".max_hp", ""); first = false; c->second->Destroy();
        }
        player->Destroy();
    }
    coverage.seen("diagnostics.city_health", "");
    out += "],\"changes\":[";
    for (size_t i = 0; i < g.cityDamageEvents.size(); ++i) out += std::string(i ? "," : "") + g.cityDamageEvents[i];
    return out + "]}";
}

static std::string diagnosticProductionDecay(ICvGameContext1* ctx, lua_State* L, Database::Connection* db, DiagnosticCoverage& coverage) {
    const std::string path = "diagnostics.production_decay";
    std::string out = "{\"rules\":[";
    for (int order = 0; order < 2; ++order) {
        const char* prefix = order ? "BUILDING" : "UNIT";
        Database::Results limits;
        std::string sql = std::string("SELECT a.Value,b.Value FROM Defines a,Defines b WHERE a.Name='") + prefix + "_PRODUCTION_DECAY_TIME' AND b.Name='" + prefix + "_PRODUCTION_DECAY_PERCENT'";
        if (!db || !db->Execute(limits, sql.c_str()) || !limits.Step()) return coverage.absent(path, "production decay rules unavailable");
        out += std::string(order ? "," : "") + "{\"order\":" + num(order) + ",\"after\":" + num(limits.GetInt(0)) + ",\"percent\":" + num(limits.GetInt(1)) + "}";
    }
    out += "],\"cities\":["; bool first = true;
    for (int p = 0; p < MAX_PLAYERS; ++p) {
        ICvPlayer1* player = CvInterfacePtr<ICvGame1>(ctx->GetGame())->GetPlayer((PlayerTypes)p);
        if (!player) continue;
        if (player->IsAlive() && player->IsHuman()) {
            int it = 0;
            for (ICvCity1* c = player->FirstCity(&it); c; c = player->NextCity(&it)) {
                out += std::string(first ? "" : ",") + "{\"player\":" + num(p) + ",\"city\":" + num(c->GetID()) + ",\"orders\":[";
                std::string city = "Players[" + num(p) + "]:GetCityByID(" + num(c->GetID()) + ")";
                Database::Results rows; bool firstOrder = true;
                if (!db->Execute(rows, "SELECT 0 AS Kind,ID,Type FROM Units UNION ALL SELECT 1,ID,Type FROM Buildings ORDER BY Kind,ID")) return coverage.absent(path, "production decay registry unavailable");
                while (rows.Step()) {
                    int turns = -1;
                    if (!readOnlyScalar(L, city + ":GetOrderProductionDecayTurns(" + num(rows.GetInt(0)) + "," + num(rows.GetInt(1)) + ")", turns)) return coverage.absent(path, "production decay clock unavailable");
                    out += std::string(firstOrder ? "" : ",") + "{\"type\":" + jstr(rows.GetText(2)) + ",\"turns\":" + num(turns) + "}";
                    firstOrder = false;
                }
                out += "]}"; first = false; c->Destroy();
            }
        }
        player->Destroy();
    }
    return coverage.seen(path, out + "]}");
}

static std::string diagnostics(ICvGameContext1* ctx, lua_State* L, Database::Connection* db) {
    DiagnosticCoverage coverage;
    ICvGame1* game = ctx->GetGame();
    std::string out = "{\"rng\": {\"sync\": " + diagnosticRandom(game, coverage);
    out += ", \"map\": " + coverage.absent("diagnostics.rng.map", "PreGameRng is serialized in CvGame but has no ICv/Lua state getter; no offset scanning");
    out += ", \"async\": " + coverage.absent("diagnostics.rng.async", "UiRng in CvGlobals has no ICv/Lua state getter and is not in CvGame serialization");
    out += ", \"generic\": " + coverage.absent("diagnostics.rng.generic", "GenericRng pool has no public enumerator; do not create or probe generators");
    out += ", \"lua_math\": " + coverage.absent("diagnostics.rng.lua_math", "Lua runtime PRNG state has no getter; mod Lua is outside this host scenario");
    out += "}, \"options\": " + diagnosticOptions(ctx, coverage);
    out += ", \"debug_mode\": " + diagnosticLua(L, "Game.IsDebugMode()", "diagnostics.debug_mode", coverage);
    out += ", \"ai\": {\"players\": [";
    bool first = true;
    for (int p = 0; p < MAX_PLAYERS; ++p) {
        ICvPlayer1* player = game->GetPlayer((PlayerTypes)p);
        if (!player) continue;
        if (!player->IsEverAlive()) { player->Destroy(); continue; }
        std::string base = "diagnostics.ai.players[id=" + num(p) + "]", luaPlayer = "Players[" + num(p) + "]";
        out += std::string(first ? "" : ", ") + "{\"id\": " + num(p) + ", \"team\": " + num(player->GetTeam());
        out += ", \"leader\": " + num(player->GetLeaderType()) + ", \"handicap\": " + num(player->GetHandicapType());
        const char* keys[] = { "personality", "grand_strategy", "economic_strategies", "military_strategies", "current_research", "observer" };
        const char* getters[] = { "GetPersonalityType()", "GetGrandStrategy()", "GetEconomicStrategies()", "GetMilitaryStrategies()", "GetCurrentResearch()", "IsObserver()" };
        for (int k = 0; k < 6; ++k) {
            std::string expression = luaPlayer + ":" + getters[k];
            if (k >= 1 && k <= 3) expression = "{" + expression + "}"; // preserve both return values
            out += ", " + jstr(keys[k]) + ": " + diagnosticLua(L, expression, base + "." + keys[k], coverage);
        }
        out += ", \"player_options\": [";
        for (int i = 0; i < NUM_PLAYEROPTION_TYPES; ++i) out += std::string(i ? ", " : "") + (player->IsOption((PlayerOptionTypes)i) ? "true" : "false");
        out += "], \"units\": [";
        std::map<int, ICvUnit1*> units; int it = 0;
        for (ICvUnit1* unit = player->FirstUnit(&it); unit; unit = player->NextUnit(&it)) units[unit->GetID()] = unit;
        for (std::map<int, ICvUnit1*>::iterator u = units.begin(); u != units.end(); ++u) {
            ICvUnit1* unit = u->second;
            std::string unitPath = base + ".units[id=" + num(u->first) + "]", luaUnit = luaPlayer + ":GetUnitByID(" + num(u->first) + ")";
            out += std::string(u == units.begin() ? "" : ", ") + "{\"id\": " + num(u->first);
            out += ", \"ai_type\": " + diagnosticLua(L, luaUnit + ":GetUnitAIType()", unitPath + ".ai_type", coverage);
            out += ", \"activity\": " + diagnosticLua(L, luaUnit + ":GetActivityType()", unitPath + ".activity", coverage);
            ICvMissionData1* mission = unit->GetHeadMissionData();
            out += ", \"mission\": ";
            if (mission) {
                out += "{\"type\": " + num(mission->GetMissionType()) + ", \"data1\": " + num(mission->GetData1()) + ", \"data2\": " + num(mission->GetData2());
                out += ", \"flags\": " + num(mission->GetFlags()) + ", \"push_turn\": " + num(mission->GetPushTurn()) + "}";
                mission->Destroy();
            } else out += "[]"; // observed empty queue, distinct from an unavailable getter
            coverage.seen(unitPath + ".mission", "");
            out += "}";
            unit->Destroy();
        }
        out += "]}";
        coverage.seen(base + ".id", ""); coverage.seen(base + ".team", "");
        coverage.seen(base + ".leader", ""); coverage.seen(base + ".handicap", "");
        coverage.seen(base + ".player_options", "");
        player->Destroy(); first = false;
    }
    out += "], \"found_values\": " + coverage.absent("diagnostics.ai.found_values", "AI_foundValue invokes updatePlotFoundValues; observing it would change caches");
    out += ", \"tactical_state\": " + coverage.absent("diagnostics.ai.tactical_state", "full tactical/operational caches and flavor state are not exposed by selected getters") + "}";
    out += ", \"teams\": ["; first = true;
    std::string teamIds;
    for (int t = 0; t < MAX_TEAMS; ++t) {
        ICvTeam1* team = ctx->GetTeam((TeamTypes)t);
        if (!team) continue;
        if (!team->IsAlive()) { team->Destroy(); continue; }
        teamIds += std::string(first ? "" : ", ") + num(t);
        out += std::string(first ? "" : ", ") + "{\"id\": " + num(t) + ", \"era\": " + num(team->GetCurrentEra()) + ", \"leader\": " + num(team->GetLeaderID());
        out += ", \"met\": [";
        for (int other = 0; other < MAX_TEAMS; ++other) out += std::string(other ? ", " : "") + (team->IsHasMet((TeamTypes)other) ? "true" : "false");
        out += "], \"at_war\": [";
        for (int other = 0; other < MAX_TEAMS; ++other) out += std::string(other ? ", " : "") + (team->IsAtWar((TeamTypes)other) ? "true" : "false");
        // GetTechs decrements capacity per DB tech examined, so capacity must be all techs, not known tech count.
        std::vector<TechTypes> techs(ctx->GetNumTechInfos());
        int count = techs.empty() ? 0 : team->GetTechs(&techs[0], (unsigned)techs.size());
        out += "], \"techs\": [";
        for (int i = 0; i < count; ++i) out += std::string(i ? ", " : "") + num(techs[i]);
        out += "]}";
        coverage.seen("diagnostics.teams[id=" + num(t) + "]", "");
        team->Destroy(); first = false;
    }
    out += "]";
    out += ", \"map\": " + diagnosticMap(L, teamIds, coverage);
    out += ", \"economy\": " + diagnosticEconomy(ctx, L, db, coverage);
    out += ", \"work\": " + diagnosticWork(ctx, L, coverage);
    out += ", \"combat\": " + diagnosticCombat(ctx, L, db, coverage);
    out += ", \"city_health\": " + diagnosticCityHealth(ctx, L, coverage);
    if (!strcmp(g.arg("observation-version", "1"), "2")) {
        out += ",\"world_estimated_cities\":"+diagnosticLua(L,"Map.GetEstimatedNumCities()","diagnostics.world_estimated_cities",coverage);
        std::string refunds="[";
        for (size_t i=0;i<g.productionRefunds.size();++i) refunds += std::string(i?",":"")+g.productionRefunds[i];
        out += ",\"production_refunds\":"+coverage.seen("diagnostics.production_refunds",refunds+"]");
    }
    if (!strcmp(g.arg("observation-version", "1"), "2")) out += ", \"production_decay\": " + diagnosticProductionDecay(ctx, L, db, coverage);
    coverage.absent("diagnostics.team_observers", "ICvTeam1 and Lua Team expose no observer getter; player observer state is observed separately");
    coverage.absent("diagnostics.rng.stateless_extra_inputs", "CvGame::randCore derives from options.map_seed, turn and per-call CvSeeder; per-call inputs require a decision trace");
    coverage.absent("serialized.game_teams_players", "raw block hashes include identified pointer/uninitialized bytes; semantic projection does not cover every serialized field");
    game->Destroy();
    return out + ", \"coverage\": " + coverage.json() + "}";
}
