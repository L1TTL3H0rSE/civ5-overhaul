#pragma once
#include "render.h"
#include "sv_terrain.h"
namespace c3 {
class SvArt;
class SvPipeline {
    ID3D11VertexShader *vs;
    ID3D11PixelShader *terrain, *sprite, *solid;
    ID3D11InputLayout *layout;
    ID3D11Buffer *vertices, *constants;
    ID3D11BlendState *blend;
    ID3D11RasterizerState *raster;
    ID3D11DepthStencilState *depth;
    ID3D11SamplerState *sampler;
    std::map<const Texture *,ID3D11ShaderResourceView *> textures;
    void initialize(Renderer &r);
    void bind(Renderer &r);
    void submit(Renderer &r,const SvPrimitive &p,const std::vector<Texture> &levels,Vec pan,double zoom,const J &material=J());
    ID3D11ShaderResourceView *texture(Renderer &r,const std::vector<Texture> &levels);
  public:
    J report;
    SvPipeline();
    ~SvPipeline();
    void draw(Renderer &r,SvArt &art,const J &draws,Vec pan,double zoom,bool hd);
    J probe(const J &input);
    static void resize(Renderer &renderer,unsigned width,unsigned height);
};
J svConstants(const SvPrimitive &p,Vec pan,Vec viewport,double zoom);
J svPipelineVector(const J &input);
}
