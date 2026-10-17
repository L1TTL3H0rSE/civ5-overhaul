/*  Headless host for the Vox Populi DLL: loads CvGameCore_Expansion2.dll the way the game does and plays the engine
    for it. Contract (command line, stages, result.json, exit codes): CONTRACT.md.

    Every engine method the DLL calls either lands in an override below (implemented), in a counted no-op listed in
    engine_policy.txt, or in an unsupported stub that fails the run (stubs.h is generated from the policy). */
#include "CvGameCoreDLLPCH.h"           // the DLL's own precompiled header: every type the interfaces mention
#include "CvDllInterfaces2.h"
#include "ICvDLLDatabaseUtility.h"
#include <lua.hpp>
#include <intrin.h>
#include <cstdio>
#include <io.h>
#include <climits>
#include <map>
#include <vector>
#include <algorithm>
#include <fstream>
#include <sstream>
#include "mod_registry.h"
#include "stream_trace.h"
static ModRegistry activatedMods;
#ifdef CIV5_HOST_X64
#include "r1_journal.h"
#include "cl9_perf.h"
#include "save_history.h"
#define R1_ICV(name) cl9perf::Scope cl9InterfaceScope(cl9perf::Interface); r1_call(name);
#define CL9_SCOPE(name) cl9perf::Scope cl9PhaseScope(cl9perf::name);
#else
#define R1_ICV(name)
#define CL9_SCOPE(name)
#endif

std::string g_logDir;                                   // where fireworks.cpp puts the DLL's log files
bool loadSave(ICvGameContext1* ctx, const char* path, std::string& error);         // save.cpp
#ifdef CIV5_HOST_X64
bool prepareRuntimeSave(const char*, const char*, const char*, const char*, const char*, const char*, std::string&);
void configureRuntimeSaveVersion(unsigned);
bool writeRuntimeSave(ICvGameContext1*, const char*, std::string&, int completedAITurn);
bool writePrivateRuntimeSave(ICvGameContext1*,const char*,std::string&);
#endif
static bool readOnlyScalar(lua_State* L, const std::string& expression, int& value);

// ---- run state and result.json -------------------------------------------------------------------------------
static const char* const kStages[] = { "init", "create", "load", "validate", "command", "turn", "snapshot", "teardown" };
static const char* const kInputs[] = { "dll", "db", "text", "save", "map", "actions", "mods" };
struct QueuedIntroduction {
    int from, to;
    std::string message, provenance;
};

static struct Run {
    std::map<std::string, std::string> args;            // --key value
    std::map<std::string, std::string> stages;          // name -> pass|fail|skipped|running
    std::string current;                                // stage in progress
    std::string status;                                 // running|pass|fail
    std::string errStage, errMsg;
    std::vector<std::string> asserts, snapshots;
    std::map<std::string, int> calls, unsupported;
    int turn, alive, movedUnit, movesAfterCommand, commandSequence;
    int combatSequence, combatAttackerPlayer, combatAttackerUnit, combatDefenderPlayer, combatDefenderUnit;
    int combatFinalAttacker, combatFinalDefender;
    std::string lastCombat;
    std::vector<std::string> combatEvents; // ponytail: bounded experiments; use a stream cursor if long games need less snapshot history
    std::vector<std::pair<int, int> > lethalCombatUnits;
    std::vector<std::string> cityDamageEvents;
    std::vector<std::string> productionRefunds;
    std::vector<int> observePlayers;
    int diplomacyFrom, diplomacyTo, diplomacyState, diplomacyTarget;
    bool diplomacyResponding;
    bool diplomacyIntroduction, insideNativeUpdate;
    unsigned nativeUpdateSerial, introductionUpdate;
    std::vector<QueuedIntroduction> introductions;
    std::string diplomacyMessage, diplomacyReply, diplomacyRawMessage, diplomacyTextProvenance, tradeItems, tradeResult;
    int aiTurnEnded[MAX_PLAYERS];
    DWORD t0;
    Run() : status("running"), turn(-1), alive(-1), movedUnit(-1), movesAfterCommand(0), commandSequence(0),
        combatSequence(0), combatAttackerPlayer(-1), combatAttackerUnit(-1), combatDefenderPlayer(-1), combatDefenderUnit(-1),
        combatFinalAttacker(-1), combatFinalDefender(-1), lastCombat("null"), diplomacyFrom(-1), diplomacyTo(-1), diplomacyState(-1), diplomacyTarget(-1), diplomacyResponding(false),
        diplomacyIntroduction(false), insideNativeUpdate(false), nativeUpdateSerial(0), introductionUpdate(0), t0(GetTickCount()) { std::fill(aiTurnEnded, aiTurnEnded + MAX_PLAYERS, -1); }
    const char* arg(const char* k, const char* def = "") { std::map<std::string, std::string>::iterator it = args.find(k); return it == args.end() ? def : it->second.c_str(); }
} g;

#ifdef CIV5_HOST_X64
static void captureSelection(RuntimeSaveHistory&);
static void restoreSelection(const RuntimeSaveHistory&);
RuntimeSaveHistory captureRuntimeSaveHistory() {
    RuntimeSaveHistory history;
    history.combat = g.combatEvents; history.cityDamage = g.cityDamageEvents;
    captureSelection(history);
    return history;
}

void restoreRuntimeSaveHistory(const RuntimeSaveHistory& history) {
    g.combatEvents = history.combat; g.cityDamageEvents = history.cityDamage;
    restoreSelection(history);
    g.combatSequence = (int)g.combatEvents.size();
    g.lastCombat = g.combatEvents.empty() ? "null" : g.combatEvents.back();
}
#endif

static std::string jstr(const std::string& s) {
    std::string o = "\"";
    for (size_t i = 0; i < s.size(); ++i) {
        unsigned char c = s[i];
        if (c == '"' || c == '\\') { o += '\\'; o += c; }
        else if (c == '\n') o += "\\n";
        else if (c == '\r') o += "\\r";
        else if (c == '\t') o += "\\t";
        else if (c < 32) { char b[8]; sprintf(b, "\\u%04x", c); o += b; }
        else o += c;
    }
    return o + "\"";
}

static std::string num(int v) { char b[16]; sprintf(b, "%d", v); return b; }       // VC9's STL has no to_string

#include "core/events.h"
#include "stubs.h"

#ifdef CIV5_HOST_X64
bool CvAssertDlg(const char* expr, const char* file, unsigned line, bool& ignore, const char* message) {
    std::string args = "[" + jstr(expr ? expr : "") + "," + jstr(file ? file : "") + "," + num(line)
        + "," + (ignore ? "true" : "false") + "," + jstr(message ? message : "") + "]";
    r1_unsupported("host.CvAssertDlg", args.c_str());
}
#endif

static std::string jmap(const std::map<std::string, int>& m) {
    std::string o = "{";
    for (std::map<std::string, int>::const_iterator it = m.begin(); it != m.end(); ++it)
        o += (it == m.begin() ? "" : ", ") + jstr(it->first) + ": " + num(it->second);
    return o + "}";
}

static std::string jlist(const std::vector<std::string>& v) {
    std::string o = "[";
    for (size_t i = 0; i < v.size(); ++i) o += (i ? ", " : "") + jstr(v[i]);
    return o + "]";
}

static void fail(const std::string& msg);

// Ordered protocol records, deliberately without wall-clock alignment.
static bool journal(ICvGameContext1* ctx, const char* phase, int player, int unit,
                    const char* type, const std::string& params) {
    FILE* f = fopen((std::string(g.arg("out")) + "\\commands.jsonl").c_str(), "a");
    if (!f) { fail("cannot write command journal"); return false; }
    int wrote = fprintf(f, "{\"seq\":%d,\"turn\":%d,\"phase\":%s,\"player\":%d,\"unit\":%d,\"type\":%s,\"params\":%s}\n",
            ++g.commandSequence, CvInterfacePtr<ICvGame1>(ctx->GetGame())->GetGameTurn(), jstr(phase).c_str(), player, unit, jstr(type).c_str(), params.c_str());
    if (fclose(f) || wrote < 0) { fail("command journal write failed"); return false; }
    return true;
}

// Rewritten at every stage change; a crash leaves the stage that was running. Written whole, then renamed.
static void writeResult() {
    std::string out = g.arg("out");
    if (out.empty()) return;
    std::string j = "{\"mode\": " + jstr(g.arg("mode")) + ", \"status\": " + jstr(g.status) + ",\n \"stages\": {";
    for (size_t i = 0; i < sizeof kStages / sizeof *kStages; ++i) {
        std::map<std::string, std::string>::iterator it = g.stages.find(kStages[i]);
        j += std::string(i ? ", " : "") + jstr(kStages[i]) + ": " + jstr(it == g.stages.end() ? "skipped" : it->second);
    }
    j += "},\n \"error\": " + (g.errMsg.empty() ? std::string("null") : "{\"stage\": " + jstr(g.errStage) + ", \"message\": " + jstr(g.errMsg) + "}");
    j += ",\n \"asserts\": " + jlist(g.asserts) + ",\n \"unsupported_calls\": " + jmap(g.unsupported) + ",\n \"engine_calls\": " + jmap(g.calls);
    j += ",\n \"injected\": " + (std::string(g.arg("inject")).empty() ? std::string("null") : jstr(g.arg("inject")));
    j += ",\n \"game\": {\"turn\": " + num(g.turn) + ", \"players_alive\": " + num(g.alive) + "}";
    j += ",\n \"snapshots\": " + jlist(g.snapshots) + ",\n \"inputs\": {";
    for (size_t i = 0; i < sizeof kInputs / sizeof *kInputs; ++i) j += std::string(i ? ", " : "") + jstr(kInputs[i]) + ": " + jstr(g.arg(kInputs[i]));
    j += "},\n \"elapsed_ms\": " + num(GetTickCount() - g.t0) + "}\n";
    std::string path = out + "\\result.json", tmp = path + ".tmp";
    FILE* f = fopen(tmp.c_str(), "wb");
    if (!f) return;
    fwrite(j.data(), 1, j.size(), f);
    fclose(f);
    for (int i = 0; i < 50 && !MoveFileExA(tmp.c_str(), path.c_str(), MOVEFILE_REPLACE_EXISTING); ++i) Sleep(20);   // a reader may hold the old file briefly
    if (GetFileAttributesA(tmp.c_str()) != INVALID_FILE_ATTRIBUTES) {       // still held: last resort, write in place
        f = fopen(path.c_str(), "wb");
        if (f) { fwrite(j.data(), 1, j.size(), f); fclose(f); DeleteFileA(tmp.c_str()); }
    }
}

static void fail(const std::string& msg) {               // first failure wins; later ones are only printed
    printf("FAIL [%s]: %s\n", g.current.c_str(), msg.c_str());
    if (g.errMsg.empty()) { g.errStage = g.current; g.errMsg = msg; }
    else if (g.errStage.empty()) g.errStage = g.current;
    if (!g.current.empty()) g.stages[g.current] = "fail";
    g.status = "fail";
    writeResult();
}

static void stageBegin(const char* name) { g.current = name; g.stages[name] = "running"; printf("== %s\n", name); writeResult(); }

// true when the run may go on to the next stage
static bool stageEnd(bool ok, const std::string& err = "") {
    if (!ok) fail(err.empty() ? "stage reported failure" : err);
    bool good = g.stages[g.current] == "running";
    if (good) g.stages[g.current] = "pass";
    g.current.clear();
    writeResult();
    return good;
}

void engineNoop(const char* name) {
#ifdef CIV5_HOST_X64
    r1_call(name);
#endif
    ++g.calls[name];
}

static void luaError(const char* where, const char* msg) {     // a Lua error anywhere is a failed stage: the DLL itself ignores most of them
    ++g.calls["lua.error"];
    fail(std::string("lua error in ") + where + ": " + (msg ? msg : "?"));
}

void engineUnsupported(const char* name) {
#ifdef CIV5_HOST_X64
    r1_unsupported(name);
#endif
    ++g.calls[name];
    if (++g.unsupported[name] == 1) fail(std::string("unsupported engine call ") + name);
    if (!strcmp(g.arg("profile"), "big-43")) {
        // Do not return a generated default or uninitialize a partially advanced unsupported round.
        TerminateProcess(GetCurrentProcess(), 78);
        __assume(0);
    }
}

// The DLL's assert handler shows a MessageBox (Cancel = exit, OK = continue and ignore). Its import of MessageBoxA
// is pointed here: record, fail the stage, and answer Cancel so the DLL traps itself - unless the message is
// allow-listed in engine_policy.txt. Unattended runs never stop on a dialog and never continue silently.
static int WINAPI quietMessageBox(HWND, LPCSTR text, LPCSTR caption, UINT) {
    // keep the "Detailed information" block (Message / Expression / File / Line), or the crash details of the DLL's
    // crash handler, which also comes through here before the process dies
    std::string m(text ? text : "");
    const char* keys[] = { "Detailed information:\n", "--Crash details--\n" };
    for (int k = 0; k < 2; ++k) { size_t at = m.find(keys[k]); if (at != std::string::npos) { m = m.substr(at + strlen(keys[k])); break; } }
    size_t end = m.find("\n==="); if (end != std::string::npos) m.resize(end);
    while (!m.empty() && m[m.size() - 1] == '\n') m.resize(m.size() - 1);
    for (size_t i = 0; (i = m.find('\n', i)) != std::string::npos; ++i) m.replace(i, 1, "; ");
    bool crash = text && strstr(text, "--Crash details--");
    g.asserts.push_back(m);
    FILE* f = fopen((g_logDir + "\\asserts.log").c_str(), "a");
    if (f) { fprintf(f, "[%s] %s\n", caption, text); fclose(f); }
    for (const char* const* a = kAssertAllow; *a; ++a)
        if (!crash && m.find(*a) != std::string::npos) { printf("assert (allowed): %s\n", m.c_str()); writeResult(); return 1; }   // IDOK
    fail((crash ? "crash: " : "assert: ") + m);
    return 2;                                           // IDCANCEL: the DLL fires its own trap (exit 0xC000001D)
}

// Points one named import of the DLL at a host function; returns how many slots were redirected.
static int redirectImport(HMODULE h, const char* module, const char* name, void* to) {
    int patched = 0;
    BYTE* base = (BYTE*)h;
    IMAGE_NT_HEADERS* nt = (IMAGE_NT_HEADERS*)(base + ((IMAGE_DOS_HEADER*)base)->e_lfanew);
    IMAGE_DATA_DIRECTORY dir = nt->OptionalHeader.DataDirectory[IMAGE_DIRECTORY_ENTRY_IMPORT];
    for (IMAGE_IMPORT_DESCRIPTOR* imp = (IMAGE_IMPORT_DESCRIPTOR*)(base + dir.VirtualAddress); imp->Name; ++imp) {
        if (_stricmp((char*)(base + imp->Name), module)) continue;
        IMAGE_THUNK_DATA* names = (IMAGE_THUNK_DATA*)(base + imp->OriginalFirstThunk);
        IMAGE_THUNK_DATA* addrs = (IMAGE_THUNK_DATA*)(base + imp->FirstThunk);
        for (; names->u1.AddressOfData; ++names, ++addrs) {
            if (names->u1.Ordinal & IMAGE_ORDINAL_FLAG) continue;
            if (strcmp((char*)((IMAGE_IMPORT_BY_NAME*)(base + names->u1.AddressOfData))->Name, name)) continue;
            DWORD old;
            VirtualProtect(&addrs->u1.Function, sizeof(void*), PAGE_READWRITE, &old);
#ifdef CIV5_HOST_X64
            addrs->u1.Function = (ULONG_PTR)to; // The AMD64 IAT must retain the complete function address.
#else
            addrs->u1.Function = (DWORD)to;
#endif
            VirtualProtect(&addrs->u1.Function, sizeof(void*), old, &old);
            ++patched;
        }
    }
    return patched;
}

// The game id (CvGame::init) is a fresh GUID per game, kept only to correlate statistics; a repeatable one lets the
// serialized CvGame block (which also holds the game's RNGs) be compared across runs.
static HRESULT WINAPI sequentialGuid(GUID* g) {
    static unsigned n = 0;
    memset(g, 0, sizeof *g);
    g->Data1 = ++n;
    return S_OK;
}

// ---- the engine as the DLL sees it ------------------------------------------------------------------------------
static bool same(const GUID& a, const GUID& b) { return memcmp(&a, &b, sizeof(GUID)) == 0; }

// Arguments of a Lua hook call, as the DLL builds them (CvLuaArgsHandle).
struct Args : ICvEngineScriptSystemArgs1 {
    struct V { ArgType t; bool b; int i; float f; std::string s; };
    std::vector<V> v;
    unsigned push(ArgType t, bool b = false, int i = 0, float f = 0, const std::string& s = "") { V x = { t, b, i, f, s }; v.push_back(x); return v.size(); }
    unsigned int Push(bool b) override { R1_ICV("args.Push") return push(ARGTYPE_BOOL, b); }
    unsigned int Push(const char* s, size_t n) override { R1_ICV("args.Push") return push(ARGTYPE_STRING, false, 0, 0, std::string(s, n)); }
    unsigned int Push(int i) override { R1_ICV("args.Push") return push(ARGTYPE_INT, false, i); }
    unsigned int Push(float f) override { R1_ICV("args.Push") return push(ARGTYPE_FLOAT, false, 0, f); }
    unsigned int PushNULL() override { R1_ICV("args.PushNULL") return push(ARGTYPE_NULL); }
    unsigned int Count() override { R1_ICV("args.Count") return v.size(); }
    ArgType GetType(unsigned i) override { R1_ICV("args.GetType") return i < v.size() ? v[i].t : ARGTYPE_NONE; }
    bool GetBool(unsigned i, bool& b) override { R1_ICV("args.GetBool") if (i >= v.size() || v[i].t != ARGTYPE_BOOL) return false; b = v[i].b; return true; }
    bool GetFloat(unsigned i, float& f) override { R1_ICV("args.GetFloat") if (i >= v.size() || v[i].t != ARGTYPE_FLOAT) return false; f = v[i].f; return true; }
    bool GetInt(unsigned i, int& x) override { R1_ICV("args.GetInt") if (i >= v.size() || v[i].t != ARGTYPE_INT) return false; x = v[i].i; return true; }
    bool GetString(unsigned i, char*& s) override { R1_ICV("args.GetString") if (i >= v.size() || v[i].t != ARGTYPE_STRING) return false; s = &v[i].s[0]; return true; }
    void pushAll(lua_State* L) {
        for (size_t i = 0; i < v.size(); ++i) switch (v[i].t) {
            case ARGTYPE_BOOL: lua_pushboolean(L, v[i].b); break;
            case ARGTYPE_INT: lua_pushinteger(L, v[i].i); break;
            case ARGTYPE_FLOAT: lua_pushnumber(L, v[i].f); break;
            case ARGTYPE_STRING: lua_pushlstring(L, v[i].s.data(), v[i].s.size()); break;
            default: lua_pushnil(L);
        }
    }
};

// GameEvents as the exe's Lua framework defines it: hooks the DLL fires, listeners mods add with .Add. The host loads
// no mod Lua, so no listener exists - each Call reports "not handled", exactly what the exe reports then.
static const char* const kGameEvents =
    "GameEvents = setmetatable({}, { __index = function(t, name)\n"
    "  local l = {}\n"
    "  local ev = { Add = function(f) l[#l + 1] = f end,\n"
    "    Call = function(...) local r for _, f in ipairs(l) do r = f(...) end return #l > 0, r end,\n"
    "    TestAll = function(...) for _, f in ipairs(l) do if not f(...) then return true, false end end return #l > 0, true end,\n"
    "    TestAny = function(...) for _, f in ipairs(l) do if f(...) then return true, true end end return #l > 0, false end,\n"
    "    Accumulate = function(...) local a = 0 for _, f in ipairs(l) do a = a + (f(...) or 0) end return #l > 0, a end }\n"
    "  rawset(t, name, ev) return ev end })\n";

