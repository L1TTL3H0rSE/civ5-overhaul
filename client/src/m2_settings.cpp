#include "lua_host.h"
#include "m2_surface.h"
#include "m4.h"
namespace c3 {
static bool gameOption(const std::string &key) {
    const std::string graphics = "|GetFullscreen|GetResolution|GetWindowResolution|GetAASamples|GetVSync|GetHDStrategicView|GetGPUTextureDecode|GetLeaderQuality|GetOverlayLevel|GetShadowLevel|GetFOWLevel|GetTerrainDetailLevel|GetTerrainTessLevel|GetTerrainShadowQuality|GetWaterQuality|GetTextureQuality|GetMinimizeGrayTiles|GetFadeShadows|";
    return graphics.find("|" + key + "|") == std::string::npos;
}
static bool playMapProfile(const J &profile) {
    return profile["play"].boolean() && profile["m2"].boolean() &&
        profile["private_saves"]["root"].type==J::String && !profile["private_saves"]["root"].str().empty();
}
void LuaHost::initializePlayMapPreferences() {
    if(!playMapProfile(ui.vfs.profile)) return;
    J &current=providerState[providerState.has("current_options")?"current_options":"committed_options"],&cache=providerState["cached_options"];
    require(current.type==J::Object && cache.type==J::Object,"PLAY map option groups unavailable");
    const char *fill[]={"GetGridOn","GetResourceOn","GetYieldOn","GetShowTradeOn","GetHideTouchHelp"};
    for(const char *key:fill) {
        require(current[key].type==J::Bool,"PLAY initial map/UI option must be boolean");
        if(!cache.has(key)) cache[key]=current[key];
    }
    J values=m4ReadMapPreferences(ui.vfs.profile);
    if(values.type==J::Null) return;
    const char *keys[]={"GridOn","ResourceOn","YieldOn"};
    for(const char *key:keys) {
        std::string getter=std::string("Get")+key;
        require(cache[getter].type==J::Bool && cache[getter].dump()==current[getter].dump(),"PLAY persisted preferences cannot erase dirty map options");
    }
    for(const char *key:keys) current[std::string("Get")+key]=cache[std::string("Get")+key]=values[key];
    effects["play_map_preferences_loaded"]=values;
}
static J playMapChanges(const J &current,const J &cache,const J &state) {
    require(current.type==J::Object && cache.type==J::Object,"PLAY map option groups unavailable");
    std::set<std::string> keys;
    for(auto i=current.o.begin();i!=current.o.end();++i) keys.insert(i->first);
    for(auto i=cache.o.begin();i!=cache.o.end();++i) keys.insert(i->first);
    for(const std::string &key:keys) {
        if(!gameOption(key) || key=="GetTurnNotifySmtpPassword") continue;
        const J &before=current[key],&after=cache[key],&shape=nativeEntry("OptionsManager."+key)["returns"]["normal_shape"];
        require(before.type!=J::Null && after.type==before.type && shape.a.size()==1,"PLAY unknown/missing/malformed game option");
        std::string type=shape[0].str();
        require(before.type==(type=="boolean"?J::Bool:type=="string"?J::String:(type=="number" || type=="integer")?J::Number:J::Null),
            "PLAY game option type differs from qualified getter");
        if(type=="integer") require(before.num()==floor(before.num()) && after.num()==floor(after.num()),
            "PLAY integer option must remain integral");
        bool display=key=="GetGridOn" || key=="GetResourceOn" || key=="GetYieldOn";
        require(display || before.dump()==after.dump(),"PLAY display commit refuses unrelated dirty game option");
    }
    require(current["GetAutoUIAssets"].type==J::Bool && current["GetSmallUIAssets"].type==J::Bool,"PLAY auto-assets options unavailable");
    if(current["GetAutoUIAssets"].boolean()) {
        require(state["desktop"].a.size()==2 && state["desktop"][1].type==J::Number,"PLAY auto-assets desktop unavailable");
        require(current["GetSmallUIAssets"].boolean()==(state["desktop"][1].num()<1100),"PLAY display commit refuses derived auto-assets change");
    }
    J values=J::object();const char *flags[]={"GridOn","ResourceOn","YieldOn"};
    for(const char *flag:flags) {
        std::string key=std::string("Get")+flag;
        require(current[key].type==J::Bool && cache[key].type==J::Bool,"PLAY map option must be boolean");
        values[flag]=cache[key];
    }
    return values;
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
        if(commit && coreHandle && playMapProfile(ui.vfs.profile)) {
            J values=playMapChanges(current,cache,providerState);m4Root(ui.vfs.profile);
            bool skipWrite=lua_gettop(L)==1 && lua_toboolean(L,1);
            J record=J::object();record["scope"]="own PLAY map display only";record["skip_preference_write"]=skipWrite;
            record["persisted"]=false;record["applied"]=false;effects["play_map_preferences_commit"]=record;
            try {
                if(!skipWrite) {m4WriteMapPreferences(ui.vfs.profile,values);record["persisted"]=true;}
                for(auto i=values.o.begin();i!=values.o.end();++i) current["Get"+i->first]=i->second;
                record["applied"]=true;record["values"]=values;effects["play_map_preferences_commit"]=record;
            } catch(const std::exception &e) {record["error"]=e.what();effects["play_map_preferences_commit"]=record;throw;}
            return 0;
        }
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
