#include "lua_host.h"
#include <float.h>
namespace c3 {
static std::string stringArg(lua_State *L, int at) {
    require(lua_isstring(L, at) != 0, "Lua argument error: expected string");
    size_t length; const char *s = lua_tolstring(L, at, &length);
    return std::string(s, length);
}
static double numberArg(lua_State *L, int at, bool integer = false) {
    require(lua_isnumber(L, at) != 0, "Lua argument error: expected number");
    double value = lua_tonumber(L, at);
    require(_finite(value) && (!integer || value == floor(value)), "Lua argument error: finite integer/number required");
    return value;
}
static std::string canonical(std::string id) {
    if (id.size() == 38 && id[0] == '{' && id[37] == '}') id = id.substr(1, 36);
    for (size_t i = 0; i < id.size(); ++i) id[i] = (char)toupper((unsigned char)id[i]);
    return id;
}
bool LuaHost::menuProvider(const std::string &name) {
    const char *names[] = {
        "UI.GetVersionInfo", "UI.CheckForCommandLineInvitation", "UI.IsDX9", "UI.IsTouchScreenEnabled",
        "UI.AreMediumLeadersAllowed", "UI.GetMapPreview", "UI.GetScratchDeal", "UIManager.GetResCount",
        "UI.GetHeadSelectedCity", "UI.GetNumCurrentDeals", "UI.LoadCurrentDeal",
        "UIManager.GetResInfo", "UIManager.SetUICursor", "UIManager.GetVisibleNamedContext",
        "Network.IsConnectedToSteam", "Network.IsDedicatedServer", "Network.HasReconnectCache",
        "Matchmaking.IsLaunchingGame", "Matchmaking.IsHost", "Steam.SetOverlayNotificationPosition",
        "Steam.IsOverlayEnabled", "Modding.OpenUserData", "Modding.GetInstalledFiraxisScenarios",
        "Modding.GetLatestInstalledModVersion", "Modding.GetModBrowserInstalledListings",
        "Modding.GetModBrowserDownloadingListings", "Modding.GetInstallProgress", "Modding.CanEnableMod",
        "Modding.GetMapFiles", "Modding.ActivateDLC", "ContentManager.GetAllPackageIDs",
        "ContentManager.GetPackageDescription", "ContentManager.IsUpgrade", "ContentManager.IsActive", "DB.Query", "DB.CreateQuery"
    };
    for (size_t i = 0; i < sizeof(names) / sizeof(*names); ++i) if (name == names[i]) return true;
    return false;
}
J LuaHost::modRows(const std::string &sql, const J &args) {
    std::string path = providerState["mods_database"].str();
    require(!path.empty(), "UNKNOWN local mod database: declare mods_database profile input");
    requireOutputPath(path);
    Database db(path);
    return db.query(sql, args);
}
static Node *visibleContext(Node *n, const std::string &name) {
    if (n->isContext() && n->id == name && n->visible()) return n;
    for (size_t i = 0; i < n->children.size(); ++i) {
        Node *found = visibleContext(n->children[i], name); if (found) return found;
    }
    return NULL;
}
std::string LuaHost::versionInfo() {
    if (providerState["cached_version"].type == J::Null) {
        const J fixed = providerState.has("fixed_version") ? providerState["fixed_version"] : parseJson("[1,0,3,279]");
        require(fixed.a.size() == 4, "version needs four unsigned components");
        std::string value;
        for (size_t i = 0; i < 4; ++i) {
            require(fixed[i].type == J::Number && fixed[i].n >= 0 && fixed[i].n <= 65535 && floor(fixed[i].n) == fixed[i].n,
                    "invalid version component");
            value += (i ? "." : "") + fixed[i].dump();
        }
        std::string resource = providerState["file_version"].str("1, 0, 3, 279, (403694) (11/19/2014)");
        for (size_t p = resource.find('('); p != std::string::npos; p = resource.find('(', p + 1)) {
            size_t end = resource.find(')', p + 1);
            if (end != std::string::npos && end > p + 1) { value += " " + resource.substr(p, end - p + 1); break; }
        }
        providerState["cached_version"] = value;
    }
    require(providerState["cached_version"].type == J::String, "profile error: version string required");
    return providerState["cached_version"].str();
}
int LuaHost::menu(lua_State *L, Node *n, const std::string &name) {
    int at = (name.substr(0, 10) == "UIManager." || name.substr(0, 3) == "UI.") && lua_istable(L, 1) ? 2 : 1;
    if (name == "UI.GetHeadSelectedCity" || name == "UI.GetNumCurrentDeals" || name == "UI.LoadCurrentDeal")
        throw std::runtime_error("UNKNOWN gameplay invocation of " + name + "; C2-LOAD-22 contracts capture only");
    if (name == "UI.GetVersionInfo") { push(L, versionInfo()); return 1; }
    if (name == "UI.CheckForCommandLineInvitation") {
        require(providerState["pending_invitation_tokens"].a.empty(), "UNKNOWN positive invitation navigation");
        lua_pushboolean(L, 0); return 1;
    }
    if (name == "UI.IsDX9" || name == "UI.IsTouchScreenEnabled") { lua_pushboolean(L, 0); return 1; }
    if (name == "UI.AreMediumLeadersAllowed") {
        require(providerState["medium_leaders_allowed"].type == J::Bool, "UNKNOWN MEASURE-C2B-GAME-CAPS: medium leaders");
        push(L, providerState["medium_leaders_allowed"]); return 1;
    }
    if (name == "UIManager.GetResCount" || name == "UIManager.GetResInfo") {
        const J &modes = providerState["mode_list"];
        require(modes.type == J::Array, "UNKNOWN MEASURE-C2B-GAME-CAPS: display modes");
        if (name == "UIManager.GetResCount") { lua_pushinteger(L, (int)modes.a.size()); return 1; }
        double index = numberArg(L, at, true);
        require(index >= 0 && index < modes.a.size(), "display mode index out of range");
        const J &row = modes[(size_t)index]; require(row.a.size() == 6, "display mode requires six values");
        for (size_t i = 0; i < 6; ++i) {
            require(row[i].type == J::Number && floor(row[i].n) == row[i].n, "display mode integer required"); push(L, row[i]);
        }
        return 6;
    }
    if (name == "UIManager.SetUICursor") {
        double value = numberArg(L, at, true); require(value >= 0, "cursor must be nonnegative");
        double old = providerState["cursor"].num(); providerState["cursor"] = value;
        SetCursor(LoadCursor(NULL, value == 1 ? IDC_WAIT : IDC_ARROW));
        lua_pushnumber(L, old); return 1;
    }
    if (name == "UIManager.GetVisibleNamedContext") {
        Node *found = ui.root ? visibleContext(ui.root, stringArg(L, at)) : NULL;
        if (!found) return 0;
        control(L, found); return 1;
    }
    if (name == "UI.GetScratchDeal") {
        require(providerState.has("scratch_deal") && providerState["scratch_deal"].type == J::Null,
                "UNKNOWN MEASURE-C2B-GAME-STATE: scratch deal bridge");
        lua_pushnil(L); return 1;
    }
    if (name == "UI.GetMapPreview") {
        std::string file = stringArg(L, at), low = lower(file);
        if (low.size() >= 4 && low.substr(low.size() - 4) == ".lua") return 0;
        const J &previews = providerState["map_previews"];
        require(previews.has(file), "UNKNOWN MEASURE-C2B-GAME-STATE: map preview provider for " + file);
        const J &row = previews[file];
        if (row.type != J::Null) {
            const char *numbers[] = {"MapSize", "PlayerCount", "CityStateCount", "MaxTurns", "DefaultSpeed"};
            const char *strings[] = {"Name", "Description", "StartEra"};
            for (int i = 0; i < 5; ++i) require(row[numbers[i]].type == J::Number, "map preview numeric field");
            for (int i = 0; i < 3; ++i) require(row[strings[i]].type == J::String, "map preview string field");
            require(row["VictoryTypes"].type == J::Array, "map preview victories");
        }
        push(L, row); return 1;
    }
    if (name == "Network.IsConnectedToSteam") {
        if (!providerState["steam_user_interface"].boolean()) return 0;
        lua_pushboolean(L, providerState["connected"].boolean() && providerState["logged_on"].boolean()); return 1;
    }
    if (name == "Network.IsDedicatedServer") {
        require(providerState["network_initialized"].boolean(true), "network manager not initialized");
        lua_pushboolean(L, providerState["dedicated"].boolean()); return 1;
    }
    if (name == "Network.HasReconnectCache") { lua_pushboolean(L, 0); return 1; }
    if (name == "Matchmaking.IsLaunchingGame" || name == "Matchmaking.IsHost") {
        bool value = providerState["matchmaking_manager"].boolean() &&
                     (name == "Matchmaking.IsLaunchingGame" ? providerState["launching"].boolean()
                      : providerState["lobby"].boolean() && providerState["host"].boolean());
        lua_pushboolean(L, value); return 1;
    }
    if (name == "Steam.SetOverlayNotificationPosition") {
        std::string position = lua_gettop(L) ? stringArg(L, 1) : "bottom_right";
        require(position == "bottom_left" || position == "bottom_right" || position == "top_left" || position == "top_right",
                "Lua argument error: invalid overlay position");
        effects["validated_position"] = position;
        require(!providerState["steam_utilities"].boolean(), "UNKNOWN external Steam overlay backend"); return 0;
    }
    if (name == "Steam.IsOverlayEnabled") {
        lua_pushboolean(L, providerState["steam_utilities"].boolean() && providerState["overlay_enabled"].boolean()); return 1;
    }
    if (name == "ContentManager.GetAllPackageIDs") {
        const J &packages = providerState["packages"];
        require(packages.type == J::Array, "UNKNOWN package registry/eligibility");
        J ids = J::array();
        for (size_t i = 0; i < packages.a.size(); ++i)
            if (packages[i]["available"].boolean(true) && packages[i]["owned"].boolean(true) && !packages[i]["id"].str().empty())
                ids.add(canonical(packages[i]["id"].str()));
        push(L, ids); return 1;
    }
    if (name.substr(0, 15) == "ContentManager.") {
        std::string id = canonical(stringArg(L, 1));
        const J &packages = providerState["packages"];
        require(packages.type == J::Array, "UNKNOWN package registry/eligibility");
        const J *found = NULL;
        for (size_t i = 0; i < packages.a.size(); ++i)
            if (canonical(packages[i]["id"].str()) == id) { found = &packages[i]; break; }
        if (name == "ContentManager.GetPackageDescription") {
            if (!found) return 0;
            id.erase(std::remove(id.begin(), id.end(), '-'), id.end());
            push(L, J("TXT_KEY_" + id + "_DESCRIPTION")); return 1;
        }
        if (name == "ContentManager.IsUpgrade") { lua_pushboolean(L, found && (*found)["upgrade"].boolean()); return 1; }
        if (name == "ContentManager.IsActive") {
            double kind = numberArg(L, 2, true); require(kind >= 0 && kind <= 2, "invalid ContentType");
            bool active = false;
            if (found) {
                const J &flags = (*found)["active"];
                require(flags.has(J(kind).dump()), "UNKNOWN active package content type");
                active = flags[J(kind).dump()].boolean();
            }
            lua_pushboolean(L, active); return 1;
        }
    }
    if (name == "Modding.OpenUserData") {
        std::string key = stringArg(L, 1); double version = numberArg(L, 2, true);
        require(!key.empty() && key.find_first_of("/\\:*?\"<>|") == std::string::npos && key != "." && key != "..",
                "unsafe store name");
        require(lua_gettop(L) < 3 || lua_isboolean(L, 3), "Lua argument error: noCreate must be boolean");
        bool noCreate = lua_toboolean(L, 3) != 0;
        std::string directory = providerState["userdata_root"].str("client/out/userdata");
        std::string path = directory + "/" + key + "-" + J(version).dump() + ".db";
        requireOutputPath(path);
        Database *db = NULL;
        try { db = new Database(path, true); }
        catch (const std::exception &openError) {
            calls.a.back()["diagnostic"] = openError.what();
            if (!noCreate) {
                effects["create_attempts"] = effects["create_attempts"].num() + 1;
                try {
                    CreateDirectoryW(wide(directory).c_str(), NULL);
                    db = new Database(path, true, true);
                    db->query("CREATE TABLE IF NOT EXISTS SimpleValues(Name TEXT PRIMARY KEY, Value VARIANT)");
                } catch (const std::exception &error) { calls.a.back()["diagnostic"] = error.what(); delete db; return 0; }
            }
        }
        if (!db) return 0;
        calls.a.back()["diagnostic"] = J();
        try { db->query("SELECT Name, Value FROM SimpleValues LIMIT 0"); }
        catch (const std::exception &error) { calls.a.back()["diagnostic"] = error.what(); delete db; return 0; }
        int id = (int)stores.size(); stores.push_back(db);
        *(int *)lua_newuserdata(L, sizeof(int)) = id;
        lua_newtable(L); lua_pushboolean(L, 1); lua_setfield(L, -2, "__store");
        lua_newtable(L);
        closure(L, n, "UserData." + J(id).dump() + ".GetValue"); lua_setfield(L, -2, "GetValue");
        closure(L, n, "UserData." + J(id).dump() + ".SetValue"); lua_setfield(L, -2, "SetValue");
        lua_setfield(L, -2, "__index"); lua_setmetatable(L, -2); return 1;
    }
    if (name.substr(0, 9) == "UserData.") {
        size_t end = name.find('.', 9); size_t id = (size_t)atoi(name.substr(9, end - 9).c_str());
        require(id < stores.size(), "store handle expired");
        J args = J::array(); args.add(stringArg(L, 1));
        if (name.substr(end + 1) == "GetValue") {
            J rows = stores[id]->query("SELECT Value FROM SimpleValues WHERE Name=?", args);
            push(L, rows.a.empty() ? J() : rows[0]["Value"]); return 1;
        }
        int type = lua_type(L, 2);
        require(type == LUA_TNIL || type == LUA_TBOOLEAN || type == LUA_TNUMBER || type == LUA_TSTRING,
                "Lua argument error: unsupported store value");
        J value = get(L, 2); args.add(value);
        try {
            stores[id]->query("INSERT OR REPLACE INTO SimpleValues(Name,Value) VALUES(?,?)", args);
            effects["store_writes"].add(args); lua_pushboolean(L, 1);
        } catch (const std::exception &e) {
            effects["last_store_error"] = e.what(); calls.a.back()["diagnostic"] = e.what(); lua_pushboolean(L, 0);
        }
        return 1;
    }
    if (name == "Modding.GetInstalledFiraxisScenarios") {
        J rows = providerState.has("qualifying_rows") ? providerState["qualifying_rows"] : modRows(
            "SELECT e.ModID, CAST(e.Version AS INTEGER) AS Version, e.Name, e.Description, e.File "
            "FROM ModEntryPoints e JOIN Mods m ON m.ModID=e.ModID AND m.Version=e.Version "
            "WHERE m.Installed=1 AND e.Type='Custom' AND EXISTS (SELECT 1 FROM ModProperties p "
            "WHERE p.ModID=e.ModID AND p.Version=e.Version AND p.Name='FiraxisScenario' AND p.Value='1')");
        int id = (int)iterators.size(); iterators.push_back(rows); iteratorPositions.push_back(0);
        closure(L, n, "ScenarioIterator." + J(id).dump()); return 1;
    }
    if (name.substr(0, 17) == "ScenarioIterator.") {
        size_t id = (size_t)atoi(name.substr(17).c_str()); require(id < iterators.size(), "iterator expired");
        size_t &position = iteratorPositions[id];
        push(L, position < iterators[id].a.size() ? iterators[id][position++] : J()); return 1;
    }
    if (name == "Modding.GetLatestInstalledModVersion") {
        J args = J::array(); args.add(stringArg(L, 1));
        J rows = modRows("SELECT CAST(Version AS INTEGER) AS Version FROM Mods WHERE ModID=? ORDER BY Version DESC LIMIT 1", args);
        push(L, rows.a.empty() ? J(-1) : rows[0]["Version"]); return 1;
    }
    if (name == "Modding.GetModBrowserInstalledListings") {
        require(providerState["workshop_metadata"].type == J::Object, "UNKNOWN local workshop metadata");
        J rows = modRows("SELECT m.ModID AS ModId, CAST(m.Version AS INTEGER) AS Version, m.Enabled, "
            "(SELECT Value FROM ModProperties p WHERE p.ModID=m.ModID AND p.Version=m.Version AND p.Name='Name') AS Name, "
            "(SELECT Value FROM ModProperties p WHERE p.ModID=m.ModID AND p.Version=m.Version AND p.Name='Teaser') AS Teaser "
            "FROM Mods m WHERE m.Installed=1 AND NOT EXISTS (SELECT 1 FROM ModProperties p WHERE p.ModID=m.ModID "
            "AND p.Version=m.Version AND p.Name='ShowInBrowser' AND p.Value='0') AND "
            "(EXISTS (SELECT 1 FROM ModSystemSettings WHERE Name='ShowDLCMods' AND Value='1') OR NOT EXISTS "
            "(SELECT 1 FROM ModProperties p WHERE p.ModID=m.ModID AND p.Version=m.Version AND p.Name='FiraxisScenario' AND p.Value='1'))");
        for (size_t i = 0; i < rows.a.size(); ++i) {
            J &row = rows[i]; row["Enabled"] = row["Enabled"].num() != 0;
            const J &metadata = providerState["workshop_metadata"][row["ModId"].str()];
            row["State"] = metadata["needs_update"].boolean() ? "NeedsUpdate" : "Installed";
            if (row["Name"].type == J::Null) row.o.erase("Name");
            if (row["Teaser"].type == J::Null) row.o.erase("Teaser");
        }
        push(L, rows); return 1;
    }
    if (name == "Modding.GetModBrowserDownloadingListings") {
        require(providerState["download_records"].type == J::Array, "UNKNOWN current download records");
        push(L, providerState["download_records"]); return 1;
    }
    if (name == "Modding.GetInstallProgress") {
        require(providerState.has("current_install_task"), "UNKNOWN current install task");
        if (providerState["current_install_task"].type == J::Null) return 0;
        push(L, providerState["current_install_task"]); return 1;
    }
    if (name == "Modding.CanEnableMod") {
        require(lua_istable(L, 1), "Lua argument error: mod batch must be table");
        J batch = get(L, 1), results = J::array();
        for (size_t i = 0; i < batch.a.size(); ++i) {
            const J &statuses = providerState["can_enable_mod_statuses"];
            require(batch[i].a.size() >= 2 && batch[i][0].type == J::String && batch[i][1].type == J::Number,
                    "UNKNOWN malformed CanEnableMod input pair");
            J pair = J::array(); pair.add(batch[i][0]); pair.add(batch[i][1]);
            std::string key = pair.dump();
            require(statuses[key].type == J::Number, "UNKNOWN MEASURE-C2B-MOD-BROWSER: nonempty CanEnableMod " + key);
            results.add(statuses[key]);
        }
        push(L, results); return 1;
    }
    if (name == "Modding.GetMapFiles") {
        require(providerState["map_files"].type == J::Array, "UNKNOWN MEASURE-C2B-MOD-BROWSER: mounted map records");
        push(L, providerState["map_files"]); return 1;
    }
    if (name == "Modding.ActivateDLC") {
        J request = J::object(); request["kind"] = "DLC"; request["active_mods"] = J::array();
        effects["activation_requests"].add(request);
        if (providerState["activation_backend"].str() == "recording own-client test backend") return 0;
        require(providerState["active_mods"].type == J::Array && providerState["active_mods"].a.empty() &&
                providerState["dlc_state_initialized"].boolean() &&
                providerState["packages"].dump() == providerState["dlc_target_packages"].dump(),
                "UNKNOWN MEASURE-C2B-MOD-ACTIVATION: activation requires VFS/data/UI reload");
        effects["activation_effect"] = "no change: initialized DLC registry and empty active-mod import state already match target";
        return 0;
    }
    return -1;
}
}
