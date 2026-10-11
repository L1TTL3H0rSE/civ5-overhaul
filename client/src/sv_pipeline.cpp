#include "sv_pipeline.h"
#include "sv_art.h"
#include <d3dcommon.h>
namespace c3 {
template<class T> static void release(T *&p) { if(p) { p->Release();p=NULL; } }
static void hr(HRESULT result,const char *what) {
    if(FAILED(result)) { char b[128];sprintf(b,"C6d %s HRESULT %08lx",what,(unsigned long)result);throw std::runtime_error(b); }
}
static D3D11_BLEND_DESC blending() {
    D3D11_BLEND_DESC d={};auto &b=d.RenderTarget[0];b.BlendEnable=TRUE;
    b.SrcBlend=D3D11_BLEND_SRC_ALPHA;b.DestBlend=D3D11_BLEND_INV_SRC_ALPHA;b.BlendOp=D3D11_BLEND_OP_ADD;
    b.SrcBlendAlpha=b.DestBlendAlpha=D3D11_BLEND_ONE;b.BlendOpAlpha=D3D11_BLEND_OP_ADD;
    b.RenderTargetWriteMask=D3D11_COLOR_WRITE_ENABLE_ALL;return d;
}
static D3D11_RASTERIZER_DESC rasterization() {
    D3D11_RASTERIZER_DESC d={};d.FillMode=D3D11_FILL_SOLID;d.CullMode=D3D11_CULL_NONE;d.DepthClipEnable=TRUE;return d;
}
static D3D11_DEPTH_STENCIL_DESC depthState() {
    D3D11_DEPTH_STENCIL_DESC d={};d.DepthWriteMask=D3D11_DEPTH_WRITE_MASK_ZERO;d.DepthFunc=D3D11_COMPARISON_ALWAYS;return d;
}
static D3D11_SAMPLER_DESC sampling() {
    D3D11_SAMPLER_DESC d={};d.Filter=D3D11_FILTER_MIN_MAG_MIP_LINEAR;
    d.AddressU=d.AddressV=d.AddressW=D3D11_TEXTURE_ADDRESS_WRAP;d.MaxLOD=D3D11_FLOAT32_MAX;return d;
}
J svConstants(const SvPrimitive &p,Vec pan,Vec viewport,double zoom) {
    require(zoom>0 && viewport.x>0 && viewport.y>0,"SV projection bounds");
    J out=J::object();out["draw_row0"]=numbers(p.size.x,p.size.y,p.origin.x-pan.x,p.origin.y-pan.y);
    out["draw_row1"]=numbers(p.uvScale.x,p.uvScale.y,p.uvOrigin.x,p.uvOrigin.y);
    out["global_row0_xy"]=numbers(viewport.x/zoom,viewport.y/zoom);return out;
}
// Own shader from C6-PIPELINE semantics; no native shader input or bytecode.
static const char *shader=
    "cbuffer Draw:register(b0){float4 placement;float4 texcoords;float4 viewport;}"
    "struct P{float4 p:SV_POSITION;float2 uv:TEXCOORD0;};"
    "P vertex(float2 q:POSITION){P o;float2 a=q*placement.xy+placement.zw;"
    "o.p=float4(2*a.x/viewport.x,-2*a.y/viewport.y,0,1);"
    "o.uv=q*texcoords.xy+texcoords.zw;return o;}"
    "Texture2D tex:register(t0);SamplerState samp:register(s0);"
    "float4 terrain(P p):SV_TARGET{return float4(tex.Sample(samp,p.uv).rgb,1);}"
    "float4 sprite(P p):SV_TARGET{return tex.Sample(samp,p.uv);}";
SvPipeline::SvPipeline() : vs(NULL),terrain(NULL),sprite(NULL),layout(NULL),vertices(NULL),constants(NULL),
    blend(NULL),raster(NULL),depth(NULL),sampler(NULL),report(J::object()) {}
SvPipeline::~SvPipeline() {
    for(auto i=textures.begin();i!=textures.end();++i) release(i->second);
    release(sampler);release(depth);release(raster);release(blend);release(constants);release(vertices);
    release(layout);release(sprite);release(terrain);release(vs);
}
void SvPipeline::initialize(Renderer &r) {
    require(!vs,"one SV pipeline initialization");
    DXGI_SWAP_CHAIN_DESC target={};hr(r.swap->GetDesc(&target),"target descriptor");
    require(target.BufferDesc.Format==DXGI_FORMAT_R8G8B8A8_UNORM && target.SampleDesc.Count==1,"declared RGBA8 UNORM single-sample target");
    wchar_t system[MAX_PATH];GetSystemDirectoryW(system,MAX_PATH);
    std::wstring path=std::wstring(system)+L"\\d3dcompiler_47.dll";HMODULE module=LoadLibraryW(path.c_str());
    require(module!=NULL,"system shader compiler unavailable");
    typedef HRESULT(WINAPI *Compile)(LPCVOID,SIZE_T,LPCSTR,const D3D10_SHADER_MACRO *,ID3D10Include *,LPCSTR,LPCSTR,UINT,UINT,ID3D10Blob **,ID3D10Blob **);
    Compile compile=(Compile)GetProcAddress(module,"D3DCompile");require(compile!=NULL,"D3DCompile export");
    const char *entries[]={"vertex","terrain","sprite"};report["shaders"]=J::object();
    try {
        for(int i=0;i<3;++i) {
            ID3D10Blob *code=NULL,*error=NULL;memoryGate((std::string("C6d D3DCompile ")+entries[i]).c_str());
            HRESULT result=compile(shader,strlen(shader),"c6d-own-shader",NULL,NULL,entries[i],i==0 ? "vs_5_0" : "ps_5_0",1<<11,0,&code,&error);
            if(FAILED(result) && error) fprintf(stderr,"%s\n",(char *)error->GetBufferPointer());release(error);hr(result,"shader compile");
            const Byte *bytes=(const Byte *)code->GetBufferPointer();report["shaders"][entries[i]]=hash(Bytes(bytes,bytes+code->GetBufferSize()));
            if(i==0) {
                result=r.device->CreateVertexShader(code->GetBufferPointer(),code->GetBufferSize(),NULL,&vs);
                if(SUCCEEDED(result)) {
                    D3D11_INPUT_ELEMENT_DESC element={"POSITION",0,DXGI_FORMAT_R32G32_FLOAT,0,0,D3D11_INPUT_PER_VERTEX_DATA,0};
                    result=r.device->CreateInputLayout(&element,1,code->GetBufferPointer(),code->GetBufferSize(),&layout);
                }
            } else result=r.device->CreatePixelShader(code->GetBufferPointer(),code->GetBufferSize(),NULL,i==1 ? &terrain : &sprite);
            release(code);hr(result,"shader/input layout creation");
        }
    } catch(...) { FreeLibrary(module);throw; }
    FreeLibrary(module);
    D3D11_BUFFER_DESC b={};b.ByteWidth=12*2*sizeof(float);b.Usage=D3D11_USAGE_DYNAMIC;
    b.BindFlags=D3D11_BIND_VERTEX_BUFFER;b.CPUAccessFlags=D3D11_CPU_ACCESS_WRITE;
    hr(r.device->CreateBuffer(&b,NULL,&vertices),"primitive buffer");b.ByteWidth=12*sizeof(float);b.BindFlags=D3D11_BIND_CONSTANT_BUFFER;
    hr(r.device->CreateBuffer(&b,NULL,&constants),"constant buffer");
    D3D11_BLEND_DESC bl=blending();D3D11_RASTERIZER_DESC rs=rasterization();D3D11_DEPTH_STENCIL_DESC ds=depthState();D3D11_SAMPLER_DESC ss=sampling();
    hr(r.device->CreateBlendState(&bl,&blend),"blend state");hr(r.device->CreateRasterizerState(&rs,&raster),"raster state");
    hr(r.device->CreateDepthStencilState(&ds,&depth),"depth state");hr(r.device->CreateSamplerState(&ss,&sampler),"sampler state");
    report["target_format"]="RGBA8 UNORM";report["samples"]=(int)target.SampleDesc.Count;
    report["sampler"]="MIN_MAG_MIP_LINEAR; repeat UVW; bias/minLOD 0; maxLOD FLT_MAX";
    report["blend"]="RGB SRC_ALPHA/INV_SRC_ALPHA ADD; alpha ONE/ONE ADD; RGBA writes";
    report["raster"]="solid; no cull; depth clip; no scissor/bias/MSAA";report["depth"]="test/write/stencil disabled";
    report["shader_source_sha256"]=hash(Bytes(shader,shader+strlen(shader)));report["compiler"]=utf8(path);
    report["native_conformance"]="NOT VERIFIED until A6";
}
ID3D11ShaderResourceView *SvPipeline::texture(Renderer &r,const std::vector<Texture> &levels) {
    require(!levels.empty(),"nonempty SV mip chain");ID3D11ShaderResourceView *&view=textures[&levels[0]];if(view) return view;
    D3D11_TEXTURE2D_DESC d={};d.Width=levels[0].w;d.Height=levels[0].h;d.MipLevels=(UINT)levels.size();d.ArraySize=1;
    d.Format=DXGI_FORMAT_R8G8B8A8_UNORM;d.SampleDesc.Count=1;d.Usage=D3D11_USAGE_IMMUTABLE;d.BindFlags=D3D11_BIND_SHADER_RESOURCE;
    std::vector<D3D11_SUBRESOURCE_DATA> data(levels.size());
    for(size_t i=0;i<levels.size();++i) {
        require(levels[i].w==std::max(1u,d.Width>>i) && levels[i].h==std::max(1u,d.Height>>i) &&
            levels[i].rgba.size()==size_t(levels[i].w)*levels[i].h*4,"SV mip dimensions/payload");
        data[i].pSysMem=&levels[i].rgba[0];data[i].SysMemPitch=levels[i].w*4;data[i].SysMemSlicePitch=0;
    }
    ID3D11Texture2D *resource=NULL;hr(r.device->CreateTexture2D(&d,&data[0],&resource),"mip upload");
    HRESULT result=r.device->CreateShaderResourceView(resource,NULL,&view);release(resource);hr(result,"texture view");return view;
}
void SvPipeline::bind(Renderer &r) {
    if(!vs) initialize(r);
    r.context->IASetInputLayout(layout);UINT stride=2*sizeof(float),offset=0;
    r.context->IASetVertexBuffers(0,1,&vertices,&stride,&offset);r.context->VSSetShader(vs,NULL,0);
    r.context->VSSetConstantBuffers(0,1,&constants);r.context->PSSetSamplers(0,1,&sampler);
    float factors[]={1,1,1,1};r.context->OMSetBlendState(blend,factors,0xffffffff);
    r.context->RSSetState(raster);r.context->OMSetDepthStencilState(depth,0);
}
void SvPipeline::submit(Renderer &r,const SvPrimitive &p,const std::vector<Texture> &levels,Vec pan,double zoom) {
    J c=svConstants(p,pan,Vec(r.width,r.height),zoom);float data[12]={};
    for(int k=0;k<4;++k) { data[k]=(float)c["draw_row0"][k].num();data[k+4]=(float)c["draw_row1"][k].num(); }
    data[8]=(float)c["global_row0_xy"][0].num();data[9]=(float)c["global_row0_xy"][1].num();
    D3D11_MAPPED_SUBRESOURCE mapped;hr(r.context->Map(constants,0,D3D11_MAP_WRITE_DISCARD,0,&mapped),"constant map");
    memcpy(mapped.pData,data,sizeof(data));r.context->Unmap(constants,0);
    float points[24];const Vec *q=p.hex ? svHexVertices : svQuadVertices;
    for(int k=0;k<p.triangles()*3;++k) { points[2*k]=(float)q[svTriangleIndices[k]].x;points[2*k+1]=(float)q[svTriangleIndices[k]].y; }
    hr(r.context->Map(vertices,0,D3D11_MAP_WRITE_DISCARD,0,&mapped),"primitive map");
    memcpy(mapped.pData,points,p.triangles()*3*2*sizeof(float));r.context->Unmap(vertices,0);
    ID3D11ShaderResourceView *view=texture(r,levels);r.context->PSSetShaderResources(0,1,&view);
    r.context->PSSetShader(p.hex ? terrain : sprite,NULL,0);r.context->Draw(p.triangles()*3,0);
}
void SvPipeline::draw(Renderer &r,SvArt &art,const J &draws,Vec pan,double zoom,bool hd) {
    // Called directly after Renderer::begin; restore its HUD bindings without clearing terrain.
    ID3D11Buffer *oldBuffer=NULL,*oldConstant=NULL;UINT oldStride=0,oldOffset=0,oldStencil=0;
    ID3D11DepthStencilState *oldDepth=NULL;
    r.context->IAGetVertexBuffers(0,1,&oldBuffer,&oldStride,&oldOffset);r.context->VSGetConstantBuffers(0,1,&oldConstant);
    r.context->OMGetDepthStencilState(&oldDepth,&oldStencil);
    auto restore=[&]() {
        r.context->IASetInputLayout(r.layout);r.context->IASetVertexBuffers(0,1,&oldBuffer,&oldStride,&oldOffset);
        r.context->VSSetShader(r.vs,NULL,0);r.context->PSSetShader(r.ps,NULL,0);r.context->VSSetConstantBuffers(0,1,&oldConstant);
        r.context->PSSetSamplers(0,1,&r.sampler);r.context->RSSetState(r.raster);
        float factors[]={1,1,1,1};r.context->OMSetBlendState(r.blend,factors,0xffffffff);r.context->OMSetDepthStencilState(oldDepth,oldStencil);
        release(oldBuffer);release(oldConstant);release(oldDepth);
    };
    int submitted=0;
    try {
        bind(r);
        for(size_t i=0;i<draws.a.size();++i) {
            const J &row=draws[i];if(!row.has("primitive")) continue;const J &m=row["primitive"];SvPrimitive p;
            p.hex=m["hex"].boolean();p.origin=Vec(m["origin"][0].num(),m["origin"][1].num());p.size=Vec(m["size"][0].num(),m["size"][1].num());
            p.uvOrigin=Vec(m["uv_origin"][0].num(),m["uv_origin"][1].num());p.uvScale=Vec(m["uv_scale"][0].num(),m["uv_scale"][1].num());
            submit(r,p,art.mips(row["asset"].str(),hd),pan,zoom);++submitted;
        }
    } catch(...) { restore();throw; }
    restore();report["normal_pass_draws_per_frame"]=submitted;report["inherited_resource_draws_per_frame"]=(int)draws.a.size()-submitted;
    writeText("client/out/sv-pipeline.json",report.dump()+"\n");
}
J SvPipeline::probe(const J &in) {
    require(in["viewport"].a.size()==2,"GPU probe viewport");unsigned w=(unsigned)in["viewport"][0].num(),h=(unsigned)in["viewport"][1].num();
    require(w>0 && h>0 && w<=512 && h<=512 && in["cases"].a.size()<=32,"bounded synthetic GPU probe");
    Renderer r(w,h,1,false);J result=J::object();result["cases"]=J::array();result["driver"]=r.probe["driver"];
    std::vector<std::vector<Texture>> levels(in["cases"].a.size());
    for(size_t n=0;n<in["cases"].a.size();++n) {
        const J &c=in["cases"][n];require(c["mips"].a.size()>0 && c["mips"].a.size()<=10,"GPU probe mip chain");
        for(size_t i=0;i<c["mips"].a.size();++i) {
            const J &m=c["mips"][i];Texture t;t.w=(unsigned)m["width"].num();t.h=(unsigned)m["height"].num();
            require(t.w>0 && t.h>0 && t.w<=64 && t.h<=64 && m["rgba"].a.size()==size_t(t.w)*t.h*4,"GPU probe texels");
            for(size_t j=0;j<m["rgba"].a.size();++j) {
                double value=m["rgba"][j].num(-1);require(value>=0 && value<=255 && floor(value)==value,"GPU probe byte");t.rgba.push_back((Byte)value);
            }
            levels[n].push_back(t);
        }
        r.begin();float bg[4];require(c["background"].a.size()==4,"GPU probe background");
        for(int i=0;i<4;++i) bg[i]=(float)c["background"][i].num();r.context->ClearRenderTargetView(r.target,bg);bind(r);
        Vec center(c["center"][0].num(),c["center"][1].num());
        SvPrimitive p=c["hex"].boolean() ? svTerrain(center,(int)c["map_width"].num(),(int)c["copy"].num(),c["grid"].boolean(),c["phase"].num()) : svSprite(center,1,0);
        if(c.has("uv_origin")) p.uvOrigin=Vec(c["uv_origin"][0].num(),c["uv_origin"][1].num());
        if(c.has("uv_scale")) p.uvScale=Vec(c["uv_scale"][0].num(),c["uv_scale"][1].num());
        Vec pan(c["pan"][0].num(),c["pan"][1].num());submit(r,p,levels[n],pan,1);
        if(c.has("second_center")) { Vec q(c["second_center"][0].num(),c["second_center"][1].num());submit(r,svTerrain(q,166,0,false,0),levels[n],pan,1); }
        ID3D11Texture2D *back=NULL,*staging=NULL;hr(r.swap->GetBuffer(0,__uuidof(ID3D11Texture2D),(void **)&back),"GPU probe backbuffer");
        D3D11_TEXTURE2D_DESC d;back->GetDesc(&d);d.Usage=D3D11_USAGE_STAGING;d.BindFlags=0;d.CPUAccessFlags=D3D11_CPU_ACCESS_READ;
        HRESULT code=r.device->CreateTexture2D(&d,NULL,&staging);if(FAILED(code)) { release(back);hr(code,"GPU probe staging"); }
        r.context->CopyResource(staging,back);release(back);D3D11_MAPPED_SUBRESOURCE mapped;
        code=r.context->Map(staging,0,D3D11_MAP_READ,0,&mapped);if(FAILED(code)) { release(staging);hr(code,"GPU probe readback"); }
        Bytes pixels(size_t(w)*h*4);for(unsigned y=0;y<h;++y) memcpy(&pixels[size_t(y)*w*4],(Byte *)mapped.pData+size_t(y)*mapped.RowPitch,w*4);
        r.context->Unmap(staging,0);release(staging);
        J row=J::object();row["id"]=c["id"];row["samples"]=J::array();
        for(size_t i=0;i<c["points"].a.size();++i) {
            int x=(int)c["points"][i][0].num(),y=(int)c["points"][i][1].num();require(x>=0 && y>=0 && x<(int)w && y<(int)h,"GPU probe sample bounds");
            size_t at=(size_t(y)*w+x)*4;row["samples"].add(numbers(pixels[at],pixels[at+1],pixels[at+2],pixels[at+3]));
        }
        row["rgba_sha256"]=hash(pixels);result["cases"].add(row);
    }
    result["pipeline"]=report;result["scope"]="synthetic texture/readback checks of actual C6d GPU submission; no game/world or native reference";return result;
}
static J blendColor(const J &s,const J &d) {
    require(s.a.size()==4 && d.a.size()==4,"blend RGBA inputs");J out=J::array();double a=s[3].num();
    for(int k=0;k<4;++k) out.add(std::max(0.,std::min(1.,k==3 ? a+d[3].num() : s[k].num()*a+d[k].num()*(1-a))));
    return out;
}
J svPipelineVector(const J &in) {
    J out=J::object();std::string group=in["group"].str();
    if(group=="constants") {
        SvPrimitive p;p.size=Vec(in["size"][0].num(),in["size"][1].num());p.origin=Vec(in["art_origin"][0].num(),in["art_origin"][1].num());
        p.uvScale=Vec(p.size.x/256,p.size.y/256);p.uvOrigin=Vec(p.origin.x/256,p.origin.y/256);
        Vec pan(in["pan"][0].num(),in["pan"][1].num()),v(in["renderer_viewport"][0].num(),in["renderer_viewport"][1].num());double z=in["zoom"].num();
        out=svConstants(p,pan,v,z);Vec a(p.origin.x+in["normalized_vertex"][0].num()*p.size.x,p.origin.y+in["normalized_vertex"][1].num()*p.size.y);
        Vec s=svScreen(a,v,pan,z);out["clip"]=numbers(2*(a.x-pan.x)/(v.x/z),-2*(a.y-pan.y)/(v.y/z),0,1);out["screen"]=s.json();
    } else if(group=="terrain-color" || group=="sprite-color") {
        out["output_rgba"]=in["sampled_rgba"];require(out["output_rgba"].a.size()==4,"sampled RGBA");
        if(group=="terrain-color") { out["output_rgba"][3]=1;out["samples"]=1;out["discard"]=false; }
    } else if(group=="repeat-filter") {
        const J &t=in["texture_2x2_rgba"];require(t.a.size()==2 && t[0].a.size()==2 && t[1].a.size()==2,"2x2 texture");
        double x=in["uv"][0].num()*2-.5,y=in["uv"][1].num()*2-.5,fx=x-floor(x),fy=y-floor(y);int ix=(int)floor(x),iy=(int)floor(y);
        J rgba=J::array();for(int c=0;c<4;++c) {
            double value=0;for(int j=0;j<2;++j) for(int i=0;i<2;++i)
                value+=t[((iy+j)%2+2)%2][((ix+i)%2+2)%2][c].num()*(i ? fx : 1-fx)*(j ? fy : 1-fy);
            rgba.add(value);
        }
        out["sampled_rgba"]=rgba;out["filter"]=sampling().Filter==D3D11_FILTER_MIN_MAG_MIP_LINEAR ? "linear" : "other";
        out["address"]=sampling().AddressU==D3D11_TEXTURE_ADDRESS_WRAP ? "repeat" : "other";
    } else if(group=="blend") {
        out["before_quantization_rgba"]=blendColor(in["source"],in["destination"]);
        D3D11_DEPTH_STENCIL_DESC d=depthState();D3D11_RASTERIZER_DESC r=rasterization();
        out["depth_test"]=d.DepthEnable!=0;out["depth_write"]=d.DepthWriteMask!=D3D11_DEPTH_WRITE_MASK_ZERO;out["stencil"]=d.StencilEnable!=0;
        out["cull"]=r.CullMode==D3D11_CULL_NONE ? "none" : "other";out["fill"]=r.FillMode==D3D11_FILL_SOLID ? "solid" : "other";out["scissor"]=r.ScissorEnable!=0;
    } else if(group=="procedural-darken") {
        out["shader_rgba"]=numbers(0,0,0,(double).6f);out["blended_rgba"]=blendColor(out["shader_rgba"],in["destination"]);
    } else if(group=="procedural-color") out["shader_rgba"]=in["constant_rgba"];
    else if(group=="procedural-edge") out["shader_rgba"]=numbers(1,1,1,(1-in["edge_coordinate"].num())*in["opacity"].num());
    else if(group=="procedural-border") {
        double edge=in["edge_coordinate"].num(),u=in["owner_selector"].num()/256;out["lookup_u"]=numbers(u,u+.5);
        const J &rgb=in[edge<=.3 ? "first_lookup_rgb" : "second_lookup_rgb"];
        out["shader_rgba"]=numbers(rgb[0].num(),rgb[1].num(),rgb[2].num(),edge<=.3 ? 1 : 1.42-1.4*edge);
    } else out["not_run"]="No contracted pipeline operation";
    out["execution_scope"]="C++ computational semantics; GPU raster and native agreement tested separately";return out;
}
}
