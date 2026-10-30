#include "m4.h"
#include "../../host/core/civ5core64.h"
namespace c3 {
bool m4ProviderKnown(const std::string &name) {
    const char *names[]={"UI.SaveGame","UI.QuickSave","UI.SaveFileList","Path.GetFileNameWithoutExtension",
        "PreGame.GetFileHeader","UI.GetSavedGameModificationTimeRaw","UI.GetSavedGameModificationTime","UI.CompareFileTime",
        "Modding.GetSavedGameRequirements","Modding.CanLoadSavedGame","UI.DeleteSavedGame","UI.LoadSaveFile","UI.QuickLoad",
        "Steam.GetCloudSaves","Steam.SaveGameToCloud","Steam.CopyLastAutoSaveToSteamCloud","UI.CopyLastAutoSave","UI.GetCurrentGameState"};
    for(unsigned i=0;i<sizeof(names)/sizeof(*names);++i) if(name==names[i]) return true;
    return false;
}
J m4Client(const std::string &,const std::string &);
static J importedEntry(LuaHost &lua,const std::string &path) {
    if(!lua.providerState["cold_frontend"].boolean()) return J();
    const J &rows=lua.ui.vfs.profile["private_saves"]["imports"];
    for(size_t i=0;i<rows.a.size();++i) if(rows[i]["path"].str()==path) return rows[i];
    return J();
}
static J menuClient(LuaHost &lua,const std::string &path) {
    std::string root=m4Root(lua.ui.vfs.profile);J imported=importedEntry(lua,path);
    if(imported.type!=J::Object) return m4Client(root,path);
    m4Path(root,path,true);
    require(path.find(root+"/imports/")==0 && hash(readFile(path))==imported["sha256"].str(),"imported save identity changed");
    J native=m4Header(root,path);
    require(native["format"].str()=="Civ5Save" && native["metadata_status"].str()=="embedded_header","original imported header required");
    require(native["metadata"]["GameType"].type==J::String,"original header GameType unavailable; updated header service required");
    J gameType=parseJson(native["metadata"]["GameType"].str());
    require(gameType.type==J::Number && gameType.num()>=-128 && gameType.num()<=127 && gameType.num()==floor(gameType.num()) &&
        gameType.dump()==native["metadata"]["GameType"].str(),"original header GameType is not a signed byte integer");
    J client=J::object();client["native_header"]=native;J &header=client["header"];header=J::object();
    const char *fields[]={"PlayerCivilization","Difficulty","StartEra","CurrentEra","GameSpeed","WorldSize","MapScript"};
    for(unsigned i=0;i<sizeof(fields)/sizeof(*fields);++i) {
        require(native["metadata"][fields[i]].type==J::String,"original header field unavailable");header[fields[i]]=native["metadata"][fields[i]];
    }
    header["TurnNumber"]=native["turn"];header["GameType"]=gameType;
    header["ActivatedMods"]=parseJson(native["metadata"]["ActivatedModsJSON"].str());return client;
}
static J entry(const std::string &root,const std::string &path) {
    for(int a=0;a<2;++a) {
        J rows=m4List(root,a!=0);
        for(size_t i=0;i<rows.a.size();++i) if(rows[i]["path"].str()==path) return rows[i];
    }
    return J();
}
static bool originalYes(lua_State *L,Node *node) {
    Node *owner=node && node->isContext()?node:node?node->owner:NULL;
    if(!owner || basename(owner->source)!="savemenu.xml" || !owner->controls.count("Yes")) return false;
    Node *yes=owner->controls["Yes"]; if(!yes->callbacks.count(0)) return false;
    lua_Debug frame;
    for(int depth=0;lua_getstack(L,depth,&frame);++depth) {
        if(!lua_getinfo(L,"f",&frame)) continue;
        lua_rawgeti(L,LUA_REGISTRYINDEX,yes->callbacks[0]); bool equal=lua_rawequal(L,-1,-2)!=0; lua_pop(L,2);
        if(equal) return true;
    }
    return false;
}
static J nativeOption(lua_State *L,const char *service,const char *method,const std::string &key,bool write=false) {
    int base=lua_gettop(L);lua_getglobal(L,service);lua_getfield(L,-1,method);lua_remove(L,-2);
    if(!lua_iscfunction(L,-1)) { lua_settop(L,base);throw std::runtime_error("native option binding unavailable"); }
    lua_pushlstring(L,key.data(),key.size());if(write) lua_pushboolean(L,0);
    if(lua_pcall(L,write?2:1,write?0:1,0)) {
        std::string error=lua_tostring(L,-1);lua_settop(L,base);throw std::runtime_error(error);
    }
    J result;
    if(!write) {
        if(lua_type(L,-1)==LUA_TNUMBER) result=(double)lua_tonumber(L,-1);
        else if(lua_type(L,-1)==LUA_TBOOLEAN) result=lua_toboolean(L,-1)!=0;
    }
    lua_settop(L,base);return result;
}
void m4Producer(const J &profile,const J &client) {
    const J &config=profile["core"],&producer=client["producer"];
    require(producer["bundle_files"].o.size()==config["bundle_files"].o.size(),"private checkpoint bundle membership differs");
    for(auto it=config["bundle_files"].o.begin();it!=config["bundle_files"].o.end();++it)
        require(producer["bundle_files"][it->first]["sha256"].str()==it->second["sha256"].str(),"private checkpoint bundle identity differs: "+it->first);
    require(producer["database_sha256"].str()==config["database"]["sha256"].str() &&
        producer["localization_sha256"].str()==config["localization"]["sha256"].str() &&
        producer["registry_sha256"].str()==config["registry_identity"]["sha256"].str(),"private checkpoint producer identities differ");
}
static void requestLoad(LuaHost &lua,const std::string &path,bool commit=true) {
    std::string root=m4Root(lua.ui.vfs.profile);J imported=importedEntry(lua,path);J client=menuClient(lua,path);
    require(lua.coreFailure.empty() && !lua.providerState["m3_pending"].boolean(),"load refused during pending decision or unhealthy core");
    const J &config=lua.ui.vfs.profile["core"];
    if(imported.type!=J::Object) m4Producer(lua.ui.vfs.profile,client);
    auto validate=(decltype(&civ5core_validate_reload))GetProcAddress(GetModuleHandleA("civ5core64.dll"),"civ5core_validate_reload");
    auto error=(decltype(&civ5core_last_error))GetProcAddress(GetModuleHandleA("civ5core64.dll"),"civ5core_last_error");
    require(validate && error,"CL9 reload validation service missing");
    if(lua.coreHandle && !validate(lua.coreHandle,root.c_str(),m4Path(root,path,true).c_str(),
        config["database"]["path"].str().c_str(),config["localization"]["path"].str().c_str(),config["registry"].str().c_str()))
        throw std::runtime_error(error());
    if(commit) {
        lua.providerState["m4_load_request"]=imported.type==J::Object?imported:entry(root,path);
        lua.providerState["m4_load_client"]=imported.type==J::Object?J():client;
        J &stopped=lua.effects["m4_stopped_context_queue"];stopped=J::array();
        for(size_t i=0;i<lua.ui.popups.size();++i) {
            Node *context=lua.ui.popups[i].first;stopped.add(context->instance);
            context->popupActive=false;context->hidden=true;
        }
        lua.ui.popups.clear();lua.ui.modals.clear();lua.ui.pendingModalRemoval.clear();lua.ui.focus=NULL;lua.pending.clear();
        // The source's following DequeuePopup now has no old head to promote.
    }
}
int m4Provider(LuaHost &lua,lua_State *L,Node *node,const std::string &name) {
    if(!lua.ui.vfs.profile.has("private_saves")) return -1;
    // This opt-in format adapter never falls back to owner Saves/ModdedSaves.
    try {
        // C7c: no current application-state object exists in this cold private front end.
        if(name=="UI.GetCurrentGameState" && lua.providerState["cold_frontend"].boolean()) { lua_pushinteger(L,-1);return 1; }
        if(name=="PreGame.SetGameOption" && (lua.ui.vfs.profile["private_load"].boolean() ||
            (lua.ui.vfs.profile["play"].boolean() && lua.coreHandle))) {
            Node *owner=node && node->isContext()?node:node?node->owner:NULL;
            require(owner && basename(owner->source)=="loadscreen.xml" && lua.coreHandle && lua.coreFailure.empty() &&
                !lua.providerState["m3_pending"].boolean(),"private loading option setter outside original LoadScreen");
            std::string key=luaL_checkstring(L,1);
            require((key=="GAMEOPTION_DYNAMIC_TURNS" || key=="GAMEOPTION_SIMULTANEOUS_TURNS" || key=="GAMEOPTION_PITBOSS") &&
                lua_type(L,2)==LUA_TBOOLEAN && !lua_toboolean(L,2),"private LoadScreen only clears its three MP options");
            J before=nativeOption(L,"PreGame","GetGameOption",key);
            require(before.type==J::Number || before.type==J::Null,"loaded PreGame option read has an invalid type");
            // Public VP CvLuaGame::lSetOption forwards this string/bool to the live CvGame.
            // Call the installed guarded native closure; never cache or bypass it.
            nativeOption(L,"Game","SetOption",key,true);
            J after=nativeOption(L,"PreGame","GetGameOption",key),game=nativeOption(L,"Game","IsOption",key);
            require(after.type==J::Number && after.num()==0 && game.type==J::Bool && !game.boolean(),"native Game/PreGame option readback differs");
            J row=J::object();row["key"]=key;row["before"]=before;row["after"]=after;row["native_game"]=game;
            row["route"]="original LoadScreen PreGame.SetGameOption -> installed guarded native Game.SetOption -> PreGame/Game readback";
            J &rows=lua.effects["m4_loadscreen_options"];if(rows.type!=J::Array) rows=J::array();rows.add(row);
            writeText("client/out/c7d-loadscreen-options.json",rows.dump()+"\n");return 0;
        }
        if(name=="Events.LoadScreenClose.__call" || name=="Events.LoadScreenClose.Call")
            lua.providerState["m4_loadscreen_close_requested"]=true;
        if(name=="UI.SaveGame" || name=="UI.QuickSave") {
            std::string text;
            if(name=="UI.QuickSave") {
                J definition=lua.dataView().query("SELECT Value FROM Defines WHERE Name='QUICKSAVE'");
                require(definition.a.size()==1 && definition[0]["Value"].type==J::String,"QUICKSAVE DATA name unavailable");
                text=definition[0]["Value"].str();
            } else text=luaL_checkstring(L,1);
            require(!text.empty(),"private save name is empty");
            try { m4Save(lua,text,name=="UI.QuickSave"?"quick":"manual",name=="UI.QuickSave" || originalYes(L,node)); }
            catch(const std::exception &e) { throw std::runtime_error(std::string(e.what())+" ("+J(text).dump()+")"); }  // C5z: name the refused text
            return 0;
        }
        if(name=="UI.SaveFileList") {
            luaL_checktype(L,1,LUA_TTABLE);
            std::string root=m4Root(lua.ui.vfs.profile); J rows=m4List(root,lua_toboolean(L,3)!=0);
            if(lua.providerState["cold_frontend"].boolean() && !lua_toboolean(L,3)) {
                const J &imports=lua.ui.vfs.profile["private_saves"]["imports"];
                for(size_t i=0;i<imports.a.size();++i) rows.add(imports[i]);
            }
            require(lua.ui.vfs.profile["private_saves"]["list_profile"].str()=="private-dense-v1","explicit private dense-list profile required");
            int count=0; if(lua_tointeger(L,2)==0) for(size_t i=0;i<rows.a.size();++i) {
                lua.push(L,rows[i]["path"]); lua_rawseti(L,1,++count);
            }
            lua.effects["m4_list_profile"]="private-dense-v1; C7c native key0 discrepancy remains UNKNOWN";
            lua_pushinteger(L,count); return 1;
        }
        if(name=="Path.GetFileNameWithoutExtension" && lua_type(L,1)==LUA_TSTRING) {
            std::string path=lua_tostring(L,1);
            if(path.find(m4Root(lua.ui.vfs.profile)+"/")==0) {
                J row=importedEntry(lua,path);if(row.type!=J::Object) row=entry(m4Root(lua.ui.vfs.profile),path);
                require(row.type==J::Object,"unpublished private list name");
                lua.push(L,row["name"]); return 1;
            }
            return -1;
        }
        if(name=="PreGame.GetFileHeader") {
            if(lua_gettop(L)>1) return 0; // Source local call has one argument; cloud is unavailable.
            std::string path=luaL_checkstring(L,1);
            try { lua.push(L,menuClient(lua,path)["header"]); return 1; }
            catch(const std::exception &e) { m4Error(lua,e.what()); return 0; }
        }
        if(name=="UI.GetSavedGameModificationTimeRaw" || name=="UI.GetSavedGameModificationTime") {
            std::string path=luaL_checkstring(L,1); m4Path(m4Root(lua.ui.vfs.profile),path,true);
            WIN32_FILE_ATTRIBUTE_DATA data;
            if(!GetFileAttributesExW(wide(path).c_str(),GetFileExInfoStandard,&data)) return 0;
            if(name=="UI.GetSavedGameModificationTimeRaw") {
                lua_pushnumber(L,data.ftLastWriteTime.dwHighDateTime); lua_pushnumber(L,data.ftLastWriteTime.dwLowDateTime); return 2;
            }
            FILETIME local; SYSTEMTIME time;
            require(FileTimeToLocalFileTime(&data.ftLastWriteTime,&local) && FileTimeToSystemTime(&local,&time),"private timestamp conversion failed");
            wchar_t date[128]={0},clock[128]={0};
            require(GetDateFormatW(LOCALE_USER_DEFAULT,DATE_SHORTDATE,&time,NULL,date,128) && GetTimeFormatW(LOCALE_USER_DEFAULT,0,&time,NULL,clock,128),"private local timestamp formatting failed");
            lua.push(L,utf8(std::wstring(date)+L" "+clock)); return 1;
        }
        if(name=="UI.CompareFileTime") {
            FILETIME a={(DWORD)luaL_checknumber(L,2),(DWORD)luaL_checknumber(L,1)}, b={(DWORD)luaL_checknumber(L,4),(DWORD)luaL_checknumber(L,3)};
            lua_pushinteger(L,CompareFileTime(&a,&b)); return 1;
        }
        if(name=="Modding.GetSavedGameRequirements") {
            J client=menuClient(lua,luaL_checkstring(L,1)), mods=J::array();
            const J &saved=client["header"]["ActivatedMods"];
            for(size_t i=0;i<saved.a.size();++i) {
                J row=J::object();row["ID"]=saved[i]["ModID"]; row["Version"]=saved[i]["Version"];
                J args=J::array();args.add(row["ID"]);args.add(row["Version"]);args.add("Name");
                J titles=lua.modRows("SELECT Value FROM ModProperties WHERE ModID=? AND Version=? AND Name=?",args);
                if(titles.a.size()==1) row["Title"]=titles[0]["Value"];
                require(row["Title"].type==J::String,"private saved mod title unavailable");mods.add(row);
            }
            J packages=J::array(),ids=J::array();
            if(client["native_header"]["format"].str()=="Civ5Save") {
                J dlc=parseJson(client["native_header"]["metadata"]["DLCHeaderJSON"].str());
                for(size_t i=0;i<dlc.a.size();++i) if(dlc[i]["Enabled"].boolean()) ids.add(dlc[i]["ID"]);
            } else ids=parseJson(client["native_header"]["metadata"]["ActivatedDLCJSON"].str());
            require(ids.type==J::Array,"private saved DLC metadata unavailable");
            const J &available=lua.ui.vfs.profile["private_saves"]["packages"];
            for(size_t i=0;i<ids.a.size();++i) {
                J row=available[lower(ids[i].str())];
                require(row["Version"].type==J::Number && row["Title"].type==J::String,"private saved DLC descriptor unavailable");
                require(hash(lua.ui.vfs.read(row["source"]["path"].str()))==row["source"]["sha256"].str(),"private DLC descriptor identity changed");
                row.o.erase("source");packages.add(row);
            }
            lua.push(L,packages);lua.push(L,mods);return 2;
        }
        if(name=="Modding.CanLoadSavedGame") {
            try {
                requestLoad(lua,luaL_checkstring(L,1),false);
                lua_pushinteger(L,0);return 1;
            } catch(const std::exception &e) { m4Error(lua,e.what());lua_pushinteger(L,1);lua.push(L,J(e.what()));return 2; }
        }
        if(name=="UI.DeleteSavedGame") { m4Delete(m4Root(lua.ui.vfs.profile),luaL_checkstring(L,1));lua_pushboolean(L,1);return 1; }
        if(name=="UI.LoadSaveFile" || name=="UI.QuickLoad") {
            std::string path;
            if(name=="UI.QuickLoad") {
                J rows=m4List(m4Root(lua.ui.vfs.profile),false);
                for(size_t i=0;i<rows.a.size();++i) if(rows[i]["kind"].str()=="quick") path=rows[i]["path"].str();
                require(!path.empty(),"no published private quicksave");
            } else path=luaL_checkstring(L,1);
            requestLoad(lua,path);return 0;
        }
        if(name.find("Events.PlayerChoseToLoadGame.")==0) {
            std::string method=name.substr(name.find_last_of('.')+1);
            if(method=="Call" || method=="CallImmediate" || method=="__call") {
                int at=method=="__call"?2:1;
                require(!lua_toboolean(L,at+1),"private cloud load unavailable");requestLoad(lua,luaL_checkstring(L,at));
                lua.effects["m4_load_intent"]["route"]=name;lua.effects["m4_load_intent"]["path"]=lua.providerState["m4_load_request"]["path"];
                return 0;
            }
        }
        if(name=="Steam.GetCloudSaves") { lua_newtable(L);return 1; }
        if(name=="Steam.SaveGameToCloud" || name=="Steam.CopyLastAutoSaveToSteamCloud" || name=="UI.CopyLastAutoSave")
            throw std::runtime_error("private client has no cloud/multiplayer autosave copy service");
        return -1;
    } catch(const std::exception &e) { m4Error(lua,e.what());throw; }
}
}
