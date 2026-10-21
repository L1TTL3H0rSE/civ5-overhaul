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
  public:
    J report;
    SvScene() : art(NULL), zoom(0), hd(true), report(J::object()) {}
    ~SvScene() { delete art; }
    void initializeRenderer(Renderer &renderer) { pipeline.initialize(renderer); }
    void prepare(UI &ui, const J &snapshot, const J &camera);
    void draw(Renderer &renderer);
    const J &drawList() const { return draws; }  // C5w: memory journal
    const SvArt *artCache() const { return art; }
};
}
