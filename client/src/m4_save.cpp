#include "m4.h"
#include "sv_gate.h"
#include "sv_session.h"
#include "../../host/core/civ5core64.h"
namespace c3 {
static const char *privateRoot() {
    // C5z (C5y Q1): the owner's root from play.py (a real directory on a fixed drive; canonical() checks the drive).
    static std::string owner;
    const char *play = getenv("CIV5_PRIVATE_SAVES");
    if (play && *play) {
        owner = play; std::replace(owner.begin(), owner.end(), '\\', '/');
        while (owner.size() > 3 && owner[owner.size()-1] == '/') owner.erase(owner.size()-1);
        DWORD attr = GetFileAttributesW(wide(owner).c_str());
        require(attr != INVALID_FILE_ATTRIBUTES && (attr & FILE_ATTRIBUTE_DIRECTORY) && !(attr & FILE_ATTRIBUTE_REPARSE_POINT),
            "CIV5_PRIVATE_SAVES must be an existing real directory: " + owner);
        return owner.c_str();
    }
    const char *c6y = getenv("CIV5_C6Y");
    if (c6y && std::string(c6y) == "1") return "E:/civ5-c6y-20261019/saves";
    const char *c5g = getenv("CIV5_C5G"), *c5h = getenv("CIV5_C5H"), *c5i = getenv("CIV5_C5I"), *c5j = getenv("CIV5_C5J"), *c5k = getenv("CIV5_C5K"), *c5l = getenv("CIV5_C5L"), *c5m = getenv("CIV5_C5M"), *c5n = getenv("CIV5_C5N"), *c5o = getenv("CIV5_C5O"), *c5q = getenv("CIV5_C5Q"), *c5r = getenv("CIV5_C5R"), *c5s = getenv("CIV5_C5S"), *c5t = getenv("CIV5_C5T"), *c5u = getenv("CIV5_C5U"), *c5v = getenv("CIV5_C5V"), *c5w = getenv("CIV5_C5W");
    const char *c5x = getenv("CIV5_C5X");
    if (c5x && std::string(c5x) == "1") return "E:/civ5-c5x-20261021/saves";
    if (c5w && std::string(c5w) == "1") return "E:/civ5-c5w-20261020/saves";
    if (c5v && std::string(c5v) == "1") return "E:/civ5-c5v-20261020/saves";
    if (c5u && std::string(c5u) == "1") return "E:/civ5-c5u-20261020/saves";
    if (c5t && std::string(c5t) == "1") return "E:/civ5-c5t-20261020/saves";
    if (c5s && std::string(c5s) == "1") return "E:/civ5-c5s-20261020/saves";
    if (c5r && std::string(c5r) == "1") return "E:/civ5-c5r-20261019/saves";
    if (c5q && std::string(c5q) == "1") return "E:/civ5-c5q-20261019/saves";
    if (c5o && std::string(c5o) == "1") return "E:/civ5-c5o-20261019/saves";
    if (c5n && std::string(c5n) == "1") return "E:/civ5-c5n-20261018/saves";
    if (c5m && std::string(c5m) == "1") return "E:/civ5-c5m-20261018/saves";
    if (c5l && std::string(c5l) == "1") return "E:/civ5-c5l-20261018/saves";
    if (c5k && std::string(c5k) == "1") return "E:/civ5-c5k-20261018/saves";
    if (c5j && std::string(c5j) == "1") return "E:/civ5-c5j-20261018/saves";
    if (c5i && std::string(c5i) == "1") return "E:/civ5-c5i-20261017/saves";
    if (c5h && std::string(c5h) == "1") return "E:/civ5-c5h-20261017/saves";
    return c5g && std::string(c5g) == "1" ? "E:/civ5-c5g-20261017/saves" : "E:/civ5-c7d-20261016/saves";
}
static std::string canonical(std::string path) {
    std::replace(path.begin(), path.end(), '\\', '/');
    require(path.find('\0') == std::string::npos && path.size() > 3 && path[1] == ':' && path[2] == '/' &&
        ((path[0] >= 'A' && path[0] <= 'Z') || (path[0] >= 'a' && path[0] <= 'z')), "private path must be absolute on a local drive");
    require(GetDriveTypeW(wide(path.substr(0,3)).c_str()) == DRIVE_FIXED, "private path needs a fixed local drive");
    for (size_t start=3; start<path.size();) {
        size_t end=path.find('/',start); if(end==std::string::npos) end=path.size();
        m4Name(path.substr(start,end-start)); start=end+1;
    }
    return path;
}
static std::string ansi(const std::string &path) {
    std::wstring text=wide(path); BOOL substituted=FALSE;
    int size=WideCharToMultiByte(CP_ACP,WC_NO_BEST_FIT_CHARS,text.c_str(),(int)text.size(),NULL,0,NULL,&substituted);
    require(size>0 && size<240 && !substituted,"private path is not losslessly representable in the core path encoding");
    std::string result(size,'\0'); substituted=FALSE;
    require(WideCharToMultiByte(CP_ACP,WC_NO_BEST_FIT_CHARS,text.c_str(),(int)text.size(),&result[0],size,NULL,&substituted)==size && !substituted,"private ANSI conversion failed");
    int count=MultiByteToWideChar(CP_ACP,MB_ERR_INVALID_CHARS,result.data(),size,NULL,0);
    std::wstring restored(count,L'\0');
    require(count>0 && MultiByteToWideChar(CP_ACP,MB_ERR_INVALID_CHARS,result.data(),size,&restored[0],count)==count && restored==text,"private path roundtrip failed");
    return result;
}
void m4Name(const std::string &name) {
    require(!name.empty() && name.size()<160 && name!="." && name!=".." && name[name.size()-1]!='.' && name[name.size()-1]!=' ',"invalid private save name");
    bool nonspace=false;
    for(size_t i=0;i<name.size();++i) {
        unsigned char c=name[i]; require(c>=32 && std::string("%\"<>|/\\*?:").find(c)==std::string::npos,"invalid private save name character");
        nonspace|=c!=' ';
    }
    require(nonspace,"empty private save name");
    std::string base=lower(name.substr(0,name.find('.')));
    while(!base.empty() && base[base.size()-1]==' ') base.erase(base.size()-1);
    require(base!="con" && base!="prn" && base!="aux" && base!="nul" && base!="conin$" && base!="conout$","device save name refused");
    if(base.size()>=4 && (base.substr(0,3)=="com" || base.substr(0,3)=="lpt")) {
        std::string n=base.substr(3);
        require(!(n.size()==1 && n[0]>='0' && n[0]<='9') && n!="\xc2\xb9" && n!="\xc2\xb2" && n!="\xc2\xb3","device save name refused");
    }
    wide(name); // Reject malformed UTF-8 before any filesystem operation.
}
std::string m4Root(const J &profile) {
    std::string root=canonical(profile["private_saves"]["root"].str());
    require(lower(root)==lower(privateRoot()),"private root differs from the owner's explicit task root");
    m4Path(root,root+"/manual/.root-check",false); return root;
}
std::string m4Path(const std::string &root, const std::string &path, bool existing) {
    std::string r=canonical(root), p=canonical(path);
    require(lower(r)==lower(privateRoot()) && lower(p).find(lower(r)+"/")==0,"private root containment refused");
    ansi(r); std::string encoded=ansi(p);
    for(size_t at=3;;) {
        size_t slash=p.find('/',at); bool last=slash==std::string::npos;
        std::string part=last?p:p.substr(0,slash);
        DWORD attr=GetFileAttributesW(wide(part).c_str());
        if(attr==INVALID_FILE_ATTRIBUTES) {
            require(last && !existing && (GetLastError()==ERROR_FILE_NOT_FOUND || GetLastError()==ERROR_PATH_NOT_FOUND),"private parent/file missing: "+part);
        } else {
            require(!(attr & (FILE_ATTRIBUTE_REPARSE_POINT|FILE_ATTRIBUTE_DEVICE)),"private reparse/device refused: "+part);
            require(last ? !(attr&FILE_ATTRIBUTE_DIRECTORY) : (attr&FILE_ATTRIBUTE_DIRECTORY)!=0,"private path kind mismatch");
        }
        if(last) break; at=slash+1;
    }
    return encoded;
}
static std::string nativeError() {
    auto error=(decltype(&civ5core_last_error))GetProcAddress(GetModuleHandleA("civ5core64.dll"),"civ5core_last_error");
    return error && error() ? error() : "private core service failed";
}
J m4Header(const std::string &root,const std::string &path) {
    std::string p=m4Path(root,path,true),r=ansi(root);
    auto read=(decltype(&civ5core_read_save_header))GetProcAddress(GetModuleHandleA("civ5core64.dll"),"civ5core_read_save_header");
    require(read!=NULL,"CL9 private header service missing");
    const char *raw=read(r.c_str(),p.c_str()); if(!raw) throw std::runtime_error(nativeError());
    return parseJson(std::string(raw));
}
static std::string indexPath(const std::string &root,const std::string &kind) {
    require(kind=="manual" || kind=="quick" || kind=="auto","private save class refused");
    return root+"/"+kind+"/list.json";
}
static J indexRead(const std::string &root,const std::string &kind) {
    std::string path=indexPath(root,kind); m4Path(root,path,false);
    if(GetFileAttributesW(wide(path).c_str())==INVALID_FILE_ATTRIBUTES) return J::array();
    Bytes bytes=readFile(path); require(bytes.size()<=1024*1024,"private list exceeds bound");
    J rows=parseJson(std::string(bytes.begin(),bytes.end())); require(rows.type==J::Array,"private list must be an array");
    for(size_t i=0;i<rows.a.size();++i) {
        m4Name(rows[i]["name"].str()); m4Path(root,rows[i]["path"].str(),true);
        require(lower(canonical(rows[i]["path"].str())).find(lower(root+"/"+kind+"/"))==0,"private list crosses class");
    }
    return rows;
}
static std::string uniqueSuffix() {
    static unsigned count=0; FILETIME now; GetSystemTimeAsFileTime(&now);
    std::ostringstream text; text<<std::hex<<now.dwHighDateTime<<now.dwLowDateTime<<'-'<<GetCurrentProcessId()<<'-'<<++count;
    return text.str();
}
static void writeNew(const std::string &root,const std::string &path,const std::string &text) {
    m4Path(root,path,false); require(text.size()<=1024*1024,"private client metadata exceeds bound");
    if(text.size()>=1024*1024) svDiskGate("C7d metadata write");
    HANDLE f=CreateFileW(wide(path).c_str(),GENERIC_WRITE,0,NULL,CREATE_NEW,FILE_ATTRIBUTE_NORMAL,NULL);
    require(f!=INVALID_HANDLE_VALUE,"private metadata create refused"); DWORD count=0;
    bool ok=WriteFile(f,text.data(),(DWORD)text.size(),&count,NULL)!=0 && count==text.size() && FlushFileBuffers(f)!=0;
    CloseHandle(f); require(ok,"private metadata write failed; prior entry retained");
}
static void publish(const std::string &root,const std::string &kind,const J &rows) {
    std::string path=indexPath(root,kind), next=path+"."+uniqueSuffix()+".pending";
    writeNew(root,next,rows.dump()+"\n"); m4Path(root,path,false);
    require(MoveFileExW(wide(next).c_str(),wide(path).c_str(),MOVEFILE_REPLACE_EXISTING|MOVEFILE_WRITE_THROUGH)!=0,"private list publication failed; old entry retained");
    require(jsonFile(path).dump()==rows.dump(),"private list publication readback mismatch");
}
static void mapPreferencesShape(const J &values) {
    require(values.type==J::Object && values.o.size()==3,"PLAY map preferences require exactly three fields");
    const char *keys[]={"GridOn","ResourceOn","YieldOn"};
    for(const char *key:keys) require(values[key].type==J::Bool,"PLAY map preference must be boolean");
}
J m4ReadMapPreferences(const J &profile) {
    std::string root=m4Root(profile),path=root+"/play-map-preferences.json";
    m4Path(root,path,false);
    HANDLE file=CreateFileW(wide(path).c_str(),GENERIC_READ,FILE_SHARE_READ,NULL,OPEN_EXISTING,FILE_FLAG_OPEN_REPARSE_POINT,NULL);
    if(file==INVALID_HANDLE_VALUE) {
        require(GetLastError()==ERROR_FILE_NOT_FOUND,"PLAY map preferences open failed");return J();
    }
    LARGE_INTEGER size={};BY_HANDLE_FILE_INFORMATION info={};DWORD count=0;char bytes[512];
    bool ok=GetFileInformationByHandle(file,&info)!=0 && !(info.dwFileAttributes&(FILE_ATTRIBUTE_REPARSE_POINT|FILE_ATTRIBUTE_DIRECTORY|FILE_ATTRIBUTE_DEVICE)) &&
        GetFileSizeEx(file,&size)!=0 && size.QuadPart>0 && size.QuadPart<=sizeof(bytes);
    if(ok) ok=ReadFile(file,bytes,(DWORD)size.QuadPart,&count,NULL)!=0 && count==size.QuadPart;
    bool closed=CloseHandle(file)!=0;require(ok && closed,"PLAY map preferences read/bound failed");
    J values=parseJson(std::string(bytes,bytes+count));mapPreferencesShape(values);return values;
}
void m4WriteMapPreferences(const J &profile,const J &values) {
    mapPreferencesShape(values);
    std::string root=m4Root(profile),path=root+"/play-map-preferences.json",next=path+"."+uniqueSuffix()+".pending";
    writeNew(root,next,values.dump()+"\n");m4Path(root,path,false);
    require(MoveFileExW(wide(next).c_str(),wide(path).c_str(),MOVEFILE_REPLACE_EXISTING|MOVEFILE_WRITE_THROUGH)!=0,
        "PLAY map preferences publication failed; prior record retained");
    require(m4ReadMapPreferences(profile).dump()==values.dump(),"PLAY map preferences publication readback mismatch");
}
J m4List(const std::string &root,bool automatic) {
    J result=J::array(); const char *kinds[]={"manual","quick","auto"};
    for(int k=0;k<3;++k) if(automatic==(k==2)) {
        J rows=indexRead(root,kinds[k]);
        for(size_t i=0;i<rows.a.size();++i) result.add(rows[i]);
    }
    return result;
}
static J findRow(const std::string &root,const std::string &path) {
    for(int automatic=0;automatic<2;++automatic) {
        J rows=m4List(root,automatic!=0);
        for(size_t i=0;i<rows.a.size();++i) if(rows[i]["path"].str()==path) return rows[i];
    }
    throw std::runtime_error("private save is not a published entry");
}
static J menuHeader(const J &native) {
    require(native["format"].str()=="c5rt" && native["layout"].num()==2 && native["metadata_status"].str()=="hash-bound","private v2 hash-bound header required");
    const J &metadata=native["metadata"];J result=J::object();
    const char *strings[]={"PlayerCivilization","GameSpeed","StartEra","CurrentEra","Difficulty","WorldSize","MapScript","CivilizationName","LeaderName","PlayerColor"};
    for(unsigned i=0;i<sizeof(strings)/sizeof(*strings);++i) {
        require(metadata[strings[i]].type==J::String,"private header string unavailable");result[strings[i]]=metadata[strings[i]];
    }
    const char *numbers[]={"TurnNumber","GameType"};
    for(unsigned i=0;i<2;++i) {
        J number=parseJson(metadata[numbers[i]].str());require(number.type==J::Number,"private header number unavailable");result[numbers[i]]=number;
    }
    J mods=parseJson(metadata["ActivatedModsJSON"].str());
    require(mods.type==J::Array,"private activated mod metadata unavailable");result["ActivatedMods"]=J::array();
    for(size_t i=0;i<mods.a.size();++i) {
        require(mods[i]["ModID"].type==J::String && mods[i]["Version"].type==J::Number,"private activated mod identity unavailable");
        J mod=J::object();mod["ModID"]=mods[i]["ModID"];mod["Version"]=mods[i]["Version"];result["ActivatedMods"].add(mod);
    }
    return result;
}
J m4Client(const std::string &root,const std::string &path) {
    J row=findRow(root,path); m4Path(root,path+".client.json",true);
    require(hash(readFile(path))==row["sha256"].str() && hash(readFile(path+".client.json"))==row["client_sha256"].str(),"private checkpoint/client metadata integrity failed");
    J client=jsonFile(path+".client.json"); require(client["checkpoint_sha256"].str()==row["sha256"].str(),"client metadata binds another checkpoint");
    require(client["schema"].str()=="C7d-client-metadata-1" && client["name"].str()==row["name"].str() &&
        client["kind"].str()==row["kind"].str(),"private published metadata identity differs");
    require(client["strategic"]["enabled"].type==J::Bool && (!client["strategic"]["enabled"].boolean() ||
        client["strategic"]["camera"].type==J::Object),"private saved view metadata unavailable");
    client["native_header"]=m4Header(root,path);client["header"]=menuHeader(client["native_header"]);return client;
}
static std::string upperName(LuaHost &lua,const std::string &name) {
    int base=lua_gettop(lua.state);lua_getglobal(lua.state,"Locale");lua_getfield(lua.state,-1,"ToUpper");lua_remove(lua.state,-2);
    lua_pushlstring(lua.state,name.data(),name.size());
    if(lua_pcall(lua.state,1,1,0)) { std::string error=lua_tostring(lua.state,-1);lua_settop(lua.state,base);throw std::runtime_error(error); }
    bool valid=lua_type(lua.state,-1)==LUA_TSTRING;std::string value=valid?lua_tostring(lua.state,-1):"";
    lua_settop(lua.state,base);require(valid,"current Locale.ToUpper did not return a save-name key");return value;
}
J m4Save(LuaHost &lua,const std::string &name,const std::string &kind,bool confirmed) {
    std::string root=m4Root(lua.ui.vfs.profile); m4Name(name);
    require(lua.coreHandle && lua.coreFailure.empty() && !lua.providerState["m3_pending"].boolean() &&
        !lua.providerState["loaded_state"]["core_busy"].boolean(),"saving refused while busy, pending, or unhealthy");
    const J &view=lua.providerState["m4_view"];
    require(view["enabled"].type==J::Bool && (!view["enabled"].boolean() || view["camera"].type==J::Object),
        "saving requires initialized private view metadata");
    J rows=indexRead(root,kind); int replace=-1;
    std::string folded=upperName(lua,name);
    for(size_t i=0;i<rows.a.size();++i) if(upperName(lua,rows[i]["name"].str())==folded) replace=(int)i;
    require(replace<0 || confirmed,"overwrite requires the original confirmation control");
    std::string path=root+"/"+kind+"/"+uniqueSuffix()+".c5rt",p=m4Path(root,path,false),r=ansi(root);
    svDiskGate("C7d private save publication");
    auto save=(decltype(&civ5core_save_private))GetProcAddress(GetModuleHandleA("civ5core64.dll"),"civ5core_save_private");
    require(save!=NULL,"CL9 private writer missing");
    const char *raw=save(lua.coreHandle,r.c_str(),p.c_str()); if(!raw) throw std::runtime_error(nativeError());
    J receipt=parseJson(std::string(raw)),header=m4Header(root,path);
    J client=J::object(); client["schema"]="C7d-client-metadata-1"; client["checkpoint_sha256"]=hash(readFile(path));
    client["name"]=name; client["kind"]=kind; client["native_header"]=header;
    client["strategic"]=lua.providerState["m4_view"];
    const J &config=lua.ui.vfs.profile["core"];
    for(auto it=config["bundle_files"].o.begin();it!=config["bundle_files"].o.end();++it)
        client["producer"]["bundle_files"][it->first]["sha256"]=it->second["sha256"];
    client["producer"]["database_sha256"]=config["database"]["sha256"];
    client["producer"]["localization_sha256"]=config["localization"]["sha256"];
    client["producer"]["registry_sha256"]=config["registry_identity"]["sha256"];
    client["header"]=menuHeader(header);
    writeNew(root,path+".client.json",client.dump()+"\n");
    require(jsonFile(path+".client.json").dump()==client.dump(),"private client metadata readback failed before publication");
    J row=J::object(); row["name"]=name; row["path"]=path; row["sha256"]=client["checkpoint_sha256"];
    row["client_sha256"]=hash(readFile(path+".client.json")); row["kind"]=kind;
    if(replace>=0) { receipt["previous"]=rows[replace]; rows[replace]=row; } else rows.add(row);
    publish(root,kind,rows); m4Client(root,path);
    receipt["published"]=row; receipt["header"]=header; receipt["confirmed"]=confirmed;
    lua.providerState["m4_last_save"]=row; lua.providerState["m4_error"]=J();
    if(!lua.effects.has("m4_saves")) lua.effects["m4_saves"]=J::array(); lua.effects["m4_saves"].add(receipt);
    writeText("client/out/m4-saves.json",lua.effects["m4_saves"].dump()+"\n"); return row;
}
void m4Delete(const std::string &root,const std::string &path) {
    J row=findRow(root,path); m4Client(root,path);
    std::vector<std::string> files;
    std::string directory=path+".journals";
    m4Path(root,directory+"/.guard",false);
    WIN32_FIND_DATAW data;HANDLE search=FindFirstFileW(wide(directory+"/*").c_str(),&data);
    require(search!=INVALID_HANDLE_VALUE,"private journal inventory failed");
    bool valid=true;
    do {
        std::string name=utf8(data.cFileName);if(name=="." || name=="..") continue;
        if(data.dwFileAttributes&(FILE_ATTRIBUTE_DIRECTORY|FILE_ATTRIBUTE_REPARSE_POINT|FILE_ATTRIBUTE_DEVICE)) { valid=false;break; }
        files.push_back(directory+"/"+name);
    } while(FindNextFileW(search,&data));
    DWORD end=GetLastError();FindClose(search);
    require(valid && end==ERROR_NO_MORE_FILES,"private journal deletion refuses nested/reparse or unreadable entries");
    files.push_back(path+".metadata");files.push_back(path+".client.json");files.push_back(path);
    for(size_t i=0;i<files.size();++i) m4Path(root,files[i],true);
    J rows=indexRead(root,row["kind"].str());
    for(size_t i=0;i<rows.a.size();++i) if(rows[i]["path"].str()==path) { rows.a.erase(rows.a.begin()+i); break; }
    publish(root,row["kind"].str(),rows);
    for(size_t i=0;i<files.size();++i) {
        m4Path(root,files[i],true);
        require(DeleteFileW(wide(files[i]).c_str())!=0,"private checkpoint unlisted but file cleanup failed");
    }
    m4Path(root,directory+"/.guard",false);
    require(RemoveDirectoryW(wide(directory).c_str())!=0,"private checkpoint unlisted but journal directory cleanup failed");
}
void m4Error(LuaHost &lua,const std::string &error) {
    lua.providerState["m4_error"]=error;
    writeText("client/out/m4-error.json",J(error).dump()+"\n");
}
bool m4AutosaveIntent(const J &profile,bool m3,const char *saveFlag) {
    // Match the existing m3-save entry's environment presence, including empty/"0".
    return profile.has("private_generation") || (m3 && saveFlag != NULL);
}
void m4RequireSaveSuccess(const J &state,const std::string &name) {
    const J &save=state["m4_last_save"];
    require(save.type==J::Object && save["kind"].str()=="manual" && save["name"].str()==name,
            "original SaveMenu did not publish the named manual checkpoint");
    require(state["m4_error"].type!=J::String,"original SaveMenu left a save/autosave error: "+state["m4_error"].str());
}
void m4SelfTest() {
    m4ObservationSelfTest();
    J plain=J::object(),generation=J::object();generation["private_generation"]=0;
    require(!m4AutosaveIntent(plain,false,NULL) && !m4AutosaveIntent(plain,true,NULL),"autosave needs explicit save intent");
    const char *saveFlags[]={"1","0",""};
    for(unsigned i=0;i<sizeof(saveFlags)/sizeof(*saveFlags);++i) {
        require(m4AutosaveIntent(plain,true,saveFlags[i]),"m3-save environment presence enables autosave before load");
        require(!m4AutosaveIntent(plain,false,saveFlags[i]),"save environment alone must not enable ordinary M2 autosave");
    }
    require(m4AutosaveIntent(generation,false,NULL),"private generation zero retains autosave intent");
    const std::string name="C5q T140 self-test";
    J saved=J::object();saved["m4_last_save"]["kind"]="manual";saved["m4_last_save"]["name"]=name;
    m4RequireSaveSuccess(saved,name);
    saved["m4_error"]="native autosave request delivery was not enabled before load";
    bool saveRefused=false;try{m4RequireSaveSuccess(saved,name);}catch(const std::exception &e){
        saveRefused=std::string(e.what()).find(saved["m4_error"].str())!=std::string::npos;
    }
    require(saveRefused,"published save with a remaining autosave error must fail positive acceptance");
    saved["m4_error"]=J();m4RequireSaveSuccess(saved,name);
    for(int i=0;i<2;++i) {
        J other=saved;other["m4_last_save"][i==0?"kind":"name"]=i==0?"auto":"another manual save";
        saveRefused=false;try{m4RequireSaveSuccess(other,name);}catch(const std::exception &){saveRefused=true;}
        require(saveRefused,"automatic or differently named save must not satisfy manual SaveMenu acceptance");
    }
    saved.o.erase("m4_last_save");saveRefused=false;
    try{m4RequireSaveSuccess(saved,name);}catch(const std::exception &){saveRefused=true;}
    require(saveRefused,"missing publication must fail positive save acceptance");
    const char *bad[]={""," ","..","a/b","a\\b","a:b","NUL","con.txt","LPT1","COM9.dat","x.","x ","x%","x\n"};
    for(unsigned i=0;i<sizeof(bad)/sizeof(*bad);++i) { bool refused=false;try{m4Name(bad[i]);}catch(...){refused=true;}require(refused,"C7d unsafe name accepted"); }
    m4Name("Rome T128"); m4Name("save.c5rt");
    const char *paths[]={"E:/elsewhere/x.c5rt","E:/civ5-c7d-20261016/saves/../x","E:/civ5-c7d-20261016/saves/manual/a:stream","\\\\.\\C:/x","E:relative"};
    for(unsigned i=0;i<sizeof(paths)/sizeof(*paths);++i) { bool refused=false;try{m4Path(privateRoot(),paths[i],false);}catch(...){refused=true;}require(refused,"C7d path escape accepted"); }
    const char *other = std::string(privateRoot()) == "E:/civ5-c7d-20261016/saves" ? "E:/civ5-c5g-20261017/saves" : "E:/civ5-c7d-20261016/saves";
    bool refused=false;try{m4Path(other,std::string(other)+"/manual/foreign.c5rt",false);}catch(...){refused=true;}
    require(refused,"private saves must not cross task roots");
}
}
