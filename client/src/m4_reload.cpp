#include "c5w_memory.h"
#include "m4.h"
#include "m2.h"
#include "sv_gate.h"
#include "sv_draw.h"
#include "../../host/core/civ5core64.h"
namespace c3 {
class LibraryLifetime {
    HMODULE module;
  public:
    LibraryLifetime(const J &profile):module(NULL) {
        std::string path=profile["core"]["bundle"].str()+"/civ5core64.dll";
        requireOutputPath(path);
        const J &files=profile["core"]["bundle_files"];
        for(auto it=files.o.begin();it!=files.o.end();++it)
            require(hash(readFile(profile["core"]["bundle"].str()+"/"+it->first))==it->second["sha256"].str(),"C7d retained bundle identity mismatch: "+it->first);
        std::replace(path.begin(),path.end(),'/','\\');
        svDiskGate("C7d retained core library");memoryGate("C7d retained core library");
        module=LoadLibraryExW(wide(path).c_str(),NULL,LOAD_WITH_ALTERED_SEARCH_PATH);
        require(module!=NULL,"C7d retained core library load failed");
    }
    ~LibraryLifetime() { if(module) FreeLibrary(module); }
};
J m4Client(const std::string &,const std::string &);
void m4PrepareReload(LuaHost &lua) {
    const J &request=lua.providerState["m4_load_request"];
    if(request.type!=J::Object) return;
    require(lua.contexts.empty(),"reload requires every client context closed first");
    lua.pending.clear();lua.subscribers.clear();lua.ui.popups.clear();lua.ui.modals.clear();lua.ui.pendingModalRemoval.clear();lua.ui.focus=NULL;
    auto prepare=(decltype(&civ5core_lua_prepare_reload))GetProcAddress(GetModuleHandleA("civ5core64.dll"),"civ5core_lua_prepare_reload");
    auto error=(decltype(&civ5core_last_error))GetProcAddress(GetModuleHandleA("civ5core64.dll"),"civ5core_last_error");
    require(prepare && error,"CL9 teardown API missing");
    const char *raw=prepare(lua.coreHandle,lua.state);if(!raw) throw std::runtime_error(error());J receipt=parseJson(std::string(raw));
    lua.providerState["synchronous_gameevents_bridge"]=false;
    receipt["client_contexts_closed"]=true;receipt["client_listeners_updates_cleared"]=true;
    receipt["next"]=request;receipt["client"]=lua.providerState["m4_load_client"];
    writeText("client/out/m4-next.json",receipt.dump()+"\n");
}
static void archive(const std::string &label) {
    std::string folder="client/out/"+label;requireOutputPath(folder+"/.check");
    require(CreateDirectoryW(wide(folder).c_str(),NULL)!=0,"fresh generation archive required");
    WIN32_FIND_DATAW data;HANDLE search=FindFirstFileW(L"client/out/*",&data);require(search!=INVALID_HANDLE_VALUE,"generation output enumeration");
    std::vector<std::string> paths;
    do {
        std::string name=utf8(data.cFileName);
        if(data.dwFileAttributes & FILE_ATTRIBUTE_DIRECTORY) continue;
        bool owned=name.find("m2-")==0 || name.find("m3-")==0 || name.find("m4-")==0 || name.find("sv-")==0 || name.find("mod-properties")==0 ||
            name=="c7d-loadscreen.json" || name=="c7d-loadscreen-options.json" || name=="c7d-frontend.json";
        if(!owned || name.find("profile.json")!=std::string::npos || name=="m2-source-freeze.json" || name=="m2-deployment.json" || name=="sv-storage.json") continue;
        require(!(data.dwFileAttributes & FILE_ATTRIBUTE_REPARSE_POINT),"generation output reparse refused");paths.push_back(name);
    }while(FindNextFileW(search,&data));DWORD end=GetLastError();FindClose(search);require(end==ERROR_NO_MORE_FILES,"generation enumeration failed");
    for(size_t i=0;i<paths.size();++i) require(MoveFileExW(wide("client/out/"+paths[i]).c_str(),wide(folder+"/"+paths[i]).c_str(),MOVEFILE_WRITE_THROUGH)!=0,"generation archive move failed");
}
void m4PlayFrontSources(J &profile) {
    require(!profile["m2"].boolean() && !profile.has("c4j_vfs"),"play MainMenu requires the prepared M1 source profile");
    profile["provider_state"]["native_surface"]=true;
    // C7c selected Assets source; Vfs::read retains its M1 manifest size/hash check.
    const std::string source="game/Assets/Gameplay/Lua/MapUtilities.lua";
    J &entries=profile["root_entries"];
    for(size_t i=0;i<entries.a.size();++i) if(entries[i].str()==source) return;
    entries.add(source);
}
static J frontList(const std::map<std::string,std::string> &args,const J &initial,Vec physical,const std::string &failure="",bool menu=false) {
    J profile=initial,rows=m4List(m4Root(initial),false);
    if(menu && failure.empty()) {
        require(args.count("--front-profile"),"play MainMenu requires the prepared M1 profile (--front-profile)");
        requireOutputPath(args.find("--front-profile")->second);
        profile=jsonFile(args.find("--front-profile")->second);
        profile["private_saves"]=initial["private_saves"];profile["core"]=initial["core"];profile["play"]=true;
        m4PlayFrontSources(profile);
    }
    profile["provider_state"]["cold_frontend"]=true;
    if(profile["m2"].boolean())
        profile["provider_state"]["loaded_state"]=parseJson("{\"loaded_game\":false,\"application_state\":null,\"city_screen_up\":false}");
    for(size_t i=0;i<rows.a.size();++i) if(rows[i]["kind"].str()=="manual") profile["private_selection"]=rows[i]["name"];
    require(!failure.empty() || menu || profile["private_selection"].type==J::String,"fresh LoadMenu needs a published private manual checkpoint");
    Vfs v(args.find("--install")->second,args.find("--mods")->second,"client/spec",profile);
    UI ui(v,physical.x,physical.y);Renderer renderer((unsigned)physical.x,(unsigned)physical.y,ui.scale,false,profile["play"].boolean());c5wMemoryStart(&renderer);
    LuaHost lua(ui);SvScene scene;lua.bootstrap();
    ui.bootstrapTooltips();
    if(menu && failure.empty()) {
        // The front end uses its verified M1 source envelope; the loaded world retains its separate M2 profile.
        ui.loadContext("FrontEnd",NULL);ui.initialize(ui.root);lua.pump();ui.layout(ui.root);
    } else {
        Node *root=ui.create(parseXml("<Context ID='SinglePlayerScreen' Size='Full,Full'/>"),NULL,NULL,"SinglePlayerScreen");
        Xml declaration=parseXml("<Context ID='LoadMenu' FileName='LoadMenu' Hidden='1'/>");
        Node *loadMenu=ui.loadContext("LoadMenu",root,&declaration);ui.initialize(root);ui.queue(loadMenu,57);lua.pump();ui.layout(root);
    }
    if(!failure.empty()) m4Error(lua,failure);
    std::string interactionFailure;
    try { m4Interact(ui,lua,renderer,scene,menu && failure.empty()?"play-front":failure.empty()?"select":args.count("--m4-error-preview")?"recover-test":"recover"); }
    catch(const std::exception &e) { interactionFailure=e.what(); }
    J result=J::object();result["next"]=lua.providerState["m4_load_request"];result["client"]=lua.providerState["m4_load_client"];
    result["ui"]=jsonFile("client/out/m4-ui.json");result["missing"]=ui.missing;result["calls"]=lua.calls;
    writeText("client/out/c7d-frontend.json",result.dump()+"\n");
    ui.destroy(ui.root);if(ui.tooltipContext) ui.destroy(ui.tooltipContext);
    require(interactionFailure.empty(),interactionFailure);
    return result;
}
int runM4(const std::map<std::string,std::string> &original,const J &initial,Vec physical) {
    require(!original.count("--m3") && !original.count("--m2-resume"),"C7d never resumes a turn");
    require(original.count("--core-output") && original.count("--install") && original.count("--mods"),"C7d requires a fresh output and explicit DATA roots");
    LibraryLifetime library(initial); // Keep generation IDs and native service code alive across orderly core closes.
    std::map<std::string,std::string> args=original;args["--m4-generation"]="0";
    J profile=initial,history=J::array();std::string base=original.find("--core-output")->second;
    require(!(original.count("--m4-screen") && original.count("--m4-storage-only")),"choose full LoadScreen or explicit isolated persistence diagnostics");
    if(!original.count("--m4-storage-only")) {
        args["--m4-screen"]="1";
        const J windows=jsonFile("client/spec/c7c-windows.json");J record=J::object();record["id"]="C7d-LoadScreen";
        record["request"]="LoadScreen";record["route"]="C7d private load lifecycle";record["phase"]="fresh attached generation";
        for(size_t i=0;i<windows["windows"].a.size();++i) if(windows["windows"][i]["context"].str()=="LoadScreen") {
            const char *kinds[]={"xml","lua"};
            for(int k=0;k<2;++k) {
                const J &file=windows["windows"][i]["source"][kinds[k]]["winner"];
                record[kinds[k]]=J::array();record[kinds[k]].add(file["path"]);record["source_hashes"][file["path"].str()]=file["sha256"];
            }
        }
        require(!record["xml"].a.empty() && !record["lua"].a.empty(),"C7c LoadScreen selected sources absent");
        profile["context_manifest"]["contexts"].add(record);
    }
    profile["core"]["save"]["path"]=m4Root(profile)+"/imports/AutoSave_Post_0128 BC-0800.Civ5Save";
    const bool play=original.find("--m4")->second=="play";
    if(play) {
        // C5z: the owner's game. --play-save NAME = a published private save of that name; --play-save PATH.Civ5Save =
        // that save imported once into the private imports folder (generation 0 loads it); none = the original MainMenu.
        profile["play"]=true;args["--play"]="1";
        std::string choice=original.count("--play-save")?original.find("--play-save")->second:"";
        std::string root=m4Root(profile);
        if(choice.empty()) {
            J next=frontList(original,profile,physical,"",true);
            if(next["next"].type!=J::Object) return 0;  // the owner closed the window at the menu
            archive("frontend");profile["core"]["save"]=next["next"];profile["private_load"]=next["client"].type==J::Object;profile["private_restore"]=next["client"];
        } else if(lower(choice).size()>9 && lower(choice).substr(lower(choice).size()-9)==".civ5save") {
            std::string name=choice.substr(choice.find_last_of("/\\")+1),target=root+"/imports/"+name;
            m4Name(name);m4Path(root,target,false);
            if(GetFileAttributesW(wide(target).c_str())==INVALID_FILE_ATTRIBUTES)
                require(CopyFileW(wide(choice).c_str(),wide(target).c_str(),TRUE)!=0,"--play-save: cannot import "+choice);
            profile["core"]["save"]["path"]=target;profile["core"]["save"]["sha256"]=hash(readFile(target));
        } else {
            J row;
            for(int automatic=0;automatic<2;++automatic) { J rows=m4List(root,automatic!=0);for(size_t i=0;i<rows.a.size();++i) if(rows[i]["name"].str()==choice || rows[i]["path"].str()==choice) row=rows[i]; }
            require(row.type==J::Object,"--play-save: no published private save named "+choice);
            J client=m4Client(root,row["path"].str());m4Producer(profile,client);
            profile["core"]["save"]=row;profile["private_load"]=true;profile["private_restore"]=client;
        }
    }
    if(original.find("--m4")->second=="fresh" || original.find("--m4")->second=="fresh-reload") {
        J next=frontList(original,profile,physical);
        require(next["next"].type==J::Object,"fresh LoadMenu did not select a private checkpoint");
        archive("frontend");profile["core"]["save"]=next["next"];profile["private_load"]=true;profile["private_restore"]=next["client"];
    }
    args["--save"]=profile["core"]["save"]["path"].str();
    for(unsigned generation=0;generation<(play?256u:8u);++generation) {
        if(play) { args.erase("--sv");args.erase("--sv-loaded"); }  // C5z: the live world, whatever view the save recorded
        else if(profile["private_load"].boolean()) {
            const J &view=profile["private_restore"]["strategic"];
            require(view["enabled"].type==J::Bool,"private saved view mode required");
            if(view["enabled"].boolean()) { args["--sv"]="1";args["--sv-loaded"]="1"; }
            else { args.erase("--sv");args.erase("--sv-loaded"); }
        }
        profile["private_generation"]=(int)generation;
        profile["private_output"]=args["--core-output"];
        DeleteFileW(L"client/out/c5z-play-exit.json");
        int result=2;std::string failure;
        try { result=runM2(args,profile,physical); }
        catch(const std::exception &e) { failure=e.what(); }
        J row=J::object();row["generation"]=generation;row["core"]=jsonFile("client/out/m2-core.json");
        if(GetFileAttributesW(L"client/out/m4-ui.json")!=INVALID_FILE_ATTRIBUTES) row["ui"]=jsonFile("client/out/m4-ui.json");
        row["result"]=result;
        if(failure.empty() && row["ui"]["status"].str()=="FAIL") failure=row["ui"]["error"].str();
        row["failure"]=failure;
        history.add(row);writeText("client/out/c7d-generations.json",history.dump()+"\n");
        J next;
        if(!failure.empty()) {
            require(profile["private_load"].boolean() || row["ui"]["load"].type==J::Object,failure);
            require(row["core"]["close_success"].boolean() || row["core"]["no_live_handle_created"].boolean(),"failed generation must close before recovery menu");
            archive("failed-generation-"+J(generation).dump());
            next=frontList(original,initial,physical,failure);
            writeText("client/out/c7d-recovery.json",next.dump()+"\n");
            if(next["next"].type!=J::Object) return 2;
        } else if(play && GetFileAttributesW(L"client/out/m4-next.json")==INVALID_FILE_ATTRIBUTES) {
            // C5z: GameMenu -> Exit to Main Menu returns to the original MainMenu; any other exit ends the client.
            J exit=GetFileAttributesW(L"client/out/c5z-play-exit.json")!=INVALID_FILE_ATTRIBUTES?jsonFile("client/out/c5z-play-exit.json"):J();
            if(exit["reason"].str()!="main_menu") return 0;
            archive("generation-"+J(generation).dump());
            J menu=initial;menu["play"]=true;next=frontList(original,menu,physical,"",true);
            if(next["next"].type!=J::Object) return 0;
            profile["core"]["save"]=next["next"];profile["private_load"]=next["client"].type==J::Object;profile["private_restore"]=next["client"];args["--save"]=next["next"]["path"].str();
            args["--m4-generation"]=J(generation+1).dump();args["--core-output"]=base+"-generation-"+J(generation+1).dump();
            require(CreateDirectoryW(wide(args["--core-output"]).c_str(),NULL)!=0,"fresh reload output required");
            continue;
        } else {
            if(GetFileAttributesW(L"client/out/m4-next.json")==INVALID_FILE_ATTRIBUTES) return result;
            next=jsonFile("client/out/m4-next.json");
        }
        require(row["core"]["close_success"].boolean() || row["core"]["no_live_handle_created"].boolean(),"old native generation did not close");
        archive("generation-"+J(generation).dump());
        profile["core"]["save"]=next["next"];profile["private_load"]=true;
        profile["private_restore"]=next["client"];args["--save"]=next["next"]["path"].str();
        args["--m4-generation"]=J(generation+1).dump();
        args["--core-output"]=base+"-generation-"+J(generation+1).dump();
        require(CreateDirectoryW(wide(args["--core-output"]).c_str(),NULL)!=0,"fresh reload output required");
    }
    throw std::runtime_error("private reload scenario exceeded generation bound");
}
}
