#pragma once
#include "m2.h"
namespace c3 {
J runSvVectors(Vfs &vfs, const J &document);
void svInitialize(LuaHost &lua);
void svViewEvent(LuaHost &lua, bool strategic, bool showCityBanners);
bool svHover(LuaHost &lua, const J &rawGrid, bool enabled);
}
