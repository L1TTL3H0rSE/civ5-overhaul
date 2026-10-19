#include "c6_world.h"
#include "lua_host.h"
#include "../../host/core/civ5core64.h"
namespace c3 {
J c6MeasuredWorldTuple(LuaHost &host,const J &cube,lua_State *L,Node *context) {
    const J &binding=host.providerState["c6k_height"];
    J result;std::string reason="C6k qualified static capture absent";
    if(binding["status"].str()=="MEASURED-SNAPSHOT" && host.coreHandle && host.coreFailure.empty()) {
        reason="C6k input or operation after the measured phase";
        if(!host.providerState["command_inflight"].boolean() && !host.providerState["m3_response_inflight"].boolean() &&
            !host.providerState["m3_choice_inflight"].boolean() && host.providerState["command_input"].type==J::Null &&
            host.effects["cl5_commands"].a.empty()) {
            try {
                auto legal=(decltype(&civ5core_legal_commands))GetProcAddress(GetModuleHandleA("civ5core64.dll"),"civ5core_legal_commands");
                require(legal!=NULL,"C6k live phase reader absent");ULONGLONG started=GetTickCount64();const char *text=legal(host.coreHandle);
                J &reads=host.effects["c6k_height_phase_reads"];reads["count"]=reads["count"].num()+1;reads["milliseconds"]=reads["milliseconds"].num()+(double)(GetTickCount64()-started);
                require(text!=NULL,"C6k live phase unavailable");J current=parseJson(text);
                static C6MeasuredSnapshot table;static bool attempted=false;static std::string loadFailure;
                if(!attempted) {
                    attempted=true;
                    try {
                        Bytes bytes=readFile("client/spec/c6k-height-table.json");require(bytes.size()<=1<<20,"C6k table exceeds 1 MiB");
                        table.load(parseJson(std::string(bytes.begin(),bytes.end())));loadFailure=table.diagnostic;
                    } catch(const std::exception &e) { loadFailure=e.what(); }
                }
                result=table.cube(cube,binding,current);
                reason=loadFailure.empty() ? "C6k non-centre, hidden plot or changed live phase" : loadFailure;
            } catch(const std::exception &e) { reason=e.what(); }
        }
    }
    while(context && !host.contexts.count(context)) context=context->parent;
    J row=J::object();row["context"]=context ? context->instance : "";row["cube"]=cube;
    lua_Debug where;
    for(int level=1;lua_getstack(L,level,&where);++level) if(lua_getinfo(L,"Sl",&where) && where.currentline>0) {
        row["source"]=where.source ? where.source : "";row["line"]=where.currentline;break;
    }
    row["status"]=result.type==J::Null ? "UNRESOLVED-Z" : "MEASURED-SNAPSHOT";
    if(result.type==J::Null) row["reason"]=reason;else row["tuple"]=result;
    J &entry=host.effects["c6k_height_calls"][row.dump()];
    if(entry.type==J::Null) { entry=row;entry["count"]=0;entry["first_sequence"]=host.sequence; }
    entry["count"]=entry["count"].num()+1;
    return result;
}
}