// Lua as the exe provides it: one state, every "thread" a coroutine with its own global table that falls back
// to the real one. The DLL's Lua framework (CvLuaSupport.cpp) expects Threads and IncludeFileList tables there.
struct ScriptSystem : ScriptSystemStubs {
    lua_State* L;
    ScriptSystem() : L(NULL) {}
    lua_State* state() {
        if (!L) {
            L = luaL_newstate();
            luaL_openlibs(L);
            lua_newtable(L); lua_setglobal(L, "Threads");
            lua_newtable(L); lua_setglobal(L, "IncludeFileList");
            if (luaL_dostring(L, kGameEvents)) { luaError("GameEvents", lua_tostring(L, -1)); lua_pop(L, 1); }
            if (!cl3events::attach(L)) { luaError("core events", lua_tostring(L, -1)); lua_pop(L, 1); }
        }
        return L;
    }
    ICvEngineScriptSystemArgs1* CreateArgs() override { R1_ICV("script.CreateArgs") return new Args; }
    ICvEngineScriptSystemArgs1* CreateArgs(uint) override { R1_ICV("script.CreateArgs") return new Args; }
    void DestroyArgs(ICvEngineScriptSystemArgs1* a) override { R1_ICV("script.DestroyArgs") delete (Args*)a; }
    // GameEvents[name].<how>(args...) -> handled, value
    bool hook(const char* name, const char* how, ICvEngineScriptSystemArgs1* args, int& handled) {
        CL9_SCOPE(BaseLua)
        lua_State* T = state();
        int top = lua_gettop(T);
        lua_getglobal(T, "GameEvents"); lua_getfield(T, -1, name); lua_getfield(T, -1, how);
        int n = args ? ((Args*)args)->Count() : 0;
        if (args) ((Args*)args)->pushAll(T);
        if (lua_pcall(T, n, 2, 0)) { luaError(name, lua_tostring(T, -1)); lua_settop(T, top); return false; }
        handled = lua_toboolean(T, -2);
        return true;                                    // caller reads the value at -1, then restores top
    }
    bool CallHook(const char* name, ICvEngineScriptSystemArgs1* a, bool& value) override { R1_ICV("script.CallHook") return test(name, "Call", a, value); }
    bool CallTestAll(const char* name, ICvEngineScriptSystemArgs1* a, bool& value) override { R1_ICV("script.CallTestAll") return test(name, "TestAll", a, value); }
    bool CallTestAny(const char* name, ICvEngineScriptSystemArgs1* a, bool& value) override { R1_ICV("script.CallTestAny") return test(name, "TestAny", a, value); }
    bool test(const char* name, const char* how, ICvEngineScriptSystemArgs1* a, bool& value) {
        int handled = 0, top = lua_gettop(state());
        if (hook(name, how, a, handled) && handled) value = lua_toboolean(L, -1);
        lua_settop(L, top);
        return handled != 0;
    }
    bool CallAccumulator(const char* name, ICvEngineScriptSystemArgs1* a, int& value) override { R1_ICV("script.CallAccumulator")
        int handled = 0, top = lua_gettop(state());
        if (hook(name, "Accumulate", a, handled) && handled) value = (int)lua_tointeger(L, -1);
        lua_settop(L, top);
        return handled != 0;
    }
    bool CallAccumulator(const char* name, ICvEngineScriptSystemArgs1* a, float& value) override { R1_ICV("script.CallAccumulator")
        int handled = 0, top = lua_gettop(state());
        if (hook(name, "Accumulate", a, handled) && handled) value = (float)lua_tonumber(L, -1);
        lua_settop(L, top);
        return handled != 0;
    }
    lua_State* CreateLuaThread(const char* name) override { R1_ICV("script.CreateLuaThread")
        lua_State* T = lua_newthread(state());
        luaL_ref(L, LUA_REGISTRYINDEX);                 // ponytail: threads are never freed; FreeLuaThread when one leaks
        lua_newtable(T);                                // the thread's own globals...
        lua_newtable(T);
        lua_pushvalue(T, LUA_GLOBALSINDEX);
        lua_setfield(T, -2, "__index");                 // ...falling back to the shared ones
        lua_setmetatable(T, -2);
        lua_replace(T, LUA_GLOBALSINDEX);
        printf("lua thread: %s\n", name);
        return T;
    }
    void FreeLuaThread(lua_State*) override { R1_ICV("script.FreeLuaThread") ++g.calls["script.FreeLuaThread"]; }     // see CreateLuaThread
    bool LoadFile(lua_State* T, const char* file) override { R1_ICV("script.LoadFile")
        if (luaL_loadfile(T, file) || lua_pcall(T, 0, 0, 0)) {
            luaError(file, lua_tostring(T, -1));
            lua_pop(T, 1);
            return false;
        }
        return true;
    }
    bool CallFunction(lua_State* T, unsigned int nArgs, unsigned int nRet) override { R1_ICV("script.CallFunction")
        if (lua_pcall(T, nArgs, nRet, 0)) {
            luaError("CallFunction", lua_tostring(T, -1));
            lua_pop(T, 1);
            return false;
        }
        return true;
    }
    bool CallCFunction(lua_State* T, lua_CFunction func, void* args) override { R1_ICV("script.CallCFunction")
        if (lua_cpcall(T, func, args) == 0) return true;
        luaError("CallCFunction", lua_tostring(T, -1));
        lua_pop(T, 1);
        return false;
    }
};

#include "production_refund.h"

// The exe's UI state the DLL reads back. Flags are kept exactly as the DLL sets them; nothing is shown.
struct UserInterface : UserInterfaceStubs {
    ICvGameContext1* ctx;
    ScriptSystem* script;
    Database::Connection* db;
    int selectedPlayer, selectedUnit;
    int commandCityPlayer, commandCity;
    bool commandCityScreenUp;
    unsigned scratchDeal;
    bool dealInTransit;
    int offerTradeRepeatCount;
    unsigned unitMessageSequence;
    bool endTurn, dirty[NUM_INTERFACE_DIRTY_BITS];
    int cycle;
    bool noPopups, movedUnit, selectedUnitRevealing;
    InterfaceModeTypes mode;
    bool noCycle, policyNotificationSeen, diploActive, combatFocus;
    UserInterface() : ctx(NULL), script(NULL), db(NULL), selectedPlayer(-1), selectedUnit(-1), commandCityPlayer(-1), commandCity(-1), commandCityScreenUp(false), scratchDeal(UINT_MAX), dealInTransit(false), offerTradeRepeatCount(0), unitMessageSequence(0), endTurn(false), cycle(0), noPopups(false), movedUnit(false), selectedUnitRevealing(false), mode(INTERFACEMODE_SELECTION), noCycle(false), policyNotificationSeen(false), diploActive(false), combatFocus(false) { memset(dirty, 0, sizeof dirty); }
    virtual void selectCityFromCommand(ICvCity1* city) {
        ClearSelectionList();
        commandCityPlayer=city->GetOwner(); commandCity=city->GetID();
        if(!commandCityScreenUp) CvInterfacePtr<ICvGame1>(ctx->GetGame())->EndTurnTimerSemaphoreIncrement();
        commandCityScreenUp=true;
    }
    ICvCity1* getHeadSelectedCity() override {
        if(commandCity<0) return UserInterfaceStubs::getHeadSelectedCity();
        CvInterfacePtr<ICvPlayer1> owner(CvInterfacePtr<ICvGame1>(ctx->GetGame())->GetPlayer((PlayerTypes)commandCityPlayer));
        return owner->GetCity(commandCity);
    }
    bool isCitySelection() override { return commandCity>=0 ? true : UserInterfaceStubs::isCitySelection(); }
    bool IsDealInTransit() override { R1_ICV("ui.IsDealInTransit") return dealInTransit; }
    void SetDealInTransit(bool value) override {
        if (cl3events::active()) { cl3events::Event cl3_event("ui", "ui.SetDealInTransit"); cl3_event.arg("value", "bool", cl3events::boolean(value)); cl3_event.emit(); }
        R1_ICV("ui.SetDealInTransit") dealInTransit=value; }
    int GetOfferTradeRepeatCount() const override { R1_ICV("ui.GetOfferTradeRepeatCount") return offerTradeRepeatCount; }
    void SetOfferTradeRepeatCount(int value) override {
        if (cl3events::active()) { cl3events::Event cl3_event("ui", "ui.SetOfferTradeRepeatCount"); cl3_event.arg("value", "int", cl3events::integer(value)); cl3_event.emit(); }
        R1_ICV("ui.SetOfferTradeRepeatCount") offerTradeRepeatCount=value; }
    void ChangeOfferTradeRepeatCount(int value) override {
        if (cl3events::active()) { cl3events::Event cl3_event("ui", "ui.ChangeOfferTradeRepeatCount"); cl3_event.arg("value", "int", cl3events::integer(value)); cl3_event.emit(); }
        R1_ICV("ui.ChangeOfferTradeRepeatCount") offerTradeRepeatCount+=value; }
    void AddDeferredWonderCommand(WonderCommandType command, ICvCity1* city, BuildingTypes building, int state) override {
        if (cl3events::active()) {
            cl3events::Event cl3_event("ui", "ui.AddDeferredWonderCommand");
            cl3_event.arg("command", "WonderCommandType", cl3events::integer(command));
            cl3_event.arg("city", "ICvCity1*", cl3events::city(city));
            cl3_event.arg("building", "BuildingTypes", cl3events::integer(building));
            cl3_event.arg("state", "int", cl3events::integer(state));
            cl3_event.emit();
        }

        engineNoop("ui.AddDeferredWonderCommand");
        if (command==WONDER_REMOVED && city && state==0) captureWonderRemoval(ctx,*script,db,city,(int)building);
    }
    void AddNotification(int id, NotificationTypes type, const char* text, const char* summary, int data, int extra, PlayerTypes player, int x, int y) override {
        if (cl3events::active()) {
            cl3events::Event cl3_event("ui", "ui.AddNotification");
            cl3_event.arg("id", "int", cl3events::integer(id));
            cl3_event.arg("type", "NotificationTypes", cl3events::integer(type));
            cl3_event.arg("text", "const char*", cl3events::string(text));
            cl3_event.arg("summary", "const char*", cl3events::string(summary));
            cl3_event.arg("data", "int", cl3events::integer(data));
            cl3_event.arg("extra", "int", cl3events::integer(extra));
            cl3_event.arg("player", "PlayerTypes", cl3events::integer(player));
            cl3_event.arg("x", "int", cl3events::integer(x));
            cl3_event.arg("y", "int", cl3events::integer(y));
            cl3_event.emit();
        }

        engineNoop("ui.AddNotification");
        if (type==NOTIFICATION_WONDER_BEATEN) completeWonderRefund(ctx,*script,player,extra,data,x,y,text);
    }
    ICvDeal1* GetScratchDeal() override { R1_ICV("ui.GetScratchDeal")
        if (scratchDeal==UINT_MAX) { fail("scratch deal not initialized"); return NULL; }
        ICvGameDeals1* deals=CvInterfacePtr<ICvGame1>(ctx->GetGame())->GetGameDeals(); ICvDeal1* result=deals->GetDeal(scratchDeal); deals->Destroy(); return result;
    }
    void SetScratchDeal(ICvDeal1* source) override {
        if (cl3events::active()) {
            cl3events::Event cl3_event("ui", "ui.SetScratchDeal");
            cl3_event.arg("source", "ICvDeal1*", cl3events::opaque(source != NULL));
            cl3_event.emit();
        }
        R1_ICV("ui.SetScratchDeal")
        if (!source) { fail("null scratch deal"); return; }
        ICvGameDeals1* deals=CvInterfacePtr<ICvGame1>(ctx->GetGame())->GetGameDeals();
        if (scratchDeal==UINT_MAX) scratchDeal=deals->CreateDeal();
        ICvDeal1* copy=deals->GetDeal(scratchDeal);
        if (!copy) { deals->Destroy(); fail("scratch deal allocation failed"); return; }
        copy->CopyFrom(source); copy->Destroy(); deals->Destroy();
    }
    void releaseScratchDeal() {
        if (scratchDeal==UINT_MAX) return;
        ICvGameDeals1* deals=CvInterfacePtr<ICvGame1>(ctx->GetGame())->GetGameDeals(); deals->DestroyDeal(scratchDeal); deals->Destroy(); scratchDeal=UINT_MAX;
    }
    bool aiRequestingConcessions=false, humanMakingDemand=false;
    void SetAIRequestingConcessions(bool value) override {
        if (cl3events::active()) {
            cl3events::Event cl3_event("ui", "ui.SetAIRequestingConcessions");
            cl3_event.arg("value", "bool", cl3events::boolean(value));
            cl3_event.emit();
        }
        R1_ICV("ui.SetAIRequestingConcessions") aiRequestingConcessions=value; }
    bool IsAIRequestingConcessions() const override { R1_ICV("ui.IsAIRequestingConcessions") return aiRequestingConcessions; }
    void SetHumanMakingDemand(bool value) override {
        if (cl3events::active()) {
            cl3events::Event cl3_event("ui", "ui.SetHumanMakingDemand");
            cl3_event.arg("value", "bool", cl3events::boolean(value));
            cl3_event.emit();
        }
        R1_ICV("ui.SetHumanMakingDemand") humanMakingDemand=value; }
    bool IsHumanMakingDemand() const override { R1_ICV("ui.IsHumanMakingDemand") return humanMakingDemand; }
    uint AddUnitMessage(uint parent, const IDInfo& unit, PlayerTypes player, bool force, int length, const char* text,
                        LPCTSTR sound, InterfaceMessageTypes type, LPCSTR icon, ColorTypes color, int x, int y,
                        bool offscreen, bool onscreen) override {
        if (cl3events::active()) {
            cl3events::Event cl3_event("ui", "ui.AddUnitMessage");
            cl3_event.arg("parent", "uint", cl3events::integer(parent));
            cl3_event.arg("unit", "const IDInfo&", cl3events::id(unit));
            cl3_event.arg("player", "PlayerTypes", cl3events::integer(player));
            cl3_event.arg("force", "bool", cl3events::boolean(force));
            cl3_event.arg("length", "int", cl3events::integer(length));
            cl3_event.arg("text", "const char*", cl3events::string(text));
            cl3_event.arg("sound", "LPCTSTR", cl3events::string(sound));
            cl3_event.arg("type", "InterfaceMessageTypes", cl3events::integer(type));
            cl3_event.arg("icon", "LPCSTR", cl3events::string(icon));
            cl3_event.arg("color", "ColorTypes", cl3events::integer(color));
            cl3_event.arg("x", "int", cl3events::integer(x));
            cl3_event.arg("y", "int", cl3events::integer(y));
            cl3_event.arg("offscreen", "bool", cl3events::boolean(offscreen));
            cl3_event.arg("onscreen", "bool", cl3events::boolean(onscreen));
            cl3_event.emit();
        }

        R1_ICV("ui.AddUnitMessage")
        // All reached core callers discard the handle; return the durable headless message's real ID.
        if (parent || !text || player < 0 || player >= MAX_PLAYERS || unit.eOwner < 0 || unit.eOwner >= MAX_PLAYERS ||
            unit.iID < 0 || length < 0 || unitMessageSequence == UINT_MAX) {
            engineUnsupported("ui.AddUnitMessage.arguments"); return 0;
        }
        FILE* f = fopen((std::string(g.arg("out")) + "\\unit_messages.jsonl").c_str(), "a");
        if (!f) { fail("cannot write unit message"); return 0; }
        unsigned id = unitMessageSequence + 1;
        int wrote = fprintf(f, "{\"id\":%u,\"parent\":%u,\"turn\":%d,\"player\":%d,\"unit_owner\":%d,\"unit\":%d,\"force\":%s,\"length\":%d,\"text\":%s,\"sound\":%s,\"type\":%d,\"icon\":%s,\"color\":%d,\"x\":%d,\"y\":%d,\"offscreen\":%s,\"onscreen\":%s}\n",
            id, parent, CvInterfacePtr<ICvGame1>(ctx->GetGame())->GetGameTurn(), player, unit.eOwner, unit.iID, force ? "true" : "false", length,
            jstr(text).c_str(), sound ? jstr(sound).c_str() : "null", type, icon ? jstr(icon).c_str() : "null", color,
            x, y, offscreen ? "true" : "false", onscreen ? "true" : "false");
        if (fclose(f) || wrote < 0) { fail("unit message write failed"); return 0; }
        unitMessageSequence = id;
        return id;
    }
    bool IsSelectedUnitRevealingNewPlots() const override { R1_ICV("ui.IsSelectedUnitRevealingNewPlots") return selectedUnitRevealing; }
    void SetSelectedUnitRevealingNewPlots(bool value) override {
        if (cl3events::active()) {
            cl3events::Event cl3_event("ui", "ui.SetSelectedUnitRevealingNewPlots");
            cl3_event.arg("value", "bool", cl3events::boolean(value));
            cl3_event.emit();
        }
        R1_ICV("ui.SetSelectedUnitRevealingNewPlots") selectedUnitRevealing = value; }
    bool selectionEvent(const char* operation, ICvUnit1* unit) {
        FILE* f = fopen((std::string(g.arg("out")) + "\\selection.jsonl").c_str(), "a");
        if (!f) { fail("cannot write selection journal"); return false; }
        int wrote = fprintf(f, "{\"turn\":%d,\"operation\":%s,\"player\":%d,\"unit\":%d,\"selected_player\":%d,\"selected_unit\":%d}\n",
            CvInterfacePtr<ICvGame1>(ctx->GetGame())->GetGameTurn(), jstr(operation).c_str(), unit ? unit->GetOwner() : -1,
            unit ? unit->GetID() : -1, selectedPlayer, selectedUnit);
        int closed = fclose(f);
        if (wrote < 0 || closed) { fail("selection journal write failed"); return false; }
        return true;
    }
    void selectUnit(ICvUnit1* unit, bool clear, bool toggle, bool sound) override {
        if (cl3events::active()) {
            cl3events::Event cl3_event("ui", "ui.selectUnit");
            cl3_event.arg("unit", "ICvUnit1*", cl3events::unit(unit));
            cl3_event.arg("clear", "bool", cl3events::boolean(clear));
            cl3_event.arg("toggle", "bool", cl3events::boolean(toggle));
            cl3_event.arg("sound", "bool", cl3events::boolean(sound));
            cl3_event.emit();
        }

        R1_ICV("ui.selectUnit")
        // shortcut: only replacement selection reached by DoUpgradeTo; group/toggle/audio modes still refuse.
        if (!ctx || !unit || !clear || toggle || sound || unit->GetOwner() != CvInterfacePtr<ICvGame1>(ctx->GetGame())->GetActivePlayer()) {
            engineUnsupported("ui.selectUnit.mode"); return;
        }
        selectedPlayer = unit->GetOwner(); selectedUnit = unit->GetID(); commandCityPlayer=commandCity=-1;
        ICvUnit1* check = GetHeadSelectedUnit();
        bool valid = check && check->GetOwner() == selectedPlayer && check->GetID() == selectedUnit &&
            check->IsSelected() && GetLengthSelectionList() == 1;
        if (check) check->Destroy();
        if (!valid) { fail("selection readback disagrees with requested unit"); return; }
        selectionEvent("replace", unit);
    }
    void ClearSelectionList() override {
        if (cl3events::active()) {
            cl3events::Event cl3_event("ui", "ui.ClearSelectionList");
            cl3_event.emit();
        }

        R1_ICV("ui.ClearSelectionList")
        selectedPlayer = selectedUnit = -1;
        selectionEvent("clear", NULL);
    }
    void InsertIntoSelectionList(ICvUnit1* unit, bool clear, bool toggle, bool group, bool sound, bool minimal) override {
        if (cl3events::active()) { cl3events::Event cl3_event("ui", "ui.InsertIntoSelectionList"); cl3_event.arg("unit", "ICvUnit1*", cl3events::unit(unit)); cl3_event.arg("clear", "bool", cl3events::boolean(clear)); cl3_event.arg("toggle", "bool", cl3events::boolean(toggle)); cl3_event.arg("group", "bool", cl3events::boolean(group)); cl3_event.arg("sound", "bool", cl3events::boolean(sound)); cl3_event.arg("minimal", "bool", cl3events::boolean(minimal)); cl3_event.emit(); }
        R1_ICV("ui.InsertIntoSelectionList")
        if(!clear || toggle || group || sound || minimal) { engineUnsupported("ui.InsertIntoSelectionList.group_flags"); return; }
        selectUnit(unit,true,false,false);
    }
    void makeSelectionListDirty() override {
        if (cl3events::active()) { cl3events::Event cl3_event("ui", "ui.makeSelectionListDirty"); cl3_event.emit(); }
        R1_ICV("ui.makeSelectionListDirty")
        setDirty(SelectionButtons_DIRTY_BIT,true);
        setDirty(UnitInfo_DIRTY_BIT,true);
    }
    void clearSelectedCities() override {
        R1_ICV("ui.clearSelectedCities")
        if(cl3events::active()) { cl3events::Event cl3_event("ui", "ui.clearSelectedCities"); cl3_event.emit(); }
        // The standalone adapter never retains a selected city; CL4 clears its real input cache.
    }
    void lookAtSelectionPlot(bool release) override {
        R1_ICV("ui.lookAtSelectionPlot")
        if(cl3events::active()) {
            cl3events::Event cl3_event("ui", "ui.lookAtSelectionPlot");
            cl3_event.arg("bRelease","bool",cl3events::boolean(release)); cl3_event.emit();
        }
    }
    void ActivateNotification(int id, NotificationTypes type, const char* text, int x, int y, int data, int extra, PlayerTypes player) override {
        R1_ICV("ui.ActivateNotification")
        if(cl3events::active()) {
            cl3events::Event cl3_event("ui", "ui.ActivateNotification");
            cl3_event.arg("iID","int",cl3events::integer(id)); cl3_event.arg("type","NotificationTypes",cl3events::integer(type));
            cl3_event.arg("cString","const char*",cl3events::string(text)); cl3_event.arg("iX","int",cl3events::integer(x));
            cl3_event.arg("iY","int",cl3events::integer(y)); cl3_event.arg("iGameIndex","int",cl3events::integer(data));
            cl3_event.arg("iExtraGameDataValue","int",cl3events::integer(extra)); cl3_event.arg("ePlayer","PlayerTypes",cl3events::integer(player)); cl3_event.emit();
        }
        FILE* file=fopen((std::string(g.arg("out"))+"\\notification_activations.jsonl").c_str(),"ab");
        if(!file) { fail("cannot open notification activation journal"); return; }
        std::string row="{\"id\":"+num(id)+",\"type\":"+num(type)+",\"text\":"+jstr(text?text:"")
            +",\"x\":"+num(x)+",\"y\":"+num(y)+",\"data\":"+num(data)+",\"extra\":"+num(extra)+",\"player\":"+num(player)+"}\n";
        bool wrote=fwrite(row.data(),1,row.size(),file)==row.size(); int closed=fclose(file);
        if(!wrote || closed) fail("cannot write notification activation journal");
    }
    void VisuallyDeselectUnit(ICvUnit1* unit) override {
        if (cl3events::active()) {
            cl3events::Event cl3_event("ui", "ui.VisuallyDeselectUnit");
            cl3_event.arg("unit", "ICvUnit1*", cl3events::unit(unit));
            cl3_event.emit();
        }

        R1_ICV("ui.VisuallyDeselectUnit")
        // The renderer event precedes CvUnit::kill's logical RemoveFromSelectionList.
        if (!unit || !IsUnitSelected(unit->GetOwner(), unit->GetID())) { fail("visual deselection is not selected"); return; }
        selectionEvent("visually_deselect", unit);
    }
    void PublishPlayerTurnStatus(CvDLLInterfaceIFaceBase::TURN_STATUS_TYPE status, PlayerTypes player, const char* tag) override {
        if (cl3events::active()) {
            cl3events::Event cl3_event("ui", "ui.PublishPlayerTurnStatus");
            cl3_event.arg("status", "CvDLLInterfaceIFaceBase::TURN_STATUS_TYPE", cl3events::integer(status));
            cl3_event.arg("player", "PlayerTypes", cl3events::integer(player));
            cl3_event.arg("tag", "const char*", cl3events::string(tag));
            cl3_event.emit();
        }

        engineNoop("ui.PublishPlayerTurnStatus");
        if (strcmp(g.arg("profile"), "big-43")) return;
        if (player < 0 || player >= MAX_PLAYERS) { fail("invalid turn-status player"); return; }
        if (status == CvDLLInterfaceIFaceBase::TURN_END) g.aiTurnEnded[player] = g.turn;
        FILE* f = fopen((std::string(g.arg("out")) + "\\turn_status.jsonl").c_str(), "a");
        if (!f) { fail("cannot write turn status"); return; }
        int wrote = fprintf(f, "{\"turn\":%d,\"player\":%d,\"status\":%d}\n", g.turn, player, status);
        if (fclose(f) || wrote < 0) fail("turn-status write failed");
    }
    // User-invoked CvNotifications::Dismiss sets this; CvPlayerPolicies resets it after adopting a policy.
    bool IsPolicyNotificationSeen() const override { R1_ICV("ui.IsPolicyNotificationSeen") return policyNotificationSeen; }
    void SetPolicyNotificationSeen(bool value) override {
        if (cl3events::active()) {
            cl3events::Event cl3_event("ui", "ui.SetPolicyNotificationSeen");
            cl3_event.arg("value", "bool", cl3events::boolean(value));
            cl3_event.emit();
        }
        R1_ICV("ui.SetPolicyNotificationSeen") policyNotificationSeen = value; }
    // CvUnit sets and clears camera focus around synchronous combat resolution.
    bool isCombatFocus() override { R1_ICV("ui.isCombatFocus") return combatFocus; }
    void setCombatFocus(bool value) override {
        if (cl3events::active()) {
            cl3events::Event cl3_event("ui", "ui.setCombatFocus");
            cl3_event.arg("value", "bool", cl3events::boolean(value));
            cl3_event.emit();
        }
        R1_ICV("ui.setCombatFocus") combatFocus = value; }
    bool isFocused() override { R1_ICV("ui.isFocused") return false; }        // no UI widget holds the keyboard focus, so hotkey controls are allowed (CvGame::canDoControl)
    bool isFocusedWidget() override { R1_ICV("ui.isFocusedWidget") return false; }
    InterfaceModeTypes getInterfaceMode() override { R1_ICV("ui.getInterfaceMode") return mode; }
    void setInterfaceMode(InterfaceModeTypes m) override {
        if (cl3events::active()) {
            cl3events::Event cl3_event("ui", "ui.setInterfaceMode");
            cl3_event.arg("m", "InterfaceModeTypes", cl3events::integer(m));
            cl3_event.emit();
        }
        R1_ICV("ui.setInterfaceMode") mode = m; }
    bool isHasMovedUnit() override { R1_ICV("ui.isHasMovedUnit") return movedUnit; }
    void setHasMovedUnit(bool b) override {
        if (cl3events::active()) {
            cl3events::Event cl3_event("ui", "ui.setHasMovedUnit");
            cl3_event.arg("b", "bool", cl3events::boolean(b));
            cl3_event.emit();
        }
        R1_ICV("ui.setHasMovedUnit") movedUnit = b; }
    bool IsDontShowPopups() const override { R1_ICV("ui.IsDontShowPopups") return noPopups; }
    void SetDontShowPopups(bool b) override {
        if (cl3events::active()) {
            cl3events::Event cl3_event("ui", "ui.SetDontShowPopups");
            cl3_event.arg("b", "bool", cl3events::boolean(b));
            cl3_event.emit();
        }
        R1_ICV("ui.SetDontShowPopups") noPopups = b; }
    bool IsUnitSelected(PlayerTypes player, int unit) override { R1_ICV("ui.IsUnitSelected") return selectedUnit >= 0 && selectedPlayer == player && selectedUnit == unit; }
    ICvPlot1* getSelectionPlot() override {
        R1_ICV("ui.getSelectionPlot")
        if(commandCity>=0) {
            CvInterfacePtr<ICvCity1> city(getHeadSelectedCity());
            return city ? CvInterfacePtr<ICvMap1>(ctx->GetMap())->GetPlot(city->GetX(),city->GetY()) : NULL;
        }
        ICvUnit1* unit = GetHeadSelectedUnit();
        ICvPlot1* plot = unit ? unit->GetPlot() : NULL;
        if (unit) unit->Destroy();
        return plot;
    }
    bool isCitySelected(ICvCity1* city) override { R1_ICV("ui.isCitySelected") return commandCity>=0 && city && city->GetOwner()==commandCityPlayer && city->GetID()==commandCity; }
    bool RemoveFromSelectionList(ICvUnit1* unit) override {
        if (cl3events::active()) {
            cl3events::Event cl3_event("ui", "ui.RemoveFromSelectionList");
            cl3_event.arg("unit", "ICvUnit1*", cl3events::unit(unit));
            cl3_event.emit();
        }

        R1_ICV("ui.RemoveFromSelectionList")
        if (!unit || !IsUnitSelected(unit->GetOwner(), unit->GetID())) return false;
        selectedPlayer = selectedUnit = -1;
        selectionEvent("remove", unit);
        return true;
    }
    void setNoSelectionListCycle(bool b) override {
        if (cl3events::active()) {
            cl3events::Event cl3_event("ui", "ui.setNoSelectionListCycle");
            cl3_event.arg("b", "bool", cl3events::boolean(b));
            cl3_event.emit();
        }
        R1_ICV("ui.setNoSelectionListCycle") noCycle = b; }
    bool IsOptionNoRewardPopups() override { R1_ICV("ui.IsOptionNoRewardPopups") return false; }   // user option at its default
    int getCycleSelectionCounter() override { R1_ICV("ui.getCycleSelectionCounter") return cycle; }
    void setCycleSelectionCounter(int v) override {
        if (cl3events::active()) {
            cl3events::Event cl3_event("ui", "ui.setCycleSelectionCounter");
            cl3_event.arg("v", "int", cl3events::integer(v));
            cl3_event.emit();
        }
        R1_ICV("ui.setCycleSelectionCounter") cycle = v; }
    void changeCycleSelectionCounter(int d) override {
        if (cl3events::active()) {
            cl3events::Event cl3_event("ui", "ui.changeCycleSelectionCounter");
            cl3_event.arg("d", "int", cl3events::integer(d));
            cl3_event.emit();
        }
        R1_ICV("ui.changeCycleSelectionCounter") cycle += d; }
    int GetLengthSelectionList() override { R1_ICV("ui.GetLengthSelectionList") return selectedUnit < 0 ? 0 : 1; }
    void* DLLCALL QueryInterface(GUID g) override { R1_ICV("ui.QueryInterface")
        return same(g, guidICvUnknown) || same(g, guidICvUserInterface1) || same(g, guidICvUserInterface2) ? this : NULL;
    }
    void DLLCALL Destroy() override { R1_ICV("ui.Destroy")}
    bool isDiploActive() override { R1_ICV("ui.isDiploActive") return diploActive; }
    bool isPopupUp() override { R1_ICV("ui.isPopupUp") return false; }
    bool isCityScreenUp() override { R1_ICV("ui.isCityScreenUp") return commandCityScreenUp; }
    ICvUnit1* GetHeadSelectedUnit() override {
        R1_ICV("ui.GetHeadSelectedUnit")
        if (selectedUnit < 0) return NULL;
        ICvPlayer1* player = CvInterfacePtr<ICvGame1>(ctx->GetGame())->GetPlayer((PlayerTypes)selectedPlayer);
        ICvUnit1* unit = player->GetUnit(selectedUnit); player->Destroy();
        if (!unit) fail("selected unit disappeared without removal callback");
        return unit;
    }
    bool canEndTurn() const override { R1_ICV("ui.canEndTurn") return endTurn; }
    void setCanEndTurn(bool b) override {
        if (cl3events::active()) {
            cl3events::Event cl3_event("ui", "ui.setCanEndTurn");
            cl3_event.arg("b", "bool", cl3events::boolean(b));
            cl3_event.emit();
        }
        R1_ICV("ui.setCanEndTurn") endTurn = b; }
    bool isDirty(InterfaceDirtyBits e) override { R1_ICV("ui.isDirty") return dirty[e]; }
    void makeInterfaceDirty() override {
        if (cl3events::active()) { cl3events::Event cl3_event("ui", "ui.makeInterfaceDirty"); cl3_event.emit(); }
        R1_ICV("ui.makeInterfaceDirty")
        for(size_t i=0;i<sizeof(dirty)/sizeof(dirty[0]);++i) dirty[i]=true;
    }
    void setDirty(InterfaceDirtyBits e, bool b) override {
        if (cl3events::active()) {
            cl3events::Event cl3_event("ui", "ui.setDirty");
            cl3_event.arg("e", "InterfaceDirtyBits", cl3events::integer(e));
            cl3_event.arg("b", "bool", cl3events::boolean(b));
            cl3_event.emit();
        }
        R1_ICV("ui.setDirty") dirty[e] = b; }
    bool IsMPAutoEndTurnEnabled() override { R1_ICV("ui.IsMPAutoEndTurnEnabled") return false; }
    bool IsSPAutoEndTurnEnabled() override { R1_ICV("ui.IsSPAutoEndTurnEnabled") return false; }   // the turn ends only on the scripted End Turn press

};

