#include "vector_probe.h"
#include "m2_surface.h"
namespace c3 {
static J vector(const J &array) {
    J result = J::object(); const char *keys[] = {"x", "y", "z", "w"};
    for (size_t i = 0; i < array.a.size(); ++i) result[keys[i]] = array[i]; return result;
}
J c4gSignalsVector(MenuProbe &p, const std::string &id, const J &in) {
    J out = J::object(), args = J::array(); std::string event = in["event"].str("ClearHexHighlightStyle");
    if (id.find(".r01-") != std::string::npos) {
        p.global("event", event);
        out["operations"] = p.lua.evaluate(p.context, "local r={}; for k,v in pairs(Events[event]) do if type(v)=='function' then r[#r+1]=k end end; table.sort(r); return r");
        p.lua.evaluate(p.context, "Events[event](); return nil");
        require(p.lua.pending.size() == 1, "event metamethod must queue"); out["call_metamethod"] = "Call"; return out;
    }
    if (id.find(".r02-") != std::string::npos) {
        p.global("initial", in["existing_dense_list"]); p.global("added", in["add_value"]);
        p.lua.evaluate(p.context, "for _,v in ipairs(initial) do Events.ClearHexHighlightStyle.Add(v) end; return nil");
        J values = p.run("Events.ClearHexHighlightStyle.Add(added)"); out["returned"] = J::array();
        for (size_t i = 0; i < values.a.size(); ++i) out["returned"].add(values[i]["value"]);
        out["new_length"] = p.lua.evaluate(p.context, "return Events.ClearHexHighlightStyle.Count()"); return out;
    }
    if (in.has("native_delivery")) {
        p.lua.evaluate(p.context, std::string("Events.ClearHexHighlightStyle.Add(function() ") + (in["listener_error"].boolean() ? "error('fixture')" : "__handler_calls=__handler_calls+1") + " end); return nil");
        bool propagated = false; try { p.lua.dispatchEvent("Events.ClearHexHighlightStyle", args); } catch (...) { propagated = true; }
        out["protected"] = !propagated; out["bridge_success"] = p.lua.calls.a.back()["completed"]; return out;
    }
    if (in.has("namespace")) {
        require(in["namespace"].str() != "GameEvents", "NOT RUN: dynamic GameEvents requires attached shared core");
        std::string name = in["namespace"].str() + "." + in["name"].str();
        out["dynamic_name"] = p.lua.evaluate(p.context, "return type(" + name + ")== 'table'");
        out["has_CallImmediate"] = p.lua.evaluate(p.context, "return " + name + ".CallImmediate ~= nil"); return out;
    }
    if (in.has("native_event")) {
        const J &entry = nativeEntry("Events." + in["native_event"].str());
        p.global("event", in["native_event"]); require(p.lua.evaluate(p.context, "return type(Events[event].Dispatch)=='function'").boolean(), "native delivery binding");
        out["delivery_shape"] = entry["delivery"]["arguments"]; return out;
    }
    if (id.find(".r03-") != std::string::npos) {
        p.lua.evaluate(p.context, "Events.ClearHexHighlightStyle.Add(function() __handler_calls=__handler_calls+1 end); return nil");
        p.call("Events.ClearHexHighlightStyle." + in["operation"].str(), in["payload"]);
        if (!p.lua.pending.empty()) out["path"] = "queue";
        else out["path"] = p.lua.effects["native_event_requests"].a.empty() ? "Lua subscribers" : "native immediate";
        out["convert_native_payload"] = !p.lua.effects["native_event_requests"].a.empty(); return out;
    }
    if (in.has("before_addin_loop") || in.has("phase")) throw std::runtime_error("NOT RUN: fresh owner generation required for lifecycle evidence");
    if (in.has("style") && !in.has("xy")) args.add(in["style"]);
    else if (in.has("lua_value")) { event = "WorldMouseOver"; args.add(in["lua_value"]); }
    else if (in.has("lua_args")) { event = "RequestYieldDisplay"; args = in["lua_args"]; }
    else if (in.has("popup_input")) { event = "SerialEventGameMessagePopup"; args.add(in["popup_input"]); }
    else if (in.has("float_table")) {
        event = "UnitDataEdited"; args.add(in["float_table"]); args.add(in["member_count"]); args.add(in["member_index"]); args.add(in["flag"]); args.add(in["specular"]);
    } else if (in.has("script")) {
        event = "AudioPlay2DSound"; p.lua.providerState["audio_scripts"][in["script"].str()] = in["resolved_identifier"]; args.add(in["script"]);
    } else if (in.has("xy")) {
        args.add(vector(in["xy"]));
        if (in.has("color")) { args.add(in["show"]); args.add(vector(in["color"])); args.add(in["style"]); }
        else if (in["optional_second"].str() != "absent") args.add(in["optional_second"].str() == "explicit nil" ? J() : in["optional_second"]);
    } else if (in.has("input")) args.add(in["input"]);
    else if (in.has("args")) { args = in["args"]; if (!in.has("event")) event = "SystemUpdateUI"; }
    bool error = false;
    try { p.call("Events." + event + ".Call", args); } catch (const std::exception &) { error = true; }
    if (id.find(".r11-") != std::string::npos) {
        out["lua_error"] = error; out["native_delivery_still_registered"] = p.lua.evaluate(p.context, "return type(Events." + event + ".Dispatch)=='function'"); return out;
    }
    if (id.find(".r16-") != std::string::npos) { out["lua_error"] = error; return out; }
    if (in.has("script")) {
        out["lua_error"] = error; out["auxiliary_float"] = error ? J() : p.lua.pending.back().request["auxiliary"];
        out["native_to_lua_delivery_allowed"] = nativeEntry("Events.AudioPlay2DSound")["delivery"]["arguments"][0].str().find("ERROR:") != 0; return out;
    }
    if (error) { out["lua_error"] = true; return out; }
    require(!p.lua.pending.empty(), "expected native request"); const PendingEvent &pending = p.lua.pending.back(); const J &payload = pending.args;
    if (event == "ClearHexHighlightStyle") { out["native_style"] = payload[0]; out["delivery"] = payload; }
    else if (event == "WorldMouseOver") { out["native_payload"] = payload[0]; out["delivery"] = payload; }
    else if (event == "RequestYieldDisplay") {
        out["mode"] = pending.request["mode"]; out["grid"] = pending.request["grid"];
        out["delivery_argument_count"] = (int)nativeEntry("Events." + event)["delivery"]["arguments"].a.size();
        if (pending.request["radius"].type == J::Null) out["radius_value_constrained"] = false; else out["radius"] = pending.request["radius"];
    } else if (event == "SerialEventGameMessagePopup") {
        out["delivery_argument_count"] = (int)payload.a.size(); out["Priority"] = payload[0]["Priority"]; out["Option1"] = payload[0]["Option1"];
    } else if (event == "SerialEventFeatureDestroyed") out["stored_signed16"] = payload;
    else if (event == "SerialEventHexHighlight") {
        out["native_hex"] = J::array(); const char *keys[] = {"x", "y", "z"}; for (int i = 0; i < 3; ++i) out["native_hex"].add(payload[0][keys[i]]);
        out["native_style"] = pending.request["style"]; out["lua_delivery_argument_count"] = (int)payload.a.size();
    } else if (event == "SerialEventCameraIn") out["number"] = payload[1];
    else if (event == "GameplayFX") { out["native_coordinate_pair"] = pending.request["grid"]; out["native_effect"] = pending.request["effect"]; out["lua_delivery_argument_count"] = (int)payload.a.size(); }
    else out["delivery"] = payload;
    return out;
}
}
