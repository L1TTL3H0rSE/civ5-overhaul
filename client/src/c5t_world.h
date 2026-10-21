#pragma once
#include "sv_draw.h"
struct lua_State;
namespace c3 {
class LuaHost;
// C5t stage 3: the strategic view as the live M3/M4 world (see c5t_world.cpp).
J c5tStrategicProjection(const J &basis, const J &camera, int height);
void c5tWorldBind(SvScene *scene, const J &camera);
bool c5tWorldActive();
J c5tWorldUpdate(UI &ui, LuaHost &lua);
void c5tWorldDraw(Renderer &renderer);
J c5tBannersDrawn(UI &ui);
int c5tLocationSelect(LuaHost &lua, lua_State *L);
J c5tMapClick(UI &ui, LuaHost &lua, Renderer &renderer);
J c5vStage3(UI &ui, LuaHost &lua, Renderer &renderer);
J c5zWorldInput(UI &ui, LuaHost &lua, Renderer &renderer, const MSG &message);  // C5z play
J c5zWorldSeen(UI &ui, LuaHost &lua, Renderer &renderer);
}
