/*  Headless host for the Vox Populi DLL: loads CvGameCore_Expansion2.dll the way the game does and plays the engine
    for it. Stage 2.2 of civ5-plan.md. First milestone: the DLL initialises and caches the game database.

        civ5host.exe [game dir] [dll] [database] [log dir] [localization database] [save]

    Every engine method the DLL calls lands in a counting stub (stubs.h, generated); the counts are printed at the
    end, so each run shows what the DLL needed and what is still a stub. */
#include "CvGameCoreDLLPCH.h"           // the DLL's own precompiled header: every type the interfaces mention
#include "CvDllInterfaces2.h"
#include "ICvDLLDatabaseUtility.h"
#include "stubs.h"
#include <lua.hpp>
#include <cstdio>
#include <map>

static std::map<std::string, int> g_calls;
void trace(const char* name) { ++g_calls[name]; }
std::string g_logDir;                                   // where fireworks.cpp puts the DLL's log files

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
};

typedef ICvGameContext1* (*GetContext)();
bool loadSave(ICvGameContext1* ctx, const char* path);         // save.cpp

// The DLL's assert handler shows a MessageBox; unattended runs must not stop there (and the dialog lands on the
// game's screen when Astra is testing). Its import of MessageBoxA is pointed at this: log and "OK".
static int WINAPI quietMessageBox(HWND, LPCSTR text, LPCSTR caption, UINT) {
    printf("assert: %s\n", text && strstr(text, "Message:") ? strstr(text, "Message:") : text);
    FILE* f = fopen((g_logDir + "\\asserts.log").c_str(), "a");
    if (f) { fprintf(f, "[%s] %s\n", caption, text); fclose(f); }
    return 1;                                           // IDOK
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

int main(int argc, char** argv) {
    setvbuf(stdout, NULL, _IONBF, 0);                   // progress survives a crash in the DLL
    std::string game = argc > 1 ? argv[1] : "Z:\\SteamLibrary\\steamapps\\common\\Sid Meier's Civilization V";
    std::string docs = std::string(getenv("USERPROFILE")) + "\\Documents\\My Games\\Sid Meier's Civilization 5";
    std::string dll = argc > 2 ? argv[2] : docs + "\\MODS\\(1) Community Patch\\CvGameCore_Expansion2.dll";
    std::string dbfile = argc > 3 ? argv[3] : docs + "\\cache\\Civ5DebugDatabase.db";
    std::string textfile = argc > 5 ? argv[5] : docs + "\\cache\\Localization-Merged.db";

    g_logDir = argc > 4 ? argv[4] : "logs";
    CreateDirectoryA(g_logDir.c_str(), NULL);
    SetDllDirectoryA(game.c_str());                     // CvGameDatabase, CvLocalization, lua51 live next to the exe
    HMODULE h = LoadLibraryA(dll.c_str());
    if (!h) { printf("cannot load %s: error %lu\n", dll.c_str(), GetLastError()); return 1; }
    silenceAsserts(h);
    GetContext get = (GetContext)GetProcAddress(h, "DllGetGameContext");
    ICvGameContext1* ctx = get ? get() : NULL;
    if (!ctx) { printf("no DllGetGameContext\n"); return 1; }
    printf("DLL %s\n", ctx->GetDLLVersion());

    Database::Connection db;
    // read-write: the DLL writes computed defines into it, so the host is always given a copy
    if (!db.Open(dbfile.c_str(), Database::OPEN_READWRITE)) { printf("cannot open %s\n", dbfile.c_str()); return 1; }
    Database::Connection text;                          // the DLL looks text up through the localization library
    if (!text.Open(textfile.c_str(), Database::OPEN_READWRITE)) { printf("cannot open %s\n", textfile.c_str()); return 1; }
    std::wstring icu = std::wstring(game.begin(), game.end()) + L"\\Locale\\icudt44l.dat";
    if (!Localization::Initialize(icu.c_str(), text, "Languages", "en_US", false)) { printf("Localization::Initialize failed\n"); return 1; }
    Engine engine;
    engine.db = &db;
    engine.cache = g_logDir + "\\";
    if (!ctx->SetDLLIFace(&engine)) { printf("SetDLLIFace failed\n"); return 1; }
    ctx->SetGameDatabase(&db);
    ICvGameContext2* ctx2 = ctx->QueryInterface<ICvGameContext2>();
    if (ctx2) ctx2->SetEngineUserInterface(&engine.ui);
    ctx->Init();
    printf("Init done\n");
    ICvDLLDatabaseUtility1* util = ctx->GetDatabaseLoadUtility();
    bool cached = util && util->CacheGameDatabaseData();
    printf("CacheGameDatabaseData: %s\n", cached ? "ok" : "FAILED");
    if (cached) {
        printf("PerformDatabasePostProcessing: %s\n", util->PerformDatabasePostProcessing() ? "ok" : "FAILED");
        printf("infos: %d civilizations, %d leaders, %d units, %d buildings, %d techs, %d policies\n",
               ctx->GetNumCivilizationInfos(), ctx->GetNumLeaderHeadInfos(), ctx->GetNumUnitInfos(),
               ctx->GetNumBuildingInfos(), ctx->GetNumTechInfos(), ctx->GetNumPolicyInfos());
        if (argc > 6 && loadSave(ctx, argv[6]))
            printf("turn %d, %d humans alive\n", ctx->GetGame()->GetGameTurn(), ctx->GetGame()->CountHumanPlayersAlive());
    }
    ctx->Uninit();
    Localization::Shutdown();
    text.Close();
    db.Close();
    FreeLibrary(h);

    printf("engine calls:\n");
    for (std::map<std::string, int>::iterator it = g_calls.begin(); it != g_calls.end(); ++it)
        printf("  %6d %s\n", it->second, it->first.c_str());
    return cached ? 0 : 2;
}
