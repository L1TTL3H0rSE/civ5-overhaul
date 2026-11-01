// Reuse the executable's engine adapters without changing its compiled path.
#define CIV5_CORE_LIBRARY
#include "../host.cpp"
#define CIV5_CORE_EXPORTS
#include "civ5core64.h"
#include "commands.h"
#include "lua_bridge_engine.h"
#include <psapi.h>
#include <malloc.h>
extern void r1_close_logs();

namespace {
struct Core {
    HMODULE module, zlib;
    ICvGameContext1* context;
    Database::Connection db, text, modProperties;
    bool modPropertiesReady;
    Cl4Engine engine;
    cl3events::Queue events;
    bool initialized, localized, loaded, attachmentReady, busy, failed, humanPhase, pendingDiplomacy;
    lua_State* attached;
    DWORD thread;
    civ5core_handle id;
    std::string directory;
    std::string previousJournal;
    bool hadJournal;
    int sequence, player, activeBeforeLoad;
    std::vector<Action> history;
    std::string boundary;
    void* turnFiber;
    void* callerFiber;
    bool convertedThread, cancelTurn, turnFinished;
    bool choiceOnly, reloadPrepared, uiIdleAuditDeferred;
    int choiceAuditSerial;
    uint32_t interactiveTimeout;
    std::string interactiveReply;
    Core() : module(NULL), zlib(NULL), context(NULL), modPropertiesReady(false), initialized(false), localized(false), loaded(false), attachmentReady(false),
        busy(false), failed(false), humanPhase(false), pendingDiplomacy(false), attached(NULL), thread(GetCurrentThreadId()), id(0), hadJournal(false), sequence(0), player(-1), activeBeforeLoad(-2),
        turnFiber(NULL), callerFiber(NULL), convertedThread(false), cancelTurn(false), turnFinished(false), choiceOnly(false), reloadPrepared(false), uiIdleAuditDeferred(false), choiceAuditSerial(0), interactiveTimeout(0) {}
};
Core* core = NULL;
civ5core_handle generation = 0;
std::string coreError;
std::string coreJson;
char attachedKey;

void requireCore(bool condition, const char* message) {
    if (!condition) throw std::runtime_error(message);
}
void checkHandle(civ5core_handle id, bool allowPending = false, bool allowHook = false, bool allowPrepared = false) {
    requireCore(core && id && core->id == id, "invalid or closed core handle");
    requireCore(core->thread == GetCurrentThreadId(), "core must be used on its opening thread");
    requireCore(!core->engine.opinionRead || allowHook,"CL11 embedding reentry refused during opinion callbacks");
    requireCore(allowPrepared || !core->reloadPrepared,"old generation is prepared for reload; close Lua then core");
    requireCore(!core->busy || (allowPending && core->pendingDiplomacy) || (allowHook && (core->engine.hooks.executing || core->engine.progressExecuting)), "core calls cannot reenter an engine operation");
}
void checkLoaded(civ5core_handle id, bool allowPending = false, bool allowHook = false) {
    checkHandle(id, allowPending, allowHook);
    requireCore(core->loaded && !core->failed && g.status != "fail", "operation requires a healthy loaded core; close after an error");
    cl12RunningMemoryGate();
}
void ensureBoundary() {
    if (!core->boundary.empty()) return;
    requireCore(snapshot(core->context, "initial"), "initial command observation/audit failed");
    requireCore(g.errMsg.empty(), g.errMsg.c_str());
    core->boundary = "initial";
}
struct CoreOperation {
    bool busy, pending;
    CoreOperation() : busy(core->busy), pending(core->pendingDiplomacy) { core->busy = true; core->pendingDiplomacy = false; }
    ~CoreOperation() { core->busy = busy; core->pendingDiplomacy = pending; }
};
std::string readArtifact(const std::string& name) {
    std::ifstream file((std::string(g.arg("out")) + "\\" + name).c_str(), std::ios::binary);
    requireCore(file.good(), "cannot read core audit artifact");
    std::ostringstream bytes; bytes << file.rdbuf();
    requireCore(!file.bad(), "core audit artifact read failed");
    return bytes.str();
}
// Publish only a complete, readable checkpoint; command before-values stay local across reentry.
void freshBoundary(const std::string& name, std::string& before, std::string& observation) {
    requireCore(snapshot(core->context, name.c_str()), "fresh command observation/audit failed");
    requireCore(g.errMsg.empty(), g.errMsg.c_str());
    before = readArtifact("snap_" + name + ".json");
    observation = readArtifact("obs_" + name + "_p" + num(core->player) + ".json");
    core->boundary = name;
}
void freshChoiceBoundary() {
    requireCore(core->choiceAuditSerial < INT_MAX, "choice audit serial exhausted");
    std::string before, observation;
    freshBoundary("choice_" + num(++core->choiceAuditSerial), before, observation);
}
// Generated snapshots have fixed formatting; match Rust's unchanged_snapshot field set.
std::string gameValues(const std::string& snapshot) {
    size_t hashes = snapshot.find(",\n \"state_hash\""), values = snapshot.find(",\n \"players\"");
    requireCore(hashes != std::string::npos && values != std::string::npos && hashes < values, "unrecognized snapshot audit format");
    return snapshot.substr(0, hashes) + snapshot.substr(values);
}
std::string commandReply(const char* status, const std::string& name, const std::string& error) {
    CvInterfacePtr<ICvGame1> game(core->context->GetGame());
    return "{\"version\":1,\"id\":" + num(core->sequence) + ",\"status\":" + jstr(status)
        + ",\"pid\":" + num(GetCurrentProcessId())
        + ",\"turn\":" + num(game->GetGameTurn()) + ",\"active_player\":" + num(game->GetActivePlayer())
        + ",\"phase\":" + jstr(g.diplomacyFrom >= 0 ? "diplomacy" : core->humanPhase ? "human_active" : "initial")
        + ",\"snapshot\":" + jstr("snap_" + name + ".json") + ",\"error\":" + (error.empty() ? "null" : jstr(error))
        + (g.tradeResult.empty()?"":",\"native_result\":"+g.tradeResult) + "}";
}
void requestAudit(const std::string& request, const std::string& reply) {
    FILE* file = fopen((std::string(g.arg("out")) + "\\core_requests.jsonl").c_str(), "ab");
    requireCore(file != NULL, "cannot open core request audit");
    std::string row = "{\"request\":" + jstr(request) + ",\"reply\":" + reply + "}\n";
    bool wrote = fwrite(row.data(), 1, row.size(), file) == row.size();
    int closed = fclose(file);
    requireCore(wrote && !closed, "cannot write core request audit");
}

const char* submitRequest(const char* request, bool diplomacy = false) {
    ensureBoundary();
    requireCore(request != NULL, "null command request");
    std::string line(request);
    requireCore(line.size() <= 1024 && line.find_first_of("\n\r") == std::string::npos, "request must be one line of at most 1024 bytes");
    for (size_t i = 0; i < line.size(); ++i)
        requireCore((line[i] >= 32 && line[i] <= 126) || line[i] == '\t', "request must be ASCII text");
    std::istringstream input(line); std::string version, idToken, actionLine, error; int id = 0;
    requireCore((input >> version >> idToken) && requestId(idToken, id) && core->sequence < INT_MAX && id == core->sequence + 1,
                "invalid request id: expected next positive integer");
    std::getline(input, actionLine);
    core->sequence = id;
    std::string before, beforeObservation;
    if (core->uiIdleAuditDeferred) freshBoundary("pre_command_" + num(id), before, beforeObservation);
    g.tradeResult.clear();
    Action action;
    DiplomacyChoice answer;
    CvInterfacePtr<ICvGame1> game(core->context->GetGame());
    bool valid = version == "1";
    if (diplomacy) valid = parseDiplomacyChoice(version, actionLine, game->GetGameTurn(), answer, error)
        && checkTradeChoice(core->engine, answer, error);
    else if (!valid) error = "unsupported protocol version";
    else valid = parseAction(num(id) + actionLine, id, core->humanPhase, core->history, action, error)
        && checkAction(core->context, core->engine, action, error, true);
    if (valid && !diplomacy && core->turnFiber && GetCurrentFiber() != core->turnFiber && action.type == "end_turn") {
        valid = false; error = "resume the suspended interactive turn before starting another turn";
    }
    requireCore(g.errMsg.empty(), g.errMsg.c_str());
    if (!core->uiIdleAuditDeferred) {
        before = readArtifact("snap_" + core->boundary + ".json");
        beforeObservation = readArtifact("obs_" + core->boundary + "_p" + num(core->player) + ".json");
    }
    if (valid) {
        if (diplomacy) {
            valid = applyDiplomacyChoice(core->context, core->engine, answer, game->GetGameTurn(), error);
            if (!valid) core->failed = true;
        } else {
            stageBegin(action.type == "end_turn" ? "turn" : "command");
            valid = executeAction(core->context, core->engine, action, error);
            // An executed turn may have advanced engine state even when its visible projection did not.
            if (!valid && action.type == "end_turn") core->failed = true;
            requireCore(g.errMsg.empty(), g.errMsg.c_str());
            requireCore(stageEnd(true), "command stage failed");
            if (valid) { core->history.push_back(action); core->humanPhase = core->humanPhase || action.phase == "human_active"; }
        }
        requireCore(g.errMsg.empty(), g.errMsg.c_str());
    }
    // A diplomacy reply consumes another request ID while the outer turn stack stays alive.
    std::string name = "step_" + num(core->sequence);
    requireCore(snapshot(core->context, name.c_str()), "command snapshot/audit failed");
    requireCore(g.errMsg.empty(), g.errMsg.c_str());
    if (!valid && !core->failed && (gameValues(before) != gameValues(readArtifact("snap_" + name + ".json"))
        || beforeObservation != readArtifact("obs_" + name + "_p" + num(core->player) + ".json"))) {
        core->failed = true;
        error = "rejection changed state or player observation: " + error;
    }
    core->boundary = name;
    coreJson = commandReply(core->failed ? "error" : valid ? "ok" : "rejected", name, error);
    requestAudit(line, coreJson);
    return coreJson.c_str();
}
void holdInteractiveTimer(bool hold) {
    typedef void (*Hold)(int);
    Hold fn=(Hold)GetProcAddress(GetModuleHandleA("CvGameCore_Expansion2.dll"),"Civ5CL5HoldTimer");
    requireCore(fn!=NULL,"CL5 timer continuation export missing"); fn(hold?1:0);
}
std::string pendingDescription(const char* kind, int blocking = -1) {
    std::string pending = commandReply("pending_decision", core->boundary, ""), observation, error;
    requireCore(playerObservation(core->context, core->engine.script.state(), &core->db, core->player, observation, error), error.c_str());
    pending.erase(pending.size() - 1);
    return pending + ",\"decision_kind\":" + jstr(kind) + ",\"blocking_type\":" + num(blocking)
        + ",\"observation\":" + observation + ",\"legal\":"
        + coreLegalCommands(core->context, core->engine, core->sequence + 1)
        + ",\"native_message\":"+(g.diplomacyFrom>=0?jstr(g.diplomacyRawMessage):"null")
        + ",\"message_provenance\":"+(g.diplomacyFrom>=0 && !g.diplomacyTextProvenance.empty()?g.diplomacyTextProvenance:"null")+"}";
}
bool corePendingDiplomacy(ICvGameContext1* ctx, Engine& engine, std::string& error) {
    if (core->turnFiber) {
        while (g.diplomacyFrom >= 0) {
            const std::string name = "step_" + num(core->sequence);
            requireCore(snapshot(ctx, name.c_str()), "interactive diplomacy snapshot/audit failed");
            requireCore(g.errMsg.empty(), g.errMsg.c_str());
            core->boundary = name;
            core->interactiveReply = pendingDescription("diplomacy");
            core->pendingDiplomacy = true;
            DWORD suspended = GetTickCount();
            holdInteractiveTimer(true);
            SwitchToFiber(core->callerFiber);
            holdInteractiveTimer(false);
            coreTurnControl->suspendedMilliseconds += GetTickCount() - suspended;
            core->pendingDiplomacy = false;
            if (core->cancelTurn || core->failed) { error = "interactive turn cancelled; close the core"; return false; }
        }
        return true;
    }
    if (!coreTurnControl || !coreTurnControl->progress) {
        error = "unsupported: pending diplomacy requires a progress callback and an explicit player response";
        return false;
    }
    const std::string name = "step_" + num(core->sequence);
    requireCore(snapshot(ctx, name.c_str()), "diplomacy snapshot/audit failed");
    requireCore(g.errMsg.empty(), g.errMsg.c_str());
    core->boundary = name;
    requireCore(core->sequence < INT_MAX, "command sequence exhausted");
    std::string pending = commandReply("pending", name, "");
    pending.erase(pending.size() - 1);
    pending += ",\"legal\":" + coreLegalCommands(ctx, engine, core->sequence + 1) + "}";
    core->pendingDiplomacy = true;
    const int speaker = g.diplomacyFrom;
    try { coreTurnControl->progress(coreTurnControl->user, pending.c_str()); }
    catch (...) { core->pendingDiplomacy = false; throw; }
    core->pendingDiplomacy = false;
    if (core->failed) { error = "pending diplomacy response failed; close the core"; return false; }
    if (g.diplomacyFrom >= 0) {
        if (g.diplomacyIntroduction && g.diplomacyFrom != speaker) return corePendingDiplomacy(ctx, engine, error);
        error = "unsupported: pending diplomacy callback returned without an accepted player response";
        return false;
    }
    return true;
}

void cl8AiProgress(void*,const char*);
void WINAPI interactiveTurnFiber(void*) {
    try {
        CoreOperation operation;
        CoreTurnControl control(core->interactiveTimeout, core->engine.progressRef==LUA_NOREF?NULL:cl8AiProgress, NULL);
        control.diplomacy = corePendingDiplomacy;
        coreTurnControl = &control;
        CvInterfacePtr<ICvGame1> game(core->context->GetGame());
        std::string request = "1 " + num(core->sequence + 1) + " " + num(game->GetGameTurn())
            + " human_active " + num(core->player) + " -1 end_turn -1 -1 -";
        if(core->choiceOnly) {
            // Opening a choice is not an accepted player command. Preserve the
            // historical protocol phase, including the first rejected answer.
            if (core->uiIdleAuditDeferred) freshChoiceBoundary(); else ensureBoundary();
            core->interactiveReply=commandReply("ok",core->boundary,"");
        } else core->interactiveReply = submitRequest(request.c_str());
        if (!core->failed && core->interactiveReply.find("\"status\":\"ok\"") != std::string::npos) {
            for (;;) {
                int blocking = -1;
                requireCore(readOnlyScalar(core->engine.script.state(), "Players[" + num(core->player)
                    + "]:GetEndTurnBlockingType()", blocking), "cannot read mandatory human choice");
                if (blocking < 0 || blocking == ENDTURN_BLOCKING_UNITS || blocking == ENDTURN_BLOCKING_STACKED_UNITS
                    || blocking == ENDTURN_BLOCKING_UNIT_NEEDS_ORDERS || blocking == ENDTURN_BLOCKING_CITY_RANGE_ATTACK) break;
                if (core->uiIdleAuditDeferred) freshChoiceBoundary();
                core->interactiveReply = pendingDescription("mandatory_choice", blocking);
                core->pendingDiplomacy = true;
                holdInteractiveTimer(true);
                SwitchToFiber(core->callerFiber);
                holdInteractiveTimer(false);
                core->pendingDiplomacy = false;
                if (core->cancelTurn || core->failed) break;
            }
            core->interactiveReply = commandReply(core->failed ? "error" : "ok", core->boundary, "");
        }
    } catch (const std::exception& error) { core->failed = true; coreError = error.what(); core->interactiveReply.clear(); }
    coreTurnControl = NULL;
    core->turnFinished = true;
    SwitchToFiber(core->callerFiber);
}
void releaseTurnFiber() {
    if (!core->turnFiber) return;
    DeleteFiber(core->turnFiber); core->turnFiber = NULL;
    if (core->convertedThread) { ConvertFiberToThread(); core->convertedThread = false; }
    core->callerFiber = NULL;
}
// Decision 113 phase rule: opening/loading a native engine needs 4096 MB free commit; the 1024 MB
// floor inside an already running process is the separate cooperative running gate. Every check is
// appended to CIV5_ENGINE_MEMORY_LOG when set (kept out of compared output directories); a refusal
// is also written to stderr and returned as the core error.
const unsigned kStartCommitMb = 4096;
void commitGate(const char* phase) {
    PERFORMANCE_INFORMATION info = {}; info.cb = sizeof info;
    requireCore(GetPerformanceInfo(&info, sizeof info) != FALSE, "cannot read free system commit");
    double mb = double(info.PageSize) / (1024.0 * 1024.0), freeMb = double(info.CommitLimit - info.CommitTotal) * mb;
    bool admitted = freeMb >= kStartCommitMb;
    char line[512];
    _snprintf(line, sizeof line, "{\"phase\":\"%s\",\"pid\":%lu,\"time\":%.0f,\"free_commit_mb\":%.3f,\"commit_limit_mb\":%.3f,\"minimum_mb\":%u,\"admitted\":%s}\n",
              phase, GetCurrentProcessId(), double(time(NULL)), freeMb, double(info.CommitLimit) * mb, kStartCommitMb, admitted ? "true" : "false");
    line[sizeof line - 1] = 0;
    char path[32768]; DWORD n = GetEnvironmentVariableA("CIV5_ENGINE_MEMORY_LOG", path, sizeof path);
    if (n && n < sizeof path) if (FILE* log = fopen(path, "ab")) { fputs(line, log); fclose(log); }
    if (!admitted) fputs(line, stderr);
    requireCore(admitted, "free system commit below 4096 MB for native open/load; wait 60 seconds and retry");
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
    cl3events::install(NULL);
    std::deque<std::string>().swap(closing->events.records); // Discard queued notifications before freeing the game heap.
    delete closing->engine.ui.callbacks; closing->engine.ui.callbacks = NULL;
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
    closing->modProperties.Close(); closing->text.Close(); closing->db.Close();
    if (closing->module) FreeLibrary(closing->module);
    if (closing->zlib) FreeLibrary(closing->zlib);
    r1_close_logs();
    bool hadJournal = closing->hadJournal;
    std::string previousJournal = closing->previousJournal;
    DeleteCriticalSection(&closing->engine.lock);
    g_snapshotLua = NULL; g_snapshotDb = NULL; saveUI = NULL;
    pendingWonderRefunds.clear();
    delete closing; core = NULL;
    r1_journal_close();
    SetEnvironmentVariableA("CIV5_R1_JOURNAL", hadJournal ? previousJournal.c_str() : NULL);
    activatedMods = ModRegistry();
    g = Run(); g_logDir.clear();
    _heapmin(); // Release CRT free blocks after unloading VP; repeated caller loads otherwise retain fragmented segments.
}

void initializeCore() {
        // Match the host's explicit empty callback history, including a zero-turn load.
        FILE* cityDamageLog=fopen((std::string(g.arg("out"))+"\\city_damage.jsonl").c_str(),"wb");
        requireCore(cityDamageLog!=NULL,"cannot create city damage journal");
        requireCore(fclose(cityDamageLog)==0,"cannot close city damage journal");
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
    if (core && core->id == id) {
        core->engine.hooks.disconnect(true);
        core->engine.progressRef=LUA_NOREF;
        core->attached = NULL; core->attachmentReady = false;
    }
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
        commitGate("open");
        std::string directory = absolutePath(game), dbPath = absolutePath(database), textPath = absolutePath(text);
        std::string out = absolutePath(options->output_directory), dll = directory + "\\CvGameCore_Expansion2.dll";
        existingFile(dll); existingFile(dbPath); existingFile(textPath);
        requireCore(GetModuleHandleA("CvGameCore_Expansion2.dll") == NULL, "gamecore DLL already loaded outside this API");
        DWORD attr = GetFileAttributesA(out.c_str());
        requireCore(attr != INVALID_FILE_ATTRIBUTES && (attr & FILE_ATTRIBUTE_DIRECTORY), "output directory must exist");
        core = new Core; core->id = ++generation; core->directory = directory;
        cl3events::install(&core->events);
        char journal[32768]; DWORD journalSize = GetEnvironmentVariableA("CIV5_R1_JOURNAL", journal, sizeof journal);
        requireCore(journalSize < sizeof journal, "journal environment path too long");
        core->hadJournal = journalSize != 0; if (journalSize) core->previousJournal = journal;
        requireCore(SetEnvironmentVariableA("CIV5_R1_JOURNAL", (out + "\\calls.jsonl").c_str()) != FALSE, "cannot set journal destination");
        r1_journal_configure();
        g = Run(); g.args["out"] = out; g.args["db"] = dbPath; g.args["text"] = textPath;
        g.args["dll"] = dll; g.args["mode"] = "load"; g.args["session"] = "core"; g_logDir = out;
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

extern "C" int civ5core_set_ui_idle_audit_deferred(civ5core_handle id, int enabled) {
    coreError.clear();
    try {
        checkHandle(id);
        requireCore(!core->initialized && !core->loaded, "UI idle audit policy must be supplied before load");
        requireCore(enabled == 0 || enabled == 1, "UI idle audit policy must be 0 or 1");
        core->uiIdleAuditDeferred = enabled != 0;
        return 1;
    } catch (const std::exception& error) { coreError = error.what(); return 0; }
}

extern "C" int civ5core_set_tutorial_settings(civ5core_handle id, const char* path) {
    coreError.clear();
    try {
        checkHandle(id);
        requireCore(!core->initialized && !core->loaded,"tutorial settings must be supplied before load");
        core->engine.configureTutorial(path);
        return 1;
    } catch(const std::exception& error) { coreError=error.what(); return 0; }
}

extern "C" int civ5core_load_save(civ5core_handle id, const char* path) {
    coreError.clear();
    try {
        checkHandle(id); requireCore(!core->initialized, "load_save requires a new core; close after a failed load"); commitGate("load_save");
        std::string save = absolutePath(path); existingFile(save); g.args["save"] = save;
        char self[MAX_PATH]; HMODULE module = NULL;
        requireCore(GetModuleHandleExA(GET_MODULE_HANDLE_EX_FLAG_FROM_ADDRESS | GET_MODULE_HANDLE_EX_FLAG_UNCHANGED_REFCOUNT,
                    (LPCSTR)civ5core_load_save, &module) != FALSE, "cannot identify core library");
        DWORD n = GetModuleFileNameA(module, self, MAX_PATH);
        requireCore(n && n < MAX_PATH, "cannot identify core library path");
        if (!prepareRuntimeSave(self, g.arg("dll"), g.arg("db"), g.arg("text"), path, g.arg("mods"), coreError)) throw std::runtime_error(coreError);
        configureRuntimeSaveVersion(2);
        initializeCore();
        // CL16: the pregame active player before the save is read (GameplaySetActivePlayer's previous player).
        core->activeBeforeLoad = CvInterfacePtr<ICvPreGame1>(core->context->GetPreGame())->activePlayer();
        if (!loadSave(core->context, save.c_str(), coreError)) throw std::runtime_error(coreError);
        CvInterfacePtr<ICvGame1>(core->context->GetGame())->DoGameStarted();
        CvInterfacePtr<ICvMap1> map(core->context->GetMap()); map->RecalculateLandmasses();
        if(!r12LoadedCopySetup(core->engine,coreError)) throw std::runtime_error(coreError);
        CvInterfacePtr<ICvGame1>(core->context->GetGame())->UpdateTestEndTurn();
        if (!validate(core->context, coreError)) throw std::runtime_error(coreError);
        r1_call("core.loaded.lock_depth", num(core->engine.depth).c_str());
        requireCore(g.status != "fail", g.errMsg.c_str());
        core->loaded = true;
        core->player = CvInterfacePtr<ICvGame1>(core->context->GetGame())->GetActivePlayer();
        g.observePlayers.push_back(core->player); g.args["observation-version"] = "2";
        return 1;
    } catch (const std::exception& error) { coreError = error.what(); return 0; }
}

// CL16: Events.GameplaySetActivePlayer(iActivePlayer, iPrevActivePlayer) for the loaded save. The DLL
// publishes it only from CvGame::setActivePlayer (player changed and graphics initialized), which this
// engine never reaches; the payload is the active-player transition across this core's load.
extern "C" const char* civ5core_load_active_player(civ5core_handle id) {
    coreError.clear();
    try {
        checkLoaded(id);
        coreJson = "{\"event\":\"Events.GameplaySetActivePlayer\",\"args\":[" + num(core->player) + "," + num(core->activeBeforeLoad)
            + "],\"pregame_active_before_load\":" + num(core->activeBeforeLoad) + ",\"active_after_load\":" + num(core->player)
            + ",\"dll_publish_at_load\":false,\"producer\":\"interim: core load_save; the original first-load producer is exe-internal and not established\"}";
        return coreJson.c_str();
    } catch (const std::exception& error) { coreError = error.what(); return NULL; }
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
extern "C" const char* civ5core_observe(civ5core_handle id) {
    coreError.clear();
    try {
        checkLoaded(id, true); CoreOperation operation; ensureBoundary();
        if (!playerObservation(core->context, core->engine.script.state(), &core->db, core->player, coreJson, coreError)) throw std::runtime_error(coreError);
        return coreJson.c_str();
    } catch (const std::exception& error) { coreError = error.what(); return NULL; }
}
extern "C" const char* civ5core_legal_commands(civ5core_handle id) {
    coreError.clear();
    try {
        checkLoaded(id, true); CoreOperation operation; ensureBoundary();
        requireCore(core->sequence < INT_MAX, "command sequence exhausted");
        coreJson = coreLegalCommands(core->context, core->engine, core->sequence + 1);
        requireCore(g.errMsg.empty(), g.errMsg.c_str());
        return coreJson.c_str();
    } catch (const std::exception& error) { coreError = error.what(); return NULL; }
}
extern "C" const char* civ5core_submit(civ5core_handle id, const char* request) {
    coreError.clear();
    bool entered = false;
    try {
        checkLoaded(id, true);
        if(core->engine.choiceResponseActive) core->engine.choiceResponseInvalid=true;
        requireCore(!core->engine.response.active && !core->engine.choiceResponseActive, "submit is unavailable inside a pending response handler");
        entered = true;
        bool diplomacy = core->pendingDiplomacy && g.diplomacyFrom >= 0;
        bool held=core->turnFiber && core->pendingDiplomacy;
        CoreOperation operation;
        if(held) holdInteractiveTimer(false);
        const char* result=submitRequest(request, diplomacy);
        if(held) holdInteractiveTimer(true);
        return result;
    }
    catch (const std::exception& error) { if (entered) core->failed = true; coreError = error.what(); return NULL; }
}
extern "C" const char* civ5core_end_turn(civ5core_handle id, uint32_t timeout,
    civ5core_progress_callback progress, void* user) {
    coreError.clear();
    bool entered = false;
    try {
        checkLoaded(id); CoreOperation operation;
        requireCore(timeout >= 1 && timeout <= 90000, "turn timeout must be 1..90000 ms");
        requireCore(core->sequence < INT_MAX, "command sequence exhausted");
        entered = true;
        CoreTurnControl control(timeout, progress, user);
        control.diplomacy = corePendingDiplomacy;
        coreTurnControl = &control;
        CvInterfacePtr<ICvGame1> game(core->context->GetGame());
        std::string request = "1 " + num(core->sequence + 1) + " " + num(game->GetGameTurn())
            + " human_active " + num(core->player) + " -1 end_turn -1 -1 -";
        const char* result = submitRequest(request.c_str());
        coreTurnControl = NULL;
        return result;
    } catch (const std::exception& error) { if (entered) { coreTurnControl = NULL; core->failed = true; } coreError = error.what(); return NULL; }
}
static int saveCoreCheckpoint(civ5core_handle id, const char* path, bool retainFailed) {
    coreError.clear();
    try {
        checkLoaded(id,core && core->turnFiber && core->pendingDiplomacy && g.diplomacyFrom<0); CoreOperation operation; ensureBoundary();
        requireCore(g.diplomacyFrom < 0, "save refused during pending diplomacy");
        CvInterfacePtr<ICvGame1> game(core->context->GetGame());
        CvInterfacePtr<ICvPlayer1> player(game->GetPlayer((PlayerTypes)core->player));
        requireCore(game->GetActivePlayer() == core->player && player->IsHuman() && player->IsTurnActive(), "save requires active human control");
        std::string save = absolutePath(path);
        requireCore(GetFileAttributesA(save.c_str()) == INVALID_FILE_ATTRIBUTES, "save output already exists");
        requireCore(snapshot(core->context, "final"), "save checkpoint audit failed");
        configureRuntimeSaveVersion(2);
        bool saved=retainFailed?writePrivateRuntimeSave(core->context,save.c_str(),coreError):writeRuntimeSave(core->context,save.c_str(),coreError,-1);
        if (!saved) throw std::runtime_error(coreError);
        return 1;
    } catch (const std::exception& error) { coreError = error.what(); return 0; }
}
extern "C" int civ5core_save(civ5core_handle id,const char* path) {return saveCoreCheckpoint(id,path,false);}
extern "C" const char* civ5core_drain_events(civ5core_handle id) {
    coreError.clear();
    try {
        requireCore(core && id && core->id == id, "invalid or closed core handle");
        requireCore(core->thread == GetCurrentThreadId(), "core must be used on its opening thread");
        requireCore(!core->reloadPrepared,"old generation is prepared for reload; close Lua then core");
        coreJson = core->events.drain();
        return coreJson.c_str();
    } catch (const std::exception& error) { coreError = error.what(); return NULL; }
}
extern "C" int civ5core_close(civ5core_handle id) {
    coreError.clear();
    try {
        checkHandle(id, core && core->turnFiber, false, true); requireCore(!core->attached, "close the caller Lua state with lua_close before closing the core");
        if (core->turnFiber) {
            requireCore(GetCurrentFiber() == core->callerFiber, "resume/close must use the original caller fiber");
            core->cancelTurn = true;
            SwitchToFiber(core->turnFiber); // Unwind the suspended host stack before releasing its storage.
            releaseTurnFiber();
        }
        destroyCore(); return coreError.empty() ? 1 : 0;
    }
    catch (const std::exception& error) { coreError = error.what(); return 0; }
}
extern "C" const char* civ5core_ui_state(civ5core_handle id) {
    coreError.clear();
    try { checkLoaded(id,true); CoreOperation operation; coreJson=cl5UiState(core->engine); return coreJson.c_str(); }
    catch(const std::exception& error) { coreError=error.what(); return NULL; }
}
extern "C" const char* civ5core_player_state(civ5core_handle id) {
    coreError.clear();
    try { checkLoaded(id,true); CoreOperation operation; coreJson=cl7PlayerState(core->engine); return coreJson.c_str(); }
    catch(const std::exception& error) { coreError=error.what(); return NULL; }
}
extern "C" const char* civ5core_localize(civ5core_handle id,const char* key,const civ5core_text_argument* args,uint32_t count,int form) {
    coreError.clear();
    try {
        checkLoaded(id); CoreOperation operation;
        requireCore(key && strlen(key)<=1048576 && count<=32 && (!count || args) && form>0,"invalid localization envelope");
        for(uint32_t i=0;i<count;++i) requireCore(args[i].type<=4 && (args[i].type!=4 || (args[i].text && strlen(args[i].text)<=1048576)),"invalid localization argument");
        typedef const char* (*Localize)(const char*,const civ5core_text_argument*,uint32_t,int);
        Localize localize=(Localize)GetProcAddress(core->module,"Civ5CL7Localize");
        requireCore(localize!=NULL,"native localization export unavailable");
        const char* value=localize(key,args,count,form); requireCore(value!=NULL,"native localization argument or form refused");
        coreJson=value; return coreJson.c_str();
    } catch(const std::exception& error) { coreError=error.what(); return NULL; }
}
extern "C" const char* civ5core_turn_timer(civ5core_handle id) {
    coreError.clear();
    try { checkLoaded(id,true); CoreOperation operation; coreJson=cl5Timer(); return coreJson.c_str(); }
    catch(const std::exception& error) { coreError=error.what(); return NULL; }
}

namespace { bool cl22ReplyWindow(); void cl22CloseReply(const char*); }
extern "C" const char* civ5core_end_turn_interactive(civ5core_handle id, uint32_t timeout) {
    coreError.clear();
    try {
        checkLoaded(id, true);
        if(core->engine.choiceResponseActive) core->engine.choiceResponseInvalid=true;
        requireCore(!core->engine.response.active && !core->engine.choiceResponseActive, "resume is unavailable inside a pending response handler");
        if (core->turnFiber && GetCurrentFiber() == core->callerFiber && cl22ReplyWindow()) {
            // CL22 (row 48): a delivered reply stays on screen until its BackButton; one never delivered (a caller without
            // the leader screen) is retired here, before the turn continues.
            requireCore(core->engine.replyState < 0, "the delivered leader reply is open: DiscussionDialog BackButton (UI.RequestLeaveLeader) leaves it");
            cl22CloseReply("retired_undelivered");
        }
        requireCore(timeout >= 1 && timeout <= 90000, "turn timeout must be 1..90000 ms of engine execution");
        if (core->turnFiber) {
            requireCore(GetCurrentFiber() == core->callerFiber, "resume must use the original caller fiber");
            requireCore(timeout == core->interactiveTimeout, "a suspended turn keeps its original engine timeout");
        } else {
            requireCore(!core->busy, "cannot start an interactive turn inside a callback");
            bool wasFiber = IsThreadAFiber() != FALSE;
            core->callerFiber = wasFiber ? GetCurrentFiber() : ConvertThreadToFiberEx(NULL, FIBER_FLAG_FLOAT_SWITCH);
            requireCore(core->callerFiber != NULL, "cannot prepare the caller fiber");
            core->convertedThread = !wasFiber;
            core->cancelTurn = false; core->turnFinished = false; core->interactiveTimeout = timeout;
            core->turnFiber = CreateFiberEx(65536, 2 * 1024 * 1024, FIBER_FLAG_FLOAT_SWITCH, interactiveTurnFiber, NULL);
            if (!core->turnFiber) {
                if (core->convertedThread) ConvertFiberToThread();
                core->convertedThread = false; core->callerFiber = NULL;
                throw std::runtime_error("cannot allocate interactive turn fiber");
            }
        }
        SwitchToFiber(core->turnFiber);
        coreJson = core->interactiveReply;
        if (core->turnFinished) { releaseTurnFiber(); core->choiceOnly=false; }
        return coreJson.empty() ? NULL : coreJson.c_str();
    } catch (const std::exception& error) { coreError = error.what(); return NULL; }
}

extern "C" const char* civ5core_begin_mandatory_choice(civ5core_handle id) {
    coreError.clear();
    try {
        checkLoaded(id);
        requireCore(!core->turnFiber,"mandatory choice continuation already exists");
        CvInterfacePtr<ICvGame1> game(core->context->GetGame());
        CvInterfacePtr<ICvPlayer1> player(game->GetPlayer((PlayerTypes)core->player));
        requireCore(game->GetActivePlayer()==core->player && player && player->IsHuman() && player->IsTurnActive(),
            "mandatory choice requires active human control");
        int blocking=-1;
        requireCore(readOnlyScalar(core->engine.script.state(),"Players["+num(core->player)+"]:GetEndTurnBlockingType()",blocking),"mandatory blocker unavailable");
        requireCore(blocking>=0 && blocking!=ENDTURN_BLOCKING_UNITS && blocking!=ENDTURN_BLOCKING_STACKED_UNITS
            && blocking!=ENDTURN_BLOCKING_UNIT_NEEDS_ORDERS && blocking!=ENDTURN_BLOCKING_CITY_RANGE_ATTACK,
            "no mandatory human choice is pending");
        core->choiceOnly=true;
        const char* result=civ5core_end_turn_interactive(id,90000);
        if(!result && !core->turnFiber) core->choiceOnly=false;
        return result;
    } catch(const std::exception& error) { coreError=error.what(); return NULL; }
}

#include "lua_bridge.cpp"
#include "private_services.cpp"
#include "../cl10_probe/snapshot.cpp"
#include "../cl21_probe/postload.cpp"

extern "C" const char* civ5core_performance(civ5core_handle id,int reset) {
    coreError.clear();
    try {
        checkLoaded(id);requireCore(reset==0 || reset==1,"performance reset must be zero or one");
        coreJson="{\"enabled\":"+cl3events::boolean(perfEnabled())+",\"phases\":"+cl9perf::json()
            +",\"journal_groups\":"+r1_perf_json()+"}";
        if(reset) r1_perf_reset();return coreJson.c_str();
    } catch(const std::exception& error) {coreError=error.what();return NULL;}
}
