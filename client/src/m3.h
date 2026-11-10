#pragma once
#include "common.h"
struct lua_State;
namespace c3 {
class LuaHost;
class UI;
class Renderer;
struct Node;
J commandStamp(const J &legal, unsigned long long generation);
std::string commandRequest(const J &legal, const J &stamp, unsigned long long generation,
    const std::string &type, int entity, int x, int y, const std::string &symbol);
void m3CommandSelfTest();
std::string m3ReplyFailure(const J &reply, bool nullReply, const std::string &error, bool endTurn);
std::string m3MissionCommand(const J &action, const J &mission);
// Shared post-sync action routing; the live entry retains core synchronization and predicates.
int m3HandleAction(LuaHost &host, lua_State *L);
int m3ActionCall(LuaHost &host, lua_State *L, const std::string &name);
void m3Interact(UI &ui, LuaHost &lua, Renderer &renderer);
void m3InputSelfTest(UI &ui, LuaHost &lua, Node *context);
void m3PopupSelfTest(UI &ui);
void m3InitializeSession(LuaHost &host);
bool m3IsPlayerKicked(const J &session, int player);
J c4lSessionVector(const J &input);
int m3UnitIcon(LuaHost &host, lua_State *L, int type, int owner, bool portrait);
void m3ProviderSelfTest();
void m3LoadDiplomacy(LuaHost &host);
J m3PendingStamp(const J &legal, unsigned long long generation);
std::string m3PendingRequest(const J &legal, const J &input, unsigned long long generation, const std::string &last);
void m3DispatchPending(LuaHost &host);
int m3DispatchReply(LuaHost &host);
J m3ReplyOpened(LuaHost &host);
int m3PendingCallback(LuaHost &host, lua_State *state, int argc);
void m3PlayAnswerInput(LuaHost &host, Node *control);  // C5z play
bool m3PlainInChoice(const std::string &xml, const std::string &id);
int m3ChoiceCallback(LuaHost &host, lua_State *state, int argc);
bool m3ChoiceResponseAccepted(const J &reply);
void m3ContinueTurn(LuaHost &host);
void m3InstallProgress(LuaHost &host, Renderer &renderer);
double m3Utc();
std::string m3EndTurnText(LuaHost &host);
void m3RouteTurnEnd(LuaHost &host);
}
