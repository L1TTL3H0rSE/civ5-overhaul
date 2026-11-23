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
#ifndef CIV5_TERRAIN_PREVIEW
J c6StrategicAnchor(const J &world,const J &projection) {
    const J &cal=projection["calibration"];require(world.a.size()>=3 && cal["scale"].a.size()==2 && cal["offset"].a.size()==2,"MEASURE-C6H-BASIS: strategic world calibration unavailable");
    require(cal["scale"][0].num()!=0 && cal["scale"][1].num()!=0,"C6 nonzero strategic calibration");
    Vec art((world[0].num()-cal["offset"][0].num())/cal["scale"][0].num(),(world[1].num()-cal["offset"][1].num())/cal["scale"][1].num());
    J candidates=J::array();const J &copies=projection["wrap_art_translations"];
    for(size_t i=0;i<copies.a.size();++i) candidates.add(svScreen(Vec(art.x+copies[i][0].num(),art.y+copies[i][1].num()),Vec(projection["viewport"][0].num(),projection["viewport"][1].num()),Vec(projection["pan"][0].num(),projection["pan"][1].num()),projection["zoom"].num()).json());
    J out=c6Anchor(candidates,projection["viewport"],projection["extents"]);out["visited_screen_positions"]=candidates;
    if(projection["render_in_world"].boolean()) out["render_position"]=numbers(out["screen_unrounded"][0].num(),out["screen_unrounded"][1].num(),0);return out;
}
#endif
J c6Project(const J &world,const J &view,const J &projection,const J &viewport) {
    J clip=transform(world,multiply(Matrix(view),Matrix(projection)));double w=clip[3].num();require(w!=0,"C6 zero clip W");
    return numbers((1+clip[0].num()/w)*viewport[0].num()/2,(1-clip[1].num()/w)*viewport[1].num()/2,clip[2].num()/w);
}
J c6CameraView(const J &pose) { return inverse(Matrix(pose),true).json(); }
J c6CameraBounds(const J &camera,const J &basis,const J &previous) {
    require(previous.a.size()==16 && basis["orientation"].str()=="identity" && basis["mode"].num()==0,
        "C6 bounds require all retained words and the qualified no-wrap orientation");
    require(camera["copy_translations"].a.size()==1 && camera["copy_translations"][0].dump()=="[0,0,0]",
        "C6 bounds only one ordinary camera image is qualified");
    Matrix p(camera["projection"]),v(camera["view"]); double planes[6][4];
    for(int i=0;i<6;++i) {
        double plane[4],length=0; int column=i<2 ? 2 : i<4 ? 0 : 1;
        for(int j=0;j<4;++j) { plane[j]=i==1 ? p.m[j][2] : p.m[j][3]+(i==0 || i==2 || i==5 ? -1 : 1)*p.m[j][column];
            if(j<3) length+=plane[j]*plane[j]; }
        length=sqrt(length);require(length>0,"C6 bounds degenerate plane");
        for(int j=0;j<4;++j) plane[j]=f32(plane[j]/length);
        for(int j=0;j<4;++j) { double x=0;for(int k=0;k<4;++k) x+=plane[k]*v.m[j][k];planes[i][j]=f32(x); }
    }
    double lo[2]={DBL_MAX,DBL_MAX},hi[2]={-DBL_MAX,-DBL_MAX};
    for(int side=2;side<4;++side) for(int edge=4;edge<6;++edge) for(int height=0;height<2;++height) {
        const double *a=planes[side],*b=planes[edge]; double det=a[0]*b[1]-a[1]*b[0];
        require(fabs(det)>=f32(.0001),"C6 bounds singular intersection is outside qualification");
        double z=height ? 127.5 : 0,da=-a[2]*z-a[3],db=-b[2]*z-b[3];
        double point[2]={f32((da*b[1]-a[1]*db)/det),f32((a[0]*db-da*b[0])/det)};
        for(int j=0;j<2;++j) {lo[j]=std::min(lo[j],point[j]);hi[j]=std::max(hi[j],point[j]);}
    }
    J out=previous; Matrix forward(basis["forward"]);
    for(int endpoint=0;endpoint<2;++endpoint) {
        J raster=J::array();const double *xy=endpoint ? hi : lo;
        for(int j=0;j<2;++j) raster.add(f32(f32(xy[j]+f32(basis["extent"][j].num()*.5))*f32(1/basis["scales"][j].num())));
        raster.add(0);raster.add(1);J cube=transform(raster,forward,true);cube.a.resize(3);
        J grid=c6Grid(c6RoundCube(cube));
        for(int j=0;j<2;++j) { double limit=basis["padded_grid"][j].num()-4;
            out[endpoint*8+j]=std::max(0.,std::min(limit,grid[j].num()+(endpoint ? 2 : -2))); }
    }
    return out;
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
static const char *measuredSave="613bc25e528579afc21fa44181edf2b6e74ef301cef72b426ccd04f2e04a2fff";
static const char *measuredPhase="Turn 129 (775 BC) idle after loading m2ref-T128-613bc25e.Civ5Save, France Back, Venice Refuse, CHOOSE PRODUCTION pending, no further input";
static Bytes measuredBytes(const J &table,const char *field,const char *digest,const char *expected,size_t length) {
    const std::string text=table[field].str(), alphabet="ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789+/";
    require(text.size()==4*((length+2)/3),"C6k encoded length");Bytes result;
    for(size_t i=0;i<text.size();i+=4) {
        unsigned value=0;int padding=0;
        for(int j=0;j<4;++j) {
            size_t digit=alphabet.find(text[i+j]);
            if(text[i+j]=='=') { require(i+4==text.size() && j>=2,"C6k base64 padding");++padding;digit=0; }
            else require(!padding && digit!=std::string::npos,"C6k base64 digit");
            value=(value<<6)|(unsigned)digit;
        }
        require(padding<=2 && (padding==0 || (value&((1u<<(padding*8))-1))==0),"C6k canonical base64 padding");
        result.push_back((Byte)(value>>16));if(padding<2) result.push_back((Byte)(value>>8));if(!padding) result.push_back((Byte)value);
    }
    require(result.size()==length && table[digest].str()==expected && hash(result)==expected,"C6k measured length/digest");return result;
}
bool C6MeasuredSnapshot::load(const J &table) {
    raw.clear();x.clear();y.clear();diagnostic.clear();
    try {
        require(table["schema"].str()=="c6k-height-table/1" && table["phase"].str()==measuredPhase,"C6k table schema/phase");
        require(table["inputs"]["save_sha256"].str()==measuredSave,"C6k table reference save");
        require(table["grid"].dump()==parseJson("{\"width\":166,\"height\":118,\"plots\":19588,\"wrap_x\":false,\"order\":\"row-major, index = y*166 + x\"}").dump(),"C6k measured grid");
        Bytes r=measuredBytes(table,"raw16_le_base64","sha256_raw16_le","67e9ffa95f99641ae01fcb5ad93fb602786e7bf65106d7987dddafd910469f71",19588*2);
        Bytes a=measuredBytes(table,"world_x_f32_le_base64","sha256_world_x_f32_le","2af951390273a4be4aa28c67dd99bce9cfe0aac41ffa02e63119664d25a40d63",19588*4);
        Bytes b=measuredBytes(table,"world_y_f32_le_base64","sha256_world_y_f32_le","61bad77c6995658a55d6779559ccfcd626f69b27f1593b9cf828d50bfe5295d2",19588*4), z;
        require(table["transform"]["sz"].num()==f32(.2) && table["transform"]["inv255_bits"].str()=="0x3b808081","C6k Z transform");
        for(size_t i=0;i<19588;++i) { float value=f32(f32(u16(r,i*2)*f32(1./255))*f32(.2));const Byte *p=(const Byte *)&value;z.insert(z.end(),p,p+4); }
        const char *zHash="fe28b3dace9f64b2b8625f513ad66baec6a5eeecb57c247477584f7e00787bfe";
        require(hash(z)==zHash && table["z_f32_le_sha256"].str()==zHash,"C6k computed Z digest");
        raw.swap(r);x.swap(a);y.swap(b);return true;
    } catch(const std::exception &e) { diagnostic=e.what();return false; }
}
J c6MeasuredBinding(const std::string &saveHash,const J &resume,const J &plots,const J &legal,int blocker) {
    J binding=J::object();binding["status"]="UNRESOLVED-Z";
    try {
        require(saveHash==measuredSave,"C6k source save differs");
        require(resume["resume_api"].str()=="CL3 synchronous on CL5; unchanged T129 capture state" && resume["resume_reply"]["status"].str()=="ok","C6k idle resume unproved");
        require(resume["commands"].type==J::Array && resume["commands"].a.empty() && !resume.has("mandatory_resume_command"),"C6k later input");
        const J &loaded=resume["loaded_legal"], &answers=resume["diplomacy"];
        require(loaded["phase"].str()=="human_active" && loaded["turn"].num(-1)==128 && loaded["player"].num(-1)==0 && loaded["next_sequence"].num(-1)==1 && answers.a.size()==2,"C6k initial load/answer receipts differ");
        for(int i=0;i<2;++i) {
            int speaker=i ? 16 : 9, state=i ? 4 : 12;
            const J &answer=answers[i];
            // The synchronous resume consumes its end_turn envelope before either dialogue answer.
            std::string request="1 "+J(i+2).dump()+" 128 diplomacy 0 -1 diplomacy_choice "+J(speaker).dump()+" 0 -";
            require(answer["dialogue"]["from"].num(-1)==speaker && answer["dialogue"]["state"].num(-1)==state && answer["request"].str()==request && answer["reply"]["status"].str()=="ok","C6k exact Back/Refuse receipts differ");
        }
        require(legal["phase"].str()=="human_active" && legal["turn"].num(-1)==129 && legal["player"].num(-1)==0 && legal["next_sequence"].num(-1)==4 && blocker==2,"C6k production-pending phase unproved");
        const J &checkpoint=plots["checkpoint"];
        require(checkpoint["turn"].num(-1)==129 && checkpoint["year"].num()==-775 && checkpoint["active_player"].num(-1)==0 && checkpoint["team"].num(-1)==0 && checkpoint["human"].boolean() && checkpoint["turn_active"].boolean(),"C6k observer checkpoint differs");
        require(plots["width"].num()==166 && plots["height"].num()==118 && plots["wrap_x"].type==J::Bool && !plots["wrap_x"].boolean() && plots["wrap_y"].type==J::Bool && !plots["wrap_y"].boolean() && plots["plots"].a.size()==19588,"C6k observer map differs");
        std::string visible;
        for(int i=0;i<19588;++i) {
            const J &plot=plots["plots"][i];
            require(plot["index"].num(-1)==i && plot["x"].num(-1)==i%166 && plot["y"].num(-1)==i/166 && plot["visible"].type==J::Bool && plot["revealed"].type==J::Bool && (!plot["visible"].boolean() || plot["revealed"].boolean()),"C6k observer plot identity");
            visible+=plot["visible"].boolean() ? '1' : '0';
        }
        binding["status"]="MEASURED-SNAPSHOT";binding["source_save_sha256"]=saveHash;binding["phase"]=measuredPhase;
        binding["legal"]=legal;binding["visible"]=visible;
    } catch(const std::exception &e) { binding["reason"]=e.what(); }
    return binding;
}
static bool measuredGridCentre(double gx,double gy) {
    return _finite(gx) && _finite(gy) && gx>=0 && gx<166 && gy>=0 && gy<118 && floor(gx)==gx && floor(gy)==gy;
}
static std::string measuredCubeRefusal(const J &position) {
    if(position.a.size()!=3) return "C6k static refusal: invalid cube";
    for(int i=0;i<3;++i) if(position[i].type!=J::Number || !_finite(position[i].num()) || floor(position[i].num())!=position[i].num())
        return "C6k static refusal: invalid cube";
    double q=position[0].num(),r=position[1].num(),s=position[2].num();
    if(q+r+s!=0) return "C6k static refusal: invalid cube";
    return measuredGridCentre(q+floor(r/2),r) ? "" : "C6k static refusal: out-of-map cube";
}
std::string C6MeasuredSnapshot::staticRefusal(const J &position,const J &binding) const {
    const J &legal=binding["legal"],&visible=binding["visible"];
    if(raw.empty() || binding["status"].str()!="MEASURED-SNAPSHOT" || binding["source_save_sha256"].str()!=measuredSave ||
        binding["phase"].str()!=measuredPhase || legal.type!=J::Object || legal["phase"].str()!="human_active" ||
        legal["turn"].type!=J::Number || legal["player"].type!=J::Number || legal["next_sequence"].type!=J::Number ||
        legal["turn"].num(-1)!=129 || legal["player"].num(-1)!=0 || legal["next_sequence"].num(-1)!=4 ||
        visible.type!=J::String || visible.s.size()!=19588 || visible.s.find_first_not_of("01")!=std::string::npos) return "";
    std::string reason=measuredCubeRefusal(position);if(!reason.empty()) return reason;
    double r=position[1].num(),gx=position[0].num()+floor(r/2);
    size_t index=(size_t)r*166+(size_t)gx;
    return visible.s[index]=='1' ? "" : "C6k static refusal: hidden bound plot";
}
J C6MeasuredSnapshot::grid(double gx,double gy,const J &binding,const J &currentLegal) const {
    if(raw.empty() || !measuredGridCentre(gx,gy)) return J();
    if(binding["status"].str()!="MEASURED-SNAPSHOT" || binding["source_save_sha256"].str()!=measuredSave || binding["phase"].str()!=measuredPhase || binding["legal"].dump()!=currentLegal.dump()) return J();
    size_t index=(size_t)gy*166+(size_t)gx;
    if(binding["visible"].s.size()!=19588 || binding["visible"].s[index]!='1') return J();
    float wx,wy;memcpy(&wx,&x[index*4],4);memcpy(&wy,&y[index*4],4);
    return numbers(wx,wy,f32(f32(u16(raw,index*2)*f32(1./255))*f32(.2)),1);
}
J C6MeasuredSnapshot::cube(const J &position,const J &binding,const J &currentLegal) const {
    if(!measuredCubeRefusal(position).empty()) return J();
    double q=position[0].num(),r=position[1].num();return grid(q+floor(r/2),r,binding,currentLegal);
}
}
