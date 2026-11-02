#include "m4.h"
#include "m3.h"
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
    m3CommandSelfTest(); // Existing fortify/sleep mission mapping remains qualified by its original tests.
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
