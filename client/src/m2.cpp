#include "m2.h"
#include "m3.h"
#include "m4.h"
#include "sv_session.h"
#include "sv_draw.h"
#include "sv_path.h"
#include "sv_commands.h"
#include "c6_surface.h"
#include "play3d.h"
#include "sv_gate.h"
#include "sv_click.h"
#include "c5t_world.h"
#include "c6_world.h"
#include "../../host/core/civ5core64.h"
#include "c5w_memory.h"
#include <psapi.h>
#include <memory>
namespace c3 {
void startCoreTrace(LuaHost &host);
void m3CheckLocale(LuaHost &host);
void c4pInstallArtInfo(LuaHost &host);
void m4HumanReturn(LuaHost &host);
void m2Trace(LuaHost &host, const std::string &stage, const J &value);
J m2DrawManifest(UI &ui);
static double seconds() {
    LARGE_INTEGER now, frequency;
    QueryPerformanceCounter(&now); QueryPerformanceFrequency(&frequency);
    return double(now.QuadPart) / frequency.QuadPart;
}
static J processMemory() {
    PROCESS_MEMORY_COUNTERS_EX counters = {sizeof(counters)};
    HMODULE psapi = LoadLibraryW(L"psapi.dll");
    require(psapi != NULL, "load system psapi");
    typedef BOOL (WINAPI *ReadMemory)(HANDLE, PPROCESS_MEMORY_COUNTERS, DWORD);
    ReadMemory read = (ReadMemory)GetProcAddress(psapi, "GetProcessMemoryInfo");
    BOOL ok = read && read(GetCurrentProcess(), (PROCESS_MEMORY_COUNTERS *)&counters, sizeof(counters));
    FreeLibrary(psapi); require(ok != 0, "process memory measurement");
    J row = J::object(); row["private_bytes"] = (double)counters.PrivateUsage;
    row["working_set_bytes"] = (double)counters.WorkingSetSize;
    return row;
}
class Core {
    HMODULE library;
    decltype(&civ5core_close) close;
    decltype(&civ5core_last_error) error;
    Core(const Core &);
    Core &operator=(const Core &);
  public:
    civ5core_handle handle;
    decltype(&civ5core_lua_attach) attach;
    J report;
    Core() : library(NULL), close(NULL), error(NULL), handle(0), attach(NULL), report(J::object()) {}
    ~Core() {
        bool retained=false;
        if (handle && close) {
            int ok = close(handle);
            report["close_success"] = ok != 0;
            if (!ok) report["close_error"] = std::string(error());
            retained=!ok;
        } else report["no_live_handle_created"]=true;
        try { writeText("client/out/m2-core.json", report.dump() + "\n"); }
        catch (const std::exception &e) { fprintf(stderr, "core close report: %s\n", e.what()); }
        // Keep native finalizers' code loaded after a refused close.
        if (library && !retained) FreeLibrary(library);
    }
    void load(const J &profile, const std::string &save, const std::string &output, bool autosaveIntent) {
        const J &config = profile["core"];
        const char *auditOptions[]={"ui_idle_audit_deferred","ui_idle_audit_query_observation"};
        for(const char *key:auditOptions)
            require(!config.has(key) || config[key].type==J::Bool,std::string("core.")+key+" must be boolean");
        std::string bundle = config["bundle"].str();
        requireOutputPath(bundle + "/civ5core64.dll");
        if (profile["private_generation"].type == J::Number) m4Path(m4Root(profile), save, true);
        else requireOutputPath(save);
        requireOutputPath(output + "/.path-check");
        const J &files = config["bundle_files"];
        require(files.has("civ5core64.dll") && files.has("r1_lua.dll"), "frozen bundle identities required");
        for (auto it = files.o.begin(); it != files.o.end(); ++it)
            require(hash(readFile(bundle + "/" + it->first)) == it->second["sha256"].str(), "M2 bundle identity changed: " + it->first);
        require(save == config["save"]["path"].str(), "M2 requires the frozen save copy path");
        require(hash(readFile(save)) == config["save"]["sha256"].str(), "M2 save identity changed");
        const char *data[] = {"database", "localization", "registry_identity"};
        report["data_before"] = J::object();
        for (int i = 0; i < 3; ++i) {
            const J &file = config[data[i]]; requireOutputPath(file["path"].str());
            std::string digest = hash(readFile(file["path"].str()));
            require(digest == file["sha256"].str(), "M2 DATA identity changed: " + std::string(data[i]));
            report["data_before"][data[i]] = digest;
        }
        std::string database = output + "/modded.db", localization = output + "/localization.db";
        const std::string working[] = {database, localization};
        report["working_data"] = J::object();
        for (int i = 0; i < 2; ++i) {
            svDiskGate("M2 working DATA copy");
            require(CopyFileW(wide(config[data[i]]["path"].str()).c_str(), wide(working[i]).c_str(), TRUE) != 0,
                    "M2 core needs fresh writable DATA copies: " + working[i]);
            require(hash(readFile(working[i])) == report["data_before"][data[i]].str(), "M2 DATA copy mismatch");
            report["working_data"][data[i]]["path"] = working[i];
            report["working_data"][data[i]]["before"] = report["data_before"][data[i]];
        }
        char loadedLua[MAX_PATH] = {0};
        require(GetModuleFileNameA(GetModuleHandleA("r1_lua.dll"), loadedLua, MAX_PATH) != 0, "client Lua module absent");
        report["lua_module"] = loadedLua;
        report["lua_sha256"] = hash(readFile(loadedLua));
        require(report["lua_sha256"].str() == hash(readFile(bundle + "/r1_lua.dll")), "client/core Lua DLL identity mismatch");
        report["core_sha256"] = hash(readFile(bundle + "/civ5core64.dll"));
        report["gamecore_sha256"] = hash(readFile(bundle + "/CvGameCore_Expansion2.dll"));
        report["save_before"] = hash(readFile(save));
        report["pid"] = (double)GetCurrentProcessId(); report["thread"] = (double)GetCurrentThreadId();
        std::string libraryPath = bundle + "\\civ5core64.dll";
        // ALTERED_SEARCH_PATH requires Windows separators to locate sibling dependencies.
        std::replace(libraryPath.begin(), libraryPath.end(), '/', '\\');
        report["library_path"] = libraryPath;
        svDiskGate("M2 core library load");
        memoryGate("M2 core library load");
        library = LoadLibraryExW(wide(libraryPath).c_str(), NULL, LOAD_WITH_ALTERED_SEARCH_PATH);
        report["library_load_error"] = library ? 0 : (double)GetLastError();
        writeText("client/out/m2-core.json", report.dump() + "\n");
        require(library != NULL, "M2 core library load failed " + report["library_load_error"].dump());
        auto open = (decltype(&civ5core_open))GetProcAddress(library, "civ5core_open");
        auto loadSave = (decltype(&civ5core_load_save))GetProcAddress(library, "civ5core_load_save");
        close = (decltype(close))GetProcAddress(library, "civ5core_close");
        error = (decltype(error))GetProcAddress(library, "civ5core_last_error");
        attach = (decltype(attach))GetProcAddress(library, "civ5core_lua_attach");
        require(open && loadSave && close && error && attach, "CL2 public ABI export missing");
        std::string registry = config["registry"].str();
        civ5core_options options = {sizeof(options), output.c_str(), registry.c_str()};
        svDiskGate("M2 core open");
        memoryGate("M2 core open");
        report["memory_before_open"] = processMemory();
        double start = seconds();
        c5wAttributeLoaded();  // C5w measurement (env-gated): civ5core64 before open
        handle = open(bundle.c_str(), database.c_str(), localization.c_str(), &options);
        c5wAttributeLoaded();  // and the gamecore/SQLite it loaded
        if (!handle) throw std::runtime_error(error());
        if(profile.has("private_generation")) { std::ostringstream id;id<<handle;report["generation_handle"]=id.str(); }
        report["open_seconds"] = seconds() - start;
        if(config["ui_idle_audit_deferred"].boolean()) {
            auto defer=(decltype(&civ5core_set_ui_idle_audit_deferred))GetProcAddress(library,"civ5core_set_ui_idle_audit_deferred");
            require(defer!=NULL,"core UI idle audit policy export missing");
            if(!defer(handle,1)) throw std::runtime_error(error());
            report["ui_idle_audit_deferred_before_load"]=true;
        }
        const J &settings = config["tutorial_settings"];
        requireOutputPath(settings["path"].str());
        require(hash(readFile(settings["path"].str())) == settings["sha256"].str(), "CL9 tutorial settings copy identity changed");
        auto tutorial = (decltype(&civ5core_set_tutorial_settings))GetProcAddress(library, "civ5core_set_tutorial_settings");
        require(tutorial != NULL, "CL9 tutorial settings service missing");
        if (!tutorial(handle, settings["path"].str().c_str())) throw std::runtime_error(error());
        report["tutorial_settings_before_load"] = settings;
        if (autosaveIntent) {
            auto autosave = (decltype(&civ5core_enable_autosave_requests))GetProcAddress(library, "civ5core_enable_autosave_requests");
            require(autosave != NULL, "CL9 autosave request service missing");
            if (!autosave(handle)) throw std::runtime_error(error());
            report["autosave_requests_enabled_before_load"] = true;
        }
        svDiskGate("M2 core save load");
        memoryGate("M2 core save load");
        report["memory_before_load"] = processMemory();
        start = seconds();
        report["load_started"] = true;
        writeText("client/out/m2-core.json", report.dump() + "\n");
        if (profile["private_load"].boolean()) {
            auto loadPrivate = (decltype(&civ5core_load_private))GetProcAddress(library, "civ5core_load_private");
            require(loadPrivate != NULL, "CL9 private reload service missing");
            if (!loadPrivate(handle, m4Root(profile).c_str(), m4Path(m4Root(profile), save, true).c_str())) throw std::runtime_error(error());
        } else if (!loadSave(handle, save.c_str())) throw std::runtime_error(error());
        report["load_seconds"] = seconds() - start;
        report["memory_after_load"] = processMemory();
        report["load_success"] = true;
        report["save_after"] = hash(readFile(save));
        report["data_after"] = J::object();
        for (int i = 0; i < 3; ++i) {
            report["data_after"][data[i]] = hash(readFile(config[data[i]]["path"].str()));
            require(report["data_after"][data[i]].str() == report["data_before"][data[i]].str(), "core modified frozen DATA input");
            if (i < 2) report["working_data"][data[i]]["after"] = hash(readFile(working[i]));
        }
        require(report["save_before"].str() == report["save_after"].str(), "core modified input save copy");
        report["loaded_modules"] = J::array();
        const char *modules[] = {"civ5core64.dll", "CvGameCore_Expansion2.dll", "r1_lua.dll", "r1_sqlite.dll", "zlib1.dll", "msvcr90.dll", "msvcp90.dll"};
        for (int i = 0; i < sizeof(modules)/sizeof(*modules); ++i) {
            char path[MAX_PATH] = {0}; HMODULE module = GetModuleHandleA(modules[i]);
            require(module && GetModuleFileNameA(module, path, MAX_PATH), "M2 dependency module absent: " + std::string(modules[i]));
            J row = J::object(); row["name"] = modules[i]; row["path"] = path; row["sha256"] = hash(readFile(path));
            if (files.has(modules[i])) require(row["sha256"].str() == files[modules[i]]["sha256"].str(), "loaded module differs from frozen bundle");
            report["loaded_modules"].add(row);
        }
        writeText("client/out/m2-core.json", report.dump() + "\n");
    }
    void bind(LuaHost &lua) {
        require(lua.contexts.empty(), "core must attach before any context environment");
        std::set<std::string> existing;
        lua_pushnil(lua.state);
        while (lua_next(lua.state, LUA_GLOBALSINDEX)) {
            if (lua_type(lua.state, -2) == LUA_TSTRING) existing.insert(lua_tostring(lua.state, -2));
            lua_pop(lua.state, 1);
        }
        if (!attach(handle, lua.state)) throw std::runtime_error(error());
        // C5q/CL20 row 29: the engine's IsGameCoreBusy global, installed on the root before any context so the copied
        // core globals replace the client's constant (EUI NotificationPanel captures it at load).
        typedef int (__cdecl *InstallBusy)(civ5core_handle, lua_State *);  // CL20 export (header in main, not this worktree)
        InstallBusy busy = (InstallBusy)GetProcAddress(library, "civ5core_lua_install_core_busy");
        if (busy && !busy(handle, lua.state)) throw std::runtime_error(error());
        lua_pushnil(lua.state);
        while (lua_next(lua.state, LUA_GLOBALSINDEX)) {
            if (lua_type(lua.state, -2) == LUA_TSTRING && !existing.count(lua_tostring(lua.state, -2)))
                lua.coreGlobals.insert(lua_tostring(lua.state, -2));
            lua_pop(lua.state, 1);
        }
        lua.prepareCoreUI();
        auto install = (decltype(&civ5core_lua_install_ui))GetProcAddress(library, "civ5core_lua_install_ui");
        require(install != NULL, "CL4 UI installer missing");
        if (!install(handle, lua.state)) throw std::runtime_error(error());
        lua.coreHandle = handle;
        lua.installCL6Providers();
        lua.installCL8Providers();
        auto pendingOperations = (decltype(&civ5core_pending_lua_operations))GetProcAddress(library, "civ5core_pending_lua_operations");
        require(pendingOperations != NULL, "pending Lua operation inventory missing");
        const char *operations = pendingOperations(handle);
        if (!operations) throw std::runtime_error(error());
        lua.effects["pending_lua_operations"] = parseJson(std::string(operations));
        auto choices = (decltype(&civ5core_lua_install_choices))GetProcAddress(library, "civ5core_lua_install_choices");
        auto mods = (decltype(&civ5core_lua_install_mod_properties))GetProcAddress(library, "civ5core_lua_install_mod_properties");
        require(choices && mods, "CL9/CL10 attached providers missing");
        if (!choices(handle, lua.state)) throw std::runtime_error(error());
        auto choiceOperations = (decltype(&civ5core_choice_lua_operations))GetProcAddress(library, "civ5core_choice_lua_operations");
        require(choiceOperations != NULL, "CL9 choice operation inventory missing");
        const char *choiceList = choiceOperations(handle);
        if (!choiceList) throw std::runtime_error(error());
        writeText("client/out/m3-choice-operations.json", std::string(choiceList) + "\n");
        const J &modDatabase = lua.ui.vfs.profile["m2_mod_registry"]["session"];
        requireOutputPath(modDatabase["path"].str());
        require(hash(readFile(modDatabase["path"].str())) == modDatabase["sha256"].str(), "CL10 ModProperties database copy identity changed");
        const std::string selectedMods = "client/out/mod-properties.db";
        requireOutputPath(selectedMods); svDiskGate("CL10 private mod properties copy");
        require(CopyFileW(wide(modDatabase["path"].str()).c_str(), wide(selectedMods).c_str(), TRUE) != 0,
            "CL10 mod properties requires a fresh private copy");
        {
            Database db(selectedMods, true);
            const J &excluded = lua.ui.vfs.profile["client_excluded_mods"];
            for (size_t i = 0; i < excluded.a.size(); ++i) {
                J args = J::array(); args.add(excluded[i]["id"]); args.add(excluded[i]["version"]);
                db.query("UPDATE Mods SET Activated=0 WHERE ModID=? AND Version=?", args);
            }
            // CL10's query does not yet distinguish SQL failure from false. Validate its schema first.
            db.query("SELECT m.ModID,m.Version,p.Name,p.Value FROM Mods m JOIN ModProperties p "
                "ON m.ModID=p.ModID AND m.Version=p.Version WHERE m.Activated=1 LIMIT 0");
        }
        if (!mods(handle, lua.state, selectedMods.c_str())) throw std::runtime_error(error());
        report["cl9_choices_before_contexts"] = true;
        report["cl10_mod_properties_before_contexts"] = modDatabase;
        report["cl10_selected_mod_properties"]["sha256"] = hash(readFile(selectedMods));
        report["cl10_selected_mod_properties"]["excluded"] = lua.ui.vfs.profile["client_excluded_mods"];
        report["cl8_providers_installed_before_contexts"] = true;
        report["cl6_providers_installed_before_contexts"] = true;
        report["cl4_ui_installed_before_drain"] = true;
        require(lua.coreGlobals.count("Game") && lua.coreGlobals.count("Players") &&
                lua.coreGlobals.count("Map") && lua.coreGlobals.count("Teams"), "core namespaces absent after attachment");
        report["attached"] = true; report["root_before_contexts"] = true;
        report["core_namespaces"] = J::array();
        for (auto it = lua.coreGlobals.begin(); it != lua.coreGlobals.end(); ++it) report["core_namespaces"].add(*it);
        writeText("client/out/m2-core.json", report.dump() + "\n");
    }
};
static void diagnostics(UI &ui, LuaHost &lua) {
    writeText("client/out/m2-context-loads.json", ui.contextLoads.dump() + "\n");
    writeText("client/out/m2-tree.json", ui.dump(ui.root).dump() + "\n");
    writeText("client/out/m2-tooltip-tree.json", ui.dump(ui.tooltipContext).dump() + "\n");
    writeJson("client/out/m2-lua.json", lua.executed);
    writeJson("client/out/m2-calls.json", lua.calls);
    writeText("client/out/m2-missing.json", ui.missing.dump() + "\n");
    writeJson("client/out/m2-events.json", lua.effects["events"]);
    writeJson("client/out/m2-effects.json", lua.effects);
    writeText("client/out/m2-assets.json", ui.vfs.reads.dump() + "\n");
    writeText("client/out/m2-mounts.json", ui.vfs.mountReport().dump() + "\n");
    writeText("client/out/m2-animations.json", ui.animationEvents.dump() + "\n");
}
static void lifecycle(LuaHost &lua, const std::string &name) {
    J event = J::object(); event["event"] = name; event["stage"] = "own client lifecycle producer";
    event["args"] = J::array(); event["sequence"] = lua.sequence++;
    event["native_order"] = "UNKNOWN; own creation/subscription order, no T128 replay";
    lua.effects["events"].add(event); m2Trace(lua, "lifecycle producer", event);
    std::vector<Subscription> list = lua.subscribers[name];
    for (size_t i = 0; i < list.size(); ++i) {
        size_t index = lua.calls.a.size();
        lua.invoke(list[i].node, list[i].ref, J::array());
        lua.calls[index]["event"] = name;
    }
}
int runM2(const std::map<std::string, std::string> &args, const J &profile, Vec physical) {
    c6SurfaceOptions(args, profile, physical);
    if (args.count("--m4") && !args.count("--m4-generation")) return runM4(args, profile, physical);
    require(!args.count("--sv-loaded") || (args.count("--sv") && !args.count("--m3") && !args.count("--sv-command-check") && !args.count("--sv-click-test") && !args.count("--sv-live")), "loaded T128 capture is read-only and strategic");
    require(!args.count("--hud-legend") || (args.find("--hud-legend")->second=="7" && !args.count("--sv") && !args.count("--m3") && !args.count("--m2-resume")), "legend probe is an explicit T128 UI-only unit-combat overlay");
    require(profile["m2"].boolean(), "--m2 requires client/out/m2-profile.json");
    require(args.count("--save") && args.count("--core-output"), "M2 requires --save and fresh --core-output");
    const char *vars[] = {"CIV5_R1_JOURNAL_SUMMARY", "CIV5_R1_JOURNAL_PERSISTENT", "CIV5_R7_PERF"};
    const char *values[] = {"2", "1", "0"};
    for (int i = 0; i < 3; ++i) require(getenv(vars[i]) && std::string(getenv(vars[i])) == values[i], std::string("M2 environment: ") + vars[i]);
    Core core;
    require(args.count("--install") && args.count("--mods"), "M2 requires --install and --mods");
    Vfs v(args.find("--install")->second, args.find("--mods")->second, "client/spec", profile);
    // C4-TEXT-07/C2-SCALE-05: the launcher scale picks the UI scale and page tier; P2 profiles stay scale 2.
    const std::string launcherScale = profile["launcher_settings"]["launcher"]["scale"].str("2");
    require(launcherScale == "1" || launcherScale == "2", "M2 launcher scale must be 1 or 2: " + launcherScale);
    UI ui(v, physical.x, physical.y, launcherScale == "1" ? 1 : 2);
    // Compile the two renderer shaders before retaining the full UI execution
    // ledger and native game. Both shader and subsequent core-load gates remain.
    std::auto_ptr<Renderer> rendererOwner;
    if (!args.count("--core-only")) rendererOwner.reset(new Renderer((unsigned)physical.x, (unsigned)physical.y, ui.scale, false, args.count("--play") != 0));
    c5wMemoryStart(rendererOwner.get()); // C5w: memory journal + process cap for every M2/M3/M4 run
    std::auto_ptr<C6Surface> surface;
    if (args.count("--c6-surface-snapshot")) {
        surface.reset(new C6Surface());
        surface->initialize(*rendererOwner);
    }
    SvScene scene;
    // Compile the strategic shaders at the same pre-load memory boundary as HUD
    // shaders; retain every gate, including reloads, instead of lowering it.
    // C5t: --m3 with --sv-camera draws the strategic view as the live session's world (same pre-load shader boundary).
    const bool play = args.count("--play") != 0;  // C5z: the owner's game (M4 load, live world, no frames)
    const bool own3d = args.count("--play-3d") != 0;
    std::auto_ptr<Play3D> gameSurface;
    if(own3d) {gameSurface.reset(new Play3D());gameSurface->initialize(*rendererOwner);}
    const bool liveWorld = (args.count("--m3") || play) && args.count("--sv-camera") && !args.count("--sv");
    if (rendererOwner.get() && (args.count("--sv") || liveWorld)) scene.initializeRenderer(*rendererOwner);
    core.load(profile, args.find("--save")->second, args.find("--core-output")->second,
              m4AutosaveIntent(profile, args.count("--m3") != 0, getenv("CIV5_C5Q_SAVE")));
    LuaHost lua(ui);
    lua.providerState["c6_focus_observe"]=args.count("--c6-focus-check")!=0;
    if (play) { lua.providerState["c5z_play"] = true; lua.providerState["c5o_m4"] = true; svDiskGateCached = true; }
    if(profile["core"]["ui_idle_audit_query_observation"].boolean()) c4lQueryObservationStart(lua);
    core.bind(lua);
    c4lQueryCensus(lua,"providers-bound-before-contexts");
    if (args.count("--m3")) lua.providerState["m3_output"] = args.find("--core-output")->second;
    {
        // C5i Q4/CL-C4G-DATABASE: Modding.OpenSaveData binds a fresh working COPY of the loaded save's embedded
        // database (the core writes it beside its journal at load); the core's file is never opened for writing.
        std::string source = args.find("--core-output")->second + "/Civ5SavedGameDatabase.db";
        std::string copy = args.find("--core-output")->second + "/client-save-data.db";
        J row = J::object(); row["source"] = source;
        if (GetFileAttributesW(wide(source).c_str()) != INVALID_FILE_ATTRIBUTES) {
            svDiskGate("C5i save-data working copy");
            row["source_sha256"] = hash(readFile(source));
            require(CopyFileW(wide(source).c_str(), wide(copy).c_str(), TRUE) != 0, "fresh save-data working copy required");
            require(hash(readFile(copy)) == row["source_sha256"].str(), "save-data working copy mismatch");
            lua.providerState["save_data_provider"]["available"] = true;
            lua.providerState["save_data_provider"]["path"] = copy;
            lua.providerState["save_data_provider"]["mod_writes"] = true;
            row["path"] = copy;
        } else row["status"] = "absent: provider stays unavailable";
        lua.effects["c5i_save_data"] = row;
    }
    lua.initializeCoreFramework();
    c4pInstallArtInfo(lua);
    if(!args.count("--m4") && !args.count("--m3")) lua.checkCoreBridges();
    else {
        J skipped=J::object();skipped["status"]="NOT RUN";
        // C5o: the check's select/clear leaves the CL4 last-selected unit set; the original CityView exit listener reads
        // UI.GetLastSelectedUnit (CityView.lua:2764), which is nil before the session's first selection (CL17).
        skipped["reason"]=args.count("--m4") ? "Mutating CL4 selection qualification is excluded from persistence sessions; ordinary M2/M3 checks retain it." :
            "Mutating CL4 selection qualification is excluded from original-controls M3 sessions: it would leave a client-made UI.GetLastSelectedUnit for CityView.lua:2764; plain M2 checks retain it.";
        lua.effects["cl4_bridge_check"]=skipped;
        writeText("client/out/m2-bridge-check.json",skipped.dump()+"\n");
    }
    lua.providerState["loaded_state"] = parseJson("{\"loaded_game\":true,\"application_state\":9,\"selected_unit\":null,\"selected_city\":null,\"core_busy\":false,\"city_screen_up\":false}");
    // Client-owned capture state is distinct from the save and copied native gameplay state.
    lua.providerState["native_ui"] = parseJson("{\"popup_counter\":0,\"end_turn_counter\":0,\"cycle_selection_counter\":0,\"repeat_action_player\":-1,\"start_diplo_repeat_count\":0,\"offer_trade_repeat_count\":0,\"has_moved_unit\":false,\"no_selection_list_cycle\":false,\"force_discussion_mode_quit_on_back\":false,\"dont_show_popups\":false,\"city_screen_viewing_mode\":false,\"multiplayer_lobby_mode\":0,\"focused\":false,\"ctrl\":false,\"alt\":false,\"shift\":false,\"num_pointers\":0,\"mouse_pos\":[0,0],\"mouse_delta\":[0,0]}");
    // C5-MODE-06: the new client manager has its own message-held modifier bits.
    lua.providerState["manager_input"] = parseJson("{\"ctrl\":false,\"alt\":false,\"shift\":false,\"num_pointers\":0}");
    m3InitializeSession(lua);
    lua.refreshCoreUI();
    svInitialize(lua);
    lua.providerState["c6k_height"]=J();
    lua.effects["c6k_height_binding"]=parseJson("{\"status\":\"UNRESOLVED-Z\",\"reason\":\"qualified static M2 capture absent\"}");
    J mapBasis=svRoot(lua,"local w,h=Map.GetGridSize(); return {width=w,height=h,wrap_x=Map.IsWrapX(),wrap_y=Map.IsWrapY()}");
    require(!mapBasis["wrap_y"].boolean(),"C6h loaded Y-wrap basis is outside the qualified domain");
    lua.providerState["loaded_state"]["native_map_provider_present"]=true;
    lua.providerState["world_basis"]=c6WorldBasis((int)mapBasis["width"].num(),(int)mapBasis["height"].num(),mapBasis["wrap_x"].boolean());
    lua.effects["c6h_world_basis"]=lua.providerState["world_basis"];
    lua.effects["c6h_world_basis"]["loaded_terrain"]="UNKNOWN MEASURE-C6H-HEIGHT; no composed raster supplied";
    J liveCamera;
    if (liveWorld) {
        liveCamera = jsonFile(args.find("--sv-camera")->second);
        require(liveCamera["show_city_banners"].type == J::Bool, "C5t explicit strategic banner flag required; native producer UNKNOWN");
        if(own3d) lua.providerState["sv"]["show_city_banners"]=liveCamera["show_city_banners"];
        lua.providerState["world_anchor_projection"] = c5tStrategicProjection(lua.providerState["world_basis"], liveCamera, (int)mapBasis["height"].num());
        lua.effects["c5t_strategic_projection"] = lua.providerState["world_anchor_projection"];
        c5tWorldBind(&scene, liveCamera, play ? &lua : NULL);
        if(own3d) {
            gameSurface->prepare(svPlotSnapshot(lua),lua.providerState["world_basis"]);
            gameSurface->publish(lua);
        }
    }
    SvSession strategic;
    bool strategicView = args.count("--sv") != 0;
    if (strategicView || (args.count("--m2-resume") && !args.count("--m3"))) {
        require(strategicView ? profile["sv"].boolean() : profile["sv_resume_choices"].type == J::Array,
            "resume requires the qualified explicit CL3 choices");
        J sessionProfile=profile;sessionProfile["c4m_loaded_capture"]=args.count("--sv-loaded")!=0;
        strategic.start(core.handle, lua, sessionProfile, args.count("--cl5-command-check") != 0);
        lua.refreshCoreUI();
        if (!strategicView && args.count("--m2-resume") && !args.count("--m3") && !args.count("--m4") &&
            !args.count("--core-only") && !args.count("--cl5-command-check") && !args.count("--cl6-provider-check")) {
            J binding;
            try {
                J blocker=svRoot(lua,"return Players[Game.GetActivePlayer()]:GetEndTurnBlockingType()");
                binding=c6MeasuredBinding(core.report["save_before"].str(),strategic.report,strategic.plots,strategic.legal,(int)blocker.num(-1));
            } catch(const std::exception &e) { binding=J::object();binding["status"]="UNRESOLVED-Z";binding["reason"]=e.what(); }
            lua.providerState["c6k_height"]=binding;
            if(binding["status"].str()=="MEASURED-SNAPSHOT") {
                try { lua.providerState["world_anchor_3d_projection"]=c6MeasuredCamera(binding,physical.x,physical.y); }
                catch(const std::exception &e) { lua.effects["c5s_camera_failure"]=e.what(); }
                lua.effects["c5s_camera"]=lua.providerState["world_anchor_3d_projection"];
            }
            binding["visible_plots"]=(int)std::count(binding["visible"].s.begin(),binding["visible"].s.end(),'1');
            binding.o.erase("visible");binding.o.erase("legal");lua.effects["c6k_height_binding"]=binding;
        }
        if (args.count("--sv-read-check")) { svCheckReads(strategic,lua);strategic.verifyReadOnly(); }
        if (args.count("--sv-command-check")) {
            require(args.count("--core-only"),"command experiment must be separate from the static capture");
            svCheckCommands(strategic);
        }
    }
    if (!play) startCoreTrace(lua);  // C5z: no per-call Lua trace in the owner's game (it hooks every call)
    m3CheckLocale(lua);
    core.report["ui_state_basis"] = "own loaded renderer mode 1, initial hover service (0,0), known absent water resource; C6h XY basis, composed heights and native first-frame camera NOT VERIFIED";
    if (strategic.active()) core.report["ui_state_basis"] = strategicView ?
        "human-active T129; explicit diagnostic strategic view; native restoration NOT VERIFIED" :
        "human-active T129; own renderer mode 1; native restoration NOT VERIFIED";
    if(args.count("--sv-loaded")) core.report["ui_state_basis"]="loaded T128, no resume or command; declared diagnostic strategic camera; native restoration NOT VERIFIED";
    // Probe the real root without constructing or caching a context environment.
    const char *probe = "local p=Players[Game.GetActivePlayer()]; return {turn=Game.GetGameTurn(), active_player=Game.GetActivePlayer(), "
        "width=select(1,Map.GetGridSize()), height=select(2,Map.GetGridSize()), hud_values={"
        "science_per_turn=p:GetScience(),culture=p:GetJONSCulture(),culture_per_turn=p:GetTotalJONSCulturePerTurn(),"
        "faith=p:GetFaith(),faith_per_turn=p:GetTotalFaithPerTurn(),gold=p:GetGold(),gold_per_turn=p:CalculateGoldRate(),"
        "happiness=p:GetExcessHappiness(),turn=Game.GetGameTurn(),year=Game.GetGameTurnYear()}}";
    require(luaL_loadstring(lua.state, probe) == 0, "core probe compile");
    if (lua_pcall(lua.state, 0, 1, 0)) throw std::runtime_error(lua_tostring(lua.state, -1));
    core.report["state"] = lua.get(lua.state, -1); lua_pop(lua.state, 1);
    lua.providerState["native_ui"]["active_player"] = core.report["state"]["active_player"];
    lua.providerState["native_ui"]["diplo_wait"] = false; // Fresh synchronous checkpoint, no suspended diplomacy.
    core.report["hud_values_basis"] = "independent read-only core values; not substituted into controls; TopPanel update completion recorded separately";
    require(luaL_loadstring(lua.state, "return Game.GetTurnString()") == 0, "core date probe compile");
    if (lua_pcall(lua.state, 0, 1, 0)) throw std::runtime_error(lua_tostring(lua.state, -1));
    core.report["hud_date"] = lua.get(lua.state, -1); lua_pop(lua.state, 1);
    core.report["hud_date_status"] = "EXECUTED on CL6; source contexts retain the real Game.GetTurnString";
    writeText("client/out/m2-core.json", core.report.dump() + "\n");
    if (args.count("--cl6-provider-check")) {
        require(args.count("--core-only"), "CL6 transition check requires a separate core-only copy");
        lua.checkCL6Providers();
    }
    if (args.count("--cl5-command-check")) {
        require(args.count("--core-only") && args.count("--m2-resume"), "CL5 command check needs a separate core-only T129 continuation");
        lua.checkCL5Commands();
    }
    if (args.count("--core-only")) return 0;
    J support = J::object(); support["ordinal"] = 0; support["instance"] = "ToolTips";
    support["parent"] = J(); support["status"] = "ATTEMPTED"; support["source_basis"] = "existing C2 tooltip bootstrap";
    ui.contextLoads.add(support);
    try {
        ui.bootstrapTooltips();
        Node *tip = ui.tooltipContext;
        ui.contextLoads[0]["status"] = "CONSTRUCTED";
        ui.contextLoads[0]["xml"] = tip->source; ui.contextLoads[0]["lua"] = tip->luaSource;
        ui.contextLoads[0]["xml_sha256"] = hash(v.read(tip->source));
        ui.contextLoads[0]["lua_sha256"] = hash(v.read(tip->luaSource));
    } catch (const std::exception &e) {
        ui.contextLoads[0]["status"] = "SOURCE FAILED"; ui.contextLoads[0]["error"] = e.what();
        writeText("client/out/m2-context-loads.json", ui.contextLoads.dump() + "\n"); throw;
    }
    // The application owns this context identity. Original EUI_utilities uses
    // its parent's GetID() to decide whether to load the shared EUI_context.
    Xml inGame = parseXml("<Context ID='InGame' FileName='InGame'/>");
    ui.loadContext("InGame", NULL, &inGame);
    Node *loadScreen=NULL, *loadingView=NULL;
    if(args.count("--m4-screen") && (profile["private_load"].boolean() || play)) {
        // LoadScreen is a front-end view: its original chunk deliberately clears
        // MapModData and must not enter the InGame-only EUI singleton branch.
        loadingView=ui.create(parseXml("<Container ID='LoadingView' Size='Full,Full'/>"),ui.root,ui.root,"LoadingView");
        Xml declaration=parseXml("<Context ID='LoadScreen' FileName='LoadScreen' Hidden='1'/>");
        loadScreen=ui.loadContext("LoadScreen",loadingView,&declaration);
        const J &records=profile["context_manifest"]["contexts"];
        for(size_t i=0;i<records.a.size();++i) if(records[i]["request"].str()=="LoadScreen")
            for(auto f=records[i]["source_hashes"].o.begin();f!=records[i]["source_hashes"].o.end();++f)
                require(hash(v.read(f->first))==f->second.str(),"C7c LoadScreen DATA identity changed");
    }
    if (args.count("--m3") || play) m3LoadDiplomacy(lua);
    if (liveWorld) {  // C5t: EUI TechTree.lua:63 reads this option at chunk load; its TechButton clicks depend on it
        try { lua.effects["c5t_no_science_option"] = svRoot(lua, "local id=GameOptionTypes and GameOptionTypes.GAMEOPTION_NO_SCIENCE; return {id=id, is_option=id and Game.IsOption(id), pregame=id and PreGame.GetGameOption(id)}"); }
        catch (const std::exception &e) { lua.effects["c5t_no_science_option"] = e.what(); }
        writeText("client/out/c5t-no-science.json", lua.effects["c5t_no_science_option"].dump() + "\n");
    }
    writeText("client/out/m2-context-loads.json", ui.contextLoads.dump() + "\n");
    ui.initialize(ui.root);
    if (ui.leaderRoot) ui.initialize(ui.leaderRoot);
    c4lQueryCensus(lua,"after-context-initialization");
    diagnostics(ui, lua);
    require(!loadScreen || !loadScreen->luaFailed, "original LoadScreen chunk failed; see m2-calls.json");
    J boundary = J::object(); boundary["schema"] = "C4-init-boundary-1";
    boundary["stage"] = "paired chunks completed; SequenceGameInitComplete not delivered";
    boundary["core_attached"] = lua.coreHandle != NULL;
    const char *panels[] = {"TopPanel", "NotificationPanel", "UnitPanel"};
    for (int i = 0; i < 3; ++i) {
        J row = J::object(); std::string source = v.resolve(std::string(panels[i]) + ".lua");
        row["source"] = source; row["source_sha256"] = hash(v.read(source));
        row["chunks"] = J::array(); row["callback_executions"] = 0;
        for (size_t j = 0; j < lua.executed.a.size(); ++j) {
            const J &chunk = lua.executed[j];
            if (chunk["include"].boolean() || chunk["path"].str() != source) continue;
            row["chunks"].add(chunk);
            for (size_t k = 0; k < lua.calls.a.size(); ++k)
                if (lua.calls[k]["api"].str() == "Lua.callback" && lua.calls[k]["context"].str() == chunk["context"].str())
                    row["callback_executions"] = row["callback_executions"].num() + 1;
        }
        boundary["panels"][panels[i]] = row;
    }
    writeText("client/out/m2-init-boundary.json", boundary.dump() + "\n");
    if(play) {
        const J &generation=profile["private_generation"];
        require(generation.type==J::Number && generation.num()>=0 && generation.num()<256 &&
            generation.num()==floor(generation.num()),"PLAY startup archive generation required");
        std::string archive="client/out/play-startup-calls-generation"+generation.dump()+".json";
        requireOutputPath(archive);svDiskGate("PLAY startup call archive");
        require(CopyFileW(L"client/out/m2-calls.json",wide(archive).c_str(),TRUE)!=0,"fresh PLAY startup call archive required");
        c5wMemoryMark("play before startup call compaction",NULL,NULL,NULL);
        // Completed loader records are on disk; release only their payloads before init-event callbacks add more.
        c5wCompactStartupCalls(lua);
        c5wMemoryMark("play after startup call compaction",NULL,NULL,NULL);
    }
    if(loadScreen) {
        size_t begin=lua.calls.a.size();ui.setHide(loadScreen,false);
        for(size_t i=begin;i<lua.calls.a.size();++i) if(lua.calls[i]["api"].str()=="Lua.callback" && !lua.calls[i]["completed"].boolean()) {
            m4Error(lua,lua.calls[i]["diagnostic"].str());SvScene loading;
            m4Interact(ui,lua,*rendererOwner,loading,"screen-error");
            writeText("client/out/c7d-loadscreen.json",jsonFile("client/out/m4-ui.json").dump()+"\n");
            diagnostics(ui,lua);ui.destroy(ui.root);if(ui.tooltipContext) ui.destroy(ui.tooltipContext);return 2;
        }
    }
    lifecycle(lua, "Events.SequenceGameInitComplete");
    if(gameSurface.get()) gameSurface->finishUIInitialization(lua);
    if(loadScreen) {
        // Loading is the foreground view. Addins created during InGame init
        // must not intercept its visible Continue button from later siblings.
        auto &children=ui.root->children;
        auto position=std::find(children.begin(),children.end(),loadingView);
        require(position!=children.end(),"private LoadScreen lost its presentation parent");
        children.erase(position);children.push_back(loadingView);
        SvScene loading;
        try { m4Interact(ui,lua,*rendererOwner,loading,"continue"); }
        catch(...) {
            writeText("client/out/c7d-loadscreen.json",jsonFile("client/out/m4-ui.json").dump()+"\n");
            diagnostics(ui,lua);throw;
        }
        writeText("client/out/c7d-loadscreen.json",jsonFile("client/out/m4-ui.json").dump()+"\n");
        ui.setHide(loadScreen,true);
    } else lifecycle(lua, "Events.LoadScreenClose");
    c4lQueryCensus(lua,"before-initial-pump");
    lua.pumpCoreCallbacks(true);
    try { lua.pump(); } catch (const std::exception &e) { ui.issue("M2 event queue", e.what(), ui.root); }
    ui.layout(ui.root);
    c4lQueryCensus(lua,"after-initial-pump");
    diagnostics(ui, lua);
    if(args.count("--hud-legend")) {
        J &probe=lua.effects["c4m_legend_probe"];probe["scope"]="explicit source callback stimulus; UI-only, no colored world overlay or context-completion claim";probe["selection"]=7;
        try {
            Node *mini=NULL;for(auto it=lua.contexts.begin();it!=lua.contexts.end();++it) if(basename(it->first->source)=="minimappanel.xml") { require(mini==NULL,"unique MiniMapPanel context");mini=it->first; }
            require(mini!=NULL,"MiniMapPanel source environment unavailable");lua.providerState["sv"]["show_city_banners"]=false;
            lua.evaluate(ui.root,"ToggleStrategicView(); return nil");lua.pump();
            probe["rows"]=lua.evaluate(mini,"OnOverlaySelected(7); return GetOverlayLegend()");
            require(mini->controls.count("LegendFrame"),"source legend frame absent");probe["hidden"]=mini->controls["LegendFrame"]->hidden;probe["status"]="executed";
        } catch(const std::exception &e) { probe["status"]="NOT RUN";probe["error"]=e.what();ui.issue("C4m legend source callback",e.what(),ui.root); }
        ui.layout(ui.root);
    }
    if (liveWorld && !own3d) {
        // C5t: the player's strategic-view toggle (the --sv entry), before the resume; the second flag is the camera's.
        lua.providerState["sv"]["show_city_banners"] = liveCamera["show_city_banners"];
        lua.evaluate(ui.root, "ToggleStrategicView(); return nil");
        try { lua.pump(); } catch (const std::exception &e) { ui.issue("C5t view entry", e.what(), ui.root); }
        ui.layout(ui.root);
    }
    if (strategicView) {
        require(args.count("--sv-camera"), "restored C6 camera UNKNOWN; provide explicit --sv-camera diagnostic stimulus");
        J camera=profile["private_restore"]["strategic"]["camera"];
        if(camera.type!=J::Object) camera=jsonFile(args.find("--sv-camera")->second);
        require(camera["show_city_banners"].type==J::Bool,"explicit second strategic flag required; native producer UNKNOWN");
        lua.providerState["sv"]["show_city_banners"]=camera["show_city_banners"];
        lua.evaluate(ui.root,"ToggleStrategicView(); return nil");
        try { lua.pump(); } catch (const std::exception &e) { ui.issue("C6 view entry",e.what(),ui.root); }
        ui.layout(ui.root);
        scene.prepare(ui,strategic.plots,camera);
    }
    Renderer &renderer = *rendererOwner;
    if (args.count("--m3") || play) m3InstallProgress(lua, renderer);
    renderer.probe["world"] = "empty; screen HUD ownership filter; no world/backplate input";
    if (strategicView) renderer.probe["world"]=scene.report;
    if (surface.get()) {
        surface->prepare(renderer,args.find("--c6-surface-snapshot")->second,lua.providerState["c6k_height"],lua.providerState["world_anchor_3d_projection"]);
        renderer.probe["world"]=surface->report;
        lua.camera3d.connect(lua.providerState["world_anchor_3d_projection"],lua.providerState["world_basis"],lua.providerState["c6k_height"]);
    }
    renderer.probe["event_order"] = "own lifecycle candidate; native first-frame sequence NOT VERIFIED";
    renderer.probe["frames"] = J::array();
    double previous = seconds();
    for (int i = 0; i < (play ? 1 : 3); ++i) {
        if (!play) Sleep(600);
        double now = seconds();
        c4lQueryCensus(lua,"before-idle-"+J(i+1).dump());
        if(surface.get()) { surface->validate(lua);lua.camera3d.step(lua); }
        ui.tick(ui.root, now-previous); previous = now;
        lua.pumpCoreCallbacks(true);
        try { lua.pump(); } catch (const std::exception &e) { ui.issue("M2 event queue", e.what(), ui.root); }
        c4lQueryCensus(lua,"after-idle-"+J(i+1).dump());
        J world = c5tWorldUpdate(ui, lua);
        ui.layout(ui.root);
        renderer.begin();
        if(own3d) c5tWorldDraw(renderer);else scene.draw(renderer);
        if (surface.get()) surface->draw(renderer,lua);
        ui.draw(renderer, ui.root);
        if (play) { renderer.present(); continue; }  // C5z: no frames, manifests or render reports in the owner's game
        std::string controls=m2DrawManifest(ui).dump()+"\n",controlsPath="client/out/m2-controls-frame-"+J(i+1).dump()+".json";
        writeText("client/out/m2-draw-ownership.json",controls);writeText(controlsPath,controls);
        std::string path = std::string(strategicView ? "client/out/sv-frame-" : "client/out/m2-frame-") + J(i+1).dump() + ".png";
        renderer.screenshot(path); renderer.present();
        J frame = J::object(); frame["path"] = path; frame["sha256"] = hash(readFile(path)); frame["qpc_seconds"] = now;
        frame["utc"] = m3Utc(); if (args.count("--m3")) frame["end_turn_text"] = m3EndTurnText(lua);
        frame["controls_path"]=controlsPath;frame["controls_sha256"]=hash(readFile(controlsPath));
        if (world.type != J::Null) { frame["world"] = world; frame["banners_drawn"] = c5tBannersDrawn(ui); }
        renderer.probe["frames"].add(frame);
        writeText("client/out/m2-render.json", renderer.probe.dump() + "\n");
        if (strategicView) writeText("client/out/sv-render.json",renderer.probe.dump()+"\n");
    }
    if(args.count("--c6-focus-check")) {
        c4lQueryCensus(lua,"before-focus");
        try { c6FocusCheck(ui,lua,renderer,*surface); }
        catch(...) { c4lQueryCensus(lua,"focus-error");diagnostics(ui,lua);throw; }
        c4lQueryCensus(lua,"after-focus");
    }
    diagnostics(ui, lua);
    if (args.count("--m3")) {
        require(!strategicView && args.count("--m2-resume"), "M3 requires an original-UI interactive resume");
        J resume = J::object(); resume["schema"] = "C5b-original-controls-1";
        resume["phase"] = "L128 loader resume, outside the five human actions";
        resume["actions_completed"] = 0; resume["attempts"] = J::array();
        resume["frames"]["L128"] = renderer.probe["frames"].a.back();
        resume["scripted_resume_choices_not_submitted"] = profile["sv_resume_choices"];
        resume["real_game_reference"] = "NOT RUN";
        // CL12: for this Post-turn save the load scheduler itself continues the ended
        // human turn right after load; no input message is posted before the first decision.
        lua.providerState["command_origin"] = "C5h load scheduler: CL12 post-load continuation, no posted input";
        resume["scheduler"] = "CL12 post-load continuation contract"; resume["scheduled_utc"] = m3Utc();
        try {
            lua.coreCommand("end_turn", -1, -1, -1, "-");
            resume["status"] = "PASS";
        } catch (const std::exception &e) { resume["status"] = "BLOCKED"; resume["reason"] = e.what(); }
        lua.providerState.o.erase("command_origin"); resume["returned_utc"] = m3Utc();
        resume["turn_end_routing"] = lua.effects["c5h_turn_end"]; resume["end_turn_text_after"] = m3EndTurnText(lua);
        resume["commands"] = lua.effects["cl5_commands"];
        resume["raw_core_events"] = J::array(); resume["raw_ui_callbacks"] = J::array();
        const char *drains[] = {"civ5core_drain_events", "civ5core_ui_drain_callbacks"};
        const char *streams[] = {"raw_core_events", "raw_ui_callbacks"};
        // Rows deferred from AI frames precede the still-queued ones in the same raw record.
        for (size_t i = 0; i < lua.effects["cl4_deferred_callbacks"].a.size(); ++i) resume["raw_ui_callbacks"].add(lua.effects["cl4_deferred_callbacks"][i]);
        lua.effects["cl4_deferred_callbacks"] = J::array();
        for (int stream = 0; stream < 2 && lua.coreFailure.empty(); ++stream) {
            typedef const char *(__cdecl *Drain)(civ5core_handle);
            Drain drain = (Drain)GetProcAddress(GetModuleHandleA("civ5core64.dll"), drains[stream]);
            require(drain != NULL, "M3 raw drain export missing");
            for (;;) {
                const char *raw = drain(core.handle); require(raw != NULL, "M3 raw callback drain failed");
                J records = parseJson(std::string(raw)); require(records.type == J::Array, "M3 raw callback array");
                if (records.a.empty()) break;
                for (size_t i = 0; i < records.a.size(); ++i) resume[streams[stream]].add(records[i]);
            }
        }
        resume["delivery"] = "Raw streams kept separate; no invented cross-buffer order or synchronous GameEvents replay";
        writeText("client/out/m3-resume.json", resume.dump()+"\n");
        if (resume["status"].str() != "PASS" && !lua.providerState["m3_pending"].boolean()) {
            resume["original_popup"] = "NOT RUN: C5B-RESUME-UI / G12; attached-client synchronous script and pending-popup delivery are not connected by the pinned CL6 ABI";
            resume["R129"] = "NOT RUN"; resume["H130"] = "NOT RUN";
            writeText("client/out/m3-ui-run.json", resume.dump()+"\n");
            diagnostics(ui, lua);
            return 2; // Close attached Lua before cancelling the native continuation; no idle-only hide callbacks.
        }
        if (!lua.providerState["m3_pending"].boolean()) { lua.refreshCoreUI(); lua.pumpCoreCallbacks(true); lua.pump(); }
        m3Interact(ui, lua, renderer); diagnostics(ui, lua);
        // C5t: a map click (select) and a map right-click (move) on the reached idle turn, before any save.
        const char *mapClick = getenv("CIV5_C5T_MAPCLICK");
        if (liveWorld && (!mapClick || std::string(mapClick) != "0") && !lua.providerState["m3_pending"].boolean() && lua.coreFailure.empty()) {
            lua.refreshCoreUI(); lua.pumpCoreCallbacks(true); lua.pump(); ui.tick(ui.root, 0); lua.pump();
            lua.effects["c5t_map_click"] = c5tMapClick(ui, lua, renderer); diagnostics(ui, lua);
        }
        // C5v stage 3: camera controls and unit hot keys on the reached idle turn (opt-in; before any save).
        const char *stage3 = getenv("CIV5_C5V_STAGE3");
        if (liveWorld && stage3 && std::string(stage3) == "1" && !lua.providerState["m3_pending"].boolean() && lua.coreFailure.empty()) {
            lua.refreshCoreUI(); lua.pumpCoreCallbacks(true); lua.pump(); ui.tick(ui.root, 0); lua.pump();
            lua.effects["c5v_stage3"] = c5vStage3(ui, lua, renderer); diagnostics(ui, lua);
        }
        // C5q: save at the last reached M4 turn through the original GameMenu/SaveMenu (C7d private providers).
        if (getenv("CIV5_C5Q_SAVE") && !lua.providerState["m3_pending"].boolean() && lua.coreFailure.empty()) {
            lua.providerState["m4_view"]["enabled"] = strategicView;  // the checkpoint records the HUD view, as the --m4 path does
            // C5r: one idle frame first (as every M4 step starts), so a turn reached by the last answer is drawn (TopPanel T132, not T131).
            lua.refreshCoreUI(); lua.pumpCoreCallbacks(true); lua.pump(); ui.tick(ui.root, 0); lua.pump();
            m4Interact(ui, lua, renderer, scene, "m3-save");
        }
        if (lua.providerState["m3_pending"].boolean() || !lua.coreFailure.empty()) return 2;
    } else if (args.count("--m4")) {
        lua.providerState["m4_view"]["enabled"] = strategicView;
        if (args.count("--sv-camera")) lua.providerState["m4_view"]["camera"] = profile["private_restore"]["strategic"]["camera"].type==J::Object ?
            profile["private_restore"]["strategic"]["camera"] : jsonFile(args.find("--sv-camera")->second);
        m4HumanReturn(lua);
        try { m4Interact(ui, lua, renderer, scene, args.find("--m4")->second); }
        catch(...) { diagnostics(ui,lua);throw; }
        diagnostics(ui, lua);
    } else if (strategic.active()) {
        strategic.verifyReadOnly();
        svInteract(args,ui,lua,strategic,scene,renderer);
        strategic.verifyReadOnly();
    }
    if (args.count("--m4") && lua.providerState["m4_load_request"].type==J::Object) {
        // Clear the whole queue before any shutdown callback; never promote another old context.
        ui.popups.clear();ui.modals.clear();ui.pendingModalRemoval.clear();ui.focus=NULL;
    }
    ui.destroy(ui.root);
    if (ui.leaderRoot) ui.destroy(ui.leaderRoot);
    if (ui.tooltipContext) ui.destroy(ui.tooltipContext);
    if (args.count("--m4")) m4PrepareReload(lua);
    return ui.missing.a.empty() && (!args.count("--m3") || lua.effects["m3_status"].str() == "PASS") ? 0 : 2;
}
}
