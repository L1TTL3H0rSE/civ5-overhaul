#pragma once
#include "ui.h"
#include "database.h"
#include "c6_camera.h"
extern "C" {
#include <lauxlib.h>
#include <lua.h>
#include <lualib.h>
}
namespace c3 {
Node *luaControl(lua_State *L, int index);
J menuConstants();
J ordinaryResearchFields(const J &legal, const J &tuple);
J decodeMapHeader(const Bytes &bytes);
J mapPreviewFromHeader(const J &header, const J &info);
int modEnableStatus(const J &state, const J &candidate);
struct LuaContext {
    lua_State *thread;
    int threadRef, environment;
};
struct Subscription {
    Node *node;
    int ref;
};
struct PendingEvent {
    std::string name;
    J args;
    J request;
};
struct QueryCursor {
    Statement *statement;
    int table, store;
    bool exhausted, reusable;
    QueryCursor(Statement *s, int t = -1) : statement(s), table(t), store(-1), exhausted(false), reusable(t < 0) {}
};
struct InfoTable {
    std::string name;
    J columns;
    int cache;
};
class LuaHost : public Hooks {
    std::map<Node *, int> handles;
    static int call(lua_State *L);
    static int controlIndex(lua_State *L);
    static int providerIndex(lua_State *L);
    static int eventIndex(lua_State *L);
    static int readOnly(lua_State *L);
    static int rowIndex(lua_State *L);
    int dispatch(lua_State *L, Node *node, const std::string &name);
    void closure(lua_State *L, Node *node, const std::string &name, lua_CFunction fn = call);
    void proxy(lua_State *L, const char *library);
    void nativeEnvironment(lua_State *L, Node *node);
    void storeClosure(lua_State *L, Node *node, const std::string &name, int owner);
    void pushStore(lua_State *L, Node *node, Database *database);
    J value(lua_State *L, int index, int depth, bool diagnostic);

