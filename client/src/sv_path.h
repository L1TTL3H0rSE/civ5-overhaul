#pragma once
#include "sv_session.h"
namespace c3 {
J svReadPath(LuaHost &lua,int player,int unit,int x,int y,int maxTurns);
void svCheckReads(SvSession &session,LuaHost &lua);
}
