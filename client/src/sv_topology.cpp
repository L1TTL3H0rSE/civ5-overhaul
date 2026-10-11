#include "sv_layers.h"
namespace c3 {
J svNeighbor(int x,int y,int w,int h,bool wrap,const J &rect) {
    require(w>0 && h>0 && rect.a.size()==4,"SV neighborhood bounds");
    if(wrap && x==-1) x=w-1;else if(wrap && x==w) x=0;
    if(x<0 || x>=w || y<0 || y>=h || x<rect[0].num() || x>=rect[1].num() || y<rect[2].num() || y>=rect[3].num()) return J();
    return numbers(x,y);
}
J svBorderNeighbors(int x,int y,int w,int h,bool wrap,const J &rect) {
    int odd=y&1,even=1-odd;int xs[]={x+odd,x+1,x+odd,x-even,x-1,x-even},ys[]={y-1,y,y+1,y+1,y,y-1};J out=J::array();
    for(int i=0;i<6;++i) out.add(svNeighbor(xs[i],ys[i],w,h,wrap,rect));return out;
}
int svOwnerMask(int owner,const J &neighbors) {
    require(neighbors.a.size()==6,"six owner neighbors");if(owner<0) return 0;int mask=0;
    for(int i=0;i<6;++i) { require(neighbors[i].type==J::Null || neighbors[i].type==J::Number,"qualified owner or out-of-map");if(neighbors[i].type==J::Null || neighbors[i].num()!=owner) mask|=1<<i; }
    return mask;
}
J svBorderPieces(int mask,int x,int w,bool unexplored) {
    require(mask>=0 && mask<64 && x>=0 && x<w,"border mask/plot");J out=J::object();out["strips"]=out["corners"]=J::array();
    for(int i=0;i<6;++i) if(mask&(1<<i)) out["strips"].add(i);
    bool b1=mask&1,b2=mask&2,b4=mask&4,b16=mask&16,b32=mask&32;
    bool corner[]={!b1&&b32,!b1&&b2,!b2&&b1,!b2&&b4,!b32&&b16,!b32&&b1};
    for(int i=0;i<6;++i) if(corner[i] && !(unexplored && (i<4 ? x==w-1 : x==0))) out["corners"].add(i);
    out["triangles"]=2*(int)(out["strips"].a.size()+out["corners"].a.size());return out;
}
J svBorderMesh(const std::string &piece) {
    const Vec outer[]={Vec(.5,1),Vec(1,.75),Vec(1,.25),Vec(.5,0),Vec(0,.25),Vec(0,.75)};
    const Vec inner[]={Vec(.5,.9),Vec(.9,.7),Vec(.9,.3),Vec(.5,.1),Vec(.1,.3),Vec(.1,.7)};
    const Vec u[]={Vec(.6,.95),Vec(.9,.8),Vec(1,.65),Vec(1,.35),Vec(.1,.8),Vec(.4,.95)};
    const Vec v[]={Vec(.6,1.05),Vec(1,.85),Vec(1.1,.7),Vec(1.1,.3),Vec(0,.85),Vec(.4,1.05)};
    const int ring[]={0,1,1,2,5,0};bool edge=piece.substr(0,5)=="edge-";int index=-1;
    require(sscanf(piece.c_str(),edge ? "edge-%d" : "corner-%d",&index)==1 && index>=0 && index<6,"border piece");
    J out=J::object();out["vertices"]=J::array();
    if(edge) { out["vertices"].add(outer[index].json());out["vertices"].add(inner[index].json());out["vertices"].add(outer[(index+1)%6].json());out["vertices"].add(inner[(index+1)%6].json());out["indices"]=parseJson("[[0,1,2],[3,2,1]]");out["edge_coordinate"]=numbers(0,1,0,1); }
    else { out["vertices"].add(u[index].json());out["vertices"].add(outer[ring[index]].json());out["vertices"].add(inner[ring[index]].json());out["vertices"].add(v[index].json());out["indices"]=parseJson("[[0,1,2],[1,0,3]]");out["edge_coordinate"]=numbers(1,0,1,1); }
    return out;
}
J svPalette(int player,const J &primary,const J &secondary,bool minor) {
    require(player>=0 && player<128 && primary.a.size()>=3 && secondary.a.size()>=3,"owner palette input");J out=J::object();out["indices"]=numbers(player,player+128);
    for(int i=0;i<2;++i) {
        const J &rgb=(i==0)!=minor ? primary : secondary;J rgba=J::array();
        for(int k=0;k<3;++k) { double c=rgb[k].num(-1);require(c>=0 && c<=1,"finite palette component [0,1]");rgba.add((int)((float)c*255.f)); }
        rgba.add(255);out[i ? "B_RGBA8" : "A_RGBA8"]=rgba;
    }
    return out;
}
J svBorderShade(double edge,const J &a,const J &b) { const J &rgb=edge<=.3 ? a : b;return numbers(rgb[0].num(),rgb[1].num(),rgb[2].num(),edge<=.3 ? 1 : 1.42-1.4*edge); }
J svBorderVector(const J &in) {
    J out=J::object();std::string group=in["group"].str();
    if(group=="mask") {
        J owners=in["neighbor_owners_bits_1_to_32"];
        if(in.has("plot")) {
            Vec plot=svPair(in["plot"]),map=svPair(in["map_size"]);
            J neighbors=svBorderNeighbors((int)plot.x,(int)plot.y,(int)map.x,(int)map.y,in["wrap_x"].boolean(),in["cache_rectangle"]);
            out["neighbors_bits_1_to_32"]=neighbors;owners=J::array();
            for(size_t i=0;i<neighbors.a.size();++i) owners.add(neighbors[i].type==J::Null ? J() : in["all_in_map_neighbors_owner"]);
        } else require(in["all_neighbors_qualified"].boolean(),"owner neighbors unavailable");
        int mask=svOwnerMask((int)in["owner"].num(),owners);out["mask"]=mask;out["draw"]=mask!=0;
    } else if(group=="pieces") out=svBorderPieces((int)in["mask"].num(),(int)in["x"].num(),(int)in["map_width"].num(),in["unexplored"].boolean());
    else if(group=="geometry") {
        Vec plot=svPair(in["plot"]),map=svPair(in["map_size"]);SvPrimitive p=svTerrain(svCenter((int)plot.x,(int)plot.y,(int)map.y),(int)map.x,0,false,0);
        J mesh=svBorderMesh(in["piece"].str());out["artwork_vertices"]=out["screen_vertices"]=J::array();
        for(size_t i=0;i<mesh["vertices"].a.size();++i) {
            Vec q=svPair(mesh["vertices"][i]);Vec pos(p.origin.x+q.x*p.size.x,p.origin.y+q.y*p.size.y);
            out["artwork_vertices"].add(pos.json());out["screen_vertices"].add(svScreen(pos,svPair(in["viewport"]),svPair(in["pan"]),in["zoom"].num()).json());
        }
        out["triangles"]=mesh["indices"];out["edge_coordinate"]=mesh["edge_coordinate"];
    } else if(group=="palette") out=svPalette((int)in["player"].num(),in["primary"],in["secondary"],in["is_minor"].boolean());
    else if(group=="shade") out["source_rgba"]=svBorderShade(in["edge_coordinate"].num(),in["A"],in["B"]);
    else if(group=="knowledge") {
        bool qualified=!in["owner_sources"].a.empty();for(size_t i=0;i<in["owner_sources"].a.size();++i) { std::string s=in["owner_sources"][i].str();qualified&=s=="remembered" || s=="visible" || s=="out-of-map"; }out["mask_qualified"]=qualified;
    } else out["not_run"]="No contracted border operation";
    return out;
}
J svRiverNeighbors(int x,int j,int w,int h,bool wrap,const J &rect) {
    int r=(int)floor(j/2.);int xs[]={x-(r&1),x-1,x},ys[]={r,r-1,r-1};
    if(j&1) { xs[0]=x-((r-1)&1);ys[0]=r-1;ys[1]=ys[2]=r; }
    J out=J::object();out["raw_ABC"]=out["resolved_ABC"]=J::array();
    for(int i=0;i<3;++i) { out["raw_ABC"].add(numbers(xs[i],ys[i]));out["resolved_ABC"].add(svNeighbor(xs[i],ys[i],w,h,wrap,rect)); }return out;
}
J svRiverCell(int parity,const J &edges,const J &water) {
    require((parity==0 || parity==1) && edges.a.size()==3 && water.a.size()==3,"qualified junction facts");
    int bits=0;for(int i=0;i<3;++i) { require(edges[i].type==J::Bool && water[i].type==J::Bool,"junction boolean");bits=bits*2+edges[i].boolean(); }
    if(!bits) return J();
    const int cells[2][8][2]={{{0,0},{0,2},{0,4},{0,0},{2,2},{2,0},{1,1},{1,3}},{{0,0},{2,3},{3,4},{1,0},{3,2},{0,1},{2,1},{3,0}}};
    int col=cells[parity][bits][0],row=cells[parity][bits][1];
    if(!parity) { if(bits==1 && water[0].boolean()) { col=3;row=1; }if(bits==2 && water[1].boolean()) { col=2;row=4; }if(bits==4 && water[2].boolean()) { col=3;row=3; } }
    else { if(bits==1 && water[1].boolean()) { col=1;row=2; }if(bits==2 && water[2].boolean()) { col=1;row=4; }if(bits==4 && water[0].boolean()) { col=0;row=3; } }
    return numbers(col,row);
}
SvPrimitive svJunction(int x,int j,int w,int h,int copy,const J &cell) {
    int r=(int)floor(j/2.),mod=((j%4)+4)%4;Vec origin(222.*x+73.5-111*(mod==1 || mod==2)+222.*w*copy,192.*(h-r)+126);
    return svRiver(origin,(int)cell[0].num(),(int)cell[1].num());
}
J svRiverRows(const J &rect) {
    require(rect.a.size()==4,"river cache rectangle");J out=J::object();out["rows"]=J::array();out["candidates"]=0;
    int xmin=(int)rect[0].num(),xmax=(int)rect[1].num(),ymin=(int)rect[2].num(),ymax=(int)rect[3].num();
    if(xmin>=xmax || ymin>=ymax) return out;
    for(int j=2*ymin;j<=2*ymax+1;++j) { int first=xmin+(j==2*ymax+1),last=xmax-(j==2*ymin);J row=J::object();row["j"]=j;row["x_inclusive"]=numbers(first,last);out["rows"].add(row);out["candidates"]=out["candidates"].num()+last-first+1; }return out;
}
J svRiverVector(const J &in) {
    J out=J::object();std::string group=in["group"].str();
    if(group=="neighbors") { Vec j=svPair(in["junction"]),map=svPair(in["map_size"]);out=svRiverNeighbors((int)j.x,(int)j.y,(int)map.x,(int)map.y,in["wrap_x"].boolean(),in["cache_rectangle"]); }
    else if(group=="atlas") out["cell"]=svRiverCell((int)in["j_parity"].num(),in["abc"],in["water_ABC"]);
    else if(group=="enumeration") out=svRiverRows(in["cache_rectangle"]);
    else if(group=="placement") {
        Vec j=svPair(in["junction"]),map=svPair(in["map_size"]);SvPrimitive p=svJunction((int)j.x,(int)j.y,(int)map.x,(int)map.y,(int)in["copy"].num(),in["cell"]);
        out["origin"]=p.origin.json();out["size"]=p.size.json();out["screen_origin"]=svScreen(p.origin,svPair(in["viewport"]),svPair(in["pan"]),in["zoom"].num()).json();out["uv"]=p.json()["vertex_uv"];
    } else out["not_run"]="Junction provider exercised in real snapshot and refusal tests, not inferred from a prose dependency label";
    return out;
}
}
