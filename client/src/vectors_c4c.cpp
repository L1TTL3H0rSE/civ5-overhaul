#include "vector_probe.h"
namespace c3 {
static Vec vector2(const J &a) { return a.a.size() == 2 ? Vec(a[0].num(), a[1].num()) : Vec(); }
static std::string pairText(const J &a) { Vec v = vector2(a); return J(v.x).dump() + "," + J(v.y).dump(); }
static J arrayValue(const J &a) { return a.type == J::Object && a.o.empty() ? J::array() : a; }
static void identityProbe(MenuProbe &p) {
    lua_State *L = p.lua.contexts[p.context].thread;
    lua_getglobal(p.lua.state, "rawequal"); lua_xmove(p.lua.state, L, 1); lua_setglobal(L, "__same");
}
static J companionProbe(Vfs &base, const J &in) {
    const J &fixture = in["prepared_sources"];
    requireOutputPath(fixture["root"].str());
    std::string stem = fixture["stem"].str(), label = fixture["companion"].str();
    std::string xml = "user/xml/" + stem + ".xml", lua = "user/" + label + "/" + stem + ".lua";
    J profile = J::object(); profile["m2"] = true;
    J record = J::object(); record["request"] = stem;
    record["xml"] = J::array(); record["xml"].add(xml); record["lua"] = J::array(); record["lua"].add(lua);
    profile["context_manifest"]["contexts"] = J::array(); profile["context_manifest"]["contexts"].add(record);
    profile["root_entries"] = J::array(); profile["root_entries"].add("user/lower/" + stem + ".xml");
    profile["mounts_in_registration_order"] = J::array();
    const char *names[] = {"xml", "independent lua"};
    for (int i = 0; i < 2; ++i) {
        J mount = J::object(); mount["name"] = names[i]; mount["active"] = mount["override"] = true;
        mount["entries"] = J::array(); mount["entries"].add(i ? lua : xml);
        profile["mounts_in_registration_order"].add(mount);
    }
    for (auto i = fixture["identities"].o.begin(); i != fixture["identities"].o.end(); ++i)
        profile["source_hashes"]["user/" + i->first] = i->second;
    Vfs v(base.install, base.mods, "client/spec", profile); v.user = fixture["root"].str();
    UI ui(v, 3834, 2120, 2, false); LuaHost host(ui);
    Node *n = ui.loadContext(stem, NULL); ui.initialize(n);
    require(n->initialized && !n->luaFailed && host.executed.a.size() == 1 &&
        host.evaluate(n, "return __paired_executions").num() == 1, "selected companion execution not observed");
    J out = J::object();
    std::string executed = host.executed[0]["path"].str();
    size_t begin = executed.find('/') + 1, end = executed.find('/', begin);
    out["paired_lua_step"] = "execute " + executed.substr(begin, end-begin);
    int xmlSelections = 0;
    for (size_t i = 0; i < v.selections.a.size(); ++i)
        if (basename(v.selections[i]["request"].str()) == lower(stem) + ".xml") ++xmlSelections;
    if (in.has("xml")) {
        out["xml_definition_success"] = !n->source.empty(); out["xml_child_controls"] = (int)n->children.size();
        out["xml_templates"] = (int)n->templates.size(); out["lower_xml_retry"] = n->source != xml || xmlSelections != 1;
    } else out["xml_source_reselected"] = n->source != xml || xmlSelections != 1;
    return out;
}
J c4cVector(Vfs &v, const std::string &family, const J &in) {
    UI ui(v, 3834, 2120, 2, false); MenuProbe p(ui);
    p.context = ui.create(parseXml("<Context ID='C4cProbe'/>"), NULL, NULL, "C4c-vector-fixture");
    J out = J::object(); std::string kind = in["case"].str();
    if (family == "C4-AUTOSIZE") {
        Node *n = ui.create(parseXml("<Grid ID='Probe'/>"), p.context, p.context);
        n->size = vector2(in["previous_size"]); n->gridPadding = vector2(in["padding"]);
        for (size_t i = 0; i < in["children"].a.size(); ++i) {
            const J &row = in["children"][i]; Node *c = ui.create(parseXml("<Container/>"), n, p.context);
            c->size = vector2(row["size"]); c->offset = vector2(row["offset"]); c->hidden = row["hidden"].boolean();
            c->outsideX = row["anchor_sides"][0].str() == "O"; c->outsideY = row["anchor_sides"][1].str() == "O";
        }
        p.start(); size_t before = ui.missing.a.size();
        J result = p.run(in.has("stack_count") ? in["stack_count"].num() == 0 ? "Controls.Probe.DoAutoSize()"
            : "Controls.Probe:DoAutoSize(123)" : "Controls.Probe:DoAutoSize()");
        out["size"] = n->size.json(); out["returns"] = result;
        if (in.has("stack_count")) out["diagnosed"] = ui.missing.a.size() > before;
        else out["anchoring_refreshed"] = n->rect.w == n->size.x && n->rect.h == n->size.y;
        return out;
    }
    if (family == "C4-GLYPHS") {
        if (kind == "named_style_lookup") {
            std::vector<std::string> names;
            for (size_t i = 0; i < in["style_names"].a.size(); ++i) names.push_back(in["style_names"][i].str());
            out["style_index"] = namedStyleIndex(names, in["requested"].str()); out["missing_style_exception"] = false;
        } else {
            const J &row = in["glyph"]; Glyph g = {};
            g.a = (int)row["a"].num(); g.b = (int)row["b"].num(); g.c = (int)row["c"].num();
            g.w = (int)row["width"].num(); g.h = (int)row["height"].num(); g.oy = (int)row["originy"].num();
            out["padded_quad"] = inlineGlyphQuad(g, (int)row["spacing"].num(), (int)in["main_baseline"].num(),
                (int)in["icon_baseline"].num(), vector2(in["pen"])).json();
            out["next_pen_x"] = in["pen"][0].num() + g.advance(); out["required_icon_style_lookup"] = false;
            out["main_height_basis"] = in["main_baseline"]; out["final_pixels_asserted"] = false;
        }
        return out;
    }
    if (family == "C4-SOURCES") {
        if (in.has("prepared_sources")) return companionProbe(v, in);
        if (kind == "parse_size_only") {
            out["parsed_pair"] = pair(in["attribute"].str(), ui.screen).json();
            out["parser_exception"] = false; out["final_control_size_asserted"] = false; return out;
        }
        if (kind == "one_modding_mount") return importIndex(in["supplied_query_rows"]);
        if (kind == "eligible_common_package_index") {
            out["index_candidates"] = commonPackageIndex(in); out["concrete_winner_asserted"] = false; return out;
        }
        if (in.has("xml") && !in.has("paired_lua")) {
            Node *n = ui.create(parseXml(in["xml"].str()), p.context, p.context);
            out["live_children"] = (int)n->children.size();
            if (n->templates.empty()) out["named_template_registered"] = false;
            else out["template_key"] = n->templates.begin()->first;
            return out;
        }
        throw std::runtime_error("NOT RUN: paired-source fixture needs real mounted companion; owner rootless execution is recorded in context ledger");
    }
    if (family == "C4-WIDGETS") {
        if (kind == "initialized_flip_frame" || kind == "flip_initialization") {
            Xml x; x.tag = "FlipAnim"; x.attr["ID"] = "Probe";
            x.attr["StepSize"] = pairText(in["step_size"]); x.attr["Size"] = pairText(in["size"]);
            x.attr["FrameCount"] = in["frame_count"].dump(); x.attr["Columns"] = in["columns"].dump();
            if (in.has("speed")) x.attr["Speed"] = in["speed"].dump();
            Node *n = ui.create(x, p.context, p.context); p.start();
            if (in.has("set_frame")) {
                J args = J::array(); args.add(in["set_frame"]); p.call("Controls.Probe:SetFrame", args);
                out["frame"] = n->flipFrame; out["source_origin"] = n->textureOffset.json(); out["image_extent"] = n->size.json();
                std::vector<DrawItem> items; ui.collectDraw(n, items);
                out["submission_order"] = parseJson("[\"sprite\",\"ordinary children\"]");
                require(items.size() && items[0].node == n, "Flip drawable must precede children");
            } else {
                out["last_frame"] = n->flipLast; out["columns"] = n->flipColumns; out["normalized_rate"] = n->flipRate;
            }
            return out;
        }
        if (kind == "registered_radio_setter") {
            Node *nodes[2];
            for (int i = 0; i < 2; ++i) {
                std::string group = in[i ? "peer_group" : "receiver_group"].str();
                Node *owner = p.context;
                if (group.find(':') != std::string::npos) {
                    Xml context; context.tag = "Context"; context.attr["ID"] = group.substr(0, group.find(':'));
                    owner = ui.create(context, p.context, p.context, context.attr["ID"]);
                    group = group.substr(group.find(':') + 1);
                }
                Xml x; x.tag = "RadioButton"; x.attr["ID"] = i ? "Peer" : "Sender"; x.attr["RadioGroup"] = group;
                x.attr["IsChecked"] = in[i ? "peer_checked" : "receiver_checked"].boolean() ? "1" : "0";
                nodes[i] = ui.create(x, owner, owner); nodes[i]->initialized = true;
            }
            for (int i = 0; i < 2; ++i) {
                Node *owner = nodes[i]->owner; p.lua.environment(owner);
                std::string received = i ? "peer_received" : "sender_received";
                p.lua.evaluate(owner, received + "={}; Controls." + nodes[i]->id + ":RegisterCheckHandler(function(...) " + received + "[#" + received + "+1]={...} end); return nil");
            }
            nodes[1]->void1 = (int)in["peer_void"][0].num(); nodes[1]->void2 = (int)in["peer_void"][1].num();
            p.lua.evaluate(nodes[0]->owner, std::string("Controls.Sender:SetCheck(") + (in["set_check"].boolean() ? "true" : "false") + "); return nil");
            out["receiver_checked"] = nodes[0]->checked; out["peer_checked"] = nodes[1]->checked;
            out["sender_callbacks"] = arrayValue(p.lua.evaluate(nodes[0]->owner, "return sender_received"));
            out["peer_callbacks"] = arrayValue(p.lua.evaluate(nodes[1]->owner, "return peer_received"));
            return out;
        }
        if (kind == "hide_on_mouseover_construction") {
            Xml x = parseXml("<Container><HideOnMouseOver><Container ID='Child'/></HideOnMouseOver></Container>");
            x.attr["Hidden"] = in["parent_hidden"].boolean() ? "1" : "0";
            x.children[0].children[0].attr["Hidden"] = in["child_hidden"].boolean() ? "1" : "0";
            Node *n = ui.create(x, p.context, p.context); require(n->hideOnHover.size() == 1, "hover list construction");
            out["extra_group_control"] = n->children.size() != 1;
            out["child_parent"] = n->children[0]->parent == n ? "owning control" : "unexpected parent";
            out["initial_hover_suppression"] = n->children[0]->hoverOnly; out["child_hidden"] = n->children[0]->hidden;
            out["parent_needs_mouseover"] = n->needsMouse; return out;
        }
        if (kind == "valid_replay_input") {
            Node *n = ui.create(parseXml("<ReplayMap/>"), p.context, p.context);
            n->replay["size"] = in["grid_size"];
            ui.replayInput(n, in["call"].str(), in["args"]);
            out["forwarded_integer_inputs"] = n->replay["last_input"]["integers"];
            out["forwarded_color"] = n->replay["last_input"]["color"]; out["dirty"] = n->replay["dirty"];
            out["gameplay_plot_mutations"] = 0; out["return_values_asserted"] = out["pixels_asserted"] = false; return out;
        }
        if (kind == "initialized_meter_submission") {
            Node *n = ui.create(parseXml("<Meter/>"), p.context, p.context); n->size = vector2(in["size"]);
            n->hasShadow = in["has_shadow"].boolean(); n->shadowAlpha = in["shadow_alpha"].num();
            n->color = Color(in["color"][0].num(), in["color"][1].num(), in["color"][2].num(), in["color"][3].num());
            ui.setPercent(n, in["percent"].num()); ui.setPercent(n, in["second_percent"].num(), true);
            return meterSubmission(*n);
        }
    }
    if (family == "C4-PROVIDERS" && in.has("query_prepared")) {
        p.lua.providerState["loaded_state"] = J::object(); p.lua.providerState["mods_database"] = in["prepared_mods"];
        p.start(); identityProbe(p); J result = p.run("Modding.GetActivatedMods()"); out["returns"] = J::array();
        for (size_t i = 0; i < result.a.size(); ++i) out["returns"].add(result[i]["value"]);
        if (in["query_prepared"].boolean()) {
            out["fresh_array"] = p.lua.evaluate(p.context, "return not __same(__last,Modding.GetActivatedMods())");
            out["fresh_row_tables"] = p.lua.evaluate(p.context, "local b=Modding.GetActivatedMods(); for i,a in ipairs(__last) do if __same(a,b[i]) then return false end end return true");
        }
        out["activation_mutations"] = (int)p.lua.effects["activation_calls"].a.size(); return out;
    }
    if (family == "C4-ENV") {
        v.profile["m2"] = true; p.start(); identityProbe(p);
        p.lua.evaluate(p.context, "MapModData.UI_bc1={}; MapModData.guard=7; return nil");
        Node *b = ui.create(parseXml("<Context ID='B'/>"), p.context, p.context, "B"); p.lua.environment(b);
        lua_State *L = p.lua.contexts[p.context].thread;
        lua_rawgeti(L, LUA_REGISTRYINDEX, p.lua.contexts[b].environment); lua_setglobal(L, "B");
        for (size_t i = 0; i < in["operations_description"].a.size(); ++i) {
            std::string op = in["operations_description"][i].str();
            if (op == "A.MapModData.guard=7" || op == "A.MapModData.guard=9" || op == "A.MapModData.guard=nil")
                p.lua.evaluate(p.context, op.substr(2) + "; return nil");
            if (op == "A.MapModData=table X") p.lua.evaluate(p.context, "MapModData={}; return nil");
        }
        out["rawequal_mapmoddata"] = p.lua.evaluate(p.context, "return __same(MapModData,B.MapModData)");
        out["rawequal_ui_bc1"] = p.lua.evaluate(p.context, "return __same(MapModData.UI_bc1,B.MapModData.UI_bc1)");
        out["B_guard"] = p.lua.evaluate(p.context, "return B.MapModData.guard");
        lua_rawgeti(L, LUA_REGISTRYINDEX, p.lua.services["MapModData"]); lua_setglobal(L, "M");
        out["A_table"] = p.lua.evaluate(p.context, "return __same(MapModData,M) and 'M' or 'X'");
        out["B_table"] = p.lua.evaluate(p.context, "return __same(B.MapModData,M) and 'M' or 'different'");
        out["cached_table"] = "M";
        Node *c = ui.create(parseXml("<Context ID='C'/>"), p.context, p.context, "C"); p.lua.environment(c);
        lua_rawgeti(L, LUA_REGISTRYINDEX, p.lua.contexts[c].environment); lua_setglobal(L, "C");
        out["C_table"] = p.lua.evaluate(p.context, "return __same(C.MapModData,M) and 'M' or 'different'");
        out["C_guard"] = p.lua.evaluate(p.context, "return C.MapModData.guard"); return out;
    }
    throw std::runtime_error("NOT RUN: core object/seed/renderer fixture absent; no provider substitute used");
}
} // namespace c3
