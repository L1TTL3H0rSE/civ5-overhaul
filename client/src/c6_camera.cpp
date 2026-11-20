#include "c6_camera.h"
#include "play3d.h"
#include "c6_world.h"
#include "lua_host.h"
#include "m3.h"
#include "c6_surface.h"
#include "../../host/core/civ5core64.h"
#include <float.h>
#include <limits.h>
namespace c3 {
namespace {
float fp(double value) { require(_finite(value) && fabs(value)<=FLT_MAX,"C6 camera finite binary32 input");volatile float out=(float)value;return out; }
J point3(const J &p) { require(p.a.size()>=3,"C6 camera point shape");J out=J::array();for(int i=0;i<3;++i) {
    require(p[i].type==J::Number,"C6 camera unresolved coordinate");out.add(fp(p[i].num())); } return out; }
J eyeOf(const J &pose) { return numbers(pose[3][0].num(),pose[3][1].num(),pose[3][2].num()); }
}
C6CameraClock::C6CameraClock() : previous(0),accumulated(0),delta(0),scale(1),fixedStep(-1),positiveCap(.2),count(0) {
    origin.QuadPart=frequency.QuadPart=0;
}
void C6CameraClock::start() {
    require(QueryPerformanceFrequency(&frequency) && frequency.QuadPart>0 && QueryPerformanceCounter(&origin),"C6 camera QPC unavailable");
    previous=accumulated=delta=0;count=0;
}
double C6CameraClock::sample() const {
    LARGE_INTEGER now;require(frequency.QuadPart>0 && QueryPerformanceCounter(&now),"C6 camera clock not started");
    return double(now.QuadPart-origin.QuadPart)/frequency.QuadPart;
}
J C6CameraClock::update(double elapsed) {
    require(_finite(elapsed),"C6 camera clock sample");double now=fixedStep>0 ? previous+fixedStep : elapsed;
    double raw=count ? now-previous : 0;delta=raw*scale;if(positiveCap>0 && delta>positiveCap) delta=positiveCap;
    accumulated+=delta;previous=now;++count;
    J row=J::object();row["sample_seconds"]=elapsed;row["raw_delta"]=raw;row["delta64"]=delta;row["delta32"]=fp(delta);
    row["count"]=count;row["accumulated"]=accumulated;return row;
}
C6Camera::C6Camera() : connected(false),graphicsReady(false),draining(false),failed(false),force(false),inertia(false),generation(0),requestSequence(0),
    pending(J::array()),delivery(J::array()),history(J::array()),heightParameter(0) { memset(directions,0,sizeof(directions));InitializeCriticalSection(&records);drainThread=GetCurrentThreadId(); }
C6Camera::~C6Camera() {DeleteCriticalSection(&records);}
void C6Camera::connect(const J &projection,const J &world,const J &qualified) {
    require(!connected && qualified["status"].str()=="MEASURED-SNAPSHOT" && world["mode"].num()==0,"C6 camera admission");
    require(projection.dump()==c6MeasuredCamera(qualified,1914,1051).dump(),"C6 camera initial projection identity");
    J measured=jsonFile("client/spec/c6n-camera.json")["snapshots"][0]["values"];
    initial=projection;current=projection;basis=world;binding=qualified;pose=J::array();
    for(int r=0;r<4;++r) {J row=J::array();for(int c=0;c<4;++c) row.add(measured["camera_to_world"][r*4+c]);pose.add(row);}
    target=eyeOf(pose);heightParameter=measured["zoom"]["u"].num();
    retained=J::array();for(int i=0;i<16;++i) retained.add(i==0 ? 57 : i==1 ? 27 : i==8 ? 73 : i==9 ? 41 : 0);
    require(c6CameraBounds(current,basis,retained).dump()==retained.dump(),"C6 initial bounds differ from independent measured reference");
    clock.start();connected=graphicsReady=true;
}
bool C6Camera::accepts(const J &candidate) const {
    J e=point3(candidate);double bz=pose[2][2].num(),by=pose[2][1].num();require(bz!=0,"C6 camera horizontal backward axis");
    double correction=(e[2].num()-0)*(-1/bz)*by,y=e[1].num(),x=e[0].num(),focusY=y+correction;
    return y>=-3380.430908203125-correction && y<=3380.430908203125-correction &&
        focusY>=-2715.708740234375 && focusY<=1773.7132568359375 && x>=-5311.99169921875 && x<=863.87890625;
}
J C6Camera::focus(const J &point) {
    J q=point3(point);require(connected,"C6 focus disconnected controller");
    memset(directions,0,sizeof(directions));inertia=false;
    double bz=pose[2][2].num();require(bz!=0,"C6 focus horizontal backward axis");
    float k=fp(-1/bz),dz=fp(target[2].num()-q[2].num());J candidate=target;
    for(int i=0;i<2;++i) candidate[i]=fp(q[i].num()-fp(fp(k*pose[2][i].num())*dz));
    bool accepted=accepts(candidate);if(accepted) target=candidate;
    require(target[2].num()>0,"C6 focus inverse height domain");heightParameter=fp(log(target[2].num()/50)*fp(6.6666665));
    J row=J::object();row["point"]=q;row["candidate"]=candidate;row["accepted"]=accepted;row["target"]=target;
    row["inverse_height"]=heightParameter;row["force"]=force;return row;
}
double C6Camera::distance() const {
    long double sum=0;for(int i=0;i<3;++i) {long double d=fp(pose[3][i].num()-target[i].num());sum+=d*d;}return (double)sqrt(sum);
}
bool C6Camera::follow(double delta) {
    require(connected && _finite(delta),"C6 camera follow input");
    for(int i=0;i<4;++i) require(!directions[i],"C6 directional motion outside focus qualification");
    require(!inertia,"C6 inertia outside focus qualification");
    float d[3];long double square=0;for(int i=0;i<3;++i) { d[i]=fp(pose[3][i].num()-target[i].num());square+=(long double)d[i]*d[i]; }
    long double extended=sqrt(square);if(extended<=1) return false;
    float length=fp((double)extended);if(length<=1) return false;
    // Native uses extended intermediates; portable pow is mathematical, not a bitwise native trajectory oracle.
    const long double a=0.9756097793579102L,b=1.024999976158142L;
    long double raw=a*pow(a*length,0.25L)-(long double)fp(delta);float r=raw<0 ? 0 : fp((double)raw);
    float s=fp(fp(fp(r*r)*r)*r);s=fp(s*(double)b);float reciprocal=fp(1./length);
    for(int i=0;i<3;++i) pose[3][i]=fp(target[i].num()+fp(fp(reciprocal*d[i])*s));
    current["view"]=c6CameraView(pose);++generation;
    current.o.erase("fixture");current.o.erase("semantic_sha256");
    current["source_fixture"]=initial["fixture"];current["generation"]=generation;
    current["qualification"]="same-world focus transition; initial provenance retained separately";return true;
}
void C6Camera::post(const J &point) {
    J q=point3(point);if(!graphicsReady) return;
    EnterCriticalSection(&records);struct Unlock {CRITICAL_SECTION *lock;~Unlock(){LeaveCriticalSection(lock);}} unlock={&records};
    J record=J::object();record["kind"]="focus";record["sequence"]=++requestSequence;
    record["point"]=q;record["immediate"]=false;record["retention"]=0;record["flags"]=0;
    record["scalar_keys"]=numbers(-1,-1);record["paired_keys"]=J::array();
    for(int i=0;i<4;++i) record["paired_keys"].add(numbers(-1,0));record["dependency_token"]=0;
    pending.add(record);
}
J C6Camera::step(LuaHost &host) {
    require(connected && graphicsReady,"C6 ordinary camera not active");
    typedef int (__cdecl *Busy)(civ5core_handle);
    Busy busy=(Busy)GetProcAddress(GetModuleHandleA("civ5core64.dll"),"civ5core_ui_core_busy");
    require(host.coreHandle && busy,"C6 camera live core busy observation unavailable");
    J row=J::object();int callerBusy=busy(host.coreHandle);require(callerBusy>=0,"C6 camera busy observation failed");
    row["caller_busy"]=callerBusy!=0;row["delivered"]=J::array();
    drain(callerBusy!=0,[&]() {
        int syncBusy=busy(host.coreHandle);require(syncBusy>=0,"C6 sync busy observation failed");row["synchronization_busy"]=syncBusy!=0;
        require(syncBusy==0,"C6 camera unsupported busy backend synchronization; no delivery");
    },[&](const J &record) {
        J result=focus(record["point"]);result["sequence"]=record["sequence"];row["delivered"].add(result);
    });
    J update=advance(host,clock.sample());row["update"]=update;history.add(row);return row;
}
bool C6Camera::publishBounds(LuaHost &host,const J &next) {
    require(next.a.size()==16 && retained.a.size()==16,"C6 bounds retained block shape");
    if(next.dump()==retained.dump()) return false;
    retained=next;J args=J::array();const int words[]={0,1,8,9,2,3,10,11};
    for(int i=0;i<8;++i) args.add(retained[words[i]]);host.dispatchEvent("Events.VisibilityUpdated",args);return true;
}
J C6Camera::advance(LuaHost &host,double elapsed) {
    J row=J::object();row["clock"]=clock.update(elapsed);
    bool active=follow(clock.delta),emit=active || force;force=false;
    row["activity"]=active;row["camera_event"]=emit;
    if(emit) {J args=J::array();args.add(current["view"]);host.dispatchEvent("Events.CameraViewChanged",args);}
    host.providerState["world_anchor_3d_projection"]=current;
    c6RefreshAnchors(host,host.ui.root,current,generation);
    row["visibility_event"]=publishBounds(host,c6CameraBounds(current,basis,retained));
    row["state"]=snapshot();return row;
}

namespace {
void rawField(lua_State *L,int index,const char *key) {lua_pushstring(L,key);lua_rawget(L,index<0 ? index-1 : index);}
int checkedPlotWrapper(lua_State *L,int plot) {
    require(lua_type(L,plot)==LUA_TTABLE,"UI.LookAt requires an actual core Plot");
    lua_getglobal(L,"LuaTypes");require(lua_istable(L,-1),"UI.LookAt core LuaTypes absent");
    rawField(L,-1,"Plot");require(lua_istable(L,-1),"UI.LookAt core Plot type absent");int type=lua_gettop(L);
    require(lua_getmetatable(L,plot)!=0,"UI.LookAt Plot metatable absent");
    require(lua_rawequal(L,-1,type)!=0,"UI.LookAt non-Plot metatable");lua_pop(L,1);
    rawField(L,plot,"__instance");require(lua_islightuserdata(L,-1) && lua_touserdata(L,-1),"UI.LookAt core Plot instance absent");
    int instance=lua_gettop(L);rawField(L,type,"__instances");require(lua_istable(L,-1),"UI.LookAt core Plot cache absent");
    lua_pushvalue(L,instance);lua_rawget(L,-2);
    require(lua_rawequal(L,-1,plot)!=0,"UI.LookAt unregistered Plot wrapper");lua_pop(L,2);
    return type;
}
void plotCall(lua_State *L,int argc,const char *operation) {
    if(lua_pcall(L,argc,1,0)!=0) {
        const char *error=lua_tostring(L,-1);
        throw std::runtime_error(std::string("UI.LookAt ")+operation+" failed: "+(error?error:lua_typename(L,lua_type(L,-1))));
    }
}
J checkedPlot(lua_State *L,int plot) {
    int top=lua_gettop(L),type=checkedPlotWrapper(L,plot);
    J grid=J::array();const char *methods[]={"GetX","GetY"};
    for(int i=0;i<2;++i) {
        rawField(L,type,methods[i]);require(lua_iscfunction(L,-1),"UI.LookAt registered native Plot getter absent");
        lua_pushvalue(L,plot);plotCall(L,1,methods[i]);
        double n=lua_tonumber(L,-1);require(lua_type(L,-1)==LUA_TNUMBER && _finite(n) && floor(n)==n && n>=0 && n<=INT_MAX,"UI.LookAt invalid Plot coordinates");grid.add(n);lua_pop(L,1);
    }
    lua_getglobal(L,"Map");require(lua_istable(L,-1),"UI.LookAt current map absent");lua_getfield(L,-1,"GetPlot");
    require(lua_iscfunction(L,-1),"UI.LookAt native Map.GetPlot absent");
    lua_pushnumber(L,grid[0].num());lua_pushnumber(L,grid[1].num());
    plotCall(L,2,"Map.GetPlot");
    require(lua_rawequal(L,-1,plot)!=0,"UI.LookAt Plot is not current map identity");
    lua_settop(L,top);return grid;
}
}
void c6RequireFocusMode(lua_State *L,int index) {
    double number=lua_tonumber(L,index),integral=number<0 ? ceil(number) : floor(number);
    require(!lua_isnumber(L,index) || (_finite(number) && integral>=INT_MIN && integral<=INT_MAX),"UI.LookAt unqualified numeric mode");
    require(lua_tointeger(L,index)==0,"UI.LookAt nonzero mode outside focus qualification");
}
namespace {
void focusMode(LuaHost &host,lua_State *L,int mode) {
    // Own Play3D policy: mode 2 recentres with the same projection/zoom as mode 0, not Firaxis camera reconstruction.
    if(play3d() && host.providerState["play3d"].boolean() && lua_type(L,mode)==LUA_TNUMBER && lua_tonumber(L,mode)==2) return;
    c6RequireFocusMode(L,mode);
}
int applyFocus(LuaHost &host,lua_State *L,int plot,int mode) {
    focusMode(host,L,mode);J grid=checkedPlot(L,plot);
    if(play3d() && host.providerState["play3d"].boolean()) {
        require(play3d()->ready && grid[0].num()<play3d()->snapshot["width"].num() && grid[1].num()<play3d()->snapshot["height"].num(),
            "UI.LookAt current Play3D surface does not contain Plot");
        play3d()->focusPlot((int)grid[0].num(),(int)grid[1].num());play3d()->publish(host);return 0;
    }
    if(!host.camera3d.graphicsReady) return 0;
    J point=c6MeasuredWorldTuple(host,c6Cube((int)grid[0].num(),(int)grid[1].num()),L,NULL);
    point=point3(point);host.camera3d.post(point);
    J row=J::object();row["api"]="UI.LookAt";row["grid"]=grid;row["point"]=point;row["sequence"]=host.camera3d.requestSequence;
    row["qpc_elapsed"]=host.camera3d.clock.sample();row["argc"]=lua_gettop(L);row["mode"]=0;row["source"]="registered core Plot; admitted C6y terrain centre";
    if(host.effects["c6_focus_requests"].type==J::Null) host.effects["c6_focus_requests"]=J::array();
    host.effects["c6_focus_requests"].add(row);return 0;
}
}
int c6LookAt(LuaHost &host,lua_State *L) {
    if(play3d() && host.providerState["play3d"].boolean() && host.providerState["m3_choice_inflight"].boolean()) {
        require(host.providerState["m3_pending"].boolean() && host.providerState["m3_decision_kind"].str()=="mandatory_choice" &&
            !host.callbackThread && host.coreFailure.empty() && !host.providerState["command_inflight"].boolean() &&
            !host.providerState["m3_response_inflight"].boolean() && !host.providerState["cl22_reply_window"].boolean(),
            "UI.LookAt cannot stage outside the active mandatory choice response");
        focusMode(host,L,2);int top=lua_gettop(L);checkedPlotWrapper(L,1);lua_settop(L,top);
        // No native getter or camera publication inside the answer; keep both Plot and its Lua environment alive.
        lua_newtable(L);lua_pushvalue(L,1);lua_rawseti(L,-2,1);
        if(top>=2) lua_pushvalue(L,2);else lua_pushnil(L);lua_rawseti(L,-2,2);
        lua_pushthread(L);lua_rawseti(L,-2,3);
        host.choiceCameraRequests.push_back(luaL_ref(L,LUA_REGISTRYINDEX));return 0;
    }
    return applyFocus(host,L,1,2);
}
void c6FinishChoiceFocus(LuaHost &host,const J &reply) {
    std::vector<int> requests;requests.swap(host.choiceCameraRequests);
    struct Release {lua_State *L;std::vector<int> &refs;~Release(){for(size_t i=0;i<refs.size();++i) luaL_unref(L,LUA_REGISTRYINDEX,refs[i]);}} release={host.state,requests};
    if(!m3ChoiceResponseAccepted(reply) || requests.empty()) return;
    require(play3d() && host.providerState["play3d"].boolean(),"UI.LookAt deferred Play3D surface absent");
    require(!host.callbackThread && host.coreFailure.empty() && !host.providerState["command_inflight"].boolean() &&
        !host.providerState["m3_response_inflight"].boolean() && !host.providerState["m3_choice_inflight"].boolean() &&
        !host.providerState["cl22_reply_window"].boolean() &&
        (!host.providerState["m3_pending"].boolean() || host.providerState["m3_decision_kind"].str()=="mandatory_choice"),
        "UI.LookAt deferred focus requires the returned choice boundary");
    for(size_t i=0;i<requests.size();++i) {
        lua_rawgeti(host.state,LUA_REGISTRYINDEX,requests[i]);lua_rawgeti(host.state,-1,3);
        lua_State *L=lua_tothread(host.state,-1);lua_pop(host.state,2);require(L!=NULL,"UI.LookAt deferred Lua environment absent");
        int top=lua_gettop(L);struct Restore {lua_State *L;int top;~Restore(){lua_settop(L,top);}} restore={L,top};
        lua_rawgeti(L,LUA_REGISTRYINDEX,requests[i]);lua_rawgeti(L,-1,1);lua_rawgeti(L,-2,2);
        applyFocus(host,L,top+2,top+3);
    }
}
J C6Camera::snapshot() const {
    J out=J::object();out["generation"]=generation;out["eye"]=eyeOf(pose);out["target"]=target;out["pose"]=pose;
    out["view"]=current["view"];out["projection"]=current["projection"];out["retained_bounds"]=retained;
    out["pending"]=pending;out["delivery"]=delivery;out["failed"]=failed;out["connected"]=connected;out["graphics_ready"]=graphicsReady;out["force"]=force;
    out["inertia"]=inertia;out["inverse_height"]=heightParameter;out["directions"]=J::array();for(int i=0;i<4;++i) out["directions"].add(directions[i]);return out;
}
namespace {
void anchors(Node *n,J &out) {
    if(!n || !n->alive) return;
    if(n->type=="WorldAnchor") {J row=n->worldAnchor;row["id"]=n->id;row["context"]=n->instance;out.add(row);}
    for(size_t i=0;i<n->children.size();++i) anchors(n->children[i],out);
}
J readLegal(LuaHost &host) {
    auto read=(decltype(&civ5core_legal_commands))GetProcAddress(GetModuleHandleA("civ5core64.dll"),"civ5core_legal_commands");
    require(read!=NULL,"C6 focus legal provider absent");const char *value=read(host.coreHandle);require(value!=NULL,"C6 focus legal provider failed");return parseJson(value);
}
J focusFrame(UI &ui,LuaHost &host,Renderer &renderer,C6Surface &surface,const char *name) {
    std::string path=std::string("client/out/c6-focus-")+name+".png";renderer.screenshot(path);
    J frame=J::object();frame["path"]=path;frame["sha256"]=hash(readFile(path));frame["camera"]=host.camera3d.snapshot();
    frame["gpu"]=surface.report;frame["anchors"]=J::array();anchors(ui.root,frame["anchors"]);return frame;
}
}
void c6ObserveLuaEvent(LuaHost &host,lua_State *L,const std::string &name,int first) {
    if(!host.providerState["c6_focus_observe"].boolean() ||
       (name!="LuaEvents.PlotEnterView" && name!="LuaEvents.PlotLeaveView" && name!="LuaEvents.RespondViewPlots")) return;
    int top=lua_gettop(L);J row=J::object();row["event"]=name;row["generation"]=host.camera3d.generation;row["sequence"]=host.sequence;
    row["args"]=J::array();
    try {
        if(name=="LuaEvents.RespondViewPlots") {
            require(top-first+1==2 && lua_type(L,first)==LUA_TSTRING && lua_istable(L,first+1),"unexpected RespondViewPlots payload");
            size_t length=0;const char *caller=lua_tolstring(L,first,&length);row["args"].add(std::string(caller,length));
            J set=J::object();set["lua_type"]="table";set["entries"]=J::array();
            lua_pushnil(L);while(lua_next(L,first+1)) {
                double index=lua_tonumber(L,-2);
                require(lua_type(L,-2)==LUA_TNUMBER && _finite(index) && index==floor(index) && index>=0 && index<19588 &&
                    lua_type(L,-1)==LUA_TBOOLEAN && lua_toboolean(L,-1),"unexpected sparse view-set entry");
                J entry=J::object();entry["key"]=index;entry["value"]=true;set["entries"].add(entry);lua_pop(L,1);
            }
            row["args"].add(set);
        } else {
            double index=lua_tonumber(L,first);
            require(top-first+1==1 && lua_type(L,first)==LUA_TNUMBER && _finite(index) && index==floor(index) && index>=0 && index<19588,
                "unexpected PlotEnter/LeaveView payload");row["args"].add(index);
        }
        row["status"]="observed actual raw arguments";
    }
    catch(const std::exception &e) {row["status"]="FAILED observation";row["error"]=e.what();}
    lua_settop(L,top);
    if(host.effects["c6_focus_lua_events"].type==J::Null) host.effects["c6_focus_lua_events"]=J::array();
    host.effects["c6_focus_lua_events"].add(row);
}
void c6FocusCheck(UI &ui,LuaHost &host,Renderer &renderer,C6Surface &surface) {
    J report=J::object();report["status"]="RUNNING";report["frames"]=J::array();
    report["iteration_timings"]=J::array();report["completed_steps"]=0;report["camera_steps_completed"]=0;
    report["wall_budget_seconds"]=240;report["step_budget"]=400;
    report["scope"]="ordinary same-world mode-zero focus, own root/clock step order; initial native load ordering UNKNOWN";
    size_t callStart=host.calls.a.size(),observedStart=host.effects["c6_focus_lua_events"].a.size(),eventStart=host.effects["events"].a.size(),requestStart=host.effects["native_event_requests"].a.size();
    host.providerState["c6_focus_observe"]=true;
    try {
        require(host.camera3d.connected && host.camera3d.requestSequence==0 && host.camera3d.generation==0,"C6 focus check requires stationary no-request baseline");
        surface.validate(host);report["initial"]=host.camera3d.snapshot();report["initial_provenance"]=host.camera3d.initial;
        report["legal_before"]=readLegal(host);report["commands_before"]=host.effects["cl5_commands"];
        bool source=false;for(size_t i=0;i<host.executed.a.size();++i) {
            const J &entry=host.executed[i];if(basename(entry["path"].str())=="unitpanel.lua") {
                require(entry["completed"].boolean() && entry["sha256"].str()=="fbf8cab08e0a30c3c786fc731bb50d7c6084180504ff760a4cab3902f9997e51","C6 focus UnitPanel corpus identity differs");source=true;
            }
        }
        require(source,"C6 focus UnitPanel source not loaded");
        ui.layout(ui.root);renderer.begin();surface.draw(renderer,host);ui.draw(renderer,ui.root);
        report["frames"].add(focusFrame(ui,host,renderer,surface,"before"));renderer.present();
        std::vector<DrawItem> items;ui.collectDraw(ui.root,items,NULL,1,false,false);std::map<Node*,Vec> matches;
        for(size_t i=0;i<items.size();++i) {
            Node *n=items[i].node;Node *owner=n->owner;
            if(items[i].caption || items[i].opacity<=0 || !n->alive || !n->visible() || n->disabled || !n->button() ||
               n->id!="Button" || n->void1!=1967 || !n->callbacks.count(2) || !owner || basename(owner->source)!="unitpanel.xml") continue;
            Rect visible=intersect(n->rect,items[i].clip);if(visible.w<2 || visible.h<2) continue;
            matches[n]=Vec(floor(visible.x+visible.w/2),floor(visible.y+visible.h/2));
        }
        require(matches.size()==1,"C6 focus expected one current visible Antium1967 CityRibbon Button");
        Node *button=matches.begin()->first;Vec point=matches.begin()->second;
        J click=J::object();click["control"]=button->id;click["context"]=button->instance;click["source"]=button->source;
        click["voids"]=numbers(button->void1,button->void2);click["point"]=point.json();click["rect"]=button->rect.json();
        report["click"]=click;size_t beforeClick=host.calls.a.size();
        require(PostMessageW(renderer.window,WM_RBUTTONDOWN,MK_RBUTTON,MAKELPARAM((short)(point.x*ui.scale),(short)(point.y*ui.scale))) &&
                PostMessageW(renderer.window,WM_RBUTTONUP,0,MAKELPARAM((short)(point.x*ui.scale),(short)(point.y*ui.scale))),"C6 focus post window input failed");
        MSG message;int delivered=0;while(PeekMessageW(&message,renderer.window,0,0,PM_REMOVE)) {
            if(message.message==WM_RBUTTONDOWN || message.message==WM_RBUTTONUP) {windowInput(ui,message);++delivered;}
            TranslateMessage(&message);DispatchMessageW(&message);
        }
        require(delivered==2,"C6 focus actual window input messages not delivered");
        int actual=0;for(size_t i=beforeClick;i<host.calls.a.size();++i) {
            const J &call=host.calls[i];if(call["phase"].str()=="callback" && call["control"].str()==button->id && call["context"].str()==button->instance) {
                require(call["completed"].boolean() && call["args"].a.size()==5 && call["args"][0].num()==1967 &&
                    basename(call["handler_source"].str())=="unitpanel.lua","C6 focus actual right callback failed or differs");
                report["actual_callback"]=call;++actual;
            }
        }
        require(actual==1 && host.camera3d.requestSequence==1,"C6 focus click occluded or did not issue exactly one real focus request");
        require(host.effects["c6_focus_requests"].a.back()["grid"].dump()=="[65,40]","C6 focus actual city Plot differs");
        host.pump(); // Consume only the real callback's already posted GameplayFX and other existing requests.
        surface.validate(host);
        double started=host.camera3d.clock.sample(),previous=started,settled=-1;bool done=false,duringCaptured=false;
        report["loop_started_qpc"]=started;
        for(int i=0;i<400 && host.camera3d.clock.sample()-started<240;++i) {
            J entry=J::object();entry["iteration"]=i+1;entry["completed"]=false;entry["seconds"]=J::object();
            entry["started_qpc"]=host.camera3d.clock.sample();report["iteration_timings"].add(entry);
            J &timing=report["iteration_timings"].a.back();
            auto stage=[&](const char *name) {
                double sampled=host.camera3d.clock.sample();std::string previousStage=timing["active_stage"].str();
                if(!previousStage.empty()) timing["seconds"][previousStage]=sampled-timing["stage_started_qpc"].num();
                timing["active_stage"]=name;timing["stage_started_qpc"]=sampled;
            };
            stage("sleep");Sleep(25);double now=host.camera3d.clock.sample();
            stage("validation");surface.validate(host);
            stage("camera");J step=host.camera3d.step(host);
            report["camera_steps_completed"]=report["camera_steps_completed"].num()+1;
            timing["generation"]=host.camera3d.generation;timing["distance"]=host.camera3d.distance();
            stage("tick");J readsBefore=host.effects["c6k_height_phase_reads"];
            auto heightReads=[&]() {
                const J &reads=host.effects["c6k_height_phase_reads"];
                timing["tick_height_phase_reads"]["count"]=reads["count"].num()-readsBefore["count"].num();
                timing["tick_height_phase_reads"]["milliseconds"]=reads["milliseconds"].num()-readsBefore["milliseconds"].num();
            };
            try {ui.tick(ui.root,now-previous);} catch(...) {heightReads();throw;}
            heightReads();previous=now;
            stage("pump_core");host.providerState["c6_focus_pump_iteration"]=i+1;
            try {host.pumpCoreCallbacks(true);} catch(...) {host.providerState.o.erase("c6_focus_pump_iteration");throw;}
            host.providerState.o.erase("c6_focus_pump_iteration");
            stage("pump_lua");host.pump();
            stage("layout");ui.layout(ui.root);
            stage("begin");renderer.begin();
            stage("terrain");surface.draw(renderer,host);
            stage("hud");ui.draw(renderer,ui.root);
            stage("settled_check");
            if(!step["update"]["activity"].boolean() && host.camera3d.distance()<=1) {
                if(settled<0) {settled=now;report["settled_generation"]=host.camera3d.generation;}
                require(!step["update"]["camera_event"].boolean() && !step["update"]["visibility_event"].boolean() &&
                    host.camera3d.generation==report["settled_generation"].num(),"C6 focus settled interval changed");
                done=now-settled>=1;
            } else settled=-1;
            stage("capture");
            // Capture the submitted framebuffer before present; no second layout/draw for selected frames.
            if(!duringCaptured && host.camera3d.generation>0) {
                report["frames"].add(focusFrame(ui,host,renderer,surface,"during"));duringCaptured=true;
            }
            if(done) report["frames"].add(focusFrame(ui,host,renderer,surface,"settled"));
            stage("present");renderer.present();stage("");
            timing["completed"]=true;timing["elapsed_seconds"]=host.camera3d.clock.sample()-timing["started_qpc"].num();
            report["completed_steps"]=report["completed_steps"].num()+1;
            if(done) break;
        }
        report["elapsed_seconds"]=host.camera3d.clock.sample()-started;report["final_distance"]=host.camera3d.distance();
        require(done && report["elapsed_seconds"].num()<=240 && host.camera3d.generation>0,"C6 focus did not reach a bounded settled interval");
        report["legal_after"]=readLegal(host);report["commands_after"]=host.effects["cl5_commands"];
        require(report["legal_before"].dump()==report["legal_after"].dump() && report["commands_before"].dump()==report["commands_after"].dump(),"C6 focus changed full legal/command state");
        int enter=0,leave=0,respond=0;const J &observed=host.effects["c6_focus_lua_events"];
        std::set<int> membership;bool known=false;
        for(size_t i=0;i<observed.a.size();++i) {
            require(observed[i]["status"].str()=="observed actual raw arguments","C6 focus sparse argument observation failed");
            std::string name=observed[i]["event"].str();const J &args=observed[i]["args"];
            if(name=="LuaEvents.RespondViewPlots") {
                std::set<int> full;for(size_t k=0;k<args[1]["entries"].a.size();++k) full.insert((int)args[1]["entries"][k]["key"].num());
                require(!known || full==membership,"C6 actual full-set response differs from observed enter/leave membership");
                membership=full;known=true;
            } else if(known) {
                int index=(int)args[0].num();
                if(name=="LuaEvents.PlotEnterView") require(membership.insert(index).second,"C6 duplicate observed plot entry");
                else require(membership.erase(index)==1,"C6 observed plot leave absent from membership");
            }
            if(i<observedStart) continue;
            enter+=name=="LuaEvents.PlotEnterView";leave+=name=="LuaEvents.PlotLeaveView";respond+=name=="LuaEvents.RespondViewPlots";
        }
        require(known,"C6 full current membership unresolved: no actual initial full-set response");
        report["final_plot_membership"]=J::array();for(auto i=membership.begin();i!=membership.end();++i) report["final_plot_membership"].add(*i);
        require(enter>0 && leave>0,"C6 focus missing real CameraView enter/leave delivery");
        report["post_focus_full_set"]=respond ? "natural post-focus request/response observed" : "no post-focus request/response observed; none synthesized";
        report["downstream_counts"]=numbers(enter,leave,respond);report["status"]="PASS integrated behavior; visual review pending";
    } catch(const std::exception &e) {report["status"]="BLOCKED";report["reason"]=e.what();}
    if(report["loop_started_qpc"].type==J::Number) {
        double finished=host.camera3d.clock.sample();
        if(report["elapsed_seconds"].type!=J::Number) report["elapsed_seconds"]=finished-report["loop_started_qpc"].num();
        report["final_distance"]=host.camera3d.distance();
        if(!report["iteration_timings"].a.empty()) {
            J &last=report["iteration_timings"].a.back();std::string interrupted=last["active_stage"].str();
            if(!last["completed"].boolean() && !interrupted.empty()) {
                last["seconds"][interrupted]=finished-last["stage_started_qpc"].num();
                last["elapsed_seconds"]=finished-last["started_qpc"].num();last["failed_stage"]=interrupted;
            }
        }
    }
    host.providerState["c6_focus_observe"]=false;
    report["initial_raw_event_count"]=(unsigned)observedStart;report["steps"]=host.camera3d.history;report["requests"]=host.effects["c6_focus_requests"];report["lua_events"]=host.effects["c6_focus_lua_events"];
    report["native_requests"]=J::array();for(size_t i=requestStart;i<host.effects["native_event_requests"].a.size();++i) report["native_requests"].add(host.effects["native_event_requests"][i]);
    report["events"]=J::array();for(size_t i=eventStart;i<host.effects["events"].a.size();++i) report["events"].add(host.effects["events"][i]);
    report["callbacks"]=J::array();for(size_t i=callStart;i<host.calls.a.size();++i) {
        const J &call=host.calls[i];if(call["api"].str()!="Lua.callback") continue;
        std::string source=lower(call["handler_source"].str());
        if(!call["completed"].boolean() || source.find("cameraview")!=std::string::npos || source.find("cpk")!=std::string::npos ||
           call["phase"].str().find("View")!=std::string::npos || call["phase"].str()=="update") report["callbacks"].add(call);
        if(!call["completed"].boolean()) {report["status"]="BLOCKED";report["reason"]="actual callback failed: "+call["diagnostic"].str();}
    }
    host.effects["c6_focus_check"]=report;writeJson("client/out/c6-focus-check.json",report);
    require(report["status"].str()!="BLOCKED","C6 focus acceptance blocked: "+report["reason"].str());
}

}
