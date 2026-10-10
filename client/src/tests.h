#pragma once
#include "lua_host.h"
namespace c3 {
J runVectors(Vfs &vfs, const J &document);
J loaderTests(Vfs &vfs, const std::string &spec);
} // namespace c3
