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

static std::string diagnostics(ICvGameContext1* ctx, lua_State* L) {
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
    coverage.absent("diagnostics.team_observers", "ICvTeam1 and Lua Team expose no observer getter; player observer state is observed separately");
    coverage.absent("diagnostics.rng.stateless_extra_inputs", "CvGame::randCore derives from options.map_seed, turn and per-call CvSeeder; per-call inputs require a decision trace");
    coverage.absent("serialized.game_teams_players", "raw block hashes include identified pointer/uninitialized bytes; semantic projection does not cover every serialized field");
    game->Destroy();
    return out + ", \"coverage\": " + coverage.json() + "}";
}
