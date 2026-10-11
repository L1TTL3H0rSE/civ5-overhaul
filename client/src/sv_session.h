#pragma once
#include "sv.h"
#include "../../host/core/civ5core64.h"
namespace c3 {
// Borrows M2's core and Lua state; the legal list owns command sequencing.
class SvSession {
    civ5core_handle handle;
    LuaHost *lua;
    decltype(&civ5core_observe) observe;
    decltype(&civ5core_legal_commands) legalCommands;
    decltype(&civ5core_submit) submit;
    decltype(&civ5core_end_turn) endTurn;
    decltype(&civ5core_drain_events) drainEvents;
    decltype(&civ5core_last_error) lastError;
    J choices;
    J observation;
    size_t choice;
    unsigned eventSequence;
    std::string callbackError;
    J copied(const char *json);
    static void progress(void *user, const char *json);
    void drain();
    void answerPending();
  public:
    J report, plots, legal;
    SvSession();
    ~SvSession();
    void start(civ5core_handle core, LuaHost &host, const J &profile, bool commandExperiment = false);
    void refresh();
    void verifyReadOnly();
    // Explicit intent identity; native C4 head-selection coherence still needs the CL4 bridge.
    J command(int selectedPlayer, int selectedUnit, int turn, const std::string &type, int x, int y);
    bool active() const { return lua != NULL; }
};
J svRoot(LuaHost &lua, const std::string &code);
J svPlotSnapshot(LuaHost &lua);
}
