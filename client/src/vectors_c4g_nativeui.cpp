#include "vector_probe.h"
namespace c3 {
static J arg(const J &value) { J a = J::array(); a.add(value); return a; }
static J values(const J &typed) { J out = J::array(); for (size_t i = 0; i < typed.a.size(); ++i) out.add(typed[i]["value"]); return out; }
J c4gNativeUIVector(MenuProbe &p, const std::string &id, const J &in) {
    int rule = atoi(id.substr(id.find(".r") + 2).c_str()); J out = J::object();
    J &local = p.lua.providerState["native_ui"], &loaded = p.lua.providerState["loaded_state"];
    if (rule == 4) {
        local["popup_counter"] = in["popup_counter"];
        out["IsPopupUp"] = p.run("UI.IsPopupUp()")[0]["value"]; out["IsPopupQueued"] = p.run("UI.IsPopupQueued()")[0]["value"]; return out;
    }
    if (rule == 5) {
        local = in; loaded["application_state"] = in["application_state"];
        out["result"] = p.run("UI.IsDiploOrPopupWaiting()")[0]["value"]; return out;
    }
    if (rule == 6 || rule == 7) {
        std::string call = in["call"].str(), option = call.find("Resource") != std::string::npos ? "ResourceOn" : call.find("Grid") != std::string::npos ? "GridOn" : "YieldOn";
        p.lua.providerState["current_options"] = J::object(); p.lua.providerState["cached_options"] = J::object();
        p.lua.providerState["current_options"]["Get" + option] = rule == 6 ? in["value"] : in["current"];
        p.lua.providerState["options_apply_provider"] = true;
        p.call("UI." + call, rule == 6 && call != "RefreshYieldVisibleMode" ? arg(in["value"]) : J::array());
        const J &request = p.lua.effects["native_event_requests"].a.back();
        if (rule == 6) {
            out["queued_event"] = request["event"].str().substr(7); out["args"] = arg(request["mode"]);
            out["options_written"] = p.lua.effects.has("game_option_commit"); out["result_count"] = p.arities.a.back();
        } else {
            out["cached"] = p.lua.providerState["cached_options"]["Get" + option]; out["commit_flag"] = p.lua.effects["game_option_commit"]["skip_preference_write"];
            out["queued_mode"] = option == "GridOn" ? J(request["event"].str().substr(std::string("Events.SerialEvent").size())) : request["mode"];
        } return out;
    }
    if (rule == 12) {
        local["can_end_turn"] = in["old"]; p.call("UI.SetCanEndTurn", arg(in["new"]));
        out["end_turn_dirty"] = !p.lua.pending.empty(); return out;
    }
    if (rule == 13) {
        std::string name = in["concrete_member"].str(); name[0] = (char)toupper(name[0]);
        out["result"] = p.run("UI." + name + "()")[0]["value"]; return out;
    }
    if (rule == 14) {
        local["mouse_pos"] = in["mouse_position"]; out["results"] = values(p.run("UIManager:GetMousePos()")); out["result_count"] = p.arities.a.back(); return out;
    }
    if (rule == 15) {
        for (char letter = 'a'; letter <= 'c'; ++letter) {
            std::string key(1, letter); Xml xml; xml.tag = "Context"; xml.attr["ID"] = key;
            Node *n = p.ui.create(xml, p.context, p.context); lua_State *L = p.lua.contexts[p.context].thread;
            p.lua.control(L, n); lua_setglobal(L, key.c_str());
            for (size_t i = 0; i < in["active_modals"].a.size(); ++i) if (in["active_modals"][i].str() == key) p.ui.modals.push_back(n);
        }
        out["IsModal"] = p.run("UIManager:IsModal(" + in["context"].str() + ")")[0]["value"];
        out["IsTopModal"] = p.run("UIManager:IsTopModal(" + in["context"].str() + ")")[0]["value"]; return out;
    }
    if (rule == 20) {
        loaded["interface_mode"] = in["old_mode"]; loaded["interface_mode_value"] = in["old_value"];
        p.call("UI.SetInterfaceMode", arg(in["requested_mode"])); out["mode"] = loaded["interface_mode"]; out["mode_value"] = loaded["interface_mode_value"];
        out["transition"] = !p.lua.pending.empty(); out["dirty_kinds"] = p.lua.effects.has("interface_dirty_kinds") ? p.lua.effects["interface_dirty_kinds"] : J::array(); return out;
    }
    if (rule == 21) {
        loaded["city_screen_up"] = in["old_up"]; local["city_screen_blocked"] = in["core_blocked"]; local["game_semaphore"] = 0;
        p.call("UI.SetCityScreenUp", arg(in["requested_up"])); out["up"] = loaded["city_screen_up"]; out["semaphore_delta"] = local["game_semaphore"];
        out["refresh_requested"] = p.lua.effects["city_screen_refresh_requested"].boolean(); return out;
    }
    if (rule == 22) {
        local["cycle_selection_counter"] = in["old"]; local["active_player"] = in["active_player_exists"].boolean() ? 0 : -1;
        local["active_player_turn_active"] = in["turn_active"]; local["network_multiplayer"] = in["network_game"];
        p.call("UI." + in["operation"].str(), arg(in["delta"])); out["counter"] = local["cycle_selection_counter"]; return out;
    }
    if (rule == 23) {
        local["repeat_action_player"] = in["old_player"]; local["start_diplo_repeat_count"] = in["start_count"]; local["offer_trade_repeat_count"] = in["offer_count"];
        p.call("UI.SetRepeatActionPlayer", arg(in["new_player"])); out["player"] = local["repeat_action_player"]; out["start_count"] = local["start_diplo_repeat_count"]; out["offer_count"] = local["offer_trade_repeat_count"]; return out;
    }
    if (rule == 24) {
        local["dont_show_popups"] = in["local_dont_show"]; local["game_paused"] = in["core_paused"];
        out["GetDontShowPopups"] = p.run("UI.GetDontShowPopups()")[0]["value"]; return out;
    }
    if (rule == 25) {
        p.lua.providerState["save_file_groups"] = in["provider_ordered_groups"]; p.global("before", in["output_before"]);
        p.lua.evaluate(p.context, "files={}; for k,v in pairs(before) do files[tonumber(k) or k]=v end; return nil");
        p.global("kind", in["kind"]); p.global("automatic", in["automatic"]); p.global("additional", in["includeAdditional"]);
        out["result_count"] = p.run("UI.SaveFileList(files,kind,automatic,additional)")[0]["value"];
        out["output_after"] = p.lua.evaluate(p.context, "local r={}; for k,v in pairs(files) do r[tostring(k)]=v end; return r"); return out;
    }
    throw std::runtime_error("NOT RUN: native UI vector needs a qualified real provider/identity fixture");
}
}
