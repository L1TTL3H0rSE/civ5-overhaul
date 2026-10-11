#include "sv_layers.h"
#include "sv_art.h"
#include "sv_knowledge.h"
namespace c3 {
static void increment(J &c,const char *key,double amount=1) { c[key]=c[key].num()+amount; }
static J coverage() { return parseJson("{\"eligible\":0,\"drawn\":0,\"draws\":0,\"offscreen\":0,\"unknown_knowledge\":0,\"unknown_provider\":0,\"unsupported_topology\":0}"); }
J svOwnerPalettes(Database &db,const J &snapshot) {
    J out=J::object();
    for(size_t i=0;i<snapshot["owner_colors"].a.size();++i) {
        const J &owner=snapshot["owner_colors"][i];int id=(int)owner["player"].num(-1);J result=J::object();result["runtime"]=owner;
        try {
            require(owner["player_color"].type==J::Number && owner["minor"].type==J::Bool,"runtime PlayerColor unavailable");J args=J::array();args.add(owner["player_color"]);
            J rows=db.query("SELECT p.ID,p.Type,p.PrimaryColor,p.SecondaryColor,a.Red AS ar,a.Green AS ag,a.Blue AS ab,b.Red AS br,b.Green AS bg,b.Blue AS bb FROM PlayerColors p JOIN Colors a ON a.Type=p.PrimaryColor JOIN Colors b ON b.Type=p.SecondaryColor WHERE p.ID=?",args);
            require(rows.a.size()==1,"same-profile PlayerColor/Colors join unavailable");result["database_row"]=rows[0];
            const char *components[]={"ar","ag","ab","br","bg","bb"};for(int k=0;k<6;++k) require(rows[0][components[k]].type==J::Number,"owner color component unavailable");
            J primary=numbers(rows[0]["ar"].num(),rows[0]["ag"].num());primary.add(rows[0]["ab"]);
            J secondary=numbers(rows[0]["br"].num(),rows[0]["bg"].num());secondary.add(rows[0]["bb"]);
            result["palette"]=svPalette(id,primary,secondary,owner["minor"].boolean());
            for(int k=0;k<2;++k) { J color=J::array();const J &bytes=result["palette"][k ? "B_RGBA8" : "A_RGBA8"];for(int n=0;n<4;++n) color.add(bytes[n].num()/255);result[k ? "B" : "A"]=color; }
            result["qualified"]=true;
        } catch(const std::exception &e) { result["qualified"]=false;result["reason"]=e.what(); }
        out[J(id).dump()]=result;
    }
    return out;
}
void svAddBorders(J &draws,J &report,const J &snapshot,const J &camera,const J &palettes) {
    J &c=report["layer_coverage"]["borders"];c=coverage();c["strips"]=c["corners"]=0;
    int w=(int)snapshot["width"].num(),h=(int)snapshot["height"].num();J rect=numbers(0,w,0,h);c["cache_rectangle"]=rect;
    c["owner_source"]="GetRevealedOwner(active_team,false); unavailable is never unowned";
    for(size_t i=0;i<snapshot["plots"].a.size();++i) {
        const J &p=snapshot["plots"][i];if(!p["revealed"].boolean() || p["owner"].type!=J::Number) { increment(c,"unknown_knowledge");continue; }
        int owner=(int)p["owner"].num();if(owner<0) continue;increment(c,"eligible");int x=(int)p["x"].num(),y=(int)p["y"].num();
        J neighbors=svBorderNeighbors(x,y,w,h,snapshot["wrap_x"].boolean(),rect),owners=J::array();bool known=true;
        for(size_t n=0;n<neighbors.a.size();++n) {
            if(neighbors[n].type==J::Null) { owners.add(J());continue; }
            int index=(int)neighbors[n][0].num()+w*(int)neighbors[n][1].num();const J &neighbor=snapshot["plots"][index];
            known&=neighbor["revealed"].boolean() && neighbor["owner"].type==J::Number;owners.add(neighbor["owner"]);
        }
        if(!known) { increment(c,"unknown_neighbor_owner");continue; }
        const J &palette=palettes[J(owner).dump()];if(!palette["qualified"].boolean()) { increment(c,"unknown_provider");continue; }
        int mask=svOwnerMask(owner,owners);if(!mask) { increment(c,"interior_no_border");continue; }
        J pieces=svBorderPieces(mask,x,w,false);SvPrimitive primitive=svTerrain(svCenter(x,y,h),w,0,false,0);primitive.hex=false;
        int total=0;
        for(int kind=0;kind<2;++kind) {
            const J &list=pieces[kind ? "corners" : "strips"];
            for(size_t n=0;n<list.a.size();++n) {
                J row=J::object();row["layer"]="borders";row["material"]="border";row["plot_index"]=p["index"];row["owner"]=owner;row["mask"]=mask;
                row["piece"]=std::string(kind ? "corner-" : "edge-")+list[n].dump();row["mesh"]=svBorderMesh(row["piece"].str());
                row["color"]=palette["A"];row["secondary"]=palette["B"];row["knowledge"]="all owners active-team remembered or bounded absent";
                int count=svAppendLayer(draws,row,primitive,snapshot,camera);total+=count;increment(c,kind ? "corners" : "strips",count);
            }
        }
        increment(c,total ? "drawn" : "offscreen");increment(c,"draws",total);
    }
    report["layers"]["borders"]=c["draws"];report["owner_palettes"]=palettes;
    require(c["eligible"].num()==c["drawn"].num()+c["offscreen"].num()+c["unknown_provider"].num()+c["unknown_neighbor_owner"].num()+c["interior_no_border"].num(),"border coverage");
}
void svAddRivers(J &draws,J &report,const J &snapshot,const J &camera,SvArt &art,bool hd) {
    J &c=report["layer_coverage"]["river"];c=coverage();int w=(int)snapshot["width"].num(),h=(int)snapshot["height"].num();
    J rect=numbers(0,w,0,h),rows=svRiverRows(rect);c["cache_rectangle"]=rect;c["candidate_junctions"]=rows["candidates"];c["visible_edges"]=snapshot["counts"]["river_edges"];
    c["cache_basis"]="declared full canonical snapshot rectangle; unavailable in-map dependencies retained as unknown";
    std::string asset="SV_Rivers.dds";bool textureReady=false;
    for(size_t i=0;i<rows["rows"].a.size();++i) {
        int j=(int)rows["rows"][i]["j"].num();const J &range=rows["rows"][i]["x_inclusive"];
        for(int x=(int)range[0].num();x<=range[1].num();++x) {
            J deps=svRiverNeighbors(x,j,w,h,snapshot["wrap_x"].boolean(),rect)["resolved_ABC"],facts=J::array(),water=J::array();bool known=true;
            for(int n=0;n<3;++n) {
                if(deps[n].type==J::Null) { facts.add(parseJson("{\"ne\":false,\"nw\":false,\"w\":false}"));water.add(false);continue; }
                int index=(int)deps[n][0].num()+w*(int)deps[n][1].num();const J &p=snapshot["plots"][index];
                known&=svKnowledgeGap(p,"river").empty() && p["plot_type"].type==J::Number;
                facts.add(p["river"]);water.add(p["plot_type"].num(-1)==3);
            }
            if(!known) { increment(c,"unknown_knowledge");continue; }
            J edges=J::array();if(j&1) { edges.add(facts[1]["w"]);edges.add(facts[1]["nw"]);edges.add(facts[2]["ne"]); }
            else { edges.add(facts[0]["ne"]);edges.add(facts[0]["nw"]);edges.add(facts[1]["w"]); }
            J cell=svRiverCell(j&1,edges,water);if(cell.type==J::Null) { increment(c,"empty_junctions");continue; }increment(c,"eligible");
            try {
                if(!textureReady) { art.mips(asset,hd);textureReady=true; }
                J row=J::object();row["layer"]="river";row["asset"]=asset;row["junction"]=numbers(x,j);row["dependencies"]=deps;row["edges_abc"]=edges;row["water_ABC"]=water;row["cell"]=cell;
                row["knowledge"]="all A/B/C edge and water facts visible/revealed, or bounded out-of-map";
                int n=svAppendLayer(draws,row,svJunction(x,j,w,h,0,cell),snapshot,camera);increment(c,n ? "drawn" : "offscreen");increment(c,"draws",n);
            } catch(const std::exception &e) { increment(c,"unknown_provider");c["asset_failure"]=e.what(); }
        }
    }
    report["layers"]["river"]=c["draws"];
    require(c["eligible"].num()==c["drawn"].num()+c["offscreen"].num()+c["unknown_provider"].num(),"river coverage");
}
void svAddEntities(J &draws,J &report,const J &snapshot,const J &camera,const J &palettes,Database &db,SvArt &art,bool hd,const J &options) {
    J &cities=report["layer_coverage"]["city-base"],&units=report["layer_coverage"]["units"];
    cities=coverage();units=coverage();int w=(int)snapshot["width"].num(),h=(int)snapshot["height"].num();
    J rows=db.query("SELECT ID,Type,UnitArtInfo,UnitArtInfoCulturalVariation,UnitArtInfoEraVariation FROM Units ORDER BY ID");std::map<int,J> types;
    for(size_t i=0;i<rows.a.size();++i) if(snapshot["type_ids"][rows[i]["Type"].str()].num(-1)==rows[i]["ID"].num()) types[(int)rows[i]["ID"].num()]=rows[i];
    report["unit_descriptor_policy"]="visible stationary awake, not air/embarked/garrisoned; one representative per combat/noncombat category; no culture/era substitution; explicit CL4 selection highlight opacity=1, no native pulse/history claim";
    report["unit_refusals"]=J::array();report["unit_art_joins"]=J::array();
    for(size_t i=0;i<snapshot["plots"].a.size();++i) {
        const J &plot=snapshot["plots"][i];if(!plot["revealed"].boolean() || !plot["visible"].boolean()) { increment(cities,"unknown_knowledge");increment(units,"unknown_knowledge");continue; }
        Vec center=svCenter((int)plot["x"].num(),(int)plot["y"].num(),h);
        if(plot["city"].type!=J::Null) {
            increment(cities,"eligible");
            try {
                const char *asset="SV_Ancient_Africa_Large_City.dds";art.mips(asset,hd);
                J row=J::object();row["layer"]="city-base";row["asset"]=asset;row["plot_index"]=plot["index"];row["city"]=plot["city"];
                row["knowledge"]="active-team currently visible city identity; fixed base independent of population/capital";
                int n=svAppendLayer(draws,row,svSprite(center,w,0),snapshot,camera);increment(cities,n ? "drawn" : "offscreen");increment(cities,"draws",n);
            } catch(const std::exception &e) { increment(cities,"unknown_provider");cities["asset_failure"]=e.what(); }
        }
        if(!options["icons"]["units"].boolean()) { increment(units,"disabled",(int)plot["units"].a.size());continue; }
        int counts[2]={0,0};J candidates[2],descriptors[2];
        for(size_t u=0;u<plot["units"].a.size();++u) {
            const J &unit=plot["units"][u];increment(units,"eligible");int slot=unit["combat"].boolean() ? 0 : 1;++counts[slot];candidates[slot]=unit;
        }
        J valid=J::array(),backdrops=J::array();
        for(int slot=0;slot<2;++slot) {
            const J &unit=candidates[slot];bool qualified=false;int backdrop=0;
            if(counts[slot]) try {
                require(counts[slot]==1,"same-category stack representative/order UNKNOWN");
                require(unit["combat"].type==J::Bool && unit["awake"].boolean() && !unit["busy"].boolean() && !unit["air"].boolean() && !unit["embarked"].boolean() && !unit["garrisoned"].boolean(),"unit art/state/animation provider outside stationary awake subset");
                int id=(int)unit["type"].num();require(types.count(id)!=0,"unit runtime ID/type unavailable");const J &type=types[id];
                require(type["UnitArtInfoCulturalVariation"].num()!=1 && type["UnitArtInfoEraVariation"].num()!=1,"culture/era effective strategic identity UNKNOWN");
                J args=J::array();args.add(type["UnitArtInfo"]);J artRows=db.query("SELECT StrategicViewType AS tag,Asset FROM ArtDefine_StrategicView WHERE TileType='Unit' AND StrategicViewType=?",args);
                require(artRows.a.size()==1 && artRows[0]["Asset"].type==J::String,"exact strategic unit tag unavailable/ambiguous");
                const J &palette=palettes[J((int)unit["owner"].num()).dump()];require(palette["qualified"].boolean(),"runtime unit owner palette unavailable");
                J entry=artRows[0];entry["Type"]=type["Type"];art.qualify(entry,"Unit");art.mips(entry["Asset"].str(),hd);
                backdrop=unit["combat"].boolean() ? 1 : unit["trade"].boolean() ? 4 : 0;J textures=svBackdrop(backdrop);art.mips(textures["asset"].str(),hd);
                if(unit["selected"].boolean()) art.mips(textures["highlight"].str(),hd);
                require(unit["max_hp"].num()>0 && unit["hp"].num()>0,"live unit health unavailable");
                descriptors[slot]=unit;descriptors[slot]["art"]=entry;descriptors[slot]["palette"]=palette;descriptors[slot]["textures"]=textures;qualified=true;
                J join=J::object();join["unit"]=unit;join["type"]=type;join["strategic_row"]=entry;report["unit_art_joins"].add(join);
            } catch(const std::exception &e) {
                increment(units,"unknown_provider",counts[slot]);J refusal=J::object();refusal["plot_index"]=plot["index"];refusal["slot"]=slot;refusal["count"]=counts[slot];refusal["unit"]=unit;refusal["reason"]=e.what();report["unit_refusals"].add(refusal);
            }
            valid.add(qualified);backdrops.add(backdrop);
        }
        J slots=svUnitSlots(options["icons"]["split"].boolean(),valid,backdrops);
        for(size_t s=0;s<slots.a.size();++s) {
            int slot=(int)slots[s]["slot"].num();const J &unit=descriptors[slot];Vec offset=svPair(slots[s]["origin_relative_to_plot_icon_origin"]),size=svPair(slots[s]["size"]);
            Vec b(center.x-128+offset.x,center.y-128+offset.y);J composition=svUnitComposition((int)backdrops[slot].num(),unit["combat"].boolean(),b,size,false,unit["selected"].boolean());
            int total=0;
            for(size_t part=0;part<composition["draw_order"].a.size();++part) {
                std::string kind=composition["draw_order"][part].str();J row=J::object();row["layer"]="units";row["plot_index"]=plot["index"];row["unit_id"]=unit["id"];row["owner"]=unit["owner"];row["slot"]=slot;row["part"]=kind;
                row["material"]=kind=="icon" ? "unit-icon" : kind=="highlight" ? "unit-highlight" : "unit-backdrop";
                row["asset"]=kind=="icon" ? unit["art"]["Asset"] : unit["textures"][kind=="highlight" ? "highlight" : "asset"];
                row["color"]=unit["palette"]["A"];row["secondary"]=unit["palette"]["B"];row["opacity"]=1;row["pulse"]=1;
                row["knowledge"]="qualified visible bounded stationary representative; explicit nonanimated draw state";
                SvPrimitive p;p.size=kind=="icon" ? svPair(composition["icon_size"]) : size;p.origin=kind=="icon" ? svPair(composition["icon_origin"]) : kind=="highlight" ? b : svPair(composition[kind=="extra-backdrop" ? "extra_origin" : "backdrop_origin"]);p.uvScale=Vec(1,1);
                int n=svAppendLayer(draws,row,p,snapshot,camera);total+=n;if(kind=="highlight") increment(report["layers"],"selection",n);
            }
            J healthInput=J::object();healthInput["health"]=unit["hp"].num()/unit["max_hp"].num();healthInput["raw_opacity"]=1;healthInput["B"]=b.json();healthInput["S"]=size.json();healthInput["v"]=0;
            J health=svHealth(healthInput,false);
            if(health["draw"].boolean()) {
                J row=J::object();row["layer"]="units";row["material"]="unit-health";row["part"]="health";row["plot_index"]=plot["index"];row["unit_id"]=unit["id"];row["owner"]=unit["owner"];row["health"]=healthInput["health"];
                const J &r=health["bar_rect"];SvPrimitive p;p.origin=Vec(r[0].num(),r[1].num());p.size=Vec(r[2].num(),r[3].num());p.uvScale=Vec(1,1);total+=svAppendLayer(draws,row,p,snapshot,camera);
            }
            increment(units,total ? "drawn" : "offscreen");increment(units,"draws",total);
        }
    }
    report["layers"]["city-base"]=cities["draws"];report["layers"]["units"]=units["draws"];
    report["layer_coverage"]["city-labels"]=coverage();report["layer_coverage"]["city-labels"]["eligible"]=cities["eligible"];
    report["layer_coverage"]["city-labels"]["unknown_provider"]=cities["eligible"];report["layer_coverage"]["city-labels"]["reason"]="CITIES-06: native font/metrics/localization/switch unavailable; supplied-metric layout and hit rectangles implemented, no substitute banner";
    require(cities["eligible"].num()==cities["drawn"].num()+cities["offscreen"].num()+cities["unknown_provider"].num(),"city coverage");
    require(units["eligible"].num()==units["drawn"].num()+units["offscreen"].num()+units["unknown_provider"].num(),"unit coverage");
}
}
