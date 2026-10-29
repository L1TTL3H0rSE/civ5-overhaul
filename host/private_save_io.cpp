// Included by save.cpp after save_v1.h; no native load or decompression in these readers.
#include "private_save_io.h"
#include "private_paths.h"

namespace {
struct PrivateReadHandle {
    HANDLE value;
    explicit PrivateReadHandle(const char* path) : value(CreateFileA(path,GENERIC_READ,FILE_SHARE_READ,NULL,OPEN_EXISTING,
        FILE_ATTRIBUTE_NORMAL|FILE_FLAG_OPEN_REPARSE_POINT,NULL)) {
        if(value==INVALID_HANDLE_VALUE) throw std::runtime_error("cannot open private input read-only");
    }
    ~PrivateReadHandle() {CloseHandle(value);}
};
std::vector<unsigned char> privateBytes(const char* path,unsigned maximum,BY_HANDLE_FILE_INFORMATION* info=NULL) {
    PrivateReadHandle file(path);BY_HANDLE_FILE_INFORMATION found={};
    if(!GetFileInformationByHandle(file.value,&found) || (found.dwFileAttributes&(FILE_ATTRIBUTE_DIRECTORY|FILE_ATTRIBUTE_REPARSE_POINT))
        || found.nFileSizeHigh || found.nFileSizeLow>maximum)
        throw std::runtime_error("private input is not a bounded regular file");
    std::vector<unsigned char> data(found.nFileSizeLow);DWORD read=0;
    if(!data.empty() && (!ReadFile(file.value,&data[0],(DWORD)data.size(),&read,NULL) || read!=data.size()))
        throw std::runtime_error("private input read failed");
    if(info) *info=found;return data;
}
void privateWriteNew(const char* path,const std::vector<unsigned char>& bytes) {
    HANDLE file=CreateFileA(path,GENERIC_WRITE,0,NULL,CREATE_NEW,FILE_ATTRIBUTE_NORMAL,NULL);
    if(file==INVALID_HANDLE_VALUE) throw std::runtime_error("private output exists or cannot be created");
    DWORD written=0;bool ok=bytes.empty() || (WriteFile(file,&bytes[0],(DWORD)bytes.size(),&written,NULL) && written==bytes.size());
    if(ok) ok=FlushFileBuffers(file)!=FALSE;
    if(!CloseHandle(file)) ok=false;
    // A failed new file is retained for diagnosis. This service never removes an artifact.
    if(!ok) throw std::runtime_error("private write/flush failed; incomplete new artifact retained");
}
// Exact host gameplay/callback journals. Call tracing, command/request ledgers,
// performance measurements and qualification-only logs are separate artifacts.
const char* const privateJournalNames[]={"unit_messages.jsonl","selection.jsonl","notification_activations.jsonl",
    "turn_status.jsonl","steam_stat_unavailable.jsonl","animation_resets.jsonl","mission_ends.jsonl","mod_queries.jsonl",
    "unit_embark.jsonl","minimap_selection.jsonl","wall_changed.jsonl","city_captured.jsonl","era_changed.jsonl",
    "golden_age.jsonl","era_art.jsonl","city_damage.jsonl","combat.jsonl","simultaneous_diplomacy.jsonl",
    "trade_offers.jsonl","events.jsonl","minor_protection.jsonl","minor_bully_gold.jsonl","production_refunds.jsonl",
    "diplomacy.jsonl","trade_actions.jsonl"};
typedef std::map<std::string,std::vector<unsigned char> > PrivateJournalData;
bool privateAbsent(const std::string& path) {
    DWORD attributes=GetFileAttributesA(path.c_str());
    if(attributes!=INVALID_FILE_ATTRIBUTES) return false;
    if(GetLastError()!=ERROR_FILE_NOT_FOUND) throw std::runtime_error("private journal path cannot be inspected");
    return true;
}
PrivateJournalData privateReadJournals(const char* save,const std::map<std::string,std::string>& metadata) {
    std::map<std::string,std::string>::const_iterator format=metadata.find("JournalFormat");
    if(format==metadata.end() || format->second!="CL9JOURNALS1") throw std::runtime_error("private checkpoint journal companion unavailable");
    std::string directory=cl9private::canonical((std::string(save)+".journals").c_str());cl9private::directories(directory);
    PrivateJournalData result;size_t total=0;unsigned count=0;
    for(std::map<std::string,std::string>::const_iterator i=metadata.begin();i!=metadata.end();++i)
        if(i->first.compare(0,8,"journal.")==0) ++count;
    for(unsigned i=0;i<sizeof privateJournalNames/sizeof *privateJournalNames;++i) {
        const char* name=privateJournalNames[i];std::string path=directory+"\\"+name;
        std::map<std::string,std::string>::const_iterator hash=metadata.find(std::string("journal.")+name);
        if(hash==metadata.end()) {
            if(!privateAbsent(path)) throw std::runtime_error("unrecorded private journal companion");
            continue;
        }
        std::vector<unsigned char> bytes=privateBytes(path.c_str(),64u<<20);
        total+=bytes.size();if(total>(64u<<20)) throw std::runtime_error("private journal companions exceed 64 MiB");
        if(saveBytesHash(bytes.empty()?NULL:&bytes[0],bytes.size())!=hash->second)
            throw std::runtime_error("private journal companion SHA256 mismatch");
        result[name].swap(bytes);
    }
    if(count!=result.size()) throw std::runtime_error("unknown private journal companion name");
    return result;
}
void privateChecksum(const std::vector<unsigned char>& bytes,size_t minimum,const char* magic) {
    if(bytes.size()<minimum || memcmp(&bytes[0],magic,8)
        || saveBytesHash(&bytes[0],bytes.size()-64)!=std::string((const char*)&bytes[bytes.size()-64],64))
        throw std::runtime_error("private header magic, length or SHA256 mismatch");
}
void privateFields(Reader& reader,unsigned count,std::map<std::string,std::string>& fields,bool allowEmpty=false) {
    for(unsigned i=0;i<count && reader.ok;++i) {
        std::string key=reader.str(),value=reader.str();
        if(key.empty() || (!allowEmpty && value.empty()) || key.find('\0')!=std::string::npos || value.find('\0')!=std::string::npos
            || !fields.insert(std::make_pair(key,value)).second)
            throw std::runtime_error("private header has an empty, duplicate or NUL field");
    }
    if(!reader.ok) throw std::runtime_error("private header fields are truncated");
}
std::string privateOriginalString(Reader& reader) {
    std::string value=reader.str();
    if(!reader.ok || value.find('\0')!=std::string::npos || (!value.empty()
        && !MultiByteToWideChar(CP_UTF8,MB_ERR_INVALID_CHARS,value.data(),(int)value.size(),NULL,0)))
        throw std::runtime_error("original-save header string is not bounded UTF-8");
    return value;
}
std::string privateJsonText(const std::string& text) {
    std::string result="\"";
    for(size_t i=0;i<text.size();++i) {
        unsigned char c=text[i];
        if(c=='"' || c=='\\') {result+='\\';result+=c;}
        else if(c<32) {char hex[7];sprintf(hex,"\\u%04x",c);result+=hex;}
        else result+=c;
    }
    return result+'"';
}
void privateOriginalMetadata(Reader& reader,PrivateSaveHeader& header) {
    header.metadata["GameVersion"]=privateOriginalString(reader);header.metadata["Build"]=privateOriginalString(reader);
    header.turn=reader.u32();
    if(!reader.need(1)) throw std::runtime_error("original-save game type is truncated");
    unsigned value=reader.d[reader.o++];char gameType[8];
    sprintf(gameType,"%d",value<128?(int)value:(int)value-256);
    header.metadata["GameType"]=gameType;
    if(!reader.ok || header.turn>INT_MAX) throw std::runtime_error("original-save turn is outside int32");
    const char* fields[]={"PlayerCivilization","Difficulty","StartEra","CurrentEra","GameSpeed","WorldSize","MapScript"};
    for(unsigned i=0;i<sizeof fields/sizeof *fields;++i) header.metadata[fields[i]]=privateOriginalString(reader);
    unsigned dlcs=reader.u32();std::string dlc="[";if(dlcs>=256) throw std::runtime_error("original-save DLC count refused");
    for(unsigned i=0;i<dlcs;++i) {
        if(!reader.need(16)) throw std::runtime_error("original-save DLC GUID truncated");
        GUID guid;memcpy(&guid,&reader.d[reader.o],16);reader.skip(16);
        unsigned enabled=reader.u32();std::string name=privateOriginalString(reader);
        if(enabled>1) throw std::runtime_error("original-save DLC enabled flag invalid");
        char id[37];sprintf(id,"%08x-%04x-%04x-%02x%02x-%02x%02x%02x%02x%02x%02x",guid.Data1,guid.Data2,guid.Data3,
            guid.Data4[0],guid.Data4[1],guid.Data4[2],guid.Data4[3],guid.Data4[4],guid.Data4[5],guid.Data4[6],guid.Data4[7]);
        if(i) dlc+=',';dlc+="{\"ID\":"+privateJsonText(id)+",\"Enabled\":"+(enabled?"true":"false")+",\"Name\":"+privateJsonText(name)+"}";
    }
    unsigned count=reader.u32();std::string mods="[";if(count>=256) throw std::runtime_error("original-save mod count refused");
    for(unsigned i=0;i<count;++i) {
        std::string id=privateOriginalString(reader);unsigned version=reader.u32();std::string name=privateOriginalString(reader);
        if(!version || name.empty()) throw std::runtime_error("original-save mod version/name invalid");
        char number[16];sprintf(number,"%u",version);
        if(i) mods+=',';mods+="{\"ModID\":"+privateJsonText(id)+",\"Version\":"+number+",\"Name\":"+privateJsonText(name)+"}";
    }
    header.metadata["DLCHeaderJSON"]=dlc+"]";header.metadata["ActivatedModsJSON"]=mods+"]";
    header.metadataPresent=true;
}
void privateMetadata(const char* path,PrivateSaveHeader& header) {
    std::string name=std::string(path)+".metadata";
    DWORD attributes=GetFileAttributesA(name.c_str());
    if(attributes==INVALID_FILE_ATTRIBUTES && GetLastError()==ERROR_FILE_NOT_FOUND) return;
    std::vector<unsigned char> data=privateBytes(name.c_str(),65536);
    privateChecksum(data,80,"CL9META1");Reader r(data,8);unsigned count=r.u32();
    if(!count || count>128) throw std::runtime_error("private metadata field count refused");
    privateFields(r,count,header.metadata,true);
    if(r.o!=data.size()-64 || header.metadata["checkpoint_sha256"]!=header.sha256)
        throw std::runtime_error("private metadata does not belong to this checkpoint");
    header.metadataPresent=true;
}
}

