#include "c6_surface.h"
#include "c6_world.h"
#include "lua_host.h"
#include "sv_session.h"
#include "sv_gate.h"
#include <d3dcommon.h>
#include <float.h>
namespace c3 {
namespace {
const double inset=1./512;
const unsigned rasterX0=1599,rasterX1=4775,rasterY0=1040,rasterY1=2928,sampleStep=8;
const unsigned gridColumns=(rasterX1-rasterX0)/sampleStep+1,gridRows=(rasterY1-rasterY0)/sampleStep+1;
const size_t vertexLimit=1000000;
const double xyLimit[2]={3842,2482};
struct Point { double x,y,z; };
struct Vertex { float x,y,z; };
typedef std::vector<Point> Polygon;
static void hr(HRESULT value,const char *what) { require(SUCCEEDED(value),std::string("C6 surface: ")+what); }
template<class T> void release(T *p) { if(p) p->Release(); }
static void pin(const Bytes &bytes,size_t size,const char *sha) {
    require(bytes.size()==size && hash(bytes)==sha,"C6 surface input identity mismatch");
}
struct CubeMap {
    double a[3][2],b[3],error,arithmeticError;
    J basis;
    CubeMap() : basis(c6WorldBasis(166,118,false)),error(0),arithmeticError(0) {
        // Uniform forward-error propagation, not fitted residuals: u bounds each
        // binary32 rounding, including emitted XY, C6 origin-add/divide/final cast.
        const double u=ldexp(1.,-24),ud=DBL_EPSILON;
        double rasterMax[2],rasterError[2];
        for(int j=0;j<2;++j) {
            double scale=fabs(basis["scales"][j].num()),origin=fabs(basis["origin"][j].num());
            double emitted=u*xyLimit[j];
            double sum=origin+xyLimit[j]+emitted,addError=u*sum;
            rasterMax[j]=(sum+addError)/scale;
            rasterError[j]=(emitted+addError)/scale+u*rasterMax[j];
        }
        for(int k=0;k<3;++k) {
            b[k]=basis["forward"][3][k].num();
            double propagated=0,magnitude=fabs(b[k]);
            for(int j=0;j<2;++j) {
                double f=basis["forward"][j][k].num();
                a[k][j]=f/basis["scales"][j].num();
                b[k]+=basis["origin"][j].num()*a[k][j];
                propagated+=fabs(f)*rasterError[j];magnitude+=fabs(f)*rasterMax[j];
            }
            // 64 binary64 operations exceeds both affine forms' operation count;
            // absolute magnitudes keep cancellation and negative coordinates safe.
            double round64=64*ud/(1-64*ud)*(magnitude+fabs(b[k])+1);
            arithmeticError=std::max(arithmeticError,round64);
            error=std::max(error,propagated+u*(magnitude+propagated)+round64);
        }
        require(error<inset/16,"C6 surface numerical bound exceeds fixed inset budget");
    }
    double cube(const Point &p,int k) const { return a[k][0]*p.x+a[k][1]*p.y+b[k]; }
    double plane(const Point &p,const J &cell,int k,int sign) const {
        int n=(k+1)%3;
        return sign*((cube(p,k)-cell[k].num())-(cube(p,n)-cell[n].num()))-(1-inset);
    }
};
static Polygon clip(const Polygon &input,const CubeMap &map,const J &cell) {
    Polygon polygon=input;
    for(int k=0;k<3;++k) for(int sign=-1;sign<=1;sign+=2) {
        Polygon next;
        if(polygon.empty()) return polygon;
        Point a=polygon.back();double da=map.plane(a,cell,k,sign);
        for(size_t i=0;i<polygon.size();++i) {
            Point b=polygon[i];double db=map.plane(b,cell,k,sign);
            if((da<=0)!=(db<=0)) {
                double t=da/(da-db);
                require(_finite(t) && t>=0 && t<=1,"C6 clipping intersection");
                Point p={a.x+t*(b.x-a.x),a.y+t*(b.y-a.y),a.z+t*(b.z-a.z)};next.push_back(p);
            }
            if(db<=0) next.push_back(b);
            a=b;da=db;
        }
        polygon.swap(next);
    }
    return polygon;
}
static double area(const Point &a,const Point &b,const Point &c) {
    return ((b.x-a.x)*(c.y-a.y)-(b.y-a.y)*(c.x-a.x))*.5;
}
static void appendClipped(const Polygon &triangle,const CubeMap &map,const std::string &mask,std::vector<Vertex> &out) {
    double minQ=1e10,maxQ=-1e10,minR=1e10,maxR=-1e10;
    for(size_t i=0;i<3;++i) {
        double q=map.cube(triangle[i],0),r=map.cube(triangle[i],1);
        minQ=std::min(minQ,q);maxQ=std::max(maxQ,q);minR=std::min(minR,r);maxR=std::max(maxR,r);
    }
    // Every pairwise-plane cell lies within 2/3 of its centre in each cube axis.
    for(int r=(int)floor(minR)-1;r<=(int)ceil(maxR)+1;++r) for(int q=(int)floor(minQ)-1;q<=(int)ceil(maxQ)+1;++q) {
        int x=q+(int)floor(r/2.);
        if(r<0 || r>=118 || x<0 || x>=166 || mask[r*166+x]!='1') continue;
        J cell=numbers(q,r,-q-r);Polygon p=clip(triangle,map,cell);
        for(size_t i=1;i+1<p.size();++i) {
            const Point points[]={p[0],p[i],p[i+1]};Vertex emitted[3];
            for(int j=0;j<3;++j) {
                const Point &v=points[j];require(_finite(v.x) && _finite(v.y) && _finite(v.z) && fabs(v.x)<=xyLimit[0] && fabs(v.y)<=xyLimit[1],"C6 bounded clipped vertex");
                emitted[j].x=(float)v.x;emitted[j].y=(float)v.y;emitted[j].z=(float)v.z;
                Point f={emitted[j].x,emitted[j].y,emitted[j].z};
                // Certify the actual output, independently of intersection conditioning.
                // Affine half-planes are convex, so this covers whole emitted triangles.
                for(int k=0;k<3;++k) for(int sign=-1;sign<=1;sign+=2)
                    require(map.plane(f,cell,k,sign)<=2*map.error,"C6 emitted triangle leaves inset cell certificate");
                J classified=c6RoundCube(c6WorldCube(map.basis,numbers(f.x,f.y)));
                require(classified.dump()==cell.dump(),"C6 emitted vertex classifier mismatch");
            }
            Point a={emitted[0].x,emitted[0].y,emitted[0].z},b={emitted[1].x,emitted[1].y,emitted[1].z},c={emitted[2].x,emitted[2].y,emitted[2].z};
            if(fabs(area(a,b,c))>1e-12) {
                require(out.size()<=vertexLimit-3,"C6 bounded clipped mesh size");out.insert(out.end(),emitted,emitted+3);
            }
        }
    }
}
static void guard(const J &binding,const J &legal,const J &state,const J &effects,bool pending) {
    require(binding["status"].str()=="MEASURED-SNAPSHOT" && binding["legal"].type==J::Object && binding["legal"].dump()==legal.dump(),"C6 surface stale live legal phase");
    require(legal["phase"].str()=="human_active" && legal["turn"].num(-1)==129 && legal["player"].num(-1)==0 && legal["next_sequence"].num(-1)==4,"C6 surface unqualified legal phase");
    require(!pending && !state["command_inflight"].boolean() && !state["m3_response_inflight"].boolean() && !state["m3_choice_inflight"].boolean() &&
        !state["m3_pending"].boolean() && state["command_input"].type==J::Null && effects["cl5_commands"].a.empty(),"C6 surface queued/inflight/later input");
}
// Save precisely every slot touched below, including all MRTs and shader class instances.
struct SavedState {
    ID3D11DeviceContext *c;
    ID3D11RenderTargetView *targets[D3D11_SIMULTANEOUS_RENDER_TARGET_COUNT];ID3D11DepthStencilView *depth;
    ID3D11DepthStencilState *depthState;UINT stencil;
    ID3D11BlendState *blend;FLOAT factors[4];UINT sampleMask;
    ID3D11RasterizerState *raster;D3D11_VIEWPORT viewport[D3D11_VIEWPORT_AND_SCISSORRECT_OBJECT_COUNT_PER_PIPELINE];UINT viewports;
    ID3D11InputLayout *layout;ID3D11Buffer *vertex,*index,*constant;UINT stride,offset,indexOffset;DXGI_FORMAT indexFormat;D3D11_PRIMITIVE_TOPOLOGY topology;
    ID3D11VertexShader *vs;ID3D11PixelShader *ps;
    ID3D11ClassInstance *vc[256],*pc[256];UINT nv,np;
    explicit SavedState(ID3D11DeviceContext *context) : c(context),viewports(D3D11_VIEWPORT_AND_SCISSORRECT_OBJECT_COUNT_PER_PIPELINE),nv(256),np(256) {
        c->OMGetRenderTargets(D3D11_SIMULTANEOUS_RENDER_TARGET_COUNT,targets,&depth);c->OMGetDepthStencilState(&depthState,&stencil);c->OMGetBlendState(&blend,factors,&sampleMask);
        c->RSGetState(&raster);c->RSGetViewports(&viewports,viewport);c->IAGetInputLayout(&layout);c->IAGetVertexBuffers(0,1,&vertex,&stride,&offset);
        c->IAGetIndexBuffer(&index,&indexFormat,&indexOffset);c->IAGetPrimitiveTopology(&topology);c->VSGetConstantBuffers(0,1,&constant);
        c->VSGetShader(&vs,vc,&nv);c->PSGetShader(&ps,pc,&np);
    }
    void restore() const {
        c->OMSetRenderTargets(D3D11_SIMULTANEOUS_RENDER_TARGET_COUNT,targets,depth);c->OMSetDepthStencilState(depthState,stencil);c->OMSetBlendState(blend,factors,sampleMask);
        c->RSSetState(raster);c->RSSetViewports(viewports,viewport);c->IASetInputLayout(layout);c->IASetVertexBuffers(0,1,&vertex,&stride,&offset);
        c->IASetIndexBuffer(index,indexFormat,indexOffset);c->IASetPrimitiveTopology(topology);c->VSSetConstantBuffers(0,1,&constant);c->VSSetShader(vs,vc,nv);c->PSSetShader(ps,pc,np);
    }
    bool matches(const SavedState &s) const {
        if(depth!=s.depth || depthState!=s.depthState || stencil!=s.stencil || blend!=s.blend || sampleMask!=s.sampleMask ||
            raster!=s.raster || viewports!=s.viewports || layout!=s.layout || vertex!=s.vertex || index!=s.index || constant!=s.constant ||
            stride!=s.stride || offset!=s.offset || indexOffset!=s.indexOffset || indexFormat!=s.indexFormat || topology!=s.topology ||
            vs!=s.vs || ps!=s.ps || nv!=s.nv || np!=s.np) return false;
        return memcmp(targets,s.targets,sizeof(targets))==0 && memcmp(factors,s.factors,sizeof(factors))==0 &&
            memcmp(viewport,s.viewport,viewports*sizeof(*viewport))==0 && memcmp(vc,s.vc,nv*sizeof(*vc))==0 && memcmp(pc,s.pc,np*sizeof(*pc))==0;
    }
    ~SavedState() {
        restore();
        for(UINT i=0;i<D3D11_SIMULTANEOUS_RENDER_TARGET_COUNT;++i) release(targets[i]);
        release(depth);release(depthState);release(blend);release(raster);release(layout);release(vertex);release(index);release(constant);release(vs);release(ps);
        for(UINT i=0;i<nv;++i) release(vc[i]);for(UINT i=0;i<np;++i) release(pc[i]);
    }
};
}
void c6SurfaceOptions(const std::map<std::string,std::string> &args,const J &profile,Vec physical) {
    require(!args.count("--c6-focus-check") || args.count("--c6-surface-snapshot"),"C6 focus check requires the qualified terrain path");
    if(!args.count("--c6-surface-snapshot")) return;
    require(args.count("--m2") && args.count("--m2-resume"),"C6 surface requires explicit static --m2 --m2-resume");
    const char *forbidden[]={"--m3","--m4","--m4-generation","--play","--sv","--sv-camera","--sv-loaded","--sv-live","--sv-command-check","--sv-click-test","--cl5-command-check","--cl6-provider-check","--core-only","--self-test","--hud-legend"};
    for(size_t i=0;i<sizeof(forbidden)/sizeof(*forbidden);++i) require(!args.count(forbidden[i]),std::string("C6 surface incompatible option ")+forbidden[i]);
    require(args.find("--c6-surface-snapshot")->second!="1" && !args.find("--c6-surface-snapshot")->second.empty(),"C6 surface directory required");
    require(physical.x==1914 && physical.y==1051 && profile["launcher_settings"]["launcher"]["scale"].str()=="1","C6 surface measured viewport/scale required");
}
C6Surface::C6Surface() : vs(NULL),ps(NULL),layout(NULL),vertices(NULL),camera(NULL),cameraReadback(NULL),depth(NULL),raster(NULL),count(0) {}
C6Surface::~C6Surface() { for(size_t i=resources.size();i>0;--i) resources[i-1]->Release(); }
void C6Surface::initialize(Renderer &renderer) {
    require(renderer.width==1914 && renderer.height==1051 && renderer.scale==1,"C6 surface renderer dimensions");
    wchar_t sys[MAX_PATH];require(GetSystemDirectoryW(sys,MAX_PATH)>0,"C6 compiler directory");
    HMODULE module=LoadLibraryW((std::wstring(sys)+L"\\d3dcompiler_47.dll").c_str());require(module!=NULL,"C6 shader compiler");
    typedef HRESULT(WINAPI *Compile)(LPCVOID,SIZE_T,LPCSTR,const D3D10_SHADER_MACRO*,ID3D10Include*,LPCSTR,LPCSTR,UINT,UINT,ID3D10Blob**,ID3D10Blob**);
    Compile compile=(Compile)GetProcAddress(module,"D3DCompile");
    ID3D10Blob *vb=NULL,*pb=NULL,*errors=NULL;
    try {
        require(compile!=NULL,"C6 compiler export");
        const char *shader="cbuffer C:register(b0){row_major float4x4 v;row_major float4x4 p;} struct O{float4 pos:SV_POSITION;float height:TEXCOORD0;}; O vs(float3 x:POSITION){O o;o.pos=mul(mul(float4(x,1),v),p);o.height=x.z;return o;} float4 ps(O i):SV_TARGET{float g=.2+.7*saturate(i.height/45.0);return float4(g,g,g,1);}";
        svDiskGate("C6 surface vertex shader");memoryGate("C6 surface vertex shader");
        HRESULT h=compile(shader,strlen(shader),"c6-surface",NULL,NULL,"vs","vs_5_0",1u<<11,0,&vb,&errors);release(errors);errors=NULL;hr(h,"vertex compile");
        svDiskGate("C6 surface pixel shader");memoryGate("C6 surface pixel shader");
        h=compile(shader,strlen(shader),"c6-surface",NULL,NULL,"ps","ps_5_0",1u<<11,0,&pb,&errors);release(errors);errors=NULL;hr(h,"pixel compile");
        hr(renderer.device->CreateVertexShader(vb->GetBufferPointer(),vb->GetBufferSize(),NULL,&vs),"vertex shader");keep(vs);
        hr(renderer.device->CreatePixelShader(pb->GetBufferPointer(),pb->GetBufferSize(),NULL,&ps),"pixel shader");keep(ps);
        D3D11_INPUT_ELEMENT_DESC element={"POSITION",0,DXGI_FORMAT_R32G32B32_FLOAT,0,0,D3D11_INPUT_PER_VERTEX_DATA,0};
        hr(renderer.device->CreateInputLayout(&element,1,vb->GetBufferPointer(),vb->GetBufferSize(),&layout),"input layout");keep(layout);
        release(vb);vb=NULL;release(pb);pb=NULL;FreeLibrary(module);module=NULL;
    } catch(...) { release(vb);release(pb);release(errors);if(module) FreeLibrary(module);throw; }
    D3D11_TEXTURE2D_DESC td={};td.Width=1914;td.Height=1051;td.MipLevels=1;td.ArraySize=1;td.Format=DXGI_FORMAT_D24_UNORM_S8_UINT;td.SampleDesc.Count=1;td.BindFlags=D3D11_BIND_DEPTH_STENCIL;
    ID3D11Texture2D *texture=NULL;hr(renderer.device->CreateTexture2D(&td,NULL,&texture),"depth texture");keep(texture);
    hr(renderer.device->CreateDepthStencilView(texture,NULL,&depth),"depth view");keep(depth);
    D3D11_RASTERIZER_DESC rd={};rd.FillMode=D3D11_FILL_SOLID;rd.CullMode=D3D11_CULL_NONE;rd.DepthClipEnable=TRUE;
    hr(renderer.device->CreateRasterizerState(&rd,&raster),"raster state");keep(raster);
}
void C6Surface::prepare(Renderer &renderer,const std::string &directory,const J &qualified,const J &projection) {
    require(qualified["status"].str()=="MEASURED-SNAPSHOT" && qualified["visible"].type==J::String && qualified["visible"].s.size()==19588 && qualified["visible"].s.find_first_not_of("01")==std::string::npos,"C6 surface qualified binding required");
    Bytes manifest=readFile(directory+"/spec/c6k-surface-snapshot.json"),cam=readFile(directory+"/spec/c6n-camera.json");
    pin(manifest,5283,"6802f3e6d03f6d063207b1b6c16df9db2419041f76ec9b9ddf0ddfb6351c9a77");
    pin(cam,6737,"a67d106209b07212469a53cee7810680b82fd8c97684ef0cc59586d21fb18d56");
    J meta=parseJson(std::string(manifest.begin(),manifest.end()));
    require(qualified["source_save_sha256"].str()==meta["save_sha256"].str() && qualified["phase"].str()==meta["phase"].str(),"C6 surface binding/payload identity mismatch");
    // The normal HUD and surface must use the very same pinned camera input.
    pin(readFile("client/spec/c6n-camera.json"),6737,"a67d106209b07212469a53cee7810680b82fd8c97684ef0cc59586d21fb18d56");
    J expected=c6MeasuredCamera(qualified,1914,1051);require(expected.dump()==projection.dump(),"C6 surface/HUD camera mismatch");
    svDiskGate("C6 surface payload");memoryGate("C6 surface payload");
    Bytes data=readFile(directory+"/surface-u16le.bin");pin(data,169902080,"a43f1f6e086b98a438cbf097c1e5e985fc281dfbbfa32323ec589146879c8709");
    CubeMap map;std::vector<Point> grid;std::vector<Vertex> mesh;
    for(unsigned y=rasterY0;y<=rasterY1;y+=sampleStep) for(unsigned x=rasterX0;x<=rasterX1;x+=sampleStep) {
        unsigned raw=u16(data,2*(size_t(y)*10880+x));
        volatile float wy=(float)y*0.8659999966621399f,scaled=(float)raw*(1.f/255.f);
        Point p={(float)x-5440.f,(float)(wy-3380.864013671875f),(float)(scaled*.2f)};grid.push_back(p);
    }
    Bytes().swap(data);
    require(grid.size()==gridColumns*gridRows,"C6 surface rectangle dimensions");
    for(unsigned y=0;y+1<gridRows;++y) for(unsigned x=0;x+1<gridColumns;++x) {
        unsigned a=y*gridColumns+x,b=a+1,c=a+gridColumns,d=c+1,indices[]={a,b,c,b,d,c};
        for(int t=0;t<2;++t) { Polygon triangle;for(int k=0;k<3;++k) triangle.push_back(grid[indices[3*t+k]]);appendClipped(triangle,map,qualified["visible"].s,mesh); }
    }
    require(mesh.size()<=vertexLimit && mesh.size()%3==0,"C6 bounded clipped mesh size");count=(UINT)mesh.size();
    require(sizeof(Vertex)==12 && sizeof(float)==4 && std::numeric_limits<float>::is_iec559,"C6 mesh float32 XYZ representation");
    unsigned endian=1;require(*(const Byte*)&endian==1,"C6 mesh little-endian representation");
    Bytes upload;if(count) {const Byte *first=(const Byte*)&mesh[0];upload.assign(first,first+count*sizeof(Vertex));}
    const char *meshPath="client/out/c6-surface-mesh.bin";writeFile(meshPath,upload);
    report["cpu_mesh"]=J::object();report["cpu_mesh"]["path"]=meshPath;
    report["cpu_mesh"]["format"]="float32-le XYZ triangle-list";
    report["cpu_mesh"]["source"]="CPU CreateBuffer upload bytes, not GPU readback";
    report["cpu_mesh"]["sha256"]=hash(upload);report["cpu_mesh"]["bytes"]=(unsigned)upload.size();
    report["cpu_mesh"]["vertices"]=count;report["cpu_mesh"]["triangles"]=count/3;
    D3D11_BUFFER_DESC bd={};bd.Usage=D3D11_USAGE_IMMUTABLE;D3D11_SUBRESOURCE_DATA init={};
    if(count) { bd.ByteWidth=count*sizeof(Vertex);bd.BindFlags=D3D11_BIND_VERTEX_BUFFER;init.pSysMem=&upload[0];hr(renderer.device->CreateBuffer(&bd,&init,&vertices),"clipped vertices");keep(vertices); }
    float matrices[32];for(int m=0;m<2;++m) for(int r=0;r<4;++r) for(int c=0;c<4;++c) matrices[16*m+4*r+c]=(float)projection[m ? "projection" : "view"][r][c].num();
    bd.Usage=D3D11_USAGE_DEFAULT;bd.ByteWidth=sizeof(matrices);bd.BindFlags=D3D11_BIND_CONSTANT_BUFFER;init.pSysMem=matrices;
    hr(renderer.device->CreateBuffer(&bd,&init,&camera),"camera");keep(camera);
    bd.Usage=D3D11_USAGE_STAGING;bd.BindFlags=0;bd.CPUAccessFlags=D3D11_CPU_ACCESS_READ;
    hr(renderer.device->CreateBuffer(&bd,NULL,&cameraReadback),"camera readback");keep(cameraReadback);
    binding=qualified;this->projection=projection;report["status"]="qualified diagnostic surface";report["source_triangles"]=2*(gridColumns-1)*(gridRows-1);report["clipped_triangles"]=count/3;report["inset"]=inset;report["component_error_bound"]=map.error;
    report["raster_rectangle"]=numbers(rasterX0,rasterX1,rasterY0,rasterY1);report["grid_vertices"]=numbers(gridColumns,gridRows);
    report["source_order"]="ascending raster y then x; local a=top-left,b=top-right,c=bottom-left,d=bottom-right; triangles (a,b,c),(b,d,c); clip cells ascending r then q, planes k=0..2/sign=-1,+1, fan (p0,pi,pi+1), retain abs emitted XY area > 1e-12";
    report["xy_limits"]=numbers(xyLimit[0],xyLimit[1]);report["sample_step"]=sampleStep;report["index_step"]=1;report["camera"]=projection["fixture"];report["visibility"]="CPU clipped visible cube interiors; diagnostic inset, native FOW unknown";
    report["material"]="diagnostic interpolated height grayscale; native material/lighting unknown";
}
void C6Surface::validate(LuaHost &lua) const {
    require(lua.coreHandle && lua.coreFailure.empty(),"C6 surface live core unavailable");
    require(lua.providerState["loaded_state"]["render_mode"].num(-1)==1,"C6 surface ordinary camera mode changed");
    if(lua.camera3d.connected) require(lua.providerState["world_basis"].dump()==lua.camera3d.basis.dump(),"C6 focus world basis changed");
    auto legal=(decltype(&civ5core_legal_commands))GetProcAddress(GetModuleHandleA("civ5core64.dll"),"civ5core_legal_commands");
    require(legal!=NULL,"C6 surface live legal reader missing");const char *text=legal(lua.coreHandle);require(text!=NULL,"C6 surface live legal unavailable");
    guard(binding,parseJson(text),lua.providerState,lua.effects,!lua.pending.empty());
    require(lua.providerState["c6k_height"].dump()==binding.dump(),"C6 surface binding changed");
    J viewer=svRoot(lua,"local p=Game.GetActivePlayer(); return {player=p,team=Players[p]:GetTeam(),blocker=Players[p]:GetEndTurnBlockingType()}");
    require(viewer["player"].num(-1)==0 && viewer["team"].num(-1)==0 && viewer["blocker"].num(-1)==2,"C6 surface viewer/production changed");
    text=legal(lua.coreHandle);require(text!=NULL,"C6 surface live legal unavailable after viewer read");
    guard(binding,parseJson(text),lua.providerState,lua.effects,!lua.pending.empty());
}
void C6Surface::draw(Renderer &renderer,LuaHost &lua) {
    require(renderer.width==1914 && renderer.height==1051 && renderer.scale==1,"C6 surface viewport changed");
    validate(lua);
    const J &shared=lua.providerState["world_anchor_3d_projection"];
    if(lua.camera3d.connected) {
        require(lua.camera3d.binding.dump()==binding.dump() && lua.camera3d.current.dump()==shared.dump(),"C6 surface shared camera/binding changed");
        require(shared["viewport"].dump()=="[1914,1051]" && shared["projection"].dump()==lua.camera3d.initial["projection"].dump(),
            "C6 focus does not qualify viewport/projection changes");
    } else require(shared.dump()==projection.dump(),"C6 surface disconnected camera changed");
    float matrices[32];for(int m=0;m<2;++m) for(int r=0;r<4;++r) for(int c=0;c<4;++c)
        matrices[16*m+4*r+c]=(float)shared[m ? "projection" : "view"][r][c].num();
    if(shared.dump()!=projection.dump()) { renderer.context->UpdateSubresource(camera,0,NULL,matrices,0,0);projection=shared; }
    renderer.context->CopyResource(cameraReadback,camera);D3D11_MAPPED_SUBRESOURCE mapped;
    hr(renderer.context->Map(cameraReadback,0,D3D11_MAP_READ,0,&mapped),"camera readback map");
    bool equal=memcmp(mapped.pData,matrices,sizeof(matrices))==0;
    Bytes actual((Byte*)mapped.pData,(Byte*)mapped.pData+sizeof(matrices));renderer.context->Unmap(cameraReadback,0);
    require(equal,"C6 GPU and shared camera matrix mismatch");
    report["camera_generation"]=lua.camera3d.generation;report["camera_buffer_sha256"]=hash(actual);report["current_camera"]=shared;
    SavedState saved(renderer.context);ID3D11DeviceContext *c=renderer.context;
    D3D11_VIEWPORT viewport={0,0,1914,1051,0,1};UINT stride=sizeof(Vertex),offset=0;
    c->OMSetRenderTargets(1,&renderer.target,depth);c->OMSetDepthStencilState(NULL,0);c->OMSetBlendState(NULL,NULL,0xffffffff);
    c->ClearDepthStencilView(depth,D3D11_CLEAR_DEPTH,1,0);c->RSSetViewports(1,&viewport);c->RSSetState(raster);
    c->IASetInputLayout(layout);c->IASetVertexBuffers(0,1,&vertices,&stride,&offset);c->IASetIndexBuffer(NULL,DXGI_FORMAT_UNKNOWN,0);c->IASetPrimitiveTopology(D3D11_PRIMITIVE_TOPOLOGY_TRIANGLELIST);
    c->VSSetShader(vs,NULL,0);c->PSSetShader(ps,NULL,0);c->VSSetConstantBuffers(0,1,&camera);if(count) c->Draw(count,0);
    saved.restore();SavedState restored(c);require(restored.matches(saved),"C6 surface HUD GPU state restoration failed");
}
void c6SurfaceSelfTest() {
    CubeMap map;
    J legal=parseJson("{\"phase\":\"human_active\",\"turn\":129,\"player\":0,\"next_sequence\":4}"),binding=J::object(),state=J::object(),effects=J::object();
    binding["status"]="MEASURED-SNAPSHOT";binding["legal"]=legal;guard(binding,legal,state,effects,false);
    for(int i=0;i<11;++i) {
        J l=legal,s=state,e=effects;
        if(i==0) l["turn"]=130;if(i==1) l["player"]=1;if(i==2) l["phase"]="diplomacy";if(i==3) l["next_sequence"]=5;
        if(i==4) s["command_inflight"]=true;if(i==5) s["command_input"]=J::object();if(i==6) { e["cl5_commands"]=J::array();e["cl5_commands"].add("submitted"); }
        if(i==8) s["m3_response_inflight"]=true;if(i==9) s["m3_choice_inflight"]=true;if(i==10) s["m3_pending"]=true;
        bool rejected=false;try { guard(binding,l,s,e,i==7); } catch(const std::exception &) { rejected=true; }require(rejected,"C6 phase/queue refusal test");
    }
    // Check classifier cells directly in cube space, including negative cells and ties.
    for(int q=-2;q<=2;++q) for(int r=-2;r<=2;++r) {
        J cell=numbers(q,r,-q-r);
        for(int k=0;k<3;++k) for(int sign=-1;sign<=1;sign+=2) {
            J p=cell;p[k]=p[k].num()+sign*(.5-inset);p[(k+1)%3]=p[(k+1)%3].num()-sign*(.5-inset);
            require(c6RoundCube(p).dump()==cell.dump(),"C6 six inset sides classify inside");
            p=cell;p[k]=p[k].num()+sign*(.5+inset);p[(k+1)%3]=p[(k+1)%3].num()-sign*(.5+inset);
            require(c6RoundCube(p).dump()!=cell.dump(),"C6 six outer sides classify outside");
        }
        for(int k=0;k<3;++k) for(int sign=-1;sign<=1;sign+=2) {
            J p=cell;for(int j=0;j<3;++j) p[j]=p[j].num()+sign*(j==k ? 2. : -1.)*(1-inset)/3;
            require(c6RoundCube(p).dump()==cell.dump(),"C6 inset triple junction");
        }
    }
    require(c6RoundCube(numbers(.5,-.5,0)).dump()==numbers(1,-1,0).dump(),"C6 positive half tie");
    require(c6RoundCube(numbers(-.5,.5,0)).dump()==numbers(-1,1,0).dump(),"C6 negative half tie");
    // One large planar triangle crosses several actual cells in the declared patch.
    Polygon triangle;Point a={-1300,-1600,10},b={-1100,-1600,30},c={-1300,-1400,50};triangle.push_back(a);triangle.push_back(b);triangle.push_back(c);
    std::vector<Vertex> empty,all,mixed;std::string mask(19588,'0');appendClipped(triangle,map,mask,empty);require(empty.empty(),"C6 empty mask geometry");
    appendClipped(triangle,map,std::string(19588,'1'),all);require(!all.empty(),"C6 all-visible interior geometry");
    for(size_t i=0;i<mask.size();++i) if(i%2==0) mask[i]='1';appendClipped(triangle,map,mask,mixed);require(!mixed.empty() && mixed.size()<all.size(),"C6 mixed mask clipping");
    double clippedArea=0;
    for(size_t i=0;i<mixed.size();i+=3) {
        Point p[3];for(int j=0;j<3;++j) { Vertex v=mixed[i+j];p[j].x=v.x;p[j].y=v.y;p[j].z=v.z;require(fabs(v.z-(10+.1*(v.x+1300)+.2*(v.y+1600)))<.0001,"C6 original triangle plane preservation"); }
        clippedArea+=fabs(area(p[0],p[1],p[2]));
        for(int u=0;u<=8;++u) for(int v=0;v<=8-u;++v) {
            Point t={(u*p[0].x+v*p[1].x+(8-u-v)*p[2].x)/8,(u*p[0].y+v*p[1].y+(8-u-v)*p[2].y)/8,0};
            J grid=c6Grid(c6RoundCube(c6WorldCube(map.basis,numbers(t.x,t.y))));int x=(int)grid[0].num(),y=(int)grid[1].num();
            require(x>=0 && x<166 && y>=0 && y<118 && mask[y*166+x]=='1',"C6 mixed mask no hidden coverage");
        }
    }
    require(clippedArea>0 && clippedArea<fabs(area(a,b,c)),"C6 clipped area conservation");
    // A triangle strictly inside one cell must retain its area and original plane.
    J centre=c6Cube(66,30),xy=c6WorldXY(map.basis,centre);Polygon inside;
    Point p0={xy[0].num(),xy[1].num(),3},p1={p0.x+1,p0.y,4},p2={p0.x,p0.y+1,5};inside.push_back(p0);inside.push_back(p1);inside.push_back(p2);
    Polygon unchanged=clip(inside,map,centre);require(unchanged.size()==3 && fabs(area(unchanged[0],unchanged[1],unchanged[2])-.5)<1e-12,"C6 interior area preservation");
    require(gridColumns==398 && gridRows==237 && 2*(gridColumns-1)*(gridRows-1)==187384 &&
        rasterX0%8==7 && rasterX1%8==7 && rasterY0%8==0 && rasterY1%8==0,"C6 expanded rectangle preserves source lattice");
    auto cellTriangle=[&](int x,int y) {
        J centreXY=c6WorldXY(map.basis,c6Cube(x,y));Polygon p;
        Point a={centreXY[0].num(),centreXY[1].num(),3},b={a.x+1,a.y,4},c={a.x,a.y+1,5};
        p.push_back(a);p.push_back(b);p.push_back(c);return p;
    };
    Polygon expanded=cellTriangle(25,20);std::vector<Vertex> expandedMesh;
    appendClipped(expanded,map,std::string(19588,'1'),expandedMesh);
    require(expandedMesh.size()==3 && fabs(expandedMesh[0].x)>1378 && fabs(expandedMesh[0].y)>1664,
        "C6 expanded-domain triangle passes both enlarged XY certificates");
    for(int axis=0;axis<2;++axis) {
        std::vector<Vertex> refused;bool bounded=false;
        try {appendClipped(cellTriangle(axis==0 ? 22 : 25,axis==0 ? 20 : 13),map,std::string(19588,'1'),refused);}
        catch(const std::exception &e) {bounded=std::string(e.what())=="C6 bounded clipped vertex";}
        require(bounded && refused.empty(),"C6 XY limits still refuse beyond the expanded domain");
    }
    {
        std::vector<Vertex> capped(vertexLimit-1);bool bounded=false;
        try {appendClipped(expanded,map,std::string(19588,'1'),capped);}
        catch(const std::exception &e) {bounded=std::string(e.what())=="C6 bounded clipped mesh size";}
        require(bounded && capped.size()==vertexLimit-1,"C6 output cap refuses before adding an overflowing triangle");
    }
    std::map<std::string,std::string> args;args["--c6-surface-snapshot"]="fixture";args["--m2"]="1";args["--m2-resume"]="1";
    J profile=J::object();profile["launcher_settings"]["launcher"]["scale"]="1";c6SurfaceOptions(args,profile,Vec(1914,1051));
    const char *bad[]={"--m3","--m4","--sv","--play","--core-only","--cl5-command-check","--sv-camera"};
    for(size_t i=0;i<sizeof(bad)/sizeof(*bad);++i) {
        args[bad[i]]="1";bool rejected=false;try { c6SurfaceOptions(args,profile,Vec(1914,1051)); } catch(const std::exception &) { rejected=true; }args.erase(bad[i]);require(rejected,"C6 incompatible mode refusal");
    }
    bool rejected=false;try { c6SurfaceOptions(args,profile,Vec(1920,1080)); } catch(const std::exception &) { rejected=true; }require(rejected,"C6 wrong viewport refusal");
    profile["launcher_settings"]["launcher"]["scale"]="2";rejected=false;try { c6SurfaceOptions(args,profile,Vec(1914,1051)); } catch(const std::exception &) { rejected=true; }require(rejected,"C6 wrong scale refusal");
}
}
