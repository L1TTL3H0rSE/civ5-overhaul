#include "sv_layers.h"
#include "sv_art.h"
namespace c3 {
J svBackdrop(int selector) {
    require(selector>=0 && selector<5,"unit backdrop selector");
    const char *base[]={"SV_UnitCitizen.dds","SV_UnitMilitary.dds","SV_UnitFortify.dds","SV_UnitEmbark.dds","SV_UnitTrade.dds"};
    const char *highlight[]={"SV_Citizen_HL.dds","SV_Base_HL.dds","SV_Fortify_HL.dds","SV_Embark_HL.dds","SV_Trade_HL.dds"};
    J out=J::object();out["asset"]=base[selector];out["highlight"]=highlight[selector];return out;
}
J svUnitSlots(bool split,const J &valid,const J &backdrops) {
    require(valid.a.size()==2 && backdrops.a.size()==2,"two qualified unit slots");J out=J::array();bool both=valid[0].boolean() && valid[1].boolean();
    for(int i=0;i<2;++i) if(valid[i].boolean()) {
        double size,x,y;
        if(split) { size=102.4000015258789;x=76.80000305175781;y=i ? 153.60000610351562 : 0; }
        else if(both) { size=128;x=64;y=i*128; }
        else { size=230.39999389648438;x=12.800003051757812;y=x+((i || backdrops[0].num()==3) ? 10 : 0); }
        J row=J::object();row["slot"]=i;row["origin_relative_to_plot_icon_origin"]=numbers(x,y);row["size"]=numbers(size,size);out.add(row);
    }
    return out;
}
J svUnitComposition(int backdrop,bool combat,Vec b,Vec s,bool stack,bool highlight) {
    require(backdrop>=0 && backdrop<5 && s.x>0 && s.y>0,"unit composition");J out=J::object();out["draw_order"]=J::array();
    double dy=backdrop==0 ? .03*s.y : backdrop==3 ? .02*s.y : 0;
    if(stack) out["draw_order"].add("extra-backdrop");out["draw_order"].add("backdrop");out["draw_order"].add("icon");if(highlight) out["draw_order"].add("highlight");
    out["backdrop_origin"]=numbers(b.x,b.y+dy);out["extra_origin"]=stack ? numbers(b.x+.05*s.x,b.y+dy+.05*s.y) : J();
    out["icon_origin"]=numbers(b.x+.25*s.x,b.y+(.25-(combat ? 0 : .05))*s.y);out["icon_size"]=numbers(.5*s.x,.5*s.y);return out;
}
J svUnitShade(const J &in) {
    J out=J::object();double opacity=in["opacity"].num();if(in["dim"].boolean() && !in["dim_suppressed"].boolean()) opacity*=.7f;
    const J &a=in["A"],&b=in["B"],&s=in["sample"];require(a.a.size()>=3 && b.a.size()>=3 && s.a.size()==4,"unit shade inputs");
    out["effective_opacity"]=opacity;out["icon_rgba"]=out["backdrop_rgba"]=J::array();
    for(int k=0;k<3;++k) { out["icon_rgba"].add(a[k].num()*s[0].num());out["backdrop_rgba"].add(a[k].num()*s[0].num()+b[k].num()*s[1].num()); }
    out["icon_rgba"].add(s[3].num()*opacity*in["pulse"].num());out["backdrop_rgba"].add(s[3].num()*opacity);
    out["highlight_rgba"]=numbers(1,1,1,s[3].num()*in["highlight_opacity"].num());return out;
}
J svHealth(const J &in,bool city) {
    J out=J::object();double health=in["health"].num();bool draw=health<.999f && (city || (health>0 && in["raw_opacity"].num()>.001f));out["draw"]=draw;
    const char *rect=city ? "rect" : "bar_rect";out[rect]=J();out["sample_rgba"]=J();if(!draw) return out;
    if(city) { Vec c=svPair(in["label_center"]);out[rect]=numbers(c.x-37.5,c.y-in["text_height"].num()-8,75,8); }
    else { Vec b=svPair(in["B"]),s=svPair(in["S"]);out[rect]=numbers(b.x+.9*s.x,b.y+.125*s.y,10,.75*s.y); }
    bool black=city ? in["u"].num()>health : 1-in["v"].num()>health;
    out["sample_rgba"]=black ? numbers(0,0,0,1) : health>.66f ? numbers(0,1,0,1) : health>.33f ? numbers(1,1,0,1) : numbers(1,0,0,1);return out;
}
J svUnitVector(Vfs &vfs,const J &in) {
    J out=J::object();std::string group=in["group"].str();
    if(group=="placement") out["rectangles"]=svUnitSlots(in["split"].boolean(),in["valid_slots"],in["backdrops"]);
    else if(group=="composition") out=svUnitComposition((int)in["backdrop"].num(),in["combat"].boolean(),svPair(in["B"]),svPair(in["S"]),in["extra_stack"].boolean(),in["highlight"].boolean());
    else if(group=="shade") out=svUnitShade(in);
    else if(group=="health") out=svHealth(in,false);
    else if(group=="backdrop") out=svBackdrop((int)in["selector"].num());
    else if(group=="loaded-art") { int index=(int)in["cache_index"].num();out["draw"]=index>=0 && index<std::min(256,(int)in["loaded_count"].num()); }
    else if(group=="backdrop-select") out["selector"]=in["qualified_FORTIFY_state"].boolean() ? 2 : in["qualified_embark_state"].boolean() ? 3 : in["qualified_combat_category"].boolean() ? 1 : in["qualified_trade_category"].boolean() ? 4 : 0;
    else if(group=="art") {
        std::string alias=in["db_profile"].str(),path;
        if(alias=="user/cache/Civ5DebugDatabase.db") path=vfs.profile["database"]["file"].str();
        else if(alias=="repository/host/fixtures/modded.db") path=jsonFile("client/out/sv-profile.json")["core"]["database"]["path"].str();
        else throw std::runtime_error("unqualified unit DB profile");
        J profile=jsonFile("client/spec/c6e-source-profile.json");std::string expected;
        for(size_t i=0;i<profile["source_files"].a.size();++i) if(profile["source_files"][i]["path"].str()==alias) expected=profile["source_files"][i]["sha256"].str();
        if(expected.empty() || hash(readFile(path))!=expected) { out["not_run"]="C6e exact DB profile is not available in this private deployment";return out; }
        Database db(path);J args=J::array();args.add(in["explicit_strategic_tag"]);
        J rows=db.query("SELECT Asset FROM ArtDefine_StrategicView WHERE TileType='Unit' AND StrategicViewType=?",args);
        out["exact_match"]=rows.a.size()==1;out["asset"]=rows.a.size()==1 ? rows[0]["Asset"] : J();
    } else out["not_run"]="Native WorldAnchor visibility provider is owned by the existing EUI path";
    return out;
}
J svCityVector(const J &in) {
    J out=J::object();std::string group=in["group"].str();
    if(group=="base") {
        bool draw=in["qualified_city"].boolean();out["draw"]=draw;out["asset"]=draw ? J("SV_Ancient_Africa_Large_City.dds") : J();out["artwork_origin"]=out["screen_size"]=J();
        if(draw) { Vec g=svPair(in["plot"]),map=svPair(in["map_size"]);SvPrimitive p=svSprite(svCenter((int)g.x,(int)g.y,(int)map.y),(int)map.x,0);out["artwork_origin"]=p.origin.json();out["screen_size"]=numbers(256*in["zoom"].num(),256*in["zoom"].num()); }
    } else if(group=="label") {
        Vec grid=svPair(in["plot"]),map=svPair(in["map_size"]),metrics=svPair(in["text_metrics"]);
        require(metrics.x>=0 && metrics.y>0,"qualified city text metrics");Vec center=svScreen(svCenter((int)grid.x,(int)grid.y,(int)map.y),svPair(in["viewport"]),svPair(in["pan"]),in["zoom"].num());
        out["backdrop_rect"]=numbers(center.x-(metrics.x+6)/2,center.y-metrics.y,metrics.x+6,2*metrics.y);out["hit_rect"]=out["backdrop_rect"];
        out["text_origin"]=numbers(center.x-metrics.x/2,center.y-metrics.y/2);out["source_rgba"]=numbers(in["B"][0].num(),in["B"][1].num(),in["B"][2].num(),.8);
    } else if(group=="health") out=svHealth(in,true);
    else out["not_run"]="Native city text metrics/formatter and native versus EUI banner provider remain unqualified";
    return out;
}
J svRouteVector(const J &in) {
    J out=J::object();if(in["group"].str()=="color") {
        require(in["qualified_geometry"].boolean(),"route geometry missing");
        out["source_rgba"]=in["pillaged"].boolean() ? numbers(.4f,.1f,.1f,1) : in["route_type"].num()<0 ? numbers(.2f,.2f,.2f,.4f) : in["route_type"].num()==1 ? numbers(.3f,.2f,0,1) : numbers(.2f,.2f,.2f,1);
    } else out["not_run"]="Route mesh provider UNKNOWN; no native geometry generated or consumed";
    return out;
}
}
