#include "../src/vector_probe.h"
#include "../src/c6_world.h"
#include "../src/m4.h"
using namespace c3;
static J lastCall(MenuProbe &p,const J &cube) {
    const J &calls=p.lua.effects["c6k_height_calls"];require(calls.o.size()==1,"C6y one measured dispatch expected");
    J row=calls.o.begin()->second;require(row["status"].str()=="UNRESOLVED-Z","C6y no-core fixture exposed height");
    require(row["cube"].a.size()==cube.a.size(),"C6y forwarded cube shape");
    for(size_t i=0;i<cube.a.size();++i) {
        require(row["cube"][i].type==cube[i].type,"C6y forwarded cube type");
        if(cube[i].type==J::Number) { double actual=row["cube"][i].num(),expected=cube[i].num();require(memcmp(&actual,&expected,8)==0,"C6y forwarded cube binary64 bits"); }
    }
    require(p.lua.effects["c6k_height_phase_reads"]["count"].num()==0,"C6y no-core fixture called legal reader");
    return row;
}
static J privateRootChecks(MenuProbe &p,const J &profile) {
    J rows=J::array();const std::string root="E:/civ5-c6y-20261019/saves";
    const char *value=getenv("CIV5_C6Y");std::string oldC6y=value?value:"";
    value=getenv("CIV5_C5Q");std::string oldC5q=value?value:"";
    value=getenv("CIV5_C5R");std::string oldC5r=value?value:"";
    auto refused=[&](const char *name,const std::string &candidate,const char *expected) {
        J trial=profile;trial["private_saves"]["root"]=candidate;std::string error;
        try { m4Root(trial); } catch(const std::exception &e) { error=e.what(); }
        require(error==expected,std::string("C6y root refusal differs: ")+name);
        J row=J::object();row["case"]=name;row["reason"]=error;rows.add(row);
    };
    const char *disabled[]={"","0","01"};
    for(int i=0;i<3;++i) {
        require(_putenv_s("CIV5_C6Y",disabled[i])==0,"C6y test environment update");
        refused(i==0?"unset":disabled[i],root,"private root differs from the owner's explicit task root");
    }
    require(_putenv_s("CIV5_C6Y","1")==0 && _putenv_s("CIV5_C5Q","1")==0 && _putenv_s("CIV5_C5R","1")==0,"C6y test environment update");
    require(m4Root(profile)==root,"C6y exact root admission");
    J row=J::object();row["case"]="exact1 with historical flag";row["root"]=root;rows.add(row);
    J name=p.run("Path.GetFileNameWithoutExtension('Maps/EuroGiant.Civ5Map')");
    require(name.a.size()==1 && name[0]["value"].str()=="EuroGiant","C6y ordinary map basename");
    row=J::object();row["case"]="actual Lua ordinary map basename";row["result"]=name;rows.add(row);
    refused("foreign with mixed flags","E:/civ5-c5q-20261019/saves","private root differs from the owner's explicit task root");
    refused("C5r with mixed flags","E:/civ5-c5r-20261019/saves","private root differs from the owner's explicit task root");
    refused("relative","saves","private path must be absolute on a local drive");
    refused("traversal",root+"/../saves","invalid private save name");
    std::string error;
    try { m4Path(root,root+"-other/manual/.root-check",false); } catch(const std::exception &e) { error=e.what(); }
    require(error=="private root containment refused","C6y sibling prefix admission");
    row=J::object();row["case"]="sibling prefix";row["reason"]=error;rows.add(row);
    require(_putenv_s("CIV5_C6Y",oldC6y.c_str())==0 && _putenv_s("CIV5_C5Q",oldC5q.c_str())==0 && _putenv_s("CIV5_C5R",oldC5r.c_str())==0,"C6y test environment restore");
    return rows;
}
int main(int argc,char **argv) {
    try {
        require(argc==6,"profile, install, mods, actual receipt and output required");
        J profile=jsonFile(argv[1]);profile["m2"]=false;profile["provider_state"]["native_surface"]=true;
        Vfs v(argv[2],argv[3],"client/spec",profile);UI ui(v,1920,1080,1,false);MenuProbe p(ui);
        p.context=ui.create(parseXml("<Context><WorldAnchor ID='Anchor'/></Context>"),NULL,NULL,"C6y-dispatch-fixture");
        p.lua.providerState["loaded_state"]["native_map_provider_present"]=true;
        p.lua.providerState["world_basis"]=c6WorldBasis(166,118,false);p.lua.providerState["world_terrain"]=J();
        p.start();J live=jsonFile(argv[4]);
        J binding=c6MeasuredBinding(live["save_hash"].str(),live["resume"],live["plots"],live["legal"],(int)live["blocker"].num(-1));
        require(binding["status"].str()=="MEASURED-SNAPSHOT","C6y fixture receipt invalid");
        C6MeasuredSnapshot table;require(table.load(jsonFile("client/spec/c6k-height-table.json")),table.diagnostic);
        p.lua.providerState["c6k_height"]=binding;J report=J::object();report["rows"]=J::array();
        report["private_root_read_only_checks"]=privateRootChecks(p,profile);
        const char *expressions[]={"GridToWorld(65.000000001,33)","HexToWorld({x=49,y=33,z=-82})",
            "HexToWorld({x=49.000000001,y=33,z=-82.000000001})","HexToWorld({x='49',y=33,z=-82})",
            "HexToWorld({x=49,y=33})","HexToWorld({x=49.5,y=33,z=-82.5})"};
        J cubes[]={numbers(49,33,-82),numbers(49,33,-82),numbers(49.000000001,33,-82.000000001),
                   parseJson("[null,33,-82]"),parseJson("[49,33,null]"),numbers(49.5,33,-82.5)};
        for(int i=0;i<6;++i) {
            p.lua.effects["c6k_height_calls"]=J();J values=p.run(expressions[i]);
            require((i==0 ? values[2]["value"] : values[0]["value"]["z"]).str()=="UNRESOLVED-Z","C6y Lua NaN sentinel lost");
            J row=lastCall(p,cubes[i]);row["expression"]=expressions[i];row["typed_result"]=values;
            J composed=table.cube(row["cube"],binding,live["legal"]);
            require(i<2 ? composed.a.size()==4 : composed.type==J::Null,"C6y actual forwarded raw cube qualification differs");
            row["direct_provider_composition"]=i<2 ? "MEASURED-SNAPSHOT" : "UNRESOLVED-Z";report["rows"].add(row);
        }
        p.lua.effects["c6k_height_calls"]=J();p.run("Controls.Anchor:SetHexPosition(65.000000001,33)");
        J anchorRow=lastCall(p,cubes[0]);Node *anchor=p.context->controls["Anchor"];
        require(anchor->worldAnchor["unresolved_z"].boolean() && !anchor->worldAnchor["qualified"].boolean(),"C6y unresolved anchor not suppressed");
        anchorRow["anchor"]=anchor->worldAnchor;anchorRow["expression"]="Controls.Anchor:SetHexPosition(65.000000001,33)";report["rows"].add(anchorRow);
        const char *flags[]={"command_inflight","m3_response_inflight","m3_choice_inflight","command_input","cl5_commands","core_failure"};
        // The nonzero handle is never dereferenced: each early guard must reject before legal lookup.
        for(int i=0;i<6;++i) {
            p.lua.coreHandle=1;p.lua.effects["c6k_height_calls"]=J();
            if(i<3) p.lua.providerState[flags[i]]=true;
            if(i==3) p.lua.providerState["command_input"]="fixture input";
            if(i==4) { p.lua.effects["cl5_commands"]=J::array();p.lua.effects["cl5_commands"].add("fixture later command"); }
            if(i==5) p.lua.coreFailure="fixture core error";
            J values=p.run("GridToWorld(65,33)");J row=lastCall(p,cubes[0]);
            require(values[2]["value"].str()=="UNRESOLVED-Z","C6y guarded Lua result exposed height");
            require(row["reason"].str()==(i==5 ? "C6k qualified static capture absent" : "C6k input or operation after the measured phase"),"C6y early guard reason differs");
            row["guard"]=flags[i];report["rows"].add(row);
            if(i<4) p.lua.providerState[flags[i]]=J();
            if(i==4) p.lua.effects["cl5_commands"]=J();
            p.lua.coreFailure.clear();p.lua.coreHandle=0;
        }
        report["status"]="PASS";report["cases"]=(int)report["rows"].a.size();
        report["scope"]="actual Lua dispatch and early guards without live core; forwarded raw values composed with real-receipt provider; live positives and changed-legal tests are separate";
        writeText(argv[5],report.dump()+"\n");printf("PASS C6y Lua dispatch: %d cases, zero live legal reads\n",(int)report["rows"].a.size());return 0;
    } catch(const std::exception &e) { fprintf(stderr,"FAIL %s\n",e.what());return 1; }
}
