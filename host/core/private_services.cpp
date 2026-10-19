// CL9 client persistence. Included after the attached-Lua bridges.
#include "../private_paths.h"
#include "../private_save_io.h"

namespace {
void cl9IO(bool ok) {if(!ok) throw std::runtime_error(coreError);}
void cl9IOBoundary() {
    if(!core) return;
    checkHandle(core->id,true);
    if(core->engine.choiceResponseActive) core->engine.choiceResponseInvalid=true;
    requireCore(!core->engine.choiceResponseActive && !core->engine.response.active,"private file service refused inside an answer callback");
}
std::string cl9StringMap(const std::map<std::string,std::string>& values) {
    std::string result="{";
    for(std::map<std::string,std::string>::const_iterator it=values.begin();it!=values.end();++it) {
        if(it!=values.begin()) result+=',';result+=jstr(it->first)+":"+jstr(it->second);
    }
    return result+"}";
}
std::string cl9HeaderJson(const std::string& path,const PrivateSaveHeader& header) {
    std::ostringstream time;time<<header.modifiedFiletime;
    std::map<std::string,std::string> identity=header.fields;
    if(identity.count("commands_path")) identity["commands_path"]=cl9private::utf8Path(identity["commands_path"]);
    return "{\"path\":"+jstr(cl9private::utf8Path(path))+",\"format\":"+jstr(header.original?"Civ5Save":"c5rt")
        +",\"layout\":"+num(header.layout)+",\"turn\":"+num(header.turn)
        +",\"active_player\":"+(header.original?"null":num(header.player))
        +",\"bytes\":"+cl3events::integer(header.bytes)+",\"modified_filetime\":"+jstr(time.str())
        +",\"checkpoint_sha256\":"+jstr(header.sha256)+",\"identity\":"+cl9StringMap(identity)
        +",\"metadata\":"+(header.metadataPresent?cl9StringMap(header.metadata):"null")
        +",\"metadata_status\":"+jstr(header.metadataPresent?(header.original?"embedded_header":"hash-bound"):"absent")
        +",\"description\":"+jstr(header.description)
        +",\"validation\":"+jstr(header.original?"header structure and SHA256 calculated; native payload not loaded":"header and file integrity; native payload not loaded")
        +",\"capabilities\":{\"cloud\":false,\"map_preview\":false,\"native_load_checked\":false}}";
}
std::string cl9MetaType(const char* table,int id) {
    Database::Results row;
    requireCore(core->db.Execute(row,(std::string("SELECT Type FROM ")+table+" WHERE ID=?").c_str()) && row.Bind(1,id) && row.Step(),
        "loaded metadata registry ID is absent");
    const char* value=row.GetText(0);requireCore(value!=NULL,"loaded metadata Type is NULL");return value;
}
std::map<std::string,std::string> cl9SessionMetadata() {
    std::map<std::string,std::string> result;
    CvInterfacePtr<ICvGame1> game(core->context->GetGame());
    CvInterfacePtr<ICvPreGame1> pre(core->context->GetPreGame());PlayerTypes p=(PlayerTypes)core->player;
    result["Producer"]="civ5core64.dll";result["Layout"]="2";
    result["TurnNumber"]=num(game->GetGameTurn());result["ActivePlayer"]=num(core->player);result["GameType"]=num(pre->gameType());
    result["PlayerCivilization"]=cl9MetaType("Civilizations",pre->civilization(p));
    result["GameSpeed"]=cl9MetaType("GameSpeeds",pre->gameSpeed());
    result["StartEra"]=cl9MetaType("Eras",pre->era());
    int era=-1;requireCore(readOnlyScalar(core->engine.script.state(),"Players["+num(core->player)+"]:GetCurrentEra()",era),"loaded current era unavailable");
    result["CurrentEra"]=cl9MetaType("Eras",era);
    result["Difficulty"]=cl9MetaType("HandicapInfos",pre->handicap(p));
    result["WorldSize"]=cl9MetaType("Worlds",pre->worldSize());result["MapScript"]=pre->mapScriptName().c_str();
    result["CivilizationName"]=pre->civilizationDescription(p).c_str();result["LeaderName"]=pre->leaderName(p).c_str();
    result["PlayerColor"]=cl9MetaType("PlayerColors",pre->playerColor(p));
    std::string mods="[";
    for(unsigned i=0;i<activatedMods.ordered.size();++i) {
        const ModRegistry::Mod& mod=activatedMods.ordered[i];
        if(i) mods+=',';mods+="{\"ModID\":"+jstr(mod.id)+",\"Version\":"+num(mod.version)+",\"Name\":"+jstr(mod.name)+"}";
    }
    result["ActivatedModsJSON"]=mods+"]";
    std::string dlc="[";
    for(std::set<std::string>::const_iterator it=activatedMods.dlc.begin();it!=activatedMods.dlc.end();++it) {
        if(it!=activatedMods.dlc.begin()) dlc+=',';dlc+=jstr(*it);
    }
    result["ActivatedDLCJSON"]=dlc+"]";
    result["RegistrySupplied"]=activatedMods.supplied?"true":"false";
    result["JournalNativeUpdateSerial"]=cl3events::integer(g.nativeUpdateSerial);
    result["JournalGreetingSequence"]=num(core->engine.greetingSequence);
    result["JournalUnitMessageSequence"]=cl3events::integer(core->engine.ui.unitMessageSequence);
    result["JournalProductionRefundCount"]=cl3events::integer(g.productionRefunds.size());
    result["HumanProtocolPhase"]=core->humanPhase?"human_active":"initial";
    return result;
}
unsigned cl9MetadataUnsigned(const PrivateSaveHeader& header,const char* name,unsigned maximum) {
    std::map<std::string,std::string>::const_iterator found=header.metadata.find(name);
    requireCore(found!=header.metadata.end() && !found->second.empty(),"private journal sequence metadata absent");
    unsigned value=0;
    for(size_t i=0;i<found->second.size();++i) {
        unsigned char c=found->second[i];requireCore(c>='0' && c<='9',"private journal sequence is not decimal");
        unsigned digit=c-'0';requireCore(value<=(maximum-digit)/10,"private journal sequence exceeds bound");value=value*10+digit;
    }
    return value;
}
void cl9HealthyHuman(civ5core_handle id) {
    checkLoaded(id,core && core->turnFiber && core->pendingDiplomacy && g.diplomacyFrom<0);
    if(core->engine.choiceResponseActive) core->engine.choiceResponseInvalid=true;
    requireCore(g.diplomacyFrom<0 && !core->engine.choiceResponseActive && !core->engine.response.active,
        "private service refused during diplomacy or an answer callback");
    CvInterfacePtr<ICvGame1> game(core->context->GetGame());
    CvInterfacePtr<ICvPlayer1> player(game->GetPlayer((PlayerTypes)core->player));
    requireCore(game->GetActivePlayer()==core->player && player && player->IsHuman() && player->IsTurnActive(),"private service requires healthy human control");
}
int cl9DisconnectLua(lua_State* L) {
    // References retained by old contexts still carry the old generation and will refuse.
    lua_pushnil(L);lua_setglobal(L,"GameEvents");
    lua_getglobal(L,"Network");
    if(lua_istable(L,-1)) for(unsigned i=0;i<sizeof cl9NetworkNames/sizeof *cl9NetworkNames;++i) {
        lua_pushnil(L);lua_setfield(L,-2,cl9NetworkNames[i]);
    }
    lua_pop(L,1);lua_getglobal(L,"UI");
    if(lua_istable(L,-1)) {lua_pushnil(L);lua_setfield(L,-2,"DoSelectCityAtPlot");}
    lua_pop(L,1);lua_getglobal(L,"Locale");
    if(lua_istable(L,-1)) {
        lua_pushnil(L);lua_setfield(L,-2,"ConvertTextKey");lua_pushnil(L);lua_setfield(L,-2,"ToNumber");
    }
    return 0;
}
}

