#pragma once
#include "sv.h"
namespace c3 {
bool svHandleKey(LuaHost &lua,Node *receiver,int key,bool ctrl,bool alt,bool shift);
J svCityHit(const J &rectangles,Vec point);
}
