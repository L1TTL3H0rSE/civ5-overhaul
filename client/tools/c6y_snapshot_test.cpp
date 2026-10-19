#include "../src/c6_world.h"
using namespace c3;
static J plots() {
    J value=parseJson("{\"width\":166,\"height\":118,\"wrap_x\":false,\"wrap_y\":false,\"checkpoint\":{\"turn\":129,\"year\":-775,\"active_player\":0,\"team\":0,\"human\":true,\"turn_active\":true},\"plots\":[]}");
    for(int i=0;i<19588;++i) { J p=J::object();p["index"]=i;p["x"]=i%166;p["y"]=i/166;p["visible"]=p["revealed"]=true;value["plots"].add(p); }return value;
}
static void rejected(const C6MeasuredSnapshot &provider,const J &binding,const J &legal) {
    require(provider.grid(65,33,binding,legal).type==J::Null && provider.cube(c6Cube(65,33),binding,legal).type==J::Null,"C6y rejected state exposed height");
}
int main(int argc,char **argv) {
    try {
        require(argc==3 || argc==4,"table, output directory and optional live receipt required");J table=jsonFile(argv[1]);C6MeasuredSnapshot provider;
        require(provider.load(table),provider.diagnostic);
        J resume=parseJson("{\"resume_api\":\"CL3 synchronous on CL5; unchanged T129 capture state\",\"resume_reply\":{\"status\":\"ok\"},\"commands\":[],\"loaded_legal\":{\"phase\":\"human_active\",\"turn\":128,\"player\":0,\"next_sequence\":1},\"diplomacy\":[{\"dialogue\":{\"from\":9,\"state\":12},\"request\":\"1 2 128 diplomacy 0 -1 diplomacy_choice 9 0 -\",\"reply\":{\"status\":\"ok\"}},{\"dialogue\":{\"from\":16,\"state\":4},\"request\":\"1 3 128 diplomacy 0 -1 diplomacy_choice 16 0 -\",\"reply\":{\"status\":\"ok\"}}]}");
        J legal=parseJson("{\"turn\":129,\"phase\":\"human_active\",\"player\":0,\"next_sequence\":4}"),observer=plots();
        std::string save=table["inputs"]["save_sha256"].str();J binding=c6MeasuredBinding(save,resume,observer,legal,2);
        require(binding["status"].str()=="MEASURED-SNAPSHOT",binding.dump());Bytes grid,cube;
        for(int y=0;y<118;++y) for(int x=0;x<166;++x) {
            J a=provider.grid(x,y,binding,legal),b=provider.cube(c6Cube(x,y),binding,legal);
            require(a.a.size()==4 && a.dump()==b.dump(),"C6y grid/cube agreement");
            for(int i=0;i<4;++i) { float n=(float)a[i].num();const Byte *p=(const Byte *)&n;grid.insert(grid.end(),p,p+4);n=(float)b[i].num();p=(const Byte *)&n;cube.insert(cube.end(),p,p+4); }
        }
        writeFile(std::string(argv[2])+"/grid.f32",grid);writeFile(std::string(argv[2])+"/cube.f32",cube);
        int refusals=0;
        rejected(provider,c6MeasuredBinding(std::string(64,'0'),resume,observer,legal,2),legal);++refusals;
        rejected(provider,c6MeasuredBinding(save,resume,observer,legal,-1),legal);++refusals;
        rejected(provider,J(),legal);++refusals;
        J flag=J::object();flag["status"]="MEASURED-SNAPSHOT";rejected(provider,flag,legal);++refusals;
        for(int mutation=0;mutation<11;++mutation) {
            J r=resume,p=observer,l=legal;
            if(mutation==0) r["diplomacy"][0]["request"]="1 1 128 diplomacy 0 -1 diplomacy_choice 9 1 -";
            if(mutation==1) r["diplomacy"][1]["reply"]["status"]="error";
            if(mutation==2) r["commands"].add("later input");
            if(mutation==3) r["resume_api"]="interactive";
            if(mutation==4) p["checkpoint"]["turn"]=130;
            if(mutation==5) p["checkpoint"]["team"]=1;
            if(mutation==6) p["wrap_x"]=true;
            if(mutation==7) p["plots"].a.pop_back();
            if(mutation==8) l["next_sequence"]=5;
            if(mutation==9) l["phase"]="unknown";
            if(mutation==10) { r["loaded_legal"]["next_sequence"]=2;r["diplomacy"][0]["request"]="1 3 128 diplomacy 0 -1 diplomacy_choice 9 0 -";r["diplomacy"][1]["request"]="1 4 128 diplomacy 0 -1 diplomacy_choice 16 0 -";l["next_sequence"]=5; }
            rejected(provider,c6MeasuredBinding(save,r,p,l,2),l);++refusals;
        }
        J changed=legal;changed["next_sequence"]=5;rejected(provider,binding,changed);++refusals;
        J hidden=observer;hidden["plots"][33*166+65]["visible"]=false;rejected(provider,c6MeasuredBinding(save,resume,hidden,legal,2),legal);++refusals;
        const double bad[][2]={{65.5,33},{65,33.5},{65.000000001,33},{-1,0},{166,0},{0,118},{0,-1},{1e30,0},{0,std::numeric_limits<double>::infinity()}};
        for(size_t i=0;i<sizeof(bad)/sizeof(*bad);++i) { require(provider.grid(bad[i][0],bad[i][1],binding,legal).type==J::Null,"C6y off-centre grid accepted");++refusals; }
        J malformed=c6Cube(65,33);malformed[0]=malformed[0].num()+.5;malformed[2]=-malformed[0].num()-malformed[1].num();
        require(provider.cube(malformed,binding,legal).type==J::Null,"C6y fractional cube accepted");++refusals;
        malformed=c6Cube(65,33);malformed[0]=malformed[0].num()+.000000001;malformed[2]=-malformed[0].num()-malformed[1].num();
        require(provider.cube(malformed,binding,legal).type==J::Null,"C6y tiny fractional cube accepted");++refusals;
        malformed=c6Cube(65,33);malformed[2]=0;require(provider.cube(malformed,binding,legal).type==J::Null,"C6y non-cube accepted");++refusals;
        for(int mutation=0;mutation<11;++mutation) {
            J broken=table;
            if(mutation==0) broken["raw16_le_base64"].s.resize(broken["raw16_le_base64"].s.size()-1);
            if(mutation==1) broken["sha256_world_x_f32_le"]=std::string(64,'0');
            if(mutation==2) broken["world_y_f32_le_base64"].s[0]='!';
            if(mutation==3) broken["raw16_le_base64"].s[0]='A';
            if(mutation==4) broken["phase"]="unknown";
            if(mutation==5) broken["transform"]["sz"]=1.;
            if(mutation==6) broken["z_f32_le_sha256"]=std::string(64,'0');
            if(mutation==7) broken["world_x_f32_le_base64"].s.resize(4);
            if(mutation==8) broken["world_y_f32_le_base64"].s.resize(4);
            if(mutation==9) broken["sha256_raw16_le"]=std::string(64,'0');
            if(mutation==10) broken["sha256_world_y_f32_le"]=std::string(64,'0');
            require(!provider.load(broken),"C6y malformed table accepted");rejected(provider,binding,legal);++refusals;
            require(provider.load(table),provider.diagnostic);
        }
        J report=J::object();report["status"]="PASS";report["centres_per_entrypoint"]=19588;report["rejections"]=refusals;
        report["grid_sha256"]=hash(grid);report["cube_sha256"]=hash(cube);report["scope"]="actual C++ provider; synthetic observer mask and runtime receipts; no live core or UI claim";
        if(argc==4) {
            J live=jsonFile(argv[3]);J bound=c6MeasuredBinding(live["save_hash"].str(),live["resume"],live["plots"],live["legal"],(int)live["blocker"].num(-1));
            J summary=bound;summary["visible_plots"]=(int)std::count(bound["visible"].s.begin(),bound["visible"].s.end(),'1');summary.o.erase("visible");summary.o.erase("legal");
            report["live_receipt_binding"]=summary;report["live_receipt_sha256"]=hash(readFile(argv[3]));
            report["status"]="LIVE RECEIPT NOT YET VERIFIED";
            writeText(std::string(argv[2])+"/native.json",report.dump()+"\n");
            require(bound["status"].str()=="MEASURED-SNAPSHOT" && summary["visible_plots"].num()>0,"C6y live receipt did not qualify: "+summary.dump());
            size_t visible=bound["visible"].s.find('1'),hidden=bound["visible"].s.find('0');
            require(provider.grid((int)visible%166,(int)visible/166,bound,live["legal"]).a.size()==4,"C6y live visible centre unresolved");
            if(hidden!=std::string::npos) require(provider.grid((int)hidden%166,(int)hidden/166,bound,live["legal"]).type==J::Null,"C6y live hidden centre exposed");
            report["live_receipt_provider_boundary"]="PASS; receipt replay, not live UI calls";
            report["status"]="PASS";
        }
        writeText(std::string(argv[2])+"/native.json",report.dump()+"\n");printf("PASS C6y actual provider: 19588 grid + 19588 cube centres; %d rejections\n",refusals);return 0;
    } catch(const std::exception &e) { fprintf(stderr,"FAIL %s\n",e.what());return 1; }
}
