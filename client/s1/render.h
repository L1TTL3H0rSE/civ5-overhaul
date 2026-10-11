#pragma once
#include "scene_data.h"
#include <d3d11.h>
#include <dxgi.h>
namespace s1 {
double seconds();
void memoryGate(const char *command);
struct Resources {
    std::vector<IUnknown *> items;
    HMODULE compiler;
    Resources() : compiler(NULL) {}
    ~Resources() {
        for (size_t i = items.size(); i; --i) items[i - 1]->Release();
        // Compiler blobs must release before unloading their implementing DLL.
        if (compiler) FreeLibrary(compiler);
    }
    template <class T> T *keep(T *p) { items.push_back(p); return p; }
};
struct GpuMesh { ID3D11Buffer *vertices, *indices; unsigned vertexCount, indexCount; };
struct Renderer {
    Resources resources;
    Scene &scene;
    HWND window;
    unsigned width, height;
    ID3D11Device *device;
    ID3D11DeviceContext *context;
    IDXGISwapChain *swap;
    ID3D11Texture2D *back;
    ID3D11RenderTargetView *target;
    ID3D11DepthStencilView *depth;
    ID3D11VertexShader *vs;
    ID3D11PixelShader *ps;
    ID3D11GeometryShader *captureShader;
    ID3D11InputLayout *layout;
    ID3D11Buffer *cameraBuffer, *objectBuffer, *poseBuffer, *captureBuffer, *captureRead;
    ID3D11RasterizerState *groundRaster, *artRaster;
    ID3D11SamplerState *sampler;
    ID3D11DepthStencilState *depthState;
    ID3D11BlendState *blend;
    ID3D11Query *disjoint, *beginStamp, *endStamp, *complete;
    std::vector<GpuMesh> ground;
    GpuMesh unit, tree;
    std::map<std::string, ID3D11ShaderResourceView *> textures;
    std::vector<std::vector<Matrix>> palettes;
    J report;
    Renderer(Scene &scene, unsigned w, unsigned h);
    ~Renderer();
    ID3D11Buffer *buffer(unsigned bytes, unsigned bind, const void *data = NULL, bool staging = false);
    GpuMesh mesh(const Mesh &source);
    void bind(const GpuMesh &mesh);
    void object(const Instance &instance, unsigned kind, unsigned terrainKind);
    void texturePair(const std::string &a, const std::string &b);
    void frame(unsigned frame, const std::string &capturePath = "");
    J verifySkin(unsigned frame);
    void capture(const std::string &rgbaPath);
};
int runScene(const std::map<std::string, std::string> &args);
} // namespace s1