#ifdef CIV5_HOST_X64
static UserInterface* saveUI = NULL;
static void captureSelection(RuntimeSaveHistory& history) {
    if (!saveUI) throw std::runtime_error("runtime save UI not bound");
    history.selectedPlayer = saveUI->selectedPlayer; history.selectedUnit = saveUI->selectedUnit;
}
static void restoreSelection(const RuntimeSaveHistory& history) {
    if (!saveUI) throw std::runtime_error("runtime save UI not bound");
    saveUI->selectedPlayer = history.selectedPlayer; saveUI->selectedUnit = history.selectedUnit;
}
#endif
#ifdef CIV5_CORE_LIBRARY
#include "core/lua_bridge_adapters.h"
#endif

#include "tutorial_settings.h"
#include "cl12_probe/memory.h"
struct Engine : EngineStubs {
    bool tutorialConfigured;
    int tutorialLevel;
    void configureTutorial(const char* path) {
        if(tutorialConfigured) throw std::runtime_error("tutorial settings already configured");
        int value=readTutorialSettings(path);
        tutorialLevel=value; tutorialConfigured=true;
    }
    int GetTutorialLevel(void) override {
        if(!tutorialConfigured) return EngineStubs::GetTutorialLevel();
        R1_ICV("engine.GetTutorialLevel")
        return tutorialLevel;
    }
    bool unavailableBullyStat(const char* operation, ESteamStat stat, int32 value) const {
        FILE* log=fopen((std::string(g.arg("out"))+"\\steam_stat_unavailable.jsonl").c_str(),"a");
        if(!log) { fail("cannot journal unavailable Steam statistic"); return false; }
        std::ostringstream requested; if(strcmp(operation,"set")==0) requested<<value; else requested<<"null";
        int wrote=fprintf(log,"{\"operation\":\"%s\",\"stat\":%d,\"requested_value\":%s,\"available\":false,\"returned\":false,\"persisted\":false}\n",operation,(int)stat,requested.str().c_str());
        if(fclose(log) || wrote<0) fail("unavailable Steam statistic journal write failed");
        return false;
    }
    bool GetSteamStat(ESteamStat stat, int32* value) const override {
        R1_ICV("engine.GetSteamStat")
        if(stat!=ESTEAMSTAT_BULLIEDGOLD || !value) { engineUnsupported("engine.GetSteamStat.arguments"); return false; }
        // No external provider exists: failure leaves the caller's value untouched.
        return unavailableBullyStat("get",stat,0);
    }
    bool SetSteamStat(ESteamStat stat, int32 value) override {
        R1_ICV("engine.SetSteamStat")
        if(stat!=ESTEAMSTAT_BULLIEDGOLD) { engineUnsupported("engine.SetSteamStat.arguments"); return false; }
        return unavailableBullyStat("set",stat,value);
    }
    void GameplayUnitResetAnimationState(ICvUnit1* unit) override {
        R1_ICV("engine.GameplayUnitResetAnimationState")
        if(!unit) { fail("animation-reset callback omitted the unit"); return; }
        cl3events::Event cl3_event("engine", "engine.GameplayUnitResetAnimationState");
        cl3_event.arg("pThisUnit", "ICvUnit1*", cl3events::unit(unit)); cl3_event.emit();
        // This publishes a renderer request; gameplay has already consumed the spread.
        FILE* log=fopen((std::string(g.arg("out"))+"\\animation_resets.jsonl").c_str(),"a");
        if(!log) { fail("cannot journal animation-reset request"); return; }
        int wrote=fprintf(log,"{\"turn\":%d,\"player\":%d,\"unit\":%d,\"status\":\"pending_renderer\"}\n",
            CvInterfacePtr<ICvGame1>(ctx->GetGame())->GetGameTurn(),unit->GetOwner(),unit->GetID());
        if(fclose(log) || wrote<0) fail("animation-reset request journal write failed");
    }
    void GameplayUnitMissionEnd(ICvUnit1* unit) override {
        if (cl3events::active()) {
            cl3events::Event cl3_event("engine", "engine.GameplayUnitMissionEnd");
            cl3_event.arg("unit", "ICvUnit1*", cl3events::unit(unit)); cl3_event.emit();
        }
        R1_ICV("engine.GameplayUnitMissionEnd")
        if(!unit) { fail("mission-end callback omitted the unit"); return; }
        // VP already set its mission timer to zero; this void callback publishes the completion.
        FILE* log=fopen((std::string(g.arg("out"))+"\\mission_ends.jsonl").c_str(),"a");
        if(!log) { fail("cannot journal mission completion"); return; }
        int wrote=fprintf(log,"{\"turn\":%d,\"player\":%d,\"unit\":%d,\"x\":%d,\"y\":%d,\"moves\":%d}\n",
            CvInterfacePtr<ICvGame1>(ctx->GetGame())->GetGameTurn(),unit->GetOwner(),unit->GetID(),unit->GetX(),unit->GetY(),unit->MovesLeft());
        if(fclose(log) || wrote<0) fail("mission completion journal write failed");
    }
    ScriptSystem script;
#ifdef CIV5_CORE_LIBRARY
    Cl4UserInterface ui;
#else
    UserInterface ui;
#endif
    Database::Connection* db;
    ICvGameContext1* ctx;
    std::string cache;                                  // the DLL keeps its saved-game database here; ends with a backslash
    bool turnComplete[MAX_PLAYERS];                     // "TurnComplete" net messages received this turn
    int unready;                                        // how often the DLL cancelled the local end turn
    int greetingPlayer, greetingSequence;
    CRITICAL_SECTION lock;                              // the game core lock the DLL takes around state changes
    DWORD owner; int depth;
    Engine() : tutorialConfigured(false), tutorialLevel(0), db(NULL), ctx(NULL), unready(0), greetingPlayer(-1), greetingSequence(0), owner(0), depth(0) { memset(turnComplete, 0, sizeof turnComplete); InitializeCriticalSection(&lock); }
    void GetGameCoreLock() override { R1_ICV("engine.GetGameCoreLock") EnterCriticalSection(&lock); owner = GetCurrentThreadId(); ++depth; }
    bool TryGameCoreLock() override { R1_ICV("engine.TryGameCoreLock") if (!TryEnterCriticalSection(&lock)) return false; owner = GetCurrentThreadId(); ++depth; return true; }
    void ReleaseGameCoreLock() override { R1_ICV("engine.ReleaseGameCoreLock") if (--depth == 0) owner = 0; LeaveCriticalSection(&lock); }
    bool HasGameCoreLock() override { R1_ICV("engine.HasGameCoreLock") return depth > 0 && owner == GetCurrentThreadId(); }
    void* DLLCALL QueryInterface(GUID g) override { R1_ICV("engine.QueryInterface")
        return same(g, guidICvUnknown) || same(g, guidICvEngineUtility1) || same(g, guidICvEngineUtility2)
            || same(g, guidICvEngineUtility3) || same(g, guidICvEngineUtility4) ? this : NULL;
    }
    void DLLCALL Destroy() override { R1_ICV("engine.Destroy")}
    ICvEngineScriptSystem1* GetScriptSystem() override { R1_ICV("engine.GetScriptSystem") return &script; }
    Database::Connection* GetModsDatabase() override { R1_ICV("engine.GetModsDatabase") return db; }     // ponytail: the game database stands in for the mods one until something reads it
    bool IsHost() const override { R1_ICV("engine.IsHost") return true; }
    bool ShouldValidateGameDatabase() const override { R1_ICV("engine.ShouldValidateGameDatabase") return false; }
    const char* GetCacheFolderPath() override { R1_ICV("engine.GetCacheFolderPath") return cache.c_str(); }
    void InitGlobals() override { R1_ICV("engine.InitGlobals") ++g.calls["engine.InitGlobals"]; }        // the exe prepares graphics here
    void UninitGlobals() override { R1_ICV("engine.UninitGlobals") ++g.calls["engine.UninitGlobals"]; }
    bool IsModActivated(const char* id) override {
        std::string args = "[" + (id ? jstr(id) : std::string("null")) + "]";
        if (activatedMods.supplied && id) {
            try {
                bool active = activatedMods.activated(id);
                FILE* f = fopen((std::string(g.arg("out")) + "\\mod_queries.jsonl").c_str(), "a");
                if (!f) throw std::runtime_error("cannot write mod query journal");
                int wrote = fprintf(f, "{\"id\":%s,\"activated\":%s}\n", jstr(id).c_str(), active ? "true" : "false");
                int closed = fclose(f);
                if (wrote < 0 || closed) throw std::runtime_error("mod query journal write failed");
                ++g.calls["engine.IsModActivated"];
                R1_ICV("engine.IsModActivated")
                return active;
            } catch (const std::exception& e) { fail(e.what()); }
        }
        ++g.unsupported["engine.IsModActivated"];
        fail("unsupported active-mod registry query: " + args);
#ifdef CIV5_HOST_X64
        r1_unsupported("engine.IsModActivated", args.c_str());
#else
        // No answer or teardown is valid after this unsupported engine input.
        TerminateProcess(GetCurrentProcess(), 78);
        __assume(0);
#endif
    }

