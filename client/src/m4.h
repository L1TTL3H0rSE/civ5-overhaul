#pragma once
#include "lua_host.h"
namespace c3 {
std::string m4Root(const J &profile);
std::string m4Path(const std::string &root, const std::string &path, bool existing);
void m4Name(const std::string &name);
J m4Header(const std::string &root, const std::string &path);
J m4List(const std::string &root, bool automatic);
J m4Save(LuaHost &lua, const std::string &name, const std::string &kind, bool confirmed);
void m4Delete(const std::string &root, const std::string &path);
int m4Provider(LuaHost &lua, lua_State *L, Node *node, const std::string &name);
void m4SelfTest();
void m4Error(LuaHost &lua, const std::string &error);
}
