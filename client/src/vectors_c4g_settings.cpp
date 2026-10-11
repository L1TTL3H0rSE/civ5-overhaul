#include "vector_probe.h"
namespace c3 {
static J one(const J &v) { J args = J::array(); args.add(v); return args; }
static J values(const J &v) { J out = J::array(); for (size_t i = 0; i < v.a.size(); ++i) out.add(v[i]["value"]); return out; }
J c4gSettingsVector(MenuProbe &p, const std::string &id, const J &in) {
    int rule = atoi(id.substr(id.find(".r") + 2).c_str()); J out = J::object();
    J &current = p.lua.providerState["current_options"], &cache = p.lua.providerState["cached_options"];
    current = J::object(); cache = J::object();
    current["GetYieldOn"] = in["current"]; cache["GetYieldOn"] = in["cached"];
    if (rule == 1) {
        J before = cache; out["result"] = p.run("OptionsManager.GetYieldOn()")[0]["value"];
        out["cache_synchronized"] = before.dump() != cache.dump(); return out;
    }
    if (rule == 2) {
        p.call("OptionsManager.SetYieldOn_Cached", one(in["set_value"])); out["current"] = current["GetYieldOn"]; out["cached"] = cache["GetYieldOn"];
        out["persisted"] = p.lua.effects["preference_write"].boolean(); return out;
    }
    if (rule == 3 || rule == 4) {
        p.lua.providerState["options_apply_provider"] = true;
        if (rule == 4) { cache["GetAutoUIAssets"] = in["AutoUIAssets"]; p.lua.providerState["desktop"] = J::array(); p.lua.providerState["desktop"].add(1920); p.lua.providerState["desktop"].add(in["display_height"]); }
        p.call("OptionsManager.CommitGameOptions", rule == 3 ? in["commit_args"] : one(true));
        if (rule == 3) { out["current"] = current["GetYieldOn"]; out["preference_write"] = p.lua.effects["preference_write"].boolean(); out["core_apply"] = p.lua.effects["core_options_applied"].boolean(); }
        else { out["current_SmallUIAssets"] = current["GetSmallUIAssets"]; out["cached_SmallUIAssets"] = cache["GetSmallUIAssets"]; } return out;
    }
    J &provider = p.lua.providerState["pregame_provider"]; provider["available"] = true;
    if (rule == 5) {
        provider["result"] = in["provider_result"]; out["result"] = p.call("PreGame." + in["wrapper"].str(), one(0))[0]["value"];
        out["provider_member"] = p.lua.effects["pregame_request"]["member"]; out["release_interface"] = p.lua.effects["pregame_interface_released"]; return out;
    }
    if (rule == 6) {
        provider["found"] = in["found"]; provider["result"] = in["value"];
        if (in["operation"].str() == "GetGameOption") out["results"] = values(p.call("PreGame.GetGameOption", one(0)));
        else {
            J args = J::array(); args.add(in["key"]); args.add(in["value"]); p.call("PreGame.SetGameOption", args);
            out["forwarded"] = p.lua.effects["pregame_request"]["args"]; out["result_count"] = p.arities.a.back();
        } return out;
    }
    if (rule == 7) {
        provider["extended_interface"] = in["extended_interface"]; J before = provider;
        J result = p.call("PreGame." + in["call"].str(), in.has("value") ? one(in["value"]) : J::array());
        if (in["call"].str() == "SetEarthMap") { out["result_count"] = p.arities.a.back(); out["state_mutated"] = before.dump() != provider.dump(); }
        else out["results"] = values(result); return out;
    }
    throw std::runtime_error("NOT RUN: unqualified settings fixture");
}
}
