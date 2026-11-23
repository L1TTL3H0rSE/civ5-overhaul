#include "tests.h"
#include "m2.h"
#include "m3.h"
#include "m4.h"
#include "sv.h"
#include "c6_surface.h"
#include "play3d.h"
#include "c6_world.h"
#include "c5w_memory.h"
#include "play_pathfinder.h"
using namespace c3;
namespace c3 {
void playMapControlsSelfTest(LuaHost &host); void c4pSelfTest(UI &ui); void m3ProgressSelfTest(); void resumeContractSelfTest(); void rendererWindowSelfTest(); void m2DrawPolicySelfTest(); }
namespace c3 { void c4lQueryObservationSelfTest(LuaHost &lua,Node *context); }
namespace c3 { void c5zHotkeySelfTest(LuaHost &lua,Node *context); }
static Vec physicalSize(const std::string &value) {
    unsigned w = 0, h = 0;
    char extra;
    require(value.size() <= 11 && value.find_first_not_of("0123456789x") == std::string::npos &&
            sscanf(value.c_str(), "%ux%u%c", &w, &h, &extra) == 2 &&
            w > 0 && h > 0 && w <= 16384 && h <= 16384,
            "--physical requires WxH integers in 1..16384 (for example 3834x2120)");
    return Vec(w, h);
}
int main(int argc, char **argv) {
    try {
        std::map<std::string, std::string> args;
        for (int i = 1; i < argc; ++i) {
            std::string k = argv[i];
            require(k.substr(0, 2) == "--", "expected option");
            args[k] = (i + 1 < argc && std::string(argv[i + 1]).substr(0, 2) != "--") ? argv[++i] : "1";
        }
        Vec physical = physicalSize(args.count("--physical") ? args["--physical"] : "3840x2160");
        J profile = args.count("--profile") ? jsonFile(args["--profile"]) : J();
        c6SurfaceOptions(args, profile, physical);
        play3dOptions(args);
        if(args.count("--play3d-self-test")) {play3dSelfTest();puts("PASS Play3D CPU self-test");return 0;}
        assetSelfTest();
        uiSelfTest();
        if (args.count("--self-test")) {
            c5wMemorySelfTest();
            rendererWindowSelfTest();
            m2DrawPolicySelfTest();
            tooltipSelfTest();
            c6SurfaceSelfTest();
            play3dSelfTest();
            {
                J source=jsonFile("client/spec/c6k-height-table.json"),binding=J::object();
                binding["status"]="MEASURED-SNAPSHOT";binding["source_save_sha256"]=source["inputs"]["save_sha256"];
                binding["phase"]=source["phase"];binding["legal"]=parseJson("{\"turn\":129,\"player\":0,\"phase\":\"human_active\",\"next_sequence\":4}");
                binding["visible"]=std::string(19588,'0');binding["visible"].s[40*166+65]='1';
                J visible=c6Cube(65,40),hidden=c6Cube(0,0),legal=binding["legal"],stale=legal;stale["next_sequence"]=5;
                C6MeasuredSnapshot table;
                require(table.staticRefusal(hidden,binding).empty(),"C6k first/missing table retains live path");
                require(!table.load(J()) && table.staticRefusal(hidden,binding).empty(),"C6k invalid first table retains live path");
                require(table.load(source),table.diagnostic);
                require(table.staticRefusal(visible,binding).empty() && !table.staticRefusal(hidden,binding).empty(),"C6k negative-only static eligibility");
                require(table.cube(hidden,binding,legal).type==J::Null && table.cube(hidden,binding,stale).type==J::Null &&
                    table.cube(visible,binding,stale).type==J::Null && table.cube(visible,binding,legal).a.size()==4,"C6k live comparison and recovery retained");
                J invalid[]={J(),parseJson("[null,40,-85]"),numbers(45.5,40,-85.5),numbers(45,40,0),
                    numbers(166,0,-166),numbers(-1,0,1),numbers(0,118,-118),numbers(1e30,0,-1e30),
                    numbers(std::numeric_limits<double>::infinity(),0,0),numbers(std::numeric_limits<double>::quiet_NaN(),0,0)};
                for(size_t i=0;i<sizeof(invalid)/sizeof(*invalid);++i)
                    require(!table.staticRefusal(invalid[i],binding).empty() && table.cube(invalid[i],binding,legal).type==J::Null,"C6k static cube refusal bounds/types");
                const char *fields[]={"status","source_save_sha256","phase","legal","visible"};
                for(int i=0;i<5;++i) {J broken=binding;broken[fields[i]]=J();require(table.staticRefusal(hidden,broken).empty(),"C6k malformed binding retains live path");}
                J broken=binding;broken["visible"].s.resize(1);require(table.staticRefusal(hidden,broken).empty(),"C6k short mask retains live path");
                broken=binding;broken["visible"].s[0]='x';require(table.staticRefusal(hidden,broken).empty(),"C6k malformed mask retains live path");
                broken=binding;broken["legal"]["player"]=false;require(table.staticRefusal(hidden,broken).empty(),"C6k malformed legal shape retains live path");
                source["sha256_raw16_le"]="wrong";require(!table.load(source) && table.staticRefusal(hidden,binding).empty(),"C6k corrupt table cannot fast refuse");
            }
            m4SelfTest();
            m3CommandSelfTest();
            m3ProviderSelfTest();
            m3ProgressSelfTest();
            resumeContractSelfTest();
            modEnableSelfTest();
            clientModSelectionSelfTest();
            Vfs v(args.count("--install") ? args["--install"] : "", args.count("--mods") ? args["--mods"] : "", "client/spec", profile);
            require(physicalSize("3834x2120").json().dump() == "[3834,2120]", "physical size parser");
            const char *badSizes[] = {"1", "0x2", "-1x2", "2x0", "2x3tail", "2x3x4", "16385x2", "4294967297x1"};
            for (unsigned i = 0; i < sizeof(badSizes) / sizeof(*badSizes); ++i) {
                bool rejected = false;
                try { physicalSize(badSizes[i]); } catch (...) { rejected = true; }
                require(rejected, "invalid physical size rejected");
            }
            UI odd(v, 3839, 2159, 2, false);
            require(odd.screen.json().dump() == "[1920,1080]" && odd.scale == 2, "C2-SCALE odd size ceiling");
            UI ui(v, 3840, 2160, 2, false);
            if(profile["provider_state"]["cold_frontend"].boolean()) {
                J coldProfile=profile;coldProfile["private_saves"]=J::object();coldProfile["play"]=true;
                m4PlayFrontSources(coldProfile);
                Vfs coldV(args["--install"],args["--mods"],"client/spec",coldProfile);
                UI coldUI(coldV,1920,1080,1,false);LuaHost coldLua(coldUI);
                coldLua.bootstrap();
                Node *cold=coldUI.create(parseXml("<Context ID='ColdPrivate'><Image ID='Icon'/></Context>"));
                require(coldLua.evaluate(cold,"Controls.Icon:SetTextureOffset({x=4,y=8}); include('InstanceManager'); include('IconSupport'); "
                    "include('SupportFunctions'); include('UniqueBonuses'); include('MapUtilities'); "
                    "return type(MapUtilities.GetBasicInfo)=='function' and UI.GetScratchDeal()==nil and Game==nil and Map==nil and Players==nil and "
                    "Teams==nil and type(PreGame)=='table' and type(Steam.GetCloudSaves())=='table' and UI.GetCurrentGameState()==-1 and "
                    "not pcall(function() UI.SelectUnit(nil) end)").boolean(),"native control surface must not expose a cold gamecore");
                require(!coldLua.coreHandle && !coldLua.providerState.has("loaded_state") && !coldProfile["m2"].boolean() && coldV.context("InGame")==NULL &&
                    cold->controls["Icon"]->textureOffset.json().dump()=="[4,8]","cold native surface retains M1 source and control boundaries");
                require(coldLua.nativeEnabled(), "control metadata test requires native handles");
                lua_State *fields = coldLua.contexts[cold].thread;
                lua_newtable(fields);
                for (int i = 1; i <= 2; ++i) { lua_newuserdata(fields, 1); lua_rawseti(fields, -2, i); }
                lua_setglobal(fields, "__controlMetadataKeys");
                require(coldLua.evaluate(cold,
                    "local opaque=__controlMetadataKeys; __controlMetadataKeys=nil; "
                    "local control,other=ContextPtr,Controls.Icon; local method,id=control.GetID,control:GetID(); "
                    "local keys={{},{},1,1.25,false,true,function() end,function() end, "
                    "coroutine.create(function() end),coroutine.create(function() end),control.CData,other.CData,opaque[1],opaque[2]}; "
                    "assert(#keys==14); local values={}; "
                    "for i,key in ipairs(keys) do assert(control[key]==nil and other[key]==nil); "
                    "values[i]={}; control[key]=values[i]; other[key]=false end; "
                    "control['1']='string'; assert(control[1]==values[3] and control['1']=='string'); control['1']=nil; "
                    "for i,key in ipairs(keys) do assert(control[key]==values[i] and other[key]==false); "
                    "control[key]=nil; assert(control[key]==nil and other[key]==false); "
                    "other[key]=nil; assert(other[key]==nil) end; "
                    "local function invalid(key) local plain={}; "
                    "local ok1,v1=pcall(function() return plain[key] end); "
                    "local ok2,v2=pcall(function() return control[key] end); "
                    "assert(ok1==ok2 and (not ok1 or v1==v2)); "
                    "assert(not pcall(function() plain[key]=true end)); "
                    "assert(not pcall(function() control[key]=true end)) end; invalid(nil); invalid(0/0); "
                    "control.GetID=false; assert(control.GetID==false); control.GetID=nil; "
                    "assert(type(control.GetID)=='function' and control:GetID()==id and method(control)==id); "
                    "assert(select('#',method({}))==0); "
                    "assert(control.NoSuchCameraTimerMethod==nil and not pcall(function() control:NoSuchCameraTimerMethod() end)); "
                    "return not pcall(function() control:SetUpdate(17) end)").boolean() && !cold->handlers.count("update"),
                    "native control metadata preserves Lua fields, key identity, isolation and method dispatch");
                Node *postChild = coldUI.create(parseXml("<Context ID='PostInitChild'/>"), cold, cold);
                require(coldLua.evaluate(cold,
                    "ContextPtr.PostInitTestLog={}; local log=ContextPtr.PostInitTestLog; "
                    "ContextPtr:SetPostInit(function() error('replaced postinit ran') end); "
                    "assert(select('#',ContextPtr:SetPostInit(function(...) assert(select('#',...)==0); log[#log+1]='post'; "
                    "ContextPtr:SetUpdate(function(...) assert(select('#',...)==1 and (...)==0.25); log[#log+1]='update' end); "
                    "return 'ignored' end))==0); "
                    "assert(not pcall(function() ContextPtr:SetPostInit(nil) end)); "
                    "assert(not pcall(function() ContextPtr:SetPostInit(17) end)); "
                    "assert(select('#',ContextPtr.SetPostInit({},function() error('wrong receiver ran') end))==0); "
                    "return #log==0").boolean(), "postinit registration is deferred and validates before replacing");
                coldLua.evaluate(postChild,
                    "local log=ContextPtr:LookUpControl('..').PostInitTestLog; "
                    "ContextPtr:SetPostInit(function(...) assert(select('#',...)==0); log[#log+1]='child-post' end); "
                    "ContextPtr:SetUpdate(function(dt) assert(dt==0.25); log[#log+1]='child-update' end); return nil");
                int postRef = cold->handlers["postinit"];
                coldUI.initialize(cold);
                require(coldLua.evaluate(cold,"return #ContextPtr.PostInitTestLog==0").boolean(),
                    "synchronous initialization does not deliver postinit");
                coldUI.tick(cold, 0.25);
                require(coldLua.evaluate(cold,"return table.concat(ContextPtr.PostInitTestLog,',')").str()==
                    "post,update,child-post,child-update" && !cold->handlers.count("postinit") && !postChild->handlers.count("postinit"),
                    "postinit precedes newly registered update and child step");
                lua_rawgeti(fields,LUA_REGISTRYINDEX,postRef);
                bool postReleased = !lua_isfunction(fields,-1); lua_pop(fields,1);
                require(postReleased,"consumed postinit releases its Lua registry reference");
                coldUI.tick(cold, 0.25);
                require(coldLua.evaluate(cold,"return table.concat(ContextPtr.PostInitTestLog,',')").str()==
                    "post,update,child-post,child-update,update,child-update", "postinit is consumed per registration");
                coldLua.evaluate(postChild,
                    "local log=ContextPtr:LookUpControl('..').PostInitTestLog; "
                    "ContextPtr:SetPostInit(function() log[#log+1]='later' end); return nil");
                coldLua.evaluate(cold,"local log=ContextPtr.PostInitTestLog; for i=#log,1,-1 do log[i]=nil end; return nil");
                coldUI.setHide(cold,true); coldUI.tick(cold,0.25);
                require(coldLua.evaluate(cold,"return #ContextPtr.PostInitTestLog==0").boolean() && postChild->handlers.count("postinit"),
                    "hidden ancestor defers postinit and update");
                coldUI.setHide(cold,false); postChild->hoverOnly=true; cold->hover=false; coldUI.tick(cold,0.25);
                require(coldLua.evaluate(cold,"return table.concat(ContextPtr.PostInitTestLog,',')").str()=="update" &&
                    postChild->handlers.count("postinit"),"mouse-over suppression retains pending postinit");
                cold->hover=true; coldUI.tick(cold,0.25); postChild->hoverOnly=false; cold->hover=false;
                require(coldLua.evaluate(cold,"return table.concat(ContextPtr.PostInitTestLog,',')").str()=="update,update,later,child-update" &&
                    !postChild->handlers.count("postinit"),"later registration runs only when the child becomes eligible");
                coldLua.evaluate(cold,
                    "local log=ContextPtr.PostInitTestLog; for i=#log,1,-1 do log[i]=nil end; "
                    "ContextPtr:SetPostInit(function() log[#log+1]='self'; "
                    "ContextPtr:SetPostInit(function() log[#log+1]='replacement' end) end); return nil");
                coldUI.tick(cold,0.25); coldUI.tick(cold,0.25);
                require(coldLua.evaluate(cold,"return table.concat(ContextPtr.PostInitTestLog,',')").str()==
                    "self,update,child-update,update,child-update" && !cold->handlers.count("postinit"),
                    "post-call clear removes a callback's own replacement");
                coldLua.evaluate(cold,
                    "local log=ContextPtr.PostInitTestLog; for i=#log,1,-1 do log[i]=nil end; "
                    "ContextPtr:SetPostInit(function() log[#log+1]='error'; error('postinit-test-error') end); return nil");
                size_t postError = coldLua.calls.a.size();
                coldUI.tick(cold,0.25); coldUI.tick(cold,0.25);
                require(coldLua.evaluate(cold,"return table.concat(ContextPtr.PostInitTestLog,',')").str()==
                    "error,update,child-update,update,child-update" && !cold->handlers.count("postinit") &&
                    coldLua.calls[postError]["phase"].str()=="postinit" && !coldLua.calls[postError]["completed"].boolean() &&
                    coldLua.calls[postError]["diagnostic"].str().find("postinit-test-error")!=std::string::npos,
                    "caught postinit error is reported, consumed and does not prevent update or children");
                coldLua.evaluate(cold,"ContextPtr:ClearUpdate(); ContextPtr.PostInitTestLog=nil; return nil");
                coldLua.evaluate(postChild,"ContextPtr:ClearUpdate(); return nil");
                c4lQueryObservationSelfTest(coldLua,cold);
                c6CameraSelfTest(coldLua);
                play3dCameraSelfTest(coldLua);
                playMapControlsSelfTest(coldLua);
                playPathfinderSelfTest(coldLua,cold);
            }
            c4pSelfTest(ui);
            Node *a = ui.create(parseXml("<Context ID='A'/>"));
            Node *b = ui.create(parseXml("<Context ID='B'><Instance Name='Row'><Box ID='RowRoot' Size='10,20'/></Instance>"
                "<Container ID='Rows'/><CheckBox ID='Check'/><Slider ID='Slider' Size='100,20'><Shuttle Size='20,20'/></Slider></Context>"), a, a);
            Node *label = ui.create(parseXml("<Button ID='Probe'/>"), a, a);
            LuaHost lua(ui);
            require(lua.contexts.empty(), "LA1 enum test starts before any context installation");
            J enumValues = lua.evaluate(a,
                "assert(GameViewTypes.NONE==nil and EndGameTypes.technology==nil and NetKicked.UNKNOWN==nil); "
                "local tables={GameViewTypes=GameViewTypes,EndGameTypes=EndGameTypes,NetKicked=NetKicked}; "
                "for name,t in pairs(tables) do assert(type(t)=='table' and getmetatable(t)==nil); "
                "for k,v in pairs(t) do assert(type(k)=='string' and type(v)=='number' and v==math.floor(v)) end end; return tables");
            J enumExpected = jsonFile("client/spec/la1-exe-enums.json")["tables"];
            require(enumValues.dump() == enumExpected.dump() && enumValues["GameViewTypes"].o.size() == 3 &&
                    enumValues["EndGameTypes"].o.size() == 11 && enumValues["NetKicked"].o.size() == 7,
                    "LA1 fresh context installer: exact 21 integer values and key sets");
            c5zHotkeySelfTest(lua,a);
            mapPreviewSelfTest(lua,a);
            if(lua.providerState["cold_frontend"].boolean()) {
                bool had=v.profile.has("private_saves");J saved=v.profile["private_saves"];
                v.profile["private_saves"]=J::object();
                require(lua.evaluate(a,"return type(Steam.GetCloudSaves())=='table' and next(Steam.GetCloudSaves())==nil and "
                    "UI.GetCurrentGameState()==-1 and UI.GetScratchDeal()==nil and not pcall(function() return Steam.UnknownPrivateSaveMember end)").boolean(),
                    "cold private menu exposes only its qualified save services");
                if(had) v.profile["private_saves"]=saved;else v.profile.o.erase("private_saves");
            }
            m3PopupSelfTest(ui);
            m3InputSelfTest(ui, lua, a);
            require(lua.evaluate(a, "sentinel=7; return type(MapModData)=='table' and MapModData.UI_bc1==nil").boolean(),
                    "MapModData missing field is nil");
            require(lua.evaluate(b, profile["provider_state"]["cold_frontend"].boolean() ?
                    "return sentinel==nil and Game==nil and Map==nil and Players==nil and Teams==nil and type(PreGame)=='table'" :
                    "return sentinel==nil and type(Game)=='table' and type(PreGame)=='table'").boolean(),
                    "context isolation and exposure boundary");
            require(lua.evaluate(a, "MapModData.UI_bc1={}; return MapModData.UI_bc1~=nil").boolean(),
                    "MapModData mutable Lua state");
            require(lua.evaluate(a, "Controls.Probe:SetHide(true); return Controls.Probe:IsHidden() and not ContextPtr:IsHidden()").boolean()
                    && label->hidden && !a->hidden, "bound control dispatch preserves receiving control");
            require(lua.evaluate(b, "local calls=0; Controls.Check:RegisterCheckHandler(function() calls=calls+1 end); "
                "Controls.Slider:RegisterSliderCallback(function() calls=calls+1 end); Controls.Check:SetCheck(0); Controls.Slider:SetValue(2); "
                "return calls==0 and Controls.Check:IsChecked() and Controls.Slider:GetValue()==1").boolean(), "silent programmatic composite setters");
            require(lua.evaluate(b, "local out={sentinel=17}; local root=ContextPtr:BuildInstanceForControl('Row',out,Controls.Rows); "
                "local ok=type(root)=='table' and out.sentinel==17 and Controls.RowRoot==nil and out.RowRoot:GetSizeY()==20; "
                "Controls.Rows:DestroyAllChildren(); return ok and not pcall(function() out.RowRoot:SetHide(false) end)").boolean(),
                "instance output ownership and stale handle rejection");
            require(lua.evaluate(a, "return UI.GetVersionInfo()=='1.0.3.279 (403694)' and select('#',Network.IsConnectedToSteam())==0").boolean(),
                    "version and absent-interface arity");
            require(lua.evaluate(a, "return UIManager:SetUICursor(1)==0 and UIManager:SetUICursor(0)==1 and UI:CheckForCommandLineInvitation()==false").boolean(),
                    "cursor round trip and invitation guard");
            require(lua.evaluate(a, "return not pcall(Steam.SetOverlayNotificationPosition,'invalid')").boolean(),
                    "absent Steam still validates options");
            require(lua.evaluate(a, "local e=LuaEvents.Test; local calls=0; e(false,false); local function f(a,b) "
                "assert(a==false and b==false); calls=calls+1 end; assert(e.Add(f)==f and calls==0); "
                "e.Add(f); assert(e.Count()==2 and e.CallImmediate==nil); e(false,false); assert(calls==2); "
                "e.RemoveAll(); e.Add(function() error('controlled bus failure') end); return not pcall(e.Call,false,false)").boolean(),
                "LuaEvents synchronous no-replay, duplicate/local count and error propagation");
            lua.evaluate(a, "Events.SystemUpdateUI(6,'MainMenu'); Events.SystemUpdateUI(6,'MainMenu'); return nil");
            require(lua.pending.size() == 2, "system posts must retain distinct queue records"); lua.pending.clear();
            requireOutputPath("client/out/userdata/test.db");
            bool rejected = false;
            try { requireOutputPath("../unsafe.db"); } catch (...) { rejected = true; }
            require(rejected, "user-data write boundary");
            if (profile.has("database")) {
                require(lua.evaluate(a, "local q=DB.CreateQuery('SELECT ? AS value'); local first=q(7); "
                    "assert(first().value==7 and first()==nil and first().value==7); local second=q(9); "
                    "assert(first().value==9 and second()==nil); local r=DB.Query('SELECT NULL AS empty, 0 AS id')(); "
                    "assert(r.empty==nil and r.id==0 and type(getmetatable(r))=='table'); r.id=8; "
                    "assert(not pcall(function() r.new=1 end)); "
                    "assert(not pcall(DB.Query,'DELETE FROM Civilizations')); "
                    "local t=GameInfo.Civilizations; local row=t[14]; "
                    "assert(type(t)=='userdata' and row==t.CIVILIZATION_ROME and row==t({ID=14})()); "
                    "assert(not pcall(t,{Playable=true})); assert(not pcall(DB.Query,'SELECT ?',{})); "
                    "local it=t({ID=-1}); return it()==nil and it()==nil and GameInfo.AbsentTable==nil").boolean(),
                    "C2-DB retained cursors, row rules, cache identity, exhaustion and read-only boundary");
                lua.bootstrap();
                require(lua.effects["pregame_loads"].a.size() == 1 && lua.pregame["slots"].o.size() == 64,
                        "pregame bootstrap before any FrontEnd construction");
                require(lua.evaluate(a, "local civ=PreGame.GetCivilization(0); assert(civ==14); "
                    "assert(PreGame.GetLeaderName(0)==''); PreGame.SetCivilization(0,999); "
                    "assert(PreGame.GetCivilization(0)==-1); "
                    "assert(select('#',PreGame.LoadPreGameSettings())==0); "
                    "return PreGame.GetCivilization(0)==civ and not pcall(PreGame.GetCivilization,64)").boolean(),
                    "pregame repeated load, advanced civilization, empty overrides and slot bounds");
                require(lua.pending.empty(), "settings provider must not post RestoreUI");
                require(lua.evaluate(a, "return select('#',OptionsManager.GetMaxResolution())==2 and "
                    "select('#',OptionsManager.GetWindowResolution_Cached())==2 and "
                    "type(OptionsManager.GetFullscreen_Cached())=='boolean' and "
                    "OptionsManager.GetTurnNotifySmtpPassword_Cached()=='' and "
                    "not pcall(function() OptionsManager.CommitGameOptions() end)").boolean(), "Options getter arity and unsupported commit");
                bool lookupLocation = false, callLocation = false;
                for (size_t i = 0; i < lua.calls.a.size(); ++i) {
                    const J &call = lua.calls[i];
                    bool located = call.has("source") && call["line"].num() > 0 && call["diagnostic"].type == J::String;
                    if (call["api"].str() == "OptionsManager.CommitGameOptions") lookupLocation = located;
                    if (call["api"].str() == "Steam.SetOverlayNotificationPosition") callLocation = located;
                }
                require(lookupLocation && callLocation, "caught provider lookup/invocation keep Lua callsite");
                lua.providerState["enabled_pairs"] = J::array();
                lua.providerState["eligible_packages"] = J::array();
                lua.providerState["relationship_tables"] = parseJson("{\"ModRelationships\":[{\"ModID\":\"fixture-mod\",\"Version\":1,\"Type\":2,"
                    "\"RelModId\":\"missing-dependency\",\"MinVersion\":1,\"MaxVersion\":1}],\"DlcRelationships\":[],\"GameVersionRelationships\":[],\"ModProperties\":[]}");
                require(lua.evaluate(a, "return Modding.CanEnableMod({{'fixture-mod',1,Controls.Probe}})[1]==3").boolean(),
                        "computed missing dependency uses mod/version pair, not caller's extra button");
            }
            puts("PASS parser/hash/loader rejection self-checks");
            {
                J savedPlay=v.profile["play"];v.profile["play"]=false;
                UI tips(v, 3840, 2160, 2, false); LuaHost host(tips);
                Node *basic = tips.create(parseXml("<Context ID='Basic'><Container ID='Root'/><Container ID='Store'/>"
                    "<Label ID='Text'/><Grid ID='Grid'/><Button ID='Target'/></Context>"));
                host.evaluate(basic, "TTManager:RegisterBasicControls(Controls.Root,Controls.Store,Controls.Text,Controls.Grid); return nil");
                Node *owner = tips.create(parseXml("<Context ID='Owner'><ToolTipType Name='Tip'><Grid ID='TipGrid'>"
                    "<Label ID='TipLabel'/></Grid></ToolTipType></Context>"), basic, basic, "TipOwner");
                require(tips.tooltipTypes.size() == 1 && tips.tooltipTypes["Tip"]->parent == tips.tipContainer &&
                    tips.tooltipTypes["Tip"]->owner == owner && tips.tooltipTypes["Tip"]->hidden && owner->children.empty(), "tooltip declaration ownership and hidden attachment");
                tips.tipTarget = basic->controls["Target"];
                require(host.evaluate(basic, "return not pcall(function() Controls.Target:SetToolTipString('changed') end)").boolean() &&
                    tips.tooltipRefresh.a.size() == 1, "non-play active tooltip refresh remains diagnosed with notification");
                v.profile["play"]=savedPlay;
            }
            return 0;
        }
        if (args.count("--vectors") || args.count("--loader-tests")) {
            Vfs v(args["--install"], args["--mods"], "client/spec", profile);
            J output = args.count("--vectors") ? runVectors(v, jsonFile(args["--vectors"]))
                                               : loaderTests(v, "client/spec");
            puts(output.dump().c_str());
            if (args.count("--loader-tests"))
                for (size_t i = 0; i < output["tests"].a.size(); ++i)
                    if (output["tests"][i]["status"].str() != "PASS")
                        return 1;
            return 0;
        }
        if (args.count("--c4-vectors")) {
            Vfs v(args["--install"], args["--mods"], "client/spec", profile);
            puts(runC4Vectors(v, jsonFile(args["--c4-vectors"])).dump().c_str()); return 0;
        }
        if (args.count("--sv-vectors")) {
            Vfs v(args["--install"], args["--mods"], "client/spec", profile);
            puts(runSvVectors(v, jsonFile(args["--sv-vectors"])).dump().c_str()); return 0;
        }
        if (args.count("--m2") || args.count("--sv")) {
            profile["client_mod_exclusions"] = clientModExclusions();
            return runM2(args, profile, physical);
        }
        if (args.count("--m1")) {
            require(args.count("--install") && args.count("--mods"), "--m1 requires --install and --mods");
            Vfs v(args["--install"], args["--mods"], "client/spec", profile);
            require(profile.type == J::Object, "M1 requires explicit --profile (client/tools/m1_profile.py)");
            UI ui(v, physical.x, physical.y);
            LuaHost lua(ui);
            lua.bootstrap();
            ui.bootstrapTooltips();
            ui.loadContext("FrontEnd", NULL);
            ui.initialize(ui.root);
            lua.pump();
            ui.layout(ui.root);
            bool capture = args.count("--screenshot") != 0;
            Renderer render((unsigned)physical.x, (unsigned)physical.y, 2, !capture);
            int captured = 0;
            bool running = true;
            LARGE_INTEGER frequency, previous;
            QueryPerformanceFrequency(&frequency);
            QueryPerformanceCounter(&previous);
            render.probe["clock"] = "QPC elapsed seconds; native delta units remain MEASURE-TIME";
            render.probe["capture_input"] = "no hover/click stimulus in screenshot mode";
            render.probe["capture_frames"] = J::array();
            render.probe["capture_visibility"] = capture ? "hidden own window; exact D3D11 backbuffer" : "visible own window";
            if (capture) {
                require(args["--screenshot"].size() >= 4 && lower(args["--screenshot"]).substr(args["--screenshot"].size() - 4) == ".png", "screenshot path must end in .png");
                render.probe["capture_settle_ms"] = 600; render.probe["capture_interval_ms"] = 600;
                Sleep(600);
            }
            while (running) {
                MSG msg;
                while (PeekMessageW(&msg, NULL, 0, 0, PM_REMOVE)) {
                    if (msg.message == WM_QUIT) {
                        running = false;
                        break;
                    }
                    if (msg.hwnd == render.window && !capture) windowInput(ui, msg);
                    TranslateMessage(&msg);
                    DispatchMessageW(&msg);
                }
                if (!running)
                    break;
                LARGE_INTEGER now;
                QueryPerformanceCounter(&now);
                ui.tick(ui.root, double(now.QuadPart - previous.QuadPart) / frequency.QuadPart);
                previous = now;
                render.begin();
                ui.draw(render, ui.root); // C2-LAYOUT-10: ordinary root traversal, physical viewport still bounds rasterization.
                // Preserve the real frame; complete eager diagnostics stay in JSON and exit status.
                if (capture) {
                    std::string path = args["--screenshot"];
                    if (captured) path.insert(path.size() - 4, "-" + J(captured + 1).dump());
                    render.screenshot(path);
                    J frame = J::object(); frame["file"] = path; frame["sha256"] = hash(readFile(path));
                    frame["qpc_ticks"] = (double)now.QuadPart; frame["qpc_frequency"] = (double)frequency.QuadPart;
                    render.probe["capture_frames"].add(frame); ++captured;
                }
                render.present();
                if ((capture && captured == 3) || lua.closeRequested)
                    break;
                lua.pump();
                Sleep(capture ? 600 : 16);
            }
            std::string tree = args.count("--dump-tree") ? args["--dump-tree"] : "client/out/m1-tree.json";
            writeText(tree, ui.dump(ui.root).dump() + "\n");
            writeText("client/out/m1-tooltip-tree.json", ui.dump(ui.tooltipContext).dump() + "\n");
            ui.destroy(ui.root);
            ui.destroy(ui.tooltipContext);
            writeText("client/out/m1-missing.json", ui.missing.dump() + "\n");
            writeText("client/out/m1-calls.json", lua.calls.dump() + "\n");
            writeText(args.count("--dump-providers") ? args["--dump-providers"] : "client/out/m1-providers.json", lua.calls.dump() + "\n");
            writeText("client/out/m1-provider-state.json", lua.providerState.dump() + "\n");
            writeText("client/out/m1-pregame.json", lua.pregame.dump() + "\n");
            writeText("client/out/m1-provider-effects.json", lua.effects.dump() + "\n");
            writeText("client/out/m1-lua.json", lua.executed.dump() + "\n");
            writeText("client/out/m1-assets.json", v.reads.dump() + "\n");
            writeText("client/out/m1-mounts.json", v.mountReport().dump() + "\n");
            writeText("client/out/m1-profile.json", render.probe.dump() + "\n");
            J includes = J::array();
            for (size_t i = 0; i < v.includeList.size(); ++i)
                includes.add(v.includeList[i]);
            writeText("client/out/m1-include-list.json", includes.dump() + "\n");
            writeText("client/out/m1-unresolved-includes.json", v.unresolvedIncludes.dump() + "\n");
            printf("M1 %s: %u diagnostics, %u Lua chunks\n",
                   ui.missing.a.empty() ? "RENDERED / NOT VERIFIED" : "PARTIAL",
                   (unsigned)ui.missing.a.size(), (unsigned)lua.executed.a.size());
            return ui.missing.a.empty() ? 0 : 2;
        }
        if (args.count("--inspect-data")) {
            Vfs v(args["--install"], args["--mods"], "client/spec", profile);
            Xml x = v.xml(args["--inspect-data"]);
            J result = J::object();
            result["tag"] = x.tag;
            result["children"] = J::array();
            for (size_t i = 0; i < x.children.size(); ++i) {
                J c = J::object();
                c["tag"] = x.children[i].tag;
                for (std::map<std::string, std::string>::const_iterator a = x.children[i].attr.begin();
                     a != x.children[i].attr.end(); ++a)
                    c[a->first] = a->second;
                c["children"] = (int)x.children[i].children.size();
                result["children"].add(c);
            }
            puts(result.dump().c_str());
            return 0;
        }
        if (args.count("--xml-tree") || args.count("--lua-init")) {
            Vfs v(args["--install"], args["--mods"], "client/spec", profile);
            UI ui(v, physical.x, physical.y);
            ui.loadContext("FrontEnd", NULL);
            ui.layout(ui.root);
            if (args.count("--lua-init")) {
                LuaHost lua(ui);
                ui.initialize(ui.root);
                lua.pump();
                writeText("client/out/lua-calls.json", lua.calls.dump() + "\n");
                writeText("client/out/lua-execution.json", lua.executed.dump() + "\n");
            }
            writeText("client/out/xml-tree.json", ui.dump(ui.root).dump() + "\n");
            writeText("client/out/xml-missing.json", ui.missing.dump() + "\n");
            writeText("client/out/xml-assets.json", v.reads.dump() + "\n");
            writeText("client/out/m1-mounts.json", v.mountReport().dump() + "\n");
            printf("XML tree built; %u issues\n", (unsigned)ui.missing.a.size());
            return 0;
        }
        Renderer render((unsigned)physical.x, (unsigned)physical.y, 2, args.count("--visible") != 0);
        render.begin();
        render.box(Rect(20, 20, 120, 80), Color(0.2, 0.4, 0.6), Rect(0, 0, ceil(physical.x / 2), ceil(physical.y / 2)));
        if (args.count("--screenshot"))
            render.screenshot(args["--screenshot"]);
        render.present();
        writeText("client/out/probe.json", render.probe.dump() + "\n");
        puts(render.probe.dump().c_str());
        return 0;
    } catch (const std::exception &e) {
        fprintf(stderr, "FAIL: %s\n", e.what());
        return 1;
    }
}
