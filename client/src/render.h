#pragma once
#include "assets.h"
#include <d3d11.h>
#include <dxgi.h>
namespace c3 {
enum SpritePipeline { LegacySmooth, ProgressPoint, ProgressSmooth, ProgressColor };
class Renderer {
    friend class SvPipeline;
    friend class C6Surface;
    friend class Play3D;
    friend J c4sGpuProbe(Renderer &, const J &, const Texture *);
    ID3D11Device *device;
    ID3D11DeviceContext *context;
    IDXGISwapChain *swap;
    ID3D11RenderTargetView *target;
    ID3D11VertexShader *vs;
    ID3D11PixelShader *ps;
    ID3D11PixelShader *pointPs, *colorPs;
    ID3D11InputLayout *layout;
    ID3D11Buffer *vertices;
    ID3D11BlendState *blend;
    ID3D11BlendState *screenBlend;
    ID3D11RasterizerState *raster;
    ID3D11SamplerState *sampler;
    ID3D11SamplerState *wrapSampler;
    std::map<const Texture *, ID3D11ShaderResourceView *> textures;
    std::map<const Texture *, unsigned> uploadedMips;
    Texture white;

  public:
    HWND window;
    unsigned width, height;
    double scale;
    J probe;
    Renderer(unsigned w, unsigned h, double s, bool visible, bool fitPlayWindow = false);
    ~Renderer();
    bool inputMessage(MSG &message) const;
    Vec clientPoint(Vec backbufferPoint) const;
    void begin();
    void present();
    J memoryStats(); // C5w: cached GPU textures, DXGI video memory, frames written (main thread)
    J videoMemory(); // C5w: DXGI local/non-local usage only (any thread)
    void sprite(const Texture &texture, const Rect &dest, const Rect &source, const Color &color,
                const Rect &clip, SpritePipeline pipeline = LegacySmooth, bool normalized = false, bool blending = true);
    void progressSprite(const Texture &texture, const Rect &dest, const Rect &uv, Color tint,
                        float opacity, const Rect &clip, bool smooth);
    void progressBox(const Rect &dest, Color tint, float opacity, const Rect &clip);
    void box(const Rect &dest, const Color &color, const Rect &clip);
    void screenshot(const std::string &path);
};
void savePng(const std::string &path, unsigned w, unsigned h, const Bytes &rgba);
J smoothLookupReference(Vec uv, Vec extent, const J &taps);
} // namespace c3