extern "C" const char* civ5core_read_save_header(const char* privateRoot,const char* path) {
    coreError.clear();
    try {
        cl9IOBoundary();
        std::string source=cl9private::contained(privateRoot,path,false);PrivateSaveHeader header;
        cl9IO(readPrivateSaveHeader(source.c_str(),header,coreError));
        coreJson=cl9HeaderJson(source,header);return coreJson.c_str();
    } catch(const std::exception& error) {coreError=error.what();return NULL;}
}
extern "C" const char* civ5core_save_private(civ5core_handle id,const char* privateRoot,const char* path) {
    coreError.clear();
    try {
        cl9HealthyHuman(id);std::string output=cl9private::contained(privateRoot,path,true);
        cl9private::contained(privateRoot,(output+".metadata").c_str(),true);
        cl9private::contained(privateRoot,(output+".metadata.tmp").c_str(),true);
        cl9private::contained(privateRoot,(output+".journals").c_str(),true);
        std::string staged=cl9private::contained(privateRoot,(output+".pending").c_str(),true);
        cl9private::contained(privateRoot,(staged+".tmp").c_str(),true);
        std::map<std::string,std::string> metadata=cl9SessionMetadata();
        cl9IO(saveCoreCheckpoint(id,staged.c_str(),true)!=0);
        cl9IO(capturePrivateSaveJournals(g.arg("out"),output.c_str(),metadata,coreError));
        cl9IO(writePrivateSaveMetadata(staged.c_str(),output.c_str(),metadata,coreError));
        // Publish the checkpoint only after its hash-bound metadata is durable.
        // Failure retains the staging files; an existing checkpoint is never replaced.
        requireCore(MoveFileExA(staged.c_str(),output.c_str(),MOVEFILE_WRITE_THROUGH)!=FALSE,
            "private checkpoint publication failed; staging files retained");
        PrivateSaveHeader header;cl9IO(readPrivateSaveHeader(output.c_str(),header,coreError));
        coreJson=cl9HeaderJson(output,header);return coreJson.c_str();
    } catch(const std::exception& error) {coreError=error.what();return NULL;}
}
extern "C" const char* civ5core_import_save_copy(const char* privateRoot,const char* source,const char* path) {
    coreError.clear();
    try {
        cl9IOBoundary();
        std::string input=cl9private::canonical(source),output=cl9private::contained(privateRoot,path,true);
        PrivateSaveHeader header;cl9IO(importPrivateSaveCopy(input.c_str(),output.c_str(),header,coreError));
        coreJson=cl9HeaderJson(output,header);return coreJson.c_str();
    } catch(const std::exception& error) {coreError=error.what();return NULL;}
}
extern "C" int civ5core_validate_reload(civ5core_handle id,const char* privateRoot,const char* path,
    const char* database,const char* text,const char* mods) {
    coreError.clear();
    try {
        cl9HealthyHuman(id);std::string input=cl9private::contained(privateRoot,path,false);PrivateSaveHeader header;
        cl9IO(readPrivateSaveHeader(input.c_str(),header,coreError));
        cl9MetadataUnsigned(header,"JournalNativeUpdateSerial",UINT_MAX);
        cl9MetadataUnsigned(header,"JournalGreetingSequence",INT_MAX);
        cl9MetadataUnsigned(header,"JournalUnitMessageSequence",UINT_MAX);
        unsigned refundCount=cl9MetadataUnsigned(header,"JournalProductionRefundCount",INT_MAX);
        std::vector<std::string> refunds;cl9IO(readPrivateRefundHistory(input.c_str(),header,refunds,coreError));
        requireCore(refunds.size()==refundCount,"private refund history count differs");
        requireCore(header.metadata["HumanProtocolPhase"]=="initial" || header.metadata["HumanProtocolPhase"]=="human_active",
            "private checkpoint protocol phase is absent or invalid");
        std::string db=absolutePath(database),locale=absolutePath(text),registry=mods && *mods?absolutePath(mods):"";
        cl9IO(privateSaveMatchesCurrent(header,db.c_str(),locale.c_str(),registry.c_str(),coreError));return 1;
    } catch(const std::exception& error) {coreError=error.what();return 0;}
}
extern "C" int civ5core_load_private(civ5core_handle id,const char* privateRoot,const char* path) {
    coreError.clear();bool loaded=false;
    try {
        checkHandle(id);requireCore(!core->initialized && !core->attached,"private load requires a fresh generation before Lua attachment");
        std::string input=cl9private::contained(privateRoot,path,false);PrivateSaveHeader header;
        cl9IO(readPrivateSaveHeader(input.c_str(),header,coreError));
        requireCore(!header.original && header.metadata.count("JournalFormat"),"private load requires a v2 checkpoint with journal companions");
        unsigned serial=cl9MetadataUnsigned(header,"JournalNativeUpdateSerial",UINT_MAX);
        unsigned greetings=cl9MetadataUnsigned(header,"JournalGreetingSequence",INT_MAX);
        unsigned messages=cl9MetadataUnsigned(header,"JournalUnitMessageSequence",UINT_MAX);
        unsigned refundCount=cl9MetadataUnsigned(header,"JournalProductionRefundCount",INT_MAX);
        std::vector<std::string> refunds;cl9IO(readPrivateRefundHistory(input.c_str(),header,refunds,coreError));
        requireCore(refunds.size()==refundCount,"private refund history count differs");
        requireCore(header.metadata["HumanProtocolPhase"]=="initial" || header.metadata["HumanProtocolPhase"]=="human_active",
            "private checkpoint protocol phase is absent or invalid");
        cl9IO(privateJournalOutputIsFresh(g.arg("out"),coreError));
        cl9IO(civ5core_load_save(id,input.c_str())!=0);loaded=true;
        cl9IO(restorePrivateSaveJournals(input.c_str(),header,g.arg("out"),coreError));
        g.nativeUpdateSerial=serial;core->engine.greetingSequence=(int)greetings;
        core->engine.ui.unitMessageSequence=messages;g.productionRefunds.swap(refunds);
        core->humanPhase=header.metadata["HumanProtocolPhase"]=="human_active";
        return 1;
    } catch(const std::exception& error) {if(loaded) core->failed=true;coreError=error.what();return 0;}
}
extern "C" int civ5core_enable_autosave_requests(civ5core_handle id) {
    coreError.clear();
    try {
        checkHandle(id);requireCore(!core->initialized && !core->engine.autosaveEnabled,"enable autosave delivery once, before load");
        core->engine.autosaveEnabled=true;return 1;
    } catch(const std::exception& error) {coreError=error.what();return 0;}
}
extern "C" const char* civ5core_take_autosave_requests(civ5core_handle id) {
    coreError.clear();
    try {
        cl9HealthyHuman(id);requireCore(core->engine.autosaveEnabled,"native autosave request delivery was not enabled before load");
        coreJson="{\"save_permitted\":true,\"delivered_turn\":"+num(CvInterfacePtr<ICvGame1>(core->context->GetGame())->GetGameTurn())
            +",\"checkpoint_kind\":"+jstr(core->turnFiber?"mandatory_choice":"human_checkpoint")+",\"requests\":[";
        for(size_t i=0;i<core->engine.autosaveRequests.size();++i) {
            const Cl9AutoSaveRequest& r=core->engine.autosaveRequests[i];
            if(i) coreJson+=',';
            coreJson+="{\"sequence\":"+cl3events::integer(r.sequence)+",\"initial\":"+cl3events::boolean(r.initial)
                +",\"postTurn\":"+cl3events::boolean(r.postTurn)+",\"request_turn\":"+num(r.turn)+",\"request_player\":"+num(r.player)+"}";
        }
        coreJson+="]}";core->engine.autosaveRequests.clear();return coreJson.c_str();
    } catch(const std::exception& error) {coreError=error.what();return NULL;}
}
extern "C" const char* civ5core_lua_prepare_reload(civ5core_handle id,lua_State* L) {
    coreError.clear();
    try {
        cl9HealthyHuman(id);checkClientLua(id,L,true);
        requireCore(core->attached==L && core->engine.pendingLuaEnabled,"reload teardown requires the guarded attached root");
        requireCore(!core->engine.hooks.executing && !core->engine.progressExecuting,"reload teardown refused inside a callback");
        core->reloadPrepared=true; // Only caller lua_close and civ5core_close remain legal, including after a teardown error.
        core->engine.hooks.disconnect();
        core->engine.response=Cl8PendingResponse();core->engine.choiceRequests.clear();
        core->engine.leaderMessages.clear();core->engine.leaderRootUp=false;
        core->engine.replyPlayer=core->engine.replyState=-1;core->engine.replyPending=0;
        core->engine.choiceLuaEnabled=false;core->engine.pendingLuaEnabled=false;
        if(core->engine.progressRef!=LUA_NOREF) luaL_unref(L,LUA_REGISTRYINDEX,core->engine.progressRef);
        core->engine.progressRef=LUA_NOREF;
        Cl4UserInterface& ui=core->engine.ui;CvInterfacePtr<ICvGame1> game(core->context->GetGame());
        if(ui.cityScreenUp) game->EndTurnTimerSemaphoreDecrement();
        for(int i=0;i<ui.popupSemaphore;++i) game->EndTurnTimerSemaphoreDecrement();
        ui.cityScreenUp=ui.popupUp=false;ui.popupSemaphore=0;ui.selectedCityPlayer=ui.selectedCity=-1;
        ui.explicitPlot=false;ui.focused=ui.focusedWidget=ui.alt=ui.shift=ui.ctrl=false;
        if(lua_cpcall(L,cl9DisconnectLua,NULL)) {
            std::string error=lua_tostring(L,-1)?lua_tostring(L,-1):"reload Lua disconnect failed";lua_pop(L,1);throw std::runtime_error(error);
        }
        core->engine.autosaveRequests.clear();core->events.records.clear();
        if(ui.callbacks) ui.callbacks->records.clear();ui.notifications.clear();
        coreJson="{\"status\":\"ready_to_close_lua\",\"order\":[\"GameEvents\",\"pending\",\"AI_progress\",\"city_selection\",\"locale\"],"
            "\"next\":[\"lua_close\",\"civ5core_close\",\"fresh_database_copies\",\"civ5core_open\",\"civ5core_load_private\",\"fresh_Lua_root\"]}";
        return coreJson.c_str();
    } catch(const std::exception& error) {coreError=error.what();return NULL;}
}