bool readPrivateSaveHeader(const char* path,PrivateSaveHeader& output,std::string& error) {
    try {
        PrivateSaveHeader header;BY_HANDLE_FILE_INFORMATION info={};
        std::vector<unsigned char> data=privateBytes(path,(unsigned)kMaxSave,&info);
        header.bytes=data.size();header.sha256=saveBytesHash(data.empty()?NULL:&data[0],data.size());
        header.modifiedFiletime=((unsigned __int64)info.ftLastWriteTime.dwHighDateTime<<32)|info.ftLastWriteTime.dwLowDateTime;
        if(data.size()>=8 && !memcmp(&data[0],"CIV5",4)) {
            if(!parseHeader(data,header.description,error)) return false;
            Reader r(data,4);header.layout=r.u32();header.original=true;privateOriginalMetadata(r,header);
            output=header;return true;
        }
        privateChecksum(data,100,"C5RTSAVE");Reader r(data,8);
        header.layout=r.u32();unsigned count=r.u32();
        if(header.layout!=2 || count!=15) throw std::runtime_error("private client service requires v2 layout with 15 fields");
        privateFields(r,count,header.fields);
        const char* names[]={"runtime_version","runtime_sha256","host_sha256","dll_sha256","db_sha256","text_sha256",
            "fixture_sha256","rules","mods","checkpoint","commands_path","commands_sha256","parent_save_sha256","native_state","diagnostic_history"};
        for(unsigned i=0;i<sizeof names/sizeof *names;++i) {
            if(!header.fields.count(names[i])) throw std::runtime_error("private v2 header field missing");
            if(strstr(names[i],"_sha256")) {
                const std::string& hash=header.fields[names[i]];
                if(hash.size()!=64 || hash.find_first_not_of("0123456789abcdef")!=std::string::npos)
                    throw std::runtime_error("private v2 identity hash malformed");
            }
        }
        if(header.fields["runtime_version"]!="civ5-x64-save-v1" || header.fields["native_state"]!="vp-r10-v2"
            || header.fields["diagnostic_history"]!="host-events-v2" || header.fields["checkpoint"]!="final")
            throw std::runtime_error("private v2 native state or checkpoint unsupported");
        header.turn=r.u32();header.player=r.u32();unsigned pre=r.u32(),raw=r.u32(),compressed=r.u32();
        if(!r.ok || r.o>65536 || header.turn>INT_MAX || header.player>=MAX_PLAYERS || !pre || raw<=pre || raw>kMaxGameData
            || !compressed || r.o>data.size()-64 || compressed!=data.size()-64-r.o)
            throw std::runtime_error("private v2 length or checkpoint invalid");
        privateMetadata(path,header);
        if(header.metadata.count("JournalFormat")) privateReadJournals(path,header.metadata);
        output=header;return true;
    } catch(const std::exception& e) {error=e.what();return false;}
}

