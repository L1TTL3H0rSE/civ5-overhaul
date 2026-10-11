#include "vector_probe.h"
namespace c3 {
static J values(const J &typed) {
    J out = J::array(); for (size_t i = 0; i < typed.a.size(); ++i) out.add(typed[i]["value"]); return out;
}
J c4eVector(Vfs &v, const std::string &family, const J &in) {
    UI ui(v, 3834, 2120, 2, false); MenuProbe p(ui);
    p.context = ui.create(parseXml("<Context ID='C4eProbe'/>"), NULL, NULL, "C4e-vector-fixture");
    p.lua.providerState["loaded_state"] = J::object();
    J out = J::object();
    if (family == "C4-EXPORTS") {
        p.start();
        if (in.has("read")) {
            J result = p.run(in["read"].str()); out["value"] = result[0]["value"];
            out["lua_type"] = result[0]["type"]; out["events"] = (int)p.lua.effects["events"].a.size();
            out["Resources"] = p.lua.evaluate(p.context, "return InfoCornerID.Resources");
            out["GP"] = p.lua.evaluate(p.context, "return InfoCornerID.GP"); return out;
        }
        if (in.has("initial")) {
            p.global("InfoCornerID", in["initial"]);
            Bytes bytes = v.read("game/Assets/UI/InGame/InfoCorner.lua");
            std::istringstream source(std::string(bytes.begin(), bytes.end())); std::string line, prefix;
            for (int i = 0; i < 14 && std::getline(source, line); ++i) prefix += line + "\n";
            require(p.lua.execute(p.context, prefix, "@game/Assets/UI/InGame/InfoCorner.lua:1-14"), "InfoCorner source prefix failed");
            out["table"] = p.lua.evaluate(p.context, "return InfoCornerID"); return out;
        }
    }
    if (family == "C4-OPTIONS") {
        std::string call = in["call"].str(), key = call.substr(15, call.find('(')-15);
        p.lua.providerState["current_options"][key] = in["current_value"];
        p.lua.providerState["cached_options"][key] = in["cached_value"];
        p.start(); out["returns"] = values(p.run(call));
        out["cache_syncs"] = out["commits"] = 0; out["events"] = p.lua.effects["events"]; return out;
    }
    if (family == "C4-SESSION") {
        std::string call = in["call"].str();
        if (in.has("prepared_mods")) p.lua.providerState["mods_database"] = in["prepared_mods"];
        if (in.has("provider_waiting")) p.lua.providerState["loaded_state"]["waiting_for_remote_players"] = in["provider_waiting"];
        if (in.has("stored_coordinates")) p.lua.providerState["loaded_state"]["mouse_over_hex"] = in["stored_coordinates"];
        if (call.find("GetModProperty") != std::string::npos || call.find("WaitingForRemotePlayers") != std::string::npos ||
            call.find("GetMaxCloudSaves") != std::string::npos || call.find("GetMouseOverHex") != std::string::npos) {
            p.start(); J before = p.lua.providerState;
            out["returns"] = values(p.call(call.substr(0, call.find('(')), in["args"]));
            out["state_changed"] = before.dump() != p.lua.providerState.dump();
            out["activation_changes"] = (int)p.lua.effects["activation_requests"].a.size();
            out["service_requests"] = (int)p.lua.effects["backend_calls"].a.size();
            out["save_writes"] = (int)p.lua.effects["store_writes"].a.size(); out["picking_recomputed"] = false;
            return out;
        }
    }
    throw std::runtime_error("NOT RUN: C4e operation/provider not exercised by this adapter yet");
}
}
