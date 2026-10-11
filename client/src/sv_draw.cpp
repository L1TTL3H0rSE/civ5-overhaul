#include "sv_draw.h"
namespace c3 {
void SvScene::prepare(UI &ui,const J &snapshot,const J &camera) {
    require(!art,"one SV scene preparation");
    require(camera["provenance"].str()=="explicit diagnostic stimulus; restored native camera UNKNOWN",
        "C6 camera must carry its unqualified diagnostic provenance");
    require(camera["renderer_viewport"].dump()==numbers(ui.screen.x*ui.scale,ui.screen.y*ui.scale).dump(),"camera physical viewport mismatch");
    require(camera["pan"].a.size()==2 && camera["zoom"].type==J::Number && camera["zoom"].num()>0,"explicit positive camera zoom/pan required");
    viewport=Vec(camera["renderer_viewport"][0].num(),camera["renderer_viewport"][1].num());
    pan=Vec(camera["pan"][0].num(),camera["pan"][1].num());zoom=camera["zoom"].num();hd=camera["HD"].boolean(true);
    art=new SvArt(ui.vfs);draws=J::array();report["camera"]=camera;report["status"]="PARTIAL: contracted resource primitives and C4b HUD only";
    report["snapshot_counts"]=snapshot["counts"];report["layers"]=J::object();report["gaps"]=J::array();
    const char *layers[]={"terrain","river","ordinary-feature","natural-wonder","relief","resource","improvement","city-base",
        "selection","units","city-labels","borders","fog","routes","grid","yields","overlays","path","minimap","world-anchors"};
    for (int i=0;i<sizeof(layers)/sizeof(*layers);++i) report["layers"][layers[i]]=0;
    const char *gaps[]={"terrain: intrinsic lattice known, primitive topology/UV/coverage UNKNOWN C6-HEX-10",
        "river: core edges captured, atlas/flow geometry UNKNOWN","feature/natural-wonder/relief: eligibility and placement UNKNOWN",
        "improvement: revealed facts and art available, primitive placement UNKNOWN","city-base/units/labels: placement/stack/override UNKNOWN",
        "borders/fog/routes: materials and geometry UNKNOWN; no reveal-all, guessed tint or native fog conversion",
        "selection/path/range/grid/yields/overlays: core/consumer/pipeline gates remain",
        "minimap/world anchors: CL4 and A6 bridges absent","restored native camera, GPU order/MSAA/color space: NOT VERIFIED"};
    for (int i=0;i<sizeof(gaps)/sizeof(*gaps);++i) report["gaps"].add(gaps[i]);
    Database db(ui.vfs.profile["core"]["database"]["path"].str());
    J resourceRows=db.query("SELECT ID,Type,ArtDefineTag FROM Resources ORDER BY ID");
    report["core_art_counts"]=db.query("SELECT TileType,COUNT(*) AS count FROM ArtDefine_StrategicView GROUP BY TileType");
    report["database"]=ui.vfs.profile["core"]["database"];
    report["resource_cache"]="own dense cache by Type among core rows with one art join; native cache order UNKNOWN";
    std::map<int,J> resources;
    std::map<std::string,int> indices;
    for (size_t i=0;i<resourceRows.a.size();++i) {
        const J &row=resourceRows[i];
        if (snapshot["type_ids"][row["Type"].str()].type!=J::Number || snapshot["type_ids"][row["Type"].str()].num()!=row["ID"].num()) continue;
        J candidates=svArtLookup(db,"Resource",row["ID"]);
        if (candidates.a.size()!=1 || candidates[0]["Asset"].type!=J::String) continue;
        resources[(int)row["ID"].num()]=candidates[0];
        int cacheIndex=(int)indices.size();indices[row["Type"].str()]=cacheIndex;
    }
    report["core_resource_art_joins"]=(int)resources.size();
    report["resource_failures"]=J::array();
    int eligible=0,outside=0,noPrimitive=0;
    const J &sv=((LuaHost *)ui.hooks)->providerState["sv"];
    report["view_options"]=sv;
    for (size_t i=0;i<snapshot["plots"].a.size();++i) {
        const J &p=snapshot["plots"][i];
        if (!p["visible"].boolean() || !p["revealed"].boolean() || !p.has("resource") || p["resource"].num()<0 || !sv["icons"]["resources"].boolean()) continue;
        ++eligible;
        int resource=(int)p["resource"].num();
        if (!resources.count(resource)) {
            J fail=J::object();fail["plot"]=p["index"];fail["resource"]=resource;
            for (size_t r=0;r<resourceRows.a.size();++r) if (resourceRows[r]["ID"].num()==resource) fail["core_database_row"]=resourceRows[r];
            fail["reason"]="core resource ID/type/art join missing or ambiguous";report["resource_failures"].add(fail);continue;
        }
        const J &entry=resources[resource];
        try {
            art->qualifyResource(entry);
            art->texture(entry["Asset"].str(),hd);
            Vec center=svCenter((int)p["x"].num(),(int)p["y"].num(),(int)snapshot["height"].num());
            J rect=svResourceRect(Vec(center.x-128,center.y-128),indices[entry["Type"].str()],(int)resources.size(),sv["icons"]["split"].boolean());
            if (rect.type==J::Null) { ++noPrimitive;continue; }
            size_t before=draws.a.size();
            double period=222*snapshot["width"].num();
            Vec left=svArt(Vec(0,0),viewport,pan,zoom),right=svArt(viewport,viewport,pan,zoom);
            int first=snapshot["wrap_x"].boolean() ? (int)floor((left.x-rect[0].num()-rect[2].num())/period) : 0;
            int last=snapshot["wrap_x"].boolean() ? (int)ceil((right.x-rect[0].num())/period) : 0;
            require(last-first<1000,"diagnostic wrap strip limit");
            for (int strip=first;strip<=last;++strip) {
                Vec pos=svScreen(Vec(rect[0].num()+period*strip,rect[1].num()),viewport,pan,zoom);
                Rect screen(pos.x,pos.y,rect[2].num()*zoom,rect[3].num()*zoom);
                if (screen.x+screen.w<0 || screen.y+screen.h<0 || screen.x>viewport.x || screen.y>viewport.y) continue;
                J row=J::object();row["layer"]="resource";row["plot_index"]=p["index"];row["grid"]=numbers(p["x"].num(),p["y"].num());
                row["core_resource_id"]=resource;row["type"]=entry["Type"];row["asset"]=entry["Asset"];row["art_rect"]=rect;
                row["strip"]=strip;row["physical_rect"]=screen.json();row["knowledge"]="active-team revealed, visible, tech-qualified native resource";draws.add(row);
            }
            if (draws.a.size()==before) ++outside;
        } catch (const std::exception &e) { J fail=J::object();fail["plot"]=p["index"];fail["reason"]=e.what();report["resource_failures"].add(fail); }
    }
    report["layers"]["resource"]=(int)draws.a.size();report["draws"]=draws;report["art_reads"]=art->reads;
    report["data_requalification"]=art->qualifications;
    std::set<int> drawnPlots;
    for (size_t i=0;i<draws.a.size();++i) drawnPlots.insert((int)draws[i]["plot_index"].num());
    report["resource_coverage"]["eligible_visible_plots"]=eligible;
    report["resource_coverage"]["drawn_plots"]=(int)drawnPlots.size();
    report["resource_coverage"]["outside_viewport"]=outside;
    report["resource_coverage"]["no_primitive"]=noPrimitive;
    report["resource_coverage"]["refused"]=(int)report["resource_failures"].a.size();
    require(eligible==drawnPlots.size()+outside+noPrimitive+report["resource_failures"].a.size(),"resource coverage accounting");
    report["composition"]="C6 resources first; unchanged C4b screen-hud ownership after; native pipeline UNKNOWN";
    writeText("client/out/sv-draw-ownership.json",report.dump()+"\n");
}
void SvScene::draw(Renderer &renderer) {
    if (!art) return;
    Rect clip(0,0,renderer.width/renderer.scale,renderer.height/renderer.scale);
    for (size_t i=0;i<draws.a.size();++i) {
        const J &row=draws[i];const J &r=row["physical_rect"];
        Texture &texture=art->texture(row["asset"].str(),hd);
        renderer.sprite(texture,Rect(r[0].num()/renderer.scale,r[1].num()/renderer.scale,r[2].num()/renderer.scale,r[3].num()/renderer.scale),
            Rect(0,0,texture.w,texture.h),Color(),clip);
    }
}
}