bool writePrivateSaveMetadata(const char* checkpoint,const char* path,const std::map<std::string,std::string>& input,std::string& error) {
    try {
        if(input.size()>127) throw std::runtime_error("private metadata exceeds field bound");
        std::map<std::string,std::string> fields=input;fields["checkpoint_sha256"]=saveFileHash(checkpoint);
        std::vector<unsigned char> bytes;bytes.insert(bytes.end(),"CL9META1","CL9META1"+8);saveU32(bytes,(unsigned)fields.size());
        for(std::map<std::string,std::string>::const_iterator it=fields.begin();it!=fields.end();++it) {
            saveString(bytes,it->first);
            if(it->second.empty()) saveU32(bytes,0);else saveString(bytes,it->second);
        }
        if(bytes.size()>65536-64) throw std::runtime_error("private metadata exceeds 64 KiB");
        std::string hash=saveBytesHash(&bytes[0],bytes.size());bytes.insert(bytes.end(),hash.begin(),hash.end());
        std::string temporary=std::string(path)+".metadata.tmp",target=std::string(path)+".metadata";
        privateWriteNew(temporary.c_str(),bytes);
        if(!MoveFileExA(temporary.c_str(),target.c_str(),MOVEFILE_WRITE_THROUGH))
            throw std::runtime_error("private metadata publication failed; checkpoint and temporary metadata retained");
        return true;
    } catch(const std::exception& e) {error=e.what();return false;}
}

