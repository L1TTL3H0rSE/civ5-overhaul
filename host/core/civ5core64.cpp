// Reuse the executable's engine adapters without changing its compiled path.
#include "../host.cpp"
#define CIV5_CORE_EXPORTS
#include "civ5core64.h"
#include <psapi.h>
extern void r1_close_logs();

namespace {
struct Core {
    HMODULE module, zlib;
    ICvGameContext1* context;
    Database::Connection db, text;
    Engine engine;
    bool initialized, localized, loaded, attachmentReady;
    lua_State* attached;
    DWORD thread;
    civ5core_handle id;
    std::string directory;
    std::string previousJournal;
    bool hadJournal;
    Core() : module(NULL), zlib(NULL), context(NULL), initialized(false), localized(false), loaded(false), attachmentReady(false),
        attached(NULL), thread(GetCurrentThreadId()), id(0), hadJournal(false) {}
};
Core* core = NULL;
civ5core_handle generation = 0;
std::string coreError;
char attachedKey;

void requireCore(bool condition, const char* message) {
    if (!condition) throw std::runtime_error(message);
}
void checkHandle(civ5core_handle id) {
    requireCore(core && id && core->id == id, "invalid or closed core handle");
    requireCore(core->thread == GetCurrentThreadId(), "core must be used on its opening thread");
}
void commitGate() {
    PERFORMANCE_INFORMATION info = {}; info.cb = sizeof info;
    requireCore(GetPerformanceInfo(&info, sizeof info) != FALSE, "cannot read free system commit");
    requireCore((info.CommitLimit - info.CommitTotal) * (unsigned __int64)info.PageSize >= 6144ULL * 1024 * 1024,
                "free system commit below 6144 MB; wait 60 seconds and retry");
}
std::string absolutePath(const char* path) {
    requireCore(path && *path, "empty required path");
    char buffer[32768]; DWORD n = GetFullPathNameA(path, sizeof buffer, buffer, NULL);
    requireCore(n && n < sizeof buffer, "cannot resolve path");
    return buffer;
}
void existingFile(const std::string& path) {
    DWORD attributes = GetFileAttributesA(path.c_str());
    requireCore(attributes != INVALID_FILE_ATTRIBUTES && !(attributes & FILE_ATTRIBUTE_DIRECTORY), "input file does not exist");
}

void destroyCore() {
    Core* closing = core;
    if (!closing) return;
    closing->loaded = false;
    if (closing->initialized) closing->context->Uninit();
    // The internal state can own gamecore finalizers, so close it before unloading VP.
    if (closing->engine.script.L) {
        lua_close(closing->engine.script.L); closing->engine.script.L = NULL;
    }
    if (closing->localized) {
        typedef bool (*Shutdown)();
        Shutdown shutdown = (Shutdown)GetProcAddress(closing->module, "?Shutdown@Localization@@YA_NXZ");
        if (!shutdown || !shutdown()) coreError = "Localization shutdown failed";
    }
    closing->text.Close(); closing->db.Close();
    if (closing->module) FreeLibrary(closing->module);
    if (closing->zlib) FreeLibrary(closing->zlib);
    r1_close_logs();
    bool hadJournal = closing->hadJournal;
    std::string previousJournal = closing->previousJournal;
    DeleteCriticalSection(&closing->engine.lock);
    g_snapshotLua = NULL; g_snapshotDb = NULL; saveUI = NULL;
    delete closing; core = NULL;
    r1_journal_close();
    SetEnvironmentVariableA("CIV5_R1_JOURNAL", hadJournal ? previousJournal.c_str() : NULL);
    activatedMods = ModRegistry();
    g = Run(); g_logDir.clear();
}

void initializeCore() {
        Engine& engine = core->engine; ICvGameContext1* ctx = core->context;
        engine.db = &core->db; engine.ctx = ctx; engine.ui.ctx = ctx;
        engine.ui.script = &engine.script; engine.ui.db = &core->db; engine.cache = std::string(g.arg("out")) + "\\"; saveUI = &engine.ui;
        requireCore(ctx->SetDLLIFace(&engine), "SetDLLIFace failed");
        ctx->SetGameDatabase(&core->db);
        ICvGameContext2* ctx2 = ctx->QueryInterface<ICvGameContext2>();
        requireCore(ctx2 != NULL, "ICvGameContext2 missing"); ctx2->SetEngineUserInterface(&engine.ui);
        ctx->Init(); core->initialized = true;
        ICvDLLDatabaseUtility1* util = ctx->GetDatabaseLoadUtility();
        requireCore(util && util->CacheGameDatabaseData() && util->PerformDatabasePostProcessing(), "game database initialization failed");
        ctx->GetScriptSystemUtility()->RegisterScriptLibraries(engine.script.state());
        g_snapshotLua = engine.script.state(); g_snapshotDb = &core->db;
}
int releaseAttachment(lua_State* L) {
    civ5core_handle id = *(civ5core_handle*)lua_touserdata(L, 1);
    if (core && core->id == id) { core->attached = NULL; core->attachmentReady = false; }
    return 0;
}
int registerBindings(lua_State* L) {
    lua_newtable(L); lua_replace(L, LUA_GLOBALSINDEX);
    core->context->GetScriptSystemUtility()->RegisterScriptLibraries(L);
    return 0;
}
int attachBindings(lua_State* L) {
    civ5core_handle* token = (civ5core_handle*)lua_newuserdata(L, sizeof core->id); *token = core->id;
    lua_newtable(L); lua_pushcfunction(L, releaseAttachment); lua_setfield(L, -2, "__gc");
    lua_setmetatable(L, -2);
    lua_pushlightuserdata(L, &attachedKey); lua_pushvalue(L, -2); lua_rawset(L, LUA_REGISTRYINDEX); lua_pop(L, 1);
    core->attached = L;
    // Lua 5.1 error handlers belong to each state, including this isolated registration coroutine.
    lua_State* bindings = lua_newthread(L);
    if (lua_cpcall(bindings, registerBindings, NULL)) {
        lua_xmove(bindings, L, 1); return lua_error(L);
    }
    lua_pushnil(bindings);
    while (lua_next(bindings, LUA_GLOBALSINDEX)) {
        lua_pushvalue(bindings, -2); lua_insert(bindings, -2);
        lua_xmove(bindings, L, 2); lua_rawset(L, LUA_GLOBALSINDEX);
    }
    return 0;
}
}

