#include "play3d.h"
#include "c6_world.h"
#include "lua_host.h"
#include "sv_gate.h"
#include "sv.h"
#include <d3dcommon.h>
#include <float.h>
namespace c3 {
namespace {
Play3D *active=NULL;
template<class T> void release(T *&p) { if(p) { p->Release();p=NULL; } }
void hr(HRESULT h,const char *what) { require(SUCCEEDED(h),std::string("Play3D ")+what); }
const int corners[6][3]={{2,-1,-1},{1,1,-2},{-1,2,-1},{-2,1,1},{-1,-1,2},{1,-2,1}};
const char *materials[]={"TERRAIN_GRASS","TERRAIN_PLAINS","TERRAIN_DESERT","TERRAIN_TUNDRA","TERRAIN_SNOW","TERRAIN_COAST","TERRAIN_OCEAN"};
const Byte colors[10][3]={{83,126,60},{159,151,77},{199,171,111},{113,128,117},{218,228,229},{51,133,155},{30,77,122},{124,122,113},{37,44,54},{18,24,33}};
J matrix() {J m=J::array();for(int r=0;r<4;++r) m.add(numbers(r==0?1:0,r==1?1:0,r==2?1:0,r==3?1:0));return m;}
Play3DVertex vertex(double x,double y,double z,int material,double u,double v,double shade) {
    Play3DVertex p={(float)x,(float)y,(float)z,(float)((material*32+1+u*29)/320.),(float)((1+v*29)/32.),(float)shade};return p;
}
double cornerHeight(const std::vector<double> &heights,int w,int h,int x,int y,int corner) {
    const int neighbors[6][2]={{1,0},{0,1},{-1,1},{-1,0},{0,-1},{1,-1}};
    double sum=heights[size_t(y)*w+x];if(sum==0) return 0;int count=1,q=x-y/2;
    for(int side=0;side<2;++side) {
        const int *offset=neighbors[(corner+5+side)%6];
        int ny=y+offset[1],nx=q+offset[0]+(int)floor(ny/2.);
        // One canonical image: missing physical edge cells never sample the opposite X-wrap edge.
        if(nx<0 || nx>=w || ny<0 || ny>=h) continue;
        double z=heights[size_t(ny)*w+nx];if(z==0) return 0;sum+=z;++count;
    }
    return sum/count;
}
double terrainShade(const Play3DVertex &a,const Play3DVertex &b,const Play3DVertex &c) {
    double ux=b.x-a.x,uy=b.y-a.y,uz=b.z-a.z,vx=c.x-a.x,vy=c.y-a.y,vz=c.z-a.z;
    double nx=uy*vz-uz*vy,ny=uz*vx-ux*vz,nz=ux*vy-uy*vx;
    if(nz<0) {nx=-nx;ny=-ny;nz=-nz;}
    double length=sqrt(nx*nx+ny*ny+nz*nz);
    require(length>0,"Play3D nondegenerate terrain facet");
    return .55+.55*std::max(0.,(-.4*nx-.45*ny+.8*nz)/(length*sqrt(1.0025)));
}
bool barycentric(Vec p,Vec a,Vec b,Vec c,double &u,double &v) {
    double d=(b.y-c.y)*(a.x-c.x)+(c.x-b.x)*(a.y-c.y);if(fabs(d)<1e-9) return false;
    u=((b.y-c.y)*(p.x-c.x)+(c.x-b.x)*(p.y-c.y))/d;
    v=((c.y-a.y)*(p.x-c.x)+(a.x-c.x)*(p.y-c.y))/d;
    return u>=-1e-7 && v>=-1e-7 && u+v<=1+1e-7;
}
double terrainHeight(const std::vector<Play3DVertex> &mesh,size_t first,Vec point) {
    for(size_t i=first;i<first+18;i+=3) {
        const Play3DVertex &a=mesh[i],&b=mesh[i+1],&c=mesh[i+2];double u,v;
        if(barycentric(point,Vec(a.x,a.y),Vec(b.x,b.y),Vec(c.x,c.y),u,v)) return u*a.z+v*b.z+(1-u-v)*c.z;
    }
    return 0;
}
void quad(std::vector<Play3DVertex> &mesh,Play3DVertex a,Play3DVertex b,Play3DVertex c,Play3DVertex d) {
    mesh.push_back(a);mesh.push_back(b);mesh.push_back(c);mesh.push_back(a);mesh.push_back(c);mesh.push_back(d);
}
Play3DVertex townVertex(double x,double y,double localX,double localY,double angle,double z,int material,double shade) {
    return vertex(x+localX*cos(angle)-localY*sin(angle),y+localX*sin(angle)+localY*cos(angle),z,material,.5,.5,shade);
}
void townBuilding(std::vector<Play3DVertex> &mesh,size_t terrain,double x,double y,double angle,double width,double length,double wall,double roof,bool civic) {
    const double dx[4]={-1,1,1,-1},dy[4]={-1,-1,1,1};
    Play3DVertex feet[4],eaves[4];double base=0;
    for(int k=0;k<4;++k) {
        feet[k]=townVertex(x,y,dx[k]*width*.5,dy[k]*length*.5,angle,0,4,1);
        double z=terrainHeight(mesh,terrain,Vec(feet[k].x,feet[k].y));feet[k].z=(float)z;base=std::max(base,z);
    }
    // Level eaves above the highest footprint corner; each wall foot follows the actual terrain.
    for(int k=0;k<4;++k) eaves[k]=vertex(feet[k].x,feet[k].y,base+wall,4,.5,.5,1);
    for(int k=0;k<4;++k) {
        int next=(k+1)%4;double shade=k==0?.88:k==1?.68:k==2?.75:1.02;
        Play3DVertex a=feet[k],b=feet[next],c=eaves[next],d=eaves[k];a.shade=b.shade=c.shade=d.shade=(float)shade;
        quad(mesh,a,b,c,d);
    }
    Play3DVertex front=townVertex(x,y,0,-length*.5,angle,base+wall+roof,4,.88),back=townVertex(x,y,0,length*.5,angle,base+wall+roof,4,.75);
    mesh.push_back(eaves[0]);mesh.push_back(eaves[1]);mesh.push_back(front);
    mesh.push_back(eaves[2]);mesh.push_back(eaves[3]);mesh.push_back(back);
    // Two planar roof slopes share a real ridge, with warm existing desert material and directional light.
    for(int side=0;side<2;++side) {
        Play3DVertex a=eaves[side?1:0],b=eaves[side?2:3],c=back,d=front;
        double shade=side?.62:1.12;
        a=vertex(a.x,a.y,a.z,2,.5,.5,shade);b=vertex(b.x,b.y,b.z,2,.5,.5,shade);
        c=vertex(c.x,c.y,c.z,2,.5,.5,shade);d=vertex(d.x,d.y,d.z,2,.5,.5,shade);quad(mesh,a,b,c,d);
    }
    if(civic) quad(mesh,townVertex(x,y,-1.6,-length*.5-.05,angle,base+.2,8,.6),
        townVertex(x,y,1.6,-length*.5-.05,angle,base+.2,8,.6),townVertex(x,y,1.6,-length*.5-.05,angle,base+6,8,.6),
        townVertex(x,y,-1.6,-length*.5-.05,angle,base+6,8,.6));
}
bool unitType(const J &unit,const J &types,const char *name) {
    if(unit["type"].type==J::String) return unit["type"].str()==name;
    const J &id=types[name];
    return unit["type"].type==J::Number && id.type==J::Number && id.num()>=0 && id.num()==unit["type"].num();
}
// Small authored solids share the existing atlas. Ground-contact bottoms conform to the terrain facets.
void unitBlock(std::vector<Play3DVertex> &mesh,size_t terrain,double x,double y,double base,
    double lx,double ly,double bottom,double width,double depth,double height,int material,bool grounded=false,double taper=1) {
    const double dx[4]={-1,1,1,-1},dy[4]={-1,-1,1,1};Play3DVertex foot[4],top[4];double high=base;
    for(int k=0;k<4;++k) {
        foot[k]=townVertex(x,y,lx+dx[k]*width*.5,ly+dy[k]*depth*.5,.2,base+bottom,material,1);
        if(grounded) {foot[k].z=(float)terrainHeight(mesh,terrain,Vec(foot[k].x,foot[k].y));high=std::max(high,(double)foot[k].z);}
    }
    for(int k=0;k<4;++k) top[k]=townVertex(x,y,lx+dx[k]*width*.5*taper,ly+dy[k]*depth*.5*taper,.2,high+bottom+height,material,1);
    for(int k=0;k<4;++k) {
        int next=(k+1)%4;float shade=k==0?1.08f:k==1?.65f:k==2?.78f:.94f;
        Play3DVertex a=foot[k],b=foot[next],c=top[next],d=top[k];a.shade=b.shade=c.shade=d.shade=shade;quad(mesh,a,b,c,d);
    }
    quad(mesh,top[0],top[1],top[2],top[3]);
}
void unitFigure(std::vector<Play3DVertex> &mesh,size_t terrain,double x,double y,bool scout) {
    double base=terrainHeight(mesh,terrain,Vec(x,y));
    // Feet are first in each figure so both production and CPU fixtures can check the relief contact.
    for(int side=-1;side<=1;side+=2) unitBlock(mesh,terrain,x,y,base,side*2.1,0,0,2.8,3.7,10,8,true);
    unitBlock(mesh,terrain,x,y,base,0,0,9,8,4.6,10,scout?0:2,false,.72);
    unitBlock(mesh,terrain,x,y,base,0,0,19,4.4,4.1,5,2);
    for(int side=-1;side<=1;side+=2) unitBlock(mesh,terrain,x,y,base,side*4.6,0,11,2.6,3.1,8,2);
    if(scout) {
        // The hood, trailing cloak, pack and long walking staff distinguish the reconnaissance silhouette.
        unitBlock(mesh,terrain,x,y,base,0,.7,22,5.6,5.5,4,0,false,.65);
        unitBlock(mesh,terrain,x,y,base,0,2.4,7,8.8,1.6,14,3,false,.58);
        unitBlock(mesh,terrain,x,y,base,0,4.1,11,5.3,3.3,7,8);
        unitBlock(mesh,terrain,x,y,base,6.3,-.5,0,1.3,1.3,30,1,true);
    } else {
        unitBlock(mesh,terrain,x,y,base,0,0,24,5.4,4.8,2.5,8,false,.8);
        unitBlock(mesh,terrain,x,y,base,6,-.2,10,1.5,1.5,17,1);
        unitBlock(mesh,terrain,x,y,base,6,-.2,24,4,3.4,5.5,7,false,1.25);
        // A convex eight-sided shield has a broad face and a lit boss rather than a flat icon.
        for(int k=0;k<8;++k) {
            double a=k*.7853981633974483,b=(k+1)*.7853981633974483;
            mesh.push_back(townVertex(x,y,-5,-4.8,.2,base+14,7,1.4));
            mesh.push_back(townVertex(x,y,-5+cos(a)*4.7,-3.4,.2,base+14+sin(a)*5.5,7,.78));
            mesh.push_back(townVertex(x,y,-5+cos(b)*4.7,-3.4,.2,base+14+sin(b)*5.5,7,.78));
        }
    }
}
void unitFallback(std::vector<Play3DVertex> &mesh,size_t terrain,double x,double y,bool compact) {
    double base=terrainHeight(mesh,terrain,Vec(x,y));
    if(compact) {
        mesh.push_back(townVertex(x,y,-.8,0,.2,base,1,.8));mesh.push_back(townVertex(x,y,.8,0,.2,base,1,.8));
        mesh.push_back(townVertex(x,y,0,0,.2,base+19,1,1));
    } else {
        unitBlock(mesh,terrain,x,y,base,0,0,0,7,6,3,8,true,.7);
        unitBlock(mesh,terrain,x,y,base,0,0,2,1.5,1.5,17,1);
    }
    Play3DVertex a=townVertex(x,y,0,0,.2,base+19,4,1),b=townVertex(x,y,7,0,.2,base+16,4,.8),
        c=townVertex(x,y,0,0,.2,base+12,4,.9);mesh.push_back(a);mesh.push_back(b);mesh.push_back(c);
}
#ifndef CIV5_TERRAIN_PREVIEW
void resourceEvent(LuaHost &host,const char *name,const J &args) {
    size_t first=host.calls.a.size();host.dispatchEvent(name,args);
    for(size_t i=first;i<host.calls.a.size();++i) if(host.calls[i]["event"].str()==name)
        require(host.calls[i]["completed"].boolean(),"Play3D resource callback failed: "+host.calls[i]["diagnostic"].str());
}
void resourceNodes(Node *node,std::set<Node *> &live) {
    if(!node || !node->alive) return;
    if(node->type=="WorldAnchor" && node->owner && basename(node->owner->source)=="resourceiconmanager.xml") live.insert(node);
    for(size_t i=0;i<node->children.size();++i) resourceNodes(node->children[i],live);
    for(size_t i=0;i<node->chrome.size();++i) resourceNodes(node->chrome[i],live);
}
#endif
// Restore every D3D slot this pass changes, including shader class instances.
struct Saved {
    ID3D11DeviceContext *c;ID3D11RenderTargetView *targets[8];ID3D11DepthStencilView *depth;
    ID3D11DepthStencilState *ds;UINT stencil;ID3D11BlendState *blend;FLOAT factors[4];UINT mask;
    ID3D11RasterizerState *rs;ID3D11InputLayout *layout;ID3D11Buffer *vb,*cb;UINT stride,offset;
    D3D11_PRIMITIVE_TOPOLOGY topology;ID3D11VertexShader *vs;ID3D11PixelShader *ps;
    ID3D11ClassInstance *vc[256],*pc[256];UINT nv,np;ID3D11ShaderResourceView *tex;ID3D11SamplerState *sampler;
    explicit Saved(ID3D11DeviceContext *context):c(context),nv(256),np(256) {
        c->OMGetRenderTargets(8,targets,&depth);c->OMGetDepthStencilState(&ds,&stencil);c->OMGetBlendState(&blend,factors,&mask);
        c->RSGetState(&rs);c->IAGetInputLayout(&layout);c->IAGetVertexBuffers(0,1,&vb,&stride,&offset);
        c->IAGetPrimitiveTopology(&topology);c->VSGetConstantBuffers(0,1,&cb);c->VSGetShader(&vs,vc,&nv);c->PSGetShader(&ps,pc,&np);
        c->PSGetShaderResources(0,1,&tex);c->PSGetSamplers(0,1,&sampler);
    }
    ~Saved() {
        c->OMSetRenderTargets(8,targets,depth);c->OMSetDepthStencilState(ds,stencil);c->OMSetBlendState(blend,factors,mask);
        c->RSSetState(rs);c->IASetInputLayout(layout);c->IASetVertexBuffers(0,1,&vb,&stride,&offset);c->IASetPrimitiveTopology(topology);
        c->VSSetConstantBuffers(0,1,&cb);c->VSSetShader(vs,vc,nv);c->PSSetShader(ps,pc,np);c->PSSetShaderResources(0,1,&tex);c->PSSetSamplers(0,1,&sampler);
        for(int i=0;i<8;++i) release(targets[i]);release(depth);release(ds);release(blend);release(rs);release(layout);release(vb);release(cb);release(vs);release(ps);release(tex);release(sampler);
        for(UINT i=0;i<nv;++i) release(vc[i]);for(UINT i=0;i<np;++i) release(pc[i]);
    }
};
}
Play3D *play3d() {return active;}
double play3dInitialZoom(double viewportHeight) {
    require(_finite(viewportHeight) && viewportHeight>0,"Play3D initial viewport height");
    return std::max(.375,std::min(6.,1.5*viewportHeight/1080.));
}
Play3D::Play3D():vs(NULL),ps(NULL),layout(NULL),vertices(NULL),constants(NULL),texture(NULL),sampler(NULL),depth(NULL),raster(NULL),
    dirty(false),resourcesDirty(false),resourcesRebuild(false),resourceUIReady(false),resourcesSyncing(false),gridVisible(false),terrainCount(0),gridStart(0),lastTime(0),zoom(1.5),ready(false) {require(!active,"one Play3D session");active=this;}
Play3D::~Play3D() {active=NULL;release(vs);release(ps);release(layout);release(vertices);release(constants);release(texture);release(sampler);release(depth);release(raster);}
void Play3D::initialize(Renderer &r) {
    viewport=Vec(r.width,r.height);
    zoom=play3dInitialZoom(viewport.y);cameraUpdate();
    report["initial_zoom"]=zoom;report["initial_viewport"]=viewport.json();
    wchar_t system[MAX_PATH];require(GetSystemDirectoryW(system,MAX_PATH)>0,"Play3D compiler directory");
    HMODULE module=LoadLibraryW((std::wstring(system)+L"\\d3dcompiler_47.dll").c_str());require(module!=NULL,"Play3D shader compiler");
    typedef HRESULT(WINAPI *Compile)(LPCVOID,SIZE_T,LPCSTR,const D3D10_SHADER_MACRO*,ID3D10Include*,LPCSTR,LPCSTR,UINT,UINT,ID3D10Blob**,ID3D10Blob**);
    Compile compile=(Compile)GetProcAddress(module,"D3DCompile");
    const char *shader="cbuffer C:register(b0){row_major float4x4 view;row_major float4x4 projection;} "
        "struct V{float3 p:POSITION;float2 uv:TEXCOORD0;float shade:TEXCOORD1;};struct P{float4 p:SV_POSITION;float2 uv:TEXCOORD0;float shade:TEXCOORD1;float2 ground:TEXCOORD2;};"
        "P vertex(V i){P o;o.p=mul(mul(float4(i.p,1),view),projection);o.uv=i.uv;o.shade=i.shade;o.ground=i.p.xy;return o;}"
        "Texture2D atlas:register(t0);SamplerState texSampler:register(s0);float4 pixel(P p):SV_TARGET{float2 uv=p.uv;"
        "if(uv.x>=.5 && uv.x<.7) uv=(float2(floor(uv.x*10)*32+1,1)+frac(p.ground/128)*29)/float2(320,32);"
        "return float4(atlas.Sample(texSampler,uv).rgb*p.shade,1);}";
    try {
        require(compile!=NULL,"Play3D compiler export");
        for(int i=0;i<2;++i) {
            svDiskGate("Play3D shader");memoryGate("Play3D shader");ID3D10Blob *code=NULL,*errors=NULL;
            HRESULT h=compile(shader,strlen(shader),"client-owned-play3d",NULL,NULL,i?"pixel":"vertex",i?"ps_5_0":"vs_5_0",1<<11,0,&code,&errors);
            if(FAILED(h) && errors) fprintf(stderr,"%s\n",(char*)errors->GetBufferPointer());release(errors);
            if(FAILED(h)) {release(code);hr(h,"compile");}
            if(i) h=r.device->CreatePixelShader(code->GetBufferPointer(),code->GetBufferSize(),NULL,&ps);
            else {
                h=r.device->CreateVertexShader(code->GetBufferPointer(),code->GetBufferSize(),NULL,&vs);
                D3D11_INPUT_ELEMENT_DESC e[]={{"POSITION",0,DXGI_FORMAT_R32G32B32_FLOAT,0,0,D3D11_INPUT_PER_VERTEX_DATA,0},
                    {"TEXCOORD",0,DXGI_FORMAT_R32G32_FLOAT,0,12,D3D11_INPUT_PER_VERTEX_DATA,0},{"TEXCOORD",1,DXGI_FORMAT_R32_FLOAT,0,20,D3D11_INPUT_PER_VERTEX_DATA,0}};
                if(SUCCEEDED(h)) h=r.device->CreateInputLayout(e,3,code->GetBufferPointer(),code->GetBufferSize(),&layout);
            }
            release(code);hr(h,"shader creation");
        }
    } catch(...) {FreeLibrary(module);throw;}FreeLibrary(module);
    Bytes pixels(320*32*4);
    for(unsigned y=0;y<32;++y) for(unsigned x=0;x<320;++x) {
        unsigned m=x/32,noise=(x*37+y*53+(x*y*7))%19;double grain=.90+noise*.01;
        if(m==5 || m==6) {
            // Periodic low-contrast patches, sampled in world XY rather than restarting at every hex.
            double u=6.283185307179586*((x%32)+.5-1)/29.,v=6.283185307179586*(y+.5-1)/29.;
            grain=.98+.009*cos(u)*cos(v)+.006*cos(2*u+v)+.005*sin(u-2*v);
        }
        for(int c=0;c<3;++c) pixels[(y*320+x)*4+c]=(Byte)std::min(255.,colors[m][c]*grain);
        pixels[(y*320+x)*4+3]=255;
    }
    D3D11_TEXTURE2D_DESC td={};td.Width=320;td.Height=32;td.MipLevels=td.ArraySize=1;td.Format=DXGI_FORMAT_R8G8B8A8_UNORM;
    td.SampleDesc.Count=1;td.Usage=D3D11_USAGE_IMMUTABLE;td.BindFlags=D3D11_BIND_SHADER_RESOURCE;
    D3D11_SUBRESOURCE_DATA data={};data.pSysMem=&pixels[0];data.SysMemPitch=320*4;ID3D11Texture2D *tex=NULL;
    hr(r.device->CreateTexture2D(&td,&data,&tex),"texture");HRESULT h=r.device->CreateShaderResourceView(tex,NULL,&texture);release(tex);hr(h,"texture view");
    td.Width=r.width;td.Height=r.height;td.Format=DXGI_FORMAT_D24_UNORM_S8_UINT;td.Usage=D3D11_USAGE_DEFAULT;td.BindFlags=D3D11_BIND_DEPTH_STENCIL;
    hr(r.device->CreateTexture2D(&td,NULL,&tex),"depth");h=r.device->CreateDepthStencilView(tex,NULL,&depth);release(tex);hr(h,"depth view");
    D3D11_SAMPLER_DESC sd={};sd.Filter=D3D11_FILTER_MIN_MAG_MIP_LINEAR;sd.AddressU=sd.AddressV=sd.AddressW=D3D11_TEXTURE_ADDRESS_CLAMP;sd.MaxLOD=FLT_MAX;
    hr(r.device->CreateSamplerState(&sd,&sampler),"sampler");D3D11_RASTERIZER_DESC rd={};rd.FillMode=D3D11_FILL_SOLID;rd.CullMode=D3D11_CULL_NONE;rd.DepthClipEnable=TRUE;
    hr(r.device->CreateRasterizerState(&rd,&raster),"raster");D3D11_BUFFER_DESC bd={};bd.ByteWidth=32*sizeof(float);bd.BindFlags=D3D11_BIND_CONSTANT_BUFFER;bd.Usage=D3D11_USAGE_DEFAULT;
    hr(r.device->CreateBuffer(&bd,NULL,&constants),"camera buffer");report["texture_sha256"]=hash(pixels);
    report["style"]="client-owned faceted relief and procedural texture atlas; no native height/material claim";
}
void Play3D::cameraUpdate() {
    require(viewport.x>0 && viewport.y>0 && zoom>0,"Play3D camera dimensions");
    J view=matrix(),projection=matrix();
    // A tilted orthographic camera: world Y and height both affect screen Y and depth.
    view[1][1]=.8;view[2][1]=.6;view[1][2]=.6;view[2][2]=-.8;
    view[3][0]=-focus.x;view[3][1]=-.8*focus.y;view[3][2]=32768.-.6*focus.y;
    projection[0][0]=2*zoom/viewport.x;projection[1][1]=2*zoom/viewport.y;projection[2][2]=1./65536.;
    // GPU receives float32; CPU projection/picking consumes exactly these same values.
    for(int r=0;r<4;++r) for(int c=0;c<4;++c) {view[r][c]=(float)view[r][c].num();projection[r][c]=(float)projection[r][c].num();}
    camera["view"]=view;camera["projection"]=projection;camera["viewport"]=viewport.json();camera["extents"]=numbers(0,0,0,0);
    camera["copy_translations"]=J::array();camera["copy_translations"].add(numbers(0,0,0));camera["render_in_world"]=false;
    camera["generation"]=camera["generation"].num()+1;camera["source"]="client-owned Play3D orthographic camera";
    // A 128-unit yield atlas cell spans 20 world units; four overlapped cells fit one 64-unit hex.
    camera["scaled_anchor_pixels_per_ui_unit"]=zoom*20./128.;
}
J Play3D::hudViewport() const {
    const J &v=camera["view"],&p=camera["projection"];
    // One hex of UI preload, plus the full authored 0..64 terrain height range; no hidden samples.
    double left=-v[3][0].num()-1/p[0][0].num()-64,right=-v[3][0].num()+1/p[0][0].num()+64;
    double bottom=(-1/p[1][1].num()-v[3][1].num()-64-v[2][1].num()*64)/v[1][1].num();
    double top=(1/p[1][1].num()-v[3][1].num()+64)/v[1][1].num();
    J origin=c6WorldXY(basis,c6Cube(0,0)),col=c6WorldXY(basis,c6Cube(1,0)),row=c6WorldXY(basis,c6Cube(0,1));
    double dx=col[0].num()-origin[0].num(),dy=row[1].num()-origin[1].num(),odd=row[0].num()-origin[0].num();
    double first=origin[0].num()+odd*.5;
    // CP rounds these corners to grid coordinates: retain edge cells without wrapping into the opposite image.
    left=std::max(left,first-dx*.125);right=std::min(right,first+(snapshot["width"].num()-1)*dx+dx*.125);
    bottom=std::max(bottom,origin[1].num()-dy*.25);top=std::min(top,origin[1].num()+(snapshot["height"].num()-1)*dy+dy*.25);
    require(right>left && top>bottom,"Play3D HUD viewport intersects canonical map");
    return numbers(left,bottom,right,top);
}
J Play3D::hudCamera(const J &bounds) const {
    // Original CP CameraView consumes x/z and y/z, with extents [-.45,.45] / [-.25,.275].
    double x=.9/(bounds[2].num()-bounds[0].num()),y=.525/(bounds[3].num()-bounds[1].num());
    double scale=1/sqrt(x*y); // Keep its fixed determinant guard stable at every zoom/viewport size.
    J out=matrix();out[0][0]=(float)(x*scale);out[1][1]=(float)(y*scale);
    out[2][1]=(float)(y*scale*camera["view"][2][1].num()/camera["view"][1][1].num());out[2][2]=0;
    out[3][0]=(float)((-.45-x*bounds[0].num())*scale);
    out[3][1]=(float)((-.25-y*bounds[1].num())*scale);out[3][2]=(float)scale;
    return out;
}
J Play3D::hudVisibility(const J &bounds) const {
    J origin=c6WorldXY(basis,c6Cube(0,0)),col=c6WorldXY(basis,c6Cube(1,0)),row=c6WorldXY(basis,c6Cube(0,1)),out=J::array();
    for(int end=0;end<2;++end) {
        int y=(int)floor((bounds[end*2+1].num()-origin[1].num())/(row[1].num()-origin[1].num())+.5);
        double x=(bounds[end*2].num()-origin[0].num()-(y%2?row[0].num()-origin[0].num():0))/(col[0].num()-origin[0].num());
        out.add(std::max(0,std::min((int)snapshot["width"].num()-1,(int)floor(x+.5))));
        out.add(std::max(0,std::min((int)snapshot["height"].num()-1,y)));
    }
    for(int i=0;i<4;++i) out.add(0);return out;
}
void Play3D::clear() {report["ready"]=false;ready=false;mesh.clear();heights.clear();snapshot=J();resources=J::object();terrainCount=gridStart=0;dirty=resourcesDirty=true;}
void Play3D::prepare(const J &plots,const J &worldBasis) {
    bool first=!ready;clear();
    int w=(int)plots["width"].num(),h=(int)plots["height"].num();
    require(w>0 && h>0 && w<=512 && h<=512 && plots["plots"].a.size()==size_t(w)*h,"Play3D bounded complete map");
    require(!plots["wrap_y"].boolean(),"Play3D Y-wrap unsupported");
    basis=worldBasis;snapshot=plots;mesh.reserve(size_t(w)*h*18);heights.resize(size_t(w)*h);
    std::vector<int> terrainMaterials(size_t(w)*h);
    for(size_t i=0;i<plots["plots"].a.size();++i) {
        const J &p=plots["plots"][i];
        require(p["index"].type==J::Number && p["index"].num()==i && p["x"].type==J::Number && p["x"].num()==i%w &&
            p["y"].type==J::Number && p["y"].num()==i/w,"Play3D canonical plot identity");
        require(p["visible"].type==J::Bool && p["revealed"].type==J::Bool && (!p["visible"].boolean() || p["revealed"].boolean()),"Play3D visibility flags");
        bool visible=p["visible"].boolean();int material=p["revealed"].boolean()?8:9;double height=0;
        if(visible) {
            require(p["terrain"].type==J::Number && p["plot_type"].type==J::Number && p["plot_type"].num()>=0 && p["plot_type"].num()<=3 && floor(p["plot_type"].num())==p["plot_type"].num(),"Play3D visible terrain input unavailable");
            material=7;for(int m=0;m<7;++m) if(plots["type_ids"][materials[m]].type==J::Number && plots["type_ids"][materials[m]].num()==p["terrain"].num()) material=m;
            int type=(int)p["plot_type"].num();height=type==0?64:type==1?25:type==2?5:0;
        } else require(!p.has("terrain") && !p.has("plot_type") && !p.has("feature") && !p.has("city") && !p.has("units"),"Play3D hidden current facts refused");
        if(visible && p["resource"].type==J::Number && p["resource"].num()>=0) {
            require(floor(p["resource"].num())==p["resource"].num(),"Play3D integral qualified resource");
            J resource=J::object();resource["x"]=p["x"];resource["y"]=p["y"];resource["type"]=p["resource"];
            resource["improvement"]=p["improvement"];resource["player"]=plots["active_player"];resource["team"]=plots["team"];
            resources[J((int)i).dump()]=resource;
        }
        heights[i]=height;terrainMaterials[i]=material;
    }
    for(size_t i=0;i<plots["plots"].a.size();++i) {
        const J &p=plots["plots"][i];int x=(int)p["x"].num(),y=(int)p["y"].num(),material=terrainMaterials[i];
        J cube=c6Cube(x,y),xy=c6WorldXY(basis,cube);
        Play3DVertex ring[6];
        for(int k=0;k<6;++k) {
            J corner=J::array();for(int axis=0;axis<3;++axis) corner.add((3*cube[axis].num()+corners[k][axis])/3.);
            J at=c6WorldXY(basis,corner);ring[k]=vertex(at[0].num(),at[1].num(),cornerHeight(heights,w,h,x,y,k),material,.5+(at[0].num()-xy[0].num())/80.,.5+(at[1].num()-xy[1].num())/80.,1);
        }
        for(int k=0;k<6;++k) {
            Play3DVertex centre=vertex(xy[0].num(),xy[1].num(),heights[i],material,.5,.5,1),a=ring[k],b=ring[(k+1)%6];
            centre.shade=a.shade=b.shade=(float)(heights[i]>0?terrainShade(centre,a,b):1);
            mesh.push_back(centre);mesh.push_back(a);mesh.push_back(b);
        }
    }
    terrainCount=(unsigned)mesh.size();
    unsigned forestPlots=0;
    const J &forest=plots["type_ids"]["FEATURE_FOREST"];
    for(size_t i=0;i<plots["plots"].a.size();++i) {
        const J &p=plots["plots"][i];
        if(!p["visible"].boolean() || forest.type!=J::Number || forest.num()<0 ||
            p["feature"].type!=J::Number || p["feature"].num()!=forest.num()) continue;
        ++forestPlots;
        J xy=c6WorldXY(basis,c6Cube((int)p["x"].num(),(int)p["y"].num()));
        const double offsets[4][2]={{-12,-8},{10,-10},{13,10},{-10,12}};
        for(int tree=0;tree<(p.has("city")?1:4);++tree) {
            unsigned seed=(unsigned)p["x"].num()*37+(unsigned)p["y"].num()*101+tree*17;
            double size=.85+(seed%7)*.05,rotation=(seed%16)*.392699081698724;
            double x=xy[0].num()+(p.has("city")?-18:offsets[tree][0]+(int)((seed/7)%5)-2);
            double y=xy[1].num()+(p.has("city")?13:offsets[tree][1]+(int)((seed/11)%5)-2);
            if(p.has("city")) size=.65;
            double base=terrainHeight(mesh,i*18,Vec(x,y));
            // Authored angular crowns with a dark lower rim; placement and size depend only on plot identity.
            for(int side=0;side<4;++side) {
                double a=rotation+side*1.5707963267948966,b=rotation+(side+1)*1.5707963267948966;
                double ax=x+cos(a)*1.5,ay=y+sin(a)*1.5,bx=x+cos(b)*1.5,by=y+sin(b)*1.5;
                Play3DVertex footA=vertex(ax,ay,terrainHeight(mesh,i*18,Vec(ax,ay)),1,.5,.5,.48);
                Play3DVertex footB=vertex(bx,by,terrainHeight(mesh,i*18,Vec(bx,by)),1,.5,.5,.48);
                Play3DVertex highA=vertex(ax,ay,base+13*size,1,.5,.5,.6),highB=vertex(bx,by,base+13*size,1,.5,.5,.6);
                mesh.push_back(footA);mesh.push_back(footB);mesh.push_back(highB);
                mesh.push_back(footA);mesh.push_back(highB);mesh.push_back(highA);
            }
            for(int side=0;side<4;++side) {
                double a=rotation+side*1.5707963267948966,b=rotation+(side+1)*1.5707963267948966;
                double light=cos(a-.6),shade=1.3+.45*light;
                Play3DVertex rimA=vertex(x+cos(a)*11*size,y+sin(a)*11*size,base+20*size,0,.5,.5,shade);
                Play3DVertex rimB=vertex(x+cos(b)*11*size,y+sin(b)*11*size,base+20*size,0,.5,.5,shade);
                mesh.push_back(vertex(x,y,base+(30+seed%3)*size,0,.5,.5,shade));mesh.push_back(rimA);mesh.push_back(rimB);
                shade=.45+.15*light;rimA.shade=rimB.shade=(float)shade;
                mesh.push_back(vertex(x,y,base+10*size,0,.5,.5,shade));mesh.push_back(rimB);mesh.push_back(rimA);
            }
        }
    }
    report["forest_plots"]=forestPlots;report["forest_vertices"]=(unsigned)mesh.size()-terrainCount;
    unsigned townStart=(unsigned)mesh.size(),cityPlots=0;
    // Authored settlement silhouettes only; native buildings, era and ownership are not inferred.
    for(size_t i=0;i<plots["plots"].a.size();++i) {
        const J &p=plots["plots"][i];if(!p["visible"].boolean() || !p.has("city")) continue;
        ++cityPlots;J xy=c6WorldXY(basis,c6Cube((int)p["x"].num(),(int)p["y"].num()));double x=xy[0].num(),y=xy[1].num();
        townBuilding(mesh,i*18,x+17,y-10,.55,10,11,19,7,true);
        townBuilding(mesh,i*18,x-14,y-12,-.45,10,11,7,4,false);
        townBuilding(mesh,i*18,x,y-10,.35,8,9,9,4,false);
        townBuilding(mesh,i*18,x-1,y+9,-.35,9,11,7,4,false);
    }
    report["city_plots"]=cityPlots;report["city_vertices"]=(unsigned)mesh.size()-townStart;
    unsigned unitStart=(unsigned)mesh.size(),unitPlots=0,unitCount=0,omittedUnits=0,warriors=0,scouts=0,fallbacks=0,embarked=0,air=0,water=0,budgetFallbacks=0,budgetOmitted=0;
    const size_t meshLimit=size_t(512)*512*282,gridReserve=size_t(w)*h*36;
    require(mesh.size()+gridReserve<=meshLimit,"Play3D terrain, forests and towns fit the existing mesh budget");
    size_t unitBudget=meshLimit-mesh.size()-gridReserve;
    // Original Lua flags remain the interactive UI. These figures consume only the visible snapshot.
    for(size_t i=0;i<plots["plots"].a.size();++i) {
        const J &p=plots["plots"][i];if(!p["visible"].boolean()) continue;
        J xy=c6WorldXY(basis,c6Cube((int)p["x"].num(),(int)p["y"].num()));
        int count=std::min(size_t(3),p["units"].a.size());if(count) ++unitPlots;
        omittedUnits+=(unsigned)p["units"].a.size()-count;
        for(int n=0;n<count;++n) {
            const J &unit=p["units"][n];
            // The original yield glyphs cover a lone field unit at the plot centre; keep accepted city/stack slots.
            double dx=!p.has("city") && count==1?-16:(n-(count-1)*.5)*15;
            double dy=p.has("city")?-22:-5;
            double x=xy[0].num()+dx,y=xy[1].num()+dy;
            bool warrior=unitType(unit,plots["type_ids"],"UNIT_WARRIOR"),scout=unitType(unit,plots["type_ids"],"UNIT_SHOSHONE_PATHFINDER") ||
                unitType(unit,plots["type_ids"],"UNIT_PATHFINDER") || unitType(unit,plots["type_ids"],"UNIT_SCOUT");
            size_t available=unitBudget-(mesh.size()-unitStart);bool compact=available<63;
            if(available<6) {++budgetOmitted;continue;}
            ++unitCount;
            // Older observation exports lack embark/domain flags; a land type on water stays a generic token.
            bool generic=unit["embarked"].boolean() || unit["air"].boolean() || p["plot_type"].num()==3 || (!warrior && !scout);
            if(generic || available<300) {
                unitFallback(mesh,i*18,x,y,compact);++fallbacks;
                if(!generic || compact) ++budgetFallbacks;
                if(unit["embarked"].boolean()) ++embarked;if(unit["air"].boolean()) ++air;
                if(p["plot_type"].num()==3) ++water;
            } else {unitFigure(mesh,i*18,x,y,scout);if(scout) ++scouts;else ++warriors;}
            require(mesh.size()-unitStart<=unitBudget,"Play3D units preserve the existing map mesh budget");
        }
    }
    report["unit_plots"]=unitPlots;report["unit_figures"]=unitCount;report["unit_vertices"]=(unsigned)mesh.size()-unitStart;
    report["unit_warriors"]=warriors;report["unit_scouts"]=scouts;report["unit_fallbacks"]=fallbacks;
    report["unit_embarked_fallbacks"]=embarked;report["unit_air_fallbacks"]=air;report["unit_omitted_by_cap"]=omittedUnits;
    report["unit_water_fallbacks"]=water;
    report["unit_budget_fallbacks"]=budgetFallbacks;report["unit_omitted_by_budget"]=budgetOmitted;
    report["unit_style"]="client-authored Warrior and Scout/Pathfinder solids; generic pennant for other/embarked/air/water; at most three visible units per plot with reported degradation/omission at the existing mesh budget; no native art or animation claim";
    gridStart=(unsigned)mesh.size();
    // Narrow bands follow the terrain facets, using their exact shared hex edges.
    for(size_t i=0;i<plots["plots"].a.size();++i) if(plots["plots"][i]["revealed"].boolean()) {
        for(int k=0;k<6;++k) {
            Play3DVertex centre=mesh[i*18+k*3],a=mesh[i*18+k*3+1],b=mesh[i*18+k*3+2];
            Play3DVertex outerA=vertex(a.x,a.y,a.z+.2,4,.5,.5,.7),outerB=vertex(b.x,b.y,b.z+.2,4,.5,.5,.7);
            Play3DVertex innerA=vertex(a.x+(centre.x-a.x)*.025,a.y+(centre.y-a.y)*.025,a.z+(centre.z-a.z)*.025+.2,4,.5,.5,.7);
            Play3DVertex innerB=vertex(b.x+(centre.x-b.x)*.025,b.y+(centre.y-b.y)*.025,b.z+(centre.z-b.z)*.025+.2,4,.5,.5,.7);
            mesh.push_back(outerA);mesh.push_back(outerB);mesh.push_back(innerA);
            mesh.push_back(innerA);mesh.push_back(outerB);mesh.push_back(innerB);
        }
    }
    require(mesh.size()<=meshLimit,"Play3D prepared mesh stays within the existing GPU vertex bound");
    ready=true;report["ready"]=true;dirty=true;
    if(first) {int x=(int)plots["capital"]["x"].num(w/2),y=(int)plots["capital"]["y"].num(h/2);focusPlot(x,y);} else cameraUpdate();
    report["turn"]=plots["turn"];report["team"]=plots["team"];report["vertices"]=(unsigned)mesh.size();report["terrain_vertices"]=terrainCount;
    report["grid_vertices"]=(unsigned)mesh.size()-gridStart;report["resource_icons"]=(unsigned)resources.o.size();
    report["visibility"]="current visible facts only; hidden/unexplored neutral flat cells; cold hidden terrain not inferred";
}
J Play3D::world(const J &cube) const {
    if(!ready || cube.a.size()!=3) return J();
    for(int i=0;i<3;++i) if(cube[i].type!=J::Number || !_finite(cube[i].num()) || fabs(cube[i].num())>2048) return J();
    J grid=c6Grid(c6RoundCube(cube));int x=(int)grid[0].num(),y=(int)grid[1].num(),w=(int)snapshot["width"].num(),h=(int)snapshot["height"].num();
    if(x<0 || x>=w || y<0 || y>=h) return J();
    J xy=c6WorldXY(basis,cube);double z=terrainHeight(mesh,(size_t(y)*w+x)*18,Vec(xy[0].num(),xy[1].num()));
    return numbers(xy[0].num(),xy[1].num(),z,1);
}
Vec Play3D::screen(int x,int y) const {
    J p=world(c6Cube(x,y));if(p.type==J::Null) return Vec(-1,-1);p.a.resize(3);
    J s=c6Project(p,camera["view"],camera["projection"],camera["viewport"]);return Vec(s[0].num(),s[1].num());
}
J Play3D::pick(Vec pixel) const {
    J out=J::object();out["accepted"]=false;out["raw_plot"]=numbers(-1,-1);out["source"]="Play3D shared-camera terrain triangle intersection";
    if(!ready || pixel.x<0 || pixel.y<0 || pixel.x>=viewport.x || pixel.y>=viewport.y) return out;
    double best=2;int selected=-1;
    // Orthographic projection makes screen barycentrics exactly the ray/triangle intersection.
    const J &v=camera["view"],&p=camera["projection"];
    double tx=v[3][0].num(),ty=v[3][1].num(),tz=v[3][2].num(),yy=v[1][1].num(),zy=v[2][1].num(),yz=v[1][2].num(),zz=v[2][2].num();
    double sx=p[0][0].num(),sy=p[1][1].num(),sz=p[2][2].num();
    for(unsigned i=0;i<terrainCount;i+=3) {
        Vec screenPoints[3];double depths[3];
        for(int k=0;k<3;++k) {const Play3DVertex &a=mesh[i+k];
            screenPoints[k]=Vec(((a.x+tx)*sx+1)*viewport.x*.5,
                (1-(a.y*yy+a.z*zy+ty)*sy)*viewport.y*.5);
            depths[k]=(a.y*yz+a.z*zz+tz)*sz;
        }
        double u,b;if(!barycentric(pixel,screenPoints[0],screenPoints[1],screenPoints[2],u,b)) continue;
        double z=u*depths[0]+b*depths[1]+(1-u-b)*depths[2];if(z>=0 && z<=1 && z<best) {best=z;selected=i/18;}
    }
    if(selected>=0) {const J &plot=snapshot["plots"][selected];out["raw_plot"]=numbers(plot["x"].num(),plot["y"].num());
        out["plot"]=out["raw_plot"];out["accepted"]=true;out["visible"]=plot["visible"];out["depth"]=best;}
    return out;
}
void Play3D::focusPlot(int x,int y) {
    if(!ready) return;int w=(int)snapshot["width"].num(),h=(int)snapshot["height"].num();if(x<0 || x>=w || y<0 || y>=h) return;
    J xy=c6WorldXY(basis,c6Cube(x,y));focus=Vec(xy[0].num(),xy[1].num());cameraUpdate();
}
void Play3D::wheel(int delta) {zoom=std::max(.375,std::min(6.,zoom*(delta>0?1.25:.8)));cameraUpdate();}
#ifndef CIV5_TERRAIN_PREVIEW
void Play3D::rememberAnchor(Node *n) {
    if(creatingResource.type==J::Object && n->owner && basename(n->owner->source)=="resourceiconmanager.xml")
        resourceAnchors[n]=creatingResource;
    else {
        resourceAnchors.erase(n);
        // Original active-player rebuilds bypass our create event; readmit them from the current snapshot.
        if(n->owner && basename(n->owner->source)=="resourceiconmanager.xml") resourcesDirty=resourcesRebuild=true;
    }
    const J &position=n->worldAnchor["world_position"];
    if(!ready || position.a.size()!=3) return;
    J terrain=world(c6WorldCube(basis,position));
    if(terrain.a.size()==4) n->worldAnchor["play3d_height"]=terrain[2];
}
void Play3D::rebaseAnchor(Node *n) const {
    J position=n->worldAnchor["world_position"],terrain=world(c6WorldCube(basis,position));
    require(terrain.a.size()==4,"Play3D anchor surface absent");
    double z=terrain[2].num(),previous=n->worldAnchor["play3d_height"].num(z);
    position[2]=position[2].type==J::Number && _finite(position[2].num())?position[2].num()+z-previous:z;
    n->worldAnchor["world_position"]=position;n->worldAnchor["play3d_height"]=z;
}
void Play3D::anchor(LuaHost &host,Node *n) {
    if(!n || !n->alive) return;
    if(n->type=="WorldAnchor" && n->worldAnchor["world_position"].a.size()==3) {
        J position=n->worldAnchor["world_position"];
        bool visible=false;
        if(ready && position[0].type==J::Number && position[1].type==J::Number && _finite(position[0].num()) && _finite(position[1].num())) {
            J cube=c6RoundCube(c6WorldCube(basis,position)),grid=c6Grid(cube);int x=(int)grid[0].num(),y=(int)grid[1].num(),w=(int)snapshot["width"].num();
            J resource=resourceAnchors.count(n)?resourceAnchors[n]:J();
            if(resource.type==J::Object) {x=(int)resource["x"].num();y=(int)resource["y"].num();}
            if(x>=0 && x<w && y>=0 && y<snapshot["height"].num()) {
                if(resource.type==J::Object) {
                    std::string key=J((int)resource["x"].num()+(int)resource["y"].num()*w).dump();
                    visible=resources.has(key) && resources[key].dump()==resource.dump();
                } else visible=!(n->owner && basename(n->owner->source)=="resourceiconmanager.xml") && snapshot["plots"][y*w+x]["visible"].boolean();
                if(visible) {
                    rebaseAnchor(n);c6RefreshAnchor(host,n,camera);
                }
            }
        }
        if(!visible) {n->worldAnchor["qualified"]=false;n->worldAnchor["culled"]=true;}
    }
    for(size_t i=0;i<n->children.size();++i) anchor(host,n->children[i]);
    for(size_t i=0;i<n->chrome.size();++i) anchor(host,n->chrome[i]);
}
void Play3D::syncResources(LuaHost &host) {
    // Surface/LookAt publication precedes InGame initialization and can reenter during a callback.
    if(!resourceUIReady || resourcesSyncing) return;
    // A pending decision permits the snapshot reads, not the original resource callbacks' Map.GetPlot.
    // Keep the diff/rebuild pending until publication outside the core transaction; anchor() still culls stale icons.
    const J &state=host.providerState;
    if(host.callbackThread || !host.coreFailure.empty() || state["m3_pending"].boolean() || state["command_inflight"].boolean() ||
       state["m3_response_inflight"].boolean() || state["m3_choice_inflight"].boolean() || state["command_input"].type!=J::Null) return;
    const char *created="Events.SerialEventRawResourceIconCreated",*destroyed="Events.SerialEventRawResourceIconDestroyed";
    const char *events[]={created,destroyed};
    for(int event=0;event<2;++event) {
        bool manager=false;
        for(size_t i=0;i<host.subscribers[events[event]].size();++i) {
            Node *n=host.subscribers[events[event]][i].node;
            if(n && n->alive && n->initialized && !n->luaFailed && basename(n->source)=="resourceiconmanager.xml") manager=true;
        }
        require(manager,"Play3D original ResourceIconManager subscriber unavailable");
    }
    if(!ready || !resourcesDirty) return;
    struct SyncScope {
        bool &active;explicit SyncScope(bool &value):active(value) {active=true;}
        ~SyncScope() {active=false;}
    } scope(resourcesSyncing);
    std::set<Node *> live;resourceNodes(host.ui.root,live);
    for(auto it=resourceAnchors.begin();it!=resourceAnchors.end();) {
        if(!live.count(it->first)) resourceAnchors.erase(it++);else ++it;
    }
    for(auto it=installedResources.o.begin();it!=installedResources.o.end();) {
        const J &old=it->second;J next=resources.has(it->first)?resources[it->first]:J();
        if(!resourcesRebuild && next.dump()==old.dump()) {++it;continue;}
        int x=(int)old["x"].num(),y=(int)old["y"].num(),w=(int)snapshot["width"].num();
        // Unrevealed plots are refused by the original callback; keep the bounded removal pending.
        if(x>=0 && x<w && y>=0 && y<snapshot["height"].num() && snapshot["plots"][y*w+x]["revealed"].boolean()) {
            J cube=c6Cube(x,y);resourceEvent(host,destroyed,numbers(cube[0].num(),cube[1].num()));
            installedResources.o.erase(it++);
        } else ++it;
    }
    for(auto it=resources.o.begin();it!=resources.o.end();++it) if(!installedResources.has(it->first) || installedResources[it->first].dump()!=it->second.dump()) {
        const J &resource=it->second;J cube=c6Cube((int)resource["x"].num(),(int)resource["y"].num());
        creatingResource=resource;
        try {resourceEvent(host,created,numbers(cube[0].num(),cube[1].num(),resource["improvement"].num(-1),resource["type"].num()));}
        catch(...) {creatingResource=J();throw;}
        creatingResource=J();installedResources[it->first]=resource;
    }
    J display=J::array();display.add(host.providerState["current_options"]["GetResourceOn"].boolean()?2:3);resourceEvent(host,"Events.RequestYieldDisplay",display);
    report["resource_records"]=(unsigned)installedResources.o.size();resourcesDirty=resourcesRebuild=false;
}
void Play3D::finishUIInitialization(LuaHost &host) {
    require(host.ui.root && host.ui.root->initialized,"Play3D InGame initialization has not completed");
    if(!resourceUIReady) {host.providerState.o.erase("play3d_camera_generation");host.providerState.o.erase("play3d_hud_camera");}
    resourceUIReady=true;
    publish(host);
}
void Play3D::publish(LuaHost &host) {
    host.providerState["play3d"]=true;
    gridVisible=host.providerState.has("grid_requested")?host.providerState["grid_requested"].boolean():host.providerState["current_options"]["GetGridOn"].boolean();
    report["grid_visible"]=ready && gridVisible;
    report["resource_ui_ready"]=resourceUIReady;
    host.providerState["world_anchor_3d_projection"]=camera;
    try {syncResources(host);} catch(...) {clear();anchor(host,host.ui.root);throw;}
    if(host.providerState["loaded_state"]["render_mode"].num()==1) {
        host.providerState["world_anchor_3d_projection"]=camera;anchor(host,host.ui.root);
        bool cameraChanged=host.providerState["play3d_camera_generation"].num(-1)!=camera["generation"].num();
        if(ready && (cameraChanged || host.providerState["sv"]["hover_deferred"].boolean())) {
            if(cameraChanged) {
                host.providerState["play3d_camera_generation"]=camera["generation"];
                J bounds=hudViewport(),delivery=J::object();delivery["view"]=hudCamera(bounds);delivery["visibility"]=hudVisibility(bounds);
                delivery["camera"]=camera["view"];delivery["projection"]=camera["projection"];delivery["viewport"]=camera["viewport"];
                if(delivery.dump()!=host.providerState["play3d_hud_camera"].dump()) {
                    host.providerState["play3d_hud_camera"]=delivery;
                    J args=J::array();args.add(delivery["view"]);host.dispatchEvent("Events.CameraViewChanged",args);
                    host.dispatchEvent("Events.VisibilityUpdated",delivery["visibility"]);
                }
            }
            const J &input=host.providerState["native_ui"];
            if(input["num_pointers"].num()>0 && input["mouse_pos"].a.size()==2) {
                J hit=pick(Vec(input["mouse_pos"][0].num()*host.ui.scale,input["mouse_pos"][1].num()*host.ui.scale));
                svHover(host,hit["raw_plot"],true);host.providerState["loaded_state"]["mouse_over_hex"]=host.providerState["sv"]["mouse_grid"];
            }
        }
    } else {
        host.providerState.o.erase("play3d_camera_generation");
        host.providerState.o.erase("play3d_hud_camera");
        if(!ready) anchor(host,host.ui.root);
    }
    host.providerState["play3d_status"]=report;
}
#endif
void Play3D::pan(Vec distance) {
    if(!ready) return;
    focus.x+=distance.x;focus.y+=distance.y;
    J lo=c6WorldXY(basis,c6Cube(0,0)),hi=c6WorldXY(basis,c6Cube((int)snapshot["width"].num()-1,(int)snapshot["height"].num()-1));
    focus.x=std::max(lo[0].num(),std::min(hi[0].num(),focus.x));focus.y=std::max(lo[1].num(),std::min(hi[1].num(),focus.y));cameraUpdate();
}
#ifndef CIV5_TERRAIN_PREVIEW
void Play3D::tick(LuaHost &host) {
    double now=GetTickCount64()/1000.,dt=lastTime?std::min(.1,now-lastTime):0;lastTime=now;
    const J &motion=host.providerState["c5v_camera_motion"];
    double dx=motion["Right"].boolean()-motion["Left"].boolean(),dy=motion["Forward"].boolean()-motion["Back"].boolean();
    if(ready && (dx || dy)) pan(Vec(dx*dt*500/zoom,dy*dt*500/zoom));
}
#endif
void Play3D::draw(Renderer &r) {
    if(!ready) return;require(viewport.x==r.width && viewport.y==r.height,"Play3D viewport changed");
    if(dirty) {
        release(vertices);require(mesh.size()<=size_t(512)*512*282,"Play3D bounded mesh");
        D3D11_BUFFER_DESC b={};b.ByteWidth=(UINT)(mesh.size()*sizeof(Play3DVertex));b.Usage=D3D11_USAGE_IMMUTABLE;b.BindFlags=D3D11_BIND_VERTEX_BUFFER;
        D3D11_SUBRESOURCE_DATA data={};data.pSysMem=&mesh[0];hr(r.device->CreateBuffer(&b,&data,&vertices),"surface vertices");dirty=false;
    }
    float matrices[32];for(int m=0;m<2;++m) for(int row=0;row<4;++row) for(int c=0;c<4;++c) matrices[m*16+row*4+c]=(float)camera[m?"projection":"view"][row][c].num();
    r.context->UpdateSubresource(constants,0,NULL,matrices,0,0);Saved saved(r.context);ID3D11DeviceContext *c=r.context;
    c->OMSetRenderTargets(1,&r.target,depth);c->OMSetDepthStencilState(NULL,0);c->OMSetBlendState(NULL,NULL,0xffffffff);c->ClearDepthStencilView(depth,D3D11_CLEAR_DEPTH,1,0);
    c->RSSetState(raster);c->IASetInputLayout(layout);UINT stride=sizeof(Play3DVertex),offset=0;c->IASetVertexBuffers(0,1,&vertices,&stride,&offset);
    c->IASetPrimitiveTopology(D3D11_PRIMITIVE_TOPOLOGY_TRIANGLELIST);c->VSSetShader(vs,NULL,0);c->PSSetShader(ps,NULL,0);c->VSSetConstantBuffers(0,1,&constants);
    c->PSSetShaderResources(0,1,&texture);c->PSSetSamplers(0,1,&sampler);c->Draw(drawCount(),0);
}
unsigned Play3D::drawCount() const {return ready?(gridVisible?(unsigned)mesh.size():gridStart):0;}
#ifndef CIV5_TERRAIN_PREVIEW
J play3dWorldTuple(LuaHost &host,const J &cube) {return active && host.providerState["play3d"].boolean()?active->world(cube):J();}
#endif
J play3dSnapshotGeneration(const J &effects,bool pending,const J &viewer) {
    J generation=numbers((double)effects["cl5_commands"].a.size(),(double)effects["cl8_continuations"].a.size());
    generation.add(pending);generation.add(viewer["player"]);generation.add(viewer["team"]);generation.add(viewer["turn"]);return generation;
}
void play3dOptions(const std::map<std::string,std::string> &args) {
    if(!args.count("--play-3d")) return;
    bool play=args.count("--play") || (args.count("--m4") && args.find("--m4")->second=="play");
    require(play && args.count("--sv-camera") && !args.count("--c6-surface-snapshot") && !args.count("--core-only") && !args.count("--sv"),
        "--play-3d requires --m4 play (or --play), --sv-camera for the strategic toggle, and excludes diagnostic surface/core-only/SV entry");
}
}