bool importPrivateSaveCopy(const char* source,const char* target,PrivateSaveHeader& header,std::string& error) {
    try {
        std::vector<unsigned char> bytes=privateBytes(source,(unsigned)kMaxSave);
        std::string description;
        if(!parseHeader(bytes,description,error)) return false;
        const std::string before=saveBytesHash(&bytes[0],bytes.size());
        privateWriteNew(target,bytes);
        if(saveFileHash(source)!=before || saveFileHash(target)!=before)
            throw std::runtime_error("original-save import source or copy changed");
        return readPrivateSaveHeader(target,header,error);
    } catch(const std::exception& e) {error=e.what();return false;}
}

bool privateSaveMatchesCurrent(const PrivateSaveHeader& header,const char* db,const char* text,const char* mods,std::string& error) {
    try {
        if(header.original) throw std::runtime_error("same-process exact reload requires a private v2 checkpoint");
        if(!header.metadata.count("JournalFormat")) throw std::runtime_error("private reload requires checkpoint journal companions");
        if(runtimeSaveIdentity.size()!=9) throw std::runtime_error("loaded runtime identity unavailable");
        for(std::map<std::string,std::string>::const_iterator it=runtimeSaveIdentity.begin();it!=runtimeSaveIdentity.end();++it) {
            std::map<std::string,std::string>::const_iterator found=header.fields.find(it->first);
            if(it->first!="fixture_sha256" && (found==header.fields.end() || found->second!=it->second))
                throw std::runtime_error("private reload identity differs: "+it->first);
        }
        if(saveFileHash(db)!=header.fields.find("db_sha256")->second || saveFileHash(text)!=header.fields.find("text_sha256")->second)
            throw std::runtime_error("fresh reload database copies differ from checkpoint identity");
        std::string expected="modded.db-sha256="+header.fields.find("db_sha256")->second+";gameplay-lua=unsupported";
        if(mods && *mods) expected+=";activated-registry-sha256="+saveFileHash(mods);
        if(expected!=header.fields.find("mods")->second) throw std::runtime_error("reload mod registry differs from checkpoint identity");
        return true;
    } catch(const std::exception& e) {error=e.what();return false;}
}