    void GameplayUnitEmbark(ICvUnit1* unit, bool embarked) override {
        if (cl3events::active()) {
            cl3events::Event cl3_event("engine", "engine.GameplayUnitEmbark");
            cl3_event.arg("unit", "ICvUnit1*", cl3events::unit(unit));
            cl3_event.arg("embarked", "bool", cl3events::boolean(embarked));
            cl3_event.emit();
        }

        R1_ICV("engine.GameplayUnitEmbark")
        // CvUnit::embark/disembark has already changed state; the headless consumer validates and records it.
        if (!unit || unit->IsEmbarked() != embarked) { fail("embark callback disagrees with unit state"); return; }
        FILE* f = fopen((std::string(g.arg("out")) + "\\unit_embark.jsonl").c_str(), "a");
        if (!f) { fail("cannot write embark callback"); return; }
        int wrote = fprintf(f, "{\"turn\":%d,\"player\":%d,\"unit\":%d,\"x\":%d,\"y\":%d,\"embarked\":%s}\n",
            CvInterfacePtr<ICvGame1>(ctx->GetGame())->GetGameTurn(), unit->GetOwner(), unit->GetID(), unit->GetX(), unit->GetY(), embarked ? "true" : "false");
        if (fclose(f) || wrote < 0) fail("embark callback write failed");
    }
    void GameplayMinimapUnitSelect(int x, int y) override {
        if (cl3events::active()) {
            cl3events::Event cl3_event("engine", "engine.GameplayMinimapUnitSelect");
            cl3_event.arg("x", "int", cl3events::integer(x));
            cl3_event.arg("y", "int", cl3events::integer(y));
            cl3_event.emit();
        }

        R1_ICV("engine.GameplayMinimapUnitSelect")
        // Both callers publish the selected unit's already-applied map position.
        ICvUnit1* unit = ui.GetHeadSelectedUnit();
        if (!unit) { fail("minimap selection has no selected unit"); return; }
        bool matches = unit->GetX() == x && unit->GetY() == y;
        int player = unit->GetOwner(), id = unit->GetID(); unit->Destroy();
        if (!matches) { fail("minimap selection disagrees with unit position"); return; }
        FILE* f = fopen((std::string(g.arg("out")) + "\\minimap_selection.jsonl").c_str(), "a");
        if (!f) { fail("cannot write minimap selection"); return; }
        int wrote = fprintf(f, "{\"turn\":%d,\"player\":%d,\"unit\":%d,\"x\":%d,\"y\":%d}\n",
            CvInterfacePtr<ICvGame1>(ctx->GetGame())->GetGameTurn(), player, id, x, y);
        if (fclose(f) || wrote < 0) fail("minimap selection write failed");
    }
    void GameplayWallCreated(ICvPlot1* plot) override {
        if (cl3events::active()) {
            cl3events::Event cl3_event("engine", "engine.GameplayWallCreated");
            cl3_event.arg("plot", "ICvPlot1*", cl3events::plot(plot));
            cl3_event.emit();
        }

        R1_ICV("engine.GameplayWallCreated")
        // VP requests a graphics refresh after real/free wall changes, including removal.
        ICvCity1* city = plot ? plot->GetPlotCity() : NULL;
        if (!city) { fail("wall callback has no city"); return; }
        int x, y; plot->GetPosition(x, y);
        int player = city->GetOwner(), id = city->GetID(); city->Destroy();
        int defense = -1;
        if (!readOnlyScalar(script.state(), "Players[" + num(player) + "]:GetCityByID(" + num(id) + "):GetBuildingDefense()", defense)) {
            fail("wall callback building defense unavailable"); return;
        }
        FILE* f = fopen((std::string(g.arg("out")) + "\\wall_changed.jsonl").c_str(), "a");
        if (!f) { fail("cannot write wall callback"); return; }
        int wrote = fprintf(f, "{\"turn\":%d,\"player\":%d,\"city\":%d,\"x\":%d,\"y\":%d,\"building_defense\":%d}\n",
            CvInterfacePtr<ICvGame1>(ctx->GetGame())->GetGameTurn(), player, id, x, y, defense);
        if (fclose(f) || wrote < 0) fail("wall callback write failed");
    }
    void GameplayCityCaptured(ICvCity1* city, PlayerTypes newOwner) override {
        if (cl3events::active()) {
            cl3events::Event cl3_event("engine", "engine.GameplayCityCaptured");
            cl3_event.arg("city", "ICvCity1*", cl3events::city(city));
            cl3_event.arg("newOwner", "PlayerTypes", cl3events::integer(newOwner));
            cl3_event.emit();
        }

        R1_ICV("engine.GameplayCityCaptured")
        // acquireCity publishes the old city after PreKill, before deletion and replacement.
        if (!city || newOwner < 0 || newOwner >= MAX_PLAYERS || city->GetOwner() == newOwner) {
            fail("invalid city capture callback"); return;
        }
        FILE* f = fopen((std::string(g.arg("out")) + "\\city_captured.jsonl").c_str(), "a");
        if (!f) { fail("cannot write city capture callback"); return; }
        int wrote = fprintf(f, "{\"turn\":%d,\"phase\":\"old_city_before_delete\",\"old_owner\":%d,\"old_city\":%d,\"new_owner\":%d,\"x\":%d,\"y\":%d}\n",
            CvInterfacePtr<ICvGame1>(ctx->GetGame())->GetGameTurn(), city->GetOwner(), city->GetID(), newOwner, city->GetX(), city->GetY());
        if (fclose(f) || wrote < 0) fail("city capture callback write failed");
    }
    void GameplayEraChanged(PlayerTypes player, EraTypes era) override {
        if (cl3events::active()) {
            cl3events::Event cl3_event("engine", "engine.GameplayEraChanged");
            cl3_event.arg("player", "PlayerTypes", cl3events::integer(player));
            cl3_event.arg("era", "EraTypes", cl3events::integer(era));
            cl3_event.emit();
        }

        R1_ICV("engine.GameplayEraChanged")
        if (player < 0 || player >= MAX_PLAYERS) { fail("invalid era callback player"); return; }
        ICvPlayer1* owner = CvInterfacePtr<ICvGame1>(ctx->GetGame())->GetPlayer(player);
        bool matches = owner && owner->GetCurrentEra() == era;
        if (owner) owner->Destroy();
        if (!matches) { fail("era callback disagrees with player state"); return; }
        FILE* f = fopen((std::string(g.arg("out")) + "\\era_changed.jsonl").c_str(), "a");
        if (!f) { fail("cannot write era callback"); return; }
        int wrote = fprintf(f, "{\"turn\":%d,\"player\":%d,\"era\":%d}\n", CvInterfacePtr<ICvGame1>(ctx->GetGame())->GetGameTurn(), player, era);
        if (fclose(f) || wrote < 0) fail("era callback write failed");
        ++g.calls["engine.GameplayEraChanged"];
        recordArtEvent("{\"type\":\"era\",\"player\":" + num(player) + ",\"era\":" + num(era) + ",\"observed\":" + num(era) + "}");
    }

    void goldenAgeEvent(bool started) {
        ICvGame1* game = ctx->GetGame();
        std::string row = "{\"turn\":" + num(game->GetGameTurn()) + ",\"started\":" + (started ? "true" : "false") + ",\"players\":[";
        bool first = true;
        for (int p = 0; p < MAX_PLAYERS; ++p) {
            ICvPlayer1* player = game->GetPlayer((PlayerTypes)p);
            bool alive = player && player->IsAlive(), active = player && player->IsTurnActive();
            if (player) player->Destroy();
            if (!alive) continue;
            int turns = -1;
            if (!readOnlyScalar(script.state(), "Players[" + num(p) + "]:GetGoldenAgeTurns()", turns) || turns < 0) {
                game->Destroy(); fail("golden age callback native counter unavailable"); return;
            }
            row += std::string(first ? "" : ",") + "{\"player\":" + num(p) + ",\"turn_active\":" + (active ? "true" : "false") + ",\"turns\":" + num(turns) + "}";
            first = false;
        }
        game->Destroy(); row += "]}\n";
        // The callback has no player argument; preserve all native counters without inventing its owner.
        FILE* file = fopen((std::string(g.arg("out")) + "\\golden_age.jsonl").c_str(), "a");
        if (!file) { fail("cannot write golden age callback"); return; }
        bool wrote = fwrite(row.data(), 1, row.size(), file) == row.size();
        if (fclose(file) || !wrote) { fail("golden age callback write failed"); return; }
        ++g.calls[started ? "engine.GameplayGoldenAgeStarted" : "engine.GameplayGoldenAgeEnded"];
    }
    void GameplayGoldenAgeStarted() override {
        if (cl3events::active()) {
            cl3events::Event cl3_event("engine", "engine.GameplayGoldenAgeStarted");
            cl3_event.emit();
        }
        R1_ICV("engine.GameplayGoldenAgeStarted") goldenAgeEvent(true); }
    void GameplayGoldenAgeEnded() override {
        if (cl3events::active()) {
            cl3events::Event cl3_event("engine", "engine.GameplayGoldenAgeEnded");
            cl3_event.emit();
        }
        R1_ICV("engine.GameplayGoldenAgeEnded") goldenAgeEvent(false); }

    void recordArtEvent(const std::string& event) {
        FILE* f = fopen((std::string(g.arg("out")) + "\\era_art.jsonl").c_str(), "a");
        if (!f) { fail("cannot write era artwork event"); return; }
        int wrote = fprintf(f, "%s\n", event.c_str());
        if (fclose(f) || wrote < 0) fail("era artwork event write failed");
    }
    void GameplayBridgeChanged(bool bridge, unsigned char style) override {
        if (cl3events::active()) {
            cl3events::Event cl3_event("engine", "engine.GameplayBridgeChanged");
            cl3_event.arg("bridge", "bool", cl3events::boolean(bridge));
            cl3_event.arg("style", "unsigned char", cl3events::integer(style));
            cl3_event.emit();
        }
        R1_ICV("engine.GameplayBridgeChanged")
        ICvPlayer1* player = CvInterfacePtr<ICvGame1>(ctx->GetGame())->GetPlayer(CvInterfacePtr<ICvGame1>(ctx->GetGame())->GetActivePlayer());
        if (!player) { fail("bridge callback active player missing"); return; }
        ICvTeam1* team = ctx->GetTeam(player->GetTeam()); player->Destroy();
        Database::Results threshold;
        if (!team || !db->Execute(threshold, "SELECT Value FROM Defines WHERE Name='LAST_BRIDGE_ART_ERA'") || !threshold.Step()) {
            if (team) team->Destroy(); fail("bridge artwork metadata unavailable"); return;
        }
        bool observed = team->IsBridgeBuilding(); int expectedStyle = team->GetCurrentEra() >= threshold.GetInt(0); team->Destroy();
        if (bridge != observed || style != expectedStyle) { fail("bridge callback disagrees with native state"); return; }
        ++g.calls["engine.GameplayBridgeChanged"];
        recordArtEvent(std::string("{\"type\":\"bridge\",\"bridge\":") + (bridge ? "true" : "false") + ",\"style\":" + num(style) + "}");
    }

    static std::string combatParticipant(ICvCombatInfo1* info, BattleUnitTypes side, int& player, int& unitID, int& damage, lua_State* L) {
        player = -1; unitID = -1; damage = -1;
        ICvUnit1* unit = info->GetUnit(side);
        if (unit) {
            player = unit->GetOwner(); unitID = unit->GetID(); damage = unit->GetDamage(); unit->Destroy();
            return "{\"kind\":\"unit\",\"player\":" + num(player) + ",\"id\":" + num(unitID) + "}";
        }
        ICvCity1* city = info->GetCity(side);
        if (!city) return "null";
        player = city->GetOwner(); int id = city->GetID(); city->Destroy();
        if (!readOnlyScalar(L, "Players[" + num(player) + "]:GetCityByID(" + num(id) + "):GetDamage()", damage)) fail("city combat damage getter unavailable");
        return "{\"kind\":\"city\",\"player\":" + num(player) + ",\"id\":" + num(id) + "}";
    }
    uint GameplayUnitCombat(ICvCombatInfo1* info) override {
        if (cl3events::active()) {
            cl3events::Event cl3_event("engine", "engine.GameplayUnitCombat");
            cl3_event.arg("info", "ICvCombatInfo1*", cl3events::combat(info));
            cl3_event.emit();
        }
        R1_ICV("engine.GameplayUnitCombat") return recordCombat(info, "engine.GameplayUnitCombat"); }
    uint GameplayCityCombat(ICvCombatInfo1* info) override {
        if (cl3events::active()) {
            cl3events::Event cl3_event("engine", "engine.GameplayCityCombat");
            cl3_event.arg("info", "ICvCombatInfo1*", cl3events::combat(info));
            cl3_event.emit();
        }
        R1_ICV("engine.GameplayCityCombat") return recordCombat(info, "engine.GameplayCityCombat"); }
    void GameplayCitySetDamage(ICvCity1* city, int damage, int oldDamage) override {
        if (cl3events::active()) {
            cl3events::Event cl3_event("engine", "engine.GameplayCitySetDamage");
            cl3_event.arg("city", "ICvCity1*", cl3events::city(city));
            cl3_event.arg("damage", "int", cl3events::integer(damage));
            cl3_event.arg("oldDamage", "int", cl3events::integer(oldDamage));
            cl3_event.emit();
        }
        R1_ICV("engine.GameplayCitySetDamage")
        ++g.calls["engine.GameplayCitySetDamage"];
        if (!city) { fail("city damage callback has no city"); return; }
        int player = city->GetOwner(), id = city->GetID(), observed = -1;
        if (!readOnlyScalar(script.state(), "Players[" + num(player) + "]:GetCityByID(" + num(id) + "):GetDamage()", observed)) {
            fail("city damage callback getter unavailable"); return;
        }
        // The setter calls before its write; graphics setup/kill callers also use this callback.
        // Record the actual getter as well as arguments. A later snapshot must prove application.
        std::string event = "{\"seq\":" + num((int)g.cityDamageEvents.size() + 1) + ",\"turn\":" + num(CvInterfacePtr<ICvGame1>(ctx->GetGame())->GetGameTurn());
        event += ",\"player\":" + num(player) + ",\"id\":" + num(id) + ",\"old_damage\":" + num(oldDamage);
        event += ",\"new_damage\":" + num(damage) + ",\"observed_damage\":" + num(observed) + "}";
        FILE* f = fopen((std::string(g.arg("out")) + "\\city_damage.jsonl").c_str(), "a");
        if (!f) { fail("cannot write city damage event"); return; }
        int wrote = fprintf(f, "%s\n", event.c_str());
        if (fclose(f) || wrote < 0) { fail("city damage event write failed"); return; }
        g.cityDamageEvents.push_back(event);
    }
    uint recordCombat(ICvCombatInfo1* info, const char* call) {
        // This callback precedes ResolveCombat. Record computed inputs, never resolve damage here.
        ++g.calls[call];
        if (!info) { fail("combat info unavailable"); return 0; }
        int beforeA = -1, beforeD = -1;
        std::string attacker = combatParticipant(info, BATTLE_UNIT_ATTACKER, g.combatAttackerPlayer, g.combatAttackerUnit, beforeA, script.state());
        std::string defender = combatParticipant(info, BATTLE_UNIT_DEFENDER, g.combatDefenderPlayer, g.combatDefenderUnit, beforeD, script.state());
        ICvPlot1* plot = info->GetPlot(); int x = -1, y = -1;
        if (plot) { plot->GetPosition(x, y); plot->Destroy(); }
        g.combatFinalAttacker = info->GetFinalDamage(BATTLE_UNIT_ATTACKER);
        g.combatFinalDefender = info->GetFinalDamage(BATTLE_UNIT_DEFENDER);
        std::string event = "{\"seq\":" + num(++g.combatSequence) + ",\"turn\":" + num(CvInterfacePtr<ICvGame1>(ctx->GetGame())->GetGameTurn()) + ",\"phase\":\"engine_callback\",\"type\":\"combat\",\"attacker\":" + attacker + ",\"defender\":" + defender;
        event += ",\"plot\":{\"x\":" + num(x) + ",\"y\":" + num(y) + "},\"ranged\":" + (info->GetAttackIsRanged() ? "true" : "false");
        event += ",\"attacker_advances\":" + std::string(info->GetAttackerAdvances() ? "true" : "false") + ",\"defender_retaliates\":" + (info->GetDefenderRetaliates() ? "true" : "false");
        event += ",\"attacker_inflicts\":" + num(info->GetDamageInflicted(BATTLE_UNIT_ATTACKER)) + ",\"defender_inflicts\":" + num(info->GetDamageInflicted(BATTLE_UNIT_DEFENDER));
        event += ",\"attacker_before_damage\":" + (beforeA < 0 ? std::string("null") : num(beforeA)) + ",\"defender_before_damage\":" + (beforeD < 0 ? std::string("null") : num(beforeD));
        event += ",\"attacker_final_damage\":" + num(g.combatFinalAttacker) + ",\"defender_final_damage\":" + num(g.combatFinalDefender) + "}";
        FILE* f = fopen((std::string(g.arg("out")) + "\\combat.jsonl").c_str(), "a");
        if (!f) { fail("cannot write combat event"); return 0; }
        int wrote = fprintf(f, "%s\n", event.c_str());
        if (fclose(f) || wrote < 0) { fail("combat event write failed"); return 0; }
        g.lastCombat = event;
        g.combatEvents.push_back(event);
        for (int side = BATTLE_UNIT_ATTACKER; side <= BATTLE_UNIT_DEFENDER; ++side) {
            ICvUnit1* unit = info->GetUnit((BattleUnitTypes)side);
            if (unit && info->GetFinalDamage((BattleUnitTypes)side) >= unit->GetMaxHitPoints())
                g.lethalCombatUnits.push_back(std::make_pair((int)unit->GetOwner(), unit->GetID()));
            if (unit) unit->Destroy();
        }
        return 0; // same unused animation/message-group handle as the preceding headless no-op
    }

