#include "m4.h"
#include "sv_gate.h"
#include "sv_session.h"
#include "../../host/core/civ5core64.h"
namespace c3 {
static const char *privateRoot = "E:/civ5-c7d-20261016/saves";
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
    require(lower(root)==lower(privateRoot),"C7d private root differs from the owner's explicit root");
    m4Path(root,root+"/manual/.root-check",false); return root;
}
std::string m4Path(const std::string &root, const std::string &path, bool existing) {
    std::string r=canonical(root), p=canonical(path);
    require(lower(r)==lower(privateRoot) && lower(p).find(lower(r)+"/")==0,"private root containment refused");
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
    const char *raw=read(r.c_str(),p.c_str()); require(raw!=NULL,nativeError());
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
static J verifiedClient(const std::string &root,const std::string &path) {
    J row=findRow(root,path); m4Path(root,path+".client.json",true);
    require(hash(readFile(path))==row["sha256"].str() && hash(readFile(path+".client.json"))==row["client_sha256"].str(),"private checkpoint/client metadata integrity failed");
    J client=jsonFile(path+".client.json"); require(client["checkpoint_sha256"].str()==row["sha256"].str(),"client metadata binds another checkpoint");
    m4Header(root,path); return client;
}
J m4Save(LuaHost &lua,const std::string &name,const std::string &kind,bool confirmed) {
    std::string root=m4Root(lua.ui.vfs.profile); m4Name(name);
    require(lua.coreHandle && lua.coreFailure.empty() && !lua.providerState["m3_pending"].boolean() &&
        !lua.providerState["loaded_state"]["core_busy"].boolean(),"saving refused while busy, pending, or unhealthy");
    J rows=indexRead(root,kind); int replace=-1;
    for(size_t i=0;i<rows.a.size();++i) if(lower(rows[i]["name"].str())==lower(name)) replace=(int)i;
    require(replace<0 || confirmed,"overwrite requires the original confirmation control");
    std::string path=root+"/"+kind+"/"+uniqueSuffix()+".c5rt",p=m4Path(root,path,false),r=ansi(root);
    svDiskGate("C7d private save publication");
    auto save=(decltype(&civ5core_save_private))GetProcAddress(GetModuleHandleA("civ5core64.dll"),"civ5core_save_private");
    require(save!=NULL,"CL9 private writer missing");
    const char *raw=save(lua.coreHandle,r.c_str(),p.c_str()); require(raw!=NULL,nativeError());
    J receipt=parseJson(std::string(raw)),header=m4Header(root,path);
    J client=J::object(); client["schema"]="C7d-client-metadata-1"; client["checkpoint_sha256"]=hash(readFile(path));
    client["name"]=name; client["kind"]=kind; client["native_header"]=header;
    client["strategic"]=lua.providerState["m4_view"];
    client["header"]=svRoot(lua,"local p=Game.GetActivePlayer(); local civ=GameInfo.Civilizations[PreGame.GetCivilization(p)]; return {"
        "PlayerCivilization=civ.Type,GameSpeed=GameInfo.GameSpeeds[PreGame.GetGameSpeed()].Type,StartEra=GameInfo.Eras[PreGame.GetEra()].Type,"
        "CurrentEra=GameInfo.Eras[Players[p]:GetCurrentEra()].Type,Difficulty=GameInfo.HandicapInfos[PreGame.GetHandicap(p)].Type,"
        "WorldSize=GameInfo.Worlds[PreGame.GetWorldSize()].Type,MapScript=PreGame.GetMapScript(),CivilizationName=PreGame.GetCivilizationDescription(p),"
        "LeaderName=PreGame.GetLeaderName(p),PlayerColor=GameInfo.PlayerColors[PreGame.GetCivilizationColor(p)].Type,TurnNumber=Game.GetGameTurn(),GameType=PreGame.GetGameType()}");
    client["header"]["ActivatedMods"]=J::array();
    J mods=lua.enabledModPairs();
    for(size_t i=0;i<mods.a.size();++i) { J mod=J::object(); mod["ModID"]=mods[i]["id"]; mod["Version"]=mods[i]["version"]; client["header"]["ActivatedMods"].add(mod); }
    writeNew(root,path+".client.json",client.dump()+"\n");
    J row=J::object(); row["name"]=name; row["path"]=path; row["sha256"]=client["checkpoint_sha256"];
    row["client_sha256"]=hash(readFile(path+".client.json")); row["kind"]=kind;
    if(replace>=0) { receipt["previous"]=rows[replace]; rows[replace]=row; } else rows.add(row);
    publish(root,kind,rows); verifiedClient(root,path);
    receipt["published"]=row; receipt["header"]=header; receipt["confirmed"]=confirmed;
    lua.providerState["m4_last_save"]=row; lua.providerState["m4_error"]=J();
    if(!lua.effects.has("m4_saves")) lua.effects["m4_saves"]=J::array(); lua.effects["m4_saves"].add(receipt);
    writeText("client/out/m4-saves.json",lua.effects["m4_saves"].dump()+"\n"); return row;
}
void m4Delete(const std::string &root,const std::string &path) {
    J row=findRow(root,path); verifiedClient(root,path);
    J rows=indexRead(root,row["kind"].str());
    for(size_t i=0;i<rows.a.size();++i) if(rows[i]["path"].str()==path) { rows.a.erase(rows.a.begin()+i); break; }
    // Logical deletion publishes the new list first; immutable checkpoint files stay recoverable.
    publish(root,row["kind"].str(),rows);
}
void m4Error(LuaHost &lua,const std::string &error) {
    lua.providerState["m4_error"]=error;
    writeText("client/out/m4-error.json",J(error).dump()+"\n");
}
void m4SelfTest() {
    const char *bad[]={""," ","..","a/b","a\\b","a:b","NUL","con.txt","LPT1","COM9.dat","x.","x ","x%","x\n"};
    for(unsigned i=0;i<sizeof(bad)/sizeof(*bad);++i) { bool refused=false;try{m4Name(bad[i]);}catch(...){refused=true;}require(refused,"C7d unsafe name accepted"); }
    m4Name("Rome T128"); m4Name("save.c5rt");
    const char *paths[]={"E:/elsewhere/x.c5rt","E:/civ5-c7d-20261016/saves/../x","E:/civ5-c7d-20261016/saves/manual/a:stream","\\\\.\\C:/x","E:relative"};
    for(unsigned i=0;i<sizeof(paths)/sizeof(*paths);++i) { bool refused=false;try{m4Path(privateRoot,paths[i],false);}catch(...){refused=true;}require(refused,"C7d path escape accepted"); }
}
}
