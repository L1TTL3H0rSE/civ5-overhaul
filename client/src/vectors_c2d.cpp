#include "vector_probe.h"
namespace c3 {
static J values(const J &typed) {
    J out = J::array();
    for (size_t i = 0; i < typed.a.size(); ++i) out.add(typed[i]["value"]);
    return out;
}
static void controlGlobal(MenuProbe &p, const std::string &key, Node *node) {
    lua_State *L = p.lua.contexts[p.context].thread; p.lua.control(L, node); lua_setglobal(L, key.c_str());
}
static Node *observedControl(MenuProbe &p, const std::string &expression) {
    p.lua.evaluate(p.context, "__observed_control=" + expression + "; return nil");
    lua_State *L = p.lua.contexts[p.context].thread; lua_getglobal(L, "__observed_control");
    Node *node = luaControl(L, -1); lua_pop(L, 1); return node;
}
static bool sameTable(MenuProbe &p, const std::string &left, const std::string &right) {
    p.lua.evaluate(p.context, "__compare_tables={" + left + "," + right + "}; return nil");
    lua_State *L = p.lua.contexts[p.context].thread; lua_getglobal(L, "__compare_tables");
    lua_rawgeti(L, -1, 1); lua_rawgeti(L, -2, 2); bool same = lua_rawequal(L, -1, -2) != 0;
    lua_pop(L, 3); return same;
}
static void outputTables(MenuProbe &p, const J &tables) {
    p.lua.evaluate(p.context, "__original_tables={}; return nil");
    for (std::map<std::string,J>::const_iterator i = tables.o.begin(); i != tables.o.end(); ++i) {
        p.global(i->first, i->second);
        p.lua.evaluate(p.context, "__original_tables['" + i->first + "']=" + i->first + "; return nil");
    }
}
static int nodeCount(Node *n) {
    int count = 1; for (size_t i = 0; i < n->children.size(); ++i) count += nodeCount(n->children[i]);
    for (size_t i = 0; i < n->chrome.size(); ++i) count += nodeCount(n->chrome[i]); return count;
}
static std::string structure(Node *n) {
    std::string out = n->type + ":" + n->id + "[";
    for (size_t i = 0; i < n->children.size(); ++i) out += structure(n->children[i]); return out + "]";
}
static J indexedVector(Vfs &v, const J &in) {
    UI ui(v); MenuProbe p(ui); const J &fixture = in["fixture"];
    Xml source = v.xml(fixture["template_source"].str()), root; root.tag = "Context";
    root.attr["ID"] = fixture["context_id"].str("Caller");
    for (size_t i = 0; i < source.children.size(); ++i)
        if (source.children[i].tag == "Instance" && source.children[i].get("Name") == fixture["template_name"].str()) root.children.push_back(source.children[i]);
    require(root.children.size() == 1, "indexed vector template missing");
    p.context = ui.create(root, NULL, NULL, "C2d-indexed");
    Node *parentOwner = p.context;
    if (fixture.has("foreign_parent_context")) {
        Xml foreign = parseXml("<Context><Instance Name='ItemInstance'>" + fixture["foreign_template_same_name"].str() + "</Instance></Context>");
        foreign.attr["ID"] = fixture["foreign_parent_context"].str(); parentOwner = ui.create(foreign, p.context, p.context, "C2d-foreign");
    }
    Xml stack; stack.tag = "Stack"; stack.attr["ID"] = fixture["foreign_parent"].str("Stack");
    Node *parent = ui.create(stack, parentOwner, parentOwner, parentOwner->instance);
    std::map<Node *, std::string> labels;
    for (size_t i = 0; i < fixture["existing_direct_children"].a.size(); ++i) {
        std::string label = fixture["existing_direct_children"][i].str(); Xml x; x.tag = "Box";
        x.attr["Size"] = "10,10";
        if (label.find("anonymous:") != 0) x.attr["ID"] = label;
        if (label.find("hidden:") == 0) x.attr["Hidden"] = "1";
        labels[ui.create(x, parent, parentOwner, parentOwner->instance)] = label;
    }
    p.start(); controlGlobal(p, "__parent", parent); outputTables(p, fixture["output_tables"]);
    J out = J::object(), results = J::array(); std::vector<Node *> roots;
    std::string tableName;
    for (size_t i = 0; i < in["operations"].a.size(); ++i) {
        const J &op = in["operations"][i]; std::string call = op["call"].str(); p.global("__args", op["args"]);
        if (call.find("ContextPtr.BuildInstance") == 0) {
            tableName = op["args"][1].str(); bool indexed = call == "ContextPtr.BuildInstanceForControlAtIndex";
            J result = p.run("ContextPtr:" + call.substr(11) + "(__args[1]," + tableName + ",__parent" + (indexed ? ",__args[4])" : ")"));
            Node *created = p.returned.back(); require(created != NULL, "indexed vector did not return root"); roots.push_back(created);
            labels[created] = fixture.has("new_root_labels") ? fixture["new_root_labels"][roots.size()-1].str() : fixture["new_root_label"].str("new");
            out["return_arity"] = (int)result.a.size(); results.add(values(result));
        } else {
            require(call.find("Control.") == 0, "unsupported indexed-vector stimulus");
            results.add(values(p.call(op["target"].str() + ":" + call.substr(8), op["args"])));
        }
    }
    require(!roots.empty(), "indexed vector has no construction"); Node *last = roots.back();
    out["root_parent"] = last->parent->id; out["owning_context"] = last->owner->id;
    out["selected_template_owner"] = last->owner->id; out["roots_created"] = (int)roots.size();
    out["direct_child_order"] = J::array();
    for (size_t i = 0; i < parent->children.size(); ++i) out["direct_child_order"].add(labels[parent->children[i]]);
    std::set<Node *> distinct(roots.begin(), roots.end()); out["distinct_native_roots"] = distinct.size() == roots.size();
    bool same = true; for (size_t i = 1; i < roots.size(); ++i) same = same && structure(roots[0]) == structure(roots[i]);
    out["same_template_structure"] = same;
    out["output_table_same"] = sameTable(p, tableName, "__original_tables['" + tableName + "']");
    out["output_values"] = p.lua.evaluate(p.context, "return " + tableName);
    out["output_has_controls"] = J::array();
    const char *ids[] = {"Button", "Icon", "Help", "Name"};
    for (int i = 0; i < 4; ++i) if (observedControl(p, tableName + "." + ids[i])) out["output_has_controls"].add(ids[i]);
    out["control_state"] = J::object();
    for (size_t i = 0; i < in["operations"].a.size(); ++i) if (in["operations"][i].has("target")) {
        std::string target = in["operations"][i]["target"].str(); Node *node = observedControl(p, target);
        require(node, "vector target absent"); out["control_state"][target] = J::object();
        out["control_state"][target]["text"] = node->text; out["control_state"][target]["void1"] = node->void1;
    }
    out["callbacks"] = J::array(); if (p.handlers()) out["callbacks"].add(p.handlers());
    out["call_results"] = results; require(ui.missing.a.empty(), "indexed vector diagnostics"); return out;
}
static std::string callbackLabel(MenuProbe &p, Node *node) {
    if (!node->handlers.count("tooltip")) return "";
    lua_State *L = p.lua.contexts[p.context].thread; int base = lua_gettop(L);
    lua_rawgeti(L, LUA_REGISTRYINDEX, node->handlers["tooltip"]); std::string label;
    for (int i = 1;; ++i) {
        const char *name = lua_getupvalue(L, base+1, i); if (!name) break;
        if (std::string(name) == "label") label = p.lua.get(L, -1).str(); lua_pop(L, 1);
    }
    lua_settop(L, base); return label;
}
static J tooltipVector(Vfs &v, const J &in) {
    UI ui(v); MenuProbe p(ui); const J &fixture = in["fixture"];
    Xml root; root.tag = "Context"; root.attr["ID"] = fixture["context_id"].str("TipOwner");
    p.context = ui.create(root, NULL, NULL, "C2d-tooltip");
    Node *basic[4]; const char *fields[] = {"root", "container", "label", "grid"};
    for (int i = 0; i < 4; ++i) {
        Xml x; x.tag = "Container"; x.attr["ID"] = fixture["basic_controls"][fields[i]].str();
        basic[i] = ui.create(x, p.context, p.context, p.context->instance);
    }
    for (std::map<std::string,J>::const_iterator i = fixture["controls"].o.begin(); i != fixture["controls"].o.end(); ++i) {
        Xml x; x.tag = "Button"; x.attr["ID"] = i->first;
        Node *control = ui.create(x, p.context, p.context, p.context->instance);
        ui.setText(control, i->second["visible_text"].str());
    }
    p.start(); outputTables(p, fixture["output_tables"]);
    if (fixture["basic_controls_registered"].boolean())
        p.run("TTManager:RegisterBasicControls(Controls.ToolTipRoot,Controls.ToolTipStore,Controls.ToolTipText,Controls.ToolTipGrid)");
    if (in.has("xml")) {
        Xml xml = parseXml(in["xml"].str());
        for (size_t i = 0; i < xml.children.size(); ++i) {
            require(xml.children[i].tag == "ToolTipType", "unexpected tooltip fixture declaration");
            ui.declareTooltip(p.context, xml.children[i]);
        }
    }
    int count = nodeCount(ui.root), getTypes = 0; J out = J::object(), results = J::array();
    for (size_t i = 0; i < in["operations"].a.size(); ++i) {
        const J &op = in["operations"][i]; std::string call = op["call"].str(); p.global("__args", op["args"]);
        if (call == "initialize fixture") { ui.initialize(p.context); continue; }
        if (call == "release_local_reference") { p.lua.evaluate(p.context, "__tip_callback=nil; return nil"); continue; }
        if (call == "collectgarbage") { p.call(call, op["args"]); continue; }
        if (call == "TTManager.RegisterBasicControls") {
            results.add(values(p.run("TTManager:RegisterBasicControls(Controls.ToolTipRoot,Controls.ToolTipStore,Controls.ToolTipText,Controls.ToolTipGrid)")));
        } else if (call == "TTManager.GetTypeControlTable") {
            results.add(values(p.run("TTManager:GetTypeControlTable(__args[1]," + op["args"][1].str() + ")"))); ++getTypes;
        } else if (call == "Control.SetToolTipCallback") {
            p.lua.evaluate(p.context, "local label=__args[1]; __tip_callback=function() __handler_calls=__handler_calls+1; return label end; "
                "__weak_callback=setmetatable({__tip_callback},{__mode='v'}); return nil");
            J result = p.run("Controls." + op["target"].str() + ":SetToolTipCallback(__tip_callback)");
            results.add(values(result)); out["setter_return_arity"] = (int)result.a.size();
        } else {
            require(call.find("Control.") == 0, "unsupported tooltip vector stimulus");
            results.add(values(p.call("Controls." + op["target"].str() + ":" + call.substr(8), op["args"])));
        }
    }
    out["call_results"] = results; out["additional_controls_created"] = nodeCount(ui.root) - count;
    out["basic_control_identities_preserved"] = ui.tipRoot == basic[0] && ui.tipContainer == basic[1] && ui.tipLabel == basic[2] && ui.tipGrid == basic[3];
    out["control_state"] = J::object(); out["retained_callbacks"] = J::array();
    for (std::map<std::string,J>::const_iterator i = fixture["controls"].o.begin(); i != fixture["controls"].o.end(); ++i) {
        Node *node = p.context->controls[i->first]; J state = J::object();
        state["visible_text"] = node->text; state["tooltip_eligible"] = node->toolTipEligible; state["tooltip_type"] = node->toolTipType;
        out["control_state"][i->first] = state;
        std::string label = callbackLabel(p, node); if (!label.empty()) {
            require(p.lua.evaluate(p.context, "return type(__weak_callback[1])=='function'").boolean(), "tooltip callback did not survive GC");
            out["retained_callbacks"].add(label); out["control_callback"] = label;
        }
    }
    out["callbacks"] = J::array(); if (p.handlers()) out["callbacks"].add(p.handlers());
    out["type_roots_created"] = (int)ui.tooltipTypes.size(); out["get_type_calls"] = getTypes;
    if (!ui.tooltipTypes.empty()) {
        Node *tip = ui.tooltipTypes.begin()->second;
        out["type_root"] = tip->id; out["root_parent"] = tip->parent->id; out["root_hidden"] = tip->hidden;
        out["owning_context"] = tip->owner->id;
    }
    if (fixture["output_tables"].has("out")) {
        J actual = p.lua.evaluate(p.context, "return out"); out["output_values"] = actual;
        out["output_table_same"] = sameTable(p, "out", "__original_tables.out");
        J keys = J::array(); std::set<std::string> recorded;
        for (std::map<std::string,J>::const_iterator i = fixture["output_tables"]["out"].o.begin(); i != fixture["output_tables"]["out"].o.end(); ++i)
            if (actual.has(i->first)) { keys.add(i->first); recorded.insert(i->first); }
        for (std::map<std::string,J>::const_iterator i = actual.o.begin(); i != actual.o.end(); ++i)
            if (!recorded.count(i->first)) keys.add(i->first);
        out["output_keys"] = keys;
    }
    if (fixture["output_tables"].has("out1") && fixture["output_tables"].has("out2")) {
        Node *a = observedControl(p, "out1.TipGrid"), *b = observedControl(p, "out2.TipGrid");
        Node *c = observedControl(p, "out1.TipLabel"), *d = observedControl(p, "out2.TipLabel");
        out["same_native_controls_across_outputs"] = a && a == b && c && c == d;
    }
    require(ui.missing.a.empty(), "tooltip vector diagnostics"); return out;
}
J c2dVector(Vfs &v, const std::string &family, const J &in) {
    if (in.has("prepared_database")) v.profile["database"] = in["prepared_database"];
    v.profile["provider_state"]["cold_frontend"] = true;
    if (family == "C2-INSTANCE") return indexedVector(v, in);
    if (family == "C2-TOOLTIP") return tooltipVector(v, in);
    UI ui(v); MenuProbe p(ui);
    Xml root; root.tag = "Context"; root.attr["ID"] = "C2dProbe";
    p.context = ui.create(root, NULL, NULL, "C2d-vector"); p.start();
    for (std::map<std::string, J>::const_iterator i = in["provider_state"].o.begin(); i != in["provider_state"].o.end(); ++i)
        p.lua.providerState[i->first] = i->second;
    J out = J::object(), results = J::array(), last;
    if (in.has("fixture_chunks")) {
        v.includeList.clear();
        for (size_t i = 0; i < in["include_file_list"].a.size(); ++i) v.includeList.push_back(in["include_file_list"][i].str());
        for (std::map<std::string,J>::const_iterator i = in["fixture_chunks"].o.begin(); i != in["fixture_chunks"].o.end(); ++i)
            p.lua.includeFixtures[i->first] = i->second.str();
        try { p.call("include", in["operations"][0]["args"]); }
        catch (const std::exception &) { }
        require(!p.lua.executed.a.empty(), "include fixture produced no execution record");
        out["include_completed"] = p.lua.executed.a.back()["completed"];
        out["global_fields"] = p.lua.evaluate(p.context, "return {fixture_sentinel=fixture_sentinel}");
        std::string failure = p.lua.executed.a.back()["failure"]["error"].str();
        size_t location = failure.find(": "); out["failure"] = location == std::string::npos ? failure : failure.substr(location+2);
        out["execution"] = p.lua.executed; out["diagnostics"] = ui.missing; return out;
    }
    for (size_t i = 0; i < in["operations"].a.size(); ++i) {
        const J &op = in["operations"][i]; std::string call = op["call"].str();
        if (call == "execute_unchanged_include") {
            p.lua.include(p.context, op["args"][0].str(), false); continue;
        }
        if (call == "type") last = p.run("type(" + op["args"][0].str() + ")");
        else last = p.call(call, op["args"]);
        results.add(values(last));
    }
    out["call_results"] = results;
    out["settings_writes"] = p.lua.effects["store_writes"];
    out["gameplay_invocations"] = J::array();
    for (size_t i = 0; i < p.lua.calls.a.size(); ++i) {
        const J &call = p.lua.calls[i]; std::string name = call["api"].str();
        if (call.has("enter_sequence") && (name == "UI.GetHeadSelectedCity" || name == "UI.GetNumCurrentDeals" || name == "UI.LoadCurrentDeal"))
            out["gameplay_invocations"].add(call);
    }
    if (!in["operations"].a.empty() && in["operations"][0]["call"].str().find("Locale.GetSupported") == 0 &&
        !last.a.empty() && !last[0]["value"].a.empty()) {
        const J &record = last[0]["value"][0]; J fields = J::array();
        const char *names[] = {"Type", "DisplayName", "Path"};
        for (int i = 0; i < 3; ++i) if (record.has(names[i])) fields.add(names[i]);
        require(record.o.size() == fields.a.size(), "language record has unexpected fields"); out["record_fields_exact"] = fields;
    }
    if (!last.a.empty()) {
        out["last_return_type"] = last[0]["type"];
        out["last_return_fields"] = last[0]["value"];
    }
    out["diagnostics"] = ui.missing;
    require(ui.missing.a.empty(), "C2d vector generated provider diagnostic");
    return out;
}
}
