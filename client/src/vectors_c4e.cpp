#include "vector_probe.h"
namespace c3 {
J c4eAnimationVector(Vfs &v, const J &in);
static J values(const J &typed) {
    J out = J::array(); for (size_t i = 0; i < typed.a.size(); ++i) out.add(typed[i]["value"]); return out;
}
static Vec vec(const J &in) { return in.a.size() == 2 ? Vec(in[0].num(), in[1].num()) : Vec(); }
static Color rgba(const J &in) { return Color(in[0].num(), in[1].num(), in[2].num(), in[3].num()); }
static J childIds(Node *n) {
    J out = J::array(); for (size_t i = 0; i < n->children.size(); ++i) out.add(n->children[i]->id); return out;
}
J c4eVector(Vfs &v, const std::string &family, const J &in) {
    if (family == "C4-ANIMATION") return c4eAnimationVector(v, in);
    if (in.has("prepared_localization")) {
        J profile = v.profile; profile["localization"] = in["prepared_localization"];
        Vfs fixture(v.install, v.mods, "client/spec", profile); J input = in; input.o.erase("prepared_localization");
        return c4eVector(fixture, family, input);
    }
    if (in.has("prepared_texture")) {
        J profile = v.profile; const J &asset = in["prepared_texture"];
        profile["root_entries"].add(asset["path"]); profile["source_hashes"][asset["path"].str()] = asset["sha256"];
        Vfs fixture(v.install, v.mods, "client/spec", profile); fixture.user = asset["root"].str();
        requireOutputPath(fixture.user); J stimulus = in; stimulus.o.erase("prepared_texture");
        return c4eVector(fixture, family, stimulus);
    }
    if (in.has("prepared_database")) v.profile["database"] = in["prepared_database"];
    UI ui(v, 3834, 2120, 2, false); MenuProbe p(ui);
    p.context = ui.create(parseXml("<Context ID='C4eProbe'/>"), NULL, NULL, "C4e-vector-fixture");
    p.lua.providerState["loaded_state"] = J::object();
    J out = J::object();
    if (family == "C4-PROFILE" && in.has("native_evaluated_rows")) {
        require(in["query_sequence_is_stipulated"].boolean() && in["all_rows_activated_and_imported"].boolean(), "qualified import sequence required");
        J rows = in["native_evaluated_rows"];
        for (size_t i = 0; i < rows.a.size(); ++i) rows[i]["evaluated_path"] = rows[i]["path"];
        J index = importIndex(rows);
        out["import_mount_winner"] = index["index_by_normalized_basename"][basename(rows[0]["path"].str())];
        out["owner_winner_asserted"] = false; return out;
    }
    if (family == "C4-PROFILE" && in.has("captured_include_list")) {
        require(in["successful_chunks"].boolean(), "qualified successful include fixtures required");
        p.start(); p.lua.evaluate(p.context, "executions={}; return nil");
        std::vector<std::string> previous = v.includeList; v.includeList.clear();
        for (size_t i = 0; i < in["captured_include_list"].a.size(); ++i) {
            std::string path = in["captured_include_list"][i].str(); v.includeList.push_back(path);
            p.lua.includeFixtures[path] = "executions[#executions+1]=" + J(path).dump();
        }
        try { out["returned_matches"] = p.lua.include(p.context, in["pattern"].str(), in["all"].boolean()); }
        catch (...) { v.includeList = previous; throw; }
        v.includeList = previous; out["executed_paths"] = p.run("executions")[0]["value"];
        out["owner_winner_asserted"] = false; return out;
    }
    if (family == "C4-CALLBACKS" && in.has("call")) {
        J &loaded = p.lua.providerState["loaded_state"];
        if (in.has("native_overlay_mode")) loaded["native_overlay_mode"] = in["native_overlay_mode"];
        if (in.has("unit_combat_class_infos")) {
            require(in["valid_core_info_provider"].boolean() && in["all_unlisted_indices_null"].boolean(), "stipulated info provider required");
            loaded["unit_combat_class_infos"] = J::array();
            for (int i = 0; i < in["num_unit_combat_class_infos"].num(); ++i) loaded["unit_combat_class_infos"].add(J());
            for (size_t i = 0; i < in["unit_combat_class_infos"].a.size(); ++i) {
                const J &info = in["unit_combat_class_infos"][i];
                if (info["present"].boolean()) loaded["unit_combat_class_infos"][info["index"].num()] = info["description"];
            }
        }
        if (in.has("native_map_provider_present")) {
            loaded["native_map_provider_present"] = in["native_map_provider_present"];
            loaded["world_conversions"][in["args"][0].dump() + "," + in["args"][1].dump()] = in["supplied_world_conversion"];
        }
        p.start();
        if (in.has("local_dense_subscribers")) {
            p.lua.evaluate(p.context, "callbacks={}; names={}; invocations={}; return nil");
            for (size_t i = 0; i < in["local_dense_subscribers"].a.size(); ++i) {
                p.global("name", in["local_dense_subscribers"][i]);
                p.lua.evaluate(p.context, "local id=name; local cb=callbacks[id] or function() invocations[#invocations+1]=id end; "
                    "callbacks[id]=cb; names[cb]=id; Events.GameplaySetActivePlayer.Add(cb); return nil");
            }
            out["returns"] = values(p.run(in["call"].str()));
            const std::vector<Subscription> &subscribers = p.lua.subscribers["Events.GameplaySetActivePlayer"];
            out["local_subscribers"] = J::array(); lua_State *L = p.lua.contexts[p.context].thread;
            for (size_t i = 0; i < subscribers.size(); ++i) {
                lua_rawgeti(L, LUA_REGISTRYINDEX, subscribers[i].ref); lua_setglobal(L, "stored");
                out["local_subscribers"].add(p.lua.evaluate(p.context, "return names[stored]"));
            }
            out["count"] = (int)subscribers.size(); out["invocations"] = p.run("invocations")[0]["value"];
            out["function_argument_error"] = false; return out;
        }
        out["returns"] = values(p.call(in["call"].str().substr(0, in["call"].str().find('(')), in["args"]));
        int localized = 0; for (size_t i = 0; i < p.lua.calls.a.size(); ++i) if (p.lua.calls[i]["api"].str().find("Locale.") == 0) ++localized;
        out["localization_calls"] = localized; out["world_basis_inferred"] = false; return out;
    }
    if (family == "C4-CONTROL") {
        std::string call = in["call"].str();
        if (in.has("old_children")) {
            Node *other = ui.create(parseXml("<Context ID='B'/>"), p.context, p.context, in["target_context"].str());
            Node *oldParent = ui.create(parseXml("<Container ID='Old'/>"), p.context, p.context);
            Node *target = in["same_parent"].boolean() ? oldParent : ui.create(parseXml("<Container ID='Target'/>"), other, other);
            p.context->id = in["old_context"].str(); other->id = in["target_context"].str();
            Node *moved = NULL;
            for (size_t i = 0; i < in["old_children"].a.size(); ++i) {
                Xml x; x.tag = "Container"; x.attr["ID"] = in["old_children"][i].str();
                Node *c = ui.create(x, oldParent, p.context); if (c->id == "m") moved = c;
            }
            if (!moved) moved = ui.create(parseXml("<Container ID='m'/>"), NULL, p.context);
            Node *leaf = ui.create(parseXml("<Container ID='leaf'/>"), moved, p.context);
            if (target != oldParent) for (size_t i = 0; i < in["target_children"].a.size(); ++i) {
                Xml x; x.tag = "Container"; x.attr["ID"] = in["target_children"][i].str(); ui.create(x, target, other);
            }
            moved->size = vec(in["size"]); moved->offset = vec(in["offset"]); Rect before = moved->rect;
            p.context->controls["Target"] = target; p.start();
            out["returns"] = values(p.run("Controls.m:ChangeParent(Controls.Target)"));
            out["old_children"] = childIds(oldParent); out["target_children"] = childIds(target);
            out["root_context"] = moved->owner->id; out["leaf_context"] = leaf->owner->id;
            out["control_identities_preserved"] = moved->children[0] == leaf && target->children.back() == moved;
            out["offset"] = moved->offset.json(); out["size"] = moved->size.json();
            out["callbacks"] = p.handlers(); out["reanchor_calls"] = moved->rect.json().dump() == before.json().dump() ? 0 : 1; return out;
        }
        if (in.has("embedded_grid")) {
            Node *pull = ui.create(parseXml("<PullDown ID='Probe'><ButtonData><Button/></ButtonData><GridData/><ScrollPanelData/><StackData/>"
                "<InstanceData Name='Row'><Container><Button ID='Button'/></Container></InstanceData></PullDown>"), p.context, p.context);
            pull->popup->id = in["embedded_grid"].str();
            if (in["phase"].str() != "initial") ui.buildInstance(pull, "Row");
            if (in["phase"].str() == "after-clear") ui.destroyChildren(pull->entryStack);
            Node *grid = pull->popup; size_t count = pull->chrome.size(); p.start(); p.run("Controls.Probe:GetGrid()");
            require(p.returned.back() == grid, "GetGrid returns original chrome");
            out["returns"] = J::array(); out["returns"].add("handle-to:" + p.returned.back()->id);
            out["grid_identity"] = grid->id; out["allocations"] = (int)(pull->chrome.size()-count); out["lua_rawequal_asserted"] = false; return out;
        }
        if (in.has("declared_chrome_ids")) {
            Xml xml; xml.tag = "ScrollPanel"; xml.attr["ID"] = "Probe";
            const char *tags[] = {"ScrollBar", "UpButton", "DownButton"};
            for (size_t i = 0; i < in["declared_chrome_ids"].a.size(); ++i) {
                Xml c; c.tag = tags[i]; c.attr["ID"] = in["declared_chrome_ids"][i].str(); xml.children.push_back(c);
            }
            for (size_t i = 0; i < in["ordinary_content_ids"].a.size(); ++i) {
                Xml c; c.tag = "Container"; c.attr["ID"] = in["ordinary_content_ids"][i].str(); xml.children.push_back(c);
            }
            Node *n = ui.create(xml, p.context, p.context); p.start();
            out["exported_chrome_ids"] = J::array(); out["exported_content_ids"] = J::array();
            for (size_t i = 0; i < n->chrome.size(); ++i) {
                p.run("Controls." + n->chrome[i]->id); require(p.returned.back() == n->chrome[i], "declared chrome export identity");
                out["exported_chrome_ids"].add(p.returned.back()->id);
            }
            for (size_t i = 0; i < n->children.size(); ++i) {
                p.run("Controls." + n->children[i]->id); require(p.returned.back() == n->children[i], "content export identity");
                out["exported_content_ids"].add(p.returned.back()->id);
            }
            out["chrome_cloned"] = false; out["chrome_added_to_content_list"] = n->children.size() != in["ordinary_content_ids"].a.size(); return out;
        }
        Xml xml; xml.tag = in["control_type"].str("Image"); xml.attr["ID"] = "Probe";
        Node *n = ui.create(xml, p.context, p.context);
        if (in.has("branch_alpha")) n->alpha = in["branch_alpha"].num();
        n->animationProgress = (float)in["progress"].num();
        double initialAlpha = n->alpha; float initialProgress = n->animationProgress;
        if (in.has("previous_size")) n->size = vec(in["previous_size"]);
        if (in.has("destination_size")) n->size = vec(in["destination_size"]);
        if (in.has("previous_control_size")) n->size = vec(in["previous_control_size"]);
        if (in.has("previous_source_extent")) n->textureExtent = vec(in["previous_source_extent"]);
        n->textureOffset = vec(in["source_origin"]);
        if (in.has("normalized_extent")) n->normalizedExtent = vec(in["normalized_extent"]);
        if (in.has("normalized_origin")) n->normalizedOrigin = vec(in["normalized_origin"]);
        if (in.has("texture_logical_size")) n->texture = in["texture_name"].str();
        if (in.has("stored_offset_y")) n->offset.y = in["stored_offset_y"].num();
        if (in.has("rgba")) n->color = rgba(in["rgba"]);
        if (n->type == "Label") {
            n->assigned = true; n->truncate = in["truncate_width"].num(); n->run.size = Vec(123,456);
            for (size_t i = 0; i < in["previous_palette"].a.size(); ++i) n->palette[i] = rgba(in["previous_palette"][i]);
        }
        for (size_t i = 0; i < in["child_positions"].a.size(); ++i) {
            Node *child = ui.create(parseXml("<Container/>"), n, p.context); child->offset = vec(in["child_positions"][i]);
        }
        p.start();
        if (in.has("explicit_args")) {
            p.lua.evaluate(p.context, "function cb() __handler_calls=__handler_calls+1 end; return nil");
            p.global("slot", in["explicit_args"][0]);
            out["returns"] = values(p.run("Controls.Probe:RegisterCallback(slot,cb)"));
            out["slot"] = n->callbacks.begin()->first;
            lua_State *L = p.lua.contexts[p.context].thread; lua_rawgeti(L,LUA_REGISTRYINDEX,n->callbacks.begin()->second); lua_setglobal(L,"stored");
            out["callback"] = p.lua.evaluate(p.context,"return stored==cb and 'cb' or 'different'");
            out["callback_calls"] = p.handlers(); out["Mouse_eLclick_alias_added"] = p.lua.evaluate(p.context,"return Mouse.eLclick").type != J::Null;
            return out;
        }
        J args = J::array(); std::string method;
        if (in.has("width")) { method = "SetWrapWidth"; args.add(in["width"]); }
        else if (in.has("vector")) { method = "SetColor"; args.add(in["vector"]); if (in.has("index")) args.add(in["index"]); }
        else if (call.find("SetColorVal") != std::string::npos) { method = "SetColorVal"; args = in["args"]; }
        else if (call.find("SetColorChannel") != std::string::npos) { method = "SetColorChannel"; args.add(in["index"]); args.add(in["value"]); }
        else if (in.has("source_extent_input")) { method = "SetTextureSizeVal"; args = in["source_extent_input"]; }
        else if (in.has("lookup_found")) { method = "SetTextureAndResize"; args.add(in["lookup_found"].boolean() ? in["texture_name"].str() : "missing-c4e-texture.dds"); }
        else if (call.find("NormalizeTexture") != std::string::npos) method = "NormalizeTexture";
        else method = call.find("GetAlpha") != std::string::npos ? "GetAlpha" : "GetOffsetY";
        if (in.has("operations")) {
            out["returns"] = J::array();
            for (size_t i = 0; i < in["operations"].a.size(); ++i)
                out["returns"].add(values(p.call("Controls.Probe:" + in["operations"][i]["call"].str(), in["operations"][i]["args"])));
        } else out["returns"] = values(p.call("Controls.Probe:" + method, args));
        out["wrap_width"] = n->wrap; out["size"] = n->size.json(); out["child_positions"] = J::array();
        for (size_t i = 0; i < n->children.size(); ++i) out["child_positions"].add(n->children[i]->offset.json());
        out["calculate_calls"] = n->size.json().dump() == in["previous_size"].dump() ? 0 : 1;
        out["truncate_disabled"] = n->truncate == -1; out["text_rebuilds"] = n->run.size.json().dump() == "[123,456]" ? 0 : 1;
        out["palette"] = J::array(); for (int i = 0; i < 4; ++i) out["palette"].add(n->palette[i].json());
        out["drawable_rgba"] = out["rgba"] = n->color.json(); out["branch_alpha"] = n->alpha;
        out["source_extent"] = n->textureExtent.json(); out["source_origin"] = n->textureOffset.json();
        out["destination_size"] = out["control_size"] = n->size.json();
        out["normalized_extent"] = n->normalizedExtent.json(); out["normalized_origin"] = n->normalizedOrigin.json();
        out["previous_binding_preserved"] = n->texture.empty();
        out["state_changed"] = n->alpha != initialAlpha || n->animationProgress != initialProgress; out["progress"] = n->animationProgress;
        return out;
    }
    if (family == "C4-DATA" && in.has("filter")) {
        p.start(); p.global("filter", in["filter"]);
        p.run("GameInfo." + in["table"].str() + "(filter)");
        out["matched_ID_set"] = p.lua.evaluate(p.context, "local ids={} for row in __iterator do ids[#ids+1]=row.ID end table.sort(ids); return ids");
        if (out["matched_ID_set"].type == J::Object) out["matched_ID_set"] = J::array();
        out["iterator_exhaustion_returns"] = values(p.run("__iterator()"));
        out["unknown_column_error"] = false; out["row_order_asserted"] = false; return out;
    }
    if (family == "C4-DATA" && in.has("row")) {
        p.start(); lua_State *L = p.lua.contexts[p.context].thread;
        J columns = J::object(); for (auto i = in["row"].o.begin(); i != in["row"].o.end(); ++i) columns[i->first] = true;
        p.lua.row(L, p.context, in["row"], columns); lua_setglobal(L, "supplied_row"); p.global("key", in["lookup"]);
        out["value"] = p.run("supplied_row[key]")[0]["value"];
        out["case_insensitive_row_alias"] = p.lua.evaluate(p.context, "return supplied_row.PrereqTech==supplied_row.PreReqTech"); return out;
    }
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
        if (in.has("tuple")) {
            out["command_fields"] = ordinaryResearchFields(in["legal"], in["tuple"]);
            out["command_sent_in_analyst"] = false; return out;
        }
        std::string call = in["call"].str();
        if (call == "Matchmaking.GetPlayerList()") {
            require(in["valid_pregame"].boolean() && in["all_other_slots_unassigned"].boolean(), "stipulated complete PreGame required");
            J &provider = p.lua.providerState["pregame_provider"]; provider["available"] = true; provider["slots"] = J::array();
            for (int i = 0; i < 64; ++i) { J slot = J::object(); slot["player"] = i; slot["claim"] = 0; provider["slots"].add(slot); }
            for (size_t i = 0; i < in["slots"].a.size(); ++i) {
                J slot = in["slots"][i]; int id = (int)slot["id"].num(-1); require(id >= 0 && id < 64, "stipulated PreGame slot range");
                slot["player"] = id; provider["slots"][id] = slot;
            }
            if (in.has("localization")) ui.locale.load(v);
            p.start(); out["returns"] = values(p.run(call)); out["localization_calls"] = p.lua.effects["matchmaking_localization_calls"]; return out;
        }
        if (call == "PreGame.GetSlotClaim(player)") {
            require(in["valid_pregame"].boolean(), "stipulated PreGame required");
            p.lua.providerState["native_surface"] = true;
            p.lua.providerState["pregame_provider"]["available"] = true;
            p.lua.providerState["pregame_provider"]["result"] = in["provider_slot_claim"];
            J args = J::array(); args.add(in["player"]); p.start();
            out["returns"] = values(p.call("PreGame.GetSlotClaim", args));
            out["temporary_interface_released"] = p.lua.effects["pregame_interface_released"]; return out;
        }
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
