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
static J frontList(const std::map<std::string,std::string> &args,const J &initial,Vec physical,const std::string &failure="") {
    J profile=initial,rows=m4List(m4Root(initial),false);
    profile["provider_state"]["cold_frontend"]=true;
    profile["provider_state"]["loaded_state"]=parseJson("{\"loaded_game\":false,\"application_state\":null,\"city_screen_up\":false}");
    for(size_t i=0;i<rows.a.size();++i) if(rows[i]["kind"].str()=="manual") profile["private_selection"]=rows[i]["name"];
    require(!failure.empty() || profile["private_selection"].type==J::String,"fresh LoadMenu needs a published private manual checkpoint");
    Vfs v(args.find("--install")->second,args.find("--mods")->second,"client/spec",profile);
    UI ui(v,physical.x,physical.y);Renderer renderer((unsigned)physical.x,(unsigned)physical.y,ui.scale,false);c5wMemoryStart(&renderer);
    LuaHost lua(ui);SvScene scene;lua.bootstrap();
    ui.bootstrapTooltips();
    Node *root=ui.create(parseXml("<Context ID='SinglePlayerScreen' Size='Full,Full'/>"),NULL,NULL,"SinglePlayerScreen");
    Xml declaration=parseXml("<Context ID='LoadMenu' FileName='LoadMenu' Hidden='1'/>");
    Node *menu=ui.loadContext("LoadMenu",root,&declaration);ui.initialize(root);ui.queue(menu,57);lua.pump();ui.layout(root);
    if(!failure.empty()) m4Error(lua,failure);
    std::string interactionFailure;
    try { m4Interact(ui,lua,renderer,scene,failure.empty()?"select":args.count("--m4-error-preview")?"recover-test":"recover"); }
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
    if(original.find("--m4")->second=="fresh" || original.find("--m4")->second=="fresh-reload") {
        J next=frontList(original,profile,physical);
        require(next["next"].type==J::Object,"fresh LoadMenu did not select a private checkpoint");
        archive("frontend");profile["core"]["save"]=next["next"];profile["private_load"]=true;profile["private_restore"]=next["client"];
    }
    args["--save"]=profile["core"]["save"]["path"].str();
    for(unsigned generation=0;generation<8;++generation) {
        if(profile["private_load"].boolean()) {
            const J &view=profile["private_restore"]["strategic"];
            require(view["enabled"].type==J::Bool,"private saved view mode required");
            if(view["enabled"].boolean()) { args["--sv"]="1";args["--sv-loaded"]="1"; }
            else { args.erase("--sv");args.erase("--sv-loaded"); }
        }
        profile["private_generation"]=(int)generation;
        profile["private_output"]=args["--core-output"];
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
