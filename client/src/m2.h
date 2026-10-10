#pragma once
#include "lua_host.h"
namespace c3 {
int runM2(const std::map<std::string, std::string> &args, const J &profile, Vec physical);
J runC4Vectors(Vfs &vfs, const J &document);
}
