#include "lua_host.h"
#include "m2_surface.h"
namespace c3 {
static bool gameOption(const std::string &key) {
    const std::string graphics = "|GetFullscreen|GetResolution|GetWindowResolution|GetAASamples|GetVSync|GetHDStrategicView|GetGPUTextureDecode|GetLeaderQuality|GetOverlayLevel|GetShadowLevel|GetFOWLevel|GetTerrainDetailLevel|GetTerrainTessLevel|GetTerrainShadowQuality|GetWaterQuality|GetTextureQuality|GetMinimizeGrayTiles|GetFadeShadows|";
    return graphics.find("|" + key + "|") == std::string::npos;
}
int LuaHost::nativeSettingsCall(lua_State *L, const std::string &name) {
    if (!nativeEnabled()) return -1;
    if (name.substr(0, 8) == "PreGame.") {
        // A cold private LoadMenu has no loaded game. Use the existing bounded
        // FrontEnd setup provider until the next core generation is attached.
        if (providerState["cold_frontend"].boolean() && !coreHandle && pregameProvider(name)) return -1;
        std::string method = name.substr(8);
        if (method == "IsEarthMap") { lua_pushboolean(L, 0); return 1; }
        if (method == "SetEarthMap") return 0;
        J &provider = providerState["pregame_provider"];
        require(!coreHandle && provider["available"].boolean(), "CL-C4G-PREGAME: shared loaded PreGame interface unavailable: " + method);
        if (method == "GetPitbossTurnTime" || method == "SetPitbossTurnTime") {
            if (!provider["extended_interface"].boolean()) return 0;
        }
        J request = J::object(); request["method"] = method; request["args"] = J::array();
        if (method == "GetGameOption" || method == "GetMapOption") {
            bool numeric = method == "GetGameOption" && lua_isnumber(L, 1);
            request["overload"] = numeric ? "integer" : "string";
            request["args"].add(numeric ? J((int)lua_tointeger(L, 1)) : J(luaL_checkstring(L, 1)));
            effects["pregame_request"] = request; effects["pregame_interface_released"] = true;
            if (!provider["found"].boolean()) return 0;
            require(provider["result"].type == J::Number, "PreGame option provider integer required"); push(L, provider["result"]); return 1;
        }
        if (method == "SetGameOption" || method == "SetMapOption") {
            request["args"].add(luaL_checkstring(L, 1)); request["args"].add(lua_isboolean(L, 2) ? (int)lua_toboolean(L, 2) : (int)luaL_checkinteger(L, 2));
            effects["pregame_request"] = request; effects["pregame_interface_released"] = true; return 0;
        }
        const char *getters[] = {"GetNickName", "GetSlotClaim", "GetSlotStatus"};
        const char *members[] = {"nicknameDisplayed", "slotClaim", "slotStatus"};
        for (int i = 0; i < 3; ++i) if (method == getters[i]) {
            request["args"].add((int)lua_tointeger(L, 1)); request["member"] = members[i]; effects["pregame_request"] = request;
            effects["pregame_interface_released"] = true; require(provider.has("result"), "PreGame provider read missing"); push(L, provider["result"]); return 1;
        }
        throw std::runtime_error("CL-C4G-PREGAME: public member needs a shared callable interface: " + method);
    }
    if (name.substr(0, 15) != "OptionsManager.") return -1;
    std::string method = name.substr(15); const J &entry = nativeEntry(name);
    // Preserve the existing capability, resolution and password boundaries.
    if (method.find("SmtpPassword") != std::string::npos || method == "GetMaxResolution" || method == "IsAALevelSupported" || method == "IsGPUTextureDecodeSupported" || method == "SyncResolutionOptionsCache") return -1;
    J &current = providerState[providerState.has("current_options") ? "current_options" : "committed_options"], &cache = providerState["cached_options"];
    if (method == "SyncGameOptionsCache" || method == "CommitGameOptions") {
        bool commit = method == "CommitGameOptions"; J &source = commit ? cache : current, &target = commit ? current : cache;
        require(source.type == J::Object, "CL-C4G-OPTIONS-CORE: current/cache group unavailable");
        for (auto i = source.o.begin(); i != source.o.end(); ++i) if (gameOption(i->first)) target[i->first] = i->second;
        if (!commit) return 0;
        if (current["GetAutoUIAssets"].boolean()) {
            require(providerState["desktop"].a.size() == 2, "CL-C4G-OPTIONS-CORE: display height unavailable");
            current["GetSmallUIAssets"] = cache["GetSmallUIAssets"] = providerState["desktop"][1].num() < 1100;
        }
        bool skipWrite = lua_gettop(L) == 1 && lua_toboolean(L, 1);
        J record = J::object(); record["skip_preference_write"] = skipWrite; record["current_group_copied"] = true;
        record["preference_write_requested"] = !skipWrite; record["core_apply_requested"] = true;
        effects["game_option_commit"] = record;
        require(!coreHandle && providerState["options_apply_provider"].boolean(), "CL-C4G-OPTIONS-CORE: current/cache copied; real active-player and extension/session apply bridge missing");
        if (!skipWrite) effects["preference_write"] = true;
        effects["core_options_applied"] = true; return 0;
    }
    bool cached = method.size() >= 7 && method.substr(method.size() - 7) == "_Cached";
    std::string key = cached ? method.substr(0, method.size() - 7) : method;
    if (key.substr(0, 3) == "Set" && cached && entry["rule_id"].str() == "C4-SETTINGS-02") {
        std::string suffix = key.substr(3); key = "Get" + suffix;
        if (nativeEntry("OptionsManager." + key).type == J::Null) key = "Is" + suffix;
        require(nativeEntry("OptionsManager." + key).type != J::Null, "C4g cached field mapping missing: " + method);
        std::string conversion = entry["arguments"][0]["conversion"].str(); J value;
        if (conversion == "lua_toboolean") value = lua_toboolean(L, 1) != 0;
        else if (conversion == "lua_tointeger") value = (int)lua_tointeger(L, 1);
        else if (conversion == "lua_tonumber") value = (float)lua_tonumber(L, 1);
        else if (conversion == "lua_tolstring") { const char *text = lua_tostring(L, 1); require(text != NULL, "MEASURE-C4G-OPTIONS-PHASE: null string conversion unsupported"); value = text; }
        else throw std::runtime_error("MEASURE-C4G-BINDING: unqualified cached setter conversion " + conversion);
        cache[key] = value; return 0;
    }
    if (key.substr(0, 3) != "Get" && key.substr(0, 2) != "Is" && key.substr(0, 3) != "Has") return -1;
    const J &value = cached ? cache[key] : current[key], &shape = entry["returns"]["normal_shape"];
    require(value.type != J::Null, "CL-C4G-OPTIONS-CORE: current/cached option unavailable: " + method);
    if (shape.a.size() == 2) {
        require(value.a.size() == 2, "option tuple provider required"); push(L, value[0]); push(L, value[1]); return 2;
    }
    require(shape.a.size() == 1, "MEASURE-C4G-BINDING: option return shape requires qualification");
    std::string type = shape[0].str();
    require(value.type == (type == "boolean" ? J::Bool : type == "string" ? J::String : J::Number), "option provider type mismatch: " + method);
    if (key == "GetDragSpeed" || key == "GetPinchSpeed") lua_pushnumber(L, (float)value.num()); else push(L, value); return 1;
}
}
