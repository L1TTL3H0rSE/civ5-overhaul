#include "sv_layers.h"
namespace c3 {
Vec svPair(const J &v) { require(v.a.size()==2,"SV coordinate pair");return Vec(v[0].num(),v[1].num()); }
J svBlend(const J &s,const J &d) {
    require(s.a.size()==4 && d.a.size()==4,"SV blend RGBA");J out=J::array();double a=s[3].num();
    for(int k=0;k<4;++k) out.add(std::max(0.,std::min(1.,k==3 ? a+d[k].num() : s[k].num()*a+d[k].num()*(1-a))));
    return out;
}
double svFogAlpha(bool unexplored,bool hidden,bool showFog) { return unexplored ? 1 : hidden && showFog ? (double).6f : 0; }
int svAppendLayer(J &draws,const J &source,SvPrimitive p,const J &snapshot,const J &camera) {
    Vec viewport=svPair(camera["renderer_viewport"]),pan=svPair(camera["pan"]);double zoom=camera["zoom"].num();
    double period=222*snapshot["width"].num();Vec left=svArt(Vec(),viewport,pan,zoom),right=svArt(viewport,viewport,pan,zoom);
    int first=snapshot["wrap_x"].boolean() ? (int)floor((left.x-p.origin.x-p.size.x)/period) : 0;
    int last=snapshot["wrap_x"].boolean() ? (int)ceil((right.x-p.origin.x)/period) : 0;
    require(last-first<1000,"SV repeated image bound");int count=0;
    for(int strip=first;strip<=last;++strip) {
        SvPrimitive copy=p;copy.origin.x+=period*strip;Vec pos=svScreen(copy.origin,viewport,pan,zoom);
        Rect rect(pos.x,pos.y,p.size.x*zoom,p.size.y*zoom);
        if(source["mesh"]["vertices"].a.size()) {
            double xmin=1e30,ymin=1e30,xmax=-1e30,ymax=-1e30;
            for(size_t i=0;i<source["mesh"]["vertices"].a.size();++i) { Vec v=svPair(source["mesh"]["vertices"][i]);xmin=std::min(xmin,v.x);xmax=std::max(xmax,v.x);ymin=std::min(ymin,v.y);ymax=std::max(ymax,v.y); }
            rect=Rect(pos.x+xmin*p.size.x*zoom,pos.y+ymin*p.size.y*zoom,(xmax-xmin)*p.size.x*zoom,(ymax-ymin)*p.size.y*zoom);
        }
        if(rect.x+rect.w<=0 || rect.y+rect.h<=0 || rect.x>=viewport.x || rect.y>=viewport.y) continue;
        J row=source;row["strip"]=strip;row["primitive"]=copy.json();row["physical_rect"]=rect.json();draws.add(row);++count;
    }
    return count;
}
void svAddFog(J &draws,J &report,const J &snapshot,const J &camera,bool showFog) {
    J &c=report["layer_coverage"]["fog"];c=J::object();
    c["eligible"]=c["drawn"]=c["offscreen"]=c["unexplored_draws"]=c["hidden_draws"]=c["unknown_background_draws"]=0;
    c["hidden_terrain_restored"]=0;c["unknown_knowledge"]=0;c["unsupported_topology"]=0;
    c["background"]="declared unavailable-background diagnostic RGB (.10,.10,.12); no remembered terrain";
    for(size_t i=0;i<snapshot["plots"].a.size();++i) {
        const J &plot=snapshot["plots"][i];
        if(plot["revealed"].type!=J::Bool || plot["visible"].type!=J::Bool) { c["unknown_knowledge"]=c["unknown_knowledge"].num()+1;continue; }
        bool unexplored=!plot["revealed"].boolean(),hidden=!unexplored && !plot["visible"].boolean();
        if(!unexplored && !hidden) continue;
        SvPrimitive p=svTerrain(svCenter((int)plot["x"].num(),(int)plot["y"].num(),(int)snapshot["height"].num()),(int)snapshot["width"].num(),0,false,0);
        J row=J::object();row["plot_index"]=plot["index"];row["material"]="solid";
        row["knowledge"]=unexplored ? "active-team revelation only" : "active-team revealed-hidden; terrain unavailable";
        if(hidden) {
            row["layer"]="unknown-background";row["color"]=numbers(.10,.10,.12,1);
            c["unknown_background_draws"]=c["unknown_background_draws"].num()+svAppendLayer(draws,row,p,snapshot,camera);
        }
        double alpha=svFogAlpha(unexplored,hidden,showFog);if(alpha==0) continue;
        c["eligible"]=c["eligible"].num()+1;row["layer"]="fog";row["color"]=numbers(0,0,0,alpha);
        row["branch"]=unexplored ? "unexplored" : "hidden";int n=svAppendLayer(draws,row,p,snapshot,camera);
        c[n ? "drawn" : "offscreen"]=c[n ? "drawn" : "offscreen"].num()+1;
        const char *key=unexplored ? "unexplored_draws" : "hidden_draws";c[key]=c[key].num()+n;
    }
    report["layers"]["fog"]=c["unexplored_draws"].num()+c["hidden_draws"].num();
    report["layers"]["unknown-background"]=c["unknown_background_draws"];
    require(c["eligible"].num()==c["drawn"].num()+c["offscreen"].num(),"fog accounting");
}
J svFogVector(const J &in) {
    J out=J::object();std::string group=in["group"].str();
    if(group=="draw-state") {
        int state=(int)in["native_cache_state"].num();require(state>=0 && state<=2,"cache state");
        double a=svFogAlpha(state==0,state==1,in["show_fog"].boolean());
        out["occlusion"]=a==1 ? "opaque-black" : a>0 ? "black-alpha-0.6" : "none";out["units_retained"]=state==2;
    } else if(group=="coverage") {
        Vec grid=svPair(in["plot"]),map=svPair(in["map_size"]);
        SvPrimitive p=svTerrain(svCenter((int)grid.x,(int)grid.y,(int)map.y),(int)map.x,0,false,0);
        out["artwork_vertices"]=p.json()["art_vertices"];out["bounds"]=numbers(p.origin.x,p.origin.y,p.size.x,p.size.y);
    } else if(group=="blend") out["result"]=svBlend(numbers(0,0,0,svFogAlpha(in["unexplored"].boolean(),true,true)),in["destination"]);
    else if(group=="cold-load") {
        std::string field=in["field"].str();bool memory=field=="owner" || field=="improvement" || field=="route";
        out["value_qualified"]=in["state"].str()=="visible" || (in["state"].str()=="revealed-hidden" && memory && in["source"].str()=="remembered-getter");
        out["fog_toggle_grants_knowledge"]=false;
    } else out["not_run"]="Core serialization/revelation and enum producer tests require a core fixture; no simulated provider";
    return out;
}
J svGridVector(const J &in) {
    J out=J::object();if(in["group"].str()!="composition") { out["not_run"]="Native Clear packet/attachment provider requires A6";return out; }
    J dest=in["initial_destination"];
    if(in["terrain_covers_sample"].boolean()) { J sample=in["terrain_sample"];sample[3]=1;dest=svBlend(sample,dest); }
    std::string fog=in["fog_cover"].str();double alpha=svFogAlpha(fog=="unexplored",fog=="hidden",true);
    out["result"]=alpha>0 ? svBlend(numbers(0,0,0,alpha),dest) : dest;out["picking_lattice_changed"]=false;return out;
}
}