bool capturePrivateSaveJournals(const char* output,const char* save,std::map<std::string,std::string>& metadata,std::string& error) {
    try {
        std::string source=cl9private::canonical(output);cl9private::directories(source);
        std::string directory=cl9private::canonical((std::string(save)+".journals").c_str());
        if(!CreateDirectoryA(directory.c_str(),NULL)) throw std::runtime_error("private journal directory exists or cannot be created");
        size_t total=0;
        for(unsigned i=0;i<sizeof privateJournalNames/sizeof *privateJournalNames;++i) {
            const char* name=privateJournalNames[i];std::string path=source+"\\"+name;
            if(privateAbsent(path)) continue;
            std::vector<unsigned char> bytes=privateBytes(path.c_str(),64u<<20);
            total+=bytes.size();if(total>(64u<<20)) throw std::runtime_error("private journal companions exceed 64 MiB");
            privateWriteNew((directory+"\\"+name).c_str(),bytes);
            metadata[std::string("journal.")+name]=saveBytesHash(bytes.empty()?NULL:&bytes[0],bytes.size());
        }
        metadata["JournalFormat"]="CL9JOURNALS1";return true;
    } catch(const std::exception& e) {error=e.what();return false;}
}
bool privateJournalOutputIsFresh(const char* output,std::string& error) {
    try {
        std::string directory=cl9private::canonical(output);cl9private::directories(directory);
        for(unsigned i=0;i<sizeof privateJournalNames/sizeof *privateJournalNames;++i) {
            std::string path=directory+"\\"+privateJournalNames[i];
            if(!privateAbsent(path) || !privateAbsent(path+".load"))
                throw std::runtime_error("private reload requires fresh output journals and load-evidence names");
        }
        return true;
    } catch(const std::exception& e) {error=e.what();return false;}
}
bool restorePrivateSaveJournals(const char* save,const PrivateSaveHeader& header,const char* output,std::string& error) {
    try {
        PrivateJournalData journals=privateReadJournals(save,header.metadata);
        std::string directory=cl9private::canonical(output);cl9private::directories(directory);
        // Preserve the new generation's native-load diagnostics separately. No
        // existing file is overwritten or deleted, including on partial failure.
        for(unsigned i=0;i<sizeof privateJournalNames/sizeof *privateJournalNames;++i) {
            std::string path=directory+"\\"+privateJournalNames[i];
            if(!privateAbsent(path) && !MoveFileExA(path.c_str(),(path+".load").c_str(),MOVEFILE_WRITE_THROUGH))
                throw std::runtime_error("private load diagnostics could not be retained");
            PrivateJournalData::const_iterator found=journals.find(privateJournalNames[i]);
            if(found!=journals.end()) privateWriteNew(path.c_str(),found->second);
        }
        return true;
    } catch(const std::exception& e) {error=e.what();return false;}
}

bool readPrivateRefundHistory(const char* save,const PrivateSaveHeader& header,std::vector<std::string>& rows,std::string& error) {
    try {
        PrivateJournalData journals=privateReadJournals(save,header.metadata);
        PrivateJournalData::const_iterator found=journals.find("production_refunds.jsonl");
        if(found==journals.end()) {rows.clear();return true;}
        const std::vector<unsigned char>& bytes=found->second;
        std::vector<std::string> result;size_t start=0;
        for(size_t i=0;i<bytes.size();++i) {
            if(bytes[i]==0) throw std::runtime_error("private refund journal contains NUL");
            if(bytes[i]!='\n') continue;
            size_t end=i;if(end>start && bytes[end-1]=='\r') --end;
            if(end<=start || bytes[start]!='{' || bytes[end-1]!='}')
                throw std::runtime_error("private refund journal row framing invalid");
            result.push_back(std::string((const char*)&bytes[start],end-start));start=i+1;
        }
        if(start!=bytes.size()) throw std::runtime_error("private refund journal has a partial row");
        rows.swap(result);return true;
    } catch(const std::exception& e) {error=e.what();return false;}
}
