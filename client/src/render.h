#pragma once
#include "assets.h"
#include <d3d11.h>
#include <dxgi.h>
namespace c3 {
class Renderer {
    friend class SvPipeline;
    ID3D11Device *device;
    ID3D11DeviceContext *context;
    IDXGISwapChain *swap;
    ID3D11RenderTargetView *target;
    ID3D11VertexShader *vs;
    ID3D11PixelShader *ps;
    ID3D11InputLayout *layout;
    ID3D11Buffer *vertices;
    ID3D11BlendState *blend;
    ID3D11RasterizerState *raster;
    ID3D11SamplerState *sampler;
    std::map<const Texture *, ID3D11ShaderResourceView *> textures;
    Texture white;

  public:
    HWND window;
    unsigned width, height;
    double scale;
    J probe;
    Renderer(unsigned w, unsigned h, double s, bool visible);
    ~Renderer();
    void begin();
    void present();
    void sprite(const Texture &texture, const Rect &dest, const Rect &source, const Color &color,
                const Rect &clip);
    void box(const Rect &dest, const Color &color, const Rect &clip);
    void screenshot(const std::string &path);
};
void savePng(const std::string &path, unsigned w, unsigned h, const Bytes &rgba);
J smoothLookupReference(Vec uv, Vec extent, const J &taps);
} // namespace c3