    // Turn flow of a single-player game: the exe hands the DLL one Update per frame; the local human ends the turn
    // with a TurnComplete message to itself; the exe clears its per-turn flags when the DLL starts a new turn.
    PlayerTypes active() { return CvInterfacePtr<ICvGame1>(ctx->GetGame())->GetActivePlayer(); }
    void sendTurnComplete() override { R1_ICV("engine.sendTurnComplete") turnComplete[active()] = true; }
    void sendAutoMoves() override {
        if (cl3events::active()) { cl3events::Event cl3_event("engine", "engine.sendAutoMoves"); cl3_event.emit(); }
        R1_ICV("engine.sendAutoMoves")
        typedef void (*AutoMoves)(int);
        AutoMoves run=(AutoMoves)GetProcAddress(GetModuleHandleA("CvGameCore_Expansion2.dll"),"Civ5CL5AutoMoves");
        if(!run) { engineUnsupported("engine.sendAutoMoves.native_export"); return; }
        run(active());
    }
    void TradeVisuals_ActivatePopupRoute(int route) override {
        R1_ICV("engine.TradeVisuals_ActivatePopupRoute")
        if(cl3events::active()) { cl3events::Event cl3_event("engine", "engine.TradeVisuals_ActivatePopupRoute"); cl3_event.arg("iRoute","int",cl3events::integer(route)); cl3_event.emit(); }
    }
    void TradeVisuals_DeactivatePopupRoute() override {
        R1_ICV("engine.TradeVisuals_DeactivatePopupRoute")
        if(cl3events::active()) { cl3events::Event cl3_event("engine", "engine.TradeVisuals_DeactivatePopupRoute"); cl3_event.emit(); }
    }
    bool sendTurnUnready() override { R1_ICV("engine.sendTurnUnready") turnComplete[active()] = false; ++unready; return true; }   // a unit still needs orders: the exe cancels the local end turn
    bool scratchCall(const std::string& code, std::string* result=NULL) {
        lua_State* L=script.state(); int top=lua_gettop(L);
        ICvDeal1* deal=ui.GetScratchDeal(); if (!deal) return false;
        bool ok=luaL_loadstring(L,("local deal=...; "+code).c_str())==0;
        if (ok) { ctx->GetScriptSystemUtility()->PushCvDealInstance(L,deal); ok=lua_pcall(L,1,result?1:0,0)==0; }
        if (ok && result) { ok=lua_type(L,-1)==LUA_TSTRING; if(ok) *result=lua_tostring(L,-1); }
        if (!ok) fail(std::string("native scratch deal call failed: ")+(lua_tostring(L,-1)?lua_tostring(L,-1):"non-string result"));
        lua_settop(L,top); deal->Destroy(); return ok;
    }
    bool refreshTradeItems() {
        return scratchCall("local rows={}; deal:ResetIterator(); for i=1,deal:GetNumItems() do local t,d,f,a,b,c,flag,p=deal:GetNextItem(); rows[#rows+1]=string.format('{\"index\":%d,\"type\":%d,\"duration\":%d,\"final_turn\":%d,\"data1\":%d,\"data2\":%d,\"data3\":%d,\"flag\":%s,\"from\":%d}',i-1,t,d,f,a,b,c,tostring(flag),p); end; return '['..table.concat(rows,',')..']'",&g.tradeItems);
    }
    void DoClearDiplomacyTradeTable() override {
        if (cl3events::active()) { cl3events::Event cl3_event("engine", "engine.DoClearDiplomacyTradeTable"); cl3_event.emit(); }
        R1_ICV("engine.DoClearDiplomacyTradeTable")
        scratchCall("deal:ClearItems()");
    }
    void sendNetDealAccepted(PlayerTypes from, PlayerTypes to, ICvDeal1* deal, int value, int ours, int theirs) const override {
        if (cl3events::active()) { cl3events::Event cl3_event("engine", "engine.sendNetDealAccepted"); cl3_event.arg("from", "PlayerTypes", cl3events::integer(from)); cl3_event.arg("to", "PlayerTypes", cl3events::integer(to)); cl3_event.arg("deal", "ICvDeal1*", cl3events::opaque(deal != NULL)); cl3_event.arg("value", "int", cl3events::integer(value)); cl3_event.arg("ours", "int", cl3events::integer(ours)); cl3_event.arg("theirs", "int", cl3events::integer(theirs)); cl3_event.emit(); }
        R1_ICV("engine.sendNetDealAccepted")
        CvInterfacePtr<ICvPlayer1> player(CvInterfacePtr<ICvGame1>(ctx->GetGame())->GetPlayer(to));
        CvInterfacePtr<ICvDealAI1> ai(player->GetDealAI());
        ai->DoAcceptedDeal(from,deal,value,ours,theirs);
        g.tradeResult="{\"status\":\"accepted\",\"value\":"+num(value)+",\"ai_offers_value\":"+num(ours)+",\"human_offers_value\":"+num(theirs)+"}";
        const_cast<Engine*>(this)->ui.SetDealInTransit(false);
    }
    void GameplayDiplomacyAILeaderMessage(PlayerTypes player, DiploUIStateTypes state, const char* message, LeaderheadAnimationTypes animation, int data) override {
        if (cl3events::active()) {
            cl3events::Event cl3_event("engine", "engine.GameplayDiplomacyAILeaderMessage");
            cl3_event.arg("player", "PlayerTypes", cl3events::integer(player));
            cl3_event.arg("state", "DiploUIStateTypes", cl3events::integer(state));
            cl3_event.arg("message", "const char*", cl3events::string(message));
            cl3_event.arg("animation", "LeaderheadAnimationTypes", cl3events::integer(animation));
            cl3_event.arg("data", "int", cl3events::integer(data));
            cl3_event.emit();
        }
        R1_ICV("engine.GameplayDiplomacyAILeaderMessage")
        printf("diplomacy requires UI: player=%d state=%d animation=%d data=%d message=%s\n", player, state, animation, data, message ? message : ""); fflush(stdout);
#ifdef CIV5_HOST_X64
        if (message && g.insideNativeUpdate && g.diplomacyIntroduction && !g.diplomacyResponding
            && g.introductionUpdate == g.nativeUpdateSerial && g.diplomacyTo == active()
            && state == DIPLO_UI_STATE_DEFAULT_ROOT && animation == LEADERHEAD_ANIM_INTRO && data == -1
            && player >= 0 && player < MAX_MAJOR_CIVS && player != g.diplomacyFrom) {
            bool duplicate = false;
            for (size_t i = 0; i < g.introductions.size(); ++i) if (g.introductions[i].from == player) duplicate = true;
            if (duplicate || g.introductions.size() >= MAX_MAJOR_CIVS - 1) {
                engineUnsupported("CL6.duplicate_or_excess_introduction"); return;
            }
            typedef const char* (*TextProvenance)(const char*);
            TextProvenance provenance=(TextProvenance)GetProcAddress(GetModuleHandleA("CvGameCore_Expansion2.dll"),"Civ5CL5TextProvenance");
            QueuedIntroduction next; next.from = player; next.to = active(); next.message = message;
            next.provenance = provenance ? provenance(message) : "null";
            g.introductions.push_back(next);
            // Publish this queued modal at the frame boundary, after native sequential-player handoff.
            ui.diploActive = false;
            FILE* log = fopen((std::string(g.arg("out"))+"\\simultaneous_diplomacy.jsonl").c_str(),"a");
            if (!log) { fail("cannot journal simultaneous introductions"); return; }
            int wrote = fprintf(log,"{\"native_update\":%u,\"head\":%d,\"queued\":%d,\"count\":%u}\n",
                g.nativeUpdateSerial,g.diplomacyFrom,player,(unsigned)g.introductions.size());
            if (fclose(log) || wrote < 0) { fail("simultaneous introduction journal failed"); return; }
            ++g.calls["engine.GameplayDiplomacyAILeaderMessage"]; return;
        }
        if(message && (g.diplomacyFrom==-1 || (g.diplomacyResponding && player==g.diplomacyFrom))) {
            typedef const char* (*TextProvenance)(const char*);
            TextProvenance provenance=(TextProvenance)GetProcAddress(GetModuleHandleA("CvGameCore_Expansion2.dll"),"Civ5CL5TextProvenance");
            g.diplomacyRawMessage=message; g.diplomacyTextProvenance=provenance?provenance(message):"null";
        }
        if ((!strcmp(g.arg("session"), "stdio") || !strcmp(g.arg("session"), "core")) && (state == DIPLO_UI_STATE_DISCUSS_WORK_WITH_US || state == DIPLO_UI_STATE_BLANK_DISCUSSION || state == DIPLO_UI_STATE_BLANK_DISCUSSION_MEAN_HUMAN || state == DIPLO_UI_STATE_TRADE_AI_MAKES_OFFER || state == DIPLO_UI_STATE_TRADE_AI_MAKES_GENEROUS_OFFER || (state==DIPLO_UI_STATE_DEFAULT_ROOT && animation==LEADERHEAD_ANIM_INTRO) || state==DIPLO_UI_STATE_DISCUSS_COOP_WAR) && (state==DIPLO_UI_STATE_DISCUSS_COOP_WAR ? data>=0 && data<MAX_MAJOR_CIVS && data!=player && data!=active() : data==-1) && g.diplomacyFrom == -1 && message) {
            g.diplomacyFrom = player; g.diplomacyTo = active(); g.diplomacyState = state; g.diplomacyTarget=data; g.diplomacyMessage = message;
            g.diplomacyIntroduction = state == DIPLO_UI_STATE_DEFAULT_ROOT && animation == LEADERHEAD_ANIM_INTRO;
            g.introductionUpdate = g.nativeUpdateSerial;
            if (state==DIPLO_UI_STATE_TRADE_AI_MAKES_OFFER || state==DIPLO_UI_STATE_TRADE_AI_MAKES_GENEROUS_OFFER) {
                std::string items;
                if (!scratchCall("local rows={}; deal:ResetIterator(); assert(deal:GetNumItems()>0); for i=1,deal:GetNumItems() do local t,d,f,a,b,c,flag,p=deal:GetNextItem(); rows[#rows+1]=string.format('{\"type\":%d,\"duration\":%d,\"final_turn\":%d,\"data1\":%d,\"data2\":%d,\"data3\":%d,\"flag\":%s,\"from\":%d}',t,d,f,a,b,c,tostring(flag),p); end; return '['..table.concat(rows,',')..']'",&items)) return;
                g.diplomacyMessage += "\nOffered items: " + items;
                if (!refreshTradeItems()) return;
                g.tradeResult.clear();
                FILE* log=fopen((std::string(g.arg("out"))+"\\trade_offers.jsonl").c_str(),"a");
                if (!log) { fail("cannot journal offered trade"); return; }
                int wrote=fprintf(log,"{\"turn\":%d,\"from\":%d,\"to\":%d,\"state\":%d,\"items\":%s}\n",CvInterfacePtr<ICvGame1>(ctx->GetGame())->GetGameTurn(),player,active(),state,items.c_str());
                if(fclose(log)||wrote<0) { fail("trade offer journal failed"); return; }
            }
            ui.diploActive = true; ++g.calls["engine.GameplayDiplomacyAILeaderMessage"]; return;
        }
        if (g.diplomacyResponding && g.diplomacyState==DIPLO_UI_STATE_TRADE_AI_MAKES_GENEROUS_OFFER
            && player==g.diplomacyFrom && state==DIPLO_UI_STATE_BLANK_DISCUSSION_MEAN_HUMAN && message && data==-1) {
            g.diplomacyState=state; g.diplomacyReply=message; ++g.calls["engine.GameplayDiplomacyAILeaderMessage"]; return;
        }
        if (g.diplomacyResponding && player == g.diplomacyFrom && (state == DIPLO_UI_STATE_BLANK_DISCUSSION || state == DIPLO_UI_STATE_TRADE_AI_REJECTS_OFFER) && message && data == -1) {
            g.diplomacyReply = message; ++g.calls["engine.GameplayDiplomacyAILeaderMessage"]; return;
        }
#endif
        if (strcmp(g.arg("intro-greeting", "reject"), "close") || state != DIPLO_UI_STATE_DEFAULT_ROOT ||
            animation != LEADERHEAD_ANIM_INTRO || data != -1 || greetingPlayer != -1) {
            engineUnsupported("engine.GameplayDiplomacyAILeaderMessage"); return;
        }
        ++g.calls["engine.GameplayDiplomacyAILeaderMessage"];
        greetingPlayer = player; ui.diploActive = true;
    }
    void update(ICvGame1* game) {
        cl12RunningMemoryGate();
        ++g.nativeUpdateSerial; g.insideNativeUpdate = true;
        { CL9_SCOPE(NativeUpdate) game->Update(); }
        g.insideNativeUpdate = false;
        if (!g.introductions.empty()) ui.diploActive = true;
        if (greetingPlayer < 0 || !g.errMsg.empty()) return;
        // Send() sets m_bRequestActive AFTER its callback: complete only when the frame has returned.
        // LeaderHeadRoot.OnReturn -> RequestLeaveLeader; no deal, policy or response is selected.
        FILE* f = fopen((std::string(g.arg("out")) + "\\events.jsonl").c_str(), "a");
        if (!f) { fail("cannot write greeting event"); return; }
        int wrote = fprintf(f, "{\"seq\":%d,\"turn\":%d,\"phase\":\"engine_callback\",\"type\":\"intro_greeting\",\"from\":%d,\"state\":0,\"animation\":1,\"data\":-1,\"action\":\"close\"}\n", ++greetingSequence, game->GetGameTurn(), greetingPlayer);
        if (fclose(f) || wrote < 0) { fail("greeting event write failed"); return; }
        ICvPlayer1* human = game->GetPlayer(game->GetActivePlayer());
        human->ActiveDiplomacyRequestComplete(); human->Destroy();
        greetingPlayer = -1; ui.diploActive = false;
    }
    bool HasSentTurnComplete() override { R1_ICV("engine.HasSentTurnComplete") return turnComplete[active()]; }
    bool HasReceivedTurnComplete(PlayerTypes p) override { R1_ICV("engine.HasReceivedTurnComplete") return p >= 0 && p < MAX_PLAYERS && turnComplete[p]; }
    void DoTurn() override { R1_ICV("engine.DoTurn") memset(turnComplete, 0, sizeof turnComplete); }
    bool CanAdvanceTurn() override { R1_ICV("engine.CanAdvanceTurn") return true; }
    bool allAICivsProcessedThisTurn() const override { R1_ICV("engine.allAICivsProcessedThisTurn") return true; }   // every AI runs in this process
    bool allAIProcessedThisTurn() const override { R1_ICV("engine.allAIProcessedThisTurn") return true; }
    bool GetAutorun() override { R1_ICV("engine.GetAutorun") return false; }
    // the exe's stored user options: defaults, except "Wait at end of turn" so the turn ends only on the scripted End Turn
    bool getPlayerOption(PlayerOptionTypes e) override { R1_ICV("engine.getPlayerOption") return e == PLAYEROPTION_WAIT_END_TURN_HASH; }   // asked by type hash
    void netMessageDebugLog(const std::string& m) const override { R1_ICV("engine.netMessageDebugLog") printf("net: %s\n", m.c_str()); }
    // player-entered names are sanitised by the exe; text markup brackets and control characters go (keys and plain names pass unchanged)
    void stripSpecialCharacters(CvString& name) override { R1_ICV("engine.stripSpecialCharacters")
        std::string o;
        for (size_t i = 0; i < name.size(); ++i) if ((unsigned char)name[i] >= 32 && name[i] != '[' && name[i] != ']') o += name[i];
        name = o.c_str();
    }
    bool IsGameCoreThread() override { R1_ICV("engine.IsGameCoreThread") return true; }  // one thread runs the game core and the "engine"
    bool GetAdvisorBadAttackInterrupt() override { R1_ICV("engine.GetAdvisorBadAttackInterrupt") return false; }     // the advisor option "warn before a bad attack" is off
    bool GetAdvisorCityAttackInterrupt() override { R1_ICV("engine.GetAdvisorCityAttackInterrupt") return false; }
    bool GetDone() override { R1_ICV("engine.GetDone") return g.current == "teardown"; }        // "the application is shutting down" (unit entities are then left to die with the process)
    bool IsPlayerConnected(PlayerTypes p) override { R1_ICV("engine.IsPlayerConnected") return CvInterfacePtr<ICvPlayer1>(CvInterfacePtr<ICvGame1>(ctx->GetGame())->GetPlayer(p))->IsHuman(); }    // the one human is this process
    // the exe's network id of a player's connection after a load: the local human is this process (0), AIs have none;
    // the DLL only swaps these in CvGame::setActivePlayer for hot seat / PBEM
    int getAssignedNetworkID(int p) override { R1_ICV("engine.getAssignedNetworkID") return CvInterfacePtr<ICvPlayer1>(CvInterfacePtr<ICvGame1>(ctx->GetGame())->GetPlayer((PlayerTypes)p))->IsHuman() ? 0 : -1; }
    // net sends of a single-player game are delivered to the local handler, as the exe does
    void sendPlayerOption(PlayerOptionTypes e, bool b) override { R1_ICV("engine.sendPlayerOption")           // sent by type hash, stored by index (CvPlayer::isOption)
        int i = ctx->GetInfoTypeForHash((uint)e, true);
        if (i < 0) { fail("player option hash " + num((int)e) + " has no PlayerOptions row"); return; }
        ctx->GetNetMessageHandler()->ResponsePlayerOption(active(), (PlayerOptionTypes)i, b);
    }
    void sendPushMission(int unit, MissionTypes m, int d1, int d2, int flags, bool shift) override { R1_ICV("engine.sendPushMission") ctx->GetNetMessageHandler()->ResponsePushMission(active(), unit, m, d1, d2, flags, shift); }
    void sendMinorPledgeProtection(PlayerTypes major, PlayerTypes minor, bool protect, bool broken) override {
        R1_ICV("engine.sendMinorPledgeProtection")
        if (major < 0 || major >= MAX_MAJOR_CIVS || minor < MAX_MAJOR_CIVS || minor >= MAX_CIV_PLAYERS) {
            fail("invalid pledge participants"); return;
        }
        std::string expression = "(Players[" + num(minor) + "]:IsProtectedByMajor(" + num(major) + ") and 1 or 0)";
        int before = -1, after = -1;
        if (!readOnlyScalar(script.state(), expression, before)) { fail("pledge before-state unavailable"); return; }
        ICvNetMessageHandler2* net = ctx->GetNetMessageHandler()->QueryInterface<ICvNetMessageHandler2>();
        if (!net) { fail("pledge response interface unavailable"); return; }
        net->ResponsePledgeMinorProtection(major, minor, protect, broken);
        net->Destroy();
        if (!readOnlyScalar(script.state(), expression, after) || after != (protect ? 1 : 0)) {
            fail("pledge response did not establish the requested protection state"); return;
        }
        FILE* f = fopen((std::string(g.arg("out")) + "\\minor_protection.jsonl").c_str(), "a");
        if (!f) { fail("cannot write pledge response"); return; }
        int wrote = fprintf(f, "{\"turn\":%d,\"major\":%d,\"minor\":%d,\"protect\":%s,\"broken\":%s,\"before\":%d,\"after\":%d}\n",
            CvInterfacePtr<ICvGame1>(ctx->GetGame())->GetGameTurn(), major, minor, protect ? "true" : "false", broken ? "true" : "false", before, after);
        if (fclose(f) || wrote < 0) fail("pledge response write failed");
    }
    void sendMinorBullyGold(PlayerTypes major, PlayerTypes minor, int gold) override {
        R1_ICV("engine.sendMinorBullyGold")
        if (major < 0 || major >= MAX_MAJOR_CIVS || minor < MAX_MAJOR_CIVS || minor >= MAX_CIV_PLAYERS || gold <= 0) {
            fail("invalid gold tribute request"); return;
        }
        int allowed = -1;
        std::string expression = "(Players[" + num(minor) + "]:CanMajorBullyGold(" + num(major) + ") and 1 or 0)";
        if (!readOnlyScalar(script.state(), expression, allowed)) { fail("tribute eligibility unavailable"); return; }
        ICvPlayer1* player = CvInterfacePtr<ICvGame1>(ctx->GetGame())->GetPlayer(major);
        int before = player->GetGold(); player->Destroy();
        ICvNetMessageHandler2* net = ctx->GetNetMessageHandler()->QueryInterface<ICvNetMessageHandler2>();
        if (!net) { fail("gold tribute response interface unavailable"); return; }
        net->ResponseMinorCivBullyGold(major, minor, gold);
        net->Destroy();
        player = CvInterfacePtr<ICvGame1>(ctx->GetGame())->GetPlayer(major);
        int after = player->GetGold(); player->Destroy();
        if (allowed && after <= before) { fail("eligible gold tribute produced no treasury increase"); return; }
        FILE* f = fopen((std::string(g.arg("out")) + "\\minor_bully_gold.jsonl").c_str(), "a");
        if (!f) { fail("cannot write gold tribute response"); return; }
        int wrote = fprintf(f, "{\"turn\":%d,\"major\":%d,\"minor\":%d,\"requested_gold\":%d,\"eligible\":%s,\"before\":%d,\"after\":%d}\n",
            CvInterfacePtr<ICvGame1>(ctx->GetGame())->GetGameTurn(), major, minor, gold, allowed ? "true" : "false", before, after);
        if (fclose(f) || wrote < 0) fail("gold tribute response write failed");
    }
    void PublishNewGameTurn(int turn) override {
        if (cl3events::active()) {
            cl3events::Event cl3_event("engine", "engine.PublishNewGameTurn");
            cl3_event.arg("turn", "int", cl3events::integer(turn));
            cl3_event.emit();
        }
        R1_ICV("engine.PublishNewGameTurn") g.turn = turn; }
    void GameplayTurnChanged(int turn) override {
        if (cl3events::active()) {
            cl3events::Event cl3_event("engine", "engine.GameplayTurnChanged");
            cl3_event.arg("turn", "int", cl3events::integer(turn));
            cl3_event.emit();
        }
        R1_ICV("engine.GameplayTurnChanged") g.turn = turn; }

};

