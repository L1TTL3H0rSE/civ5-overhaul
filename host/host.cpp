/*  Headless host for the Vox Populi DLL: loads CvGameCore_Expansion2.dll the way the game does and plays the engine
    for it. Contract (command line, stages, result.json, exit codes): CONTRACT.md.

    Every engine method the DLL calls either lands in an override below (implemented), in a counted no-op listed in
    engine_policy.txt, or in an unsupported stub that fails the run (stubs.h is generated from the policy). */
#include "CvGameCoreDLLPCH.h"           // the DLL's own precompiled header: every type the interfaces mention
#include "CvDllInterfaces2.h"
#include "ICvDLLDatabaseUtility.h"
#include "stubs.h"
#include <lua.hpp>
#include <cstdio>
#include <map>
#include <vector>

std::string g_logDir;                                   // where fireworks.cpp puts the DLL's log files
bool loadSave(ICvGameContext1* ctx, const char* path, std::string& error);         // save.cpp

// ---- run state and result.json -------------------------------------------------------------------------------
static const char* const kStages[] = { "init", "create", "load", "validate", "command", "turn", "snapshot", "teardown" };
static const char* const kInputs[] = { "dll", "db", "text", "save", "map" };

static struct Run {
    std::map<std::string, std::string> args;            // --key value
    std::map<std::string, std::string> stages;          // name -> pass|fail|skipped|running
    std::string current;                                // stage in progress
    std::string status;                                 // running|pass|fail
    std::string errStage, errMsg;
    std::vector<std::string> asserts, snapshots;
    std::map<std::string, int> calls, unsupported;
    int turn, alive;
    DWORD t0;
    Run() : status("running"), turn(-1), alive(-1), t0(GetTickCount()) {}
    const char* arg(const char* k, const char* def = "") { std::map<std::string, std::string>::iterator it = args.find(k); return it == args.end() ? def : it->second.c_str(); }
} g;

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
    MoveFileExA(tmp.c_str(), path.c_str(), MOVEFILE_REPLACE_EXISTING);
}

