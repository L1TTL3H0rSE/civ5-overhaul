#pragma once
#include "lua_host.h"
namespace c3 {
bool c2bVector(Vfs &vfs, const std::string &family, const J &input, J &output);
J c2cVector(Vfs &vfs, const std::string &family, const J &input);
J c2dVector(Vfs &vfs, const std::string &family, const J &input);
J c2eVector(Vfs &vfs, const std::string &family, const J &input);
J c2fVector(Vfs &vfs, const std::string &family, const J &input);
void modEnableSelfTest();
J runVectors(Vfs &vfs, const J &document);
J loaderTests(Vfs &vfs, const std::string &spec);
} // namespace c3