// ---- scenario: new game, one command, one turn, snapshots -----------------------------------------------------
static int infoType(ICvGameContext1* ctx, const char* type) {
    int i = ctx->GetInfoTypeForString(type, true);
    if (i < 0) fail(std::string("unknown type ") + type);
    return i;
}

// The setup screen's work: a single-player duel on the fixture map script, no city states, fixed civs and seeds.
// Slots beyond the two players are closed; the DLL turns closed major slots into observers itself (CvGame::InitPlayers).
static bool createGame(ICvGameContext1* ctx, Engine& engine, const char* mapScript, unsigned seed, std::string& err) {
    bool big = !strcmp(g.arg("profile"), "big-43");
    if (big && MAX_MAJOR_CIVS != 43) { err = "big-43 requires the 43-major build"; return false; }
    ICvPreGame1* pre = ctx->GetPreGame();
    pre->setGameType(GAME_SINGLE_PLAYER);
    pre->setWorldSize((WorldSizeTypes)infoType(ctx, big ? "WORLDSIZE_HUGE" : "WORLDSIZE_DUEL"), true);
    pre->setGameSpeed((GameSpeedTypes)infoType(ctx, "GAMESPEED_STANDARD"));
    pre->setEra((EraTypes)infoType(ctx, "ERA_ANCIENT"));
    pre->setNumMinorCivs(big ? 20 : 0);
    pre->setGameTurn(0);                                // a new game; CvGame::init derives the era's start turn from 0
    pre->setCalendar(CALENDAR_DEFAULT);
    HandicapTypes handicap = (HandicapTypes)infoType(ctx, "HANDICAP_PRINCE");
    const char* civs[2][2] = { { "CIVILIZATION_ROME", "LEADER_AUGUSTUS" }, { "CIVILIZATION_GREECE", "LEADER_ALEXANDER" } };
    lua_State* L = engine.script.state();
    if (big && luaL_dofile(L, mapScript)) { err = lua_tostring(L, -1); lua_pop(L, 1); return false; }
    if (big) {
        lua_getglobal(L, "R4Majors");
        if (!lua_istable(L, -1) || lua_objlen(L, -1) != 43) { err = "fixture requires 43 R4Majors"; return false; }
    }
    for (int p = 0; p < (big ? 43 : 2); ++p) {
        const char* civ = big ? NULL : civs[p][0];
        const char* leader = big ? NULL : civs[p][1];
        if (big) {
            lua_rawgeti(L, -1, p + 1);
            if (!lua_istable(L, -1)) { err = "invalid R4 major entry"; return false; }
            lua_rawgeti(L, -1, 1); lua_rawgeti(L, -2, 2);
            civ = lua_tostring(L, -2); leader = lua_tostring(L, -1);
            if (!civ || !leader) { err = "missing R4 civ/leader type"; return false; }
        }
        pre->setSlotStatus((PlayerTypes)p, !big && p == 0 ? SS_TAKEN : SS_COMPUTER);
        pre->setSlotClaim((PlayerTypes)p, SLOTCLAIM_ASSIGNED);
        pre->setCivilization((PlayerTypes)p, (CivilizationTypes)infoType(ctx, civ));
        pre->setLeaderHead((PlayerTypes)p, (LeaderHeadTypes)infoType(ctx, leader));
        pre->setHandicap((PlayerTypes)p, handicap);
        pre->setTeamType((PlayerTypes)p, (TeamTypes)p);
        if (big) lua_pop(L, 3);
    }
    if (big) {
        lua_pop(L, 1); lua_getglobal(L, "R4Minors");
        if (!lua_istable(L, -1) || lua_objlen(L, -1) != 20) { err = "fixture requires 20 R4Minors"; return false; }
        for (int i = 0; i < 20; ++i) {
            lua_rawgeti(L, -1, i + 1);
            const char* type = lua_tostring(L, -1);
            if (!type) { err = "missing R4 minor type"; return false; }
            pre->setMinorCivType((PlayerTypes)(43+i), (MinorCivTypes)infoType(ctx, type));
            lua_pop(L, 1);
        }
        lua_pop(L, 1);
    }
    for (int p = big ? 43 : 2; p < MAX_MAJOR_CIVS; ++p) pre->setSlotStatus((PlayerTypes)p, SS_CLOSED);
    pre->setActivePlayer((PlayerTypes)0);
    pre->setMapScriptName(mapScript);
    pre->setMapRandomSeed(seed);
    pre->setSyncRandomSeed(seed);
    pre->setGameStarted(true);
    if (!g.errMsg.empty()) { err = g.errMsg; return false; }
    ICvGame1* game = ctx->GetGame();
    game->Init(handicap);
    if (!game->Init2()) { err = "ICvGame1::Init2 failed (map script?)"; return false; }
    game->DoGameStarted();
    return true;
}

// Hashes everything the DLL would write into a save (game, map, teams, players, supporting data) without storing it:
// the strongest cheap equality test of the whole DLL state. FNV-1a 64 over the serialized bytes.
struct HashStream : FDataStream {
    unsigned long long h; unsigned pos; FILE* dump;
    std::string take() { char hex[24]; sprintf(hex, "%016llx", h); h = 14695981039346656037ULL; return hex; }   // hash so far, then restart      // CIV5_STATE_DUMP=1: the bytes go to <out>\state_<name>.bin too (diagnostic)
    FILE* trace; unsigned traceFrom, traceTo; size_t dllBase, dllSize;   // CIV5_STATE_TRACE=from-to: callers of each write in that range (save_trace.py symbolizes)
    HashStream() : h(14695981039346656037ULL), pos(0), dump(NULL), trace(NULL), traceFrom(0), traceTo(0), dllBase(0), dllSize(0) {}
    unsigned int WriteIt(unsigned int n, const void* buf) override {
        for (unsigned i = 0; i < n; ++i) { h ^= ((const unsigned char*)buf)[i]; h *= 1099511628211ULL; }
        if (dump) fwrite(buf, 1, n, dump);
        if (trace && pos >= traceFrom && pos < traceTo) {      // same raw stack walk as save.cpp's read trace
            fprintf(trace, "%u %u ", pos, n);
#ifdef CIV5_HOST_X64
            traceX64Callers(trace, dllBase, dllSize);
#else
            unsigned* sp = (unsigned*)_AddressOfReturnAddress();
            for (int i = 0, found = 0; i < 512 && found < 4; ++i) {
                unsigned a = sp[i];
                if (a < dllBase + 0x1000 || a >= dllBase + dllSize) continue;
                const unsigned char* c = (const unsigned char*)a;
                if (c[-5] != 0xe8 && !(c[-6] == 0xff && (c[-5] & 0x38) == 0x10) && !(c[-2] == 0xff && (c[-1] & 0x38) == 0x10) && !(c[-3] == 0xff && (c[-2] & 0x38) == 0x10)) continue;
                fprintf(trace, found++ ? ",%x" : "%x", a - (unsigned)dllBase);
            }
#endif
            for (unsigned i = 0; i < n && i < 8; ++i) fprintf(trace, i ? "%02x" : " %02x", ((const unsigned char*)buf)[i]);
            fprintf(trace, "\n");
        }
        pos += n; return n;
    }
    unsigned int ReadIt(unsigned int, void*) override { return 0; }
    void Skip(unsigned int n) override { pos += n; }
    void Rewind() override {}
    bool AtEnd() const override { return true; }
    void FastFwd() override {}
    unsigned int GetPosition() const override { return pos; }
    unsigned int GetEOF() const override { return pos; }
    void RaiseException(std::exception&) const override { fail("state hash: the DLL raised a stream exception"); }   // FireWorks' own is not linkable (see save.cpp)
};

// Per block, because three of them cannot be equal across processes by VP's own doing (found with CIV5_STATE_DUMP +
// CIV5_STATE_TRACE): CvGameTrade serializes m_routesPerPlayer (vector<vector<int>>) as raw bytes with heap pointers,
// CvNotifications::Notification leaves m_iExtraGameData / m_ePlayerID uninitialised in Clear(), and CvTeam's
// m_abForcePeace / m_abWonLatestWar region carries two uninitialised bytes. Those go under "volatile"; the map and the
// supporting data compare.
struct StateHashes { std::string game, map, teams, players, support; unsigned bytes; };
static StateHashes stateHash(ICvGameContext1* ctx, const char* name) {
    StateHashes r;
    HashStream s;
    if (getenv("CIV5_STATE_DUMP")) s.dump = fopen((std::string(g.arg("out")) + "\\state_" + name + ".bin").c_str(), "wb");
    if (getenv("CIV5_STATE_TRACE") && sscanf(getenv("CIV5_STATE_TRACE"), "%u-%u", &s.traceFrom, &s.traceTo) == 2) {
        s.dllBase = (size_t)GetModuleHandleA("CvGameCore_Expansion2.dll");
        s.dllSize = ((IMAGE_NT_HEADERS*)(s.dllBase + ((IMAGE_DOS_HEADER*)s.dllBase)->e_lfanew))->OptionalHeader.SizeOfImage;
        s.trace = fopen((std::string(g.arg("out")) + "\\save_trace.txt").c_str(), "w");
    }
    CvInterfacePtr<ICvGame1>(ctx->GetGame())->Write(s);
    r.game = s.take(); unsigned game = s.pos;
    ctx->GetMap()->Write(s);
    r.map = s.take(); unsigned map = s.pos;
    for (int t = 0; t < MAX_TEAMS; ++t) ctx->GetTeam((TeamTypes)t)->Write(s);
    r.teams = s.take(); unsigned teams = s.pos;
    for (int p = 0; p < MAX_PLAYERS; ++p) CvInterfacePtr<ICvPlayer1>(CvInterfacePtr<ICvGame1>(ctx->GetGame())->GetPlayer((PlayerTypes)p))->Write(s);
    r.players = s.take(); unsigned players = s.pos;
    CvInterfacePtr<ICvGame1>(ctx->GetGame())->WriteSupportingClassData(s);
    r.support = s.take();
    if (s.trace) { fclose(s.trace); s.trace = NULL; }
    if (s.dump) { fclose(s.dump); printf("state dump %s: game ..%u map ..%u teams ..%u players ..%u support ..%u\n", name, game, map, teams, players, s.pos); }
    r.bytes = s.pos;
    return r;
}

static std::string typeName(ICvGameContext1* ctx, CivilizationTypes e) { ICvCivilizationInfo1* i = ctx->GetCivilizationInfo(e); return i ? i->GetType() : "NO_CIVILIZATION"; }
static std::string typeName(ICvGameContext1* ctx, UnitTypes e) { ICvUnitInfo1* i = ctx->GetUnitInfo(e); return i ? i->GetType() : "NO_UNIT"; }

struct ById { template <class T> bool operator()(T* a, T* b) const { return a->GetID() < b->GetID(); } };

#include "diagnostics.h"
static lua_State* g_snapshotLua = NULL;
static Database::Connection* g_snapshotDb = NULL;
#include "observation.h"
#include "perf.h"
static double perfSerialization = 0, perfProjection = 0, perfSnapshotIO = 0, perfEngine = 0;
static int stateHashEvery = 1;

// Diagnostic projection of the game through the DLL's read-only interfaces (CONTRACT.md); consumes no RNG.
static bool snapshot(ICvGameContext1* ctx, const char* name) {
    CL9_SCOPE(Snapshot)
    if (!strcmp(g.arg("diagnostics", "full"), "final") && strcmp(name, "final")) return true;
    ICvGame1* game = ctx->GetGame();
    ICvMap1* map = ctx->GetMap();
    std::string j = "{\"version\": 2, \"turn\": " + num(game->GetGameTurn()) + ", \"game_state\": " + num(game->GetGameState());
    j += ", \"active_player\": " + num(game->GetActivePlayer());
    double perfStarted = perfEnabled() ? perfNow() : 0;
    if (stateHashEvery == 1 || game->GetGameTurn() % stateHashEvery == 0 || !strcmp(name, "initial") || !strcmp(name, "final")) {
        StateHashes sh = stateHash(ctx, name);             // the DLL's own serialization
        j += ",\n \"state_hash\": {\"map\": \"" + sh.map + "\", \"support\": \"" + sh.support + "\", \"bytes\": " + num(sh.bytes) + "}";
        j += ",\n \"volatile\": {\"state_hash_game\": \"" + sh.game + "\", \"state_hash_teams\": \"" + sh.teams + "\", \"state_hash_players\": \"" + sh.players + "\"}";
        if (perfEnabled()) perfSerialization += perfNow() - perfStarted;
    } else j += ",\n \"state_hash\": null,\n \"volatile\": {}";
    perfStarted = perfEnabled() ? perfNow() : 0;
    j += ",\n \"players\": [";
    bool first = true;
    for (int p = 0; p < MAX_PLAYERS; ++p) {
        ICvPlayer1* pl = game->GetPlayer((PlayerTypes)p);
        if (!pl || !pl->IsEverAlive()) continue;
        j += std::string(first ? "" : ",") + "\n  {\"id\": " + num(p) + ", \"civ\": " + jstr(typeName(ctx, pl->GetCivilizationType()));
        j += std::string(", \"human\": ") + (pl->IsHuman() ? "true" : "false") + ", \"alive\": " + (pl->IsAlive() ? "true" : "false");
        j += std::string(", \"turn_active\": ") + (pl->IsTurnActive() ? "true" : "false") + ", \"gold\": " + num(pl->GetGold()) + ", \"num_cities\": " + num(pl->GetNumCities());
        std::vector<ICvCity1*> cities; int it = 0;
        for (ICvCity1* c = pl->FirstCity(&it); c; c = pl->NextCity(&it)) cities.push_back(c);
        std::sort(cities.begin(), cities.end(), ById());
        j += ",\n   \"cities\": [";
        for (size_t i = 0; i < cities.size(); ++i)
            j += std::string(i ? ", " : "") + "{\"id\": " + num(cities[i]->GetID()) + ", \"name\": " + jstr(cities[i]->GetName()) + ", \"x\": " + num(cities[i]->GetX()) + ", \"y\": " + num(cities[i]->GetY()) + ", \"pop\": " + num(cities[i]->GetPopulation()) + "}";
        std::vector<ICvUnit1*> units; it = 0;
        for (ICvUnit1* u = pl->FirstUnit(&it); u; u = pl->NextUnit(&it)) units.push_back(u);
        std::sort(units.begin(), units.end(), ById());
        j += "],\n   \"units\": [";
        for (size_t i = 0; i < units.size(); ++i)
            j += std::string(i ? ", " : "") + "{\"id\": " + num(units[i]->GetID()) + ", \"type\": " + jstr(typeName(ctx, units[i]->GetUnitType())) + ", \"x\": " + num(units[i]->GetX()) + ", \"y\": " + num(units[i]->GetY()) + ", \"moves\": " + num(units[i]->MovesLeft()) + ", \"damage\": " + num(units[i]->GetDamage()) + "}";
        j += "]}";
        first = false;
    }
    unsigned long long h = 14695981039346656037ULL;    // FNV-1a over the plot fields the scenario can change
    int w = map->GetGridWidth(), hgt = map->GetGridHeight(), land = 0, owned = 0;
    for (int i = 0; i < w * hgt; ++i) {
        ICvPlot1* pt = map->GetPlotByIndex(i);
        int f[] = { pt->GetPlotType(), pt->GetTerrainType(), pt->GetFeatureType(), pt->GetOwner(), pt->GetImprovementType(), pt->GetRouteType(), pt->GetResourceType(), pt->GetNumUnits() };
        for (size_t k = 0; k < sizeof f / sizeof *f; ++k) { h ^= (unsigned)f[k]; h *= 1099511628211ULL; }
        land += !pt->IsWater(); owned += pt->GetOwner() != NO_PLAYER;
    }
    char hex[24]; sprintf(hex, "%016llx", h);
    j += "],\n \"map\": {\"w\": " + num(w) + ", \"h\": " + num(hgt) + ", \"land\": " + num(land) + ", \"owned\": " + num(owned) + ", \"plots_hash\": \"" + hex + "\"}";
    j += ",\n \"diagnostics\": " + diagnostics(ctx, g_snapshotLua, g_snapshotDb);
    j += ",\n \"excluded\": [\"religion\", \"policies\", \"deals\", \"notifications\", \"espionage\", \"replay\", \"tactical AI state\", \"city yields and production beyond current human selection\"]}\n";
    std::string file = std::string("snap_") + name + ".json";
    if (perfEnabled()) perfProjection += perfNow() - perfStarted;
    perfStarted = perfEnabled() ? perfNow() : 0;
    FILE* f = fopen((std::string(g.arg("out")) + "\\" + file).c_str(), "wb");
    if (!f) return false;
    size_t wrote = fwrite(j.data(), 1, j.size(), f);
    int closed = fclose(f);
    if (wrote != j.size() || closed) return false;
    if (perfEnabled()) perfSnapshotIO += perfNow() - perfStarted;
    g.snapshots.push_back(file);
    return writePlayerObservations(ctx, g_snapshotLua, g_snapshotDb, name);
}

static bool validate(ICvGameContext1* ctx, std::string& err) {
    CvInterfacePtr<ICvGame1> game(ctx->GetGame());
    CvInterfacePtr<ICvMap1> map(ctx->GetMap());
    int w = map->GetGridWidth(), h = map->GetGridHeight();
    if (w <= 0 || h <= 0 || map->NumPlots() != w * h) { err = "map grid " + num(w) + "x" + num(h) + " with " + num(map->NumPlots()) + " plots"; return false; }
    if (!game->IsFinalInitialized()) { err = "game is not final-initialized"; return false; }
    int majors = 0, humans = 0;
    for (int p = 0; p < MAX_MAJOR_CIVS; ++p) {
        CvInterfacePtr<ICvPlayer1> pl(game->GetPlayer((PlayerTypes)p));
        if (!pl->IsAlive()) continue;
        ++majors; humans += pl->IsHuman();
        int it = 0;
        CvInterfacePtr<ICvUnit1> first(pl->FirstUnit(&it));
        if (!first && !pl->GetNumCities()) { err = "player " + num(p) + " is alive with no unit and no city"; return false; }
    }
    if (!strcmp(g.arg("profile"), "big-43")) {
        int minors = 0;
        for (int p = 43; p < 63; ++p) {
            ICvPlayer1* player = game->GetPlayer((PlayerTypes)p);
            minors += player->IsAlive(); player->Destroy();
        }
        ICvPlayer1* barbarians = game->GetPlayer(BARBARIAN_PLAYER);
        bool barbariansAlive = barbarians->IsAlive(); barbarians->Destroy();
        bool newGame = !strcmp(g.arg("mode"), "new");
        if (!majors || (newGame && (majors != 43 || minors != 20)) || humans || !barbariansAlive || w != 128 || h != 80) {
            err = "big-43 requires 43 AI majors, 20 minors, barbarians and a 128x80 map"; return false;
        }
    } else {
        if (!majors || !humans) { err = num(majors) + " majors alive, " + num(humans) + " human"; return false; }
        if (!strcmp(g.arg("mode"), "new") && (majors != 2 || humans != 1)) { err = "the duel should have 2 majors alive and 1 human: " + num(majors) + " / " + num(humans); return false; }
    }
    g.turn = game->GetGameTurn();
    g.alive = majors;
    return true;
}

