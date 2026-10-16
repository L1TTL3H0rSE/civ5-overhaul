#include "assets.h"
namespace c3 {
// Client-only owner policy (decision 103). The core's save/DB mod registry is unchanged.
J clientModExclusions() {
    return parseJson("[{\"id\":\"170c8ed1-b516-4fe2-b571-befeac39d220\",\"version\":39,"
        "\"name\":\"Ingame Editor (v 39)\",\"reason\":\"owner decision 103: editor not needed\"}]");
}
bool clientModExcluded(const J &profile, const J &id, const J &version) {
    const J &list = profile["client_mod_exclusions"];
    for (size_t i = 0; i < list.a.size(); ++i)
        if (lower(id.str()) == lower(list[i]["id"].str()) &&
            (version.type == J::String ? version.str() == list[i]["version"].dump() :
             version.num(-1) == list[i]["version"].num())) return true;
    return false;
}
static bool excludedPath(const std::string &path, const std::vector<std::string> &roots) {
    std::string normalized = lower(path); std::replace(normalized.begin(), normalized.end(), '\\', '/');
    for (size_t i = 0; i < roots.size(); ++i)
        if (normalized.compare(0, roots[i].size(), roots[i]) == 0) return true;
    return false;
}
static void filterPaths(J &rows, const std::vector<std::string> &roots) {
    for (size_t i = 0; i < rows.a.size();) {
        const J &row = rows[i];
        std::string path = row.type == J::String ? row.str() : row[row.has("evaluated_path") ? "evaluated_path" : "path"].str();
        if (excludedPath(path, roots)) rows.a.erase(rows.a.begin() + i); else ++i;
    }
}
J selectClientMods(const J &input) {
    if (input["client_mod_exclusions"].a.empty()) return input;
    J profile = input;
    std::vector<std::string> roots;
    J &mods = profile["mods"];
    profile["client_excluded_mods"] = J::array();
    for (size_t i = 0; i < mods.a.size();) {
        J mod = mods[i];
        if (!clientModExcluded(profile, mod["id"], mod["version"])) { ++i; continue; }
        std::string descriptor = lower(mod["descriptor"].str());
        std::replace(descriptor.begin(), descriptor.end(), '\\', '/');
        size_t end = descriptor.find_last_of('/');
        require(descriptor.substr(0,5) == "mods/" && end > 5, "excluded mod requires declared DATA root");
        roots.push_back(descriptor.substr(0, end + 1));
        profile["client_excluded_mods"].add(mod); mods.a.erase(mods.a.begin() + i);
    }
    J &active = profile["provider_state"]["active_mods"];
    for (size_t i = 0; i < active.a.size();)
        if (clientModExcluded(profile, active[i]["id"], active[i]["version"])) active.a.erase(active.a.begin() + i);
        else ++i;
    J *mountLists[] = {&profile["mounts_in_registration_order"], &profile["c4j_vfs"]["lua_mounts"]};
    for (int k = 0; k < 2; ++k)
        for (size_t i = 0; i < mountLists[k]->a.size(); ++i) {
            J &mount = (*mountLists[k])[i];
            filterPaths(mount["entries"], roots);
            if (mount.has("qualified_import_rows")) filterPaths(mount["qualified_import_rows"], roots);
            if (mount.has("qualified_include_order")) filterPaths(mount["qualified_include_order"], roots);
        }
    filterPaths(profile["root_entries"], roots);
    filterPaths(profile["c4j_vfs"]["root_lua"], roots);
    J &hashes = profile["source_hashes"];
    for (auto i = hashes.o.begin(); i != hashes.o.end();)
        if (excludedPath(i->first, roots)) hashes.o.erase(i++); else ++i;
    // Keep the historical 22-addin context manifest intact for the execution ledger.
    return profile;
}
void clientModSelectionSelfTest() {
    J profile = parseJson("{\"mods\":[{\"id\":\"170c8ed1-b516-4fe2-b571-befeac39d220\",\"version\":39,"
        "\"descriptor\":\"mods/Ingame Editor (v 39)/editor.modinfo\"},{\"id\":\"keep\",\"version\":1}],"
        "\"mounts_in_registration_order\":[{\"name\":\"Modding\",\"entries\":[\"mods/Ingame Editor (v 39)/IGE_Loader.lua\",\"mods/keep/a.lua\"],"
        "\"qualified_import_rows\":[{\"evaluated_path\":\"mods/Ingame Editor (v 39)/IGE_Loader.lua\"}]}],"
        "\"source_hashes\":{\"mods/Ingame Editor (v 39)/IGE_Loader.lua\":\"hash\"}}");
    require(selectClientMods(profile).dump() == profile.dump(), "empty client exclusion policy preserves historical input");
    profile["client_mod_exclusions"] = clientModExclusions();
    J selected = selectClientMods(profile);
    require(profile["mods"].a.size() == 2 && selected["mods"].a.size() == 1 &&
        selected["mounts_in_registration_order"][0]["entries"].dump() == "[\"mods/keep/a.lua\"]" &&
        selected["mounts_in_registration_order"][0]["qualified_import_rows"].a.empty() && selected["source_hashes"].o.empty(),
        "client exclusion removes mod/import candidates without mutating source input");
    require(!clientModExcluded(profile, J("170c8ed1-b516-4fe2-b571-befeac39d220"), J(40)), "exclusions are version scoped");
}
}
