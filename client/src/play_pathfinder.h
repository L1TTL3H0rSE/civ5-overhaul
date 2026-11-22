#pragma once
#include "lua_host.h"
namespace c3 {
int playSendPathfinderUpdate(LuaHost &host, lua_State *L);
void playPublishPathfinderUpdate(LuaHost &host, const J &path);
void playPathfinderSelfTest(LuaHost &host, Node *context);
}
