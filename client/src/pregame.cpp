#include "lua_host.h"
#include <float.h>
namespace c3 {
struct StateMember { const char *name, *field; J::Type type; bool slot; };
static const StateMember members[] = {
    {"Civilization", "civilization", J::Number, true}, {"CivilizationColor", "color", J::Number, true},
    {"LeaderName", "leader_name", J::String, true}, {"CivilizationDescription", "civilization_description", J::String, true},
    {"CivilizationShortDescription", "civilization_short_description", J::String, true},
    {"CivilizationAdjective", "civilization_adjective", J::String, true}, {"NickName", "nickname", J::String, true},
    {"Password", "password", J::String, true}, {"Handicap", "handicap", J::Number, true}, {"SlotStatus", "status", J::Number, true},
    {"GameSpeed", "game_speed", J::Number, false}, {"WorldSize", "world_size", J::Number, false},
    {"Era", "era", J::Number, false}, {"GameType", "game_type", J::Number, false},
    {"MaxTurns", "max_turns", J::Number, false}, {"NumMinorCivs", "num_minor_civs", J::Number, false},
    {"MapScript", "map_script", J::String, false}, {"LoadWBScenario", "load_wb_scenario", J::Bool, false},
    {"QuickCombat", "quick_combat", J::Bool, false}, {"QuickMovement", "quick_movement", J::Bool, false},
    {"InternetGame", "internet", J::Bool, false}, {"PrivateGame", "private_game", J::Bool, false},
    {"PersistSettings", "persist_settings", J::Bool, false}, {"RandomMapScript", "random_map_script", J::Bool, false},
    {"RandomWorldSize", "random_world_size", J::Bool, false}, {"OverrideScenarioHandicap", "override_scenario_handicap", J::Bool, false}
};
static const StateMember *member(const std::string &name) {
    for (size_t i = 0; i < sizeof(members)/sizeof(*members); ++i) if (name == members[i].name) return &members[i];
    return NULL;
}
bool LuaHost::pregameProvider(const std::string &name) {
    if (name.substr(0, 8) != "PreGame.") return false;
    std::string method = name.substr(8);
    // Only the bounded binding surface, not all operations of the DLL interface.
    const char *allowed = "|GetCivilization|GetCivilizationColor|GetLeaderName|GetCivilizationDescription|GetCivilizationShortDescription|"
        "GetCivilizationAdjective|GetNickName|GetPassword|GetGameSpeed|GetWorldSize|GetHandicap|GetSlotStatus|GetMapScript|GetLoadWBScenario|"
        "GetQuickCombat|GetQuickMovement|IsHotSeatGame|IsInternetGame|IsMultiplayerGame|IsRandomMapScript|IsRandomWorldSize|"
        "SetCivilization|SetCivilizationAdjective|SetCivilizationDescription|SetCivilizationShortDescription|SetLeaderName|SetNickName|"
        "SetPassword|SetHandicap|SetSlotStatus|SetEra|SetGameSpeed|SetGameType|SetMaxTurns|SetNumMinorCivs|SetWorldSize|SetMapScript|"
        "SetInternetGame|SetLoadWBScenario|SetOverrideScenarioHandicap|SetPersistSettings|SetPrivateGame|SetRandomMapScript|SetRandomWorldSize|"
        "SetVictory|SetGameOption|ResetGameOptions|ResetMapOptions|ResetSlots|LoadPreGameSettings|";
    return std::string(allowed).find("|" + method + "|") != std::string::npos;
}
static int integer(lua_State *L, int at) {
    require(lua_isnumber(L, at) != 0, "Lua argument error: number required");
    double value = lua_tonumber(L, at);
    require(_finite(value) && value == floor(value) && value >= -2147483648.0 && value <= 2147483647.0, "integer out of range");
    return (int)value;
}
J LuaHost::dataRow(const std::string &table, const J &key) {
    require(table.find_first_not_of("ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz_") == std::string::npos,
            "invalid internal table name");
    J args = J::array(); args.add(key);
    J rows = dataView().query("SELECT * FROM " + table + (key.type == J::String ? " WHERE Type=?" : " WHERE ID=?"), args);
    return rows.a.empty() ? J() : rows[0];
}
int LuaHost::define(const std::string &name) {
    J args = J::array(); args.add(name); J rows = dataView().query("SELECT Value FROM Defines WHERE Name=?", args);
    require(!rows.a.empty() && rows[0]["Value"].type == J::Number, "profile error: missing required Defines." + name);
    return (int)rows[0]["Value"].num();
}
J &LuaHost::slot(int id) {
    const J &bounds = ui.vfs.profile["pregame_bounds"];
    require(bounds["MAX_PLAYERS"].type == J::Number, "profile error: slot bounds required");
    require(id >= 0 && id < bounds["MAX_PLAYERS"].num(), "PreGame slot out of profile bounds");
    require(pregame["slots"].has(J(id).dump()), "profile error: uninitialized PreGame slot");
    return pregame["slots"][J(id).dump()];
}
void LuaHost::setMapScript(const std::string &path) {
    if (pregame["map_script"].str() != path) pregame["map_options"] = J::object();
    pregame["map_script"] = path;
}
void LuaHost::setGameSpeed(int speed) {
    pregame["game_speed"] = speed;
    std::string type = dataRow("GameSpeeds", J(speed))["Type"].str();
    if (type == "GAMESPEED_EPIC") pregame["turn_timer"] = 1;
    else if (type == "GAMESPEED_STANDARD") pregame["turn_timer"] = 3;
    else if (type == "GAMESPEED_QUICK") pregame["turn_timer"] = 4;
}
void LuaHost::setWorldSize(int world) {
    if (dataRow("Worlds", J(world)).type == J::Null) {
        J error = J::object(); error["operation"] = "SetWorldSize"; error["invalid_world"] = world;
        effects["state_changes"].add(error); return;
    }
    pregame["world_size"] = world; resetSlots();
}
void LuaHost::resetSlots() {
    require(pregame["game_type"].num() == 0, "UNKNOWN PreGame.ResetSlots network/hotseat branch");
    J world = dataRow("Worlds", pregame["world_size"]);
    require(world["DefaultPlayers"].type == J::Number, "profile error: Worlds.DefaultPlayers required");
    int count = (int)world["DefaultPlayers"].num(), max = (int)ui.vfs.profile["pregame_bounds"]["MAX_PLAYERS"].num(),
        majors = (int)ui.vfs.profile["pregame_bounds"]["MAX_MAJOR_CIVS"].num();
    int ai = define("AI_HANDICAP"), normal = define("STANDARD_HANDICAP");
    for (int i = 0; i < max; ++i) {
        J &s = slot(i);
        if (i < count) {
            if (s["status"].num() != 3 && s["status"].num() != 1) {
                s["status"] = 1; s["claim"] = 2; s["civilization"] = -1;
            }
            if (i != 0 && s["status"].num() == 1) s["handicap"] = ai;
        } else {
            s = ui.vfs.profile["initial_pregame"]["slots"][J(i).dump()];
            s["civilization"] = -1; s["color"] = -1; s["team"] = i; s["handicap"] = normal;
            s["status"] = i < majors ? 4 : 2; s["claim"] = 0; s["ready"] = false;
            const char *names[] = {"leader_name", "civilization_description", "civilization_short_description", "civilization_adjective", "nickname", "password"};
            for (int k = 0; k < 6; ++k) s[names[k]] = "";
        }
    }
}
void LuaHost::loadPreGameSettings(const std::string &phase) {
    const J &profile = ui.vfs.profile, &settings = profile["settings"]["UserSettings"];
    require(settings.type == J::Object, "profile error: settings input absent");
    J trace = J::object(); trace["phase"] = phase; trace["before"] = pregame;
    int lastCiv = (int)settings["LastCiv"].num(-1); J civilization = dataRow("Civilizations", J(lastCiv));
    if (lastCiv >= 0 && civilization["Playable"].num() != 0) slot(0)["civilization"] = lastCiv;
    int speed = (int)settings["LastSpeed"].num(2);
    int speeds = (int)dataView().query("SELECT COUNT(*) AS n FROM GameSpeeds")[0]["n"].num();
    setGameSpeed(speed < 0 || speed >= speeds ? 0 : speed);
    std::string map = settings["LastMapScript"].str("Assets\\Maps\\Continents.lua"); setMapScript(map);
    require(profile["file_availability"][map].type == J::Bool, "profile error: map availability undeclared: " + map);
    if (!profile["file_availability"][map].boolean()) {
        pregame["random_map_script"] = true; pregame["load_wb_scenario"] = false;
    }
    int world = (int)settings["LastMapSize"].num(2);
    int worlds = (int)dataView().query("SELECT COUNT(*) AS n FROM Worlds")[0]["n"].num();
    setWorldSize(world >= worlds ? 0 : world);
    pregame["random_map_script"] = settings["LastMapScriptRandom"].boolean();
    pregame["random_world_size"] = settings["LastMapSizeRandom"].boolean();
    slot(0)["handicap"] = settings["LastDifficulty"].num(1);
    pregame["persist_settings"] = settings["PersistAdvancedSettings"].boolean(true);
    trace["after_ini"] = pregame;
    if (pregame["persist_settings"].boolean()) {
        const J &history = profile["history"]; std::string path = history["file"].str(); requireOutputPath(path);
        require(hash(readFile(path)) == history["sha256"].str(), "history snapshot hash mismatch");
        Database db(path);
        J base = db.query("SELECT * FROM AdvancedSettings");
        if (!base.a.empty()) {
            const J &row = base[0];
            pregame["num_minor_civs"] = row["NumCityStates"]; pregame["max_turns"] = row["MaxTurns"].num();
            pregame["random_map_script"] = row["MapType"].type == J::Null;
            if (row["MapType"].type != J::Null) setMapScript(row["MapType"].str());
            pregame["random_world_size"] = row["MapSize"].type == J::Null;
            if (row["MapSize"].type != J::Null) setWorldSize((int)dataRow("Worlds", row["MapSize"])["ID"].num());
            setGameSpeed((int)dataRow("GameSpeeds", row["GameSpeed"])["ID"].num());
            pregame["era"] = dataRow("Eras", row["StartEra"])["ID"].num();
        }
        J slots = db.query("SELECT * FROM AdvancedSettings_Civilizations");
        for (size_t i = 0; i < slots.a.size(); ++i) {
            const J &r = slots[i]; J &s = slot((int)r["PlayerId"].num());
            s["team"] = r["TeamId"]; s["civilization"] = dataRow("Civilizations", r["CivilizationType"])["ID"].num(-1);
            s["handicap"] = dataRow("HandicapInfos", r["Difficulty"])["ID"].num();
            s["leader_name"] = r["LeaderName"].str(); s["civilization_description"] = r["CivilizationDescription"].str();
            s["civilization_short_description"] = r["CivilizationShortDescription"].str(); s["civilization_adjective"] = r["CivilizationAdjective"].str();
        }
        pregame["game_options"] = J::object(); pregame["map_options"] = J::object(); pregame["victories"] = J::object();
        J victories = dataView().query("SELECT ID FROM Victories");
        for (size_t i = 0; i < victories.a.size(); ++i) pregame["victories"][victories[i]["ID"].dump()] = true;
        J disabled = db.query("SELECT * FROM AdvancedSettings_DisabledVictoryTypes");
        for (size_t i = 0; i < disabled.a.size(); ++i) {
            require(disabled[i].o.size() == 1, "profile error: disabled-victory schema");
            J r = dataRow("Victories", disabled[i].o.begin()->second);
            require(r["ID"].type == J::Number, "profile error: unknown disabled victory");
            pregame["victories"][r["ID"].dump()] = false;
        }
        const char *tables[] = {"AdvancedSettings_GameOptions", "AdvancedSettings_MapOptions"};
        const char *fields[] = {"game_options", "map_options"};
        for (int t = 0; t < 2; ++t) {
            J rows = db.query(std::string("SELECT Name, Value FROM ") + tables[t]);
            for (size_t i = 0; i < rows.a.size(); ++i) pregame[fields[t]][rows[i]["Name"].str()] = rows[i]["Value"];
        }
    }
    trace["after_advanced"] = pregame;
    const J &options = providerState["committed_options"];
    require(options["GetSinglePlayerQuickCombatEnabled"].type == J::Bool && options["GetSinglePlayerQuickMovementEnabled"].type == J::Bool,
            "profile error: committed single-player quick options required");
    pregame["quick_combat"] = options["GetSinglePlayerQuickCombatEnabled"];
    pregame["quick_movement"] = options["GetSinglePlayerQuickMovementEnabled"];
    pregame["version"] = providerState["cached_version"].str("1.0.3.279 (403694)");
    trace["after"] = pregame; trace["return_arity"] = 0; effects["pregame_loads"].add(trace);
}
void LuaHost::bootstrap() {
    require(providerState["cold_frontend"].boolean(), "M1 requires declared cold FrontEnd profile");
    require(pregame.type == J::Object, "profile error: initial pregame state required");
    const J &modes = providerState["mode_list"];
    require(modes.type == J::Array && !modes.a.empty(), "profile error: full ordered display list required");
    for (size_t i = 0; i < modes.a.size(); ++i) {
        require(modes[i].a.size() == 6, "profile error: six-result display tuple required");
        for (size_t j = 0; j < 6; ++j) require(modes[i][j].type == J::Number, "profile error: numeric display tuple required");
    }
    const char *sets[] = {"committed_options", "cached_options"};
    for (int i = 0; i < 2; ++i) {
        const J &index = providerState[sets[i]]["GetResolution"];
        require(index.type == J::Number && index.n == floor(index.n) && index.n >= 0 && index.n < modes.a.size(),
                "profile error: selected mode index does not belong to supplied ordered list");
    }
    const char *tables[] = {"Worlds", "GameSpeeds", "Civilizations", "Civilization_Leaders", "Leaders", "PlayerColors", "Colors", "Yields", "Units", "Defines"};
    for (int i = 0; i < 10; ++i) dataView().query(std::string("SELECT * FROM ") + tables[i] + " LIMIT 0");
    require(define("MAX_CIV_PLAYERS") < ui.vfs.profile["pregame_bounds"]["MAX_PLAYERS"].num(), "profile error: inclusive EUI slot bound");
    loadPreGameSettings("before FrontEnd construction");
}
int LuaHost::preGame(lua_State *L, Node *, const std::string &name) {
    if (!pregameProvider(name)) return -1;
    std::string method = name.substr(8);
    require(pregame.type == J::Object, "profile error: PreGame state unavailable");
    if (method == "LoadPreGameSettings") { loadPreGameSettings("Lua LoadPreGameSettings"); return 0; }
    if (method == "ResetSlots") { resetSlots(); return 0; }
    if (method == "ResetGameOptions" || method == "ResetMapOptions") {
        pregame[method == "ResetGameOptions" ? "game_options" : "map_options"] = J::object(); return 0;
    }
    if (method == "IsHotSeatGame" || method == "IsMultiplayerGame") {
        lua_pushboolean(L, method == "IsHotSeatGame" ? pregame["game_type"].num() == 2 : pregame["game_type"].num() != 0); return 1;
    }
    if (method == "SetVictory") {
        int id = integer(L, 1); require(dataRow("Victories", J(id)).type != J::Null, "unknown victory ID");
        require(lua_isboolean(L, 2), "victory boolean required"); pregame["victories"][J(id).dump()] = lua_toboolean(L, 2) != 0; return 0;
    }
    if (method == "SetGameOption") {
        require(lua_type(L, 1) == LUA_TSTRING, "named game option required");
        std::string key = lua_tostring(L, 1); require(dataRow("GameOptions", J(key)).type != J::Null, "unknown game option name");
        require(lua_isboolean(L, 2) || lua_isnumber(L, 2), "boolean/integer option required");
        pregame["game_options"][key] = lua_isboolean(L, 2) ? J(lua_toboolean(L, 2) != 0) : J(integer(L, 2)); return 0;
    }
    bool set = method.substr(0, 3) == "Set";
    const StateMember *m = member(method.substr(method.substr(0, 2) == "Is" ? 2 : 3));
    require(m != NULL, "unmapped bounded PreGame member");
    int index = m->slot ? (method == "GetCivilization" || method == "SetCivilization" ? (int)lua_tointeger(L, 1) : integer(L, 1)) : 0;
    J &target = m->slot ? slot(index) : pregame;
    if (!set) {
        require(target[m->field].type == m->type, std::string("profile error: missing/invalid PreGame ") + m->field);
        push(L, target[m->field]); return 1;
    }
    int at = m->slot ? 2 : 1; J value;
    if (m->type == J::Number) value = method == "SetCivilization" ? J((int)lua_tointeger(L, at)) : J(integer(L, at));
    else if (m->type == J::String) { require(lua_type(L, at) == LUA_TSTRING, "string argument required"); value = get(L, at); }
    else { require(lua_isboolean(L, at), "boolean argument required"); value = lua_toboolean(L, at) != 0; }
    if (method == "SetMapScript") setMapScript(value.str());
    else if (method == "SetWorldSize") setWorldSize((int)value.num());
    else if (method == "SetGameSpeed") setGameSpeed((int)value.num());
    else {
        if (method == "SetCivilization" && dataRow("Civilizations", value).type == J::Null) value = -1;
        target[m->field] = value;
        if (method == "SetGameType" && value.num() != 1) pregame["internet"] = false;
    }
    return 0;
}
}
