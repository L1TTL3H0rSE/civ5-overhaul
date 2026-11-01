// Test-only seam: run the real M2 contexts and three idle frames, then replace focus.
// Link every final client object except main.obj/m2.obj; this TU compiles m2.cpp.
#define c6FocusCheck c4lIdleConnectedCheck
#include "../src/m2.cpp"
#undef c6FocusCheck
namespace c3 {
struct C4lIdleDone {};
static std::string testOutput;
static std::string testBytes(const std::string &path) { Bytes b=readFile(path);return std::string(b.begin(),b.end()); }
static J testJson(const char *value,const char *error) { require(value!=NULL,error ? error : "core returned NULL");return parseJson(value); }
static J artifact(const std::string &path) {
    Bytes bytes=readFile(path);J row=J::object();row["path"]=path;row["bytes"]=(double)bytes.size();row["sha256"]=hash(bytes);return row;
}
static J semanticSnapshot(const std::string &path) {
    J value=jsonFile(path);
    // Exactly stand/snapdiff.py's three documented raw serialization noise paths.
    const char *noiseKeys[]={"state_hash_game","state_hash_teams","state_hash_players"};
    if(value.has("volatile")) for(const char *key:noiseKeys) value["volatile"].o.erase(key);
    return value;
}
void c4lIdleConnectedCheck(UI &ui,LuaHost &lua,Renderer &,C6Surface &) {
    J report=J::object();report["status"]="FAIL";report["scope"]="separate connected-client negative command after three real idle frames; focus replaced, no post-command world step";
    try {
        const J &config=ui.vfs.profile["core"];
        require(config["ui_idle_audit_deferred"].type==J::Bool && config["ui_idle_audit_query_observation"].boolean(),
                "connected fixture requires explicit boolean policy and observation=true");
        bool deferred=config["ui_idle_audit_deferred"].boolean();
        J coreReceipt=jsonFile("client/out/m2-core.json");
        require(coreReceipt["ui_idle_audit_deferred_before_load"].boolean()==deferred,"actual preload policy path differs from fixture");
        report["ui_idle_audit_deferred"]=deferred;
        report["preload_setter_succeeded"]=coreReceipt["ui_idle_audit_deferred_before_load"].boolean();
        report["phase"]="connected-negative-after-contexts-and-three-idle-frames";
        report["pair_gate"]="required: independently compare default/candidate delivered step4 outcome; not a hidden pre-query-state oracle";
        require(lua.providerState["synchronous_gameevents_bridge"].boolean() && !lua.contexts.empty(),"real C4l/context attachment missing");
        require(jsonFile("client/out/m2-render.json")["frames"].a.size()==3,"connected test did not follow three actual M2 frames");
        const J &rows=lua.effects["c4l_query_observation"]["rows"];std::set<std::string> census;
        for(const J &row:rows.a) if(row["phase"].str()=="after-idle-3" && row["kind"].str()=="census" && row["reason"].str()=="boundary") census.insert(row["event"].str());
        require(census.size()==9 && !lua.effects["c4l_query_observation"]["overflow"].boolean(),"complete post-idle query census missing");
        HMODULE module=GetModuleHandleA("civ5core64.dll");require(module!=NULL,"loaded core module missing");
        auto legal=(decltype(&civ5core_legal_commands))GetProcAddress(module,"civ5core_legal_commands");
        auto observe=(decltype(&civ5core_observe))GetProcAddress(module,"civ5core_observe");
        auto submit=(decltype(&civ5core_submit))GetProcAddress(module,"civ5core_submit");
        auto error=(decltype(&civ5core_last_error))GetProcAddress(module,"civ5core_last_error");
        require(legal && observe && submit && error,"connected rejection ABI unavailable");
        const char *raw=legal(lua.coreHandle);J beforeLegal=testJson(raw,raw ? NULL : error());
        raw=observe(lua.coreHandle);J beforeObservation=testJson(raw,raw ? NULL : error());
        require(beforeLegal["next_sequence"].num()==4 && beforeLegal["turn"].num()==129 && beforeLegal["player"].num()==0 &&
                beforeLegal["phase"].str()=="human_active", "connected fixture is not qualified T129 next-ID4");
        J offered;
        for(const J &row:beforeLegal["commands"].a) if(row["type"].str()=="production" || row["type"].str()=="train") {offered=row;break;}
        require(offered.type==J::Object,"actual offered production/train refusal prerequisite absent");
        std::istringstream input(offered["request"].str());std::vector<std::string> fields;std::string token;
        while(input>>token) fields.push_back(token);
        require(fields.size()==10 && fields[0]=="1" && fields[1]=="4","unexpected qualified command envelope");
        fields[7]=J(offered["x"].num()+1).dump();std::string request;
        for(size_t i=0;i<fields.size();++i) request+=(i ? " " : "")+fields[i];
        const std::string pre=testOutput+"/snap_pre_command_4.json",post=testOutput+"/snap_step_4.json";
        const char *newCheckpoints[]={"snap_pre_command_4.json","obs_pre_command_4_p0.json","observation_audit_pre_command_4.json","snap_step_4.json"};
        for(const char *name:newCheckpoints)
            require(GetFileAttributesW(wide(testOutput+"/"+name).c_str())==INVALID_FILE_ATTRIBUTES,"test checkpoint existed before command");
        std::string requests=testBytes(testOutput+"/core_requests.jsonl"),executions=testBytes(testOutput+"/commands.jsonl");
        size_t issues=ui.missing.a.size();require(lua.coreFailure.empty() && !lua.providerState["command_inflight"].boolean(),"fixture core not idle/healthy");
        report["before_legal"]=beforeLegal;report["before_observation"]=beforeObservation;report["offered"]=offered;report["request"]=request;
        c4lQueryCensus(lua,"before-connected-precommand");
        // Explicit negative ABI stimulus: ordinary client preflight only accepts offered tuples.
        svDiskGate("C4l connected rejection audit");lua.providerState["command_inflight"]=true;
        raw=submit(lua.coreHandle,request.c_str());std::string replyText=raw ? raw : error();
        lua.providerState["command_inflight"]=false;
        require(raw!=NULL,replyText);J reply=parseJson(replyText);report["reply"]=reply;
        c4lQueryCensus(lua,"after-connected-rejection");
        require(reply["status"].str()=="rejected" && reply["id"].num()==4 && reply["snapshot"].str()=="snap_step_4.json" &&
                reply["error"].str().find("coordinates mismatch")!=std::string::npos,"unexpected connected semantic rejection");
        require(lua.coreFailure.empty() && ui.missing.a.size()==issues,"connected command introduced a Lua/UI failure");
        if(deferred) {
            require(semanticSnapshot(pre).dump()==semanticSnapshot(post).dump(),"connected rejection changed full snapshot projection");
            require(testBytes(testOutput+"/obs_pre_command_4_p0.json")==testBytes(testOutput+"/obs_step_4_p0.json"),"connected rejection changed observation bytes");
            report["pre_post_preserved"]=true;
        } else {
            const char *defaultAbsent[]={"snap_pre_command_4.json","obs_pre_command_4_p0.json","observation_audit_pre_command_4.json"};
            for(const char *name:defaultAbsent)
                require(GetFileAttributesW(wide(testOutput+"/"+name).c_str())==INVALID_FILE_ATTRIBUTES,"default unexpectedly wrote a pre-command checkpoint");
            report["pre_command_4_absent"]=true;
        }
        require(testBytes(testOutput+"/commands.jsonl")==executions,"semantic rejection reached actual command execution journal");
        std::string afterRequests=testBytes(testOutput+"/core_requests.jsonl");
        require(afterRequests.compare(0,requests.size(),requests)==0,"request journal prefix changed");
        std::istringstream tail(afterRequests.substr(requests.size()));std::string line,extra;
        require((bool)std::getline(tail,line) && !std::getline(tail,extra),"connected rejection did not append exactly one request");
        J row=parseJson(line);require(row["request"].str()==request && row["reply"].dump()==reply.dump(),"request audit mismatch");
        raw=observe(lua.coreHandle);report["after_observation"]=testJson(raw,raw ? NULL : error());
        raw=legal(lua.coreHandle);J afterLegal=testJson(raw,raw ? NULL : error());report["after_legal"]=afterLegal;
        require(report["after_observation"].dump()==beforeObservation.dump(),"connected rejection changed live observation");
        require(afterLegal["next_sequence"].num()==5,"rejection did not consume exactly one ID");
        // Only the expected consumed ID differs; retain both original live responses above.
        afterLegal["next_sequence"]=4;
        for(J &command:afterLegal["commands"].a) {
            std::string value=command["request"].str();require(value.substr(0,4)=="1 5 ","unexpected post-rejection envelope");
            command["request"]="1 4 "+value.substr(4);
        }
        require(afterLegal.dump()==beforeLegal.dump(),"connected rejection changed legal offers beyond consumed ID");
        c4lQueryCensus(lua,"connected-proof-complete");
        require(!lua.effects["c4l_query_observation"]["overflow"].boolean(),"query observation overflow prevents acceptance");
        require(lua.coreFailure.empty() && ui.missing.a.size()==issues,"proof reads introduced a Lua/UI failure");
        report["artifacts"]=J::array();
        const char *artifactNames[]={"snap_pre_command_4.json","obs_pre_command_4_p0.json","observation_audit_pre_command_4.json",
                                     "snap_step_4.json","obs_step_4_p0.json","observation_audit_step_4.json","commands.jsonl","core_requests.jsonl"};
        for(const char *name:artifactNames) {
            if(!deferred && std::string(name).find("pre_command_4")!=std::string::npos) continue;
            if(std::string(name).find(".jsonl")==std::string::npos) jsonFile(testOutput+"/"+name);
            report["artifacts"].add(artifact(testOutput+"/"+name));
        }
        report["query_observation"]=lua.effects["c4l_query_observation"];
        report["status"]="PROOF COMPLETE; close pending";
        writeJson("client/out/c4l-idle-connected.json",report);
    } catch(const std::exception &e) {
        report["error"]=e.what();report["query_observation"]=lua.effects["c4l_query_observation"];
        writeJson("client/out/c4l-idle-connected.json",report);throw;
    }
    // runM2's existing catch writes diagnostics; LuaHost/Core unwind in their normal ownership order.
    throw C4lIdleDone();
}
}
int main(int argc,char **argv) {
    try {
        c3::require(argc==7,"profile, install, mods, save, fresh core output, qualified surface directory required");
        c3::testOutput=argv[5];std::map<std::string,std::string> args;
        args["--m2"]=args["--m2-resume"]=args["--c6-focus-check"]="1";
        args["--install"]=argv[2];args["--mods"]=argv[3];args["--save"]=argv[4];args["--core-output"]=argv[5];args["--c6-surface-snapshot"]=argv[6];
        c3::runM2(args,c3::jsonFile(argv[1]),c3::Vec(1914,1051));
        throw std::runtime_error("connected test seam was not reached");
    } catch(const c3::C4lIdleDone &) {
        try {
            c3::J core=c3::jsonFile("client/out/m2-core.json"),report=c3::jsonFile("client/out/c4l-idle-connected.json");
            c3::require(core["close_success"].boolean(),"connected fixture core close failed");
            c3::require(core["save_before"].str()==core["save_after"].str(),"source save changed during load");
            report["save_after_test"]=c3::hash(c3::readFile(argv[4]));
            c3::require(report["save_after_test"].str()==core["save_before"].str(),"source save changed during connected fixture");
            report["close_success"]=true;report["core_receipt"]=c3::artifact("client/out/m2-core.json");report["status"]="PASS";
            c3::writeJson("client/out/c4l-idle-connected.json",report);
            puts("PASS connected-client rejection; actual focus not run");return 0;
        } catch(const std::exception &e) {fprintf(stderr,"FAIL %s\n",e.what());return 1;}
    } catch(const std::exception &e) {fprintf(stderr,"FAIL %s\n",e.what());return 1;}
}
