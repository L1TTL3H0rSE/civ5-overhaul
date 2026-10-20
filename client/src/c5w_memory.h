#pragma once
#include "common.h"
namespace c3 {
class LuaHost;
class UI;
class Renderer;
void c5wMemoryStart(Renderer *renderer);
J c5wMemoryMark(const std::string &stage, LuaHost *lua, UI *ui, Renderer *renderer, const J *report = NULL);
J c5wMemorySummary();
void c5wCompact(LuaHost &lua);
} // namespace c3
