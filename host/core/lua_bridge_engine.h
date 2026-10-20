#pragma once
#include "lua_gameevents.h"
#include "lua_response_state.h"
#include "lua_autosave_state.h"

struct Cl4FrameworkScript : ScriptSystem {
    lua_State* root;
    int threadRef;
    std::string failure;
    Cl4FrameworkScript() : root(NULL), threadRef(LUA_NOREF) {}
    lua_State* CreateLuaThread(const char* name) override {
        if (!root || strcmp(name, "VP_LUAAPI")) throw std::runtime_error("unexpected CL4 framework thread");
        lua_State* thread = lua_newthread(root);
        threadRef = luaL_ref(root, LUA_REGISTRYINDEX);
        lua_newtable(thread); lua_newtable(thread);
        lua_pushvalue(thread, LUA_GLOBALSINDEX); lua_setfield(thread, -2, "__index");
        lua_setmetatable(thread, -2); lua_replace(thread, LUA_GLOBALSINDEX);
        return thread;
    }
    void FreeLuaThread(lua_State* thread) override {
        // InitLuaFramework ignores luaL_dostring's code, so retain its actual stack error.
        if (lua_gettop(thread)) failure = lua_tostring(thread, -1) ? lua_tostring(thread, -1) : "VP framework left a non-string error";
        release();
    }
    void release() {
        if (root && threadRef != LUA_NOREF) luaL_unref(root, LUA_REGISTRYINDEX, threadRef);
        threadRef = LUA_NOREF;
    }
};

struct Cl8LeaderMessage {
    int player, state, animation, data;
    std::string text;
    Cl8LeaderMessage(int p, int s, const char* t, int a, int d)
        : player(p), state(s), animation(a), data(d), text(t ? t : "") {}
};

struct Cl4Engine : Engine {
    Cl4FrameworkScript framework;
    Cl8ScriptSystem hooks;
    Cl8PendingResponse response;
    bool frameworkActive;
    bool autosaveEnabled;
    unsigned autosaveSequence;
    std::deque<Cl9AutoSaveRequest> autosaveRequests;
    bool pendingLuaEnabled, leaderRootUp;
    bool choiceLuaEnabled, choiceResponseActive, choiceResponseInvalid, choiceClearCities;
    std::vector<std::string> choiceRequests;
    int choiceSelectPlayer, choiceSelectUnit;  // CL18: a UI.SelectUnit staged inside a choice response
    int choiceSelectCity;  // CL26 (C5u Q3): a UI.SelectCity staged inside a choice response
    bool progressExecuting, opinionRead;
    int progressRef;
    std::deque<Cl8LeaderMessage> leaderMessages;
    // CL22 (row 48): the answered speaker's in-response reply (VP DiscussionDialog shows it; its BackButton closes the screen).
    // replyPlayer >= 0 while the reply window is open: replyPending entries at the FIFO head await delivery, replyState is
    // the state of the last delivered one (-1 before delivery).
    int replyPlayer, replyState, replyPending;
    Cl4Engine() : replyPlayer(-1), replyState(-1), replyPending(0), frameworkActive(false), autosaveEnabled(false), autosaveSequence(0), pendingLuaEnabled(false), leaderRootUp(false), choiceLuaEnabled(false), choiceResponseActive(false), choiceResponseInvalid(false), choiceClearCities(false), choiceSelectPlayer(-1), choiceSelectUnit(-1), choiceSelectCity(-1), progressExecuting(false), opinionRead(false), progressRef(LUA_NOREF) {}
    void GameplayDiplomacyAILeaderMessage(PlayerTypes player, DiploUIStateTypes state, const char* message,
                                         LeaderheadAnimationTypes animation, int data) override {
        Engine::GameplayDiplomacyAILeaderMessage(player, state, message, animation, data);
        if (pendingLuaEnabled && g.status != "fail") {
            leaderMessages.push_back(Cl8LeaderMessage(player, state, message, animation, data));
            cl3events::Event event("engine", "CL22.LeaderMessageQueued");   // CL22: FIFO position of each queued message
            event.arg("player", "PlayerTypes", cl3events::integer(player));
            event.arg("state", "DiploUIStateTypes", cl3events::integer(state));
            event.arg("size", "int", cl3events::integer((int)leaderMessages.size())); event.emit();
        }
    }
    ICvEngineScriptSystem1* GetScriptSystem() override {
        return frameworkActive ? &framework : hooks.root ? &hooks : Engine::GetScriptSystem();
    }
    // CL18: CvLuaGame::lIsProcessingMessages (CP ActionInfoPanel OnEndTurnLeftClicked). This engine applies game-core
    // messages synchronously inside civ5core_submit/end_turn; attached client Lua that reaches the native outside the
    // guarded busy states therefore never runs while one is applied (interim; the exe's message queue is not inspected).
    bool IsProcessingGameCoreMessages() override { return ui.clientUiEnabled ? false : Engine::IsProcessingGameCoreMessages(); }
    bool altKey() override { return ui.clientUiEnabled ? ui.alt : Engine::altKey(); }
    bool shiftKey() override { return ui.clientUiEnabled ? ui.shift : Engine::shiftKey(); }
    bool ctrlKey() override { return ui.clientUiEnabled ? ui.ctrl : Engine::ctrlKey(); }
    void AutoSave(bool initial, bool postTurn) override {
        if(autosaveEnabled) {
            if(autosaveRequests.size()>=4096 || autosaveSequence==UINT_MAX) {
                fail("CL9 autosave request queue exceeded its bound");return;
            }
            CvInterfacePtr<ICvGame1> game(ctx->GetGame());
            autosaveRequests.push_back(Cl9AutoSaveRequest(initial,postTurn,game->GetGameTurn(),game->GetActivePlayer(),++autosaveSequence));
        }
        if (ui.clientUiEnabled) {
            cl3events::Event event("engine", "engine.AutoSave");
            event.arg("initial", "bool", cl3events::boolean(initial));
            event.arg("postTurn", "bool", cl3events::boolean(postTurn)); event.emit();
        }
        Engine::AutoSave(initial, postTurn);
    }
};
