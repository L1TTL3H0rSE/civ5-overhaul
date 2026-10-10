#include <windows.h>
#include <psapi.h>
#include <cstdio>
#include <cstdlib>
#include <string>
#include <stdexcept>
#include <fstream>
#include <sstream>
extern "C" __declspec(noreturn) void __cdecl __std_terminate(void) { abort(); }
#include "../core/civ5core64.h"
extern "C" {
#include <lua.h>
#include <lauxlib.h>
#include <lualib.h>
}

static void need(bool ok, const char* error) { if (!ok) throw std::runtime_error(error); }
static void api(int ok) { need(ok != 0, civ5core_last_error()); }
static std::string quote(const std::string& text) {
    std::string out = "\"";
    for (size_t i=0;i<text.size();++i) {
        unsigned char c=text[i];
        if (c=='\\' || c=='\"') { out+='\\'; out+=c; }
        else if (c<32) { char b[7]; sprintf(b,"\\u%04x",c); out+=b; }
        else out+=c;
    }
    return out+'\"';
}
static std::string number(unsigned __int64 n) { char b[32]; sprintf(b,"%I64u",n); return b; }
static unsigned __int64 memory() {
    PROCESS_MEMORY_COUNTERS_EX info = {}; info.cb=sizeof info;
    need(GetProcessMemoryInfo(GetCurrentProcess(),(PROCESS_MEMORY_COUNTERS*)&info,sizeof info)!=FALSE,"memory sample failed");
    return info.PrivateUsage;
}
static DWORD handles() { DWORD count=0; need(GetProcessHandleCount(GetCurrentProcess(),&count)!=FALSE,"handle sample failed"); return count; }
static double now() { LARGE_INTEGER t,f; QueryPerformanceCounter(&t); QueryPerformanceFrequency(&f); return double(t.QuadPart)/f.QuadPart; }
static std::string decimal(double n) { char b[64]; sprintf(b,"%.6f",n); return b; }
static void gate(const char* script,const std::string& name,const std::string& log) {
    std::string command="python \""+std::string(script)+"\" \""+name+"\" \""+log+"\"";
    need(system(command.c_str())==0,"memory gate failed");
}
static bool eval(lua_State* L,const char* script) {
    int top=lua_gettop(L); int code=luaL_dostring(L,script);
    if(code) fprintf(stderr,"Lua: %s\n",lua_tostring(L,-1));
    lua_settop(L,top); return code==0;
}
static std::string values(lua_State* L,const char* script) {
    int top=lua_gettop(L);
    if(luaL_loadfile(L,script) || lua_pcall(L,0,1,0)) {
        std::string error=lua_tostring(L,-1); lua_settop(L,top); throw std::runtime_error(error);
    }
    need(lua_istable(L,-1)!=0,"HUD script did not return a table");
    std::string result="{"; bool first=true; lua_pushnil(L);
    while(lua_next(L,-2)) {
        need(lua_type(L,-2)==LUA_TSTRING,"HUD key is not a string");
        if(!first)result+=','; first=false;
        result+=quote(lua_tostring(L,-2))+":";
        if(lua_type(L,-1)==LUA_TSTRING) result+=quote(lua_tostring(L,-1));
        else if(lua_type(L,-1)==LUA_TNUMBER) result+=decimal(lua_tonumber(L,-1));
        else throw std::runtime_error("HUD value is neither number nor string");
        lua_pop(L,1);
    }
    lua_settop(L,top); return result+"}";
}
static DWORD WINAPI wrongThread(void* handle) {
    return civ5core_close(*(civ5core_handle*)handle)==0 ? 0 : 1;
}
struct AllocationFault { lua_Alloc original; void* context; int remaining; bool triggered; };
static void* failAllocation(void* context, void* pointer, size_t oldSize, size_t newSize) {
    AllocationFault* fault=(AllocationFault*)context;
    if(newSize && fault->remaining>0 && --fault->remaining==0) { fault->triggered=true; return NULL; }
    return fault->original(fault->context,pointer,oldSize,newSize);
}
static void failedAttach(civ5core_handle handle,int allocation) {
    lua_State* state=luaL_newstate(); need(state!=NULL,"fault-control Lua allocation failed"); luaL_openlibs(state);
    AllocationFault fault={}; fault.original=lua_getallocf(state,&fault.context); fault.remaining=allocation;
    lua_setallocf(state,failAllocation,&fault);
    bool refused=civ5core_lua_attach(handle,state)==0;
    std::string error=civ5core_last_error();
    lua_setallocf(state,fault.original,fault.context); lua_close(state);
    need(fault.triggered && refused && !error.empty(),"allocation failure did not return through last_error");
}
int main(int argc,char** argv) {
    SetErrorMode(SEM_FAILCRITICALERRORS | SEM_NOGPFAULTERRORBOX);
    setvbuf(stdout,NULL,_IONBF,0);
    if(argc!=10) { fprintf(stderr,"usage: cl2_probe bundle db text save128 save139 output hud.lua memory_gate.py mods.json\n"); return 3; }
    std::string out=argv[6], rows, error; civ5core_handle h=0,previous=0; lua_State* L=NULL;
    unsigned __int64 startMemory=memory(), afterFirst=0, afterSecond=0;
    DWORD initialHandles=handles(), firstHandles=0, secondHandles=0;
    bool ok=true;
    try {
        need(CreateDirectoryA(out.c_str(),NULL)!=FALSE,"probe output must be a new directory");
        for(int i=0;i<2;++i) {
            std::string run=out+"\\cycle"+number(i+1); need(CreateDirectoryA(run.c_str(),NULL)!=FALSE,"cannot create cycle output");
            std::string db=run+"\\gameplay.db",text=run+"\\text.db";
            need(CopyFileA(argv[2],db.c_str(),TRUE)!=FALSE && CopyFileA(argv[3],text.c_str(),TRUE)!=FALSE,"cannot copy databases");
            civ5core_options options={sizeof options,run.c_str(),argv[9]};
            gate(argv[8],"open-"+number(i+1),out+"\\memory-gates.jsonl");
            double began=now(); h=civ5core_open(argv[1],db.c_str(),text.c_str(),&options);
            need(h!=0,civ5core_last_error()); double opened=now();
            L=luaL_newstate(); need(L!=NULL,"luaL_newstate failed"); luaL_openlibs(L);
            if(previous) need(h!=previous && civ5core_lua_attach(previous,L)==0,"closed generation attached to replacement core");
            need(civ5core_lua_attach(h,L)==0,"attach before load must fail");
            need(civ5core_open(argv[1],db.c_str(),text.c_str(),&options)==0,"second open must fail");
            HANDLE thread=CreateThread(NULL,0,wrongThread,&h,0,NULL); need(thread!=NULL,"cannot create negative-control thread");
            WaitForSingleObject(thread,INFINITE); DWORD code=1; GetExitCodeThread(thread,&code); CloseHandle(thread);
            need(code==0,"wrong-thread close accepted");
            gate(argv[8],"load-"+number(i+1),out+"\\memory-gates.jsonl");
            double loadBegan=now(); api(civ5core_load_save(h,argv[4+i])); double loaded=now();
            failedAttach(h,1);
            need(eval(L,"UI={cl2_sentinel=true}; Game=setmetatable({}, {__newindex=function() error('old fixture proxy') end}); Map=Game; Players=Game; Teams=Game"),"cannot create caller proxy control");
            api(civ5core_lua_attach(h,L));
            need(eval(L,"assert(UI.cl2_sentinel and type(Game.GetGameTurn)=='function')"),"attach changed caller UI or retained fixture proxy");
            need(civ5core_lua_attach(h,L)!=0,"repeat attach to same state failed");
            lua_State* second=luaL_newstate(); luaL_openlibs(second);
            bool rejected=civ5core_lua_attach(h,second)==0; lua_close(second);
            need(rejected,"second independent Lua state silently attached");
            std::string data=values(L,argv[7]);
            need(civ5core_close(h)==0,"close accepted a live attached Lua state");
            need(eval(L,"assert(Game.GetGameTurn()==128 or Game.GetGameTurn()==139)"),"refused close changed bindings");
            unsigned __int64 loadedMemory=memory();
            double closeBegan=now(); civ5core_handle stale=h; previous=h;
            lua_close(L); L=NULL;
            api(civ5core_close(h)); h=0; double closed=now();
            lua_State* fresh=luaL_newstate();
            bool staleRefused=civ5core_lua_attach(stale,fresh)==0;
            lua_close(fresh);
            need(staleRefused,"attach accepted closed handle");
            need(civ5core_close(stale)==0,"duplicate close accepted");
            unsigned __int64 after=memory(); if(i==0)afterFirst=after; else afterSecond=after;
            DWORD afterHandles=handles(); if(i==0)firstHandles=afterHandles; else secondHandles=afterHandles;
            if(i)rows+=',';
            rows+="{\"turn\":"+number(i?139:128)+",\"values\":"+data+",\"open_seconds\":"+decimal(opened-began)
                +",\"load_seconds\":"+decimal(loaded-loadBegan)+",\"close_seconds\":"+decimal(closed-closeBegan)
                +",\"private_loaded_bytes\":"+number(loadedMemory)+",\"private_closed_bytes\":"+number(after)
                +",\"handles_closed\":"+number(afterHandles)
                +",\"lifetime\":\"PASS\"}";
        }
        // Bound declared before measurement: retained commit after cycle 2 <= cycle 1 + 16 MiB.
        need(afterSecond<=afterFirst+16ULL*1024*1024,"second-cycle retained private commit exceeds 16 MiB bound");
        need(secondHandles<=firstHandles,"second cycle leaked process handles");
    } catch(const std::exception& e) { ok=false; error=e.what(); fprintf(stderr,"FAIL: %s\n",e.what()); }
    if(L)lua_close(L); if(h)civ5core_close(h);
    std::ofstream f((out+"\\probe.json").c_str(),std::ios::binary);
    f<<"{\"status\":"<<quote(ok?"PASS":"FAIL")<<",\"error\":"<<quote(error)<<",\"pid\":"<<GetCurrentProcessId()
     <<",\"initial_private_bytes\":"<<startMemory<<",\"final_private_bytes\":"<<memory()
     <<",\"initial_handles\":"<<initialHandles<<",\"final_handles\":"<<handles()
     <<",\"retained_growth_bound_bytes\":16777216,\"cycles\":["<<rows<<"]}\n";
    return ok?0:1;
}
