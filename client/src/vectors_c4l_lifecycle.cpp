#include "vector_probe.h"
namespace c3 {
J c4jVector(Vfs &,const std::string &,const J &);
static J lifecycleRows(const J &rows) {
    J normalized=J::array();
    for(size_t i=0;i<rows.a.size();++i) { J row=rows[i];row["evaluated_path"]=row.has("path") ? row["path"] : row["name"];normalized.add(row); }
    return normalized;
}
J c4lLifecycleVector(Vfs &base,const J &in) {
    J profile=jsonFile(in["runtime_profile_file"].str());Vfs v(base.install,base.mods,"client/spec",profile);J out=J::object();
    if(in.has("child")) {
        if(in["source_owned_show_request"].boolean()) throw std::runtime_error("NOT RUN: actual Replay/Touch Help action prerequisites and source activation require a separate qualified run");
        UI ui(v,1920,1080,1,false);LuaHost lua(ui);
        std::string parent=in["child"].str()=="EndGameReplay" ? "EndGameMenu.xml" : "GameMenu.xml";
        std::string path=v.resolve(parent);Bytes bytes=v.read(path);Node *root=ui.create(parseXml(std::string(bytes.begin(),bytes.end())),NULL,NULL,"C4l-deferred");
        auto found=root->controls.find(in["child"].str());require(found!=root->controls.end(),"source-owned deferred child absent");Node *child=found->second;
        require(child->defer && child->hidden && child->children.empty() && !lua.contexts.count(child),"ordinary child must remain uninstantiated");
        out["initial_chunk_runs"]=0;out["qualification"]="NOT RUN; no show request";out["source_sha256"]=hash(bytes);return out;
    }
    if(in.has("global_enumeration")) {
        J stimulus=in;stimulus["additional_index"]=in["secondary_index_enumeration"];stimulus["old_dense"]=in["previous_list"];
        J actual=c4jVector(v,"C4-VFS",stimulus);out["IncludeFileList"]=actual["dense"];return out;
    }
    if(in.has("query_rows")) {
        J paths=bucketLuaEntries(importIndex(lifecycleRows(in["query_rows"]))["ordered_entries"]);out["enumerated_keys"]=J::array();
        for(size_t i=0;i<paths.a.size();++i) { require(luaIndexBucket(paths[i].str())==in["bucket"].num(),"supplied bucket mismatch");out["enumerated_keys"].add(basename(paths[i].str())); }return out;
    }
    if(in.has("active_import_query")) {
        J p=J::object(),mount=J::object();mount["name"]="Modding";mount["active"]=true;mount["override"]=true;mount["qualified_import_rows"]=lifecycleRows(in["active_import_query"]);
        p["mounts_in_registration_order"]=J::array();p["mounts_in_registration_order"].add(mount);v.configureMounts(p);
        out["secondary_nonnull"]=v.profile["c4m_secondary_include_index"].type==J::Array;
        out["secondary_lua"]=v.profile["c4m_secondary_include_index"];
        out["global_contains_same_index"]=v.mounts.a.size()==1 && bucketLuaEntries(v.mounts[0]["entries"]).dump()==out["secondary_lua"].dump();return out;
    }
    UI ui(v,1920,1080,1,false);MenuProbe p(ui);p.context=ui.create(parseXml("<Context/>"),NULL,NULL,"C4l-lifecycle");p.start();
    if(in.has("matched_paths")) {
        v.includeList.clear();p.global("__executed",J::array());
        for(size_t i=0;i<in["matched_paths"].a.size();++i) {
            std::string path=in["matched_paths"][i].str(),winner=in["VFS_open_winners"][path].str();v.includeList.push_back(path);
            p.lua.includeFixtures[path]="table.insert(__executed,"+J(winner).dump()+")";
        }
        out["returned_paths"]=p.lua.include(p.context,".lua",true);out["executed_sources"]=p.lua.evaluate(p.context,"return __executed");out["execution_count"]=(int)out["executed_sources"].a.size();return out;
    }
    const J &secondary=v.profile["c4m_secondary_include_index"];require(secondary.type==J::Array,"complete secondary index required");
    if(in.has("input_manifest")) {
        J rows=J::array(),buckets=J::object();
        for(size_t i=0;i<secondary.a.size();++i) {
            std::string path=secondary[i].str();Bytes bytes=v.read(path);J row=J::object();row["path"]=path;row["key"]=basename(path);row["bucket"]=(int)luaIndexBucket(path);
            row["exists"]=true;row["bytes"]=(int)bytes.size();row["sha256"]=hash(bytes);
            for(size_t m=0;m<v.mounts.a.size();++m) for(size_t r=0;r<v.mounts[m]["qualified_import_rows"].a.size();++r) {
                const J &source=v.mounts[m]["qualified_import_rows"][r];if(source["exists"].boolean() && source["evaluated_path"].str()==path) row["query_index"]=source["query_index"];
            }
            require(row.has("query_index"),"secondary query provenance absent");rows.add(row);std::string bucket=row["bucket"].dump();if(!buckets.has(bucket)) buckets[bucket]=J::array();buckets[bucket].add(row["key"]);
        }
        out["secondary_rows"]=rows;out["lua_count"]=(int)rows.a.size();out["same_bucket_groups"]=J::object();
        for(auto it=buckets.o.begin();it!=buckets.o.end();++it) if(it->second.a.size()>1) out["same_bucket_groups"][it->first]=it->second;return out;
    }
    out["matched_paths"]=J::array();out["opened_sources"]=J::array();out["secondary_matches"]=J::array();
    size_t ordinary=v.includeList.size()-secondary.a.size();
    for(size_t i=0;i<v.includeList.size();++i) {
        std::string path=v.includeList[i],native=path;std::replace(native.begin(),native.end(),'/','\\');
        p.global("__path",native);p.global("__pattern",in["pattern"]);if(!p.lua.evaluate(p.context,"return string.find(__path,__pattern)~=nil").boolean()) continue;
        out["matched_paths"].add(path);std::string source=v.includeSource(path);J row=J::object();row["path"]=source;row["sha256"]=hash(v.read(source));out["opened_sources"].add(row);
        if(i>=ordinary) out["secondary_matches"].add(path);if(!in["all"].boolean()) break;
    }
    out["match_count"]=(int)out["matched_paths"].a.size();return out;
}
}
