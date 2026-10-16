#include "m2.h"
#include "vector_probe.h"
namespace c3 {
std::string m2Ownership(Node *node);
J c4cVector(Vfs &vfs, const std::string &family, const J &input);
J c4eVector(Vfs &vfs, const std::string &family, const J &input);
J c4gVector(Vfs &vfs, const std::string &family, const std::string &id, const J &input);
J c4jVector(Vfs &vfs, const std::string &family, const J &input);
J c4lVector(Vfs &vfs, const std::string &family, const J &input);
J c6hVector(Vfs &vfs, const std::string &family, const J &input);
J c4qVector(Vfs &vfs, const std::string &family, const J &input);
J c4sVector(Vfs &vfs, const std::string &family, const J &input);
J notificationArgs(const J &row);
static J raw(const J &typed) {
    J out = J::array(); for (size_t i = 0; i < typed.a.size(); ++i) out.add(typed[i]["value"]); return out;
}
static J c4Vector(Vfs &v, const std::string &family, const J &in) {
    if (family == "C4-STEXTUREBAR" || family == "C4-SBAR" || family == "C4-SPROGRESS") return c4sVector(v, family, in);
    if (family.substr(0, 4) == "C4-Q") return c4qVector(v, family, in);
    if (family == "C6-WORLD" || family == "C6-CAMERA3D" || family == "C6-PICK3D") return c6hVector(v, family, in);
    if (family == "C4-RICHTEXT" || family == "C4-WORLDHUD" || family == "C4-GAMEEVENTS" || family == "C4-SPSESSION" ||
        family == "C4-RECEIVERS" || family == "C4-LIFECYCLE" || family == "C4-UNITICONS" || family == "C4-ARTLABELS") return c4lVector(v, family, in);
    if (family == "C4-ARTREG" || family == "C4-VFS") return c4jVector(v, family, in);
    if (family == "C4-STATE" && in["native_state"]["selected_unit"].type == J::Object &&
        !in["native_state"]["selected_unit"]["delayed_death"].boolean())
        throw std::runtime_error("NOT RUN: CL-C4G-UI-SELECTION: this stimulus requires a real live core Unit with its supplied ID; JSON cannot manufacture that wrapper");
    if (family == "C4-MINIMAP" && in["native_minimap_metadata_available"].boolean())
        throw std::runtime_error("NOT RUN: CL4-MINIMAP: the standalone probe has no renderer metadata; the loaded CL6 request/zero-return observation is a separate check");
    if (family == "C4-EXPORTS" || family == "C4-OPTIONS" || family == "C4-SESSION" || family == "C4-CONTROL" ||
        family == "C4-ANIMATION" || family == "C4-DATA" || family == "C4-PROFILE" || family == "C4-CALLBACKS") return c4eVector(v, family, in);
    if (family == "C4-AUTOSIZE" || family == "C4-PROVIDERS" || family == "C4-SOURCES" ||
        family == "C4-WIDGETS" || family == "C4-GLYPHS" || family == "C4-ENV") return c4cVector(v, family, in);
    if (in.has("prepared_database")) v.profile["database"] = in["prepared_database"];
    UI ui(v, 3834, 2120, 2, false); MenuProbe p(ui);
    p.context = ui.create(parseXml("<Context ID='C4Probe'/>"), NULL, NULL, "C4-vector-fixture");
    J out = J::object();
    if (family == "C4-PROGRESS") {
        Xml x; x.tag = in["control_type"].str(); x.attr["ID"] = "Probe";
        Node *n = ui.create(x, p.context, p.context);
        if (in.has("initial_direction")) n->progressDirection = in["initial_direction"].str();
        if (in.has("direction")) n->progressDirection = progressDirection(in["direction"].str(), n->progressDirection);
        if (in.has("xml")) n->progressDirection = progressDirection(parseXml(in["xml"].str()).get("Direction"), n->progressDirection);
        if (in.has("size")) n->size = Vec(in["size"][0].num(), in["size"][1].num());
        if (in.has("initial_percent")) ui.setPercent(n, in["initial_percent"].num());
        if (in.has("initial_percents")) {
            ui.setPercent(n, in["initial_percents"][0].num()); ui.setPercent(n, in["initial_percents"][1].num(), true);
        }
        p.start();
        size_t before = ui.missing.a.size();
        if (in.has("percent")) { J args = J::array(); args.add(in["percent"]); p.call("Controls.Probe:SetPercent", args); }
        for (size_t i = 0; i < in["operations"].a.size(); ++i)
            p.call("Controls.Probe:" + in["operations"][i]["call"].str(), in["operations"][i]["args"]);
        if (in.has("size") && n->percentAssigned) out = progressExtents(n->type, n->progressDirection, n->size, n->percent);
        out["stored_or_effective_percent"] = n->percent;
        out["percents"] = numbers(n->percent, n->nextPercent);
        out["direction"] = n->progressDirection;
        out["result_count"] = p.arities.a.empty() ? 0 : (int)p.arities.a.back().num();
        out["diagnostic_count"] = (int)(ui.missing.a.size()-before);
        out["setter_calls"] = (int)in["operations"].a.size() - (int)(ui.missing.a.size()-before);
        return out;
    }
    if (family == "C4-TEXTBUTTON") {
        Xml x; x.tag = "TextButton";
        for (auto i = in["xml_attributes"].o.begin(); i != in["xml_attributes"].o.end(); ++i) x.attr[i->first] = i->second.str();
        if (in.has("inherited_font")) {
            std::string selected = x.get("Font", in["inherited_font"].str());
            bool resolved = !in["font_resolution_fixture"].has(selected) || in["font_resolution_fixture"][selected].type != J::Null;
            out["resolved_font"] = textButtonFont(x, in["inherited_font"].str(), resolved); return out;
        }
        std::map<std::string, double> colors;
        colors[in["inherited_color_set"].str()] = .125;
        for (auto i = x.attr.begin(); i != x.attr.end(); ++i) if (!colors.count(i->second)) colors[i->second] = .125 * (colors.size()+1);
        for (auto i = colors.begin(); i != colors.end(); ++i) ui.palettes[i->first] = std::vector<Color>(4, Color(i->second, 0, 0));
        for (int c = 0; c < 4; ++c) p.context->palette[c] = ui.palettes[in["inherited_color_set"].str()][c];
        Node *n = ui.create(x, p.context, p.context);
        const char *states[] = {"normal", "hover", "down", "disabled"};
        for (int s = 0; s < 4; ++s) for (auto i = colors.begin(); i != colors.end(); ++i)
            if (n->buttonPalettes[s][0].r == i->second) out["states"][states[s]] = i->first;
        return out;
    }
    p.lua.providerState["loaded_state"] = in["native_state"].type == J::Object ? in["native_state"] : J::object();
    J &state = p.lua.providerState["loaded_state"];
    const char *fields[] = {"selected_city", "game_view_present", "render_mode", "scratch_deal"};
    for (int i = 0; i < 4; ++i) if (in.has(fields[i])) state[fields[i]] = in[fields[i]];
    if (in.has("current_application_state")) state["application_state"] = in["current_application_state"];
    if (in.has("native_loaded_game")) state["loaded_game"] = in["native_loaded_game"];
    if (in.has("prepared_mods")) p.lua.providerState["mods_database"] = in["prepared_mods"].str();
    p.start();
    if (family == "C4-LOAD" && in.has("selected_set")) {
        J profile = jsonFile(in["runtime_profile_file"].str());
        require(profile["selected_ui_set"].str() == in["selected_set"].str(), "selected-set stimulus/profile mismatch");
        Vfs loaded(v.install, v.mods, "client/spec", profile);
        out["xml"] = loaded.resolve("InGame.xml"); out["lua"] = loaded.resolve("InGame.lua"); return out;
    }
    if (family == "C4-MINIMAP" && in.has("controls")) {
        p.context->source = "MiniMapPanel.xml";
        for (size_t i = 0; i < in["controls"].a.size(); ++i) {
            Xml x; x.tag = "Image"; x.attr["ID"] = in["controls"][i].str();
            Node *n = ui.create(x, p.context, p.context); out["scope"][n->id] = m2Ownership(n);
        }
        return out;
    }
    if (family == "C4-EVENT" && in.has("stage")) {
        if (in.has("loaded_observation")) {
            const J &artifact = in["loaded_observation"]; std::string path = artifact["path"].str(); requireOutputPath(path);
            Bytes bytes = readFile(path); require(hash(bytes) == artifact["sha256"].str(), "loaded lifecycle observation identity changed");
            J observation = parseJson(std::string(bytes.begin(), bytes.end()));
            require(observation["schema"].str() == "C4-init-boundary-1" && observation["core_attached"].boolean() &&
                    observation["stage"].str() == in["stage"].str(), "loaded lifecycle observation scope mismatch");
            Vfs loaded(v.install, v.mods, "client/spec", jsonFile(in["runtime_profile_file"].str()));
            const char *panels[] = {"TopPanel", "NotificationPanel", "UnitPanel"};
            for (int i = 0; i < 3; ++i) {
                const J &row = observation["panels"][panels[i]]; std::string source = loaded.resolve(std::string(panels[i]) + ".lua");
                require(row["source"].str() == source && row["source_sha256"].str() == hash(loaded.read(source)), "loaded panel source identity mismatch");
                require(!row["chunks"].a.empty(), "NOT RUN: paired panel chunk absent from loaded observation");
                for (size_t c = 0; c < row["chunks"].a.size(); ++c) require(row["chunks"][c]["completed"].boolean(), "NOT RUN: paired panel chunk did not complete in loaded observation");
                out["init_body_executions"][panels[i]] = row["callback_executions"];
            }
            out["basis"] = "actual same-build loaded lifecycle observation, evaluated without another core execution"; return out;
        }
        throw std::runtime_error("NOT RUN: C4-EVENT init boundary requires a same-build loaded M2 checkpoint; use --loaded-checkpoint");
    }
    if (family == "C4-EVENT" && in.has("native_event_fields_in_delivery_order")) {
        // These stimuli start after native producer population; no notification state is synthesized.
        p.lua.evaluate(p.context, "Events.NotificationAdded.Add(function(...) "
            "__received={...}; __types={}; __arity=select('#',...); "
            "for i=1,__arity do __types[i]=type(select(i,...)) end end); return nil");
        const char *keys[] = {"id", "type", "text", "summary", "data", "extra", "player"};
        J record = J::object(); record["name"] = "ui.AddNotification"; record["payload"] = J::array();
        for (int i = 6; i >= 0; --i) {
            J field = J::object(); field["name"] = keys[i]; field["value"] = in["native_event_fields_in_delivery_order"][i];
            record["payload"].add(field);
        }
        p.lua.dispatchEvent("Events.NotificationAdded", notificationArgs(record));
        out["delivered_argument_count"] = p.lua.evaluate(p.context, "return __arity");
        out["lua_types"] = p.lua.evaluate(p.context, "return __types");
        out["values"] = p.lua.evaluate(p.context, "return __received");
        return out;
    }
    if (family == "C4-STATE" || (family == "C4-MINIMAP" && !in["operations"].a.empty())) {
        J results = J::array(); size_t before = ui.missing.a.size();
        for (size_t i = 0; i < in["operations"].a.size(); ++i) {
            const J &op = in["operations"][i]; results.add(raw(p.call(op["call"].str(), op["args"])));
        }
        out["results_by_call"] = results; out["result_counts"] = p.arities;
        if (results.a.size() == 1) {
            out["results"] = results[0]; out["result_count"] = p.arities[0];
            if (results[0].a.size() && results[0][0].type == J::Array) { out["array"] = results[0][0]; out["array_base"] = 1; }
        }
        out["diagnostic_count"] = (int)(ui.missing.a.size()-before); return out;
    }
    if (family == "C4-LOAD" && in.has("prepared_mods")) {
        if (in.has("profile")) {
            const char *types[] = {"InGameUIAddin", "MiniMapOverlayAddin"};
            for (int i = 0; i < 2; ++i) {
                J args = J::array(); args.add(types[i]); p.call("Modding.GetActivatedModEntryPoints", args);
                out[types[i]] = p.lua.evaluate(p.context, "local n=0 for r in __iterator do n=n+1 end return n");
            }
            return out;
        }
        std::string method = in["operations"].a.empty() ? "Modding.GetActivatedModEntryPoints" : in["operations"][0]["call"].str();
        J args = in["operations"].a.empty() ? parseJson("[\"InGameUIAddin\"]") : in["operations"][0]["args"];
        J result = p.call(method, args);
        if (method == "Modding.GetActivatedModEntryPoints") {
            J rows = p.lua.evaluate(p.context, "local t={} for r in __iterator do t[#t+1]=r end return t");
            out["row_count"] = (int)rows.a.size(); out["projected_ids"] = J::array();
            for (size_t i = 0; i < rows.a.size(); ++i) out["projected_ids"].add(rows[i]["ModID"]);
            if (in.has("enabled_rows")) out["historical_profile_proven_by_snapshot"] = false;
        } else {
            out["result_count"] = p.arities[0]; if (!result.a.empty()) out["result_fields"] = result[0]["value"];
        }
        return out;
    }
    if (family == "C4-EVENT" && !in["operations"].a.empty()) {
        const J &operations = in["operations"];
        std::string event = operations[0]["target"].str();
        if (operations[0]["call"].str() == "subscribe") {
            p.lua.evaluate(p.context, "__count=0; __arity=-1; " + event + ".Add(function(...) __count=__count+1; __arity=select('#',...) end); return nil");
            p.call(event + "." + operations[1]["call"].str(), operations[1]["args"]);
            double count = p.lua.evaluate(p.context, "return __count").num();
            out["listener_invocations"] = count; out["listener_invocations_before_drain"] = count;
            out["delivered_argument_count"] = p.lua.evaluate(p.context, "return __arity"); return out;
        }
        bool failed = false; std::string error;
        try { p.call(event + "." + operations[0]["call"].str(), operations[0]["args"]); }
        catch (const std::exception &e) { failed = true; error = e.what(); }
        out["lua_error"] = failed;
        if (error.find("UI.AddNotification") != std::string::npos) out["diagnostic_directs_to"] = "UI.AddNotification";
        out["native_emission_calls"] = (int)p.lua.effects["events"].a.size(); return out;
    }
    throw std::runtime_error("NOT RUN: required core/source/native producer path not yet available to this probe");
}
J runC4Vectors(Vfs &vfs, const J &doc) {
    J profile = vfs.profile, output = J::object(); output["results"] = J::array();
    for (size_t i = 0; i < doc["vectors"].a.size(); ++i) {
        const J &vector = doc["vectors"][i]; J row = J::object(); row["id"] = vector["id"];
        try {
            vfs.profile = profile; std::string family = doc["family"].str();
            bool c4g = family == "C4-SURFACE" || family == "C4-SIGNALS" || family == "C4-HANDLES" || family == "C4-MOTION" ||
                family == "C4-NATIVEUI" || family == "C4-UNICODE" || family == "C4-SETTINGS" || family == "C4-PROTOCOLS" || family == "C4-RENDERAPI";
            row["actual"] = c4g ? c4gVector(vfs, family, vector["id"].str(), vector["input"]) : c4Vector(vfs, family, vector["input"]);
        }
        catch (const std::exception &e) {
            std::string error = e.what(); row[error.substr(0, 8) == "NOT RUN:" ? "not_run" : "error"] = error;
        }
        output["results"].add(row);
    }
    vfs.profile = profile; return output;
}
}
