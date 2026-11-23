#pragma once
#include "render.h"
namespace c3 {
class LuaHost;
struct Node;
// Client-owned surface. This does not implement or qualify Firaxis terrain heights.
struct Play3DVertex { float x,y,z,u,v,shade; };
double play3dInitialZoom(double viewportHeight);
class Play3D {
    ID3D11VertexShader *vs;
    ID3D11PixelShader *ps;
    ID3D11InputLayout *layout;
    ID3D11Buffer *vertices,*constants;
    ID3D11ShaderResourceView *texture;
    ID3D11SamplerState *sampler;
    ID3D11DepthStencilView *depth;
    ID3D11RasterizerState *raster;
    bool dirty,resourcesDirty,resourcesRebuild,resourceUIReady,resourcesSyncing,gridVisible;
    unsigned terrainCount,gridStart;
    J installedResources,creatingResource;
    std::map<Node *,J> resourceAnchors;
    double lastTime;
    void cameraUpdate();
    J hudViewport() const;
    J hudCamera(const J &bounds) const;
    J hudVisibility(const J &bounds) const;
    void anchor(LuaHost &host,Node *node);
    void syncResources(LuaHost &host);
  public:
    J snapshot,basis,camera,report,resources;
    std::vector<Play3DVertex> mesh;
    std::vector<double> heights;
    Vec focus,viewport;
    double zoom;
    bool ready;
    Play3D();
    ~Play3D();
    void initialize(Renderer &renderer);
    void prepare(const J &plots,const J &world);
    void clear();
    void publish(LuaHost &host);
    void finishUIInitialization(LuaHost &host);
    void rememberAnchor(Node *node);
    void rebaseAnchor(Node *node) const;
    void tick(LuaHost &host);
    void focusPlot(int x,int y);
    void wheel(int delta);
    void pan(Vec distance);
    J world(const J &cube) const;
    Vec screen(int x,int y) const;
    J pick(Vec pixel) const;
    void draw(Renderer &renderer);
    unsigned drawCount() const;
};
Play3D *play3d();
J play3dWorldTuple(LuaHost &host,const J &cube);
J play3dSnapshotGeneration(const J &effects,bool pending,const J &viewer);
void play3dOptions(const std::map<std::string,std::string> &args);
void play3dSelfTest();
void play3dCameraSelfTest(LuaHost &host);
}