extern "C" civ5core_handle civ5core_open(const char* game, const char* database, const char* text,
                                         const civ5core_options* options) {
    coreError.clear();
    if (core) { coreError = "one live core per process is supported"; return 0; }
    try {
        requireCore(options && options->size == sizeof *options, "invalid options size");
        commitGate();
        std::string directory = absolutePath(game), dbPath = absolutePath(database), textPath = absolutePath(text);
        std::string out = absolutePath(options->output_directory), dll = directory + "\\CvGameCore_Expansion2.dll";
        existingFile(dll); existingFile(dbPath); existingFile(textPath);
        requireCore(GetModuleHandleA("CvGameCore_Expansion2.dll") == NULL, "gamecore DLL already loaded outside this API");
        DWORD attr = GetFileAttributesA(out.c_str());
        requireCore(attr != INVALID_FILE_ATTRIBUTES && (attr & FILE_ATTRIBUTE_DIRECTORY), "output directory must exist");
        core = new Core; core->id = ++generation; core->directory = directory;
        char journal[32768]; DWORD journalSize = GetEnvironmentVariableA("CIV5_R1_JOURNAL", journal, sizeof journal);
        requireCore(journalSize < sizeof journal, "journal environment path too long");
        core->hadJournal = journalSize != 0; if (journalSize) core->previousJournal = journal;
        requireCore(SetEnvironmentVariableA("CIV5_R1_JOURNAL", (out + "\\calls.jsonl").c_str()) != FALSE, "cannot set journal destination");
        g = Run(); g.args["out"] = out; g.args["db"] = dbPath; g.args["text"] = textPath;
        g.args["dll"] = dll; g.args["mode"] = "load"; g_logDir = out;
        if (options->mods_registry && *options->mods_registry) {
            g.args["mods"] = absolutePath(options->mods_registry); activatedMods.load(g.arg("mods"));
        }
        core->module = LoadLibraryExA(dll.c_str(), NULL, LOAD_WITH_ALTERED_SEARCH_PATH);
        requireCore(core->module != NULL, "cannot load private x64 gamecore DLL");
        core->zlib = LoadLibraryExA((directory + "\\zlib1.dll").c_str(), NULL, LOAD_WITH_ALTERED_SEARCH_PATH);
        requireCore(core->zlib != NULL, "cannot load private x64 zlib1.dll");
        requireCore(redirectImport(core->module, "USER32.dll", "MessageBoxA", (void*)quietMessageBox) != 0,
                    "gamecore assertion import missing");
        redirectImport(core->module, "ole32.dll", "CoCreateGuid", (void*)sequentialGuid);
        GetContext get = (GetContext)GetProcAddress(core->module, "DllGetGameContext");
        core->context = get ? get() : NULL;
        requireCore(core->context != NULL, "DllGetGameContext failed");
        requireCore(core->db.Open(dbPath.c_str(), Database::OPEN_READWRITE), "cannot open gameplay database copy");
        requireCore(core->text.Open(textPath.c_str(), Database::OPEN_READWRITE), "cannot open text database copy");
        typedef bool (*Initialize)(const wchar_t*, Database::Connection&, const char*, const char*, bool);
        Initialize initialize = (Initialize)GetProcAddress(core->module, "?Initialize@Localization@@YA_NPEB_WAEAVConnection@Database@@PEBD2_N@Z");
        requireCore(initialize && initialize(NULL, core->text, "Languages", "en_US", false), "Localization initialization failed");
        core->localized = true;
        Database::Results attach;
        requireCore(core->db.Execute(attach, "ATTACH DATABASE ? AS localization") && attach.Bind(1, textPath.c_str()) && attach.Execute(),
                    "cannot attach localization database");
        attach.Release();
        requireCore(g.status != "fail", g.errMsg.c_str());
        return core->id;
    } catch (const std::exception& error) { coreError = error.what(); destroyCore(); return 0; }
}

