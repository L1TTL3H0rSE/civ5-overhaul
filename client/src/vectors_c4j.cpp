#include "vector_probe.h"
#include "m2_artdata.h"
namespace c3 {
static J singleton(const J &value) { J rows = J::array(); rows.add(value); return rows; }
static J landmarkTypes(Database &db) {
    J rows = db.query("select distinct ImprovementType from ArtDefine_Landmarks where ImprovementType <> 'ART_DEF_IMPROVEMENT_NONE' union select distinct ResourceType from ArtDefine_Landmarks where ImprovementType = 'ART_DEF_IMPROVEMENT_NONE' and ResourceType <> 'ART_DEF_RESOURCE_NONE'");
    J types = J::array(); for (size_t i = 0; i < rows.a.size(); ++i) types.add(rows[i]["ImprovementType"]); return types;
}
static J improvementRow(int index, const std::string &type, int resource, const std::string &resourceType, const std::string &era, const std::string &state) {
    J row = J::object(); row["improvement_index"] = index; row["ImprovementType"] = type;
    row["resource_index"] = resource; row["ResourceType"] = resourceType;
    row["era"] = row["era_index"] = artEra(era); row["state"] = row["state_index"] = artState(state); return row;
}
static J artVector(Vfs &v, const J &in) {
    J out = J::object(), registry = J::object();
    if (in.has("prepared_art")) {
        const J &prepared = in["prepared_art"], &file = prepared["database"];
        requireOutputPath(file["path"].str()); require(hash(readFile(file["path"].str())) == file["sha256"].str(), "C4j art DATA identity mismatch");
        Database db(file["path"].str(), false, false, prepared["sqlite"]);
        J types = landmarkTypes(db);
        if (in.has("landmark_type_pairs")) {
            out["shared_type_order"] = types; out["improvement_keys"] = J::array();
            for (size_t i = 0; i < types.a.size(); ++i) if (types[i].str().find("ART_DEF_IMPROVEMENT_") != std::string::npos) out["improvement_keys"].add((int)i);
            return out;
        }
        require(file["sha256"].str() == in["database_sha256"].str(), "owner art database differs from supplied profile");
        J data = J::object(); data["landmark_types"] = types;
        data["units"] = db.query("SELECT * FROM ArtDefine_UnitInfos;");
        data["members"] = db.query("SELECT * FROM ArtDefine_UnitMemberInfos;");
        data["links"] = db.query("SELECT * FROM ArtDefine_UnitInfoMemberInfos;");
        data["landmarks"] = db.query("select ImprovementType, ResourceType, Era, State, Scale, TerrainContour, Model, LayoutHandler, Tech from ArtDefine_Landmarks;");
        data["wonder_files"] = prepared["wonder_files"];
        J built = deriveArtRegistry(data, in["parameters"]);
        out["constructed_registries"] = J::object();
        for (size_t i = 0; i < in["registries"].a.size(); ++i) { std::string name = in["registries"][i].str(); out["constructed_registries"][name] = built["registries"][name]; }
        out["sqlite"] = db.query("SELECT sqlite_version() AS version")[0]["version"];
        return out;
    }
    if (in.has("unit_query_types")) {
        registry["units"] = J::array();
        for (size_t i = 0; i < in["unit_query_types"].a.size(); ++i) {
            J row = J::object(); row["Type"] = in["unit_query_types"][i]; row["TypeID"] = (int)i; row["MemberCount"] = in["accepted_member_counts"][i]; registry["units"].add(row);
        }
        return artRegistryProjection(registry);
    }
    if (in.has("link_rows")) return artMemberGroups(in["member_types"], in["link_rows"], in["member_count_multiplier"].num());
    if (in.has("member")) {
        J data = J::object(), parameters = J::object(); data["members"] = singleton(in["member"]);
        parameters["member_scale"] = in["member_scale"]; parameters["member_count_multiplier"] = 1;
        return deriveArtRegistry(data, parameters)["registries"];
    }
    if (in.has("improvement_index")) {
        registry["improvements"] = J::array();
        for (size_t i = 0; i < in["resource_rows"].a.size(); ++i) {
            std::string type = in["resource_rows"][i].str(); const J &indices = in["shared_resource_indices"];
            int index = indices.has(type) ? (int)indices[type].num() : type == "ART_DEF_RESOURCE_ALL" ? -2 : -1;
            registry["improvements"].add(improvementRow((int)in["improvement_index"].num(), in["improvement_type"].str(), index, type, in["era"].str(), in["state"].str()));
        }
        return artRegistryProjection(registry);
    }
    if (in.has("eras")) {
        out["era_keys"] = J::array(); out["era_names"] = J::array(); out["state_keys"] = J::array(); out["state_names"] = J::array();
        for (size_t i = 0; i < in["eras"].a.size(); ++i) {
            J row = improvementRow(0, "I", 0, "R", in["eras"][i].str(), in["states"][i].str()); registry["improvements"] = singleton(row);
            J projection = artRegistryProjection(registry); const J &era = projection["Improvements"]["0"]["ResourceTypes"]["0"]["Eras"][row["era_index"].dump()];
            out["era_keys"].add(row["era_index"]); out["era_names"].add(era["EraName"]);
            out["state_keys"].add(row["state_index"]); out["state_names"].add(era["States"][row["state_index"].dump()]["StateName"]);
        }
        return out;
    }
    if (in.has("attachment_rows")) {
        out["attachment_count"] = (int)in["attachment_rows"].a.size(); out["models"] = J::array(); out["effective_scales"] = J::array();
        std::set<int> states; registry["improvements"] = J::array();
        for (size_t i = 0; i < in["attachment_rows"].a.size(); ++i) {
            const J &source = in["attachment_rows"][i]; out["models"].add(source["Model"]); out["effective_scales"].add(artScale(source["Scale"]));
            states.insert(artState(source["State"].str())); registry["improvements"].add(improvementRow(0, source["ImprovementType"].str(), -2, source["ResourceType"].str(), source["Era"].str(), source["State"].str()));
        }
        out["projected_state_keys"] = J::array(); for (auto i = states.begin(); i != states.end(); ++i) out["projected_state_keys"].add(*i);
        J projection = artRegistryProjection(registry); const J &eras = projection["Improvements"]["0"]["ResourceTypes"]["-2"]["Eras"];
        require(!eras.o.empty(), "attachment projection needs an era"); const J &state = eras.o.begin()->second["States"].o.begin()->second;
        out["lua_state_fields"] = J::array(); for (auto i = state.o.begin(); i != state.o.end(); ++i) out["lua_state_fields"].add(i->first); return out;
    }
    if (in.has("WonderArtStates")) {
        J data = J::object(); data["wonder_files"] = singleton(singleton(in));
        J built = deriveArtRegistry(data, J::object()); out["LuaRow"] = built["registries"]["Wonders"]["0"];
        out["attachment"]["Scale"] = built["wonder_attachments"][0]["Scale"]; out["attachment"]["ModelFilename"] = built["wonder_attachments"][0]["ModelFilename"]; return out;
    }
    if (in.has("ordered_file_types")) {
        registry["wonders"] = artWonderIndices(in["ordered_file_types"]); out = artRegistryProjection(registry); out["native_records"] = J::array();
        for (size_t i = 0; i < registry["wonders"].a.size(); ++i) { J row = J::object(); row["Type"] = registry["wonders"][i]["Type"]; row["type_index"] = registry["wonders"][i]["index"]; out["native_records"].add(row); }
        return out;
    }
    v.profile["provider_state"]["native_surface"] = true; UI ui(v, 3834, 2120, 2, false); MenuProbe p(ui);
    p.context = ui.create(parseXml("<Context ID='C4jProbe'/>"), NULL, NULL, "C4j-vector-fixture"); p.start();
    if (in.has("shared_type_index")) {
        registry["resources"] = J::array();
        for (size_t i = 0; i < in["resource_rows"].a.size(); ++i) {
            J row = J::object(); row["index"] = in["shared_type_index"]; row["Type"] = in["resource_rows"][i]["Type"]; row["improvement"] = in["improvement_type"]; registry["resources"].add(row);
        }
        p.lua.providerState["art_registry"] = registry; p.lua.refreshArtInfo(); out = artRegistryProjection(registry);
        J observed = p.lua.evaluate(p.context, "local keys,fields={},{}; for k,v in pairs(ArtInfo.Resources) do assert(type(k)=='number'); keys[#keys+1]=k; for f in pairs(v) do fields[#fields+1]=f end end; return {keys=keys,fields=fields}");
        out["outer_integer_keys"] = observed["keys"]; out["row_fields"] = observed["fields"]; return out;
    }
    if (in.has("refresh")) {
        const char *children[] = {"Units", "UniqueUnits", "UnitMembers", "Resources", "Improvements", "Wonders"};
        p.lua.evaluate(p.context, "A=ArtInfo; B=ArtInfo; old={}; return nil");
        for (int i = 0; i < 6; ++i) p.lua.evaluate(p.context, std::string("ArtInfo.") + children[i] + "={}; old." + children[i] + "=ArtInfo." + children[i] + "; return nil");
        const char *inputs[] = {"units", "unit_members", "resources", "improvements", "wonders"};
        for (int i = 0; i < 5; ++i) registry[inputs[i]] = J::array();
        p.lua.providerState["art_registry"] = registry;
        std::string family = in["refresh"].str(); p.lua.refreshArtInfo(family == "units" ? "units_members" : family == "landmarks" ? "resources_improvements" : family);
        out["context_artinfo_refs"] = p.lua.evaluate(p.context, "return A==ArtInfo and B==ArtInfo").boolean() ? in["context_artinfo_refs"] : J();
        out["replaced_children"] = J::array(); out["unchanged_children"] = J::array();
        for (int i = 0; i < 6; ++i) {
            bool same = p.lua.evaluate(p.context, std::string("return ArtInfo.") + children[i] + "==old." + children[i]).boolean();
            out[same ? "unchanged_children" : "replaced_children"].add(children[i]);
        }
        return out;
    }
    throw std::runtime_error("NOT RUN: C4j art stimulus adapter unavailable");
}
static J sourceIdentity(Vfs &v, const std::string &path) {
    Bytes bytes = v.read(path); J row = J::object(); row["path"] = path; row["bytes"] = (int)bytes.size(); row["sha256"] = hash(bytes); return row;
}
static J importIdentity(Vfs &v, const std::string &path) {
    J row = sourceIdentity(v, path);
    for (size_t i = 0; i < v.mounts.a.size(); ++i) {
        const J &rows = v.mounts[i]["qualified_import_rows"];
        for (size_t j = 0; j < rows.a.size(); ++j) if (rows[j]["exists"].boolean() && rows[j]["evaluated_path"].str() == path) {
            row["exists"] = true; row["query_index"] = rows[j]["query_index"];
        }
    }
    return row;
}
static std::string includeMount(Vfs &v, const std::string &path) {
    J mounts = orderMounts(v.profile["c4j_vfs"]["lua_mounts"]);
    for (size_t i = mounts.a.size(); i > 0; --i) for (size_t j = 0; j < mounts[i-1]["entries"].a.size(); ++j)
        if (mounts[i-1]["entries"][j].str() == path) return mounts[i-1]["name"].str();
    return "Assets";
}
static J includeIdentity(Vfs &v, const std::string &path) {
    J row = sourceIdentity(v, path); row.o.erase("bytes"); row["bucket"] = luaIndexBucket(path); row["mount"] = includeMount(v, path);
    row["opened_source"] = sourceIdentity(v, v.includeSource(path)); row["opened_source"].o.erase("bytes"); return row;
}
static J ownerSources(Vfs &original, const J &in) {
    requireOutputPath(in["runtime_profile_file"].str()); J profile = jsonFile(in["runtime_profile_file"].str());
    require(profile.has("c4j_vfs"), "NOT RUN: qualified C4j source profile unavailable");
    Vfs v(original.install, original.mods, "client/spec", profile); J out = J::object();
    std::string mods = profile["provider_state"]["mods_database"].str(); requireOutputPath(mods);
    Database db(mods, false, false, profile["core"]["bundle_files"]["r1_sqlite.dll"]);
    J imports = db.query("Select EvaluatedPath from ModFiles natural join Mods where Mods.Activated = 1 and Import = 1;");
    for (size_t m = 0; m < v.mounts.a.size(); ++m) {
        const J &rows = v.mounts[m]["qualified_import_rows"];
        for (size_t i = 0; i < rows.a.size(); ++i) {
            int at = (int)rows[i]["query_index"].num(-1);
            require(at >= 0 && at < (int)imports.a.size(), "qualified import query index outside actual SQLite rows");
            std::string actual = imports[at]["EvaluatedPath"].str(), selected = v.physical(rows[i]["evaluated_path"].str());
            std::replace(actual.begin(), actual.end(), '\\', '/'); std::replace(selected.begin(), selected.end(), '\\', '/');
            require(actual == selected, "C4j import reconstruction differs from actual pinned SQLite query order");
        }
    }
    out["actual_import_query_rows"] = (int)imports.a.size();
    if (in.has("returned_rows")) {
        out["LoadNewContext_stems"] = J::array(); out["independent_companions"] = J::array();
        for (size_t i = 0; i < in["returned_rows"].a.size(); ++i) {
            std::string stem = in["returned_rows"][i]["evaluated_path"].str(); stem.resize(stem.find_last_of('.'));
            out["LoadNewContext_stems"].add(stem); J companions = J::object(); const char *extensions[] = {"xml", "lua"};
            for (int e = 0; e < 2; ++e) {
                std::string request = stem + "." + extensions[e]; J hit = resolveMounted(v.mounts, v.rootEntries, request);
                if (hit.type == J::Null && GetFileAttributesW(wide(v.physical(request)).c_str()) == INVALID_FILE_ATTRIBUTES) { companions[extensions[e]] = J(); continue; }
                std::string selected = v.resolve(v.physical(request)); J row = importIdentity(v, selected);
                row["selection"] = row.has("query_index") ? "Modding basename lookup" : "evaluated physical companion"; companions[extensions[e]] = row;
            }
            out["independent_companions"].add(companions);
        }
        return out;
    }
    if (in.has("keys")) {
        require(profile["m2_mod_registry"]["persisted_input"]["sha256"].str() == in["mods_database_sha256"].str(), "C4j ModsDB identity differs");
        for (size_t i = 0; i < in["keys"].a.size(); ++i) {
            std::string key = in["keys"][i].str(), selected = v.resolve(key); J row = importIdentity(v, selected);
            if (!row.has("query_index")) {
                int missing = 0;
                for (size_t m = 0; m < v.mounts.a.size(); ++m) {
                    const J &rows = v.mounts[m]["qualified_import_rows"];
                    for (size_t j = 0; j < rows.a.size(); ++j) if (basename(rows[j]["evaluated_path"].str()) == key) {
                        require(!rows[j]["exists"].boolean(), "fallback must not discard an existing import"); ++missing;
                    }
                }
                require(missing == 2, "owner fallback vector requires its two missing import declarations");
                row["mount"] = includeMount(v, selected); row["selection"] = "both missing imports skipped; eligible UI fallback";
            }
            out["winners"][key] = row;
        }
        return out;
    }
    UI ui(v, 3834, 2120, 2, false); LuaHost lua(ui); J requests = in.has("requests") ? in["requests"] : singleton(in["request"]);
    for (size_t r = 0; r < requests.a.size(); ++r) {
        std::string pattern = requests[r].str(); J matches = J::array();
        for (size_t i = 0; i < v.includeList.size(); ++i) {
            std::string path = v.includeList[i], native = path; std::replace(native.begin(), native.end(), '/', '\\');
            lua_getglobal(lua.state, "string"); lua_getfield(lua.state, -1, "find"); lua_remove(lua.state, -2);
            lua_pushlstring(lua.state, native.data(), native.size()); lua_pushlstring(lua.state, pattern.data(), pattern.size());
            require(lua_pcall(lua.state, 2, 1, 0) == 0, "invalid include pattern"); bool match = !lua_isnil(lua.state, -1); lua_pop(lua.state, 1);
            if (match) { matches.add(includeIdentity(v, path)); if (in.has("requests")) break; }
        }
        if (in.has("requests")) { require(!matches.a.empty(), "NOT RUN: additional include index required"); out["winners"][pattern] = matches[0]; }
        else { out["ordinary_prefix"] = matches; out["full_result_status"] = "PARTIAL"; out["proposal"] = "MEASURE-C4J-INCLUDE-SECOND-PASS"; }
    }
    return out;
}
static J vfsVector(Vfs &v, const J &in) {
    J out = J::object();
    if (in.has("returned_rows") || in["profile"].str() == "owner-nine-active") return ownerSources(v, in);
    if (in.has("prepared_vfs_query")) {
        const J &file = in["prepared_vfs_query"]; requireOutputPath(file["path"].str());
        require(hash(readFile(file["path"].str())) == file["sha256"].str(), "VFS query fixture identity mismatch");
        Database db(file["path"].str(), false, false, file["sqlite"]);
        bool active = in.has("mod_query_rows"); J rows = db.query(active ? "SELECT ModID, Version from Mods where Activated = 1;" :
            "Select EvaluatedPath from ModFiles natural join Mods where Mods.Activated = 1 and Import = 1;");
        out[active ? "active_mods" : "registration_paths"] = J::array();
        for (size_t i = 0; i < rows.a.size(); ++i) out[active ? "active_mods" : "registration_paths"].add(rows[i][active ? "ModID" : "EvaluatedPath"]);
        return out;
    }
    if (in.has("closures")) { out["action_order"] = modActionOrder(in["original_order"], in["closures"]); return out; }
    if (in.has("operation")) {
        std::string key = basename(in["request"].str()); out["keys"] = J::array();
        if (in["operation"].str() == "companion_keys") { out["keys"].add(key + ".xml"); out["keys"].add(key + ".lua"); }
        else out["keys"].add(key); return out;
    }
    if (in.has("import_rows")) {
        J rows = J::array(); std::string key;
        for (size_t i = 0; i < in["import_rows"].a.size(); ++i) {
            J row = in["import_rows"][i]; row["evaluated_path"] = row["path"]; rows.add(row); key = basename(row["path"].str());
        }
        J index = importIndex(rows); out["import_winner"] = index["index_by_normalized_basename"][key];
        if (in.has("lower_eligible_winner")) out["winner"] = out["import_winner"].type == J::Null ? in["lower_eligible_winner"] : out["import_winner"];
        return out;
    }
    if (in.has("common_directories")) {
        J input = J::object(); input["explicit_directories"] = in["common_directories"]; input["package_relative_files"] = in["files"];
        input["other_mode_directories"] = in["other_mode_roots"]; input["c4j_common"] = true;
        out["eligible"] = commonPackageIndex(input); return out;
    }
    if (in.has("active_gameplay")) {
        out["eligible"] = J::array();
        for (size_t i = 0; i < in["candidates"].a.size(); ++i) {
            const J &candidate = in["candidates"][i]; bool eligible = false;
            if (candidate["mode"].str() == "UISkin") { J attributes = candidate; attributes["platform"] = "Common"; eligible = eligibleSkin(attributes, in["selected_ui_set"].str(), "Common"); }
            else for (size_t j = 0; j < in["active_gameplay"].a.size(); ++j) eligible |= candidate["path"].str().find(in["active_gameplay"][j].str() + "/") == 0;
            if (eligible) out["eligible"].add(candidate["path"]);
        }
        return out;
    }
    if (in.has("skin_registration")) {
        J mounts = J::array();
        for (size_t i = 0; i < in["skin_registration"].a.size(); ++i) {
            J mount = in["skin_registration"][i]; mount["ui_priority"] = mount["priority"]; mount["entries"] = singleton(mount["name"].str() + "/" + in["all_have_key"].str()); mounts.add(mount);
        }
        mounts = orderMounts(mounts); out["mount_order"] = J::array(); out["lookup_order"] = J::array();
        for (size_t i = 0; i < mounts.a.size(); ++i) { out["mount_order"].add(mounts[i]["name"]); out["lookup_order"].add(mounts[mounts.a.size()-i-1]["name"]); }
        out["winner_mount"] = resolveMounted(mounts, J::array(), in["all_have_key"].str())["mount"]; return out;
    }
    if (in.has("insertion_names")) {
        out["buckets"] = J::object(); for (size_t i = 0; i < in["insertion_names"].a.size(); ++i) out["buckets"][in["insertion_names"][i].str()] = luaIndexBucket(in["insertion_names"][i].str());
        out["enumerated_names"] = bucketLuaEntries(in["insertion_names"]); return out;
    }
    if (in.has("overlays_in_registration_order")) {
        J mounts = J::array(), roots = J::array(); bool enumerate = in.has("root_names");
        for (size_t i = 0; i < in["overlays_in_registration_order"].a.size(); ++i) {
            J mount = in["overlays_in_registration_order"][i]; mount["entries"] = J::array();
            if (enumerate) for (size_t j = 0; j < mount["names"].a.size(); ++j) mount["entries"].add(mount["name"].str() + "/" + mount["names"][j].str());
            else { mount["entries"].add(mount["hit"]); mount["override"] = mount["overriding"]; }
            mounts.add(mount);
        }
        if (enumerate) { for (size_t i = 0; i < in["root_names"].a.size(); ++i) roots.add("Assets/" + in["root_names"][i].str()); out["enumerated_sources"] = enumerateLua(orderMounts(mounts), roots); }
        else { roots.add(in["root_hit"]); out["winner"] = resolveMounted(orderMounts(mounts), roots, basename(in["root_hit"].str()))["path"]; }
        return out;
    }
    if (in.has("matched_path")) {
        out["returned_match"] = in["matched_path"];
        out["opened_source"] = openedSource(in["matched_path"].str(), in["under_indexed_directory"].boolean(), in["physical_exists"].boolean(), in["vfs_winner"].str()); return out;
    }
    v.profile["provider_state"]["native_surface"] = true; UI ui(v, 3834, 2120, 2, false); MenuProbe p(ui);
    p.context = ui.create(parseXml("<Context ID='C4jVFSProbe'/>"), NULL, NULL, "C4j-VFS-vector"); p.start();
    if (in.has("IncludeFileList")) {
        v.includeList.clear();
        for (size_t i = 0; i < in["IncludeFileList"].a.size(); ++i) { std::string path = in["IncludeFileList"][i].str(); v.includeList.push_back(path); p.lua.includeFixtures[path] = "__exec_count=__exec_count+1; __exec_env=__context_tag"; }
        p.global("__context_tag", in["caller_environment"]); p.global("__exec_count", 0);
        J paths; int repeat = (int)in["repeat_calls"].num(1);
        for (int i = 0; i < repeat; ++i) paths = p.lua.include(p.context, in["pattern"].str(), in["all"].boolean());
        out[in.has("repeat_calls") ? "returned_paths_each_call" : "returned_paths"] = paths;
        out["execution_count"] = p.lua.evaluate(p.context, "return __exec_count");
        if (in.has("caller_environment")) out["execution_environment"] = p.lua.evaluate(p.context, "return __exec_env"); return out;
    }
    if (in.has("global_enumeration")) {
        p.lua.providerState["ordinary_includes"] = in["global_enumeration"]; p.lua.providerState["additional_include_index"] = in["additional_index"];
        p.lua.push(p.lua.state, in["old_dense"]); lua_pushvalue(p.lua.state, -1); lua_setglobal(p.lua.state, "IncludeFileList");
        lua_State *L = p.lua.contexts[p.context].thread; lua_xmove(p.lua.state, L, 1); lua_setglobal(L, "T");
        p.global("other", in.has("other_keys") ? in["other_keys"] : J::object()); p.lua.evaluate(p.context, "for k,v in pairs(other) do T[k]=v end; return nil");
        p.run("RefreshIncludeFileList()"); out["return_count"] = p.arities.a.back();
        lua_getglobal(p.lua.state, "IncludeFileList"); lua_xmove(p.lua.state, L, 1); lua_setglobal(L, "refreshed");
        out["table_identity"] = p.lua.evaluate(p.context, "return T==refreshed").boolean() ? in["table_identity"] : J();
        out["dense"] = p.lua.evaluate(p.context, "local r={}; for i=1,#T do r[i]=T[i] end; return r");
        if (in.has("other_keys")) out["other_keys"] = p.lua.evaluate(p.context, "local r={}; for k,v in pairs(T) do if type(k)~='number' then r[k]=v end end; return r"); return out;
    }
    throw std::runtime_error("NOT RUN: C4j owner source observation adapter unavailable");
}
J c4jVector(Vfs &v, const std::string &family, const J &in) {
    return family == "C4-ARTREG" ? artVector(v, in) : vfsVector(v, in);
}
}
