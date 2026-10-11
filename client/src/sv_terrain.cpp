#include "sv_terrain.h"
#include "sv_art.h"
namespace c3 {
const Vec svHexVertices[6] = {Vec(1,.75),Vec(0,.75),Vec(1,.25),Vec(0,.25),Vec(.5,1),Vec(.5,0)};
const Vec svQuadVertices[4] = {Vec(1,1),Vec(0,1),Vec(1,0),Vec(0,0)};
const unsigned svTriangleIndices[12] = {2,1,0,3,1,2,0,1,4,2,3,5};
Vec SvPrimitive::vertex(int i) const {
    require(i>=0 && i<count(),"SV vertex index");
    Vec q=(hex ? svHexVertices : svQuadVertices)[i];
    return Vec(origin.x+q.x*size.x,origin.y+q.y*size.y);
}
Vec SvPrimitive::uv(int i) const {
    require(i>=0 && i<count(),"SV UV index");
    Vec q=(hex ? svHexVertices : svQuadVertices)[i];
    return Vec(uvOrigin.x+q.x*uvScale.x,uvOrigin.y+q.y*uvScale.y);
}
J SvPrimitive::json() const {
    J out=J::object();out["origin"]=origin.json();out["size"]=size.json();
    out["uv_origin"]=uvOrigin.json();out["uv_scale"]=uvScale.json();out["hex"]=hex;
    out["art_vertices"]=J::array();out["vertex_uv"]=J::array();out["indices"]=J::array();
    for (int i=0;i<count();++i) { out["art_vertices"].add(vertex(i).json());out["vertex_uv"].add(uv(i).json()); }
    for (int i=0;i<triangles();++i) {
        J triangle=J::array();for (int j=0;j<3;++j) triangle.add(svTriangleIndices[3*i+j]);out["indices"].add(triangle);
    }
    return out;
}
SvPrimitive svTerrain(Vec center,int width,int copy,bool grid,double phase) {
    require(width>0,"SV map width");
    SvPrimitive p;p.hex=true;
    p.size=grid ? Vec(213.1199951171875,245.75999450683594) : Vec(222,256);
    p.origin=Vec(center.x+222.*width*copy-p.size.x/2,center.y-p.size.y/2);
    p.uvOrigin=Vec(p.origin.x/256+phase,p.origin.y/256);p.uvScale=Vec(p.size.x/256,p.size.y/256);
    return p;
}
bool svTerrainEligible(int index,int count,bool knowledge) {
    return knowledge && index>=0 && index<std::min(count,32);
}
SvPrimitive svSprite(Vec center,int width,int copy) {
    require(width>0,"SV sprite map width");SvPrimitive p;
    p.origin=Vec(center.x+222.*width*copy-128,center.y-128);p.size=Vec(256,256);p.uvScale=Vec(1,1);return p;
}
SvPrimitive svRiver(Vec origin,int column,int row) {
    require(column>=0 && column<4 && row>=0 && row<5,"supplied river atlas cell out of range");
    SvPrimitive p;p.origin=origin;p.size=Vec(111,192);
    p.uvScale=Vec(.25*.8671875,(double)(.2f*.9375f));p.uvOrigin=Vec(column*p.uvScale.x,row*p.uvScale.y);return p;
}
bool svReliefEligible(const std::string &relief,bool enabled,bool validEnabledWonder) {
    return enabled && !relief.empty() && !validEnabledWonder;
}
Vec svWrapPan(Vec pan,int width) {
    require(width>0,"SV wrap map width");double period=222.*width;
    if (pan.x<0) pan.x-=floor(pan.x/period)*period;
    else if (pan.x>period) { pan.x=fmod(pan.x,period);if (pan.x==0) pan.x=period; }
    return pan;
}
static Vec pair(const J &j) { require(j.a.size()==2,"SV coordinate pair");return Vec(j[0].num(),j[1].num()); }
J svTerrainVector(const J &in) {
    J out=J::object();std::string group=in["group"].str();
    if (group=="mesh" || group=="grid" || group=="uv") {
        Vec grid=pair(in["grid"]),map=pair(in["map_size"]);
        Vec center=svCenter((int)grid.x,(int)grid.y,(int)map.y);
        SvPrimitive p=svTerrain(center,(int)map.x,(int)in["copy"].num(),in["grid_enabled"].boolean(),in["phase_u"].num());
        out=p.json();out["center"]=numbers(center.x+222*map.x*in["copy"].num(),center.y);
        out["area"]=p.size.x*p.size.y*.75;
    } else if (group=="eligibility") {
        bool draw=svTerrainEligible((int)in["qualified_cache_index"].num(),(int)in["loaded_count"].num(),in["player_knowledge_qualified"].boolean());
        out["draw"]=draw;out["triangles"]=draw ? 4 : 0;
    } else if(group=="sprite") {
        require(in["eligible"].boolean(),"sprite needs qualified eligibility");Vec grid=pair(in["grid"]),map=pair(in["map_size"]);
        SvPrimitive p=svSprite(svCenter((int)grid.x,(int)grid.y,(int)map.y),(int)map.x,(int)in["copy"].num());
        out=p.json();out["uv"]=out["vertex_uv"];
    } else if(group=="relief") {
        std::string kind=in["relief"].str();std::string relief=kind=="hill" ? "hills" : kind=="mountain" ? "mountains" : "";
        int index=(int)in["wonder_cache_index"].num(),count=(int)in["selected_wonder_list_count"].num();
        bool valid=in["wonder_enabled"].boolean() && index>=0 && index!=255 && index<count;
        bool draw=svReliefEligible(relief,in["relief_enabled"].boolean(),valid);
        out["draw"]=draw;out["triangles"]=draw ? 2 : 0;out["texture"]=J();
        if(draw) {
            std::string terrain=in["terrain_type"].str();
            out["texture"]=lower(svReliefArt(relief,terrain=="snow" ? "TERRAIN_SNOW" : terrain=="tundra" ? "TERRAIN_TUNDRA" : "TERRAIN_GRASS"));
        }
    } else if(group=="river-uv") {
        require(in["atlas_selection_supplied"].boolean(),"river edge-to-cell mapping UNKNOWN; supplied cell required");
        int col=(int)in["atlas_cell"][0].num(),row=(int)in["atlas_cell"][1].num();SvPrimitive p=svRiver(Vec(),col,row);
        out=p.json();out["uv"]=J::array();
        for(size_t i=0;i<in["quad_uv"].a.size();++i) {
            Vec q=pair(in["quad_uv"][i]);out["uv"].add(numbers(p.uvOrigin.x+q.x*p.uvScale.x,p.uvOrigin.y+q.y*p.uvScale.y));
        }
        out["nominal_atlas_rect"]=numbers(col*111,row*192,111,192);
    } else out["not_run"]="No contracted terrain operation";
    return out;
}
J svCameraVector(const J &in) {
    J out=J::object();std::string group=in["group"].str();
    if (group=="declared") {
        Vec grid=pair(in["grid"]);Vec center=svCenter((int)grid.x,(int)grid.y,(int)in["map_size"][1].num());
        out["art_center"]=center.json();out["screen_center"]=svScreen(center,pair(in["viewport"]),pair(in["pan"]),in["zoom"].num()).json();
        out["native_restored"]=false;
    } else if (group=="projection") {
        Vec v=pair(in["renderer_viewport"]),pan=pair(in["pan"]);double zoom=in["zoom"].num();
        Vec screen=svScreen(pair(in["art"]),v,pan,zoom);out["screen"]=screen.json();out["inverse_art"]=svArt(screen,v,pan,zoom).json();
    } else if (group=="wrap") {
        int width=(int)in["map_width"].num();out["period"]=222.*width;
        out["normalized_pan"]=svWrapPan(pair(in["pan"]),width).json();out["zoom"]=in["zoom"];
    } else if (group=="calibration") {
        Vec a=pair(in["art0"]),b=pair(in["art1"]),u=pair(in["world0"]),v=pair(in["world1"]),q=pair(in["query_art"]);
        require(a.x!=b.x && a.y!=b.y,"nondegenerate calibration pairs");
        Vec scale((u.x-v.x)/(a.x-b.x),(u.y-v.y)/(a.y-b.y));
        require(scale.x!=0 && scale.y!=0,"invertible world calibration");
        Vec offset(u.x-scale.x*a.x,u.y-scale.y*a.y);out["scale"]=scale.json();out["offset"]=offset.json();
        out["query_world"]=numbers(scale.x*q.x+offset.x,scale.y*q.y+offset.y);out["native_p2_values"]=false;
    } else if (group=="cp-grid") {
        Vec a=pair(in["samples"][0]),b=pair(in["samples"][1]),c=pair(in["samples"][2]),w=pair(in["world"]);
        require(b.x!=a.x && c.y!=a.y,"nondegenerate CP samples");
        double row=floor((w.y-a.y)/(c.y-a.y)+.5),parity=row-2*floor(row/2);
        out["raw_grid"]=numbers(floor((w.x-a.x-parity*(c.x-a.x))/(b.x-a.x)+.5),row);
        out["wrapped"]=out["clamped"]=out["native_pick"]=false;
    } else out["not_run"]="No contracted camera operation";
    return out;
}
}