static void fail(const std::string& msg) {               // first failure wins; later ones are only printed
    printf("FAIL [%s]: %s\n", g.current.c_str(), msg.c_str());
    if (g.errMsg.empty()) { g.errStage = g.current; g.errMsg = msg; }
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

void engineNoop(const char* name) { ++g.calls[name]; }

void engineUnsupported(const char* name) {
    ++g.calls[name];
    if (++g.unsupported[name] == 1) fail(std::string("unsupported engine call ") + name);
}

// The DLL's assert handler shows a MessageBox (Cancel = exit, OK = continue and ignore). Its import of MessageBoxA
// is pointed here: record, fail the stage, and answer Cancel so the DLL traps itself - unless the message is
// allow-listed in engine_policy.txt. Unattended runs never stop on a dialog and never continue silently.
static int WINAPI quietMessageBox(HWND, LPCSTR text, LPCSTR caption, UINT) {
    const char* msg = text && strstr(text, "Message:") ? strstr(text, "Message:") : text ? text : "";
    std::string m(msg);
    size_t end = m.find("\n\n==="); if (end != std::string::npos) m.resize(end);
    g.asserts.push_back(m);
    FILE* f = fopen((g_logDir + "\\asserts.log").c_str(), "a");
    if (f) { fprintf(f, "[%s] %s\n", caption, text); fclose(f); }
    for (const char* const* a = kAssertAllow; *a; ++a)
        if (m.find(*a) != std::string::npos) { printf("assert (allowed): %s\n", m.c_str()); writeResult(); return 1; }   // IDOK
    fail("assert: " + m);
    return 2;                                           // IDCANCEL: the DLL fires its own trap (exit 0xC000001D)
}

static void silenceAsserts(HMODULE h) {
    BYTE* base = (BYTE*)h;
    IMAGE_NT_HEADERS* nt = (IMAGE_NT_HEADERS*)(base + ((IMAGE_DOS_HEADER*)base)->e_lfanew);
    IMAGE_DATA_DIRECTORY dir = nt->OptionalHeader.DataDirectory[IMAGE_DIRECTORY_ENTRY_IMPORT];
    for (IMAGE_IMPORT_DESCRIPTOR* imp = (IMAGE_IMPORT_DESCRIPTOR*)(base + dir.VirtualAddress); imp->Name; ++imp) {
        if (_stricmp((char*)(base + imp->Name), "USER32.dll")) continue;
        IMAGE_THUNK_DATA* names = (IMAGE_THUNK_DATA*)(base + imp->OriginalFirstThunk);
        IMAGE_THUNK_DATA* addrs = (IMAGE_THUNK_DATA*)(base + imp->FirstThunk);
        for (; names->u1.AddressOfData; ++names, ++addrs) {
            if (names->u1.Ordinal & IMAGE_ORDINAL_FLAG) continue;
            if (strcmp((char*)((IMAGE_IMPORT_BY_NAME*)(base + names->u1.AddressOfData))->Name, "MessageBoxA")) continue;
            DWORD old;
            VirtualProtect(&addrs->u1.Function, sizeof(void*), PAGE_READWRITE, &old);
            addrs->u1.Function = (DWORD)quietMessageBox;
            VirtualProtect(&addrs->u1.Function, sizeof(void*), old, &old);
        }
    }
}

// ---- the engine as the DLL sees it ------------------------------------------------------------------------------
static bool same(const GUID& a, const GUID& b) { return memcmp(&a, &b, sizeof(GUID)) == 0; }

// Lua as the exe provides it: one state, every "thread" a coroutine with its own global table that falls back
// to the real one. The DLL's Lua framework (CvLuaSupport.cpp) expects Threads and IncludeFileList tables there.
struct ScriptSystem : ScriptSystemStubs {
    lua_State* L;
    ScriptSystem() : L(NULL) {}
    lua_State* CreateLuaThread(const char* name) override {
        if (!L) {
            L = luaL_newstate();
            luaL_openlibs(L);
            lua_newtable(L); lua_setglobal(L, "Threads");
            lua_newtable(L); lua_setglobal(L, "IncludeFileList");
        }
        lua_State* T = lua_newthread(L);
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
    void FreeLuaThread(lua_State*) override { ++g.calls["script.FreeLuaThread"]; }     // see CreateLuaThread
    bool LoadFile(lua_State* T, const char* file) override {
        if (luaL_loadfile(T, file) || lua_pcall(T, 0, 0, 0)) {
            printf("lua: %s: %s\n", file, lua_tostring(T, -1));
            lua_pop(T, 1);
            return false;
        }
        return true;
    }
    bool CallFunction(lua_State* T, unsigned int nArgs, unsigned int nRet) override {
        if (lua_pcall(T, nArgs, nRet, 0)) {
            printf("lua: %s\n", lua_tostring(T, -1));
            lua_pop(T, 1);
            return false;
        }
        return true;
    }
    bool CallCFunction(lua_State* T, lua_CFunction func, void* args) override { return lua_cpcall(T, func, args) == 0; }
};

struct UserInterface : UserInterfaceStubs {
    void* DLLCALL QueryInterface(GUID g) override {
        return same(g, guidICvUnknown) || same(g, guidICvUserInterface1) || same(g, guidICvUserInterface2) ? this : NULL;
    }
    void DLLCALL Destroy() override {}
};

struct Engine : EngineStubs {
    ScriptSystem script;
    UserInterface ui;
    Database::Connection* db;
    std::string cache;                                  // the DLL keeps its saved-game database here; ends with a backslash
    void* DLLCALL QueryInterface(GUID g) override {
        return same(g, guidICvUnknown) || same(g, guidICvEngineUtility1) || same(g, guidICvEngineUtility2)
            || same(g, guidICvEngineUtility3) || same(g, guidICvEngineUtility4) ? this : NULL;
    }
    void DLLCALL Destroy() override {}
    ICvEngineScriptSystem1* GetScriptSystem() override { return &script; }
    Database::Connection* GetModsDatabase() override { return db; }     // ponytail: the game database stands in for the mods one until something reads it
    bool IsHost() const override { return true; }
    bool ShouldValidateGameDatabase() const override { return false; }
    const char* GetCacheFolderPath() override { return cache.c_str(); }
    void InitGlobals() override { ++g.calls["engine.InitGlobals"]; }        // the exe prepares graphics here
    void UninitGlobals() override { ++g.calls["engine.UninitGlobals"]; }
};

typedef ICvGameContext1* (*GetContext)();

static int usage(const char* why) { printf("%s\nusage: civ5host.exe --mode init|new|load --out <dir> --db <copy> --text <copy> [--game <dir>] [--dll <file>] [--save <file>] [--map <lua>] [--turns N] [--command move|none] [--inject assert|unsupported|hang|crash]\n", why); return 3; }

int main(int argc, char** argv) {
    setvbuf(stdout, NULL, _IONBF, 0);                   // progress survives a crash in the DLL
    for (int i = 1; i + 1 < argc; i += 2) {
        if (strncmp(argv[i], "--", 2)) return usage(argv[i]);
        g.args[argv[i] + 2] = argv[i + 1];
    }
    std::string mode = g.arg("mode"), out = g.arg("out");
    if (mode != "init" && mode != "new" && mode != "load") return usage("--mode must be init, new or load");
    if (out.empty() || !*g.arg("db") || !*g.arg("text")) return usage("--out, --db and --text are required");
    if (mode == "load" && !*g.arg("save")) return usage("--save is required with --mode load");
    if (mode == "new" && !*g.arg("map")) return usage("--map is required with --mode new");
    std::string game = g.arg("game", "Z:\\SteamLibrary\\steamapps\\common\\Sid Meier's Civilization V");
    std::string docs = std::string(getenv("USERPROFILE")) + "\\Documents\\My Games\\Sid Meier's Civilization 5";
    std::string dll = g.arg("dll", (docs + "\\MODS\\(1) Community Patch\\CvGameCore_Expansion2.dll").c_str());
    g.args["dll"] = dll;
    for (size_t i = 0; i < sizeof kInputs / sizeof *kInputs; ++i)      // an input that is not there is a usage error, not a failed stage
        if (*g.arg(kInputs[i]) && GetFileAttributesA(g.arg(kInputs[i])) == INVALID_FILE_ATTRIBUTES) { printf("missing input --%s %s\n", kInputs[i], g.arg(kInputs[i])); return 3; }
    CreateDirectoryA(out.c_str(), NULL);
    g_logDir = out;
    int turns = atoi(g.arg("turns", "0"));
    std::string command = g.arg("command", turns > 0 ? "move" : "none"), inject = g.arg("inject");
    writeResult();

    // ---- init
    stageBegin("init");
    SetDllDirectoryA(game.c_str());                     // CvGameDatabase, CvLocalization, lua51 live next to the exe
    HMODULE h = LoadLibraryA(dll.c_str());
    if (!h) { fail("cannot load " + dll + ": error " + num(GetLastError())); return 4; }
    silenceAsserts(h);
    GetContext get = (GetContext)GetProcAddress(h, "DllGetGameContext");
    ICvGameContext1* ctx = get ? get() : NULL;
    if (!ctx) { fail("no DllGetGameContext"); return 4; }
    printf("DLL %s\n", ctx->GetDLLVersion());

    Database::Connection db;                            // read-write: the DLL writes computed defines into it
    if (!db.Open(g.arg("db"), Database::OPEN_READWRITE)) { stageEnd(false, std::string("cannot open ") + g.arg("db")); return 2; }
    Database::Connection text;                          // the DLL looks text up through the localization library
    if (!text.Open(g.arg("text"), Database::OPEN_READWRITE)) { stageEnd(false, std::string("cannot open ") + g.arg("text")); return 2; }
    std::wstring icu = std::wstring(game.begin(), game.end()) + L"\\Locale\\icudt44l.dat";
    if (!Localization::Initialize(icu.c_str(), text, "Languages", "en_US", false)) { stageEnd(false, "Localization::Initialize failed"); return 2; }
    Engine engine;
    engine.db = &db;
    engine.cache = out + "\\";
    if (!ctx->SetDLLIFace(&engine)) { stageEnd(false, "SetDLLIFace failed"); return 2; }
    ctx->SetGameDatabase(&db);
    ICvGameContext2* ctx2 = ctx->QueryInterface<ICvGameContext2>();
    if (ctx2) ctx2->SetEngineUserInterface(&engine.ui);
    ctx->Init();
    ICvDLLDatabaseUtility1* util = ctx->GetDatabaseLoadUtility();
    bool ok = util && util->CacheGameDatabaseData();
    if (ok) ok = util->PerformDatabasePostProcessing();
    if (ok) printf("infos: %d civilizations, %d leaders, %d units, %d buildings, %d techs, %d policies\n",
                   ctx->GetNumCivilizationInfos(), ctx->GetNumLeaderHeadInfos(), ctx->GetNumUnitInfos(),
                   ctx->GetNumBuildingInfos(), ctx->GetNumTechInfos(), ctx->GetNumPolicyInfos());
    if (inject == "unsupported") engineUnsupported("ui.InjectedFault");
    if (inject == "assert") quietMessageBox(NULL, "Message: injected assert\n\n===", "Assertion Failed", 0);
    if (inject == "hang") for (;;) Sleep(1000);
    if (inject == "crash") *(volatile int*)0 = 0;
    bool go = stageEnd(ok, ok ? "" : "CacheGameDatabaseData / PerformDatabasePostProcessing failed");

    // ---- create | load
    if (go && mode != "init") {
        std::string err;
        if (mode == "load") {
            stageBegin("load");
            go = stageEnd(loadSave(ctx, g.arg("save"), err), err);
        } else {
            stageBegin("create");
            go = stageEnd(false, "new game creation is not implemented yet");     // ponytail: next milestone
        }
    }
    // ---- validate, command, turn, snapshot: next milestone
    if (go && mode != "init") {
        stageBegin("validate");
        g.turn = ctx->GetGame()->GetGameTurn();
        g.alive = ctx->GetGame()->CountHumanPlayersAlive();
        go = stageEnd(ctx->GetMap()->GetGridWidth() > 0 && ctx->GetMap()->GetGridHeight() > 0, "map grid is empty");
    }

    // ---- teardown
    stageBegin("teardown");
    ctx->Uninit();
    Localization::Shutdown();
    text.Close();
    db.Close();
    FreeLibrary(h);
    stageEnd(true);
    if (g.status == "running") g.status = "pass";
    writeResult();
    printf("engine calls:\n");
    for (std::map<std::string, int>::iterator it = g.calls.begin(); it != g.calls.end(); ++it)
        printf("  %6d %s\n", it->second, it->first.c_str());
    printf("%s\n", g.status.c_str());
    return g.status == "pass" ? 0 : 2;
}
