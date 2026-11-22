#pragma once
#include "common.h"
namespace c3 {
class LuaHost;
class UI;
class Renderer;
void c5wMemoryStart(Renderer *renderer);
void c5wMemoryDetach(Renderer *renderer);  // ~Renderer: the sampler stops reading it
J c5wMemoryMark(const std::string &stage, LuaHost *lua, UI *ui, Renderer *renderer, const J *report = NULL);
J c5wMemorySummary();
void c5wCompact(LuaHost &lua);
void c5wCompactStartupCalls(LuaHost &lua); // After raw startup calls are persisted; leaves effect streams untouched.
void c5wSpillCoreEvents(LuaHost &lua);
void c5wMemorySelfTest();
double c5wJBytes(const J &value);
void c5wAttributeLoaded();
} // namespace c3
