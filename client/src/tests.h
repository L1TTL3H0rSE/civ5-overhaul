#pragma once
#include "lua_host.h"
namespace c3 {
bool c2bVector(Vfs &vfs, const std::string &family, const J &input, J &output);
J runVectors(Vfs &vfs, const J &document);
J loaderTests(Vfs &vfs, const std::string &spec);
} // namespace c3
