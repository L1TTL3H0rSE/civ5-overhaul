#pragma once
#include "render.h"
namespace c3 {
class LuaHost;
// Same-world diagnostic consumer; neither the C6 height provider nor native FOW.
class C6Surface {
    std::vector<IUnknown *> resources;
    ID3D11VertexShader *vs;
    ID3D11PixelShader *ps;
    ID3D11InputLayout *layout;
    ID3D11Buffer *vertices, *camera, *cameraReadback;
    ID3D11DepthStencilView *depth;
    ID3D11RasterizerState *raster;
    UINT count;
    J binding, projection;
    C6Surface(const C6Surface &);
    C6Surface &operator=(const C6Surface &);
    void keep(IUnknown *p) { resources.push_back(p); }
  public:
    J report;
    C6Surface();
    ~C6Surface();
    void initialize(Renderer &renderer);
    void prepare(Renderer &renderer, const std::string &directory, const J &qualified, const J &projection);
    void validate(LuaHost &lua) const;
    void draw(Renderer &renderer, LuaHost &lua);
};
void c6SurfaceOptions(const std::map<std::string, std::string> &args, const J &profile, Vec physical);
void c6SurfaceSelfTest();
}
