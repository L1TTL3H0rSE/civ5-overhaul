#include "../../s1/render.h"
#include <d3dcommon.h>
#include <cstdio>
#include <cmath>
using namespace c3;

static void hr(HRESULT h, const char *what) { require(SUCCEEDED(h), what); }
static void pin(const Bytes &data, size_t bytes, const char *sha) {
    require(data.size() == bytes && hash(data) == sha, "input identity mismatch");
}
struct Vertex { float x, y, z; };

int main(int argc, char **argv) {
    try {
        require(argc == 3, "usage: preview.exe <surface-directory> <new-output.rgba>");
        std::string dir = argv[1], output = argv[2];
        require(GetFileAttributesW(wide(output).c_str()) == INVALID_FILE_ATTRIBUTES, "output exists");
        const Bytes data = readFile(dir + "/surface-u16le.bin");
        pin(data, 169902080, "a43f1f6e086b98a438cbf097c1e5e985fc281dfbbfa32323ec589146879c8709");
        Bytes surfaceManifest = readFile(dir + "/spec/c6k-surface-snapshot.json");
        pin(surfaceManifest, 5283, "6802f3e6d03f6d063207b1b6c16df9db2419041f76ec9b9ddf0ddfb6351c9a77");
        Bytes camera = readFile(dir + "/spec/c6n-camera.json");
        pin(camera, 6737, "a67d106209b07212469a53cee7810680b82fd8c97684ef0cc59586d21fb18d56");
        J meta = parseJson(std::string(surfaceManifest.begin(), surfaceManifest.end()));
        require(meta["payload"]["width"].num() == 10880 && meta["payload"]["height"].num() == 7808 &&
                meta["payload"]["format"].str() == "uint16 little endian", "raster metadata mismatch");
        J cams = parseJson(std::string(camera.begin(), camera.end()));
        const J &snapshot = cams["snapshots"][0];
        require(snapshot["id"].str() == "A6-r5c-idle-1", "wrong camera snapshot");
        const J &values = snapshot["values"], &view = values["view"], &projection = values["projection"];
        require(view.a.size() == 16 && projection.a.size() == 16 && values["viewport"]["width"].num() == 1914 &&
                values["viewport"]["height"].num() == 1051, "camera/viewport mismatch");
        float matrices[32]; for (int i=0;i<16;i++) { matrices[i]=(float)view[i].num(); matrices[i+16]=(float)projection[i].num(); }
        require(matrices[11] == 0 && matrices[27] == -1 && matrices[30] < 0, "camera projection convention");
        const unsigned x0=4063,y0=1984,x1=4575,y1=2496,step=8, cols=65,rows=65;
        require(x1 < 10880 && y1 < 7808 && (x1-x0)/step+1==cols && (y1-y0)/step+1==rows, "rectangle bounds");
        std::vector<Vertex> vertices; std::vector<unsigned> indices;
        unsigned rawMin=65535, rawMax=0; float zMin=1000.0f, zMax=-1000.0f;
        for (unsigned y=y0;y<=y1;y+=step) for (unsigned x=x0;x<=x1;x+=step) {
            size_t offset=2*(size_t(y)*10880+x); require(offset+1<data.size(),"sample index bounds");
            unsigned raw=unsigned(data[offset]) | (unsigned(data[offset+1])<<8);
            Vertex v={(float)x-5440.0f, (float)y*0.8659999966621399f-3380.864013671875f,
                      ((float)raw * (1.0f/255.0f))*0.2f}; vertices.push_back(v);
            rawMin=std::min(rawMin,raw); rawMax=std::max(rawMax,raw); zMin=std::min(zMin,v.z); zMax=std::max(zMax,v.z);
        }
        for (unsigned y=0;y+1<rows;y++) for(unsigned x=0;x+1<cols;x++) {
            unsigned a=y*cols+x,b=a+1,c=a+cols,d=c+1; require(d<vertices.size(),"index bounds");
            unsigned tri[]={a,b,c,b,d,c}; indices.insert(indices.end(),tri,tri+6);
        }
        require(vertices.size()==4225 && indices.size()==24576, "mesh counts");
        s1::Resources res; ID3D11Device *device=NULL; ID3D11DeviceContext *ctx=NULL; D3D_FEATURE_LEVEL want=D3D_FEATURE_LEVEL_11_0, got;
        hr(D3D11CreateDevice(NULL,D3D_DRIVER_TYPE_HARDWARE,NULL,0,&want,1,D3D11_SDK_VERSION,&device,&got,&ctx),"D3D11 device");
        res.keep(device);res.keep(ctx);require(got==want,"feature level");
        D3D11_TEXTURE2D_DESC td={};td.Width=1914;td.Height=1051;td.MipLevels=1;td.ArraySize=1;td.Format=DXGI_FORMAT_R8G8B8A8_UNORM;td.SampleDesc.Count=1;td.Usage=D3D11_USAGE_DEFAULT;td.BindFlags=D3D11_BIND_RENDER_TARGET;
        ID3D11Texture2D *color=NULL,*depthTexture=NULL,*readback=NULL;ID3D11RenderTargetView *rt=NULL;ID3D11DepthStencilView *depth=NULL;
        hr(device->CreateTexture2D(&td,NULL,&color),"color");res.keep(color);hr(device->CreateRenderTargetView(color,NULL,&rt),"target");res.keep(rt);
        td.Format=DXGI_FORMAT_D24_UNORM_S8_UINT;td.BindFlags=D3D11_BIND_DEPTH_STENCIL;hr(device->CreateTexture2D(&td,NULL,&depthTexture),"depth texture");res.keep(depthTexture);hr(device->CreateDepthStencilView(depthTexture,NULL,&depth),"depth view");res.keep(depth);
        td.Format=DXGI_FORMAT_R8G8B8A8_UNORM;td.BindFlags=0;td.Usage=D3D11_USAGE_STAGING;td.CPUAccessFlags=D3D11_CPU_ACCESS_READ;hr(device->CreateTexture2D(&td,NULL,&readback),"readback");res.keep(readback);
        wchar_t sys[MAX_PATH];require(GetSystemDirectoryW(sys,MAX_PATH)>0,"system directory");std::wstring dll=std::wstring(sys)+L"\\d3dcompiler_47.dll";res.compiler=LoadLibraryW(dll.c_str());require(res.compiler!=NULL,"shader compiler");
        typedef HRESULT (WINAPI *Compile)(LPCVOID,SIZE_T,LPCSTR,const D3D10_SHADER_MACRO*,ID3D10Include*,LPCSTR,LPCSTR,UINT,UINT,ID3D10Blob**,ID3D10Blob**);
        Compile compile=(Compile)GetProcAddress(res.compiler,"D3DCompile");require(compile!=NULL,"compiler export");
        const char *shader="cbuffer C:register(b0){row_major float4x4 v;row_major float4x4 p;} struct O{float4 pos:SV_POSITION;float height:TEXCOORD0;}; O vs(float3 x:POSITION){O o;o.pos=mul(mul(float4(x,1),v),p);o.height=x.z;return o;} float4 ps(O i):SV_TARGET{float g=.2+.7*saturate(i.height/45.0);return float4(g,g,g,1);}";
        ID3D10Blob *vb=NULL,*pb=NULL,*errors=NULL;HRESULT h=compile(shader,strlen(shader),"preview",NULL,NULL,"vs","vs_5_0",(1u << 11),0,&vb,&errors);if(errors){fprintf(stderr,"%s\n",(char*)errors->GetBufferPointer());errors->Release();errors=NULL;}hr(h,"vertex shader compile");res.keep(vb);
        h=compile(shader,strlen(shader),"preview",NULL,NULL,"ps","ps_5_0",(1u << 11),0,&pb,&errors);if(errors){fprintf(stderr,"%s\n",(char*)errors->GetBufferPointer());errors->Release();}hr(h,"pixel shader compile");res.keep(pb);
        ID3D11VertexShader *vs=NULL;ID3D11PixelShader *ps=NULL;ID3D11InputLayout *layout=NULL;
        hr(device->CreateVertexShader(vb->GetBufferPointer(),vb->GetBufferSize(),NULL,&vs),"VS");res.keep(vs);hr(device->CreatePixelShader(pb->GetBufferPointer(),pb->GetBufferSize(),NULL,&ps),"PS");res.keep(ps);
        D3D11_INPUT_ELEMENT_DESC element={"POSITION",0,DXGI_FORMAT_R32G32B32_FLOAT,0,0,D3D11_INPUT_PER_VERTEX_DATA,0};hr(device->CreateInputLayout(&element,1,vb->GetBufferPointer(),vb->GetBufferSize(),&layout),"layout");res.keep(layout);
        D3D11_BUFFER_DESC bd={};bd.Usage=D3D11_USAGE_DEFAULT;D3D11_SUBRESOURCE_DATA init={};ID3D11Buffer *vbuf=NULL,*ibuf=NULL,*cb=NULL;
        bd.ByteWidth=(UINT)(vertices.size()*sizeof(Vertex));bd.BindFlags=D3D11_BIND_VERTEX_BUFFER;init.pSysMem=&vertices[0];hr(device->CreateBuffer(&bd,&init,&vbuf),"vertices");res.keep(vbuf);
        bd.ByteWidth=(UINT)(indices.size()*sizeof(unsigned));bd.BindFlags=D3D11_BIND_INDEX_BUFFER;init.pSysMem=&indices[0];hr(device->CreateBuffer(&bd,&init,&ibuf),"indices");res.keep(ibuf);
        bd.ByteWidth=sizeof(matrices);bd.BindFlags=D3D11_BIND_CONSTANT_BUFFER;init.pSysMem=matrices;hr(device->CreateBuffer(&bd,&init,&cb),"camera buffer");res.keep(cb);
        D3D11_RASTERIZER_DESC rd={};rd.FillMode=D3D11_FILL_SOLID;rd.CullMode=D3D11_CULL_NONE;rd.DepthClipEnable=TRUE;ID3D11RasterizerState *rs=NULL;hr(device->CreateRasterizerState(&rd,&rs),"rasterizer");res.keep(rs);
        D3D11_VIEWPORT viewport={0,0,1914,1051,0,1};ctx->RSSetViewports(1,&viewport);ctx->RSSetState(rs);ctx->OMSetRenderTargets(1,&rt,depth);
        const float clear[]={0.04f,0.04f,0.04f,1};ctx->ClearRenderTargetView(rt,clear);ctx->ClearDepthStencilView(depth,D3D11_CLEAR_DEPTH,1,0);
        UINT stride=sizeof(Vertex),offset=0;ctx->IASetInputLayout(layout);ctx->IASetVertexBuffers(0,1,&vbuf,&stride,&offset);ctx->IASetIndexBuffer(ibuf,DXGI_FORMAT_R32_UINT,0);ctx->IASetPrimitiveTopology(D3D11_PRIMITIVE_TOPOLOGY_TRIANGLELIST);ctx->VSSetShader(vs,NULL,0);ctx->VSSetConstantBuffers(0,1,&cb);ctx->PSSetShader(ps,NULL,0);ctx->DrawIndexed((UINT)indices.size(),0,0);
        ctx->CopyResource(readback,color);D3D11_MAPPED_SUBRESOURCE mapped={};hr(ctx->Map(readback,0,D3D11_MAP_READ,0,&mapped),"readback map");
        Bytes rgba(size_t(1914)*1051*4);for(unsigned y=0;y<1051;y++)memcpy(&rgba[size_t(y)*1914*4],(const Byte*)mapped.pData+size_t(y)*mapped.RowPitch,1914*4);ctx->Unmap(readback,0);
        bool painted=false;for(size_t i=0;i<rgba.size();i+=4)if(rgba[i]>40){painted=true;break;}require(painted,"surface outside viewport or empty readback");
        HANDLE file=CreateFileW(wide(output).c_str(),GENERIC_WRITE,0,NULL,CREATE_NEW,FILE_ATTRIBUTE_NORMAL,NULL);require(file!=INVALID_HANDLE_VALUE,"create output");DWORD written=0;BOOL ok=WriteFile(file,&rgba[0],(DWORD)rgba.size(),&written,NULL);BOOL closed=CloseHandle(file);require(ok && closed && written==rgba.size(),"write output");printf("PASS vertices=%u triangles=%u raw_min=%u raw_max=%u z_min=%.9g z_max=%.9g rgba_bytes=%u sha256=%s\n",(unsigned)vertices.size(),(unsigned)indices.size()/3,rawMin,rawMax,zMin,zMax,(unsigned)rgba.size(),hash(rgba).c_str());return 0;
    } catch(const std::exception &e) { fprintf(stderr,"FAIL %s\n",e.what());return 1; }
}
