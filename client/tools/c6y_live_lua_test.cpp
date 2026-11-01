// Test-only seam: keep production load/resume/binding intact, replace the next trace-start call.
// Link every final client object except main.obj and m2.obj; this TU compiles the latter's source.
#define startCoreTrace c6yLiveStimulus
#include "../src/m2.cpp"
#undef startCoreTrace
namespace c3 {
struct C6yLiveDone {};
static int c6yCallCount(const LuaHost &lua,const char *status) {
    int count=0;const J &calls=lua.effects["c6k_height_calls"];
    for(auto it=calls.o.begin();it!=calls.o.end();++it) if(it->second["status"].str()==status) count+=(int)it->second["count"].num();
    return count;
}
static J c6yLiveCall(LuaHost &lua,Node *context,const std::string &source,bool measured,int expectedReads=1,bool staticRefusal=false) {
    int positive=c6yCallCount(lua,"MEASURED-SNAPSHOT"),negative=c6yCallCount(lua,"UNRESOLVED-Z");
    double reads=lua.effects["c6k_height_phase_reads"]["count"].num();
    J previous=lua.effects["c6k_height_calls"];
    J result=lua.evaluate(context,source);
    require(c6yCallCount(lua,"MEASURED-SNAPSHOT")==positive+(measured ? 1 : 0) &&
            c6yCallCount(lua,"UNRESOLVED-Z")==negative+(measured ? 0 : 1),"C6y per-stimulus measured dispatch status differs");
    require(lua.effects["c6k_height_phase_reads"]["count"].num()-reads==expectedReads,"C6y actual phase reader count differs");
    const J &calls=lua.effects["c6k_height_calls"];
    for(auto i=calls.o.begin();i!=calls.o.end();++i) if(i->second["count"].num()>previous[i->first]["count"].num()) {
        require(i->second["phase_not_read"].boolean()==staticRefusal,"C6y static refusal witness differs");
        if(staticRefusal) require(i->second["reason"].str().find("C6k static refusal: ")==0,"C6y static refusal reason missing");
    }
    return result;
}
static void c6yRecordedFailureCall(LuaHost &lua,Node *context,const std::string &source) {
    lua_State *L=lua.contexts[context].thread;int base=lua_gettop(L);
    std::string savedFailure=lua.coreFailure;require(savedFailure.empty(),"C6y fixture entered with a real core failure");
    int positive=c6yCallCount(lua,"MEASURED-SNAPSHOT"),negative=c6yCallCount(lua,"UNRESOLVED-Z");
    double reads=lua.effects["c6k_height_phase_reads"]["count"].num();J previous=lua.effects["c6k_height_calls"];
    try {
        lua.coreFailure="synthetic recorded failure";bool rejected=false;
        try {lua.evaluate(context,"local ok,z=pcall(function() "+source+" end); return {ok,z}");}
        catch(const std::exception &e) {
            if(std::string(e.what())!="synthetic recorded failure") throw;
            // evaluate checks coreFailure before cleaning its pcall result. Inspect the actual result, including Lua errors.
            require(lua_gettop(L)==base+1 && lua_type(L,-1)==LUA_TTABLE,"C6y guarded pcall result missing");
            lua_rawgeti(L,-1,1);require(lua_type(L,-1)==LUA_TBOOLEAN && lua_toboolean(L,-1),"C6y unexpected guarded Lua error");lua_pop(L,1);
            lua_rawgeti(L,-1,2);require(lua_type(L,-1)==LUA_TNUMBER,"C6y guarded pcall did not return a numeric Z");
            double z=lua_tonumber(L,-1);require(z!=z,"C6y recorded failure exposed finite height");rejected=true;
        }
        require(rejected,"C6y evaluate accepted a recorded core failure");
    } catch(...) {lua_settop(L,base);lua.coreFailure=savedFailure;throw;}
    lua_settop(L,base);lua.coreFailure=savedFailure;
    require(c6yCallCount(lua,"MEASURED-SNAPSHOT")==positive && c6yCallCount(lua,"UNRESOLVED-Z")==negative+1 &&
        lua.effects["c6k_height_phase_reads"]["count"].num()==reads,"C6y recorded failure queried phase or exposed height");
    const J &calls=lua.effects["c6k_height_calls"];
    for(auto i=calls.o.begin();i!=calls.o.end();++i) if(i->second["count"].num()>previous[i->first]["count"].num())
        require(i->second["reason"].str()=="C6k qualified static capture absent" && !i->second.has("phase_not_read"),"C6y recorded failure bypassed the outer guard");
}
void c6yLiveStimulus(LuaHost &lua) {
    require(lua.providerState["c6k_height"]["status"].str()=="MEASURED-SNAPSHOT","C6y real loaded binding absent");
    HMODULE library=GetModuleHandleA("civ5core64.dll");
    auto observe=(decltype(&civ5core_observe))GetProcAddress(library,"civ5core_observe");
    auto legal=(decltype(&civ5core_legal_commands))GetProcAddress(library,"civ5core_legal_commands");
    require(observe && legal,"C6y public audit readers absent");
    J before=J::object();before["observation"]=parseJson(observe(lua.coreHandle));before["legal"]=parseJson(legal(lua.coreHandle));before["plots"]=svPlotSnapshot(lua);
    J binding=lua.providerState["c6k_height"];
    C6MeasuredSnapshot table;require(table.load(jsonFile("client/spec/c6k-height-table.json")),table.diagnostic);
    J expected=table.grid(65,40,binding,before["legal"]);require(expected.a.size()==4,"C6y visible stimulus point unavailable");
    lua.ui.bootstrapTooltips(); // The original support context must precede CL4 registration of any other context.
    Node *context=lua.ui.create(parseXml("<Context><WorldAnchor ID='Anchor'/></Context>"),NULL,NULL,"C6y-explicit-live-stimulus");
    lua.environment(context);Node *anchor=context->controls["Anchor"];
    J report=J::object();report["rows"]=J::array();report["binding"]=lua.effects["c6k_height_binding"];
    const char *sources[]={
        "local x,y,z,w=GridToWorld(65,40); return {x,y,z,w}",
        "local p=HexToWorld({x=45,y=40,z=-85}); return {p.x,p.y,p.z,p.w}",
        "local x,y,z,w=GridToWorld(65.000000001,40); return {x,y,z,w}",
        "local p=HexToWorld({x=45.000000001,y=40,z=-85.000000001}); return p.z",
        "local p=HexToWorld({x='45',y=40,z=-85}); return p.z",
        "local x,y,z=GridToWorld(0,0); return z"};
    for(int i=0;i<6;++i) {
        J result=c6yLiveCall(lua,context,sources[i],i<3,i<3 ? 1 : 0,i>=3);
        require(i<3 ? result.dump()==expected.dump() : result.str()=="UNRESOLVED-Z","C6y live Lua tuple/refusal differs");
        J row=J::object();row["source"]=sources[i];row["result"]=result;row["measured_dispatch_delta"]=i<3 ? 1 : 0;row["unresolved_dispatch_delta"]=i<3 ? 0 : 1;report["rows"].add(row);
    }
    c6yLiveCall(lua,context,"Controls.Anchor:SetHexPosition(65,40); return nil",true);
    J expectedPosition=expected;expectedPosition.a.resize(3);
    require(anchor->worldAnchor["world_position"].dump()==expectedPosition.dump(),"C6y live SetHexPosition tuple differs");
    require(!anchor->worldAnchor["qualified"].boolean(),"C6y SetHexPosition invented projection");
    J row=J::object();row["source"]="Controls.Anchor:SetHexPosition(65,40)";row["result"]=anchor->worldAnchor;row["measured_dispatch_delta"]=1;report["rows"].add(row);
    c6yLiveCall(lua,context,"Controls.Anchor:SetHexPosition(0,0); return nil",false,0,true);
    require(anchor->worldAnchor["unresolved_z"].boolean() && !anchor->worldAnchor["qualified"].boolean(),"C6y live hidden anchor exposed");
    row=J::object();row["source"]="Controls.Anchor:SetHexPosition(0,0)";row["result"]=anchor->worldAnchor;row["unresolved_dispatch_delta"]=1;report["rows"].add(row);
    c6yLiveCall(lua,context,"Controls.Anchor:SetHexPosition(65,40); return nil",true);
    require(anchor->worldAnchor["world_position"].dump()==expectedPosition.dump() &&
            !anchor->worldAnchor.has("unresolved_z") && !anchor->renderObservation.has("unresolved_z"),"C6y measured anchor retained hidden-point state");
    require(!anchor->worldAnchor["qualified"].boolean(),"C6y restored anchor invented projection");
    row=J::object();row["source"]="same hidden Anchor then Controls.Anchor:SetHexPosition(65,40)";row["result"]=anchor->worldAnchor;
    row["render_observation"]=anchor->renderObservation;row["measured_dispatch_delta"]=1;report["rows"].add(row);
    const char *flags[]={"command_inflight","m3_response_inflight","m3_choice_inflight","command_input","cl5_commands","core_failure","stale_binding"};
    for(int i=0;i<7;++i) {
        if(i==5) {
            c6yRecordedFailureCall(lua,context,"local x,y,z=GridToWorld(65,40); return z");
            c6yRecordedFailureCall(lua,context,"local x,y,z=GridToWorld(0,0); return z");
            row=J::object();row["synthetic_guard"]=flags[i];row["evaluate_exception"]="synthetic recorded failure";
            row["actual_stack_results"]="visible and hidden numeric NaN Z";row["unresolved_dispatch_delta"]=2;report["rows"].add(row);continue;
        }
        J saved=lua.providerState[flags[i]];
        if(i<3) lua.providerState[flags[i]]=true;
        if(i==3) lua.providerState[flags[i]]="synthetic test input";
        J commands=lua.effects["cl5_commands"];std::string failure=lua.coreFailure;
        if(i==4) {lua.effects["cl5_commands"]=J::array();lua.effects["cl5_commands"].add("synthetic prior command");}
        if(i==6) lua.providerState["c6k_height"]["legal"]["next_sequence"]=5;
        J value=c6yLiveCall(lua,context,"local x,y,z=GridToWorld(65,40); return z",false,i==6 ? 1 : 0);
        J hiddenResult=c6yLiveCall(lua,context,"local x,y,z=GridToWorld(0,0); return z",false,i==6 ? 1 : 0);
        require(value.str()=="UNRESOLVED-Z","C6y live-core synthetic guard exposed height");
        row=J::object();row["synthetic_guard"]=flags[i];row["result"]=value;row["hidden_result"]=hiddenResult;row["unresolved_dispatch_delta"]=2;report["rows"].add(row);
        lua.providerState[flags[i]]=saved;lua.providerState["c6k_height"]=binding;
        lua.effects["cl5_commands"]=commands;lua.coreFailure=failure;
    }
    civ5core_handle savedHandle=lua.coreHandle;lua.coreHandle=0;
    try {c6yLiveCall(lua,context,"local x,y,z=GridToWorld(0,0); return z",false,0);} catch(...) {lua.coreHandle=savedHandle;throw;}
    lua.coreHandle=savedHandle;
    lua.providerState["c6k_height"]["visible"]="0";
    c6yLiveCall(lua,context,"local x,y,z=GridToWorld(0,0); return z",false,1);
    lua.providerState["c6k_height"]=binding;
    // A mismatching complete legal envelope does not become a phase witness on the hidden path.
    const char *hiddenSource="local x,y,z,w=GridToWorld(0,0); assert(z~=z and w==1); return {x,y,w}";
    J hiddenValue=c6yLiveCall(lua,context,hiddenSource,false,0,true);
    J fallback=c6WorldTuple(lua.providerState["world_basis"],c6Cube(0,0),lua.providerState["world_terrain"]);
    require(hiddenValue.dump()==numbers(fallback[0].num(),fallback[1].num(),fallback[3].num()).dump(),"C6y static refusal changed fallback XY/W");
    lua.providerState["c6k_height"]["legal"]["synthetic_stale_field"]=true;
    require(c6yLiveCall(lua,context,hiddenSource,false,0,true).dump()==hiddenValue.dump(),"C6y stale hidden fallback changed");
    c6yLiveCall(lua,context,"Controls.Anchor:SetHexPosition(65,40); return nil",false,1);
    require(anchor->worldAnchor["unresolved_z"].boolean(),"C6y stale visible anchor not suppressed");
    lua.providerState["c6k_height"]=binding;
    c6yLiveCall(lua,context,"Controls.Anchor:SetHexPosition(65,40); return nil",true,1);
    require(!anchor->worldAnchor.has("unresolved_z"),"C6y stale anchor did not recover");
    require(c6yLiveCall(lua,context,sources[0],true).dump()==expected.dump(),"C6y restored qualified live tuple differs");
    J after=J::object();after["observation"]=parseJson(observe(lua.coreHandle));after["legal"]=parseJson(legal(lua.coreHandle));after["plots"]=svPlotSnapshot(lua);
    require(before.dump()==after.dump(),"C6y read-only Lua stimuli changed core observation/legal/plots");
    report["read_only_state_unchanged"]=true;report["before"]=before;report["after"]=after;
    report["measured_calls"]=lua.effects["c6k_height_calls"];report["phase_reads"]=lua.effects["c6k_height_phase_reads"];
    report["status"]="PASS";report["cases"]=(int)report["rows"].a.size();
    report["scope"]="explicit Lua stimuli on actual qualified core; synthetic local guards; no ordinary UI flow, later core phase or visual placement claim";
    writeText("client/out/c6y-live-lua.json",report.dump()+"\n");
    lua.ui.destroy(context);
    lua.ui.destroy(lua.ui.tooltipContext);
    throw C6yLiveDone();
}
}
int main(int argc,char **argv) {
    try {
        c3::require(argc==6,"profile, install, mods, save and fresh core output required");
        std::map<std::string,std::string> args;
        args["--m2"]=args["--m2-resume"]="";args["--install"]=argv[2];args["--mods"]=argv[3];args["--save"]=argv[4];args["--core-output"]=argv[5];
        c3::runM2(args,c3::jsonFile(argv[1]),c3::Vec(3834,2120));
        throw std::runtime_error("C6y test seam was not reached");
    } catch(const c3::C6yLiveDone &) { puts("PASS C6y live qualified Lua stimuli; core state unchanged");return 0; }
      catch(const std::exception &e) { fprintf(stderr,"FAIL %s\n",e.what());return 1; }
}