extern "C" int civ5core_load_save(civ5core_handle id, const char* path) {
    coreError.clear();
    try {
        checkHandle(id); requireCore(!core->initialized, "load_save requires a new core; close after a failed load"); commitGate();
        std::string save = absolutePath(path); existingFile(save); g.args["save"] = save;
        char self[MAX_PATH]; HMODULE module = NULL;
        requireCore(GetModuleHandleExA(GET_MODULE_HANDLE_EX_FLAG_FROM_ADDRESS | GET_MODULE_HANDLE_EX_FLAG_UNCHANGED_REFCOUNT,
                    (LPCSTR)civ5core_load_save, &module) != FALSE, "cannot identify core library");
        DWORD n = GetModuleFileNameA(module, self, MAX_PATH);
        requireCore(n && n < MAX_PATH, "cannot identify core library path");
        if (!prepareRuntimeSave(self, g.arg("dll"), g.arg("db"), g.arg("text"), path, g.arg("mods"), coreError)) throw std::runtime_error(coreError);
        initializeCore();
        if (!loadSave(core->context, save.c_str(), coreError)) throw std::runtime_error(coreError);
        CvInterfacePtr<ICvGame1>(core->context->GetGame())->DoGameStarted();
        CvInterfacePtr<ICvMap1> map(core->context->GetMap()); map->RecalculateLandmasses();
        CvInterfacePtr<ICvGame1>(core->context->GetGame())->UpdateTestEndTurn();
        if (!validate(core->context, coreError)) throw std::runtime_error(coreError);
        r1_call("core.loaded.lock_depth", num(core->engine.depth).c_str());
        requireCore(g.status != "fail", g.errMsg.c_str());
        core->loaded = true;
        return 1;
    } catch (const std::exception& error) { coreError = error.what(); return 0; }
}

extern "C" int civ5core_lua_attach(civ5core_handle id, lua_State* L) {
    coreError.clear();
    try {
        checkHandle(id); requireCore(core->loaded, "attach requires a loaded save"); requireCore(L != NULL, "null Lua state");
        lua_pushlightuserdata(L, &attachedKey); lua_rawget(L, LUA_REGISTRYINDEX);
        civ5core_handle* marker = (civ5core_handle*)lua_touserdata(L, -1);
        bool current = marker && *marker == id;
        lua_pop(L, 1);
        if (core->attached == L && current) {
            requireCore(core->attachmentReady && g.status != "fail", "previous Lua attachment failed; close this Lua state");
            return 1;
        }
        requireCore(!core->attached, "a different Lua state is already attached");
        requireCore(!marker, "Lua state already belongs to a core generation; create a fresh state");
        if (lua_cpcall(L, attachBindings, NULL)) {
            coreError = lua_tostring(L, -1); lua_pop(L, 1);
            throw std::runtime_error(coreError);
        }
        requireCore(g.status != "fail", g.errMsg.c_str());
        core->attachmentReady = true;
        return 1;
    } catch (const std::exception& error) { coreError = error.what(); return 0; }
}
extern "C" const char* civ5core_last_error(void) { return coreError.c_str(); }
extern "C" int civ5core_close(civ5core_handle id) {
    coreError.clear();
    try { checkHandle(id); requireCore(!core->attached, "close the caller Lua state with lua_close before closing the core"); destroyCore(); return coreError.empty() ? 1 : 0; }
    catch (const std::exception& error) { coreError = error.what(); return 0; }
}
