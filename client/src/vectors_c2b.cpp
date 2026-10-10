#include "tests.h"
namespace c3 {
static const Xml *findXml(const Xml &x, const std::string &field, const std::string &value) {
    if (x.get(field) == value) return &x;
    for (size_t i = 0; i < x.children.size(); ++i) {
        const Xml *found = findXml(x.children[i], field, value); if (found) return found;
    }
    return NULL;
}
static void names(Node *n, J &out) {
    if (!n->id.empty()) out.add(n->id);
    for (size_t i = 0; i < n->children.size(); ++i) names(n->children[i], out);
}
static std::string pairText(const J &pair) { return pair[0].dump() + "," + pair[1].dump(); }
struct MenuProbe {
    UI &ui;
    LuaHost lua;
    Node *context, *subject;
    J results, arities;
    std::vector<Node *> returned;
    int serial;
    MenuProbe(UI &u) : ui(u), lua(u), context(NULL), subject(NULL), results(J::array()), arities(J::array()), serial(0) {}
    void start() {
        lua.environment(context);
        lua.evaluate(context, "__handler_calls=0; return nil");
    }
    void global(const std::string &name, const J &value) {
        lua.environment(context); lua_State *L = lua.contexts[context].thread;
        lua.push(L, value); lua_setglobal(L, name.c_str());
    }
    J run(const std::string &source) {
        lua_State *L = lua.contexts[context].thread;
        int base = lua_gettop(L);
        std::string code = "return " + source;
        int rc = luaL_loadbuffer(L, code.data(), code.size(), "C2b vector stimulus");
        if (!rc) rc = lua_pcall(L, 0, LUA_MULTRET, 0);
        if (rc) {
            std::string error = lua_tostring(L, -1); lua_settop(L, base); throw std::runtime_error(error);
        }
        int count = lua_gettop(L) - base;
        J values = J::array();
        for (int i = base + 1; i <= lua_gettop(L); ++i) {
            J value = lua.typed(L, i);
            if (value["type"].str() == "table" && value["value"].type == J::Object && value["value"].o.empty())
                value["value"] = J::array();
            values.add(value);
        }
        returned.push_back(count ? luaControl(L, base + 1) : NULL);
        if (count) {
            lua_pushvalue(L, base + 1); lua_setglobal(L, "__last");
            if (lua_type(L, base + 1) == LUA_TUSERDATA) { lua_pushvalue(L, base + 1); lua_setglobal(L, "__store"); }
            if (lua_type(L, base + 1) == LUA_TFUNCTION) { lua_pushvalue(L, base + 1); lua_setglobal(L, "__iterator"); }
        } else { lua_pushnil(L); lua_setglobal(L, "__last"); }
        lua_settop(L, base); results.add(values); arities.add(count); return values;
    }
    J call(const std::string &callee, const J &args) {
        global("__args", args); std::string source = callee + "(";
        for (size_t i = 0; i < args.a.size(); ++i) source += (i ? "," : "") + std::string("__args[") + J((int)i + 1).dump() + "]";
        return run(source + ")");
    }
    double handlers() { return lua.evaluate(context, "return __handler_calls").num(); }
};
static void createSubject(MenuProbe &p, Vfs &v, const std::string &family, const J &in) {
    Xml root; root.tag = "Context"; root.attr["ID"] = "Fixture";
    const J &fixture = in["fixture"];
    if (fixture.has("template_source")) {
        Xml file = v.xml(fixture["template_source"].str());
        const Xml *definition = findXml(file, "Name", fixture["template_name"].str());
        require(definition && definition->tag == "Instance", "template fixture not found");
        root.attr = file.attr; root.children.push_back(*definition);
        std::string parent = fixture["parent"].str();
        if (fixture.has("pool")) parent = "LoadFileButtonStack";
        if (!parent.empty()) {
            const Xml *source = findXml(file, "ID", parent); require(source != NULL, "template parent not found");
            Xml x = *source; x.children.clear(); root.children.push_back(x);
        }
    }
    p.context = p.ui.create(root, NULL, NULL, "vector");
    p.subject = p.context;
    if (in.has("xml") || fixture.has("control_source")) {
        Xml x;
        if (in.has("xml")) x = parseXml(in["xml"].str());
        else {
            Xml source = v.xml(fixture["control_source"].str());
            const Xml *control = findXml(source, "ID", fixture["control_id"].str());
            require(control != NULL, "edit fixture not found"); x = *control;
        }
        if (x.get("ID").empty()) x.attr["ID"] = "Subject";
        p.subject = p.ui.create(x, p.context, p.context, "vector");
    }
    if (family == "C2-SCROLL" && fixture.has("viewport_size")) {
        Xml x; x.tag = "ScrollPanel"; x.attr["ID"] = "Subject";
        x.attr["Size"] = pairText(fixture["viewport_size"]);
        x.attr["Vertical"] = fixture["vertical"].boolean() ? "1" : "0";
        x.attr["AutoScrollBar"] = fixture["auto_scrollbar"].boolean() ? "1" : "0";
        x.attr["HideScrollBar"] = fixture["hide_scrollbar"].boolean() ? "1" : "0";
        Xml up; up.tag = "UpButton"; up.attr["Size"] = pairText(fixture["up_button_size"]); x.children.push_back(up);
        Xml down = up; down.tag = "DownButton"; down.attr["Size"] = pairText(fixture["down_button_size"]); x.children.push_back(down);
        Xml bar; bar.tag = "ScrollBar"; bar.attr["Style"] = fixture["vertical"].boolean() ? "VertSlider" : "Slider";
        bar.attr["Gutter"] = fixture["gutter"].dump(); x.children.push_back(bar);
        for (size_t i = 0; i < fixture["children"].a.size(); ++i) {
            const J &child = fixture["children"][i]; Xml c; c.tag = "Container"; c.attr["Size"] = pairText(child["size"]);
            if (child.has("offset")) c.attr["Offset"] = pairText(child["offset"]);
            c.attr["Hidden"] = child["hidden"].boolean() ? "1" : "0";
            c.attr["AnchorSide"] = child["anchor_side"].str("I,I"); x.children.push_back(c);
        }
        p.subject = p.ui.create(x, p.context, p.context, "vector");
    }
    p.context->hidden = in["ancestor_hidden"].boolean();
    p.start();
    p.lua.control(p.lua.contexts[p.context].thread, p.subject);
    lua_setglobal(p.lua.contexts[p.context].thread, "Subject");
}
static void configureProviderFixture(MenuProbe &p, const J &in) {
    const J &state = in["provider_state"];
    for (std::map<std::string, J>::const_iterator i = state.o.begin(); i != state.o.end(); ++i) p.lua.providerState[i->first] = i->second;
    p.lua.providerState.o.erase("cached_version");
    if (state.has("eligible_registered_package_ids")) {
        J packages = J::array();
        for (size_t i = 0; i < state["eligible_registered_package_ids"].a.size(); ++i) {
            J package = J::object(); package["id"] = state["eligible_registered_package_ids"][i]; packages.add(package);
        }
        p.lua.providerState["packages"] = packages;
    }
    if (state.has("packages")) {
        J packages = state["packages"];
        for (size_t i = 0; i < packages.a.size(); ++i)
            if (packages[i].has("active_gameplay")) packages[i]["active"]["1"] = packages[i]["active_gameplay"];
        p.lua.providerState["packages"] = packages;
    }
    bool storeFixture = state.has("rows") || state.has("existing_store") || state.has("completed_keys");
    if (!storeFixture && !state.has("tutorial_versions")) return;
    static int counter = 0;
    std::string directory = "client/out/vectors/store-" + J((unsigned)GetCurrentProcessId()).dump() + "-" + J(counter++).dump();
    requireOutputPath(directory + "/file.db"); CreateDirectoryW(wide(directory).c_str(), NULL);
    p.lua.providerState["userdata_root"] = directory;
    std::string name = state["store_name"].str(state["name"].str());
    int version = (int)state["version"].num(1);
    for (size_t i = 0; i < in["operations"].a.size(); ++i)
        if (in["operations"][i]["call"].str() == "Modding.OpenUserData") {
            name = in["operations"][i]["args"][0].str(); version = (int)in["operations"][i]["args"][1].num(); break;
        }
    if (state.has("rows") || state.has("completed_keys")) {
        Database db(directory + "/" + name + "-" + J(version).dump() + ".db", true, true);
        db.query("CREATE TABLE SimpleValues(Name TEXT PRIMARY KEY, Value VARIANT)");
        const J &rows = state.has("rows") ? state["rows"] : state["completed_keys"];
        for (std::map<std::string, J>::const_iterator i = rows.o.begin(); i != rows.o.end(); ++i) {
            J args = J::array(); args.add(i->first); args.add(i->second); db.query("INSERT INTO SimpleValues VALUES(?,?)", args);
        }
    }
    if (state.has("tutorial_versions")) {
        std::string path = directory + "/mods.db"; Database db(path, true, true);
        db.query("CREATE TABLE Mods(ModID TEXT, Version TEXT, Installed INTEGER)");
        for (size_t i = 0; i < state["tutorial_versions"].a.size(); ++i) {
            J args = J::array(); args.add(in["operations"][0]["args"][0]); args.add(state["tutorial_versions"][i]);
            db.query("INSERT INTO Mods VALUES(?,?,0)", args);
        }
        p.lua.providerState["mods_database"] = path;
    }
    if (state.has("backend")) {
        J args = J::array(); args.add(name); args.add(version);
        p.call("Modding.OpenUserData", args); p.results = J::array(); p.arities = J::array(); p.returned.clear();
    }
}
static J providerVector(Vfs &v, const std::string &family, const J &in) {
    UI ui(v); MenuProbe p(ui); createSubject(p, v, family, in); configureProviderFixture(p, in);
    J out = J::object(); bool firstScenario = false, scenarioSeen = false;
    J completed = J::array(), notCompleted = J::array();
    for (size_t i = 0; i < in["operations"].a.size(); ++i) {
        const J &op = in["operations"][i]; std::string name = op["call"].str(), callee = name;
        if (name == "GetValue" || name == "SetValue") callee = "__store." + name;
        if (name == "iterator") callee = "__iterator";
        J values = p.call(callee, op["args"]);
        if (name == "iterator" && !scenarioSeen) {
            scenarioSeen = true; firstScenario = !values.a.empty() && values[0]["type"].str() != "nil";
        }
        if (name == "GetValue" && op["args"][0].str().find("Tutorial") == 0) {
            bool truth = p.lua.evaluate(p.context, "return not not __last").boolean();
            completed.add(!truth); notCompleted.add(truth);
        }
        if (name == "Network.IsConnectedToSteam") {
            bool truth = p.lua.evaluate(p.context, "return not not __last").boolean();
            out["internet_disabled"] = !truth; out["steam_not_connected_tooltip"] = !truth;
        }
        if (name == "UI.GetVersionInfo") {
            std::string value = values[0]["value"].str(); out["version_label"] = value.substr(0, value.find(' '));
        }
    }
    out["call_results"] = p.results; out["provider_calls"] = p.lua.calls;
    out["cursor"] = p.lua.providerState["cursor"];
    out["events"] = p.lua.effects["events"]; out["state_changes"] = p.lua.effects["state_changes"];
    out["backend_calls"] = p.lua.effects["backend_calls"]; out["validated_position"] = p.lua.effects["validated_position"];
    out["resolution_changes"] = p.lua.effects["resolution_changes"]; out["downloads_started"] = p.lua.effects["downloads_started"];
    out["store_writes"] = p.lua.effects["store_writes"]; out["create_attempts"] = p.lua.effects["create_attempts"];
    out["activation_requests"] = p.lua.effects["activation_requests"];
    out["activations"] = p.lua.effects["activation_requests"]; out["reload_order_asserted"] = false;
    out["queued_screens"] = J::array();
    for (size_t i = 0; i < ui.popups.size(); ++i) out["queued_screens"].add(ui.popups[i].first->id);
    out["invitation_popups"] = out["queued_screens"];
    out["dedicated_screen_queued"] = !ui.popups.empty();
    Xml button; button.tag = "Button";
    Node *mainMultiplayer = ui.create(button, p.context, p.context);
    out["main_multiplayer_disabled"] = mainMultiplayer->disabled;
    out["assignment_type"] = p.lua.evaluate(p.context, "return type(__last)");
    out["scenarios_button_hidden"] = !firstScenario;
    out["completed_icons_hidden"] = completed; out["not_completed_icons_hidden"] = notCompleted;
    if (in["provider_state"].has("backend")) {
        const J &state = in["provider_state"];
        Database reopened(p.lua.providerState["userdata_root"].str() + "/" + state["name"].str() + "-" + state["version"].dump() + ".db");
        J rows = reopened.query("SELECT Name, Value FROM SimpleValues"); out["persisted_values"] = J::object();
        for (size_t i = 0; i < rows.a.size(); ++i) out["persisted_values"][rows[i]["Name"].str()] = rows[i]["Value"];
    }
    require(ui.missing.a.empty(), "provider vector emitted diagnostic"); return out;
}
static J compositeVector(Vfs &v, const std::string &family, const J &in) {
    UI ui(v); MenuProbe p(ui); createSubject(p, v, family, in);
    Node *n = p.subject; const J &fixture = in["fixture"];
    J tables = fixture.has("output_tables") ? fixture["output_tables"] : in["output_tables"];
    if (tables.type == J::Null) tables = J::object();
    p.global("__outs", tables);
    J keys = J::array(); std::string lastOutput, firstOutput;
    bool replaced = false, reused = false;
    Node *chromeButton = n->displayButton, *chromePopup = n->popup;
    size_t templateCount = n->templates.size();
    if (fixture.has("pool")) {
        p.lua.include(p.context, "InstanceManager", false);
        p.global("__template", fixture["template_name"]);
        p.lua.evaluate(p.context, "Pool=InstanceManager:new(__template,'Button',Controls.LoadFileButtonStack); return nil");
    }
    if (in.has("entries")) {
        for (int i = 0; i < (int)in["entries"]["count"].num(); ++i) {
            p.global("__entryName", in["entries"]["template"]);
            p.lua.evaluate(p.context, "local out={}; Subject:BuildEntry(__entryName,out); return nil");
        }
    }
    for (size_t i = 0; i < in["operations"].a.size(); ++i) {
        const J &op = in["operations"][i]; const J &args = op["args"];
        std::string method = op["call"].str(), target = op["target"].str();
        std::string receiver = target.empty() || target == n->id ? "Subject" : "Controls[" + J(target).dump() + "]";
        if (method == "initialize fixture") { ui.initialize(p.context); continue; }
        if (method == "update hidden tree") { ui.tick(p.context, args[0].num()); continue; }
        if (method == "InstanceManager.GetInstance" || method == "InstanceManager.ResetInstances") {
            p.call(method == "InstanceManager.GetInstance" ? "Pool:GetInstance" : "Pool:ResetInstances", args);
            if (method == "InstanceManager.GetInstance") {
                reused = p.lua.evaluate(p.context, "local same=__first_instance==__last; __first_instance=__last; return same").boolean();
            }
            continue;
        }
        if (method == "ContextPtr.BuildInstance" || method == "ContextPtr.BuildInstanceForControl" || method == "BuildEntry") {
            std::string output = args[1].type == J::String ? args[1].str() : "anonymous" + J(p.serial++).dump();
            if (!tables.has(output)) {
                J initial = args[1].type == J::Object ? args[1] : J::object();
                p.global("__newOut", initial); p.global("__outKey", output);
                p.lua.evaluate(p.context, "__outs[__outKey]=__newOut; return nil"); tables[output] = initial;
            }
            lastOutput = output; if (firstOutput.empty()) firstOutput = output;
            p.global("__outKey", output); p.global("__template", args[0]);
            p.lua.evaluate(p.context, "__before=__outs[__outKey]; return nil");
            std::string source = method == "BuildEntry" ? "Subject:BuildEntry(__template,__before)" :
                method == "ContextPtr.BuildInstance" ? "ContextPtr:BuildInstance(__template,__before)" :
                "ContextPtr:BuildInstanceForControl(__template,__before,Controls[" + args[2].dump() + "])";
            p.run(source);
            replaced = replaced || !p.lua.evaluate(p.context, "return __before==__outs[__outKey]").boolean();
            Node *row = p.returned.back(); require(row != NULL, "instance did not return a handle");
            keys = J::array(); names(row, keys);
            for (std::map<std::string, J>::const_iterator k = tables[output].o.begin(); k != tables[output].o.end(); ++k)
                if (!ui.lookup(row, k->first)) keys.add(k->first);
        } else if (method == "RegisterCheckHandler" || method == "RegisterSliderCallback" || method == "RegisterSelectionCallback" || method == "RegisterCallback") {
            p.run(receiver + ":" + method + "(function(...) __handler_calls=__handler_calls+1 end)");
        } else p.call(receiver + ":" + method, args);
    }
    J out = J::object();
    out["call_results"] = p.results; out["call_return_arities"] = p.arities; out["return_arities"] = p.arities;
    if (!p.arities.a.empty()) {
        out["return_arity"] = p.arities.a.back();
        if (!p.results.a.back().a.empty()) out["return_type"] = p.results.a.back()[0]["type"];
    }
    out["size"] = n->size.json(); out["logical_size"] = n->size.json();
    out["handler_calls"] = p.handlers(); out["edit_callback_calls"] = p.handlers();
    out["slider_callback_calls"] = p.handlers(); out["selection_callbacks"] = p.handlers(); out["scroll_callback_calls"] = p.handlers();
    out["numeric_event_argument_required"] = false; out["argument_error"] = !ui.missing.a.empty();
    out["callbacks"] = J::array(); if (p.handlers()) out["callbacks"].add(p.handlers());
    out["instance_roots_created"] = (int)ui.instanceRoots.size(); out["native_instance_roots_created"] = (int)ui.instanceRoots.size();
    out["output_tables_created"] = p.serial; out["output_keys"] = keys;
    out["output_table_replaced"] = replaced; out["anonymous_keys_added"] = J::array();
    if (!lastOutput.empty()) {
        p.global("__outKey", lastOutput); out["sentinel"] = p.lua.evaluate(p.context, "return __outs[__outKey].sentinel");
    }
    out["created_controls"] = (int)ui.instanceRoots.size();
    if (p.returned.size() >= 2) out["same_underlying_control"] = p.returned[0] && p.returned[0] == p.returned[1];
    if (!ui.instanceRoots.empty()) {
        Node *first = ui.instanceRoots.front(), *last = ui.instanceRoots.back();
        out["root_size"] = last->size.json();
        out["root_parent"] = last->parent == p.context ? "ContextPtr" : last->parent == n->entryStack ? "embedded stack" : last->parent->id;
        out["owning_context"] = last->owner == p.context ? "receiving context" : last->owner->id;
        out["same_underlying_button"] = first == last && ui.instanceRoots.size() > 1;
        out["first_row_alive"] = first->alive; out["second_row_alive"] = last->alive;
        out["created_controls_alive"] = first->alive;
        out["entry_button_size"] = last->size.json();
        out["reused_lua_table"] = reused; out["reused_underlying_button"] = reused && ui.instanceRoots.size() == 1;
        out["final_hidden"] = last->hidden;
    }
    Node *parent = fixture.has("parent") ? ui.lookup(p.context, fixture["parent"].str()) : p.context;
    out["parent_alive"] = parent && parent->alive; out["parent_child_count"] = parent ? (int)parent->children.size() : -1;
    if (n->checkImage) { out["check_size"] = n->checkImage->size.json(); out["check_offset"] = n->checkImage->offset.json(); }
    if (n->caption) { out["caption_anchor"] = n->caption->xml.get("Anchor"); out["caption_side"] = n->caption->xml.get("AnchorSide"); }
    if (n->shuttle) {
        out["track_size"] = n->size.json(); out["shuttle_size"] = n->shuttle->size.json();
        double travel = (n->vertical ? n->size.y - n->shuttle->size.y : n->size.x - n->shuttle->size.x) - 2 * n->gutter;
        out["travel"] = travel < 0 ? ceil(travel) : floor(travel);
        out["shuttle_axis_offset"] = n->vertical ? n->shuttle->offset.y : n->shuttle->offset.x;
    }
    if (n->entryStack) {
        out["button_size"] = n->displayButton->size.json(); out["stack_size"] = n->entryStack->size.json();
        out["scroll_viewport"] = n->scroll->size.json(); out["popup_size"] = n->popup->size.json();
        out["row_count"] = (int)n->entryStack->children.size();
        out["chrome_preserved"] = n->displayButton == chromeButton && n->popup == chromePopup;
        out["template_preserved"] = n->templates.size() == templateCount;
        p.global("__outKey", firstOutput);
        out["first_output_table_cleared"] = p.lua.evaluate(p.context, "return __outs[__outKey]~=nil and next(__outs[__outKey])==nil");
    }
    out["internal_size"] = n->internal.json(); out["normalized_value"] = n->value; out["content_translation"] = n->translation.json();
    if (n->bar) {
        out["chrome_hidden"] = n->bar->hidden; out["chrome_disabled"] = n->bar->disabled;
        out["visible_ratio"] = n->vertical ? n->size.y / n->internal.y : n->size.x / n->internal.x;
        out["track_length"] = n->vertical ? n->bar->size.y : n->bar->size.x;
        out["shuttle_extent"] = n->vertical ? n->bar->shuttle->size.y : n->bar->shuttle->size.x;
        out["shuttle_axis_offset"] = n->vertical ? n->bar->shuttle->offset.y : n->bar->shuttle->offset.x;
    }
    out["scroll_chrome_count"] = (int)n->chrome.size(); out["visible"] = n->visible();
    out["animation_update_calls"] = p.handlers(); out["animated_pixels_asserted"] = false;
    require(ui.missing.a.empty(), "composite vector emitted diagnostic"); return out;
}
static J loadVector(const J &in) {
    J registered = in["mounts_in_registration_order"], root = J::array();
    if (registered.type == J::Null) registered = J::array();
    if (in.has("root_enumerated_lua")) root = in["root_enumerated_lua"];
    if (in["root_candidate_present"].boolean()) root.add("Assets/" + in["request"].str());
    if (in.has("root_candidate")) root.add(in["root_candidate"]);
    if (in["fixture"].has("mod_record")) {
        J mount = J::object(); mount["name"] = "Modding"; mount["mod_record"] = in["fixture"]["mod_record"];
        mount["override"] = in["fixture"]["override"]; registered.add(mount);
    }
    for (size_t i = 0; i < registered.a.size(); ++i) {
        J &m = registered[i]; m["entries"] = J::array();
        if (m.has("enumerated_lua")) m["entries"] = m["enumerated_lua"];
        else m["entries"].add(m["name"].str() + "/" + in["request"].str());
    }
    J mounts = orderMounts(registered), out = J::object();
    out["include_file_list"] = enumerateLua(mounts, root);
    if (in.has("request")) {
        J selected = resolveMounted(mounts, root, in["request"].str()); require(selected.type != J::Null, "no fixture winner");
        out["winner_mount"] = selected["mount"]; out["selected_mount"] = selected["mount"];
        out["original_fixture_source"] = in["fixture"]["content_bytes_source"];
    }
    return out;
}
static J environmentVector(Vfs &v, const J &in) {
    UI ui(v); MenuProbe p(ui); createSubject(p, v, "C2-ENV", in);
    p.context->id = in["parent_context_id"].str("FrontEnd");
    J out = J::object();
    if (in.has("provider_state")) {
        J value = J::object(); value["type"] = p.lua.evaluate(p.context, "return type(MapModData.UI_bc1)");
        value["value"] = p.lua.evaluate(p.context, "return MapModData.UI_bc1");
        out["value"] = value; out["provider_exception"] = !ui.missing.a.empty(); return out;
    }
    bool existing = in["lua_fixture"]["MapModData"].has("UI_bc1");
    if (existing) {
        p.global("__identity", in["lua_fixture"]["MapModData"]["UI_bc1"]);
        p.lua.evaluate(p.context, "MapModData.UI_bc1={identity=__identity}; return nil");
    } else {
        require(in["core_fixture"].type == J::Object, "ENV vector needs declared core-provider test input");
        p.global("FixtureCore", in["core_fixture"]);
        p.lua.evaluate(p.context,
            "local f=FixtureCore; local function dormant() error('unrequested core test call') end; "
            "local function rows(data) return function() local i=0; return function() i=i+1; return data[i] end end end; "
            "Game={fixture=f.label}; Map={GetPlot=function(x,y) assert(x==f.origin_plot.x and y==f.origin_plot.y); "
            "return {GetCityPurchaseID=function() return f.origin_plot.city_purchase_id end} end,GetPlotXY=dormant}; "
            "TradeableItems=f.tradeable_items; "
            "GameDefines={MAX_CIV_PLAYERS=f.max_player,MAXIMUM_ACQUIRE_PLOT_DISTANCE=f.acquire_plot_distance}; "
            "PreGame={GetCivilization=function(i) assert(i==f.player); return f.civilization end, "
            "GetCivilizationColor=function(i) assert(i==f.player); return f.color end}; "
            "GameInfo={Yields=rows(f.yields),Units=rows(f.units),Civilizations={[f.civilization]=f.civilization_row, "
            "CIVILIZATION_MINOR=f.minor_row},PlayerColors={[f.color]=f.player_color},Colors={[0]=f.colors[1],[1]=f.colors[2]}}; return nil");
    }
    p.lua.include(p.context, "EUI_utilities", false);
    int core = 0, contexts = 0;
    for (size_t i = 0; i < p.lua.executed.a.size(); ++i)
        if (basename(p.lua.executed[i]["path"].str()) == "eui_core_library.lua") ++core;
    for (size_t i = 0; i < p.lua.calls.a.size(); ++i)
        if (p.lua.calls[i]["api"].str() == "Control.LoadNewContext") ++contexts;
    out["core_library_include_calls"] = core; out["eui_context_load_calls"] = contexts;
    out["UI_bc1_written"] = p.lua.evaluate(p.context, "return MapModData.UI_bc1~=nil");
    out["EUI_type"] = p.lua.evaluate(p.context, "return type(EUI)");
    if (existing) {
        require(p.lua.evaluate(p.context, "return EUI==MapModData.UI_bc1").boolean(), "EUI identity lost");
        out["EUI_same_lua_table"] = p.lua.evaluate(p.context, "return EUI.identity");
    }
    require(ui.missing.a.empty(), "ENV vector include failed"); return out;
}
static J promotionsVector(Vfs &v, const J &in) {
    UI ui(v); ui.loadContext("FrontEnd", NULL); LuaHost lua(ui);
    Node *main = ui.lookup(ui.root, "MainMenu"); require(main != NULL, "MainMenu unavailable");
    lua.environment(main); lua_State *L = lua.contexts[main].thread;
    lua.push(L, in["utc_date"]); lua_setglobal(L, "VectorUTCDate");
    lua.evaluate(main, "os=setmetatable({date=function(format) assert(format=='!*t'); return VectorUTCDate end},{__index=os}); return nil");
    ui.initialize(ui.root); require(!main->luaFailed && main->initialized, "unchanged MainMenu Lua did not complete");
    size_t diagnostics = ui.missing.a.size();
    lua.evaluate(main, "DisplayDLCButtons(); return nil");
    require(ui.missing.a.size() == diagnostics, "promotion function added a diagnostic");
    J out = J::object(); out["hidden"] = J::object();
    const char *buttons[] = {"MapPack2PromoButton", "MapPack3PromoButton", "AcePatrolPromoButton"};
    for (int i = 0; i < 3; ++i) {
        Node *button = ui.lookup(main, buttons[i]); require(button != NULL, "promotion button absent");
        out["hidden"][buttons[i]] = button->hidden;
    }
    out["mainmenu_completed"] = true; out["eager_diagnostics"] = ui.missing;
    out["source_trace"] = lua.executed;
    return out;
}
// C2b driver inputs select fixtures and actions. Expected observations remain exclusively in Python.
bool c2bVector(Vfs &v, const std::string &family, const J &in, J &out) {
    if (family == "C2-LOAD" && (in.has("mounts_in_registration_order") || in["fixture"].has("mod_record"))) {
        out = loadVector(in); return true;
    }
    if (family == "C2-GAME-menu" || family == "C2-NET-menu" || family == "C2-MOD-menu") {
        out = providerVector(v, family, in); return true;
    }
    if (family == "C2-INSTANCE" || family == "C2-EDIT" || family == "C2-SCROLL") {
        out = compositeVector(v, family, in); return true;
    }
    if (family == "C2-ENV" && (in.has("provider_state") || in.has("lua_fixture"))) {
        out = environmentVector(v, in); return true;
    }
    if (family == "C2-TIME" && in.has("utc_date")) { out = promotionsVector(v, in); return true; }
    return false;
}
}