// Neighbours in the same row are adjacent whatever the hex row offset; try them first.
static ICvPlot1* neighbour(ICvMap1* map, int x, int y, int d) {
    static const int odd[6][2] = { {1,0}, {-1,0}, {0,1}, {1,1}, {0,-1}, {1,-1} }, even[6][2] = { {1,0}, {-1,0}, {-1,1}, {0,1}, {-1,-1}, {0,-1} };
    const int* o = (y & 1) ? odd[d] : even[d];
    return map->GetPlot(x + o[0], y + o[1]);
}

// One real command: the human's first combat unit moves one plot, through the net message handler like the UI's
// order would arrive. Moving the settler is avoided so the capital site stays the scenario's.
static bool moveCommand(ICvGameContext1* ctx, Engine& engine, std::string& err) {
    ICvGame1* game = ctx->GetGame();
    ICvPlayer1* human = game->GetPlayer(game->GetActivePlayer());
    if (!human->IsTurnActive()) { err = "human player is not turn-active"; return false; }
    ICvUnit1* unit = NULL; ICvPlot1* to = NULL; int it = 0;
    for (ICvUnit1* u = human->FirstUnit(&it); u && !to; u = human->NextUnit(&it)) {
        if (!u->IsCombatUnit() || u->MovesLeft() <= 0) continue;
        for (int d = 0; d < 6 && !to; ++d) {
            ICvPlot1* p = neighbour(ctx->GetMap(), u->GetX(), u->GetY(), d);
            if (p && !p->IsWater() && u->CanMoveInto(p)) { to = p; unit = u; }
        }
    }
    if (!to) { err = "no combat unit with a legal land move"; return false; }
    int id = unit->GetID(), x0 = unit->GetX(), y0 = unit->GetY(), moves0 = unit->MovesLeft(), tx, ty;
    to->GetPosition(tx, ty);
    printf("command: unit %d %s at (%d,%d) moves %d -> (%d,%d)\n", id, typeName(ctx, unit->GetUnitType()).c_str(), x0, y0, moves0, tx, ty);
    if (!journal(ctx, "human_active", human->GetID(), id, "move", "{\"x\":" + num(tx) + ",\"y\":" + num(ty) + "}")) return false;
    ctx->GetNetMessageHandler()->ResponsePushMission(human->GetID(), id, (MissionTypes)infoType(ctx, "MISSION_MOVE_TO"), tx, ty, 0, false);
    for (int i = 0; i < 200 && human->GetUnit(id) && human->GetUnit(id)->IsBusy(); ++i) engine.update(game);   // the mission timer counts down per frame
    ICvUnit1* u = human->GetUnit(id);
    if (!u) { err = "unit vanished after the move order"; return false; }
    printf("command: unit %d now at (%d,%d) moves %d\n", id, u->GetX(), u->GetY(), u->MovesLeft());
    if (u->GetX() != tx || u->GetY() != ty) { err = "unit did not reach (" + num(tx) + "," + num(ty) + "): at (" + num(u->GetX()) + "," + num(u->GetY()) + ")"; return false; }
    if (u->MovesLeft() >= moves0) { err = "moves left did not decrease: " + num(moves0) + " -> " + num(u->MovesLeft()); return false; }
    g.movedUnit = id; g.movesAfterCommand = u->MovesLeft();
    return true;
}

// A fresh game starts with nobody active: the first frames run CvGame::doTurn, which activates the human (a loaded
// game is already there). Commands need an active human.
static bool activateHuman(ICvGameContext1* ctx, Engine& engine, std::string& err) {
    ICvGame1* game = ctx->GetGame();
    for (int i = 0; i < 1000 && !game->GetPlayer(game->GetActivePlayer())->IsTurnActive(); ++i) engine.update(game);
    g.turn = game->GetGameTurn();
    if (!game->GetPlayer(game->GetActivePlayer())->IsTurnActive()) { err = "the human player did not become turn-active"; return false; }
    return true;
}

// A full turn: the human's TurnComplete, then frames until the next game turn has started and the human is
// active again; every living AI (and the barbarians) must have had its turn in between.
static bool sessionDiplomacy(ICvGameContext1* ctx, Engine& engine, std::string& err);
#include "core/turn.h"
#include "cl7_deadline.h"
static bool playTurn(ICvGameContext1* ctx, Engine& engine, std::string& err, bool autoSkip = true) {
    ICvGame1* game = ctx->GetGame();
    ICvPlayer1* human = game->GetPlayer(game->GetActivePlayer());
    int start = game->GetGameTurn();
    size_t priorDeaths = g.lethalCombatUnits.size();
    bool aiSeen[MAX_PLAYERS] = {}, aiAlive[MAX_PLAYERS] = {};
    for (int p = 0; p < MAX_PLAYERS; ++p) { ICvPlayer1* pl = game->GetPlayer((PlayerTypes)p); aiAlive[p] = pl->IsAlive() && !pl->IsHuman(); }
    DWORD t0 = GetTickCount();
    DWORD began = t0, timeout = coreTurnControl ? coreTurnControl->timeout : 90000;
    Cl7Deadline deadlineTelemetry;
    int frames = 0, presses = 0, skips = 0, unready0 = engine.unready;
    // The scripted human does what the UI lets a player do: every unit still awaiting orders gets the unit panel's
    // "Skip Turn" (MISSION_SKIP through the net message handler); once the DLL reports canEndTurn - computed by
    // UpdateTestEndTurn, which the exe calls every frame - the End Turn button issues CONTROL_ENDTURN (ActionInfoPanel.lua).
    char press[64];
    sprintf(press, "Game.DoControl(%d)", infoType(ctx, "CONTROL_ENDTURN"));
    MissionTypes skip = (MissionTypes)infoType(ctx, "MISSION_SKIP");
    turnProgress(ctx, start, 0, began, "running");
    for (; frames < 100000 && GetTickCount() - t0 < timeout; ++frames) {       // cooperative bound between engine frames
        game->UpdateTestEndTurn();
        const char* resumeLab=getenv("CIV5_CL12_RESUME_LAB");
        // Qualification of loaded Post-turn state: native frames, no button command.
        bool frameOnly=resumeLab && !strcmp(resumeLab,"1");
        if (!frameOnly && game->GetGameTurn() == start && human->IsTurnActive() && !engine.turnComplete[human->GetID()] && strcmp(g.arg("inject"), "stuckturn")) {   // stuckturn: nobody ends the turn
            if (engine.ui.endTurn) {
                if (!autoSkip && presses) { err = "explicit end_turn was cancelled by the engine"; return false; }
                if (!journal(ctx, "human_active", human->GetID(), -1, "end_turn", "{}")) return false;
                if (luaL_dostring(engine.script.state(), press)) { err = std::string("lua: ") + lua_tostring(engine.script.L, -1); return false; }
                ++presses;
            } else {
                if (!autoSkip) { err = "end_turn is not applicable: orders or another choice are still required"; return false; }
                int it = 0;
                for (ICvUnit1* u = human->FirstUnit(&it); u; u = human->NextUnit(&it))
                    if (u->ReadyToSelect() && !u->IsBusy()) { if (!journal(ctx, "human_active", human->GetID(), u->GetID(), "skip", "{}")) return false; ctx->GetNetMessageHandler()->ResponsePushMission(human->GetID(), u->GetID(), skip, -1, -1, 0, false); ++skips; break; }
            }
            if (presses + skips > 1000) { err = "the human cannot end the turn: " + num(skips) + " skips, " + num(presses) + " presses"; break; }
        }
        engine.update(game);
        turnProgress(ctx, start, frames + 1, began, "running");
        for (int p = 0; p < MAX_PLAYERS; ++p) if (aiAlive[p] && !aiSeen[p] && game->GetPlayer((PlayerTypes)p)->IsTurnActive()) aiSeen[p] = true;
        if (!g.errMsg.empty()) { err = "stopped after a failure"; return false; }
        if (g.diplomacyFrom >= 0) {
            if (!sessionDiplomacy(ctx, engine, err)) return false;
            if (!coreTurnControl) t0 = GetTickCount(); // Preserve the stdio host's separate response wait.
            else { t0 += coreTurnControl->suspendedMilliseconds; coreTurnControl->suspendedMilliseconds = 0; }
        }
        if (coreTurnControl && GetTickCount() - t0 >= timeout) {
            deadlineTelemetry.sample(true,start,GetTickCount()-t0,timeout);
            err = "turn deadline exceeded after a native frame or progress callback";
            turnProgress(ctx, start, frames + 1, began, "incomplete");
            return false;
        }
        deadlineTelemetry.sample(false,start,GetTickCount()-t0,timeout);
        if (game->GetGameTurn() > start && human->IsTurnActive()) break;
    }
    printf("turn: %d -> %d after %d frames, %lu ms; %d units skipped, end turn pressed %d times, %d cancelled by the game\n",
           start, game->GetGameTurn(), frames, GetTickCount() - t0, skips, presses, engine.unready - unready0);
    if (game->GetGameTurn() != start + 1 || !human->IsTurnActive()) {
        if(GetTickCount()-t0>=timeout) deadlineTelemetry.sample(true,start,GetTickCount()-t0,timeout);
        turnProgress(ctx, start, frames, began, "incomplete");
        char q[200]; sprintf(q, "print('blocking', Players[%d]:GetEndTurnBlockingType(), 'busy', Players[%d]:HasBusyUnit())", human->GetID(), human->GetID());
        if (luaL_dostring(engine.script.state(), q)) printf("lua: %s\n", lua_tostring(engine.script.L, -1));
        printf("turn: units needing AI update %d, busy %d, turn complete flag %d, can end turn %d, active %d\n", human->HasUnitsThatNeedAIUpdate(), human->HasBusyUnitOrCity(), engine.turnComplete[human->GetID()], engine.ui.endTurn, game->GetNumGameTurnActive());
        if (err.empty()) err = "turn did not complete: turn " + num(game->GetGameTurn()) + ", human active " + num(human->IsTurnActive());
        return false;
    }
    for (int p = 0; p < MAX_PLAYERS; ++p)
        if (aiAlive[p] && !aiSeen[p]) { err = "player " + num(p) + " (AI) was never turn-active during the turn"; return false; }
    if (g.movedUnit >= 0) {
        ICvUnit1* u = human->GetUnit(g.movedUnit);
        if (!u) {
            std::pair<int, int> key((int)human->GetID(), g.movedUnit);
            if (std::find(g.lethalCombatUnits.begin() + priorDeaths, g.lethalCombatUnits.end(), key) == g.lethalCombatUnits.end()) {
                err = "moved unit is gone without observed lethal combat"; return false;
            }
            g.movedUnit = -1; g.movesAfterCommand = -1;
        } else if (u->MovesLeft() <= g.movesAfterCommand) { err = "moves were not restored: " + num(u->MovesLeft()); return false; }
    }
    g.turn = game->GetGameTurn();
    turnProgress(ctx, start, frames + 1, began, "completed");
    if (coreTurnControl && GetTickCount() - t0 >= timeout) {
        deadlineTelemetry.sample(true,start,GetTickCount()-t0,timeout);
        err = "turn deadline exceeded after the completion callback";
        turnProgress(ctx, start, frames + 1, began, "incomplete");
        return false;
    }
    return true;
}

#include "actions.h"
#include "cl5_readback.h"
#include "session.h"
#include "r12_lab.h"
#include "core/commands.h"

// All slots remain computer-controlled; no spare major slot exists for VP's SetAIAutoPlay observer.
static bool playAITurn(ICvGameContext1* ctx, Engine& engine, std::string& err) {
    ICvGame1* game = ctx->GetGame();
    int start = game->GetGameTurn();
    DWORD t0 = GetTickCount();
    bool alive[MAX_PLAYERS] = {};
    for (int p = 0; p < MAX_PLAYERS; ++p) {
        ICvPlayer1* player = game->GetPlayer((PlayerTypes)p);
        alive[p] = player->IsAlive();
        bool human = player->IsHuman(); player->Destroy();
        if (alive[p] && human) { err = "AI profile contains a human"; return false; }
    }
    if (!journal(ctx, "ai_batch", 0, -1, "end_turn", "{}")) return false;
    while (game->GetGameTurn() == start && GetTickCount() - t0 < 1800000) {
        engine.update(game);
        if (!g.errMsg.empty()) { err = g.errMsg; return false; }
    }
    if (game->GetGameTurn() != start + 1) { err = "AI turn did not complete within 1800 seconds"; return false; }
    // An AI can activate and finish inside one Update; the DLL's completion callback cannot miss that interval.
    g.alive = 0;
    for (int p = 0; p < MAX_PLAYERS; ++p) {
        ICvPlayer1* player = game->GetPlayer((PlayerTypes)p);
        bool stillAlive = player->IsAlive(); player->Destroy();
        if (p < MAX_MAJOR_CIVS && stillAlive) ++g.alive;
        if (alive[p] && stillAlive && g.aiTurnEnded[p] < start) {
            err = "AI player has no completed turn callback: " + num(p); return false;
        }
    }
    g.turn = game->GetGameTurn();
    return true;
}

static bool bigSample(ICvGameContext1* ctx, int turn, DWORD elapsed, std::string& err) {
    std::string name = "turn_" + num(turn);
    if (!snapshot(ctx, name.c_str())) { err = "R4 checkpoint write failed"; return false; }
#ifdef CIV5_HOST_X64
    if (perfEnabled()) {
        FILE* f = fopen((std::string(g.arg("out")) + "\\perf.jsonl").c_str(), "ab");
        if (!f) { err = "cannot open performance measurements"; return false; }
        int wrote = fprintf(f, "{\"turn\":%d,\"engine_s\":%.9f,\"state_hash_s\":%.9f,\"projection_s\":%.9f,\"snapshot_io_s\":%.9f,\"journals\":%s}\n",
            turn, perfEngine, perfSerialization, perfProjection, perfSnapshotIO, r1_perf_json().c_str());
        int closed = fclose(f);
        if (wrote < 0 || closed) { err = "cannot write performance measurements"; return false; }
    }
#endif
    // The stand samples the paused process at every boundary, then acknowledges; sampling is outside simulation time.
    printf("R4_SAMPLE %d %lu %s\n", turn, elapsed, name.c_str());
    if (!strcmp(g.arg("turn-ack"), "stdio")) {
        char line[16];
        if (!fgets(line, sizeof line, stdin) || strcmp(line, "continue\n")) { err = "missing R4 sampling acknowledgment"; return false; }
    }
    return true;
}

typedef ICvGameContext1* (*GetContext)();

#ifdef CIV5_CL2_REFERENCE
#include "cl2_probe/readback.h"
#endif
#ifdef CIV5_CL4_REFERENCE
#include "cl4_probe/reference.h"
#endif

static int usage(const char* why) { printf("%s\nusage: civ5host.exe --mode init|new|load --out <dir> --db <copy> --text <copy> [--game <dir>] [--dll <file>] [--save <file>] [--map <lua>] [--mods <registry.json>] [--seed N] [--turns N] [--command move|none] [--inject assert|dllassert|unsupported|hang|crash|stuckturn]\n", why); return 3; }

