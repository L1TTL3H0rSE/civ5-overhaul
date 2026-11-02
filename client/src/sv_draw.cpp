#include "sv_draw.h"
#include "sv_knowledge.h"
#include "sv_layers.h"
#include <float.h>
namespace c3 {
static J sceneOptions(const J &sv) {
    J key=J::array();key.add(sv["icons"]["resources"]);key.add(sv["icons"]["split"]);
    key.add(sv["icons"]["units"]);key.add(sv["icons"]["improvements"]);
    key.add(sv["features"]);key.add(sv["fog_drawing"]);key.add(sv["overlay"]);return key;
}
void SvScene::resourcesPrepared(UI &ui,const J &sv) { preparedOwner=&ui;preparedOptions=sceneOptions(sv);resourceReady=true; }
bool SvScene::optionsCurrent(const J &sv) const { return resourceReady && preparedOptions.dump()==sceneOptions(sv).dump(); }
bool SvScene::resourceHit(Vec pixel) const {
    if(!resourceReady || !_finite(pixel.x) || !_finite(pixel.y) || pixel.x<0 || pixel.y<0 || pixel.x>=viewport.x || pixel.y>=viewport.y) return false;
    for(size_t i=0;i<resourceIcons.size();++i) {
        const Rect &r=resourceIcons[i].first;const Texture &t=*resourceIcons[i].second;
        if(r.w<=0 || r.h<=0 || pixel.x<r.x || pixel.y<r.y || pixel.x>=r.x+r.w || pixel.y>=r.y+r.h) continue;
        require(t.w && t.h && t.rgba.size()==size_t(t.w)*t.h*4,"own resource hit requires prepared RGBA texture");
        // Same clamped four taps as Renderer::sprite, without its numerical 1e-9 alpha floor.
        double x=std::max(0.,std::min(double(t.w-1),(pixel.x-r.x)/r.w*t.w-.5));
        double y=std::max(0.,std::min(double(t.h-1),(pixel.y-r.y)/r.h*t.h-.5));
        unsigned x0=(unsigned)floor(x),y0=(unsigned)floor(y),x1=std::min(x0+1,t.w-1),y1=std::min(y0+1,t.h-1);
        double fx=x-x0,fy=y-y0;
        double alpha=t.rgba[(size_t(y0)*t.w+x0)*4+3]*(1-fx)*(1-fy)+t.rgba[(size_t(y0)*t.w+x1)*4+3]*fx*(1-fy)+
            t.rgba[(size_t(y1)*t.w+x1)*4+3]*fx*fy+t.rgba[(size_t(y1)*t.w+x0)*4+3]*(1-fx)*fy;
        if(alpha>0) return true;
    }
    return false;
}
static int layerOrder(const J &row) {
    const char *order[]={"unknown-background","terrain","river","ordinary-feature","natural-wonder","relief","resource","city-base","borders","fog","units","city-labels"};
    for(int i=0;i<sizeof(order)/sizeof(*order);++i) if(row["layer"].str()==order[i]) return i;
    throw std::runtime_error("unqualified SV layer order");
}
static int appendPlot(J &draws,const std::string &layer,const J &plot,const J &entry,const J &snapshot,const J &camera,Vec viewport,Vec pan,double zoom) {
    Vec center=svCenter((int)plot["x"].num(),(int)plot["y"].num(),(int)snapshot["height"].num());
    int width=(int)snapshot["width"].num();double period=222.*width;
    Vec left=svArt(Vec(0,0),viewport,pan,zoom),right=svArt(viewport,viewport,pan,zoom);
    int first=snapshot["wrap_x"].boolean() ? (int)floor((left.x-center.x-128)/period) : 0;
    int last=snapshot["wrap_x"].boolean() ? (int)ceil((right.x-center.x+128)/period) : 0;
    require(last-first<1000,"diagnostic wrap strip limit");int count=0;
    for(int strip=first;strip<=last;++strip) {
        SvPrimitive p=layer=="terrain" ? svTerrain(center,width,strip,camera["grid"].boolean(),camera["phaseU"].num()) : svSprite(center,width,strip);
        Vec pos=svScreen(p.origin,viewport,pan,zoom);Rect screen(pos.x,pos.y,p.size.x*zoom,p.size.y*zoom);
        if(screen.x+screen.w<=0 || screen.y+screen.h<=0 || screen.x>=viewport.x || screen.y>=viewport.y) continue;
        J row=J::object();row["layer"]=layer;row["plot_index"]=plot["index"];row["grid"]=numbers(plot["x"].num(),plot["y"].num());
        row["core_terrain_id"]=plot["terrain"];row["type"]=entry["Type"];row["art_tag"]=entry["tag"];row["asset"]=entry["Asset"];
        if(layer!="terrain") { row["core_feature_id"]=plot["feature"];row["core_plot_type"]=plot["plot_type"]; }
        row["strip"]=strip;row["primitive"]=p.json();row["physical_rect"]=screen.json();
        row["knowledge"]="active-team currently visible and revealed; runtime Type/ArtDefineTag checked against CL3 database";
        draws.add(row);++count;
    }
    return count;
}
void SvScene::prepare(UI &ui,const J &snapshot,const J &camera) {
    invalidateResourceHit();preparedOwner=&ui;
    require(camera["provenance"].str()=="explicit diagnostic stimulus; restored native camera UNKNOWN",
        "C6 camera must carry its unqualified diagnostic provenance");
    require(camera["renderer_viewport"].a.size()==2 && ceil(camera["renderer_viewport"][0].num()/ui.scale)==ui.screen.x && ceil(camera["renderer_viewport"][1].num()/ui.scale)==ui.screen.y,"camera physical viewport mismatch");
    require(camera["pan"].a.size()==2 && camera["zoom"].type==J::Number && camera["zoom"].num()>0,"explicit positive camera zoom/pan required");
    require(camera["name"].str()=="C6c-declared-C6b-camera-v1" && camera["label"].str()=="declared test camera", "named declared test camera required");
    require(camera["phaseU"].type==J::Number && camera["grid"].type==J::Bool && camera["overlay"].str()=="normal","declared phase/grid/normal overlay required");
    viewport=Vec(camera["renderer_viewport"][0].num(),camera["renderer_viewport"][1].num());
    pan=Vec(camera["pan"][0].num(),camera["pan"][1].num());zoom=camera["zoom"].num();hd=camera["HD"].boolean(true);
    if(!art) art=new SvArt(ui.vfs);draws=J::array();report=J::object();report["camera"]=camera;report["status"]="C6f strategic layers at declared test camera; native conformance NOT VERIFIED";
    report["snapshot_counts"]=snapshot["counts"];report["layers"]=J::object();report["gaps"]=J::array();
    const char *layers[]={"terrain","river","ordinary-feature","natural-wonder","relief","resource","improvement","city-base",
        "selection","units","city-labels","borders","fog","routes","grid","yields","overlays","path","minimap","world-anchors"};
    for (int i=0;i<sizeof(layers)/sizeof(*layers);++i) report["layers"][layers[i]]=0;
    const char *gaps[]={"native restored camera/phase/target remain UNKNOWN; terrain uses C6c declared test camera",
        "river junctions require all edge/water dependencies; missing knowledge stops that junction","feature/wonder: unique same-profile tag chosen; native restored variants/list/fallback UNKNOWN",
        "improvement: revealed facts and art available, primitive placement UNKNOWN","native city label font/switch and full unit art/stack/history providers remain UNKNOWN",
        "remembered terrain unavailable; hidden diagnostic background counted; native fog event/cache conversion UNKNOWN; route meshes omitted",
        "path/range/yields/overlays: core/consumer/pipeline gates remain; grid inset and conditional composition only, native clear/coverage UNKNOWN",
        "minimap pending_renderer; world anchors uncalibrated","restored native camera, GPU order/MSAA/color space: NOT VERIFIED"};
    for (int i=0;i<sizeof(gaps)/sizeof(*gaps);++i) report["gaps"].add(gaps[i]);
    Database db(ui.vfs.profile["core"]["database"]["path"].str());
    J terrainRows=db.query("SELECT ID,Type,ArtDefineTag FROM Terrains ORDER BY ID");
    std::map<int,J> terrains;
    for(size_t i=0;i<terrainRows.a.size();++i) {
        const J &row=terrainRows[i];
        if(snapshot["type_ids"][row["Type"].str()].type!=J::Number || snapshot["type_ids"][row["Type"].str()].num()!=row["ID"].num()) continue;
        J candidates=svArtLookup(db,"Terrain",row["ID"]);
        if(candidates.a.size()==1 && candidates[0]["Asset"].type==J::String) terrains[(int)row["ID"].num()]=candidates[0];
    }
    report["core_terrain_art_joins"]=(int)terrains.size();report["terrain_failures"]=J::array();
    J &coverage=report["terrain_coverage"];
    coverage["eligible_visible_plots"]=coverage["drawn_plots"]=coverage["outside_viewport"]=coverage["missing_art"]=coverage["knowledge_unavailable"]=0;
    coverage["revealed_hidden_omitted"]=coverage["unexplored_omitted"]=coverage["visible_facts_unavailable"]=0;
    int terrainDraws=0,terrainPlots=0,outsideTerrain=0,visibleTerrain=0;
    for(size_t i=0;i<snapshot["plots"].a.size();++i) {
        const J &p=snapshot["plots"][i];
        std::string gap=svKnowledgeGap(p,"terrain");
        if(!gap.empty()) {
            const char *key=gap=="unexplored" ? "unexplored_omitted" : gap=="revealed-hidden" ? "revealed_hidden_omitted" : "visible_facts_unavailable";
            coverage[key]=coverage[key].num()+1;coverage["knowledge_unavailable"]=coverage["knowledge_unavailable"].num()+1;continue;
        }
        ++visibleTerrain;
        try {
            require(p["terrain"].type==J::Number,"visible terrain fact unavailable");
            int id=(int)p["terrain"].num();require(terrains.count(id)!=0,"core terrain ID/type/art join missing or ambiguous");
            const J &entry=terrains[id];art->qualify(entry,"Terrain");art->mips(entry["Asset"].str(),hd);
            int count=appendPlot(draws,"terrain",p,entry,snapshot,camera,viewport,pan,zoom);terrainDraws+=count;
            if(count) ++terrainPlots;else ++outsideTerrain;
        } catch(const std::exception &e) { J failure=J::object();failure["plot"]=p["index"];failure["terrain"]=p["terrain"];failure["reason"]=e.what();report["terrain_failures"].add(failure); }
    }
    coverage["eligible_visible_plots"]=visibleTerrain;coverage["drawn_plots"]=terrainPlots;coverage["outside_viewport"]=outsideTerrain;
    coverage["missing_art"]=(int)report["terrain_failures"].a.size();report["layers"]["terrain"]=terrainDraws;
    report["layers"]["grid"]=camera["grid"].boolean() ? terrainDraws : 0;
    require(visibleTerrain==terrainPlots+outsideTerrain+report["terrain_failures"].a.size(),"terrain coverage accounting");
    const J &sv=((LuaHost *)ui.hooks)->providerState["sv"];
    const J &providers = ((LuaHost *)ui.hooks)->providerState;
    report["native_render_requests"] = providers["render_requests"];
    report["native_highlight_styles"] = providers["hex_highlights"];
    if (providers["render_requests"].a.size() || providers["hex_highlights"].o.size())
        report["gaps"].add("CL-C4G-WORLD-C6: native requests retained; projection/fog application policy not qualified, no successful empty draw");
    report["view_options"]=sv;report["layer_coverage"]=J::object();report["layer_failures"]=J::array();
    J featureRows=db.query("SELECT ID,Type,NaturalWonder,PseudoNaturalWonder FROM Features ORDER BY ID");
    std::map<int,J> features;std::set<int> validWonders;
    for(size_t i=0;i<featureRows.a.size();++i) {
        const J &row=featureRows[i];
        if(snapshot["type_ids"][row["Type"].str()].type!=J::Number || snapshot["type_ids"][row["Type"].str()].num()!=row["ID"].num()) continue;
        J entry=row,candidates=svArtLookup(db,"Feature",row["ID"]);
        if(candidates.a.size()==1 && candidates[0]["Asset"].type==J::String) {
            entry["Asset"]=candidates[0]["Asset"];entry["tag"]=candidates[0]["tag"];
        }
        features[(int)row["ID"].num()]=entry;
    }
    report["feature_selection"]="unique same-profile Feature ArtDefineTag; NaturalWonder from that DB; no native restored cache/list/variant claim";
    const char *spriteLayers[]={"ordinary-feature","natural-wonder","relief"};
    for(int stage=0;stage<3;++stage) {
        std::string layer=spriteLayers[stage];J &c=report["layer_coverage"][layer];
        c["eligible_visible_plots"]=c["drawn_plots"]=c["draws"]=c["outside_viewport"]=c["missing_art"]=c["disabled"]=c["suppressed_by_wonder"]=c["unresolved_wonder"]=0;
        c["knowledge_unavailable"]=c["visible_facts_unavailable"]=0;
        for(size_t i=0;i<snapshot["plots"].a.size();++i) {
            const J &p=snapshot["plots"][i];std::string gap=svKnowledgeGap(p,layer);
            if(!gap.empty()) {
                c["knowledge_unavailable"]=c["knowledge_unavailable"].num()+1;
                if(gap=="visible-current-facts-unavailable") c["visible_facts_unavailable"]=c["visible_facts_unavailable"].num()+1;
                continue;
            }
            int feature=(int)p["feature"].num(-1);bool known=features.count(feature)!=0;
            bool wonder=known && features[feature]["NaturalWonder"].num()!=0;
            std::string relief=svRelief((int)p["plot_type"].num(-1));
            if(stage<2 && (feature<0 || (known && wonder!=(stage==1)) || (!known && stage==1))) continue;
            if(stage==2 && relief.empty()) continue;
            if(!sv["features"].boolean()) { c["disabled"]=c["disabled"].num()+1;continue; }
            if(stage==2 && !svReliefEligible(relief,true,validWonders.count((int)p["index"].num())!=0)) {
                c["suppressed_by_wonder"]=c["suppressed_by_wonder"].num()+1;continue;
            }
            if(stage==2 && (wonder || (feature>=0 && !known))) { c["unresolved_wonder"]=c["unresolved_wonder"].num()+1;continue; }
            c["eligible_visible_plots"]=c["eligible_visible_plots"].num()+1;
            try {
                J entry;
                if(stage<2) {
                    require(known,"core feature ID/type missing or ambiguous");entry=features[feature];
                    require(entry["PseudoNaturalWonder"].num()==0,"pseudo-wonder list classification UNKNOWN");
                    require(entry["Asset"].type==J::String,"core feature art join missing or ambiguous");art->qualify(entry,"Feature");
                } else {
                    int terrain=(int)p["terrain"].num(-1);require(terrains.count(terrain)!=0,"relief terrain type unavailable");
                    entry=J::object();entry["Type"]=relief;entry["tag"]="C6-ART-04";entry["Asset"]=svReliefArt(relief,terrains[terrain]["Type"].str());
                }
                art->mips(entry["Asset"].str(),hd);
                if(stage==1) validWonders.insert((int)p["index"].num());
                int count=appendPlot(draws,layer,p,entry,snapshot,camera,viewport,pan,zoom);
                c[count ? "drawn_plots" : "outside_viewport"]=c[count ? "drawn_plots" : "outside_viewport"].num()+1;
                c["draws"]=c["draws"].num()+count;
            } catch(const std::exception &e) {
                c["missing_art"]=c["missing_art"].num()+1;J fail=J::object();fail["layer"]=layer;fail["plot"]=p["index"];fail["reason"]=e.what();report["layer_failures"].add(fail);
            }
        }
        require(c["eligible_visible_plots"].num()==c["drawn_plots"].num()+c["outside_viewport"].num()+c["missing_art"].num(),"sprite coverage accounting");
        report["layers"][layer]=c["draws"];
    }
    report["layer_coverage"]["grid"]["enabled"]=camera["grid"];report["layer_coverage"]["grid"]["inset_plots"]=report["layers"]["grid"];
    report["layer_coverage"]["grid"]["separate_draws"]=0;report["layer_coverage"]["grid"]["reason"]="terrain inset only; rivers/borders/fog uninset; destination persists in gaps; actual native clear/coverage UNKNOWN";
    size_t beforeResources=draws.a.size();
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
    report["resource_coverage"]["knowledge_unavailable"]=0;
    int eligible=0,outside=0,noPrimitive=0;
    for (size_t i=0;i<snapshot["plots"].a.size();++i) {
        const J &p=snapshot["plots"][i];
        if(!svKnowledgeGap(p,"resource").empty()) { report["resource_coverage"]["knowledge_unavailable"]=report["resource_coverage"]["knowledge_unavailable"].num()+1;continue; }
        if(p["resource"].num()<0 || !sv["icons"]["resources"].boolean()) continue;
        ++eligible;
        int resource=(int)p["resource"].num();
        if (!resources.count(resource)) {
            J fail=J::object();fail["plot"]=p["index"];fail["resource"]=resource;
            for (size_t r=0;r<resourceRows.a.size();++r) if (resourceRows[r]["ID"].num()==resource) fail["core_database_row"]=resourceRows[r];
            fail["reason"]="core resource ID/type/art join missing or ambiguous";report["resource_failures"].add(fail);continue;
        }
        const J &entry=resources[resource];
        try {
            art->qualify(entry,"Resource");
            const Texture &resourceTexture=art->texture(entry["Asset"].str(),hd);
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
                row["strip"]=strip;row["physical_rect"]=screen.json();row["knowledge"]="active-team revealed, visible, tech-qualified native resource";draws.add(row);resourceIcon(screen,resourceTexture);
            }
            if (draws.a.size()==before) ++outside;
        } catch (const std::exception &e) { J fail=J::object();fail["plot"]=p["index"];fail["reason"]=e.what();report["resource_failures"].add(fail); }
    }
    report["layers"]["resource"]=(int)(draws.a.size()-beforeResources);report["art_reads"]=art->reads;
    report["data_requalification"]=art->qualifications;
    std::set<int> drawnPlots;
    for (size_t i=0;i<draws.a.size();++i) if(draws[i]["layer"].str()=="resource") drawnPlots.insert((int)draws[i]["plot_index"].num());
    report["resource_coverage"]["eligible_visible_plots"]=eligible;
    report["resource_coverage"]["drawn_plots"]=(int)drawnPlots.size();
    report["resource_coverage"]["outside_viewport"]=outside;
    report["resource_coverage"]["no_primitive"]=noPrimitive;
    report["resource_coverage"]["refused"]=(int)report["resource_failures"].a.size();
    require(eligible==drawnPlots.size()+outside+noPrimitive+report["resource_failures"].a.size(),"resource coverage accounting");
    J palettes=svOwnerPalettes(db,snapshot);
    svAddBorders(draws,report,snapshot,camera,palettes);
    svAddRivers(draws,report,snapshot,camera,*art,hd);
    svAddEntities(draws,report,snapshot,camera,palettes,db,*art,hd,sv);
    svAddFog(draws,report,snapshot,camera,sv["fog_drawing"].boolean());
    report["art_reads"]=art->reads;report["data_requalification"]=art->qualifications;
    report["layer_coverage"]["routes"]["eligible"]=snapshot["counts"]["routes"];report["layer_coverage"]["routes"]["drawn"]=0;
    report["layer_coverage"]["routes"]["unsupported_topology"]=snapshot["counts"]["routes"];report["layer_coverage"]["routes"]["reason"]="ROUTES-04: mesh generation UNKNOWN; remembered type is not geometry or pillage";
    std::stable_sort(draws.a.begin(),draws.a.end(),[](const J &a,const J &b) { return layerOrder(a)<layerOrder(b); });
    report["draws"]=draws;
    report["composition"]="declared unknown background; terrain, rivers, features, relief, resources, city bases, borders, full-hex fog, units, labels, screen HUD; complete native GPU order UNKNOWN";
    writeText("client/out/sv-draw-ownership.json",report.dump()+"\n");
    resourcesPrepared(ui,sv);
}
void SvScene::draw(Renderer &renderer) {
    if (!art) return;
    pipeline.draw(renderer,*art,draws,pan,zoom,hd);
}
}
