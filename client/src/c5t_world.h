#pragma once
#include "sv_draw.h"
struct lua_State;
namespace c3 {
class LuaHost;
// Shared live/diagnostic HUD gesture routing; no renderer or core operation.
class C5tMouseRoute {
    bool leftHud=false, rightHud=false, rightCancelled=false;
  public:
    bool hud(UI &ui, unsigned message, Vec logical);
    // Returns true only for an unconsumed right release eligible for the world move.
    bool input(UI &ui, const MSG &message, Vec logical, bool &hudConsumed, bool &handled, Node *&handler);
};
// C5t stage 3: the strategic view as the live M3/M4 world (see c5t_world.cpp).
J c5tStrategicProjection(const J &basis, const J &camera, int height);
void c5tWorldBind(SvScene *scene, const J &camera, LuaHost *playOwner = NULL);
// Returns false only when this host has no own PLAY scene; legacy providers remain qualified separately.
bool c5tResourceHit(LuaHost &lua, bool &hit);
bool c5tWorldActive();
J c5tWorldUpdate(UI &ui, LuaHost &lua);
void c5tWorldDraw(Renderer &renderer);
J c5tBannersDrawn(UI &ui);
int c5tLocationSelect(LuaHost &lua, lua_State *L);
J c5tMapClick(UI &ui, LuaHost &lua, Renderer &renderer);
J c5vStage3(UI &ui, LuaHost &lua, Renderer &renderer);
J c5zWorldInput(UI &ui, LuaHost &lua, Renderer &renderer, const MSG &message);  // C5z play
J c5zWorldSeen(UI &ui, LuaHost &lua, Renderer &renderer,const J *legal,const J &head);
}
