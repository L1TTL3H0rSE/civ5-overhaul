#include "vector_probe.h"
#include "sv.h"
namespace c3 {
static J one(const J &v) { J args = J::array(); args.add(v); return args; }
static J values(const J &v) { J out = J::array(); for (size_t i = 0; i < v.a.size(); ++i) out.add(v[i]["value"]); return out; }
J c4gRenderVector(MenuProbe &p, const std::string &id, const J &in) {
    int rule = atoi(id.substr(id.find(".r") + 2).c_str()); J out = J::object();
    svInitialize(p.lua); J &view = p.lua.providerState["loaded_state"], &sv = p.lua.providerState["sv"];
    sv["show_city_banners"] = false;
    if (in.has("provider_exists")) view["game_view_present"] = in["provider_exists"];
    if (in.has("mode")) view["render_mode"] = in["mode"];
    if (rule == 1) { out["GetGameViewRenderType"] = p.run("GetGameViewRenderType()")[0]["value"]; out["InStrategicView"] = p.run("InStrategicView()")[0]["value"]; return out; }
    if (rule == 2) { view["render_mode"] = in["current_mode"]; p.run(in["call"].str() + "()"); out["new_mode"] = view["render_mode"]; out["result_count"] = p.arities.a.back(); return out; }
    if (rule == 3) { view["native_overlay_mode"] = in["old_mode"]; p.call("SetStrategicViewOverlay", one(in["choice"])); out["new_mode"] = view["native_overlay_mode"]; out["result_count"] = p.arities.a.back(); return out; }
    if (rule == 4) {
        sv["unrelated_flags"] = in["unrelated_flags"]; p.call("SetStrategicViewIconSetting", one(in["choice"])); out["enabled_categories"] = J::array();
        const char *keys[] = {"resources", "units", "improvements", "split"}; for (int i = 0; i < 4; ++i) if (sv["icons"][keys[i]].boolean()) out["enabled_categories"].add(i == 3 ? "fourth" : keys[i]);
        out["unrelated_flags"] = sv["unrelated_flags"]; return out;
    }
    if (rule == 5) { sv["resource_hit"] = in["resource_hit"]; out["results"] = values(p.run(in["operation"].str() + "()")); return out; }
    if (rule == 6 || rule == 7) {
        J before = p.lua.providerState["water"]; p.call(in["call"].str(), one(in["value"]));
        if (rule == 7) out["stored"] = p.lua.providerState["water"]["speed"];
        else if (in["call"].str() == "Water_SetAutoReload") out["flag"] = p.lua.providerState["water"]["auto_reload"];
        else out["state_mutated"] = before.dump() != p.lua.providerState["water"].dump();
        out["result_count"] = p.arities.a.back(); return out;
    }
    if (rule == 8) { p.call("Water_SetSpec", in["args"]); out["stored"] = p.lua.providerState["water"]["spec"]; out["result_count"] = p.arities.a.back(); return out; }
    if (rule == 9) { p.call("FOW_SetAll", one(in["value"])); return p.lua.effects["fog_request"]; }
    if (rule == 10) {
        bool error = false; try { p.run(in["operation"].str() + "()"); } catch (const std::exception &e) { error = std::string(e.what()).find("CL-C4G-WORLD-C6") != std::string::npos; }
        out["ready"] = !error; out["fabricate_success"] = !error; return out;
    }
    if (rule == 11) { p.lua.providerState["pregame_timer_length"] = in["pregame_float32"]; out["results"] = values(p.run("getEndTurnTimerLength()")); return out; }
    if (rule == 13) {
        lua_State *L = p.lua.contexts[p.context].thread; lua_rawgeti(L, LUA_REGISTRYINDEX, p.lua.services["ArtInfo"]); lua_setglobal(L, "sourceArt");
        bool same = p.lua.evaluate(p.context, "return rawequal(sourceArt,ArtInfo)").boolean();
        out["target_table_identity"] = same ? in["source_table"] : J(); out["deep_copy"] = !same; return out;
    }
    if (rule == 14 || rule == 15) {
        J &registry = p.lua.providerState["art_registry"]; registry = J::object();
        if (rule == 14) registry["units"] = in["native_unit_art"];
        else {
            J row = in; row["improvement_index"] = 0; row["resource_index"] = 0; row["era_index"] = 0; row["state_index"] = 0;
            row["ImprovementType"] = "I"; row["ResourceType"] = "R"; registry["improvements"] = one(row);
        }
        p.lua.refreshArtInfo();
        if (rule == 14) {
            J row = p.lua.evaluate(p.context, "local u=ArtInfo.Units[0]; if u then return {table='Units',Type=u.Type} end; return {table='UniqueUnits',Type=ArtInfo.UniqueUnits[0].Type}");
            out = row; out["zero_index"] = 0;
        } else out = p.lua.evaluate(p.context, "local e=ArtInfo.Improvements[0].ResourceTypes[0].Eras[0]; return {EraName=e.EraName,StateName=e.States[0].StateName}"); return out;
    }
    throw std::runtime_error("NOT RUN: real art/framework registration phase required");
}
}
