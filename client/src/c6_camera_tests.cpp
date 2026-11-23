#include "c6_camera.h"
#include "c5t_world.h"
#include "c6_world.h"
#include "lua_host.h"
#include "play3d.h"
#include "m3.h"
namespace c3 {
namespace {
int rejectedPlotGetterCalls=0;
int rejectedPlotGetter(lua_State *L) {++rejectedPlotGetterCalls;lua_pushinteger(L,0);return 1;}
void largeLuaEventTraceSelfTest(LuaHost &host) {
    UI &ui=host.ui;
    Node *producer=ui.create(parseXml("<Context ID='TraceProducer'/>"),ui.root,ui.root,"TraceProducer");
    Node *consumer=ui.create(parseXml("<Context ID='TraceConsumer'/>"),ui.root,ui.root,"TraceConsumer");
    host.evaluate(consumer,
        "ContextPtr.deliveries=0;ContextPtr.listener=function(plots,identity) "
        "assert(rawequal(plots,identity) and plots[0]==true and plots[19587]==true and plots[1000000]==true);"
        "local count=0;for k,v in pairs(plots) do assert(type(k)=='number' and v==true);count=count+1 end;"
        "assert(count==19589);ContextPtr.deliveries=ContextPtr.deliveries+1 end;"
        "LuaEvents.C6LargeTraceFixture.Add(ContextPtr.listener);return nil");
    host.evaluate(producer,
        "ContextPtr.plots={};for i=0,19587 do ContextPtr.plots[i]=true end;ContextPtr.plots[1000000]=true;"
        "ContextPtr.ticks=0;ContextPtr.busy=false;ContextPtr:SetUpdate(function() "
        "if ContextPtr.busy then return end;ContextPtr.busy=true;"
        "local ok,err=pcall(function() LuaEvents.C6LargeTraceFixture(ContextPtr.plots,ContextPtr.plots) end);"
        "assert(ok,err);ContextPtr.busy=false;ContextPtr.ticks=ContextPtr.ticks+1 end);return nil");
    lua_State *L=host.contexts[producer].thread;int top=lua_gettop(L);
    lua_getglobal(L,"ContextPtr");lua_getfield(L,-1,"plots");int tableTop=lua_gettop(L);
    J diagnostic=host.typed(L,-1)["value"];
    require(diagnostic["lua_objlen"].num()>16384 && diagnostic["trace_omitted"].str()=="array exceeds 16384 entries" &&
        lua_gettop(L)==tableTop,"large diagnostic is explicit and preserves the actual Lua stack");
    lua_newtable(L);lua_pushvalue(L,-2);lua_setfield(L,-2,"plots");
    require(host.typed(L,-1)["value"]["plots"].dump()==diagnostic.dump() && lua_gettop(L)==tableTop+1,
        "nested large diagnostic preserves its omission marker and the actual Lua stack");
    lua_pop(L,1);
    bool refused=false;try {host.get(L,-1);} catch(const std::exception &e) {refused=std::string(e.what())=="Lua trace table too large";}
    require(refused && lua_gettop(L)==tableTop,"functional Lua-to-JSON conversion retains its original size guard");
    lua_settop(L,top);
    size_t before=host.calls.a.size(),events=host.effects["events"].a.size();
    ui.tick(producer,.1);ui.tick(producer,.1);
    for(size_t i=before;i<host.calls.a.size();++i)
        require(host.calls[i].has("exit_sequence") && host.calls[i]["diagnostic"].type==J::Null &&
            (host.calls[i]["api"].str()!="Lua.callback" || host.calls[i]["completed"].boolean()),
            "large LuaEvents provider and callback traces finish without errors");
    require(host.effects["events"].a.size()==events+2 &&
        host.effects["events"][events]["args"][0].dump()==diagnostic.dump() &&
        host.evaluate(producer,"return ContextPtr.ticks==2 and not ContextPtr.busy").boolean() &&
        host.evaluate(consumer,"return ContextPtr.deliveries==2").boolean() && lua_gettop(L)==top,
        "large raw LuaEvents table survives two timer-style pcall updates across contexts");
    lua_newtable(L);lua_pushinteger(L,7);lua_rawseti(L,-2,1);
    require(host.typed(L,-1)["value"].dump()=="[7]" && host.get(L,-1).dump()=="[7]",
        "small diagnostic and functional array representations stay unchanged");
    lua_settop(L,top);
    host.evaluate(consumer,"LuaEvents.C6LargeTraceFixture.Remove(ContextPtr.listener);return nil");
    ui.destroy(producer);ui.destroy(consumer);
}
struct ChoiceFocusFixture {LuaHost *host;int getters,maps;bool failGetter,failMap,foreign;};
int choicePlotGetter(lua_State *L) {
    ChoiceFocusFixture &f=*(ChoiceFocusFixture *)lua_touserdata(L,lua_upvalueindex(1));++f.getters;
    if(f.host->providerState["m3_choice_inflight"].boolean()) return luaL_error(L,"fixture getter inside native choice");
    if(f.failGetter) return luaL_error(L,"fixture Plot getter refusal");
    lua_pushinteger(L,lua_tointeger(L,lua_upvalueindex(2)));return 1;
}
int choiceMapPlot(lua_State *L) {
    ChoiceFocusFixture &f=*(ChoiceFocusFixture *)lua_touserdata(L,lua_upvalueindex(1));++f.maps;
    if(f.host->providerState["m3_choice_inflight"].boolean()) return luaL_error(L,"fixture Map.GetPlot inside native choice");
    if(f.failMap) return luaL_error(L,"fixture native Map.GetPlot refusal");
    if(lua_tonumber(L,1)!=2 || lua_tonumber(L,2)!=1) return luaL_error(L,"fixture wrong map coordinates");
    if(f.foreign) {lua_newtable(L);return 1;}
    lua_getglobal(L,"LuaTypes");lua_getfield(L,-1,"Plot");lua_getfield(L,-1,"__instances");
    lua_pushlightuserdata(L,&f);lua_rawget(L,-2);return 1;
}
void choiceFocusSelfTest() {
    // Synthetic C providers exercise the actual camera entry/lifetime boundary, not native production acceptance.
    Vfs v("","","client/spec");UI ui(v,1280,720,1,false);LuaHost host(ui);Play3D surface;surface.viewport=Vec(1280,720);
    Node *root=ui.create(parseXml("<Context ID='ChoiceCamera'><WorldAnchor ID='Anchor'/></Context>"));
    J snapshot=parseJson("{\"width\":3,\"height\":3,\"wrap_x\":false,\"wrap_y\":false,\"active_player\":0,\"team\":0,\"turn\":1,\"type_ids\":{\"TERRAIN_GRASS\":0},\"plots\":[]}");
    for(int y=0;y<3;++y) for(int x=0;x<3;++x) {
        J p=J::object();p["index"]=y*3+x;p["x"]=x;p["y"]=y;p["visible"]=true;p["revealed"]=true;
        p["terrain"]=0;p["plot_type"]=2;p["units"]=J::array();snapshot["plots"].add(p);
    }
    surface.prepare(snapshot,c6WorldBasis(3,3,false));host.providerState["loaded_state"]["render_mode"]=1;
    host.providerState["native_ui"]["num_pointers"]=0;surface.publish(host);
    J anchorPoint=surface.world(c6Cube(2,1));
    root->controls["Anchor"]->worldAnchor["world_position"]=numbers(anchorPoint[0].num(),anchorPoint[1].num(),anchorPoint[2].num());surface.publish(host);
    host.providerState["m3_pending"]=true;host.providerState["m3_decision_kind"]="mandatory_choice";
    host.providerState["command_input"]=J::object(); // The accepted owner's input still exists at the returned boundary.
    ChoiceFocusFixture f={&host,0,0,false,false,false};lua_State *L=host.state;
    lua_newtable(L);int type=lua_gettop(L);
    for(int axis=0;axis<2;++axis) {
        lua_pushlightuserdata(L,&f);lua_pushinteger(L,axis?1:2);lua_pushcclosure(L,choicePlotGetter,2);
        lua_setfield(L,type,axis?"GetY":"GetX");
    }
    lua_newtable(L);lua_newtable(L);lua_pushliteral(L,"v");lua_setfield(L,-2,"__mode");lua_setmetatable(L,-2);
    lua_setfield(L,type,"__instances");lua_newtable(L);lua_pushvalue(L,type);lua_setfield(L,-2,"Plot");lua_setglobal(L,"LuaTypes");lua_pop(L,1);
    lua_newtable(L);lua_pushlightuserdata(L,&f);lua_pushcclosure(L,choiceMapPlot,1);lua_setfield(L,-2,"GetPlot");lua_setglobal(L,"Map");
    auto plot=[&](lua_State *T) {
        lua_newtable(T);lua_pushlightuserdata(T,&f);lua_setfield(T,1,"__instance");
        lua_getglobal(T,"LuaTypes");lua_getfield(T,-1,"Plot");lua_pushvalue(T,-1);lua_setmetatable(T,1);
        lua_getfield(T,-1,"__instances");lua_pushlightuserdata(T,&f);lua_pushvalue(T,1);lua_rawset(T,-3);lua_settop(T,1);
    };
    auto stage=[&](int mode) {
        lua_State *T=lua_newthread(L);plot(T);lua_pushinteger(T,mode);
        host.providerState["m3_choice_inflight"]=true;
        try {c6LookAt(host,T);} catch(...) {host.providerState["m3_choice_inflight"]=false;lua_pop(L,1);throw;}
        host.providerState["m3_choice_inflight"]=false;lua_settop(T,0);lua_pop(L,1);
        lua_gc(L,LUA_GCCOLLECT,0);
    };
    auto released=[&]() {
        lua_gc(L,LUA_GCCOLLECT,0);lua_getglobal(L,"LuaTypes");lua_getfield(L,-1,"Plot");lua_getfield(L,-1,"__instances");
        lua_pushlightuserdata(L,&f);lua_rawget(L,-2);bool gone=lua_isnil(L,-1)!=0;lua_pop(L,4);return gone;
    };
    J acceptedReply=parseJson("{\"status\":\"ok\",\"choice_commands\":[{\"request\":\"production fixture\",\"reply\":{\"status\":\"ok\"}}],\"unsubmitted\":0}");
    require(m3ChoiceResponseAccepted(acceptedReply),"complete native choice envelope admits deferred presentation");
    std::string before=surface.camera.dump();double zoom=surface.zoom;
    J anchorBefore=root->controls["Anchor"]->worldAnchor["screen_position"];
    stage(2);require(f.getters==0 && f.maps==0 && surface.camera.dump()==before && host.choiceCameraRequests.size()==1,
        "CityView mode2 stages without native reads, camera movement, anchors or picking changes inside choice");
    c6FinishChoiceFocus(host,acceptedReply);
    require(f.getters==2 && f.maps==1 && host.choiceCameraRequests.empty() && surface.zoom==zoom && surface.camera.dump()!=before &&
        host.providerState["world_anchor_3d_projection"].dump()==surface.camera.dump() &&
        root->controls["Anchor"]->worldAnchor["screen_position"].dump()!=anchorBefore.dump() &&
        surface.pick(surface.screen(2,1))["plot"].dump()=="[2,1]" && released(),
        "successful choice revalidates retained Plot/thread, applies own mode2 focus and shares projection with anchors/picking");
    before=surface.camera.dump();int reads=f.getters+f.maps;
    stage(2);c6FinishChoiceFocus(host,J());
    require(host.choiceCameraRequests.empty() && f.getters+f.maps==reads && surface.camera.dump()==before && released(),
        "rejected or failed native response releases focus without reads or visual effects");
    c6FinishChoiceFocus(host,acceptedReply);require(surface.camera.dump()==before,"rejected focus cannot replay in a later successful response");
    // Exercise the same parsed native envelope -> classifier -> camera completion path used by m3ChoiceCallback.
    const char *rejectedReplies[]={
        "null",
        "{\"status\":\"refused\",\"error\":\"native refusal fixture\",\"choice_commands\":[{\"request\":\"production fixture\",\"reply\":{\"status\":\"refused\",\"error\":\"native refusal fixture\"}}],\"unsubmitted\":0}",
        "{\"status\":\"refused\",\"choice_commands\":[{\"request\":\"accepted first\",\"reply\":{\"status\":\"ok\"}},{\"request\":\"refused second\",\"reply\":{\"status\":\"refused\",\"error\":\"second native refusal fixture\"}}],\"unsubmitted\":1}",
        "{\"status\":\"ok\",\"choice_commands\":[{\"request\":\"accepted first\",\"reply\":{\"status\":\"ok\"}}],\"unsubmitted\":1}",
        "{\"status\":\"ok\",\"choice_commands\":[{\"request\":\"production fixture\",\"reply\":{\"status\":\"ok\"}},{\"request\":\"UI.SelectCity 2\",\"reply\":{\"status\":\"refused\",\"error\":\"city absent\"}}],\"unsubmitted\":0}",
        "{\"status\":\"ok\",\"choice_commands\":[{\"request\":\"annex fixture\",\"reply\":{\"status\":\"ok\"}},{\"request\":\"City.ChooseProduction 2\",\"reply\":{\"status\":\"refused\"}}],\"unsubmitted\":0}",
        "{\"status\":\"failed\",\"choice_commands\":[{\"request\":\"production fixture\",\"reply\":{\"status\":\"failed\"}}],\"unsubmitted\":0}",
        "{\"status\":\"ok\",\"choice_commands\":[],\"unsubmitted\":0}",
        "{\"status\":\"ok\",\"choice_commands\":[{\"request\":\"production fixture\",\"reply\":{\"status\":\"ok\"}}],\"unsubmitted\":false}",
        "{\"status\":\"ok\",\"choice_commands\":[{\"request\":\"production fixture\"}],\"unsubmitted\":0}",
        "{\"status\":\"ok\"}"
    };
    for(size_t i=0;i<sizeof(rejectedReplies)/sizeof(*rejectedReplies);++i) {
        J reply=parseJson(rejectedReplies[i]);std::string retained=reply.dump();stage(2);reads=f.getters+f.maps;
        require(!m3ChoiceResponseAccepted(reply),"transport failure, native refusal and incomplete/tail-refused replies are not accepted choices");
        c6FinishChoiceFocus(host,reply);
        require(host.choiceCameraRequests.empty() && f.getters+f.maps==reads && surface.camera.dump()==before && released() && reply.dump()==retained,
            "native envelope refusal discards focus without reads/motion and preserves accepted command/error evidence unchanged");
        c6FinishChoiceFocus(host,acceptedReply);require(f.getters+f.maps==reads && surface.camera.dump()==before,
            "a non-null refused or partial response cannot leak camera work into a later accepted response");
    }
    J acceptedTail=parseJson("{\"status\":\"ok\",\"choice_commands\":[{\"request\":\"production fixture\",\"reply\":{\"status\":\"ok\"}},{\"request\":\"UI.SelectCity 2\",\"reply\":{\"status\":\"ok\"}},{\"request\":\"City.ChooseProduction 2\",\"reply\":{\"status\":\"ok\"}}],\"unsubmitted\":0}");
    stage(2);reads=f.getters+f.maps;require(m3ChoiceResponseAccepted(acceptedTail),"fully accepted native tails remain admissible");
    c6FinishChoiceFocus(host,acceptedTail);
    require(f.getters+f.maps==reads+3 && host.choiceCameraRequests.empty() && released(),"complete native sequence delivers retained camera work once");
    before=surface.camera.dump();
    for(int error=0;error<3;++error) {
        stage(2);f.failGetter=error==0;f.failMap=error==1;f.foreign=error==2;
        std::string message;try {c6FinishChoiceFocus(host,acceptedReply);} catch(const std::exception &e) {message=e.what();}
        const char *expected[]={"fixture Plot getter refusal","fixture native Map.GetPlot refusal","Plot is not current map identity"};
        require(message.find(expected[error])!=std::string::npos && host.choiceCameraRequests.empty() &&
            surface.camera.dump()==before && released(),"deferred validation keeps native errors distinct from map identity refusal and releases all roots");
        f.failGetter=f.failMap=f.foreign=false;
    }
    stage(2);reads=f.getters+f.maps;
    lua_rawgeti(L,LUA_REGISTRYINDEX,host.choiceCameraRequests[0]);lua_rawgeti(L,-1,1);
    lua_pushnil(L);lua_setmetatable(L,-2);lua_pop(L,2);
    bool stale=false;try {c6FinishChoiceFocus(host,acceptedReply);} catch(const std::exception &e) {stale=std::string(e.what()).find("metatable absent")!=std::string::npos;}
    require(stale && f.getters+f.maps==reads && host.choiceCameraRequests.empty() && surface.camera.dump()==before && released(),
        "deferred Plot wrapper is revalidated before native getters even after successful staging");
    const char *busy[]={"command_inflight","m3_response_inflight","m3_choice_inflight","cl22_reply_window"};
    for(int i=0;i<7;++i) {
        stage(2);reads=f.getters+f.maps;
        if(i<4) host.providerState[busy[i]]=true;
        else if(i==4) host.callbackThread=L;
        else if(i==5) host.coreFailure="fixture core failure";
        else host.providerState["m3_decision_kind"]="diplomacy";
        bool refused=false;try {c6FinishChoiceFocus(host,acceptedReply);} catch(const std::exception &) {refused=true;}
        require(refused && host.choiceCameraRequests.empty() && f.getters+f.maps==reads && surface.camera.dump()==before && released(),
            "deferred focus retains transaction/callback/failure/diplomacy guards without native calls or stale replay");
        if(i<4) host.providerState.o.erase(busy[i]);
        else if(i==4) host.callbackThread=NULL;
        else if(i==5) host.coreFailure.clear();
        else host.providerState["m3_decision_kind"]="mandatory_choice";
    }
    bool refused=false;reads=f.getters+f.maps;try {stage(3);} catch(const std::exception &) {refused=true;}
    require(refused && host.choiceCameraRequests.empty() && f.getters+f.maps==reads && surface.camera.dump()==before && released(),
        "own policy admits mode2 only, leaving other nonzero camera modes refused");
    const char *stageBusy[]={"command_inflight","m3_response_inflight","cl22_reply_window"};
    for(int i=0;i<6;++i) {
        if(i<3) host.providerState[stageBusy[i]]=true;
        else if(i==3) host.callbackThread=L;
        else if(i==4) host.coreFailure="fixture core failure";
        else host.providerState["m3_decision_kind"]="diplomacy";
        refused=false;try {stage(2);} catch(const std::exception &) {refused=true;}
        require(refused && host.choiceCameraRequests.empty() && f.getters+f.maps==reads && surface.camera.dump()==before && released(),
            "camera staging cannot bypass callback/command/response/reply/failure/diplomacy guards");
        if(i<3) host.providerState.o.erase(stageBusy[i]);
        else if(i==3) host.callbackThread=NULL;
        else if(i==4) host.coreFailure.clear();
        else host.providerState["m3_decision_kind"]="mandatory_choice";
    }
    lua_pushinteger(L,2);refused=false;try {c6RequireFocusMode(L,-1);} catch(const std::exception &) {refused=true;}lua_pop(L,1);
    require(refused,"measured C6 mode contract is not widened by the own Play3D policy");
    stage(0);c6FinishChoiceFocus(host,acceptedReply);require(host.choiceCameraRequests.empty() && released(),"mode0 keeps the same success-bound lifecycle");
    ui.destroy(root);
}
}
void c5zPanSelfTest(LuaHost &host);
void c5tResourceHitSelfTest(LuaHost &host);
void c6CameraSelfTest(LuaHost &host) {
    largeLuaEventTraceSelfTest(host);
    J binding=J::object();binding["status"]="MEASURED-SNAPSHOT";
    J camera=c6MeasuredCamera(binding,1914,1051),basis=c6WorldBasis(166,118,false);
    C6Camera model;model.connect(camera,basis,binding);
    require(model.retained.dump()=="[57,27,0,0,0,0,0,0,73,41,0,0,0,0,0,0]","C6 independently measured initial bounds");
    std::string initial=model.current.dump();require(!model.follow(0) && model.current.dump()==initial,"C6 no request keeps exact restored projection");
    model.target[0]=model.pose[3][0].num()+1;require(!model.follow(.2) && model.distance()==1,"C6 exactly one unit is unsnapped and inactive");
    model.target[0]=model.pose[3][0];J before=model.target;
    J edge=before;edge[0]=-5311.99169921875;require(model.accepts(edge),"C6 inclusive minimum configured X");
    edge[0]=863.87890625;require(model.accepts(edge),"C6 inclusive maximum configured X");edge[0]=864;require(!model.accepts(edge),"C6 configured X refusal");
    model.force=true;model.inertia=true;model.directions[2]=true;
    require(!model.focus(numbers(1e6,1e6,18))["accepted"].boolean() && model.target.dump()==before.dump() &&
        !model.inertia && !model.directions[2] && model.force && model.current.dump()==initial,"C6 rejected focus clears motion, retains target/force and does not publish");
    model.force=false;
    bool unresolved=false;try {J point=numbers(1,2);point.add(J());model.post(point);} catch(const std::exception &) {unresolved=true;}
    require(unresolved && model.pending.a.empty(),"C6 unresolved terrain never posts default height");
    J point=numbers(-1152.06494140625,-1052.9501953125,18.022747039794922);
    require(model.focus(point)["accepted"].boolean(),"C6 admitted measured Antium point");
    require(model.follow(0) && model.generation==1 && model.current.dump()!=initial && model.initial.dump()==initial &&
        !model.current.has("semantic_sha256"),"C6 zero delta still reaches following; initial provenance remains separate");
    // The actual normal queue consumes a captured suffix; no fake timer or alternate event queue.
    C6Camera queue;queue.graphicsReady=true;queue.post(point);queue.post(point);int sync=0;J order=J::array();
    auto synchronize=[&](){++sync;};auto consume=[&](const J &r){order.add(r["sequence"]);};
    std::string pending=queue.pending.dump();queue.drain(true,synchronize,consume);
    queue.draining=true;queue.drain(false,synchronize,consume);queue.draining=false;
    require(queue.pending.dump()==pending && order.a.empty() && sync==0,"C6 busy/reentry skip preparation and cleanup");
    queue.drain(false,synchronize,[&](const J &r) {
        consume(r);if(r["sequence"].num()==1) {queue.post(point);queue.drain(false,synchronize,consume);}
    });
    require(order.dump()=="[1,2]" && queue.pending.a.size()==1 && queue.delivery.a.size()==2 && sync==1,"C6 ordered callback post misses suffix and recursive drain");
    queue.drain(false,synchronize,consume);require(order.dump()=="[1,2,3]" && queue.delivery.a.size()==1,"C6 next pass retires prior delivery and dispatches pending post");
    queue.drain(false,synchronize,consume);require(queue.delivery.a.empty() && sync==2,"C6 empty cleanup has no synchronization or replay");
    queue.post(point);queue.drain(false,synchronize,[](const J &){});queue.connected=true;queue.drain(false,synchronize,consume);
    require(order.dump()=="[1,2,3]","C6 empty live callback list consumes without later replay");
    before=model.target;queue.post(numbers(1e6,1e6,18));queue.drain(false,synchronize,[&](const J &r){model.focus(r["point"]);});
    require(model.target.dump()==before.dump() && queue.pending.a.empty() && queue.delivery.a.size()==1,"C6 rejected target still consumes record");
    queue.drain(false,synchronize,consume);require(queue.delivery.a.empty(),"C6 rejected record retires normally");
    queue.post(point);queue.pending[0]["flags"]=2;pending=queue.pending.dump();bool mixed=false;
    try {queue.drain(false,synchronize,consume);} catch(const std::exception &) {mixed=true;}
    require(mixed && queue.pending.dump()==pending,"C6 foreign barrier refuses before queue mutation");
    C6Camera failed;failed.graphicsReady=true;failed.post(point);int invoked=0;
    try {failed.drain(false,[](){throw std::runtime_error("unsupported busy sync");},[&](const J &){++invoked;});} catch(const std::exception &) {}
    bool poisoned=false;try {failed.drain(false,synchronize,consume);} catch(const std::exception &) {poisoned=true;}
    require(poisoned && failed.delivery.a.size()==1 && invoked==0,"C6 failed preparation cannot retire undelivered records as success");
    C6CameraClock clock;require(clock.update(10)["delta64"].num()==0,"C6 fresh first clock step zero");
    require(clock.update(10.5)["delta64"].num()==.2,"C6 camera positive cap");
    require(clock.update(10)["delta64"].num()==-.5,"C6 clock has no lower clamp");
    clock.fixedStep=.125;require(clock.update(999)["delta64"].num()==.125,"C6 fixed clock still accepts sampled observation separately");

    lua_State *modes=host.state;int modeTop=lua_gettop(modes);
    c6RequireFocusMode(modes,modeTop+1);lua_pushnil(modes);c6RequireFocusMode(modes,-1);lua_pop(modes,1);
    lua_pushstring(modes,"not a number");c6RequireFocusMode(modes,-1);lua_pop(modes,1);
    const double modeValues[]={0,.5,-.5,1.5,-1.5};
    for(int i=0;i<5;++i) {lua_pushnumber(modes,modeValues[i]);bool refused=false;
        try {c6RequireFocusMode(modes,-1);} catch(const std::exception &) {refused=true;}lua_pop(modes,1);
        require(refused==(i>=3),"C6 actual Lua integer conversion truncates fractional focus modes");}
    require(lua_gettop(modes)==modeTop,"C6 mode conversion leaves actual Lua stack unchanged");
    // Synthetic wrappers exercise rejection only; no fabricated Plot is admitted as an acceptance input.
    lua_getglobal(modes,"LuaTypes");int savedTypes=luaL_ref(modes,LUA_REGISTRYINDEX);
    lua_State *negative=lua_newthread(modes);lua_newtable(negative); // synthetic type table
    lua_pushcfunction(negative,rejectedPlotGetter);lua_setfield(negative,-2,"GetX");
    lua_pushcfunction(negative,rejectedPlotGetter);lua_setfield(negative,-2,"GetY");
    lua_newtable(negative);lua_pushlightuserdata(negative,&rejectedPlotGetterCalls);lua_newtable(negative);lua_rawset(negative,-3);
    lua_setfield(negative,-2,"__instances");lua_newtable(negative);lua_pushvalue(negative,-2);lua_setfield(negative,-2,"Plot");lua_setglobal(negative,"LuaTypes");
    std::string beforeInvalid=host.camera3d.pending.dump();rejectedPlotGetterCalls=0;
    for(int kind=0;kind<3;++kind) {
        lua_settop(negative,0);lua_newtable(negative);lua_pushlightuserdata(negative,&rejectedPlotGetterCalls);lua_setfield(negative,1,"__instance");
        if(kind==1) {lua_newtable(negative);lua_setmetatable(negative,1);}
        if(kind==2) {lua_getglobal(negative,"LuaTypes");lua_getfield(negative,-1,"Plot");lua_setmetatable(negative,1);lua_settop(negative,1);}
        bool refused=false;try {c6LookAt(host,negative);} catch(const std::exception &) {refused=true;}
        require(refused && rejectedPlotGetterCalls==0 && host.camera3d.pending.dump()==beforeInvalid,
            "C6 fabricated/wrong-metatable/cache-mismatched Plot refuses before native getters or posting");
    }
    if(savedTypes==LUA_REFNIL) lua_pushnil(modes);else lua_rawgeti(modes,LUA_REGISTRYINDEX,savedTypes);
    lua_setglobal(modes,"LuaTypes");luaL_unref(modes,LUA_REGISTRYINDEX,savedTypes);lua_settop(modes,modeTop);
    host.providerState["c6_focus_observe"]=true;
    lua_pushstring(modes,"cold sparse observation");lua_newtable(modes);
    lua_pushboolean(modes,1);lua_rawseti(modes,-2,0);lua_pushboolean(modes,1);lua_rawseti(modes,-2,1234);
    host.dispatchLuaEvent(modes,"LuaEvents.RespondViewPlots",modeTop+1);
    const J &observed=host.effects["c6_focus_lua_events"].a.back();
    require(observed["status"].str()=="observed actual raw arguments" && observed["args"][1]["entries"].a.size()==2 &&
        lua_gettop(modes)==modeTop+2,"C6 existing LuaEvents boundary preserves sparse numeric keys and actual stack");
    lua_rawgeti(modes,-1,1234);require(lua_toboolean(modes,-1)!=0,"C6 observation preserves original callback table");
    lua_settop(modes,modeTop);host.providerState["c6_focus_observe"]=false;

    UI &ui=host.ui;Node *context=ui.create(parseXml("<Context ID='C6CameraTest'><Button ID='Button' Size='40,40'/><Box ID='Overlay' Size='40,40' Hidden='1'/><WorldAnchor ID='Anchor'/></Context>"),ui.root,ui.root,"C6CameraTest");
    context->source="unitpanel.xml";ui.popups.insert(ui.popups.begin(),std::make_pair(context,0));
    host.evaluate(context,"ContextPtr.C6log={left=0,right=0,view=0,bounds=0}; "
        "Controls.Button:RegisterCallback(0,function() ContextPtr.C6log.left=ContextPtr.C6log.left+1 end); "
        "Controls.Button:RegisterCallback(2,function() ContextPtr.C6log.right=ContextPtr.C6log.right+1 end); "
        "ContextPtr.C6view=function(v) ContextPtr.C6log.view=ContextPtr.C6log.view+1;ContextPtr.C6log.v=v end; "
        "ContextPtr.C6bounds=function(...) ContextPtr.C6log.bounds=ContextPtr.C6log.bounds+1;ContextPtr.C6log.b={...} end; "
        "Events.CameraViewChanged.Add(ContextPtr.C6view);Events.VisibilityUpdated.Add(ContextPtr.C6bounds);return nil");
    Node *button=context->controls["Button"],*overlay=context->controls["Overlay"],*anchor=context->controls["Anchor"];
    button->rect=overlay->rect=Rect(0,0,40,40);overlay->hidden=true;overlay->consumeButton=true;
    auto mouse=[&](unsigned message,Vec p=Vec(10,10)){return ui.mouse(context,message,p,Rect(0,0,1920,1080));};
    auto counts=[&](){return host.evaluate(context,"return {ContextPtr.C6log.left,ContextPtr.C6log.right}").dump();};
    mouse(WM_RBUTTONDOWN);mouse(WM_RBUTTONUP);require(counts()=="[0,1]" && !ui.rightCapture,"C6 real UI right press/release slot2");
    mouse(WM_RBUTTONDOWN);mouse(WM_RBUTTONUP,Vec(80,80));mouse(WM_RBUTTONUP);require(counts()=="[0,1]" && !ui.rightCapture,"C6 outside release cancels capture");
    mouse(WM_RBUTTONDOWN);MSG cancelled={};cancelled.message=WM_CANCELMODE;windowInput(ui,cancelled);mouse(WM_RBUTTONUP);
    require(counts()=="[0,1]" && !ui.rightCapture,"C6 window capture cancellation prevents release click");
    mouse(WM_RBUTTONDOWN);button->hidden=true;mouse(WM_RBUTTONUP);button->hidden=false;mouse(WM_RBUTTONUP);
    mouse(WM_RBUTTONDOWN);button->disabled=true;mouse(WM_RBUTTONUP);button->disabled=false;mouse(WM_RBUTTONUP);
    require(counts()=="[0,1]" && !ui.rightCapture,"C6 hidden/disabled release cannot click and cancels capture");
    mouse(WM_RBUTTONDOWN);overlay->hidden=false;mouse(WM_RBUTTONUP);overlay->hidden=true;mouse(WM_RBUTTONUP);
    require(counts()=="[0,1]" && !ui.rightCapture,"C6 ordinary overlay consumes release without clickthrough");
    mouse(WM_LBUTTONDOWN);mouse(WM_RBUTTONDOWN);mouse(WM_RBUTTONUP);
    require(button->armed && counts()=="[0,2]","C6 right release retains independent left arm");mouse(WM_LBUTTONUP);
    mouse(WM_RBUTTONDOWN);mouse(WM_LBUTTONDOWN);mouse(WM_LBUTTONUP);
    require(ui.rightCapture==button && counts()=="[2,2]","C6 left release retains independent right arm");mouse(WM_RBUTTONUP);
    require(counts()=="[2,3]","C6 independent arms each deliver once");

    // Exercise the actual live HUD/context/default-move decision, not UI::mouse alone.
    C5tMouseRoute route;bool hud=false,handled=false;Node *handler=NULL;
    auto routed=[&](unsigned message,Vec p=Vec(10,10)) {
        MSG input={};input.message=message;input.lParam=MAKELPARAM((int)p.x,(int)p.y);
        return route.input(ui,input,p,hud,handled,handler);
    };
    routed(WM_RBUTTONDOWN);require(hud && ui.rightCapture==button,"C5t right HUD down captures through live router");
    require(!routed(WM_RBUTTONUP) && hud && counts()=="[2,4]" && !ui.rightCapture,
        "C5t right HUD callback once and no Lua/default map route");
    routed(WM_RBUTTONDOWN);require(!routed(WM_RBUTTONUP,Vec(80,80)) && hud && counts()=="[2,4]",
        "C5t HUD-down outside-up cannot fall through to map");
    routed(WM_RBUTTONDOWN);button->hidden=true;
    require(!routed(WM_RBUTTONUP) && hud,"C5t hidden release retains HUD gesture");button->hidden=false;
    routed(WM_RBUTTONDOWN);button->disabled=true;
    require(!routed(WM_RBUTTONUP) && hud && counts()=="[2,4]","C5t disabled release retains HUD gesture");button->disabled=false;
    overlay->hidden=false;routed(WM_RBUTTONDOWN);overlay->hidden=true;
    require(!routed(WM_RBUTTONUP,Vec(80,80)) && hud,"C5t ConsumeMouse non-button gesture cannot move world");
    require(!routed(WM_RBUTTONDOWN,Vec(80,80)) && !hud,"C5t plain world down remains unconsumed");
    require(routed(WM_RBUTTONUP,Vec(80,80)) && !hud && !handled,"C5t plain world right release retains default move");
    host.evaluate(context,"ContextPtr:SetInputHandler(function(msg) return msg==517 end);return nil");
    routed(WM_RBUTTONDOWN,Vec(80,80));
    require(!routed(WM_RBUTTONUP,Vec(80,80)) && !hud && handled && handler==context,
        "C5t original Lua context can consume world right release");
    host.evaluate(context,"ContextPtr:SetInputHandler(nil);return nil");
    routed(WM_LBUTTONDOWN);routed(WM_RBUTTONDOWN);routed(WM_CANCELMODE);
    require(button->armed && !ui.rightCapture && !routed(WM_RBUTTONUP,Vec(80,80)) && hud,
        "C5t cancel suppresses right release and preserves independent left arm");
    routed(WM_LBUTTONUP);require(counts()=="[3,4]","C5t left callback unchanged after right cancellation");
    routed(WM_RBUTTONDOWN);routed(WM_CAPTURECHANGED);
    require(!routed(WM_RBUTTONUP) && counts()=="[3,4]" && !ui.rightCapture,
        "C5t lost capture suppresses right callback/default move");
    routed(WM_RBUTTONDOWN);routed(WM_RBUTTONUP);
    require(counts()=="[3,5]","C5t new right gesture works after cancellation");
    C5tMouseRoute diagnostic;
    require(diagnostic.hud(ui,WM_RBUTTONDOWN,Vec(10,10)) && diagnostic.hud(ui,WM_RBUTTONUP,Vec(10,10)) &&
        counts()=="[3,6]","C5t diagnostic press uses the same right HUD routing");
    C6Camera cameraOwner;cameraOwner.connect(camera,basis,binding);
    J savedProjection=host.providerState["world_anchor_3d_projection"];
    anchor->worldAnchor["world_position"]=point;c6RefreshAnchor(host,anchor,camera);
    J position=anchor->worldAnchor["world_position"],screen=anchor->worldAnchor["screen_position"];
    J stationary=cameraOwner.advance(host,0);
    require(!stationary["camera_event"].boolean() && host.evaluate(context,"return ContextPtr.C6log.view+ContextPtr.C6log.bounds").num()==0,"C6 event Add does not replay or force");
    cameraOwner.focus(point);J moved=cameraOwner.advance(host,.1);
    require(moved["camera_event"].boolean() && anchor->worldAnchor["camera_generation"].num()==cameraOwner.generation &&
        anchor->worldAnchor["world_position"].dump()==position.dump() && anchor->worldAnchor["screen_position"].dump()!=screen.dump(),"C6 shared owner refreshes anchor preserving actual world XYZ");
    require(host.evaluate(context,"return ContextPtr.C6log.v").dump()==cameraOwner.current["view"].dump(),"C6 actual native dispatch delivers V without transpose/projection");
    J full=cameraOwner.retained;full[15]=123;double count=host.evaluate(context,"return ContextPtr.C6log.bounds").num();
    require(cameraOwner.publishBounds(host,full) && cameraOwner.retained[15].num()==123 && !cameraOwner.publishBounds(host,full) &&
        host.evaluate(context,"return ContextPtr.C6log.bounds").num()==count+1 && host.evaluate(context,"return #ContextPtr.C6log.b").num()==8,
        "C6 full retained comparison copies inactive words; native payload stays eight; unchanged suppresses");
    anchor->worldAnchor["qualified"]=false;screen=anchor->worldAnchor["screen_position"];
    c6RefreshAnchors(host,context,cameraOwner.current,cameraOwner.generation+1);
    require(anchor->worldAnchor["screen_position"].dump()==screen.dump(),"C6 unresolved anchors are not silently qualified by camera motion");
    host.evaluate(context,"Events.CameraViewChanged.Remove(ContextPtr.C6view);Events.VisibilityUpdated.Remove(ContextPtr.C6bounds);return nil");
    host.providerState["world_anchor_3d_projection"]=savedProjection;
    mouse(WM_RBUTTONDOWN);ui.destroy(context);require(!ui.rightCapture,"C6 destroying captured control cancels right capture");ui.popups.erase(ui.popups.begin());
    choiceFocusSelfTest();
    c5zPanSelfTest(host);
    c5tResourceHitSelfTest(host);
}
}