static int runHost(int argc, char** argv) {
    setvbuf(stdout, NULL, _IONBF, 0);                   // progress survives a crash in the DLL
    if ((argc - 1) % 2) return usage("every option needs a value");
    for (int i = 1; i + 1 < argc; i += 2) {
        if (strncmp(argv[i], "--", 2)) return usage(argv[i]);
        const std::string key = argv[i] + 2;
        const char* allowed[] = { "mode", "out", "db", "text", "game", "dll", "save", "map", "seed", "turns", "command", "inject", "actions", "post-load", "diagnostics", "session", "intro-greeting", "observe-players", "observation-version" };
        bool known = key == "profile" || key == "turn-ack" || key == "mods" || key == "state-hash-every";
#ifdef CIV5_HOST_X64
        known |= key == "fixture" || key == "save-out" || key == "save-version" || key == "tutorial-settings-copy";
#endif
        for (size_t k = 0; k < sizeof allowed / sizeof *allowed; ++k) known |= key == allowed[k];
        if (!known || g.args.count(key)) return usage("unknown or duplicate option");
        g.args[argv[i] + 2] = argv[i + 1];
    }
#ifdef CIV5_HOST_X64
    if (strcmp(g.arg("mode"), "new") && strcmp(g.arg("mode"), "load")) return usage("x64 requires --mode new or load");
    char executable[MAX_PATH];
    DWORD pathLength = GetModuleFileNameA(NULL, executable, MAX_PATH);
    if (!pathLength || pathLength >= MAX_PATH) return 3;
    std::string binary(executable), root = binary.substr(0, binary.find_last_of("\\/")) + "\\..\\..\\..";
    if (g.args.count("fixture")) {
        if (strcmp(g.arg("fixture"), "tiny_map.lua") || g.args.count("map")) return usage("--fixture supports tiny_map.lua and cannot accompany --map");
        if (!g.args.count("out")) g.args["out"] = root + "\\host\\work\\r1\\manual";
        if (!CreateDirectoryA(g.arg("out"), NULL)) return usage("fixture output directory must be new and its parent must exist");
        const char* databases[] = {"db", "text"};
        const char* filenames[] = {"modded.db", "localization.db"};
        for (int i = 0; i < 2; ++i) {
            std::string source = g.arg(databases[i], (root + "\\host\\work\\" + filenames[i]).c_str());
            std::string target = std::string(g.arg("out")) + "\\" + filenames[i];
            if (!CopyFileA(source.c_str(), target.c_str(), TRUE)) return usage("cannot copy private database");
            g.args[databases[i]] = target;
        }
        g.args["map"] = root + "\\host\\fixtures\\tiny_map.lua";
    }
    if (!g.args.count("dll")) g.args["dll"] = binary.substr(0, binary.find_last_of("\\/")) + "\\CvGameCore_Expansion2.dll";
    std::string callJournal = std::string(g.arg("out")) + "\\calls.jsonl";
    if (!SetEnvironmentVariableA("CIV5_R1_JOURNAL", callJournal.c_str())) return 3;
    SetErrorMode(SEM_FAILCRITICALERRORS | SEM_NOGPFAULTERRORBOX);
#endif
    std::string mode = g.arg("mode"), out = g.arg("out");
    if (mode != "init" && mode != "new" && mode != "load") return usage("--mode must be init, new or load");
    if (out.empty() || !*g.arg("db") || !*g.arg("text")) return usage("--out, --db and --text are required");
    if (mode == "load" && !*g.arg("save")) return usage("--save is required with --mode load");
    if (mode == "new" && !*g.arg("map")) return usage("--map is required with --mode new");
#ifdef CIV5_HOST_X64
    if (g.args.count("save-out") && (!*g.arg("save-out") || GetFileAttributesA(g.arg("save-out")) != INVALID_FILE_ATTRIBUTES))
        return usage("--save-out requires a new file path (existing files are never overwritten)");
    if (strcmp(g.arg("save-version", "2"), "1") && strcmp(g.arg("save-version", "2"), "2"))
        return usage("--save-version must be 1 or 2");
    configureRuntimeSaveVersion((unsigned)atoi(g.arg("save-version", "2")));
#endif
    if (g.args.count("observe-players")) {
        std::string raw = g.arg("observe-players"), part;
        if ((mode != "new" && !(mode == "load" && !strcmp(g.arg("observation-version"), "2")))
            || raw.empty() || raw[raw.size()-1] == ',') return usage("observe-players requires new game or load v2 and a nonempty player list");
        std::istringstream input(raw);
        while (std::getline(input, part, ',')) {
            if (part.empty() || part.size() > 2 || strspn(part.c_str(), "0123456789") != part.size()
                || (part.size() > 1 && part[0] == '0')) return usage("invalid observation player");
            int player = atoi(part.c_str());
            if (player >= MAX_PLAYERS || std::find(g.observePlayers.begin(), g.observePlayers.end(), player) != g.observePlayers.end())
                return usage("invalid or duplicate observation player");
            g.observePlayers.push_back(player);
        }
    }
    if (g.args.count("observation-version") && (g.observePlayers.empty()
        || (strcmp(g.arg("observation-version"), "1") && strcmp(g.arg("observation-version"), "2"))))
        return usage("observation-version requires observe-players and version 1 or 2");
    std::string game = g.arg("game", "Z:\\SteamLibrary\\steamapps\\common\\Sid Meier's Civilization V");
    std::string docs = std::string(getenv("USERPROFILE") ? getenv("USERPROFILE") : ".") + "\\Documents\\My Games\\Sid Meier's Civilization 5";
    std::string dll = g.arg("dll", (docs + "\\MODS\\(1) Community Patch\\CvGameCore_Expansion2.dll").c_str());
    g.args["dll"] = dll;
    for (size_t i = 0; i < sizeof kInputs / sizeof *kInputs; ++i)      // an input that is not there is a usage error, not a failed stage
        if (*g.arg(kInputs[i]) && GetFileAttributesA(g.arg(kInputs[i])) == INVALID_FILE_ATTRIBUTES) { printf("missing input --%s %s\n", kInputs[i], g.arg(kInputs[i])); return 3; }
    CreateDirectoryA(out.c_str(), NULL);
    g_logDir = out;
    int turns = 0;
    std::istringstream turnInput(g.arg("turns", "0"));
    if (!*g.arg("turns", "0") || strspn(g.arg("turns", "0"), "0123456789") != strlen(g.arg("turns", "0")) || !(turnInput >> turns) || turns < 0) return usage("invalid turns");
    bool ownerGame = !strcmp(g.arg("profile"), "owner-game");
    const char* hashEvery = g.arg("state-hash-every", "1");
    std::istringstream hashInput(hashEvery);
    if (!*hashEvery || strspn(hashEvery, "0123456789") != strlen(hashEvery) || !(hashInput >> stateHashEvery) || stateHashEvery < 1)
        return usage("state-hash-every must be a positive integer");
    if (stateHashEvery != 1 && !ownerGame && (*g.arg("session") || *g.arg("actions") || !g.observePlayers.empty()))
        return usage("sparse state hashes require batch without actions or player observations");
    std::string command = g.arg("command", turns > 0 ? "move" : "none"), inject = g.arg("inject");
    bool big = !strcmp(g.arg("profile"), "big-43");
    if (g.args.count("profile") && !ownerGame && (!big || (mode != "new" && mode != "load") || command != "none" || *g.arg("session") || *g.arg("actions") || !g.observePlayers.empty()))
        return usage("profile big-43 requires batch new/load, command none, no actions/session/player observations");
    if (ownerGame && (mode != "load" || command != "none" || strcmp(g.arg("session"), "stdio") ||
        *g.arg("actions") || g.observePlayers.empty() || strcmp(g.arg("observation-version"), "2")))
        return usage("profile owner-game requires load, stdio session, player observations v2 and command none");
    if (g.args.count("turn-ack") && (!big || strcmp(g.arg("turn-ack"), "stdio"))) return usage("turn-ack stdio requires big-43");
    if (command != "move" && command != "none") return usage("--command must be move or none");
    std::vector<Action> actions; std::string actionError;
    if (*g.arg("actions") && (mode == "init" || command != "none" || turns || !readActions(g.arg("actions"), actions, actionError)))
        return usage(actionError.empty() ? "actions require new/load, --command none and --turns 0" : actionError.c_str());
    std::string post = g.arg("post-load", "landmasses"), diag = g.arg("diagnostics", "full");
    if (post != "baseline" && post != "water" && post != "landmasses") return usage("invalid post-load setting (water, landmasses or baseline)");
    if (diag != "full" && diag != "final") return usage("invalid diagnostics setting");
    if (strcmp(g.arg("intro-greeting", "reject"), "reject") && strcmp(g.arg("intro-greeting"), "close")) return usage("invalid intro-greeting policy");
    if (g.args.count("session") && (strcmp(g.arg("session"), "stdio") || mode == "init" || command != "none" ||
        turns || *g.arg("actions") || diag != "full")) return usage("session requires stdio, new/load, command none, full diagnostics and no actions/turns");
    if (g.args.count("mods")) {
        try { activatedMods.load(g.arg("mods")); }
        catch (const std::exception& e) { return usage(e.what()); }
    }
    writeResult();

    // ---- init
    stageBegin("init");
    // Empty observed history is an artifact too; absence must not stand in for zero callbacks.
    FILE* cityDamageLog = fopen((out + "\\city_damage.jsonl").c_str(), "wb");
    if (!cityDamageLog) { stageEnd(false, "cannot create city damage journal"); return 2; }
    if (fclose(cityDamageLog)) { stageEnd(false, "cannot close city damage journal"); return 2; }
#ifdef CIV5_HOST_X64
    SetDllDirectoryA("");
    r1_call("host.LoadLibrary", "[\"CvGameCore_Expansion2.dll\"]");
#else
    SetDllDirectoryA(game.c_str());                     // CvGameDatabase, CvLocalization, lua51 live next to the exe
#endif
    HMODULE h = LoadLibraryA(dll.c_str());
    if (!h) { fail("cannot load " + dll + ": error " + num(GetLastError())); return 4; }
#ifdef CIV5_HOST_X64
    r1_call("host.LoadLibrary.completed");
    if (mode == "load" || *g.arg("save-out")) {
        char loadedDLL[MAX_PATH];
        DWORD length = GetModuleFileNameA(h, loadedDLL, MAX_PATH);
        std::string error;
        if (!length || length >= MAX_PATH) { stageEnd(false, "cannot identify loaded DLL for runtime save"); return 2; }
        // Hash the module the loader actually selected, before the engine can mutate its input databases.
        if (!prepareRuntimeSave(executable, loadedDLL, g.arg("db"), g.arg("text"),
                                g.arg(mode == "load" ? "save" : "map"), g.arg("mods"), error)) {
            stageEnd(false, error); return 2;
        }
    }
#endif
    if (!redirectImport(h, "USER32.dll", "MessageBoxA", (void*)quietMessageBox)) { fail("the DLL's MessageBoxA import was not found: an assert would block on a dialog"); return 4; }
    if (!redirectImport(h, "ole32.dll", "CoCreateGuid", (void*)sequentialGuid)) printf("note: CoCreateGuid not imported by the DLL; the game id stays random\n");
    GetContext get = (GetContext)GetProcAddress(h, "DllGetGameContext");
    ICvGameContext1* ctx = get ? get() : NULL;
    if (!ctx) { fail("no DllGetGameContext"); return 4; }
#ifdef CIV5_HOST_X64
    r1_call("host.DllGetGameContext.completed");
#endif
    printf("DLL %s\n", ctx->GetDLLVersion());

    Database::Connection db;                            // read-write: the DLL writes computed defines into it
    if (!db.Open(g.arg("db"), Database::OPEN_READWRITE)) { stageEnd(false, std::string("cannot open ") + g.arg("db")); return 2; }
#ifdef CIV5_HOST_X64
    r1_call("host.gameplay_database.opened");
#endif
    Database::Connection text;                          // the DLL looks text up through the localization library
    if (!text.Open(g.arg("text"), Database::OPEN_READWRITE)) { stageEnd(false, std::string("cannot open ") + g.arg("text")); return 2; }
#ifdef CIV5_HOST_X64
    r1_call("host.localization_database.opened");
#endif
#ifdef CIV5_HOST_X64
    typedef bool (*InitializeText)(const wchar_t*, Database::Connection&, const char*, const char*, bool);
    InitializeText initializeText = (InitializeText)GetProcAddress(h, "?Initialize@Localization@@YA_NPEB_WAEAVConnection@Database@@PEBD2_N@Z");
    if (!initializeText || !initializeText(NULL, text, "Languages", "en_US", false)) { stageEnd(false, "Localization dictionary initialization failed"); return 2; }
    r1_call("host.Localization.Initialize.completed");
#else
    std::wstring icu = std::wstring(game.begin(), game.end()) + L"\\Locale\\icudt44l.dat";
    if (!Localization::Initialize(icu.c_str(), text, "Languages", "en_US", false)) { stageEnd(false, "Localization::Initialize failed"); return 2; }
#endif
    // CvGame::GetDiploResponse joins gameplay Diplomacy_Responses with Language_en_US tags.
    // Both inputs are private run copies. ATTACH exposes the real localization view without copying/editing rows.
    {
        Database::Results attach;
        if (!db.Execute(attach, "ATTACH DATABASE ? AS localization") || !attach.Bind(1, g.arg("text")) || !attach.Execute()) {
            stageEnd(false, "cannot attach localization for gameplay text queries"); return 2;
        }
        Database::Results tags;
        if (!db.Execute(tags, "SELECT Tag FROM Language_en_US LIMIT 1") || !tags.Step()) {
            stageEnd(false, "gameplay connection has no localization tags"); return 2;
        }
    }
    Engine engine;
    if(g.args.count("tutorial-settings-copy")) {
        try { engine.configureTutorial(g.arg("tutorial-settings-copy")); }
        catch(const std::exception& error) { stageEnd(false,error.what()); return 2; }
    }
#ifdef CIV5_HOST_X64
    saveUI = &engine.ui;
#endif
    engine.db = &db;
    engine.ctx = ctx;
    engine.ui.ctx = ctx;
    engine.ui.script = &engine.script;
    engine.ui.db = &db;
    engine.cache = out + "\\";
    if (!ctx->SetDLLIFace(&engine)) { stageEnd(false, "SetDLLIFace failed"); return 2; }
    ctx->SetGameDatabase(&db);
    ICvGameContext2* ctx2 = ctx->QueryInterface<ICvGameContext2>();
    if (ctx2) ctx2->SetEngineUserInterface(&engine.ui);
    ctx->Init();
#ifdef CIV5_HOST_X64
    r1_call("host.CvGlobals.Init.completed");
#endif
    if (getenv("CIV5_P15_TRACE")) { ctx->SetLogging(true); ctx->SetAILogging(true); ctx->SetRandLogging(13); }
    ICvDLLDatabaseUtility1* util = ctx->GetDatabaseLoadUtility();
    bool ok = util && util->CacheGameDatabaseData();
    if (ok) ok = util->PerformDatabasePostProcessing();
    if (ok) printf("infos: %d civilizations, %d leaders, %d units, %d buildings, %d techs, %d policies\n",
                   ctx->GetNumCivilizationInfos(), ctx->GetNumLeaderHeadInfos(), ctx->GetNumUnitInfos(),
                   ctx->GetNumBuildingInfos(), ctx->GetNumTechInfos(), ctx->GetNumPolicyInfos());
    if (ok) ctx->GetScriptSystemUtility()->RegisterScriptLibraries(engine.script.state());   // Game, Map, Players, PlotTypes... as the exe gives every Lua context
    if (ok) g_snapshotLua = engine.script.state();
    if (ok) g_snapshotDb = &db;
    if (inject == "unsupported") engineUnsupported("ui.InjectedFault");
    if (inject == "assert") quietMessageBox(NULL, "Message: injected assert\n\n===", "Assertion Failed", 0);
    if (inject == "dllassert") ctx->GetInfoTypeForHash(1, false);     // the DLL's own ASSERT("Could not find resource hash") through the real dialog redirect
    if (inject == "hang") for (;;) Sleep(1000);
    if (inject == "crash") *(volatile int*)0 = 0;
    bool go = stageEnd(ok, ok ? "" : "CacheGameDatabaseData / PerformDatabasePostProcessing failed");

    // ---- create | load -> validate -> command -> turn -> snapshot
    std::string err;
    // after a load the exe also announces the game as started: DoGameStarted refreshes the per-player caches
    // (CvPlayerManager::Refresh "after loading a savegame": plot found values, area effects, military stats)
    if (go && mode == "load") {
        stageBegin("load"); go = loadSave(ctx, g.arg("save"), err);
        if (go && diag == "full") go = snapshot(ctx, "loaded");
        if (go) CvInterfacePtr<ICvGame1>(ctx->GetGame())->DoGameStarted();
        if (go && post == "water") {
            // CvPlot::Read leaves four derived water flags reset. Refresh(false) above invalidates
            // found values; restore the flags before their first lazy evaluation. Water first:
            // freshwater on land reads adjacent cached isLake(). This changes no landmass IDs/yields.
            // The public Lua getter with false forwards to CvPlot::updateWaterFlags, not RNG.
            const char* restore = "for _,water in ipairs({true,false}) do for i=0,Map.GetNumPlots()-1 do local p=Map.GetPlotByIndex(i) if p:IsWater()==water then p:IsFreshWater(false) end end end";
            if (luaL_dostring(engine.script.state(), restore)) { err = lua_tostring(engine.script.state(), -1); lua_pop(engine.script.state(), 1); go = false; }
        }
        // Default. The original client's map block after a load (its turn-0 and turn-1 saves, p15-reference-bundle)
        // equals this call's output byte for byte: it refreshes the same water flags and rebuilds the landmasses, which
        // zeroes CvLandmass::m_cContinentType. "water" alone kept the saved continent types (4-byte residual, REPORT.md).
        if (go && post == "landmasses") ctx->GetMap()->RecalculateLandmasses();
        if (go && diag == "full") go = snapshot(ctx, "post_load");
        go = stageEnd(go, err);
    }
    if (go && mode == "new") { stageBegin("create"); go = stageEnd(createGame(ctx, engine, g.arg("map"), (unsigned)atoi(g.arg("seed", "12345")), err), err); }
#ifdef CIV5_HOST_X64
    if (go) r1_call("host.DoGameStarted.completed");
#endif
    // Publish current readiness before the first action/snapshot. The exe refreshes this per frame;
    // snapshots and rejected requests must only read it. Auto-end-turn is disabled by this host.
    if (go && mode == "load") go=r12LoadedCopySetup(engine,err);
    if (go && mode != "init") CvInterfacePtr<ICvGame1>(ctx->GetGame())->UpdateTestEndTurn();
    if (go && mode != "init") { stageBegin("validate"); go = stageEnd(validate(ctx, err) && snapshot(ctx, "initial"), err.empty() ? "snapshot failed" : err); }
#ifdef CIV5_CL2_REFERENCE
    if (go && mode == "load") go = cl2Readback(engine.script.state(), out);
#endif
#ifdef CIV5_CL4_REFERENCE
    if (go && mode == "load") go = cl4Readback(ctx, engine, out);
#endif
    if (go && *g.arg("session")) {
        go = runSession(ctx, engine, err);
        if (!go) {
            // Transport failures between actions still belong to a real failed stage.
            if (g.errStage.empty()) stageBegin("command");
            fail(err.empty() ? "session failed" : err);
        }
    }
    if (go && !actions.empty()) go = runActions(ctx, engine, actions, err);
    if (go && mode != "init" && command == "move") { stageBegin("command"); go = stageEnd(activateHuman(ctx, engine, err) && moveCommand(ctx, engine, err) && snapshot(ctx, "after_command"), err.empty() ? "snapshot failed" : err); }
    if (go && big && !bigSample(ctx, CvInterfacePtr<ICvGame1>(ctx->GetGame())->GetGameTurn(), 0, err)) { fail(err); go = false; }
    int completedAITurn = -1;
    for (int t = 0; go && mode != "init" && t < turns; ++t) {
        stageBegin("turn");
#ifdef CIV5_HOST_X64
        if (perfEnabled()) { perfSerialization = perfProjection = perfSnapshotIO = 0; r1_perf_reset(); }
#endif
        DWORD started = GetTickCount();
        double perfStarted = perfEnabled() ? perfNow() : 0;
        bool played = big ? playAITurn(ctx, engine, err) : activateHuman(ctx, engine, err) && playTurn(ctx, engine, err);
        if (perfEnabled()) perfEngine = perfNow() - perfStarted;
        DWORD elapsed = GetTickCount() - started;
        if (played && big) played = bigSample(ctx, CvInterfacePtr<ICvGame1>(ctx->GetGame())->GetGameTurn(), elapsed, err);
        if (played && big) completedAITurn = CvInterfacePtr<ICvGame1>(ctx->GetGame())->GetGameTurn();
        go = stageEnd(played, err);
    }
    // The legacy --turns loop needs the same readiness refresh as an explicit end_turn action.
    if (go && mode != "init" && turns > 0) CvInterfacePtr<ICvGame1>(ctx->GetGame())->UpdateTestEndTurn();
    if (go && mode != "init") {
        stageBegin("snapshot");
        bool saved = snapshot(ctx, "final");
        err = "snapshot failed";
#ifdef CIV5_HOST_X64
        if (saved && *g.arg("save-out")) saved = writeRuntimeSave(ctx, g.arg("save-out"), err, completedAITurn);
#endif
        go = stageEnd(saved, err);
    }
    if (sessionOutput != INVALID_HANDLE_VALUE && sessionTurn >= 0) sessionState(ctx);

    // ---- teardown
    stageBegin("teardown");
    printf("teardown: context Uninit\n");
    ctx->Uninit();
    printf("teardown: localization Shutdown\n");
#ifdef CIV5_HOST_X64
    typedef bool (*ShutdownText)();
    ShutdownText shutdownText = (ShutdownText)GetProcAddress(h, "?Shutdown@Localization@@YA_NXZ");
    if (!shutdownText || !shutdownText()) { stageEnd(false, "Localization dictionary shutdown failed"); return 2; }
#else
    Localization::Shutdown();
#endif
    printf("teardown: text Close\n");
    text.Close();
    printf("teardown: database Close\n");
    db.Close();
    printf("teardown: FreeLibrary\n");
    FreeLibrary(h);
    stageEnd(true);
    if (g.status == "running") g.status = "pass";
    writeResult();
    printf("engine calls:\n");
    for (std::map<std::string, int>::iterator it = g.calls.begin(); it != g.calls.end(); ++it)
        printf("  %6d %s\n", it->second, it->first.c_str());
    printf("%s\n", g.status.c_str());
#ifdef CIV5_HOST_X64
    if (big) r1_call("host.R4.completed", ("[" + jstr(g.status) + "]").c_str());
#endif
    return g.status == "pass" ? 0 : 2;
}

int main(int argc, char** argv) {
#ifdef CIV5_HOST_X64
    r1_journal_configure();
#endif
    if (argc > 1 && (!strcmp(argv[1], "--db-read") || !strcmp(argv[1], "--db-bind"))) {
        extern int databaseReadMain(int, char**);
        return databaseReadMain(argc, argv); // isolated read-only database probe; no VP/game initialisation
    }
    // Reserve the inherited stdout pipe before any host/DLL progress output.
    bool session = false;
    for (int i = 1; i < argc; ++i) if (!strcmp(argv[i], "--session")) session = true;
    if (session) {
        if (!DuplicateHandle(GetCurrentProcess(), GetStdHandle(STD_OUTPUT_HANDLE), GetCurrentProcess(),
                             &sessionOutput, 0, FALSE, DUPLICATE_SAME_ACCESS) ||
            _dup2(_fileno(stderr), _fileno(stdout)) || !SetStdHandle(STD_OUTPUT_HANDLE, GetStdHandle(STD_ERROR_HANDLE))) return 3;
    }
    int code = runHost(argc, argv);
    if (session) {
        bool ok = code == 0 && sessionClosing;
        if (!sessionReply(ok ? "closed" : "error", ok ? "snap_final.json" : NULL,
                          ok ? "" : g.errMsg.empty() ? "host failed with exit code " + num(code) : g.errMsg)) {
            stageBegin("command");
            stageEnd(false, "final response write failed");
            code = 2;
        }
        CloseHandle(sessionOutput);
    }
    return code;
}
