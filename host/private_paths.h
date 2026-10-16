#pragma once
#include <windows.h>
#include <cstring>
#include <stdexcept>
#include <string>
#include <vector>

// CL9's private service is opt-in. The older path-taking ABI keeps its contract.
namespace cl9private {
inline void require(bool condition,const char* message) {
    if(!condition) throw std::runtime_error(message);
}
inline std::wstring widePath(const std::string& path) {
    int count=MultiByteToWideChar(CP_ACP,MB_ERR_INVALID_CHARS,path.c_str(),-1,NULL,0);
    require(count>0,"private path is not valid Windows ANSI text");
    std::vector<wchar_t> wide(count);
    require(MultiByteToWideChar(CP_ACP,MB_ERR_INVALID_CHARS,path.c_str(),-1,&wide[0],count)==count,"private path decode failed");
    BOOL substituted=FALSE;
    DWORD flags=GetACP()==CP_UTF8?0:WC_NO_BEST_FIT_CHARS;
    BOOL* usedDefault=GetACP()==CP_UTF8?NULL:&substituted;
    int bytes=WideCharToMultiByte(CP_ACP,flags,&wide[0],-1,NULL,0,NULL,usedDefault);
    require(bytes>0 && !substituted,"private path encoding is lossy");
    std::vector<char> back(bytes);
    require(WideCharToMultiByte(CP_ACP,flags,&wide[0],-1,&back[0],bytes,NULL,usedDefault)==bytes
        && !substituted && path==&back[0],"private path encoding does not round trip");
    return &wide[0];
}
inline std::string utf8Path(const std::string& path) {
    std::wstring wide=widePath(path);
    int count=WideCharToMultiByte(CP_UTF8,0,wide.c_str(),-1,NULL,0,NULL,NULL);
    require(count>0,"private path UTF-8 conversion failed");
    std::vector<char> text(count);
    require(WideCharToMultiByte(CP_UTF8,0,wide.c_str(),-1,&text[0],count,NULL,NULL)==count,"private path UTF-8 conversion failed");
    return &text[0];
}
inline void component(const std::string& value) {
    require(!value.empty() && value!="." && value!=".." && value[value.size()-1]!='.' && value[value.size()-1]!=' ',
        "private path has an empty, traversal or trailing-dot/space component");
    require(value.find_first_of(":*?\"<>|") == std::string::npos,"private path has a stream or reserved character");
    for(size_t i=0;i<value.size();++i) require((unsigned char)value[i]>=32,"private path has a control character");
    std::string stem=value.substr(0,value.find('.'));
    require(stem.empty() || stem[stem.size()-1]!=' ',"private path has an ambiguous Windows basename");
    std::wstring base=widePath(stem);
    for(size_t i=0;i<base.size();++i) if(base[i]>=L'a' && base[i]<=L'z') base[i]-=L'a'-L'A';
    require(base!=L"CON" && base!=L"PRN" && base!=L"AUX" && base!=L"NUL" && base!=L"CONIN$" && base!=L"CONOUT$",
        "private path names a Windows device");
    if(base.size()==4 && (base.substr(0,3)==L"COM" || base.substr(0,3)==L"LPT"))
        require(!((base[3]>=L'0' && base[3]<=L'9') || base[3]==0xb9 || base[3]==0xb2 || base[3]==0xb3),
            "private path names a Windows port device");
}
inline std::string canonical(const char* input) {
    require(input!=NULL,"private path is null");
    std::string path(input);
    require(path.size()>3 && path.size()<240 && ((path[0]>='A' && path[0]<='Z') || (path[0]>='a' && path[0]<='z'))
        && path[1]==':' && (path[2]=='\\' || path[2]=='/'),"private path requires an absolute local-drive path shorter than 240 bytes");
    for(size_t i=0;i<path.size();++i) if(path[i]=='/') path[i]='\\';
    if(path[path.size()-1]=='\\') path.resize(path.size()-1);
    size_t start=3;
    while(start<path.size()) {
        size_t end=path.find('\\',start);component(path.substr(start,end==std::string::npos?end:end-start));
        if(end==std::string::npos) break;start=end+1;
    }
    widePath(path);
    char resolved[MAX_PATH];DWORD count=GetFullPathNameA(path.c_str(),MAX_PATH,resolved,NULL);
    require(count>0 && count<MAX_PATH,"private path resolution failed");
    return resolved;
}
inline void directories(const std::string& path) {
    for(size_t end=3;;) {
        std::string part=path.substr(0,end);
        DWORD attributes=GetFileAttributesA(part.c_str());
        require(attributes!=INVALID_FILE_ATTRIBUTES && (attributes&FILE_ATTRIBUTE_DIRECTORY)
            && !(attributes&FILE_ATTRIBUTE_REPARSE_POINT),"private path parent is absent, not a directory or a reparse point");
        if(end==path.size()) break;
        end=path.find('\\',end==3?3:end+1);
        if(end==std::string::npos) end=path.size();
    }
}
inline std::string contained(const char* rootInput,const char* pathInput,bool output) {
    require(pathInput && *pathInput && pathInput[strlen(pathInput)-1]!='\\' && pathInput[strlen(pathInput)-1]!='/',
        "private file path must not end in a separator");
    std::string root=canonical(rootInput),path=canonical(pathInput);
    require(path.size()>root.size()+1 && !_strnicmp(root.c_str(),path.c_str(),root.size()) && path[root.size()]=='\\',
        "private path escapes the caller's declared root");
    directories(root);directories(path.substr(0,path.find_last_of('\\')));
    DWORD attributes=GetFileAttributesA(path.c_str());
    if(output) require(attributes==INVALID_FILE_ATTRIBUTES && GetLastError()==ERROR_FILE_NOT_FOUND,"private output must be a new file");
    else require(attributes!=INVALID_FILE_ATTRIBUTES && !(attributes&(FILE_ATTRIBUTE_DIRECTORY|FILE_ATTRIBUTE_REPARSE_POINT)),
        "private input is absent, not a regular file or a reparse point");
    return path;
}
}
