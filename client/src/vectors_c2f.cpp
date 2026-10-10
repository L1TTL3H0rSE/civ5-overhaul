#include "vector_probe.h"
namespace c3 {
static J rawResults(const J &typed) {
    J out = J::array();
    for (size_t i = 0; i < typed.a.size(); ++i) out.add(typed[i]["value"]);
    return out;
}
static std::string corpusText(Vfs &v, const std::string &file) {
    Bytes bytes = v.read(file); std::string text(bytes.begin(), bytes.end());
    text.erase(std::remove(text.begin(), text.end(), '\r'), text.end()); return text;
}
static J smtpVector(Vfs &v, const J &in) {
    UI ui(v); MenuProbe p(ui);
    p.context = ui.create(parseXml("<Context ID='OptionsProbe'><EditBox ID='TurnNotifySmtpPassEdit'/>"
        "<EditBox ID='TurnNotifySmtpPassRetypeEdit'/><Label ID='StmpPasswordMatchLabel' Font='TwCenMT14' String=''/></Context>"),
        NULL, NULL, "C2f-options");
    p.lua.providerState["smtp_credential_present"] = in["provider_state"]["smtp_cache_present"].boolean();
    p.lua.providerState["committed_options_marker"] = in["provider_state"]["committed_options_marker"];
    p.start(); J out = J::object(), results = J::array();
    if (in.has("execute_corpus_function")) {
        require(in["execute_corpus_function"].str() == "ValidateSmtpPassword", "unsupported corpus function stimulus");
        std::string source = corpusText(v, "game/Assets/DLC/UI_4K/Fonts/OptionsMenu.lua"), chunk;
        const char *variables[] = {"passwordsMatchString", "passwordsMatchTooltipString", "passwordsNotMatchString", "passwordsNotMatchTooltipString"};
        for (int i = 0; i < 4; ++i) {
            size_t begin = source.find(std::string("local ") + variables[i]);
            require(begin != std::string::npos, "corpus password label declaration missing");
            chunk += source.substr(begin, source.find('\n', begin)-begin) + "\n";
        }
        size_t begin = source.find("function ValidateSmtpPassword()"), end = source.find("\nend", begin);
        require(begin != std::string::npos && end != std::string::npos, "corpus validation function missing");
        chunk += source.substr(begin, end + 4 - begin);
        require(p.lua.execute(p.context, chunk, "C2f unchanged ValidateSmtpPassword"), "corpus validation declaration failed");
        p.global("PublicValues", in["editbox_public_values"]);
        p.lua.evaluate(p.context, "Controls.TurnNotifySmtpPassEdit:SetText(PublicValues[1]); Controls.TurnNotifySmtpPassRetypeEdit:SetText(PublicValues[2]); return nil");
        p.run("ValidateSmtpPassword()");
        Node *label = p.context->controls["StmpPasswordMatchLabel"];
        out["palette_rgba_bytes"] = J::array();
        for (int i = 0; i < 2; ++i) {
            Color c = label->palette[i]; out["palette_rgba_bytes"].add(numbers(c.r*255, c.g*255, c.b*255, c.a*255));
        }
    } else for (size_t i = 0; i < in["operations"].a.size(); ++i)
        results.add(rawResults(p.call(in["operations"][i]["call"].str(), in["operations"][i]["args"])));
    out["cache_setter_calls"] = 0;
    for (size_t i = 0; i < p.lua.calls.a.size(); ++i) {
        const J &call = p.lua.calls[i];
        if (call["api"].str() == "OptionsManager.SetTurnNotifySmtpPassword_Cached") {
            out["cache_setter_calls"] = out["cache_setter_calls"].num()+1;
            for (size_t k = 0; k < call["args"].a.size(); ++k)
                require(call["args"][k]["redacted"].boolean() && !call["args"][k].has("value"), "SMTP argument trace exposed");
        }
        if (call["api"].str() == "Control.SetColorByName") {
            out["label_color_name"] = call["args"][1]["value"]; out["set_color_return_arity"] = call["return_arity"];
        }
    }
    out["call_results"] = results;
    out["smtp_cache_present"] = p.lua.providerState["smtp_credential_present"];
    out["committed_options_marker"] = p.lua.providerState["committed_options_marker"];
    out["persistent_writes"] = (int)p.lua.effects["store_writes"].a.size();
    out["credential_store_accesses"] = (int)p.lua.effects["backend_calls"].a.size();
    out["events"] = p.lua.effects["events"];
    require(ui.missing.a.empty(), "SMTP vector diagnostics"); return out;
}
static J mapVector(Vfs &v, const J &in) {
    UI ui(v); MenuProbe p(ui);
    p.context = ui.create(parseXml("<Context ID='MapProbe'/>"), NULL, NULL, "C2f-map"); p.start();
    p.lua.providerState["map_info"] = in["provider_state"];
    J out = J::object(), results = J::array();
    if (in.has("map_file")) {
        const J &file = in["map_file"]; Bytes bytes = v.read(file["file"].str());
        require(hash(bytes) == file["sha256"].str() && bytes.size() == file["bytes"].num(), "map vector DATA identity drift");
        out["decoded_header"] = decodeMapHeader(bytes);
        size_t cuts[] = {0, 1, 10, 41, bytes.size()/2, bytes.size()-1};
        for (int i = 0; i < 6; ++i) {
            bool rejected = false;
            try { decodeMapHeader(Bytes(bytes.begin(), bytes.begin()+cuts[i])); } catch (const std::exception &) { rejected = true; }
            require(rejected, "truncated map accepted");
        }
    }
    for (size_t i = 0; i < in["operations"].a.size(); ++i) {
        const J &op = in["operations"][i]; J args = op["args"];
        if (in.has("map_header")) p.lua.providerState["map_header_fixtures"][args[0].str()] = in["map_header"];
        if (in["read_outcome"].str() == "not_found") args[0] = "game/" + args[0].str();
        results.add(rawResults(p.call(op["call"].str(), args)));
    }
    out["call_results"] = results; out["map_reader_invoked"] = !p.lua.effects["map_reads"].a.empty();
    out["events"] = p.lua.effects["events"]; out["game_started"] = p.lua.pregame["game_started"];
    require(ui.missing.a.empty(), "map vector diagnostics"); return out;
}
static J modVector(Vfs &v, const J &in) {
    UI ui(v); MenuProbe p(ui);
    p.context = ui.create(parseXml("<Context ID='ModProbe'/>"), NULL, NULL, "C2f-mod"); p.start();
    for (std::map<std::string,J>::const_iterator i = in["provider_state"].o.begin(); i != in["provider_state"].o.end(); ++i)
        p.lua.providerState[i->first] = i->second;
    J before = p.lua.enabledModPairs(), out = J::object(), results = J::array();
    for (size_t i = 0; i < in["operations"].a.size(); ++i)
        results.add(rawResults(p.call(in["operations"][i]["call"].str(), in["operations"][i]["args"])));
    out["call_results"] = results; out["enabled_pairs_after"] = p.lua.enabledModPairs();
    require(before.dump() == out["enabled_pairs_after"].dump(), "CanEnableMod changed enabled set");
    out["database_writes"] = (int)p.lua.effects["store_writes"].a.size(); out["events"] = p.lua.effects["events"];
    out["downloads_started"] = (int)p.lua.effects["downloads_started"].a.size();
    require(ui.missing.a.empty(), "mod vector diagnostics"); return out;
}
static J environmentVector(Vfs &v, const J &in) {
    UI ui(v); MenuProbe p(ui); J out = J::object();
    if (in.has("parent_context_id")) {
        std::string parent = in["parent_context_id"].str();
        require(parent == "SinglePlayerScreen" || parent == "ModdingSinglePlayer", "uncontracted load fixture parent");
        Xml root; root.tag = "Context"; root.attr["ID"] = parent; Node *owner = ui.create(root);
        std::string route = parent == "SinglePlayerScreen" ? "FrontEnd/MainMenu/SinglePlayerScreen/LoadGameScreen" :
            "FrontEnd/MainMenu/ModsEULAScreen/ModsBrowser/ModsMenu/ModdingSinglePlayer/LoadGameScreen";
        p.context = ui.loadContext(route, owner); p.context->hidden = true;
        ui.initialize(p.context); require(p.context->initialized && !p.context->luaFailed, "unchanged hidden LoadMenu did not complete");
        out["g_GameType"] = p.lua.evaluate(p.context, "return g_GameType");
        out["g_IsModVersion"] = p.lua.evaluate(p.context, "return g_IsModVersion");
        out["parent_id"] = rawResults(p.run("ContextPtr:LookUpControl('..'):GetID()"))[0];
        out["execution"] = p.lua.executed;
    } else {
        p.context = ui.create(parseXml("<Context ID='EnvironmentProbe'/>"), NULL, NULL, "C2f-env");
        if (in.has("control_fixture")) {
            require(in["control_fixture"]["valid_handle"].boolean(), "valid control fixture required");
            Xml x; x.tag = "Context"; x.attr["ID"] = in["control_fixture"]["registered_id"].str();
            p.subject = ui.create(x, p.context, p.context, "C2f-control");
            if (in["control_fixture"]["relation"].str() == "parent of LoadGameScreen")
                p.context = ui.create(parseXml("<Context ID='LoadGameScreen'/>"), p.subject, p.subject, "C2f-load-parent");
        }
        p.start();
    }
    J results = J::array();
    for (size_t i = 0; i < in["operations"].a.size(); ++i) {
        const J &op = in["operations"][i]; std::string call = op["call"].str();
        if (call == "initialize_context" || call == "execute_corpus_lines") {
            require(in.has("parent_context_id"), "corpus load operation needs actual route"); continue;
        }
        if (call == "read_global") {
            std::string name = op["args"][0].str(); J value = p.lua.evaluate(p.context, "return "+name);
            out[name] = value; out["global_tables"][name] = value;
            out[name+"_lua_type"] = p.lua.evaluate(p.context, "return type("+name+")");
            out["member_lua_type"] = p.lua.evaluate(p.context, "local _,v=next("+name+"); return type(v)");
        } else if (call == "read_global_member") {
            std::string name = op["args"][0].str(), member = op["args"][1].str();
            out[member == "OptionsMenu" ? "OptionsMenu_priority" : member] = p.lua.evaluate(p.context, "return "+name+"."+member);
        } else if (call == "Control.GetID") {
            lua_State *L = p.lua.contexts[p.context].thread; p.lua.control(L, p.subject); lua_setglobal(L, "Subject");
            J value = p.run(in["control_fixture"]["relation"].str() == "parent of LoadGameScreen" ?
                "ContextPtr:LookUpControl('..'):GetID()" : "Subject:GetID()");
            results.add(rawResults(value)); out["return_lua_type"] = value[0]["type"];
        } else throw std::runtime_error("unimplemented environment stimulus: "+call);
    }
    out["call_results"] = results; out["events"] = p.lua.effects["events"];
    out["gamecore_globals_absent"] = J::array();
    const char *absent[] = {"Game", "Map", "Players", "Teams"};
    for (int i = 0; i < 4; ++i) if (p.lua.evaluate(p.context, std::string("return type(")+absent[i]+")").str() == "nil")
        out["gamecore_globals_absent"].add(absent[i]);
    out["cloud_or_save_calls"] = J::array(); out["game_queries"] = J::array(); out["callbacks_executed"] = J::array();
    for (size_t i = 0; i < p.lua.calls.a.size(); ++i) {
        const J &record = p.lua.calls[i]; std::string api = record["api"].str();
        if (api == "Steam.GetCloudSaves" || api.find("UI.Save") == 0 || api == "UI.GetCurrentGameState") out["cloud_or_save_calls"].add(api);
        if (api.find("Game.") == 0 || api.find("Map.") == 0) out["game_queries"].add(api);
        if (api == "Lua.callback") out["callbacks_executed"].add(record);
    }
    require(ui.missing.a.empty(), "environment vector diagnostics"); return out;
}
J c2fVector(Vfs &v, const std::string &family, const J &in) {
    v.profile["provider_state"]["cold_frontend"] = true;
    if (family == "C2-OPTIONS-menu") return smtpVector(v, in);
    if (family == "C2-GAME-menu") return mapVector(v, in);
    if (family == "C2-MOD-menu") return modVector(v, in);
    if (family == "C2-ENV") return environmentVector(v, in);
    throw std::runtime_error("C2f vector stimulus not implemented for " + family);
}
}
