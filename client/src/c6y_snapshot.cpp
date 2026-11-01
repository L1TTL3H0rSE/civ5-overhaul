#include "c6_world.h"
#include "lua_host.h"
#include "../../host/core/civ5core64.h"
namespace c3 {
J c6MeasuredWorldTuple(LuaHost &host,const J &cube,lua_State *L,Node *context) {
    const J &binding=host.providerState["c6k_height"];
    J result;std::string reason="C6k qualified static capture absent";bool phaseNotRead=false;
    if(binding["status"].str()=="MEASURED-SNAPSHOT" && host.coreHandle && host.coreFailure.empty()) {
        reason="C6k input or operation after the measured phase";
        if(!host.providerState["command_inflight"].boolean() && !host.providerState["m3_response_inflight"].boolean() &&
            !host.providerState["m3_choice_inflight"].boolean() && host.providerState["command_input"].type==J::Null &&
            host.effects["cl5_commands"].a.empty()) {
            try {
                static C6MeasuredSnapshot table;static bool attempted=false;static std::string loadFailure;
                std::string refusal=table.staticRefusal(cube,binding);
                if(!refusal.empty()) {reason=refusal;phaseNotRead=true;}
                else {
                    auto legal=(decltype(&civ5core_legal_commands))GetProcAddress(GetModuleHandleA("civ5core64.dll"),"civ5core_legal_commands");
                    require(legal!=NULL,"C6k live phase reader absent");ULONGLONG started=GetTickCount64();const char *text=legal(host.coreHandle);
                    J &reads=host.effects["c6k_height_phase_reads"];reads["count"]=reads["count"].num()+1;reads["milliseconds"]=reads["milliseconds"].num()+(double)(GetTickCount64()-started);
                    require(text!=NULL,"C6k live phase unavailable");J current=parseJson(text);
                    if(!attempted) {
                        attempted=true;
                        try {
                            Bytes bytes=readFile("client/spec/c6k-height-table.json");require(bytes.size()<=1<<20,"C6k table exceeds 1 MiB");
                            table.load(parseJson(std::string(bytes.begin(),bytes.end())));loadFailure=table.diagnostic;
                        } catch(const std::exception &e) { loadFailure=e.what(); }
                    }
                    result=table.cube(cube,binding,current);
                    reason=loadFailure.empty() ? "C6k non-centre, hidden plot or changed live phase" : loadFailure;
                }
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
    if(phaseNotRead) row["phase_not_read"]=true;
    if(result.type==J::Null) row["reason"]=reason;else row["tuple"]=result;
    J &entry=host.effects["c6k_height_calls"][row.dump()];
    if(entry.type==J::Null) { entry=row;entry["count"]=0;entry["first_sequence"]=host.sequence; }
    entry["count"]=entry["count"].num()+1;
    return result;
}
// C5s (stage 3): the C6n measured main camera as an explicitly named fixture (A6-r5c-idle-1), served only beside a
// MEASURED-SNAPSHOT C6k binding (same save, same T129 idle phase). The measured viewport is 1914x1051; the stored
// matrices are kept and NDC is mapped to this client's physical renderer size (aspect differs, open question Q-C5S-3).
J c6MeasuredCamera(const J &binding,double physicalW,double physicalH) {
    require(binding["status"].str()=="MEASURED-SNAPSHOT","C6n camera fixture needs the qualified C6k snapshot");
    Bytes bytes=readFile("client/spec/c6n-camera.json");J camera=parseJson(std::string(bytes.begin(),bytes.end()));
    require(camera["schema"].str()=="c6n-camera-snapshot/1" && camera["inputs"]["save_sha256"].str()=="613bc25e528579afc21fa44181edf2b6e74ef301cef72b426ccd04f2e04a2fff","C6n camera snapshot identity");
    const J &snapshot=camera["snapshots"][0],&v=snapshot["values"];
    require(snapshot["id"].str()=="A6-r5c-idle-1" && v["camera_image_count"].num()==1 && !v["wrap_x"].boolean(),"C6n one nonwrapping camera image");
    J out=J::object();
    const char *names[]={"view","projection"};
    for(int m=0;m<2;++m) {
        const J &flat=v[names[m]];require(flat.a.size()==16,"C6n flat 4x4 matrix");J rows=J::array();
        for(int r=0;r<4;++r) rows.add(numbers(flat[4*r].num(),flat[4*r+1].num(),flat[4*r+2].num(),flat[4*r+3].num()));
        out[names[m]]=rows;
    }
    out["viewport"]=numbers(physicalW,physicalH);out["extents"]=numbers(0,0,0,0);out["render_in_world"]=false;
    out["copy_translations"]=J::array();out["copy_translations"].add(v["camera_image_translation"]);
    out["fixture"]=snapshot["id"];out["semantic_sha256"]=snapshot["semantic_sha256"];
    out["measured_viewport"]=numbers(v["viewport"]["width"].num(),v["viewport"]["height"].num());
    return out;
}
}

