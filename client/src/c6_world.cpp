#include "c6_world.h"
#include "sv_geometry.h"
#include <float.h>
#include <limits.h>
namespace c3 {
static float f32(double x) { require(_finite(x) && fabs(x) <= FLT_MAX, "C6 finite binary32 value required"); volatile float f=(float)x; return f; }
static double halfAway(double x) { require(_finite(x), "C6 finite rounding input"); return x<0 ? ceil(x-.5) : floor(x+.5); }
static int integer(double x) { require(_finite(x) && x>=INT_MIN && x<=INT_MAX, "C6 coordinate integer range"); return (int)x; }
struct Matrix {
    double m[4][4];
    Matrix() { for(int y=0;y<4;++y) for(int x=0;x<4;++x) m[y][x]=x==y ? 1 : 0; }
    explicit Matrix(const J &value) {
        require(value.a.size()==4,"C6 matrix rows");
        for(int y=0;y<4;++y) { require(value[y].a.size()==4,"C6 matrix columns"); for(int x=0;x<4;++x) {
            require(value[y][x].type==J::Number && _finite(value[y][x].num()),"C6 finite matrix"); m[y][x]=value[y][x].num();
        } }
    }
    J json() const { J a=J::array(); for(int y=0;y<4;++y) a.add(numbers(m[y][0],m[y][1],m[y][2],m[y][3])); return a; }
};
static Matrix multiply(const Matrix &a,const Matrix &b,bool rounded=false) {
    Matrix c; for(int y=0;y<4;++y) for(int x=0;x<4;++x) {
        double value=0;for(int k=0;k<4;++k) value+=a.m[y][k]*b.m[k][x]; c.m[y][x]=rounded ? f32(value) : value;
    } return c;
}
static Matrix inverse(const Matrix &m,bool rounded=false) {
    double a[4][8]; for(int y=0;y<4;++y) for(int x=0;x<8;++x) a[y][x]=x<4 ? m.m[y][x] : (x-4==y ? 1 : 0);
    for(int p=0;p<4;++p) {
        int pivot=p;for(int y=p+1;y<4;++y) if(fabs(a[y][p])>fabs(a[pivot][p])) pivot=y;
        require(a[pivot][p]!=0,"C6 singular supplied matrix");for(int x=0;x<8;++x) std::swap(a[p][x],a[pivot][x]);
        double d=a[p][p];for(int x=0;x<8;++x) a[p][x]/=d;
        for(int y=0;y<4;++y) if(y!=p) { double factor=a[y][p];for(int x=0;x<8;++x) a[y][x]-=factor*a[p][x]; }
    }
    Matrix result;for(int y=0;y<4;++y) for(int x=0;x<4;++x) result.m[y][x]=rounded ? f32(a[y][x+4]) : a[y][x+4];return result;
}
static J transform(const J &v,const Matrix &m,bool rounded=false) {
    require(v.a.size()==3 || v.a.size()==4,"C6 vector shape");J out=J::array();
    for(int x=0;x<4;++x) { double n=0;for(int y=0;y<4;++y) n+=(y==3 && v.a.size()==3 ? 1 : v[y].num())*m.m[y][x];out.add(rounded ? f32(n) : n); } return out;
}
J c6Cube(int x,int y) { double q=(double)x-floor(y/2.); require(-q-y>=INT_MIN && -q-y<=INT_MAX,"C6 cube integer range");return numbers(q,y,-q-y); }
J c6Grid(const J &cube) { require(cube.a.size()>=2,"C6 cube shape"); return numbers(integer(cube[0].num()+floor(cube[1].num()/2)),integer(cube[1].num())); }
J c6RoundCube(const J &cube) {
    require(cube.a.size()==3,"C6 cube rounding shape"); double values[3],sum=0;
    for(int i=0;i<3;++i) { values[i]=halfAway(cube[i].num());sum+=values[i]; }
    if(sum!=0) { int pick=0;double best=DBL_MAX;for(int i=0;i<3;++i) {
        double residual=sum>0 ? cube[i].num()-values[i] : values[i]-cube[i].num();if(residual<best) { best=residual;pick=i; }
    } values[pick]=-values[(pick+1)%3]-values[(pick+2)%3]; }
    return numbers(integer(values[0]),integer(values[1]),integer(values[2]));
}
J c6WorldBasis(int width,int height,bool wrap) {
    require(width>0 && height>0 && width<INT_MAX/64-4 && height<INT_MAX/64-4,"C6 positive map dimensions");
    int pw=width+(wrap ? 0 : 4),ph=height+4,rw=64*pw,rh=64*ph;float sy=f32(.866),sz=f32(.2);
    J out=J::object();out["mode"]=wrap ? 1 : 0;out["padded_grid"]=numbers(pw,ph);out["raster"]=numbers(rw,rh);
    out["scales"]=numbers(1,sy,sz);out["origin"]=numbers(rw/2.,f32(rh/2.*sy));out["extent"]=numbers(rw-1,f32((rh-1)*sy));
    out["bounds"]=J::array();out["bounds"].add(numbers(-(rw-1)/2.,(rw-1)/2.));out["bounds"].add(numbers(-out["extent"][1].num()/2,out["extent"][1].num()/2));out["bounds"].add(numbers(0,255));
    Matrix scale,rotation,hexScale,skew,translation;scale.m[1][1]=sy;
    float angle=f32(3.14159265358979323846/6),c=f32(cos(angle)),s=f32(sin(angle));
    rotation.m[0][0]=rotation.m[1][1]=c;rotation.m[0][1]=s;rotation.m[1][0]=-s;
    hexScale.m[0][0]=f32(1/(64*.866));hexScale.m[1][1]=1./64;skew.m[0][1]=-.5;
    translation.m[3][0]=wrap ? .5 : -1;translation.m[3][1]=-2;translation.m[3][2]=wrap ? 1.5 : 3;
    Matrix forward=multiply(multiply(multiply(multiply(scale,rotation,true),hexScale,true),skew,true),translation,true);
    Matrix basis=inverse(forward,true);for(int y=0;y<4;++y) basis.m[y][2]=0;
    for(int y=0;y<4;++y) forward.m[y][2]=-forward.m[y][0]-forward.m[y][1];
    out["basis"]=basis.json();out["forward"]=forward.json();out["orientation"]="identity";
    return out;
}
J c6WorldXY(const J &basis,const J &cube) {
    require(basis["orientation"].str()=="identity","C6 unqualified orientation");J t=transform(cube,Matrix(basis["basis"]),true),out=J::array();
    for(int i=0;i<2;++i) out.add(f32(f32(t[i].num()*basis["scales"][i].num())-basis["origin"][i].num()));return out;
}
J c6WorldCube(const J &basis,const J &xy) {
    J raster=J::array();for(int i=0;i<2;++i) { require(basis["scales"][i].num()!=0,"C6 nonzero world scale");raster.add(f32(f32(basis["origin"][i].num()+xy[i].num())/basis["scales"][i].num())); }
    raster.add(0);raster.add(1);J cube=transform(raster,Matrix(basis["forward"]),true);cube.a.resize(3);return cube;
}
J c6Height(int x,int y,const J &raster,int mode,int stride,const J &sample,double scale) {
    require(raster.a.size()==2 && raster[0].num()>0 && raster[1].num()>0,"C6 supplied terrain raster dimensions");
    if(mode==1) { require(stride>0 && 100.*stride+x>=INT_MIN && 100.*stride+x<=INT_MAX,"C6 bounded height wrap");x=integer(100.*stride+x)%stride; }
    bool inside=x>=0 && y>=0 && x<raster[0].num() && y<raster[1].num();
    require(!inside || sample.type==J::Number,"MEASURE-C6H-HEIGHT: composed terrain sample unavailable");
    double z=0;if(inside) { require(sample.num()>=0 && sample.num()<=UINT_MAX && floor(sample.num())==sample.num(),"C6 unsigned terrain sample");z=f32(f32(((unsigned)sample.num()&65535)*f32(1./255))*f32(scale)); }
    J out=J::object();out["sample_index"]=numbers(x,y);out["in_raster"]=inside;out["z"]=z;out["w"]=1;return out;
}
J c6WorldTuple(const J &basis,const J &cube,const J &terrain) {
    // Decision 130: a loaded basis without the composed raster answers its computed XY and an explicitly
    // unresolved Z (null here, NaN in Lua); no height is substituted (c6h-unresolved.md stays in force).
    if(terrain["raster"].a.size()!=2 && basis.has("basis")) { J xy=c6WorldXY(basis,cube),out=numbers(xy[0].num(),xy[1].num());out.add(J());out.add(1);return out; }
    require(terrain["raster"].a.size()==2,"MEASURE-C6H-HEIGHT: loaded composed raster unavailable");J xy=c6WorldXY(basis,cube);int index[2];
    for(int i=0;i<2;++i) index[i]=integer(f32(f32(basis["origin"][i].num()+xy[i].num())/basis["scales"][i].num()));
    // The terrain service supplies its composed sample by raster coordinate, not plot type.
    int sampleX=index[0];if(basis["mode"].num()==1) { int stride=integer(terrain["wrap_stride"].num());require(stride>0,"C6 height stride");sampleX=integer(100.*stride+sampleX)%stride; }
    J height=c6Height(index[0],index[1],terrain["raster"],integer(basis["mode"].num()),integer(terrain["wrap_stride"].num()),
        terrain["samples"][J(sampleX).dump()+","+J(index[1]).dump()],basis["scales"][2].num());
    return numbers(xy[0].num(),xy[1].num(),height["z"].num(),1);
}
J c6Anchor(const J &candidates,const J &viewport,const J &extents) {
    require(!candidates.a.empty() && viewport.a.size()==2 && extents.a.size()==4,"C6 anchor projection inputs");
    int last=-1;for(size_t i=0;i<candidates.a.size();++i) {
        const J &p=candidates[i];require(p.a.size()>=2 && _finite(p[0].num()) && _finite(p[1].num()),"C6 finite projected anchor");
        if(p[0].num()+extents[0].num()<=viewport[0].num() && p[0].num()+extents[1].num()>=0 &&
           p[1].num()+extents[2].num()<=viewport[1].num() && p[1].num()+extents[3].num()>=0) last=(int)i;
    }
    const J &p=candidates[last<0 ? candidates.a.size()-1 : last];J out=J::object();out["culled"]=last<0;out["last_visible"]=last;
    out["screen_unrounded"]=numbers(p[0].num(),p[1].num());out["screen_position"]=numbers(halfAway(p[0].num()),halfAway(p[1].num()));return out;
}
J c6StrategicAnchor(const J &world,const J &projection) {
    const J &cal=projection["calibration"];require(world.a.size()>=3 && cal["scale"].a.size()==2 && cal["offset"].a.size()==2,"MEASURE-C6H-BASIS: strategic world calibration unavailable");
    require(cal["scale"][0].num()!=0 && cal["scale"][1].num()!=0,"C6 nonzero strategic calibration");
    Vec art((world[0].num()-cal["offset"][0].num())/cal["scale"][0].num(),(world[1].num()-cal["offset"][1].num())/cal["scale"][1].num());
    J candidates=J::array();const J &copies=projection["wrap_art_translations"];
    for(size_t i=0;i<copies.a.size();++i) candidates.add(svScreen(Vec(art.x+copies[i][0].num(),art.y+copies[i][1].num()),Vec(projection["viewport"][0].num(),projection["viewport"][1].num()),Vec(projection["pan"][0].num(),projection["pan"][1].num()),projection["zoom"].num()).json());
    J out=c6Anchor(candidates,projection["viewport"],projection["extents"]);out["visited_screen_positions"]=candidates;
    if(projection["render_in_world"].boolean()) out["render_position"]=numbers(out["screen_unrounded"][0].num(),out["screen_unrounded"][1].num(),0);return out;
}
J c6Project(const J &world,const J &view,const J &projection,const J &viewport) {
    J clip=transform(world,multiply(Matrix(view),Matrix(projection)));double w=clip[3].num();require(w!=0,"C6 zero clip W");
    return numbers((1+clip[0].num()/w)*viewport[0].num()/2,(1-clip[1].num()/w)*viewport[1].num()/2,clip[2].num()/w);
}
J c6Unproject(const J &point,const J &view,const J &projection) {
    J world=transform(point,inverse(multiply(Matrix(view),Matrix(projection))));double w=world[3].num();require(w!=0,"C6 zero unprojected W");return numbers(world[0].num()/w,world[1].num()/w,world[2].num()/w);
}
J c6HoverPlane(const J &a,const J &b,double scale) {
    require(a.a.size()==3 && b.a.size()==3 && b[2].num()!=a[2].num(),"C6 nonparallel finite hover line");
    double plane=f32(60*f32(scale)),t=(plane-a[2].num())/(b[2].num()-a[2].num());J out=J::object();out["t"]=t;out["hit"]=J::array();
    for(int i=0;i<3;++i) out["hit"].add(a[i].num()+t*(b[i].num()-a[i].num()));out["terrain_raycast"]=false;out["plane_z"]=plane;return out;
}
J c6Flow(const J &values) { require(values.a.size()==3,"C6 flow arguments");return numbers(f32(f32(integer(values[0].num()))*f32(.01)),f32(f32(integer(values[1].num()))*f32(.01)),f32(integer(values[2].num()))); }
}
