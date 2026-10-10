#include "vector_probe.h"
namespace c3 {
static void overlay(J &to, const J &from) {
    for (std::map<std::string, J>::const_iterator i = from.o.begin(); i != from.o.end(); ++i) {
        if (i->second.type == J::Object) overlay(to[i->first], i->second);
        else to[i->first] = i->second;
    }
}
static J raw(const J &typed, const std::string &function = "<iterator>") {
    J out = J::array();
    for (size_t i = 0; i < typed.a.size(); ++i) {
        const J &v = typed[i];
        if (v["type"].str() == "function") out.add(function);
        else if (v["type"].str() == "userdata" && v["value"].has("gameinfo_table"))
            out.add("<" + lower(v["value"]["gameinfo_table"].str()) + "-proxy>");
        else out.add(v["value"]);
    }
    return out;
}
static const Xml *findControl(const Xml &xml, const std::string &id) {
    if (xml.get("ID") == id) return &xml;
    for (size_t i = 0; i < xml.children.size(); ++i) {
        const Xml *found = findControl(xml.children[i], id); if (found) return found;
    }
    return NULL;
}
static int apiCount(const LuaHost &lua, const std::string &name) {
    int count = 0; for (size_t i = 0; i < lua.calls.a.size(); ++i) if (lua.calls[i]["api"].str() == name) ++count;
    return count;
}
static void configure(MenuProbe &p, const J &in, const std::string &family) {
    const J &s = in["provider_state"];
    if (family == "C2-PREGAME-menu") overlay(p.lua.pregame, s);
    if (family == "C2-GAMECORE-exposure" && s.has("slot_overrides")) overlay(p.lua.pregame["slots"], s["slot_overrides"]);
    if (in.has("settings")) p.ui.vfs.profile["settings"] = in["settings"];
    if (in.has("file_availability")) p.ui.vfs.profile["file_availability"] = in["file_availability"];
    if (in.has("profile_constants")) overlay(p.ui.vfs.profile["pregame_bounds"], in["profile_constants"]);
    if (in.has("version")) p.lua.providerState["cached_version"] = in["version"];
    for (std::map<std::string, J>::const_iterator i = in["committed_options"].o.begin(); i != in["committed_options"].o.end(); ++i)
        p.lua.providerState["committed_options"]["Get" + i->first] = i->second;
    const char *from[] = {"current", "committed", "cached"}, *to[] = {"committed_options", "committed_options", "cached_options"};
    for (int k = 0; k < 3; ++k) for (std::map<std::string, J>::const_iterator i = s[from[k]].o.begin(); i != s[from[k]].o.end(); ++i)
        p.lua.providerState[to[k]]["Get" + i->first] = i->second;
    for (std::map<std::string, J>::const_iterator i = s["cached_getter_values"].o.begin(); i != s["cached_getter_values"].o.end(); ++i)
        p.lua.providerState["cached_options"][i->first.substr(0, i->first.size() - 7)] = i->second;
    const char *source[] = {"desktop_size", "display_modes", "supported_aa_samples", "gpu_texture_decode_supported", "smtp_credential_present"};
    const char *dest[] = {"desktop", "mode_list", "aa_samples", "gpu_decode", "smtp_credential_present"};
    for (int i = 0; i < 5; ++i) if (s.has(source[i])) p.lua.providerState[dest[i]] = s[source[i]];
}
static J colorBytes(Color c) { return numbers(c.r * 255, c.g * 255, c.b * 255, c.a * 255); }
static J textObservations(Node *n) {
    J out = J::object(); const TextRun &run = n->caption ? n->caption->run : n->run;
    out["text"] = n->text; out["stored_text"] = n->text; out["visible_text"] = run.visible; out["size"] = n->size.json();
    out["run_primary_rgba"] = J::array();
    for (size_t i = 0; i < run.glyphs.size(); ++i) out["run_primary_rgba"].add(colorBytes(run.glyphs[i].primary));
    if (!run.glyphs.empty()) out["primary_rgba"] = colorBytes(run.glyphs[0].primary);
    out["markup_glyph_count"] = (int)std::count(run.visible.begin(), run.visible.end(), '[');
    out["visible_lines"] = J::array(); std::istringstream lines(run.visible); std::string line;
    while (std::getline(lines, line)) out["visible_lines"].add(line);
    if (n->caption) {
        out["mask_glyph"] = "*"; out["mask_glyph_count"] = (int)run.glyphs.size();
        out["text_advance"] = run.size.x; out["text_baseline"] = run.baseline; out["edit_size"] = n->size.json();
    }
    return out;
}
static J upvalueSlot(MenuProbe &p, const char *name, int slot) {
    lua_State *L = p.lua.contexts[p.context].thread;
    int base = lua_gettop(L); lua_getglobal(L, "EUI"); lua_getfield(L, -1, "ResetCache");
    for (int i = 1;; ++i) {
        const char *key = lua_getupvalue(L, base + 2, i); if (!key) break;
        if (std::string(key) == name) {
            lua_rawgeti(L, -1, slot); J value = p.lua.get(L, -1); lua_settop(L, base); return value;
        }
        lua_pop(L, 1);
    }
    lua_settop(L, base); throw std::runtime_error(std::string("EUI observation upvalue absent: ") + name);
}
static J exposure(MenuProbe &p, const J &in) {
    bool reset = in["operations"][0]["call"].str() == "EUI.ResetCache";
    p.lua.include(p.context, "EUI_core_library", false);
    if (reset) { p.lua.calls = J::array(); p.run("EUI.ResetCache()"); }
    J out = J::object(); out["member_lookup_counts"] = J::object();
    const char *absent[] = {"Map.GetPlot", "Map.GetPlotXY", "UI.GetScratchDeal"};
    for (int i = 0; i < 3; ++i) out["member_lookup_counts"][absent[i]] = apiCount(p.lua, absent[i]);
    out["pregame_get_civilization_slots"] = J::array(); out["pregame_get_color_slots"] = J::array();
    out["reset_cache_row_sources"] = J::array();
    for (size_t i = 0; i < p.lua.calls.a.size(); ++i) {
        const J &call = p.lua.calls[i];
        if (call["api"].str() == "PreGame.GetCivilization") out["pregame_get_civilization_slots"].add(call["args"][0]["value"]);
        if (call["api"].str() == "PreGame.GetCivilizationColor") out["pregame_get_color_slots"].add(call["args"][0]["value"]);
        if (call["api"].str() == "DB.Query") {
            std::string sql = lower(call["args"][0]["value"].str());
            if (sql.find("from yields") != std::string::npos) out["reset_cache_row_sources"].add("DB.Query:Yields");
            if (sql.find("from units") != std::string::npos) out["reset_cache_row_sources"].add("DB.Query:Units");
        }
    }
    J civ = upvalueSlot(p, "PlayerCivs", 0); out["slot_0"] = J::object(); out["slot_0"]["PlayerCivs"] = civ;
    out["slot_0"]["civilization_type"] = civ["Type"]; out["slot_0"]["IsCustomColor"] = upvalueSlot(p, "IsCustomColor", 0);
    out["slot_0"]["PrimaryColors_components"] = p.lua.evaluate(p.context,
        "local c=EUI.PrimaryColors[0]; if type(c)=='table' then return {c.x,c.y,c.z,c.w} end; return nil");
    out["slot_0"]["BackgroundColors_components"] = p.lua.evaluate(p.context,
        "local c=EUI.BackgroundColors[0]; if type(c)=='table' then return {c.x,c.y,c.z,c.w} end; return nil");
    out["actual_color_representation"] = p.lua.evaluate(p.context, "return type(EUI.PrimaryColors[0])");
    out["diagnostics"] = p.ui.missing;
    out["YieldIcons_subset"] = p.lua.evaluate(p.context,
        "local y=EUI.YieldIcons; return {['0']=y[0],['2']=y[2],YIELD_FOOD=y.YIELD_FOOD,YIELD_GOLD=y.YIELD_GOLD}");
    out["lookup_key_types"] = p.lua.evaluate(p.context,
        "local out={}; for k in pairs(EUI.YieldIcons) do if k==0 or k==2 then out[tostring(k)]=type(k) end end; return out");
    out["rows_source"] = out["reset_cache_row_sources"].a.size() == 2 ? J("DB.Query") : J();
    // Exercise the separate Lua-owned cache builder after ResetCache's data fallback.
    require(p.lua.evaluate(p.context, "return EUI.GameInfoCache.Civilizations[14].Type==GameInfo.Civilizations[14].Type").boolean(),
            "EUI Lua cache builder did not complete");
    return out;
}
J c2cVector(Vfs &v, const std::string &family, const J &in) {
    if (in.has("prepared_database")) v.profile["database"] = in["prepared_database"];
    if (in.has("prepared_history")) v.profile["history"] = in["prepared_history"];
    v.profile["provider_state"]["cold_frontend"] = true;
    UI ui(v); MenuProbe p(ui);
    bool civNames = in["operations"][0]["call"].str() == "LoadDefaults";
    bool show = in["operations"][0]["call"].str() == "show_handler";
    if (civNames) p.context = ui.loadContext("FrontEnd/MainMenu/SinglePlayerScreen/GameSetupScreen/SetCivNames", NULL);
    else if (show) p.context = ui.loadContext("FrontEnd/MainMenu", NULL);
    else { Xml root; root.tag = "Context"; root.attr["ID"] = in["context"].str("FrontEnd"); p.context = ui.create(root, NULL, NULL, "C3c-vector"); }
    p.subject = p.context;
    if (in.has("xml")) p.subject = ui.create(parseXml(in["xml"].str()), p.context, p.context, "C3c-vector");
    if (in.has("controls")) {
        Xml source = v.xml("game/Assets/DLC/UI_4K/Fonts/OptionsMenu.xml");
        std::set<std::string> created;
        for (size_t i = 0; i < in["operations"].a.size(); ++i) {
            std::string id = in["operations"][i]["target"].str();
            if (created.insert(id).second) {
                const Xml *control = findControl(source, id); require(control != NULL, "Options fixture control missing");
                ui.create(*control, p.context, p.context, "C3c-vector");
            }
        }
    }
    if (in.has("original_primary_rgba")) {
        const J &c = in["original_primary_rgba"]; p.subject->palette[0] = Color(c[0].num()/255,c[1].num()/255,c[2].num()/255,c[3].num()/255);
    }
    configure(p, in, family); p.start();
    p.lua.control(p.lua.contexts[p.context].thread, p.subject); lua_setglobal(p.lua.contexts[p.context].thread, "Subject");
    p.lua.evaluate(p.context, "ProbeTrace={}; ProbeCallbacks={}; return nil");
    J before = p.lua.pregame, out = J::object(), results = J::array(), rowValues = J::array();
    out["lua_error"] = false;
    if (family == "C2-GAMECORE-exposure" && (in["operations"][0]["call"].str() == "EUI.ResetCache" ||
        in["operations"][0]["call"].str() == "execute_unchanged_include")) return exposure(p, in);
    if (civNames) {
        // The operation is LoadDefaults at paired-Lua top level, not showing this hidden screen.
        p.lua.initialize(p.context); require(!p.context->luaFailed && ui.missing.a.empty(), "SetCivNames unchanged LoadDefaults failed");
        out["state_subset"] = p.lua.pregame; out["edit_callbacks"] = apiCount(p.lua, "input.EditBox"); return out;
    }
    if (show) {
        p.lua.initialize(p.context); require(!p.context->luaFailed, "unchanged MainMenu top level failed");
        size_t start = p.lua.calls.a.size(); p.lua.invoke(p.context, p.context->handlers["show"], in["operations"][0]["args"]);
        require(p.lua.calls[start]["completed"].boolean(), "unchanged MainMenu shown handler failed");
        std::map<unsigned, std::string> order;
        for (size_t i = start; i < p.lua.calls.a.size(); ++i) {
            const J &call = p.lua.calls[i]; std::string api = call["api"].str();
            if (api == "Modding.ActivateDLC") order[(unsigned)call["exit_sequence"].num()] = "ActivateDLC.return";
            if (api == "PreGame.LoadPreGameSettings") order[(unsigned)call["exit_sequence"].num()] = "LoadPreGameSettings.return";
            if (api == "UIManager.SetUICursor" && call["args"].a.back()["value"].num() == 0) order[(unsigned)call["exit_sequence"].num()] = "cursor.restore";
        }
        for (size_t i = 0; i < p.lua.effects["events"].a.size(); ++i) {
            const J &event = p.lua.effects["events"][i];
            if (event["stage"].str() == "post" && event["args"].dump() == "[6,\"MainMenu\"]")
                order[(unsigned)event["sequence"].num()] = "SystemUpdateUI.post(6,MainMenu)";
        }
        order[(unsigned)p.lua.calls[start]["exit_sequence"].num()] = "shown.return";
        out["ordered_subsequence"] = J::array();
        for (std::map<unsigned,std::string>::const_iterator i = order.begin(); i != order.end(); ++i) out["ordered_subsequence"].add(i->second);
        out["restore_handler_before_post_returns"] = false;
        for (size_t i = start; i < p.lua.calls.a.size(); ++i)
            if (p.lua.calls[i]["event"].str() == "Events.SystemUpdateUI") out["restore_handler_before_post_returns"] = true;
        return out;
    }
    for (size_t i = 0; i < in["operations"].a.size(); ++i) {
        const J &op = in["operations"][i], &args = op["args"]; std::string method = op["call"].str(), function = "<iterator>";
        p.global("ProbeArgs", args); J observed;
        try {
            if (method == "read_global" || method == "type" || method == "length") {
                std::string expression = args[0].str();
                observed = p.run(method == "type" ? "type(" + expression + ")" : method == "length" ? "#" + expression : expression);
            } else if (method == "index") observed = p.run(args[0].str() + "[ProbeArgs[2]]");
            else if (method.find("GameInfo.") == 0 && method.size() > 6 && method.substr(method.size()-6) == ".index")
                observed = p.run(method.substr(0, method.size()-6) + "[ProbeArgs[1]]");
            else if (method == "bind_query") observed = p.call("ProbeBinder", args);
            else if (method == "iterator_next") observed = p.run("__iterator()");
            else if (method == "consume_iterator") {
                out["column_names_in_order"] = J::array(); out["required_columns"] = J::array();
                for (;;) {
                    J next = raw(p.run("__iterator()")); if (next[0].type == J::Null) break;
                    std::string column = next[0]["name"].str(); out["column_names_in_order"].add(column);
                    if (column == "ID" || column == "Type" || column == "Description" || column == "IconString") out["required_columns"].add(column);
                }
                continue;
            } else if (method == "assign_row_field") {
                p.lua.evaluate(p.context, "ProbeRow[ProbeArgs[1]]=ProbeArgs[2]; return nil");
                out["modified_row_type"] = p.lua.evaluate(p.context, "return ProbeRow.Type"); observed = J::array();
            } else if (method == "resolve_inline_icon") {
                std::string token = args[0].str(); out["glyph_runs"] = J::array(); out["glyph_runs"].add(ui.inlineIcon(token.substr(1,token.size()-2)));
                out["literal_token_glyphs"] = 0; out["pixel_or_baseline_assertion"] = false; continue;
            } else if (method == "mark") {
                p.lua.evaluate(p.context, "table.insert(ProbeTrace,ProbeArgs[1]); return nil"); observed = J::array();
            } else if (method.find("LuaEvents.") == 0 && method.substr(method.size()-4) == ".Add") {
                std::string callback = args[0].str();
                require(callback.find_first_not_of("ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz_") == std::string::npos, "callback identifier required");
                p.lua.evaluate(p.context, "if not " + callback + " then " + callback + "=function(...) local row={callback=" + J(callback).dump() +
                    ",args={...}}; table.insert(ProbeTrace,row); table.insert(ProbeCallbacks,row); end end; return nil");
                observed = p.run(method + "(" + callback + ")"); function = "<" + callback + ">";
            } else if (method.find('.') != std::string::npos) {
                observed = p.call(method, args); if (method == "DB.CreateQuery") function = "<binder>";
            } else {
                std::string target = op["target"].str(), receiver = target.empty() || target == p.subject->id ? "Subject" : "Controls[" + J(target).dump() + "]";
                if (method.find("Register") == 0) observed = p.run(receiver + ":" + method + "(function(...) __handler_calls=__handler_calls+1 end)");
                else observed = p.call(receiver + ":" + method, args);
            }
            J values = raw(observed, function); results.add(values);
            if (method == "DB.CreateQuery") p.lua.evaluate(p.context, "ProbeBinder=__last; return nil");
            if (method == "read_global" || method == "index" || method == "iterator_next") {
                if (p.lua.evaluate(p.context, "return ProbePrevious~=nil and ProbePrevious==__last").boolean()) out["observed_identity"] = true;
                p.lua.evaluate(p.context, "ProbePrevious=__last; return nil");
            }
            if (!values.a.empty() && values[0].type == J::Object && observed[0]["type"].str() == "table") {
                rowValues.add(values[0]); out["row_subset"] = values[0]; out["queried_database_type"] = values[0]["Type"];
                out["row_lua_types"] = J::object(); out["pairs_keys"] = J::array();
                for (std::map<std::string,J>::const_iterator k=values[0].o.begin(); k!=values[0].o.end(); ++k) {
                    out["pairs_keys"].add(k->first);
                    out["row_lua_types"][k->first] = k->second.type == J::Bool ? "boolean" : k->second.type == J::Number ? "number" : "string";
                }
                p.lua.evaluate(p.context, "ProbeRow=__last; return nil");
                if (values[0].has("Red")) out["component_lua_type"] = p.lua.evaluate(p.context, "return type(ProbeRow.Red)");
            }
            if (method == "iterator_next" && !values.a.empty() && values[0].type == J::Null) out["exhausted_returns"] = values;
            if (method.find("LuaEvents.") == 0 && method.substr(method.size()-6) == ".Count") out["count_returns"] = values;
            if (method.find("LuaEvents.") == 0 && (method.find(".Call") != std::string::npos || method.find('.',10) == std::string::npos)) out["event_returns"] = values;
        } catch (const std::exception &error) {
            if (method != "assign_row_field") throw;
            out["lua_error"] = true; out["error_diagnostic"] = error.what();
        }
    }
    out["call_results"] = results; out["rows_subset"] = rowValues;
    out["last_two_results_identical"] = out["observed_identity"].boolean();
    out["results_identical"] = out["observed_identity"].boolean(); out["row_and_index_identical"] = out["observed_identity"].boolean();
    if (family == "C2-DB" && !rowValues.a.empty()) {
        out["Description"] = p.lua.evaluate(p.context,
            "local m=getmetatable(ProbeRow); if m and m.__columns.Description then return ProbeRow.Description end; return nil");
    }
    int retained = 0; for (size_t i=0;i<p.lua.queries.size();++i) if (p.lua.queries[i].reusable && p.lua.queries[i].statement) ++retained;
    out["retained_statement_count"] = retained; out["database_writes"] = (int)p.lua.effects["store_writes"].a.size();
    out["state_subset"] = p.lua.pregame; out["state_unchanged"] = before.dump() == p.lua.pregame.dump();
    for (size_t i = 0; i < p.lua.effects["state_changes"].a.size(); ++i)
        if (p.lua.effects["state_changes"][i].has("invalid_world"))
            out["assertion_policy"] = "record invalid row; do not dereference invalid native data";
    out["configuration_writes"] = (int)p.lua.effects["store_writes"].a.size(); out["display_mode_apply_calls"] = (int)p.lua.effects["resolution_changes"].a.size();
    out["missing_argument_diagnostic"] = !ui.locale.diagnostic.empty();
    if (!ui.locale.diagnostic.empty()) out["diagnostic"] = ui.locale.diagnostic;
    if (p.subject != p.context) overlay(out, textObservations(p.subject));
    out["callbacks"] = J::array(); if (p.handlers()) out["callbacks"].add(p.handlers());
    out["slider_callbacks"] = p.handlers(); out["check_callbacks"] = p.handlers(); out["edit_callbacks"] = p.handlers();
    out["CommitGameOptions_calls"] = apiCount(p.lua, "OptionsManager.CommitGameOptions");
    out["trace"] = p.lua.evaluate(p.context, "return ProbeTrace"); out["callback_trace"] = p.lua.evaluate(p.context, "return ProbeCallbacks");
    if (out["trace"].o.empty() && out["trace"].a.empty()) out["trace"] = J::array();
    if (out["callback_trace"].o.empty() && out["callback_trace"].a.empty()) out["callback_trace"] = J::array();
    out["pending_event_records"] = J::array(); for (size_t i=0;i<p.lua.pending.size();++i) out["pending_event_records"].add(p.lua.pending[i].args);
    out["callbacks_before_explicit_dispatch"] = apiCount(p.lua, "Lua.callback"); out["native_drain_frame_asserted"] = false;
    if (family == "C2-GAMECORE-exposure") out["profile_can_run_eui_slot_loop"] = p.lua.evaluate(p.context, "return type(GameDefines.MAX_CIV_PLAYERS)=='number'");
    if (family == "C2-OPTIONS-menu" && in["provider_state"].has("current")) {
        out["lua_slider_values"] = J::array();
        for (size_t i=0;i<results.a.size();++i) out["lua_slider_values"].add(results[i][0].num() / (i<2 ? 1000. : 2.));
    }
    return out;
}
}
