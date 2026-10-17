// These thunks are linked into our open VP DLL; no VP source or patch is changed.
#include "CvGameCoreDLLPCH.h"
#include "CvNotifications.h"
#include "Lua/CvLuaSupport.h"
#include "../cl5_turn_native.cpp"
#include "../cl5_native.cpp"
#include "../cl5_lab.cpp"
#include "../cl9_probe/lab.cpp"
#include "../cl5_readback.cpp"
#include "../cl12_probe/native.cpp"
#include "../cl7_native.cpp"
#include "../cl7_readback.cpp"
#include "../cl7_probe/lab.cpp"
#include "../cl6_probe/selection_lab.cpp"
#include "../cl8_native.cpp"

extern "C" __declspec(dllexport) void Civ5CL4UpdateNotifications(int player) {
    GET_PLAYER((PlayerTypes)player).GetNotifications()->Update();
}

extern "C" __declspec(dllexport) void Civ5CL4InitLuaFramework() {
    LuaSupport::InitLuaFramework();
}
