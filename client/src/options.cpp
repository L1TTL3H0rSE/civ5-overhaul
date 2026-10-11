#include "lua_host.h"
namespace c3 {
static bool contains(const std::string &list, const std::string &key) { return list.find("|" + key + "|") != std::string::npos; }
static J::Type optionType(const std::string &key) {
    if (contains("|IsAutoWorkersDontReplace|IsAutoWorkersDontRemoveFeatures|IsNoCitizenWarning|IsNoRewardPopups|IsNoTileRecommendations|"
        "IsCivilianYields|IsNoBasicHelp|GetSinglePlayerAutoEndTurnEnabled|GetMultiplayerAutoEndTurnEnabled|GetQuickSelectionAdvanceEnabled|"
        "GetSinglePlayerQuickCombatEnabled|GetSinglePlayerQuickMovementEnabled|GetMultiplayerQuickCombatEnabled|GetMultiplayerQuickMovementEnabled|"
        "GetStraightZoom|GetPolicyInfo|GetScoreList|GetMPScoreList|GetEnableMapInertia|GetSkipIntroVideo|GetAutoUIAssets|GetSmallUIAssets|"
        "GetAutoUnitCycle|GetTurnNotifySteamInvite|GetTurnNotifyEmail|GetTurnNotifySmtpTLS|GetFullscreen|GetVSync|GetGPUTextureDecode|"
        "GetHDStrategicView|GetMinimizeGrayTiles|GetFadeShadows|GetResourceOn|GetShowTradeOn|GetGridOn|GetYieldOn|GetHideTouchHelp|", key)) return J::Bool;
    if (contains("|GetTurnNotifyEmailAddress|GetTurnNotifySmtpEmailAddress|GetTurnNotifySmtpHost|GetTurnNotifySmtpUsername|GetLANNickName|"
                 "GetTurnNotifySmtpPassword|", key)) return J::String;
    if (key == "GetWindowResolution") return J::Array;
    if (contains("|GetTurnsBetweenAutosave|GetNumAutosavesKept|GetBindMouseMode|GetTutorialLevel|GetTooltip1Seconds|GetTooltip2Seconds|"
        "GetDragSpeed|GetPinchSpeed|GetTurnNotifySmtpPort|GetResolution|GetAASamples|GetLeaderQuality|GetOverlayLevel|GetShadowLevel|"
        "GetFOWLevel|GetTerrainDetailLevel|GetTerrainTessLevel|GetTerrainShadowQuality|GetWaterQuality|GetTextureQuality|", key)) return J::Number;
    return J::Null;
}
bool LuaHost::optionsProvider(const std::string &name) {
    if (name.substr(0, 15) != "OptionsManager.") return false;
    std::string method = name.substr(15);
    if (contains("|GetResourceOn|GetShowTradeOn|GetGridOn|GetYieldOn|GetHideTouchHelp|GetPolicyInfo|GetScoreList|GetMPScoreList|"
                 "GetSmallUIAssets|GetAutoUnitCycle|IsNoBasicHelp|IsNoCitizenWarning|IsNoTileRecommendations|IsCivilianYields|GetFullscreen|", method)) return true;
    if (contains("|GetMaxResolution|IsAALevelSupported|IsGPUTextureDecodeSupported|SyncResolutionOptionsCache|"
                 "GetTooltip1Seconds|GetTooltip2Seconds|GetDragSpeed|GetPinchSpeed|SetTurnNotifySmtpPassword_Cached|", method)) return true;
    return method.size() > 7 && method.substr(method.size() - 7) == "_Cached" && optionType(method.substr(0, method.size() - 7)) != J::Null;
}
int LuaHost::options(lua_State *L, const std::string &name) {
    if (!optionsProvider(name)) return -1;
    std::string method = name.substr(15);
    if (method == "GetMaxResolution") {
        const J &desktop = providerState["desktop"];
        require(desktop.a.size() == 2 && desktop[0].num() > 0 && desktop[1].num() > 0, "profile error: desktop tuple required");
        push(L, desktop[0]); push(L, desktop[1]); return 2;
    }
    if (method == "IsAALevelSupported") {
        require(lua_isnumber(L, 1), "AA samples number required"); double samples = lua_tonumber(L, 1);
        require(samples >= 0 && samples == floor(samples), "AA samples nonnegative integer required");
        const J &aa = providerState["aa_samples"]; require(aa.type == J::Array, "profile error: AA capability mask required");
        bool supported = samples <= 1;
        for (size_t i = 0; i < aa.a.size(); ++i) if (aa[i].num() == samples) supported = true;
        lua_pushboolean(L, supported); return 1;
    }
    if (method == "IsGPUTextureDecodeSupported") {
        require(providerState["gpu_decode"].type == J::Bool, "profile error: GPU decode capability required");
        push(L, providerState["gpu_decode"]); return 1;
    }
    if (method == "SetTurnNotifySmtpPassword_Cached") {
        require(lua_gettop(L) == 1 && lua_type(L, 1) == LUA_TSTRING, "SMTP cache setter requires one string");
        // Only presence is observable by the contracted masked getter; retain no credential bytes.
        providerState["smtp_credential_present"] = lua_objlen(L, 1) != 0;
        return 0;
    }
    if (method == "GetTurnNotifySmtpPassword_Cached") {
        require(providerState["smtp_credential_present"].type == J::Bool, "UNKNOWN SMTP credential-presence state");
        lua_pushstring(L, providerState["smtp_credential_present"].boolean() ? "*****" : ""); return 1;
    }
    if (method == "SyncResolutionOptionsCache") {
        const char *keys[] = {"GetFullscreen", "GetResolution", "GetWindowResolution", "GetAASamples"};
        for (int i = 0; i < 4; ++i) {
            require(providerState["committed_options"][keys[i]].type == optionType(keys[i]), "profile error: committed resolution choice missing");
            providerState["cached_options"][keys[i]] = providerState["committed_options"][keys[i]];
        }
        return 0;
    }
    bool cached = method.size() > 7 && method.substr(method.size() - 7) == "_Cached";
    std::string key = cached ? method.substr(0, method.size() - 7) : method;
    const J &value = providerState[cached ? "cached_options" : providerState.has("current_options") ? "current_options" : "committed_options"][key];
    require(value.type == optionType(key), "profile error: missing/invalid option " + method);
    if (value.type == J::Array) {
        require(value.a.size() == 2 && value[0].type == J::Number && value[1].type == J::Number, "window resolution tuple required");
        push(L, value[0]); push(L, value[1]); return 2;
    }
    if (!cached && (key == "GetDragSpeed" || key == "GetPinchSpeed")) lua_pushnumber(L, (float)value.num());
    else push(L, value);
    return 1;
}
}
