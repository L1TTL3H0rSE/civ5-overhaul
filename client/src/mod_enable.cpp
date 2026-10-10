#include "lua_host.h"
namespace c3 {
static double versionNumber(const J &value) {
    if (value.type == J::Number) {
        require(value.n >= 0 && value.n <= 2147483647 && floor(value.n) == value.n, "UNKNOWN malformed mod version"); return value.n;
    }
    require(value.type == J::String && !value.s.empty() && value.s.find_first_not_of("0123456789") == std::string::npos,
            "UNKNOWN malformed relationship version");
    double n = atof(value.s.c_str()); require(n <= 2147483647, "relationship version limit"); return n;
}
static std::vector<unsigned> gameVersion(const J &value) {
    require(value.type == J::String, "missing application game version");
    std::vector<unsigned> out; size_t start = 0;
    for (;;) {
        size_t end = value.s.find('.', start); std::string part = value.s.substr(start, end == std::string::npos ? end : end-start);
        double component = versionNumber(J(part)); require(component <= 65535, "game version component limit"); out.push_back((unsigned)component);
        if (end == std::string::npos) break; start = end+1;
    }
    require(out.size() == 4, "game version needs four components"); return out;
}
static bool owner(const J &row, const J &pair) {
    require(row["ModID"].type == J::String, "relationship ModID missing");
    return lower(row["ModID"].str()) == lower(pair[0].str()) && versionNumber(row["Version"]) == versionNumber(pair[1]);
}
static bool interval(double value, const J &row) {
    double lo = versionNumber(row["MinVersion"]), hi = versionNumber(row["MaxVersion"]);
    require(lo <= hi, "UNKNOWN reversed relationship interval"); return value >= lo && value <= hi;
}
static bool matches(const J &pair, const J &row) {
    require(row["RelModId"].type == J::String, "relationship target missing");
    return lower(pair[0].str()) == lower(row["RelModId"].str()) && interval(versionNumber(pair[1]), row);
}
static void closure(const J &proposed, const J &relations, size_t root, std::set<size_t> &found, std::set<size_t> &active) {
    require(active.insert(root).second, "UNKNOWN cyclic mod relationships");
    if (found.insert(root).second)
        for (size_t r = 0; r < relations.a.size(); ++r) {
            const J &row = relations[r]; int type = (int)row["Type"].num();
            if ((type == 1 || type == 2) && owner(row, proposed[root]))
                for (size_t i = 0; i < proposed.a.size(); ++i) if (matches(proposed[i], row)) closure(proposed, relations, i, found, active);
        }
    active.erase(root);
}
int modEnableStatus(const J &state, const J &candidate) {
    require(state["enabled_pairs"].type == J::Array && state["enabled_pairs"].a.size() < 256, "missing/bounded enabled mod set required");
    J proposed = state["enabled_pairs"]; proposed.add(candidate); std::set<std::string> ids;
    for (size_t i = 0; i < proposed.a.size(); ++i) {
        const J &pair = proposed[i]; require(pair.a.size() >= 2 && pair[0].type == J::String && !pair[0].s.empty(), "UNKNOWN malformed mod identity");
        versionNumber(pair[1]);
        if (!ids.insert(lower(pair[0].str())).second) return 2;
    }
    const J &tables = state["relationship_tables"];
    const char *names[] = {"ModRelationships", "DlcRelationships", "GameVersionRelationships", "ModProperties"};
    for (int i = 0; i < 4; ++i) require(tables[names[i]].type == J::Array, "missing relationship table: " + std::string(names[i]));
    for (int i = 0; i < 3; ++i) for (size_t r = 0; r < tables[names[i]].a.size(); ++r) {
        const J &row = tables[names[i]][r];
        require(row["Type"].type == J::Number && (row["Type"].n == -1 || row["Type"].n == 1 || row["Type"].n == 2),
                "UNKNOWN missing/invalid relationship type");
    }
    const J &mods = tables["ModRelationships"], &dlc = tables["DlcRelationships"], &game = tables["GameVersionRelationships"], &properties = tables["ModProperties"];
    std::vector<unsigned> version = gameVersion(state["game_version"]);
    for (int phase = 0; phase < 2; ++phase) {
        int type = phase == 0 ? 2 : -1;
        for (size_t i = 0; i < proposed.a.size(); ++i) {
            for (size_t r = 0; r < game.a.size(); ++r) if (owner(game[r], proposed[i]) && game[r]["Type"].num() == type) {
                std::vector<unsigned> lo = gameVersion(game[r]["MinVersion"]), hi = gameVersion(game[r]["MaxVersion"]);
                require(lo <= hi, "UNKNOWN reversed game-version interval");
                bool contains = lo <= version && version <= hi;
                if ((type == 2 && !contains) || (type == -1 && contains)) return 5;
            }
        }
        if (phase == 0) for (size_t i = 0; i < proposed.a.size(); ++i)
            for (size_t r = 0; r < dlc.a.size(); ++r) if (owner(dlc[r], proposed[i]) && dlc[r]["Type"].num() == 2) {
                const J &packages = state["eligible_packages"]; require(packages.type == J::Array, "UNKNOWN eligible DLC package/version input");
                require(dlc[r]["PackageId"].type == J::String, "DLC relationship ID missing"); bool found = false;
                for (size_t k = 0; k < packages.a.size(); ++k) {
                    require(packages[k]["PackageId"].type == J::String, "eligible package ID missing");
                    if (lower(packages[k]["PackageId"].str()) == lower(dlc[r]["PackageId"].str()) && interval(versionNumber(packages[k]["Version"]), dlc[r])) found = true;
                }
                if (!found) return 3;
            }
        for (size_t i = 0; i < proposed.a.size(); ++i)
            for (size_t r = 0; r < mods.a.size(); ++r) if (owner(mods[r], proposed[i]) && mods[r]["Type"].num() == type) {
                bool found = false;
                for (size_t k = 0; k < proposed.a.size(); ++k) if (matches(proposed[k], mods[r]) && (type == 2 || i != k)) found = true;
                if (type == 2 && !found) return 3;
                if (type == -1 && found) return 1;
            }
    }
    for (size_t i = 0; i < proposed.a.size(); ++i)
        for (size_t r = 0; r < dlc.a.size(); ++r) if (owner(dlc[r], proposed[i]) && dlc[r]["Type"].num() == -1)
            for (size_t k = 0; k < proposed.a.size(); ++k) if (i != k)
                for (size_t s = 0; s < dlc.a.size(); ++s) if (owner(dlc[s], proposed[k]) && dlc[s]["Type"].num() == 2 &&
                    lower(dlc[r]["PackageId"].str()) == lower(dlc[s]["PackageId"].str())) return 1;
    int scenarios = 0; std::vector<double> exclusive(proposed.a.size(), 0);
    for (size_t i = 0; i < proposed.a.size(); ++i)
        for (size_t r = 0; r < properties.a.size(); ++r) if (owner(properties[r], proposed[i])) {
            if (properties[r]["Name"].str() == "FiraxisScenario" && properties[r]["Value"].str() == "1") ++scenarios;
            if (properties[r]["Name"].str() == "Exclusivity") {
                const J &value = properties[r]["Value"];
                exclusive[i] = value.type == J::String && !value.s.empty() && value.s[0] == '-' ?
                    -versionNumber(J(value.s.substr(1))) : versionNumber(value);
            }
        }
    if (scenarios > 1) return 4;
    for (size_t i = 0; i < proposed.a.size(); ++i) if (exclusive[i] > 0) {
        std::set<size_t> allowed, active; closure(proposed, mods, i, allowed, active);
        for (size_t k = 0; k < proposed.a.size(); ++k) if (!allowed.count(k)) {
            std::set<size_t> reverse;
            if (exclusive[i] == 1) closure(proposed, mods, k, reverse, active);
            if (!reverse.count(i)) return 4;
        }
    }
    return 0;
}
J LuaHost::enabledModPairs() {
    if (providerState.has("enabled_pairs")) return providerState["enabled_pairs"];
    J rows = modRows("SELECT ModID, Version FROM Mods WHERE Enabled=1"), pairs = J::array();
    for (size_t i = 0; i < rows.a.size(); ++i) {
        J pair = J::array(); pair.add(rows[i]["ModID"]); pair.add(versionNumber(rows[i]["Version"])); pairs.add(pair);
    }
    return pairs;
}
int LuaHost::canEnableMod(const J &candidate) {
    require(candidate.a.size() >= 2 && candidate[0].type == J::String && !candidate[0].s.empty(), "UNKNOWN malformed candidate");
    versionNumber(candidate[1]);
    J state = J::object(); state["enabled_pairs"] = enabledModPairs();
    // Duplicate IDs are decided before relationship/eligibility inputs are needed.
    for (size_t i = 0; i < state["enabled_pairs"].a.size(); ++i)
        if (lower(state["enabled_pairs"][i][0].str()) == lower(candidate[0].str())) return 2;
    if (providerState.has("relationship_tables")) state["relationship_tables"] = providerState["relationship_tables"];
    else {
        const char *names[] = {"ModRelationships", "DlcRelationships", "GameVersionRelationships", "ModProperties"};
        for (int i = 0; i < 4; ++i) state["relationship_tables"][names[i]] = modRows(std::string("SELECT * FROM ")+names[i]);
    }
    state["game_version"] = providerState.has("game_version") ? providerState["game_version"] : J(versionInfo().substr(0, versionInfo().find(' ')));
    state["eligible_packages"] = providerState["eligible_packages"];
    return modEnableStatus(state, candidate);
}
void modEnableSelfTest() {
    J state = parseJson("{\"enabled_pairs\":[[\"A\",1]],\"game_version\":\"1.0.3.279\",\"eligible_packages\":[],"
        "\"relationship_tables\":{\"ModRelationships\":[],\"DlcRelationships\":[],\"GameVersionRelationships\":[],\"ModProperties\":[]}}");
    J b = parseJson("[\"B\",1]");
    require(modEnableStatus(state, b) == 0 && modEnableStatus(state, parseJson("[\"a\",2]")) == 2, "mod allow and case-insensitive duplicate");
    J &tables = state["relationship_tables"];
    tables["GameVersionRelationships"] = parseJson("[{\"ModID\":\"B\",\"Version\":1,\"Type\":-1,\"MinVersion\":\"1.0.3.279\",\"MaxVersion\":\"1.0.3.279\"}]");
    require(modEnableStatus(state, b) == 5, "inclusive blocked game version"); tables["GameVersionRelationships"] = J::array();
    tables["DlcRelationships"] = parseJson("[{\"ModID\":\"A\",\"Version\":1,\"Type\":-1,\"PackageId\":\"P\",\"MinVersion\":9,\"MaxVersion\":9},"
        "{\"ModID\":\"B\",\"Version\":1,\"Type\":2,\"PackageId\":\"p\",\"MinVersion\":1,\"MaxVersion\":1}]");
    require(modEnableStatus(state, b) == 3, "missing eligible required DLC");
    state["eligible_packages"] = parseJson("[{\"PackageId\":\"P\",\"Version\":1}]");
    require(modEnableStatus(state, b) == 1, "blocked versus required DLC compares ID without interval intersection");
    tables["DlcRelationships"] = J::array();
    tables["ModProperties"] = parseJson("[{\"ModID\":\"B\",\"Version\":1,\"Name\":\"Exclusivity\",\"Value\":\"1\"}]");
    tables["ModRelationships"] = parseJson("[{\"ModID\":\"A\",\"Version\":1,\"Type\":1,\"RelModId\":\"B\",\"MinVersion\":1,\"MaxVersion\":1}]");
    require(modEnableStatus(state, b) == 0, "exclusivity one admits reverse reference");
    tables["ModProperties"][0]["Value"] = "2";
    require(modEnableStatus(state, b) == 4, "exclusivity two rejects reverse-only reference");
    tables["ModProperties"][0]["Value"] = "1";
    tables["ModRelationships"].add(parseJson("{\"ModID\":\"B\",\"Version\":1,\"Type\":1,\"RelModId\":\"A\",\"MinVersion\":1,\"MaxVersion\":1}"));
    bool rejected = false;
    try { modEnableStatus(state, b); } catch (const std::exception &) { rejected = true; }
    require(rejected, "uncontracted relationship cycle diagnosed");
}
}
