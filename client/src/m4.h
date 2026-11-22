#pragma once
#include "lua_host.h"
namespace c3 {
std::string m4Root(const J &profile);
std::string m4Path(const std::string &root, const std::string &path, bool existing);
void m4Name(const std::string &name);
J m4Header(const std::string &root, const std::string &path);
J m4List(const std::string &root, bool automatic);
J m4Client(const std::string &root, const std::string &path);
void m4Producer(const J &profile, const J &client);  // the checkpoint was written by this bundle and DATA
J m4Save(LuaHost &lua, const std::string &name, const std::string &kind, bool confirmed);
void m4Delete(const std::string &root, const std::string &path);
int m4Provider(LuaHost &lua, lua_State *L, Node *node, const std::string &name);
bool m4ProviderKnown(const std::string &name);
void m4PlayFrontSources(J &profile);
void m4SelfTest();
void m4ObservationSelfTest();
J m4ReadMapPreferences(const J &profile);
void m4WriteMapPreferences(const J &profile,const J &values);
bool m4AutosaveIntent(const J &profile, bool m3, const char *saveFlag);
void m4RequireSaveSuccess(const J &state, const std::string &name);
void m4Error(LuaHost &lua, const std::string &error);
class SvScene;
bool m4WindowInput(LuaHost &lua, const MSG &message);
void m4Interact(UI &ui, LuaHost &lua, Renderer &renderer, SvScene &scene, const std::string &scenario);
void m4PrepareReload(LuaHost &lua);
int runM4(const std::map<std::string,std::string> &args,const J &profile,Vec physical);
}