  public:
    UI &ui;
    C6Camera camera3d;
    std::vector<int> choiceCameraRequests; // Registry roots retired when the native choice response returns.
    lua_State *state;
    // Non-null only inside the bounded native AI-progress callback. Nested UI
    // listeners must stay on that coroutine and its native instruction budget.
    lua_State *callbackThread;
    std::map<Node *, LuaContext> contexts;
    int managerRef;
    int instanceTableRoots;
    std::map<std::string, int> services;
    std::map<std::string, std::vector<Subscription>> subscribers;
    std::vector<PendingEvent> pending;
    J calls;
    J executed;
    J lastFailure;
    J providerState, effects;
    std::set<std::string> coreGlobals;
    unsigned long long coreHandle;
    std::string coreFailure;
    bool frameworkReady;
    J pregame;
    std::vector<Database *> stores;
    std::vector<J> iterators;
    std::vector<size_t> iteratorPositions;
    Database *data;
    std::vector<QueryCursor> queries;
    std::vector<InfoTable> infoTables;
    bool closeRequested;
    unsigned sequence;
    // In-memory instrumentation chunks supplied only by the headless vector driver.
    std::map<std::string, std::string> includeFixtures;
    explicit LuaHost(UI &ui);
    ~LuaHost();
    void push(lua_State *L, const J &value);
    // Decision 130 ledger: an unresolved world Z issued by a provider or consumed by a world-position sink.
    void unresolvedZ(lua_State *L, Node *context, const std::string &api, const std::string &stage);
    J get(lua_State *L, int index, int depth = 0);
    J typed(lua_State *L, int index);
    static bool menuProvider(const std::string &name);
    static bool pregameProvider(const std::string &name);
    static bool optionsProvider(const std::string &name);
    static bool environmentProvider(const std::string &name);
    static bool loadedProvider(const std::string &name);
    static bool svProvider(const std::string &name);
    int svCall(lua_State *L, Node *node, const std::string &name);
    void svEnvironment(lua_State *L, Node *node);
    bool svEvent(lua_State *L, Node *node, const std::string &event, const std::string &method);
    int loadedCall(lua_State *L, Node *node, const std::string &name);
    int hudProviderCall(lua_State *L, Node *node, const std::string &name);
    int environmentCall(lua_State *L, const std::string &name);
    static bool localeProvider(const std::string &name);
    int localeCall(lua_State *L, const std::string &name);
    int unicodeCall(lua_State *L, const std::string &name);
    int audioCall(lua_State *L, const std::string &name);
    int tooltipCall(lua_State *L, Node *node, const std::string &name);
    int options(lua_State *L, const std::string &name);
    int preGame(lua_State *L, Node *node, const std::string &name);
    void bootstrap();
    bool nativeEnabled() const;
    void nativeRuntime();
    int nativeRuntimeCall(lua_State *L, Node *node, const std::string &name);
    int nativeEventCall(lua_State *L, Node *node, const std::string &name);
    int nativeHandleCall(lua_State *L, Node *node, const std::string &name);
    int nativeUICall(lua_State *L, Node *node, const std::string &name);
    int nativeSettingsCall(lua_State *L, const std::string &name);
    void initializePlayMapPreferences();
    int nativeSessionCall(lua_State *L, const std::string &name);
    int nativeRenderCall(lua_State *L, Node *node, const std::string &name);
    int nativeYieldCall(lua_State *L, Node *node, const std::string &name);
    int nativeApplicationCall(lua_State *L, Node *node, const std::string &name);
    void initializeArtInfo();
    void refreshArtInfo(const std::string &family = "");
    void refreshCoreUI();
    J coreCommand(const std::string &type, int unit, int x, int y, const std::string &symbol);
    void consumeNativeEvent(const PendingEvent &event);
    void prepareCoreUI();
    void initializeCoreFramework();
    void registerCoreContext(Node *node);
    void syncCoreInput();
    void pumpCoreCallbacks(bool update);
    void deliverResumeRow(J &row, const std::string &event, const J &args);
    void checkCoreBridges();
    void installCL6Providers();
    void installCL8Providers();
    void checkCL6Providers();
    void checkCL5Commands();
    void sendResearch(const J &tuple);
    void loadPreGameSettings(const std::string &phase);
    void resetSlots();
    void setMapScript(const std::string &path);
    void setWorldSize(int world);
    void setGameSpeed(int speed);
    J &slot(int id);
    J dataRow(const std::string &table, const J &key);
    int define(const std::string &name);
    int menu(lua_State *L, Node *node, const std::string &name);
    std::string versionInfo();
    int database(lua_State *L, Node *node, const std::string &name);
    Database &dataView();
    void row(lua_State *L, Node *node, const J &value, const J &columns, int table = -1);
    J modRows(const std::string &sql, const J &args = J::array());
    J mapPreview(const std::string &file);
    J enabledModPairs();
    int canEnableMod(const J &candidate);
    void control(lua_State *L, Node *node);
    void fillInstance(lua_State *L, int table, Node *node);
    void environment(Node *node);
    bool execute(Node *node, const std::string &bytes, const std::string &name);
    J evaluate(Node *node, const std::string &source);
    J invoke(Node *node, int ref, const J &args);
    double tooltipDelay() const;
    bool backgroundCallbacksReady(Node *updateContext = NULL) const;
    void releaseCallback(int ref);
    void initialize(Node *node);
    void cleanup(Node *node);
    void dispatchEvent(const std::string &name, const J &args);
    void dispatchLuaEvent(lua_State *L, const std::string &name, int first, Node *local = NULL);
    void pump();
    J include(Node *node, const std::string &pattern, bool all);
};
void mapPreviewSelfTest(LuaHost &lua, Node *context);
void c4lQueryObservationStart(LuaHost &host);
void c4lQueryCensus(LuaHost &host,const std::string &phase);
} // namespace c3
