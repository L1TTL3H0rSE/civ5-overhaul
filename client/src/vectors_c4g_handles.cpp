#include "vector_probe.h"
#include "m2_surface.h"
namespace c3 {
static Node *node(MenuProbe &p, const std::string &type, const std::string &id, Node *parent = NULL) {
    Xml xml; xml.tag = type; xml.attr["ID"] = id;
    Node *n = p.ui.create(xml, parent ? parent : p.context, p.context);
    lua_State *L = p.lua.contexts[p.context].thread; p.lua.control(L, n); lua_setglobal(L, id.c_str()); return n;
}
static J values(const J &typed) { J a = J::array(); for (size_t i = 0; i < typed.a.size(); ++i) a.add(typed[i]["value"]); return a; }
static J ids(Node *n) { J a = J::array(); for (size_t i = 0; i < n->children.size(); ++i) a.add(n->children[i]->id); return a; }
static J one(const J &v) { J a = J::array(); a.add(v); return a; }
J c4gHandlesVector(MenuProbe &p, const std::string &id, const J &in) {
    int rule = atoi(id.substr(id.find(".r") + 2).c_str()); J out = J::object();
    if (rule == 1) {
        if (in.has("handle_native_pointer")) out["IsNull"] = p.lua.evaluate(p.context, "return IsNull({})");
        else { node(p, "Container", "h1"); node(p, "Container", "h2"); out["equal"] = p.lua.evaluate(p.context, "return " + in["left"].str() + " == " + in["right"].str()); }
        return out;
    }
    if (rule == 2 || rule == 3) {
        Node *n = node(p, rule == 2 ? "CheckBox" : "Button", "subject"); n->id = in["parent"].str();
        std::string call = rule == 2 ? "subject:GetTextButton()" : "subject:GetTextControl()";
        p.run(call); Node *first = p.returned.back(); p.run(call); Node *second = p.returned.back();
        out["receiver_type"] = nativeControlType(second); out["same_handle_both_reads"] = first == second;
        out["owner"] = second->parent->id; return out;
    }
    if (rule == 4) {
        Node *parent = node(p, "Container", "parent"), *target = NULL;
        for (size_t i = 0; i < in["parent_children"].a.size(); ++i) {
            Node *child = node(p, "Container", in["parent_children"][i].str(), parent); if (child->id == in["target"].str()) target = child;
        }
        if (!target) target = node(p, "Container", in["target"].str()); target->ownedByParent = in["owned"].boolean();
        p.run("parent:ReleaseChild(" + target->id + ")"); out["children"] = ids(parent); out["destroyed"] = J::array(); if (!target->alive) out["destroyed"].add(target->id); return out;
    }
    if (rule == 5) {
        Node *context = node(p, "Context", "C"), *parent = node(p, "Container", "p", context); parent->owner = context;
        Node *a = node(p, "Container", "a", parent); node(p, "Container", "b", parent);
        p.run("a:ChangeParent(" + in["new_parent"].str() + ")");
        if (in.has("children")) out["children"] = ids(parent);
        else { out["context"] = a->owner->id; out[in["new_parent_kind"].str() == "Context" ? "new_parent" : "ordinary_parent"] = a->parent->id; } return out;
    }
    if (rule == 27) {
        Node *subject = node(p, "WorldAnchor", "anchor");
        if (in["call"].str() == "SetHexPosition") {
            p.lua.providerState["world_anchor_conversions"][in["hex"].dump()] = in["qualified_world"];
            p.call("anchor:SetHexPosition", in["hex"]); out["immediate_projection"] = subject->renderObservation["projection_requested"];
        } else {
            p.lua.providerState["world_anchor_projections"][in["position"].dump()] = in["qualified_projection"];
            if (in["call"].str() == "SetWorldPositionVal") p.call("anchor:SetWorldPositionVal", in["position"]);
            else { J vector = J::object(); vector["x"] = in["position"][0]; vector["y"] = in["position"][1]; vector["z"] = in["position"][2]; p.call("anchor:SetWorldPosition", one(vector)); }
            out["screen_position"] = subject->renderObservation["projected_position"];
        }
        out["stored"] = subject->renderObservation["world_position"]; return out;
    }
    if (rule == 14) {
        std::string type = in["receiver"].str() == "SliderControl" ? "Slider" : "PullDown";
        Node *subject = new Node(type); p.ui.retired.push_back(subject);
        lua_State *L = p.lua.contexts[p.context].thread; p.lua.control(L, subject); lua_setglobal(L, "subject");
        std::string method = type == "Slider" ? "RegisterSliderCallback" : "RegisterSelectionCallback";
        p.lua.evaluate(p.context, "old=function() error('old callback') end; f=function() __handler_calls=__handler_calls+1 end; return nil");
        if (in["previous_callback"].type != J::Null) p.run("subject:" + method + "(old)");
        p.run("subject:" + method + "(f)"); lua_getglobal(L, "f"); lua_rawgeti(L, LUA_REGISTRYINDEX, subject->handlers[method]);
        bool retained = lua_rawequal(L, -1, -2) != 0; lua_pop(L, 2);
        out["retained_callback"] = retained ? "f" : "missing"; out["callback_calls"] = p.handlers(); return out;
    }
    std::string type = rule == 12 || rule == 13 ? "Button" : rule == 17 ? (in["action"].str() == "ClearString" ? "EditBox" : "Label") :
        rule == 18 ? "EditBox" : rule == 19 ? "Label" : rule == 20 || rule == 21 || rule == 23 ? "Image" : rule == 22 ? "ScrollAnim" : rule == 24 ? "Line" : rule == 25 ? "Bar" : rule == 26 ? "ScrollPanel" : "Container";
    Node *subject = node(p, type, "subject");
    if (rule == 6) {
        p.call("subject:SetSize", one(in["set_vector"])); out["GetSize"] = p.run("subject:GetSize()")[0]["value"]; out["GetSizeVal"] = values(p.run("subject:GetSizeVal()")); return out;
    }
    if (rule == 7) {
        subject->offset = Vec(in["offset"][0].num(), in["offset"][1].num()); p.call("subject:" + in["setter"].str(), in["value"].type == J::Array ? in["value"] : one(in["value"]));
        out["offset"] = values(p.run("subject:GetOffsetVal()")); return out;
    }
    if (rule == 8) {
        if (in.has("children")) { for (size_t i = 0; i < in["children"].a.size(); ++i) node(p, "Container", in["children"][i].str(), subject); out["GetNumChildren"] = p.run("subject:GetNumChildren()")[0]["value"]; }
        else { subject->hidden = in["local_hidden"].boolean(); p.context->hidden = in["ancestor_hidden"].boolean(); out["IsHidden"] = p.run("subject:IsHidden()")[0]["value"]; out["recursive_visibility_query"] = false; } return out;
    }
    if (rule == 9) {
        J before = p.lua.providerState["modal_stack"]; p.call("subject:" + in["call"].str(), one(in["value"]));
        std::string read = in["call"].str() == "SetModal" ? "IsModal" : in["call"].str() == "EnableToolTip" ? "IsToolTipEnabled" : "GetConsumeMouseOver";
        out["flag"] = p.run("subject:" + read + "()")[0]["value"]; out["manager_modal_collection_changed"] = before.dump() != p.lua.providerState["modal_stack"].dump(); return out;
    }
    if (rule == 10) {
        subject->hover = in["previous_hover"].boolean(); p.call("subject:SetDisabled", one(in["disabled"]));
        out["IsDisabled"] = p.run("subject:IsDisabled()")[0]["value"]; out["hover_cleared"] = in["previous_hover"].boolean() && !subject->hover; return out;
    }
    if (rule == 11) { p.call("subject:SetAnchor", one(in["anchor"])); out["horizontal"] = std::string(1, subject->anchorX); out["vertical"] = std::string(1, subject->anchorY); return out; }
    if (rule == 12) { p.call("subject:SetVoids", in["set_voids"]); out["GetVoid1"] = p.run("subject:GetVoid1()")[0]["value"]; out["GetVoid2"] = p.run("subject:GetVoid2()")[0]["value"]; return out; }
    if (rule == 13) {
        p.lua.evaluate(p.context, "f=function() __handler_calls=__handler_calls+1 end; for i=0,6 do subject:RegisterCallback(i,f) end; return nil");
        std::map<int, int> before = subject->callbacks; int slot = (int)in["slot"].num(); p.call("subject:ClearCallback", one(in["slot"]));
        out["callback_removed"] = !subject->callbacks.count(slot); before.erase(slot); out["other_slots_unchanged"] = before == subject->callbacks; return out;
    }
    if (rule == 15) {
        for (size_t i = 0; i < in["children"].a.size(); ++i) node(p, "Container", in["children"][i].str(), subject);
        bool propagated = false;
        std::string body = in["comparator_error"].boolean() ? "error('fixture')" : "distinct=(a~=b); __handler_calls=__handler_calls+1; return a:GetID()<b:GetID()";
        try { p.lua.evaluate(p.context, "subject:SortChildren(function(a,b) " + body + " end); return nil"); } catch (...) { propagated = true; }
        if (in["comparator_error"].boolean()) { out["protected"] = !propagated; out["valid_order_guaranteed"] = p.ui.missing.a.empty(); }
        else if (in["children"].a.size() == 1) out["comparator_calls"] = p.handlers();
        else out["comparator_receives_distinct_handles"] = p.lua.evaluate(p.context, "return distinct"); return out;
    }
    if (rule == 16) {
        Node *child = node(p, "Context", "child");
        if (in["action"].str() == "SetShutdown") {
            p.lua.evaluate(p.context, "child:SetShutdown(function() __handler_calls=__handler_calls+1 end); return nil");
            out["retained"] = child->handlers.count("shutdown") != 0; out["called_during_registration"] = p.handlers() != 0;
        } else {
            if (in["parent_handler"].type != J::Null) p.lua.evaluate(p.context, "ContextPtr:SetShowHideHandler(function(...) __handler_calls=__handler_calls+1; received={...}; end); return nil");
            p.run("child:CallParentShowHideHandler(true)");
            if (in["parent_handler"].type == J::Null) out["callback_calls"] = p.handlers();
            else { out["handler"] = p.handlers() == 1 ? "f" : "not invoked"; out["args"] = p.lua.evaluate(p.context, "return received"); }
        }
        return out;
    }
    if (rule == 17) {
        subject->text = in["old"].str(); p.call("subject:" + in["action"].str(), in.has("value") ? one(in["value"]) : J::array()); out["text"] = subject->text; return out;
    }
    if (rule == 18) {
        subject->id = in["control"].str("subject"); subject->text = in["text"].str();
        if (in["action"].str() == "EditMode") subject->xml.attr["EditMode"] = "1";
        p.run("subject:TakeFocus()");
        if (in["action"].str() == "EditMode") { out["snapshot"] = subject->editSnapshot; out["typed_characters_synthesized"] = subject->text != in["text"].str(); }
        else out["focus"] = p.ui.focus ? p.ui.focus->id : ""; return out;
    }
    if (rule == 19) { p.call("subject:SetTruncateWidth", one(in["value"])); out["truncate_width"] = subject->truncate; return out; }
    if (rule == 20) {
        subject->texture = in["texture_name"].str(); p.call("subject:SetTextureOffsetVal", in["offset"]);
        out["pixel_offset"] = subject->textureOffset.json(); out["uv_offset"] = subject->normalizedOrigin.json(); return out;
    }
    if (rule == 21) {
        size_t reads = p.ui.vfs.reads.a.size(); p.call("subject:SetTextureHandle", one(in["opaque_handle"]));
        out["retained_opaque_handle"] = subject->externalTextureHandle; out["resolve_as_filename"] = p.ui.vfs.reads.a.size() != reads; return out;
    }
    if (rule == 23) { p.call("subject:Resize", in["resize_to"]); out["size"] = subject->size.json(); out["result_count"] = p.arities.a.back(); return out; }
    if (rule == 22) { out["results"] = values(p.call("subject:SetMask", one(in["mask"]))); return out; }
    if (rule == 24) {
        p.call("subject:" + in["setter"].str(), in["value"].type == J::Array ? in["value"] : one(in["value"]));
        out["changed_field"] = in["setter"].str().substr(3); out["value"] = in["setter"].str() == "SetWidth" ? J(subject->lineWidth) : (in["setter"].str() == "SetStartVal" ? subject->lineStart : subject->lineEnd).json(); return out;
    }
    if (rule == 26) { subject->scrollRatio = (float)in["stored_ratio"].num(); subject->scrollRatioKnown = true; out["GetRatio"] = p.run("subject:GetRatio()")[0]["value"]; return out; }
    if (rule == 25) {
        bool fg = in["setter"].str() == "SetFGColor"; Color before = subject->chrome[fg ? 1 : 0]->color;
        J vector = J::object(); const char *fields[] = {"x","y","z","w"}; for (int i = 0; i < 4; ++i) vector[fields[i]] = in["rgba"][i];
        p.call("subject:" + in["setter"].str(), one(vector)); Color value = subject->chrome[fg ? 0 : 1]->color, other = subject->chrome[fg ? 1 : 0]->color;
        out["target_channel"] = fg ? "FG" : "BG"; out["rgba"] = numbers(value.r, value.g, value.b, value.a);
        out["other_channel_unchanged"] = before.r == other.r && before.g == other.g && before.b == other.b && before.a == other.a; return out;
    }
    if (rule == 28 || rule == 29) {
        Node *replay = node(p, "ReplayMap", "replay");
        J result;
        if (rule == 28) result = p.call("replay:SetMapSize", in["actual_args"]);
        else {
            p.call("replay:SetMapSize", parseJson("[2,2,0]")); J args = J::array();
            args.add(in["in_bounds"].boolean() ? 0 : 3); args.add(0); args.add(0); args.add(in["last_actual_arg"]);
            result = p.call("replay:SetPlot", args);
        }
        if (!result.a.empty()) out["returned"] = values(result);
        if (rule == 28 || result.a.empty()) out["result_count"] = p.arities.a.back(); return out;
    }
    throw std::runtime_error("NOT RUN: resource/world/replay receiver fixture is not installed for this handle vector");
}
}
