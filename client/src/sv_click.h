#pragma once
#include "sv_session.h"
#include "sv_draw.h"
namespace c3 {
J svPick(const J &input);
bool svMapActionCandidate(bool cameraQualified,const std::string &owner);
void svInteract(const std::map<std::string,std::string> &args,UI &ui,LuaHost &lua,SvSession &session,SvScene &scene,Renderer &renderer);
}
