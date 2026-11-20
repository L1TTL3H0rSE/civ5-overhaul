#include "m4.h"
#include "m3.h"
#include "sv_session.h"
#include "play3d.h"
#include "c6_world.h"
namespace c3 {
namespace {
struct PrivateTestRoot {
    std::string previous,root;
    PrivateTestRoot() {
        const char *old=getenv("CIV5_PRIVATE_SAVES");if(old) previous=old;
        FILETIME now;GetSystemTimeAsFileTime(&now);
        std::string relative="client/out/map-controls-test-"+J((double)GetCurrentProcessId()).dump()+"-"+J((double)now.dwLowDateTime).dump();
        wchar_t path[32768];require(GetFullPathNameW(wide(relative).c_str(),32768,path,NULL)>0,"map test full path");
        root=utf8(path);std::replace(root.begin(),root.end(),'\\','/');requireOutputPath(root+"/.guard");
        require(CreateDirectoryW(wide(root).c_str(),NULL)!=0 && CreateDirectoryW(wide(root+"/manual").c_str(),NULL)!=0,"fresh map preference test directory");
        require(_putenv(("CIV5_PRIVATE_SAVES="+root).c_str())==0,"map test private root environment");
    }
    ~PrivateTestRoot() {_putenv(("CIV5_PRIVATE_SAVES="+previous).c_str());}
};
struct LoadedOptionsFixture {
    LuaHost &host;
    explicit LoadedOptionsFixture(LuaHost &h):host(h) {require(!host.coreHandle,"map option fixture needs no real core");host.coreHandle=1;}
    ~LoadedOptionsFixture() {host.coreHandle=0;}
};
int fixtureAction(lua_State *L) {
    LuaHost &host=*(LuaHost *)lua_touserdata(L,lua_upvalueindex(1));
    try {return m3HandleAction(host,L);}
    catch(const std::exception &e) {lua_pushstring(L,e.what());}
    return lua_error(L);
}
int fixtureMissionProvider(lua_State *L) {
    LuaHost &host=*(LuaHost *)lua_touserdata(L,lua_upvalueindex(1));
    try {return host.nativeUICall(L,NULL,"Game.SelectionListGameNetMessage");}
    catch(const std::exception &e) {lua_pushstring(L,e.what());}
    return lua_error(L);
}
void mapActions(LuaHost &host,Node *context,const std::string &root) {
    require(!host.data,"map action fixture must not replace a loaded database");
    // The shared production router reads actual SQL rows; only the gamecore predicate is a fixture.
    host.data=new Database(root+"/controls.db",true,true);
    host.data->query("CREATE TABLE Controls(ID INTEGER,Type TEXT,AltDown INTEGER,ShiftDown INTEGER,CtrlDown INTEGER)");
    host.data->query("INSERT INTO Controls VALUES(18,'CONTROL_YIELDS',0,0,0)");
    host.data->query("INSERT INTO Controls VALUES(19,'CONTROL_RESOURCE_ALL',0,0,1)");
    host.data->query("INSERT INTO Controls VALUES(20,'CONTROL_OTHER',0,0,0)");
    host.data->query("CREATE TABLE Missions(ID INTEGER,Type TEXT)");
    lua_State *L=host.contexts[context].thread;
    lua_pushlightuserdata(L,&host);lua_pushcclosure(L,fixtureAction,1);lua_setglobal(L,"FixtureHandleAction");
    host.evaluate(context,
        "GameInfoActions={"
        "[71]={Type='CONTROL_YIELDS',ControlType=18,AltDown=false,ShiftDown=false,CtrlDown=false},"
        "[85]={Type='CONTROL_RESOURCE_ALL',ControlType=19,AltDown=false,ShiftDown=false,CtrlDown=true},"
        "[91]={Type='MISSION_FORTIFY',MissionType=0},"
        "[92]={Type='CONTROL_OTHER',ControlType=20}};"
        "FixtureAllowed=true;FixturePredicates=0;"
        "Game={CanHandleAction=function(id,plot,test) assert(plot==nil and test==false);"
        "FixturePredicates=FixturePredicates+1;return FixtureAllowed end,HandleAction=FixtureHandleAction};return nil");
    host.evaluate(host.ui.root,"return true");
    LoadedOptionsFixture loaded(host);
    J &input=host.providerState["native_ui"];input["alt"]=false;input["shift"]=false;input["ctrl"]=false;
    bool before=host.providerState["current_options"]["GetYieldOn"].boolean();
    host.evaluate(context,"Game.HandleAction(71);return nil");
    require(host.providerState["current_options"]["GetYieldOn"].boolean()!=before &&
        host.effects["play_map_actions"].a.back()["action_id"].num()==71,"action ID resolves actual Controls row then real yield toggle");
    input["ctrl"]=true;before=host.providerState["current_options"]["GetResourceOn"].boolean();
    host.evaluate(context,"Game.HandleAction(85);return nil");
    require(host.providerState["current_options"]["GetResourceOn"].boolean()!=before,"actual Ctrl+R modifiers reach resource toggle");
    input["ctrl"]=false;
    std::string current=host.providerState["current_options"].dump(),file=hash(readFile(root+"/play-map-preferences.json"));
    size_t actions=host.effects["play_map_actions"].a.size();
    require(host.evaluate(context,"FixtureAllowed=false;Game.HandleAction(71);return FixturePredicates==3").boolean() &&
        host.providerState["current_options"].dump()==current && host.effects["play_map_actions"].a.size()==actions &&
        hash(readFile(root+"/play-map-preferences.json"))==file,"false predicate leaves values/events/persistence unchanged");
    input["ctrl"]=true;
    require(host.evaluate(context,"local n=FixturePredicates;local ok=pcall(function() Game.HandleAction(91) end);return not ok and n==FixturePredicates").boolean(),
        "legacy modified mission refuses before even a false predicate");
    input["ctrl"]=false;host.evaluate(context,"FixtureAllowed=true;return nil");
    for(int test=0;test<6;++test) {
        if(test==0) input["shift"]=true; // Y accepts no modifiers.
        if(test==1) input["ctrl"]=true; // Y must not alias Ctrl+R.
        if(test==2) host.evaluate(context,"GameInfoActions[71].CtrlDown=true;return nil");
        if(test==3) host.evaluate(context,"GameInfoActions[71].Type='CONTROL_OTHER';return nil");
        if(test==4) host.evaluate(context,"GameInfoActions[71].ControlType=20;return nil");
        int id=test==5?85:71; // R without the registered Ctrl modifier.
        require(host.evaluate(context,"return not pcall(function() Game.HandleAction("+J(id).dump()+") end)").boolean(),
            "wrong control metadata/input modifiers/unsupported control refused");
        require(host.providerState["current_options"].dump()==current && hash(readFile(root+"/play-map-preferences.json"))==file &&
            host.effects["play_map_actions"].a.size()==actions,"refused action cannot toggle or persist");
        input["shift"]=false;input["ctrl"]=false;
        host.evaluate(context,"GameInfoActions[71].CtrlDown=false;GameInfoActions[71].Type='CONTROL_YIELDS';GameInfoActions[71].ControlType=18;return nil");
    }
    // Live hotkeys enter on the core/root state, which has UI but no OptionsManager or Events.
    const char *rootGlobals[]={"GameInfoActions","Game","UI"};
    for(const char *name:rootGlobals) {
        lua_getglobal(L,name);lua_xmove(L,host.state,1);lua_setglobal(host.state,name);
    }
    require(svRoot(host,"return OptionsManager==nil and Events==nil").boolean(),"root action fixture must retain missing UI-only globals");
    const char *flags[]={"YieldOn","ResourceOn"};
    const int ids[]={71,85};
    int rootTop=lua_gettop(host.state),contextTop=lua_gettop(host.contexts[host.ui.root].thread);
    for(int i=0;i<2;++i) {
        input["ctrl"]=i==1;
        bool old=host.providerState["current_options"][std::string("Get")+flags[i]].boolean();
        size_t queued=host.pending.size();
        svRoot(host,"Game.HandleAction("+J(ids[i]).dump()+");return nil");
        require(host.providerState["current_options"][std::string("Get")+flags[i]].boolean()!=old &&
            m4ReadMapPreferences(host.ui.vfs.profile)[flags[i]].boolean()!=old && host.pending.size()==queued+1 &&
            host.pending.back().name=="Events.RequestYieldDisplay" && host.pending.back().args[0].num()==(i? (old?3:2):(old?1:0)),
            "root hotkey toggles/persists display flag and queues the original visibility event");
        current=host.providerState["current_options"].dump();file=hash(readFile(root+"/play-map-preferences.json"));
        actions=host.effects["play_map_actions"].a.size();queued=host.pending.size();
        host.evaluate(context,"FixtureAllowed=false;return nil");
        svRoot(host,"Game.HandleAction("+J(ids[i]).dump()+");return nil");
        host.evaluate(context,"FixtureAllowed=true;return nil");input["shift"]=true;
        require(svRoot(host,"return not pcall(function() Game.HandleAction("+J(ids[i]).dump()+") end)").boolean(),
            "root map action retains modifier refusal");
        input["shift"]=false;
        require(host.providerState["current_options"].dump()==current && hash(readFile(root+"/play-map-preferences.json"))==file &&
            host.effects["play_map_actions"].a.size()==actions && host.pending.size()==queued,
            "root predicate/modifier refusal cannot toggle, persist or emit");
        require(lua_gettop(host.state)==rootTop && lua_gettop(host.contexts[host.ui.root].thread)==contextTop &&
            svRoot(host,"return OptionsManager==nil and Events==nil").boolean(),
            "root action success/refusal preserves both Lua stacks and root globals");
    }
    input["ctrl"]=false;
    m3CommandSelfTest(); // Existing fortify/sleep mission mapping remains qualified by its original tests.
    // Exercise the same HandleAction entry as the hotkey and UnitPanel, with the real UI mode setter.
    host.data->query("CREATE TABLE InterfaceModes(ID INTEGER,Type TEXT,Mission TEXT,SelectAll INTEGER,SelectType INTEGER)");
    host.data->query("INSERT INTO InterfaceModes VALUES(37,'INTERFACEMODE_MOVE_TO','MISSION_MOVE_TO',0,0)");
    host.evaluate(context,
        "GameInfoActions[96]={Type='INTERFACEMODE_MOVE_TO',InterfaceModeType=37,MissionType=-1,CommandType=-1,ControlType=-1,AutomateType=-1,ConfirmCommand=false};return nil");
    host.coreHandle=0; // Synthetic providers only; mode setting must not synchronize a fixture DLL handle.
    J &state=host.providerState["loaded_state"];state["interface_mode"]=1;state["interface_mode_value"]=9;
    size_t commands=host.effects["cl5_commands"].a.size();
    host.evaluate(context,"Game.HandleAction(96);return nil");
    require(state["interface_mode"].num()==37 && state["interface_mode_value"].num()==-1 &&
        host.effects["cl5_commands"].a.size()==commands,"move action enters its loaded mode without a mission before the target click");
    svRoot(host,"Game.HandleAction(96);return nil");
    require(state["interface_mode"].num()==1 && host.effects["cl5_commands"].a.size()==commands,
        "root M hotkey reaches the same mode setter and repeated nonselection mode toggles back to selection");
    host.evaluate(context,"FixtureAllowed=false;Game.HandleAction(96);return nil");
    require(state["interface_mode"].num()==1,"native action refusal does not change move mode");
    host.evaluate(context,"FixtureAllowed=true;return nil");
    for(int test=0;test<5;++test) {
        if(test==0) input["shift"]=true;
        if(test==1) host.evaluate(context,"GameInfoActions[96].Type='INTERFACEMODE_OTHER';return nil");
        if(test==2) host.evaluate(context,"GameInfoActions[96].MissionType=0;return nil");
        if(test==3) host.data->query("UPDATE InterfaceModes SET SelectAll=1");
        if(test==4) host.evaluate(context,"GameInfoActions[96].InterfaceModeType=38;return nil");
        require(host.evaluate(context,"return not pcall(function() Game.HandleAction(96) end)").boolean() &&
            state["interface_mode"].num()==1 && host.effects["cl5_commands"].a.size()==commands,
            "modified, mismatched, mission-bearing, group-selecting or absent move mode cannot change mode or issue commands");
        input["shift"]=false;host.data->query("UPDATE InterfaceModes SET SelectAll=0");
        host.evaluate(context,"GameInfoActions[96].Type='INTERFACEMODE_MOVE_TO';GameInfoActions[96].MissionType=-1;GameInfoActions[96].InterfaceModeType=37;return nil");
    }
    // Do not replace UI.CanDoInterfaceMode: the first live blocker was hidden by that stub.
    host.coreHandle=1; // Only the Game.CanHandleAction backend remains controlled; real provider dispatch is exercised.
    require(host.evaluate(context,"return UI.CanDoInterfaceMode(37) and UI:CanDoInterfaceMode(37)").boolean() &&
        svRoot(host,"return UI.CanDoInterfaceMode(37)").boolean(),"real PLAY mode provider handles original dot/colon and root routes");
    host.evaluate(context,"FixtureAllowed=false;return nil");
    require(!host.evaluate(context,"return UI.CanDoInterfaceMode(37)").boolean(),"real mode provider propagates native false rather than fabricating eligibility");
    host.evaluate(context,"FixtureAllowed=true;return nil");
    const char *badModes[]={"38","37.5","'37'","{},37","UI,38"};
    for(const char *args:badModes) require(host.evaluate(context,std::string("return not pcall(function() UI.CanDoInterfaceMode(")+args+") end)").boolean(),
        "real mode provider refuses unsupported modes, malformed shape and foreign receiver");
    host.evaluate(context,"GameInfoActions[96].CommandType=0;return nil");
    require(host.evaluate(context,"return not pcall(function() UI.CanDoInterfaceMode(37) end)").boolean(),"mixed native action categories cannot stand in for mode eligibility");
    host.evaluate(context,"GameInfoActions[96].CommandType=-1;GameInfoActions[97]=GameInfoActions[96];return nil");
    require(host.evaluate(context,"return not pcall(function() UI.CanDoInterfaceMode(37) end)").boolean(),"ambiguous loaded mode action is refused");
    host.evaluate(context,"GameInfoActions[97]=nil;return nil");
    lua_pushlightuserdata(L,&host);lua_pushcclosure(L,fixtureMissionProvider,1);lua_setglobal(L,"FixtureMissionProvider");
    const char *badTargets[]={"", "1,0,68,31,0,false", "1,0,68,31,0,false,true", "1,0,68,31,1,false,false", "1,0,-1,31,0,false,false"};
    for(const char *args:badTargets) require(host.evaluate(context,std::string("return not pcall(function() FixtureMissionProvider(")+args+") end)").boolean() &&
        host.effects["cl5_commands"].a.size()==commands,"real target provider rejects partial/queued/modified/invalid tuples before command submission");
    host.coreHandle=0;
}
int fixtureResourcePublish(lua_State *L) {
    LuaHost &host=*(LuaHost *)lua_touserdata(L,lua_upvalueindex(1));
    Play3D &surface=*(Play3D *)lua_touserdata(L,lua_upvalueindex(2));
    try {surface.focusPlot(1,1);surface.publish(host);return 0;}
    catch(const std::exception &e) {lua_pushstring(L,e.what());}
    return lua_error(L);
}
void play3dDisplay(LuaHost &host) {
    J saved=host.providerState;Play3D surface;surface.viewport=Vec(1280,720);
    J snapshot=parseJson("{\"width\":3,\"height\":3,\"wrap_x\":false,\"wrap_y\":false,\"active_player\":0,\"team\":0,\"turn\":1,\"type_ids\":{\"TERRAIN_GRASS\":0},\"plots\":[]}");
    for(int y=0;y<3;++y) for(int x=0;x<3;++x) {
        J p=J::object();p["index"]=y*3+x;p["x"]=x;p["y"]=y;p["visible"]=true;p["revealed"]=true;
        p["terrain"]=0;p["plot_type"]=2;p["units"]=J::array();snapshot["plots"].add(p);
    }
    snapshot["plots"][4]["resource"]=2;snapshot["plots"][4]["improvement"]=-1;
    J basis=c6WorldBasis(3,3,false);surface.prepare(snapshot,basis);
    host.providerState["loaded_state"]["render_mode"]=1;host.providerState["native_ui"]["num_pointers"]=0;
    surface.publish(host);surface.focusPlot(1,1);surface.publish(host);
    require(surface.ready && !surface.report["resource_ui_ready"].boolean() && !surface.report.has("resource_records") &&
        host.providerState["world_anchor_3d_projection"].type==J::Object && surface.resources.o.size()==1,
        "pre-context surface and LookAt publication retain pending resources without dispatching them");

    Node *context=host.ui.create(parseXml("<Context ID='ResourceDisplayFixture'><Container ID='Container'><WorldAnchor ID='Anchor'><Image ID='Icon' Size='32,32'/></WorldAnchor></Container></Context>"),host.ui.root,host.ui.root,"ResourceDisplayFixture");
    context->source="resourceiconmanager.xml";
    J at=surface.world(c6Cube(1,1));
    host.evaluate(context,"Created=0;Destroyed=0;Events.SerialEventRawResourceIconCreated.Add(function(x,y,improvement,resource) "
        "assert(x==1 and y==1 and improvement==-1 and resource==2);Created=Created+1;FixtureResourcePublish();Controls.Anchor:SetHide(false);"
        "Controls.Anchor:SetWorldPositionVal("+J(at[0].num()-30).dump()+","+J(at[1].num()+15).dump()+","+at[2].dump()+");end);"
        "Events.SerialEventRawResourceIconDestroyed.Add(function(x,y) assert(x==1 and y==1);Destroyed=Destroyed+1;Controls.Anchor:SetHide(true);end);"
        "Events.RequestYieldDisplay.Add(function(mode) if mode==2 or mode==3 then Controls.Container:SetHide(mode==3) end end);return nil");
    lua_State *L=host.contexts[context].thread;
    lua_pushlightuserdata(L,&host);lua_pushlightuserdata(L,&surface);lua_pushcclosure(L,fixtureResourcePublish,2);lua_setglobal(L,"FixtureResourcePublish");
    surface.publish(host);require(host.evaluate(context,"return Created==0").boolean(),"registered callbacks alone do not end InGame initialization");
    host.ui.initialize(context);host.ui.initialize(host.ui.root);
    LoadedOptionsFixture loaded(host);host.providerState["loaded_state"]["render_mode"]=1;host.providerState["native_ui"]["num_pointers"]=0;
    host.providerState["current_options"]["GetGridOn"]=true;host.providerState["current_options"]["GetResourceOn"]=true;
    host.providerState["cached_options"]["GetGridOn"]=true;host.providerState["cached_options"]["GetResourceOn"]=true;
    host.providerState.o.erase("grid_requested");surface.finishUIInitialization(host);
    require(host.evaluate(context,"return Created==1 and Destroyed==0").boolean(),"initialization reconciles pending resources once despite reentrant camera publication");
    Node *anchor=context->controls["Anchor"],*icon=context->controls["Icon"];
    require(surface.drawCount()==surface.mesh.size() && anchor->visible() && icon->visible(),"persisted grid/resource state reaches own display");
    J position=anchor->worldAnchor["screen_position"];surface.pan(Vec(32/surface.zoom,0));surface.publish(host);
    require(fabs(position[0].num()-anchor->worldAnchor["screen_position"][0].num()-32)<.001,"original resource anchor follows shared camera");
    host.evaluate(context,"UI.ToggleGridVisibleMode();UI.ToggleResourceVisibleMode();return nil");host.pump();surface.publish(host);
    require(surface.drawCount()==9*18 && !icon->visible(),"original grid/resource off events change displayed state");
    host.evaluate(context,"UI.ToggleGridVisibleMode();UI.ToggleResourceVisibleMode();return nil");host.pump();surface.publish(host);
    require(surface.drawCount()==surface.mesh.size() && icon->visible(),"original grid/resource on events restore displayed state");
    require(host.evaluate(context,"return Created==1 and Destroyed==0").boolean(),"camera/toggles do not repopulate resource instances");
    surface.clear();surface.publish(host);
    require(!anchor->visible() && !icon->visible() && surface.drawCount()==0 &&
        host.evaluate(context,"return Created==1 and Destroyed==0").boolean(),"unreadable snapshot culls without core-dependent destruction");
    std::vector<DrawItem> items;host.ui.collectDraw(anchor,items,NULL,1,false,false);
    require(items.empty(),"culled resource cannot enter drawing/hit candidate list");
    J hidden=snapshot;hidden["plots"][4]["visible"]=false;hidden["plots"][4]["revealed"]=false;
    const char *facts[]={"terrain","plot_type","units","resource","improvement"};for(const char *key:facts) hidden["plots"][4].o.erase(key);
    surface.prepare(hidden,basis);surface.publish(host);
    require(!icon->visible() && host.evaluate(context,"return Destroyed==0").boolean(),"unrevealed removal remains culled and deferred");
    hidden["plots"][4]["revealed"]=true;surface.prepare(hidden,basis);surface.publish(host);
    require(host.evaluate(context,"return Destroyed==1").boolean() && !icon->visible(),"readable revealed loss reconciles original destruction");
    surface.prepare(snapshot,basis);surface.publish(host);
    require(host.evaluate(context,"return Created==2").boolean() && icon->visible(),"same-turn visibility recovery recreates resource instance");
    snapshot["active_player"]=1;snapshot["team"]=1;surface.prepare(snapshot,basis);surface.publish(host);
    require(host.evaluate(context,"return Created==3 and Destroyed==2").boolean(),"viewer change cannot retain the previous resource identity");
    host.evaluate(context,"Controls.Anchor:SetWorldPositionVal("+J(at[0].num()-30).dump()+","+J(at[1].num()+15).dump()+","+at[2].dump()+");return nil");
    surface.publish(host);
    require(host.evaluate(context,"return Created==4").boolean() && icon->visible(),"original manager rebuild is readmitted from qualified snapshot rather than remaining culled");
    const char *created="Events.SerialEventRawResourceIconCreated";
    std::vector<Subscription> subscribers=host.subscribers[created];host.subscribers[created].clear();bool missing=false;
    try {surface.publish(host);}catch(const std::exception &) {missing=true;}
    host.subscribers[created]=subscribers;
    require(missing && !surface.ready && !icon->visible(),"missing required manager after readiness fails even without dirty resources");
    surface.prepare(snapshot,basis);surface.publish(host);
    snapshot["plots"][4]["resource"]=3;bool refused=false;
    try {surface.prepare(snapshot,basis);surface.publish(host);}catch(const std::exception &) {refused=true;}
    require(refused && !surface.ready && surface.drawCount()==0 && !icon->visible(),"resource callback failure clears both display and hit eligibility");
    snapshot["plots"][4]["resource"]=2;surface.prepare(snapshot,basis);surface.publish(host);
    require(surface.ready && icon->visible(),"callback exception releases sync guard for a later qualified snapshot");



    host.ui.destroy(context);host.providerState=saved;
}
J optionFixture() {
    return parseJson("{\"GetGridOn\":false,\"GetResourceOn\":true,\"GetYieldOn\":false,\"GetShowTradeOn\":false,"
                     "\"GetHideTouchHelp\":false,\"GetAutoUIAssets\":true,\"GetSmallUIAssets\":false}");
}
}
void playMapControlsSelfTest(LuaHost &base) {
    PrivateTestRoot directory;
    J profile=base.ui.vfs.profile;profile["play"]=true;profile["m2"]=true;profile["private_saves"]["root"]=directory.root;
    J &state=profile["provider_state"];state["current_options"]=optionFixture();state["cached_options"]=optionFixture();
    state["desktop"]=numbers(3840,2160);state["synchronous_gameevents_bridge"]=false;state["native_surface"]=true;
    const char *fill[]={"GetGridOn","GetResourceOn","GetYieldOn","GetShowTradeOn","GetHideTouchHelp"};
    for(const char *key:fill) state["cached_options"].o.erase(key);
    // This opaque value is a fixture sentinel; production must never copy it into current or the file.
    state["cached_options"]["GetTurnNotifySmtpPassword"]="opaque fixture sentinel";
    std::string path=directory.root+"/play-map-preferences.json";
    {
        J dirtySeed=profile;dirtySeed["provider_state"]["cached_options"]["GetYieldOn"]=true;
        dirtySeed["provider_state"]["cached_options"]["GetShowTradeOn"]=true;
        Vfs dv(base.ui.vfs.install,base.ui.vfs.mods,"client/spec",dirtySeed);UI du(dv,1920,1080,1,false);LuaHost dh(du);
        require(!dh.providerState["current_options"]["GetYieldOn"].boolean() && dh.providerState["cached_options"]["GetYieldOn"].boolean() &&
            dh.providerState["cached_options"]["GetShowTradeOn"].boolean(),"no-record initialization retains pre-existing dirty cache values");
    }
    {
        J badSeed=profile;badSeed["provider_state"]["current_options"].o.erase("GetHideTouchHelp");
        bool refused=false;try {Vfs bv(base.ui.vfs.install,base.ui.vfs.mods,"client/spec",badSeed);UI bu(bv,1920,1080,1,false);LuaHost bh(bu);}
        catch(const std::exception &) {refused=true;}require(refused,"five-field initialization refuses missing current boolean");
    }
    Vfs v(base.ui.vfs.install,base.ui.vfs.mods,"client/spec",profile);UI ui(v,1920,1080,1,false);LuaHost host(ui);
    require(host.providerState["current_options"].dump()==optionFixture().dump(),"map constructor preserves supplied current values");
    for(const char *key:fill) require(host.providerState["cached_options"][key].dump()==optionFixture()[key].dump(),"map constructor fills only known missing bool");
    Node *context=ui.create(parseXml("<Context ID='MapOptionsTest'><CheckBox ID='ShowYield' Size='30,30'/></Context>"),ui.root,ui.root,"MapOptionsTest");
    context->source="minimappanel.xml";context->rect=Rect(0,0,1920,1080);context->controls["ShowYield"]->rect=Rect(10,10,30,30);
    host.evaluate(context,"return true");
    {
        // Exercises the loaded-options branch with real Lua providers, without loading/calling a gamecore.
        LoadedOptionsFixture loaded(host);
        const char *toggleFlags[]={"Grid","Resource","Yield"};
        for(const char *flag:toggleFlags) {
            require(host.evaluate(context,std::string("UI.Toggle")+flag+"VisibleMode();return true").boolean(),"real map toggle provider");
            require(host.effects["play_map_preferences_commit"]["persisted"].boolean() &&
                !host.effects.has("core_options_applied"),"display toggle persists without claiming core application");
        }
        J all=m4ReadMapPreferences(profile);
        require(all.dump()=="{\"GridOn\":true,\"ResourceOn\":false,\"YieldOn\":true}","all three display flags persisted");
        host.evaluate(context,
            "Controls.ShowYield:SetCheck(true);Controls.ShowYield:RegisterCheckHandler(function(value) "
            "UI.SetYieldVisibleMode(value);OptionsManager.SetYieldOn_Cached(value);OptionsManager.CommitGameOptions(false) end);return nil");
        MSG click={};click.lParam=MAKELPARAM(20,20);click.message=WM_LBUTTONDOWN;require(m4WindowInput(host,click),"map checkbox press");
        click.message=WM_LBUTTONUP;require(m4WindowInput(host,click),"map checkbox release");
        require(!m4ReadMapPreferences(profile)["YieldOn"].boolean() &&
            host.effects["play_map_preferences_commit"]["applied"].boolean(),"actual checkbox route applies original Set/cache/commit order");
        std::string before=hash(readFile(path)),current=host.providerState["current_options"].dump();
        host.evaluate(context,"UI.SetYieldVisibleMode(true);UI.SetYieldVisibleMode(false);return nil");
        require(hash(readFile(path))==before && host.providerState["current_options"].dump()==current,
            "direct SetYieldVisibleMode calls do not commit preferences");
        const char *args[]={"","nil","false","true","0","''","true,false"};
        const bool skip[]={false,false,false,true,true,true,false};
        for(int i=0;i<7;++i) {
            before=hash(readFile(path));
            host.evaluate(context,std::string("OptionsManager.SetGridOn_Cached(not OptionsManager.GetGridOn());OptionsManager.CommitGameOptions(")+args[i]+");return nil");
            const J &receipt=host.effects["play_map_preferences_commit"];
            require(receipt["skip_preference_write"].boolean()==skip[i] && receipt["persisted"].boolean()!=skip[i],
                "map commit retains Lua boolean and exact arity handling");
            if(skip[i]) require(hash(readFile(path))==before,"skip-write preserves exact preference bytes");
        }
        J good=host.providerState;
        for(int test=0;test<9;++test) {
            host.providerState=good;J &cur=host.providerState["current_options"],&cache=host.providerState["cached_options"];
            if(test==0) cache["GetShowTradeOn"]=!cur["GetShowTradeOn"].boolean();
            if(test==1) cache["GetFixturePassword"]=false;
            if(test==2) cache.o.erase("GetHideTouchHelp");
            if(test==3) cache["GetYieldOn"]=0;
            if(test==4) cur["GetResourceOn"]=J();
            if(test==5) {cur["GetSmallUIAssets"]=true;cache["GetSmallUIAssets"]=true;}
            if(test==6) {cur["GetUnknown"]=false;cache["GetUnknown"]=false;}
            if(test==7) cache["GetAutoUIAssets"]=false;
            if(test==8) {cur["GetYieldOn"]="bad";cache["GetYieldOn"]="bad";}
            before=hash(readFile(path));current=cur.dump();
            require(host.evaluate(context,"return not pcall(function() OptionsManager.CommitGameOptions(false) end)").boolean(),
                "unrelated/missing/malformed/unknown/derived option commit refused");
            require(hash(readFile(path))==before && cur.dump()==current,"refused commit makes no pre-copy change or write");
        }
        host.providerState=good;
        HANDLE lock=CreateFileW(wide(path).c_str(),GENERIC_READ,FILE_SHARE_READ,NULL,OPEN_EXISTING,FILE_ATTRIBUTE_NORMAL,NULL);
        require(lock!=INVALID_HANDLE_VALUE,"map preference write-failure lock");
        before=hash(readFile(path));current=host.providerState["current_options"].dump();
        bool refused=host.evaluate(context,"OptionsManager.SetGridOn_Cached(not OptionsManager.GetGridOn());return not pcall(function() OptionsManager.CommitGameOptions(false) end)").boolean();
        CloseHandle(lock);
        require(refused && hash(readFile(path))==before && host.providerState["current_options"].dump()==current &&
            !host.effects["play_map_preferences_commit"]["persisted"].boolean() && !host.effects["play_map_preferences_commit"]["applied"].boolean(),
            "failed publication retains old record/current and reports failure");
        host.providerState=good;
        require(!host.providerState["current_options"].has("GetTurnNotifySmtpPassword") &&
            host.providerState["cached_options"]["GetTurnNotifySmtpPassword"].str()=="opaque fixture sentinel","opaque credential fixture untouched");
    }
    // Actual action decision path is tested separately with a controlled predicate and real loaded-row lookup.
    mapActions(host,context,directory.root);
    play3dDisplay(host);
    J persisted=m4ReadMapPreferences(profile);
    {
        Vfs freshV(base.ui.vfs.install,base.ui.vfs.mods,"client/spec",profile);UI freshUI(freshV,1920,1080,1,false);LuaHost fresh(freshUI);
        const char *displayFlags[]={"GridOn","ResourceOn","YieldOn"};
        for(const char *flag:displayFlags) {
            require(fresh.providerState["current_options"][std::string("Get")+flag].dump()==persisted[flag].dump() &&
                fresh.providerState["cached_options"][std::string("Get")+flag].dump()==persisted[flag].dump(),"fresh host loads persisted flags before UI");
        }
    }
    {
        J unrelated=profile;unrelated["provider_state"]["cached_options"]["GetShowTradeOn"]=true;
        Vfs uv(base.ui.vfs.install,base.ui.vfs.mods,"client/spec",unrelated);UI uu(uv,1920,1080,1,false);LuaHost uh(uu);
        require(!uh.providerState["current_options"]["GetShowTradeOn"].boolean() && uh.providerState["cached_options"]["GetShowTradeOn"].boolean(),
            "persisted map load retains unrelated dirty cache");
        Node *uc=uu.create(parseXml("<Context ID='UnrelatedDirty'/>"));LoadedOptionsFixture loaded(uh);
        std::string before=hash(readFile(path)),current=uh.providerState["current_options"].dump();
        require(uh.evaluate(uc,"return not pcall(function() OptionsManager.CommitGameOptions(false) end)").boolean() &&
            uh.providerState["current_options"].dump()==current && hash(readFile(path))==before,"unrelated dirty loaded cache still blocks commit");
    }
    J dirty=profile;dirty["provider_state"]["cached_options"]["GetYieldOn"]=true;
    bool refused=false;try {Vfs dv(base.ui.vfs.install,base.ui.vfs.mods,"client/spec",dirty);UI du(dv,1920,1080,1,false);LuaHost dh(du);}
    catch(const std::exception &) {refused=true;}require(refused,"persisted map preferences cannot erase pre-existing dirty map cache");
    const char *bad[]={"{}","{\"GridOn\":true,\"ResourceOn\":false,\"YieldOn\":0}",
        "{\"GridOn\":true,\"ResourceOn\":false,\"YieldOn\":true,\"schema\":1}","not-json"};
    for(const char *record:bad) {
        writeText(path,record);refused=false;try{m4ReadMapPreferences(profile);}catch(const std::exception &){refused=true;}
        require(refused,"malformed or extended private preference record refused");
    }
    writeText(path,std::string(513,' '));refused=false;try{m4ReadMapPreferences(profile);}catch(const std::exception &){refused=true;}
    require(refused,"preference record bound enforced before allocation");
    // A cold c3c host with an explicit saves root must not read this deliberately invalid map file or invent map fields.
    J cold=base.ui.vfs.profile;cold["play"]=true;cold["m2"]=false;cold["private_saves"]["root"]=directory.root;
    {
        Vfs cv(base.ui.vfs.install,base.ui.vfs.mods,"client/spec",cold);UI cu(cv,1920,1080,1,false);LuaHost ch(cu);
        require(ch.providerState["current_options"].dump()==cold["provider_state"]["current_options"].dump(),"cold frontend map preferences remain undeclared");
    }
    writeText(path,persisted.dump()+"\n");
    // Keep the tiny owned test directory and any failed-publication pending file for inspection.
}
}
