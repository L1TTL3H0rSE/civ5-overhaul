#pragma once
#include "sv_art.h"
#include "sv_geometry.h"
#include "sv_pipeline.h"
namespace c3 {
class SvScene {
    SvArt *art;
    J draws;
    Vec viewport, pan;
    double zoom;
    bool hd;
    SvPipeline pipeline;
    UI *preparedOwner = NULL;
    bool resourceReady = false;
    J preparedOptions;
    std::vector<std::pair<Rect,const Texture *>> resourceIcons;
    void resourceIcon(const Rect &rect,const Texture &texture) { resourceIcons.push_back(std::make_pair(rect,&texture)); }
    void resourcesPrepared(UI &ui,const J &sv);
    friend void c5tResourceHitSelfTest(LuaHost &lua);
  public:
    J report;
    SvScene() : art(NULL), zoom(0), hd(true), report(J::object()) {}
    ~SvScene() { delete art; }
    void initializeRenderer(Renderer &renderer) { pipeline.initialize(renderer); }
    void prepare(UI &ui, const J &snapshot, const J &camera);
    void draw(Renderer &renderer);
    void invalidateResourceHit() { resourceReady=false;resourceIcons.clear(); }
    bool preparedFor(const UI &ui) const { return resourceReady && preparedOwner==&ui; }
    bool optionsCurrent(const J &sv) const;
    bool resourceHit(Vec pixel) const;
    const J &drawList() const { return draws; }  // C5w: memory journal
    const SvArt *artCache() const { return art; }
};
}
