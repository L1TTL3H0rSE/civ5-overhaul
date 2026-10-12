#include "sv_click.h"
#include <float.h>
#include <limits.h>
namespace c3 {
// Volatile binary32 stores keep every contracted rounding boundary, including ties.
static float f32(double value) { volatile float result=(float)value;return result; }
static float finite32(const J &v) { require(v.type==J::Number && v.num()>=-FLT_MAX && v.num()<=FLT_MAX,"finite binary32 pick input");return f32(v.num()); }
bool svMapActionCandidate(bool cameraQualified,const std::string &owner) { return cameraQualified && owner=="map"; }
J svPick(const J &in) {
    J out=J::object();
    if(in["group"].str()=="input-boundary") {
        out["map_action_candidate"]=svMapActionCandidate(in["camera_qualified"].boolean(),in["input_owner"].str());
        out["hidden_contents_available"]=in["plot_visible"].boolean() ? J("separate qualified provider") : J(false);return out;
    }
    require(in["screen"].a.size()==2 && in["pan"].a.size()==2 && in["viewport"].a.size()==2 && in["map_size"].a.size()==2,"pick coordinate pairs");
    float sx=finite32(in["screen"][0]),sy=finite32(in["screen"][1]),px=finite32(in["pan"][0]),py=finite32(in["pan"][1]);
    float vx=finite32(in["viewport"][0]),vy=finite32(in["viewport"][1]),z=finite32(in["zoom"]);
    double wd=in["map_size"][0].num(),hd=in["map_size"][1].num();
    require(wd>0 && hd>0 && wd<=INT_MAX/222 && hd<=INT_MAX/192 && floor(wd)==wd && floor(hd)==hd && vx>0 && vy>0 && floor(vx)==vx && floor(vy)==vy && z>0,"positive integral pick dimensions and positive zoom");
    int w=(int)wd,h=(int)hd;bool wrap=in["wrap_x"].boolean();float period=f32(w*222.);
    if(wrap) {
        // Closed [0,period] camera interval; canonical plot wrapping below is half-open.
        Vec normalized=svWrapPan(Vec(px,py),w);px=f32(normalized.x);
    }
    float inv=f32(1./z),halfX=f32(vx/2),halfY=f32(vy/2);
    float ax=f32(px+f32(f32(sx-halfX)*inv)),ay=f32(py+f32(f32(sy-halfY)*inv));
    float cx=f32(ax*f32(-1./222)),cy=f32(ay*f32(-1./192));
    require(cx>INT_MIN+4. && cx<INT_MAX-4. && cy>INT_MIN+4. && cy<INT_MAX-4.,"pick candidate integer range");
    int nx=-(int)cx,ny=-(int)cy;require((double)h-ny>=INT_MIN && (double)h-ny+1<=INT_MAX,"pick row integer range");
    float rowY=f32(f32(f32((unsigned)ny)*192.f)-py),startX=f32(f32(f32(nx-2)*222.f)-px);
    float best=FLT_MAX;int bestX=0,bestY=0;bool found=false;
    for(int r=0;r<2;++r) {
        int y=h-ny+r;float colX=startX;
        for(int c=0;c<3;++c) {
            float x=f32(halfX+f32(z*f32(f32(colX+((y&1) ? 111.f : 0.f))+128.f)));
            float yy=f32(halfY+f32(z*f32(rowY+128.f))),dx=f32(x-sx),dy=f32(yy-sy);
            float distance=f32(f32(dx*dx)+f32(dy*dy));
            require(distance>=0 && distance<=FLT_MAX,"finite pick distance");
            if(distance<best) { best=distance;bestX=nx-2+c;bestY=y;found=true; }
            colX=f32(colX+222.f);
        }
        rowY=f32(rowY-192.f);
    }
    require(found,"pick winner unavailable");
    if(wrap) { bestX%=w;if(bestX<0) bestX+=w; }
    bool accepted=bestX>=0 && bestX<w && bestY>=0 && bestY<h;
    out["accepted"]=accepted;out["plot"]=accepted ? numbers(bestX,bestY) : J();
    out["raw_plot"]=numbers(bestX,bestY);return out;
}
}
