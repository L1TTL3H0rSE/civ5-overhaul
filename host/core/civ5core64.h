#ifndef CIV5CORE64_H
#define CIV5CORE64_H
#include <stdint.h>
#ifdef CIV5_CORE_EXPORTS
#define CIV5CORE_API __declspec(dllexport)
#else
#define CIV5CORE_API __declspec(dllimport)
#endif
#ifdef __cplusplus
extern "C" {
#endif
typedef struct lua_State lua_State;
typedef uint64_t civ5core_handle;
typedef struct civ5core_options {
    uint32_t size;
    const char* output_directory;
    const char* mods_registry;
} civ5core_options;
/* One live core, owner thread only. Paths use the host's Windows ANSI encoding.
 * game_directory contains the private x64 DLL bundle; databases must be copies.
 * Caller creates Lua with shared r1_lua.dll and must lua_close it BEFORE close.
 * close refuses while its attached state is alive; closed handles never rebind.
 * Zero is failure. last_error remains valid until the next ABI call.
 * CL13: open and load_save refuse below 4096 MB free system commit (decision 113);
 * each check is appended to CIV5_ENGINE_MEMORY_LOG when that variable names a file.
 */
CIV5CORE_API civ5core_handle civ5core_open(const char* game_directory,
    const char* gameplay_db_copy, const char* text_db_copy, const civ5core_options* options);
CIV5CORE_API int civ5core_load_save(civ5core_handle handle, const char* save_copy);
/* CL9 opt-in profile service. Once per generation, after open and before load.
 * Reads [TutorialSettings] TutorialLevel from the caller's read-only copy.
 * Missing/duplicate/noninteger settings fail; no implicit owner-profile access.
 * Game.GetTutorialLevel returns that int32. Existing unconfigured behavior stays.
 */
CIV5CORE_API int civ5core_set_tutorial_settings(civ5core_handle handle, const char* settings_copy);
/* Per generation, default 0. Owner thread, before initialization/load, enabled 0/1 only.
 * 1 defers only idle notification audits; commands and decision publications get
 * fresh full checkpoints. Refusal returns 0/last_error without changing the policy.
 */
CIV5CORE_API int civ5core_set_ui_idle_audit_deferred(civ5core_handle handle, int enabled);
CIV5CORE_API int civ5core_lua_attach(civ5core_handle handle, lua_State* caller_state);
CIV5CORE_API const char* civ5core_last_error(void);
CIV5CORE_API int civ5core_close(civ5core_handle handle);
/* CL3 additive API. JSON pointers are borrowed until the next JSON-returning call.
 * NULL means an ABI failure (last_error); a command refusal is status:"rejected".
 * Requests use the existing host wire: 1 ID TURN human_active PLAYER UNIT TYPE X Y SYMBOL.
 * IDs start at 1 and advance after each accepted envelope, including a refusal.
 * Snapshot/audit files remain private diagnostics, never player-visible input.
 */
CIV5CORE_API const char* civ5core_observe(civ5core_handle handle);
CIV5CORE_API const char* civ5core_legal_commands(civ5core_handle handle);
CIV5CORE_API const char* civ5core_submit(civ5core_handle handle, const char* request);
/* A cooperative timeout, checked between native frames (one Update is not preempted).
 * The callback runs synchronously on the opening thread; drain_events may reenter.
 * status:"pending" includes the normal reply envelope plus legal command choices.
 * During that callback only, observe, legal_commands and submit may also reenter;
 * submit accepts an observed diplomacy_choice or native-validated pending deal edit,
 * using the next request ID. Trade acceptance can leave a refused offer pending.
 * The callback must obtain an explicit player choice and submit it before returning.
 * A missing callback/choice fails closed as status:"error"; no answer is invented.
 * A final turn reply uses the latest ID, including any nested diplomacy requests.
 * It receives borrowed JSON valid only for that callback. NULL callback is allowed.
 * Timeout range is 1..90000 ms, including callback time once the callback returns.
 * Callbacks and native frames cannot be preempted; the caller must bound its own waits.
 * Incomplete turns fail closed; close the core. Do not throw across the callback ABI.
 */
typedef void (*civ5core_progress_callback)(void* user, const char* progress_json);
CIV5CORE_API const char* civ5core_end_turn(civ5core_handle handle, uint32_t timeout_ms,
    civ5core_progress_callback progress, void* user);
/* Writes save v2 at a healthy human checkpoint, never overwrites an existing file.
 * Keep the matching bundle, original DB copies and mods registry for a fresh-core load.
 */
CIV5CORE_API int civ5core_save(civ5core_handle handle, const char* new_save_path);
/* At most 4096 ordered native records per pull; [] means empty. Safe in progress callbacks.
 * Copy immediately; close discards undrained events. No caller Lua code runs during capture.
 */
CIV5CORE_API const char* civ5core_drain_events(civ5core_handle handle);

/* CL4: opt-in core -> client Lua object bridges. Existing attach is unchanged.
 * All calls use the opening thread and the attached root (or its coroutines).
 * push returns 1 and adds one native value; 0 leaves the stack unchanged and
 * sets last_error. The DLL owns the object; Lua must close before the core.
 * Scratch storage is allocated by the DLL on first access and retained until
 * close. Its contents are live, including subsequent native SetScratchDeal.
 * install adds only documented methods to the existing UI table at the root.
 */
CIV5CORE_API int civ5core_lua_push_scratch_deal(civ5core_handle handle, lua_State* state);
CIV5CORE_API int civ5core_lua_install_ui(civ5core_handle handle, lua_State* root);
/* Borrowed JSON, as for CL3. Reads the actual adapter/DLL getters. */
CIV5CORE_API const char* civ5core_ui_read(civ5core_handle handle);
/* Native selection objects: nil is a successful push when no object exists.
 * Head-unit filters delayed death; selected-unit ID in ui_read does not.
 * Unit/city/plot values are borrowed, so reacquire after a core mutation.
 */
CIV5CORE_API int civ5core_lua_push_head_unit(civ5core_handle handle, lua_State* state);
CIV5CORE_API int civ5core_lua_push_head_city(civ5core_handle handle, lua_State* state);
CIV5CORE_API int civ5core_lua_push_selection_plot(civ5core_handle handle, lua_State* state);
/* These change only adapter selection/input, never perform a player action.
 * Unit selection reuses the host's single-unit replacement path. (-1,-1)
 * clears; nonempty selections must belong to the active human. Commands,
 * cycling/grouping and city selection with production effects require player_v1.
 */
CIV5CORE_API int civ5core_ui_select_unit(civ5core_handle handle, int player, int unit);
CIV5CORE_API int civ5core_ui_select_city(civ5core_handle handle, int player, int city);
/* CL18: one native frame of the exe's selection-cycle counter (ui.setCycleSelectionCounter /
 * changeCycleSelectionCounter in the callback stream). Idle only. Decrements a positive counter; the frame
 * that reaches 0 runs the DLL's UpdateSelectionList with the user's AutoUnitCycle option (0 or 1).
 * Returns {"counter_before","counter_after","update_selection_list","auto_unit_cycle","head_unit"}.
 * CL19, only after civ5core_ui_enable_c5p_stream: the C5P-SELECT-02 gates (focus, city screen, diplomacy/popup,
 * PLACE_UNIT, city selection, setNoSelectionListCycle) and UpdateTestEndTurn when the counter is <= 0; adds
 * "blocked" and "update_test_end_turn". */
CIV5CORE_API const char* civ5core_ui_cycle_frame(civ5core_handle handle, int auto_unit_cycle);
/* CL19 (additive): opt in to the exe UI internals of C5p (client/spec/c5p-event-producers.md). The callback stream then
 * also carries their nested records: updateCityScreen/makeInterfaceDirty/setInterfaceMode/selection setDirty bits,
 * CL19.InterfaceModeChanged(old,new) on a change, CL19.UnitSelectionCleared for a non-empty list, and the selection's
 * setNoSelectionListCycle/setCycleSelectionCounter. Idle or the returned choice; once per core (later calls no-op). */
CIV5CORE_API int civ5core_ui_enable_c5p_stream(civ5core_handle handle);
/* CL19: the exe's per-frame dirty flush on the engine's live dirty set (C5P-DIRTY-01/03). Order 31,18,21,22,19,8,11,13,24,
 * 32,33,34,35,36; one event per set bit; 18 suppresses 21; 31/33 native; 12 never; turn change drops the rest.
 * A set SelectionCamera bit (0) on the active player's turn is cleared as the exe's lookAtSelectionPlot(false).
 * Returns {"paused","turn","turn_changed","look_at_selection_plot","events":[{"bit","event"}],"native","suppressed","dropped"}. */
CIV5CORE_API const char* civ5core_ui_flush_dirty(civ5core_handle handle);
CIV5CORE_API int civ5core_ui_select_plot(civ5core_handle handle, int x, int y);
/* Own PLAY preview: copied SDK {x,y,turn} rows; signed/precise turn encoding is unchanged.
 * Only the active human's head, its visible source and a visible adjacent legal move
 * are supported. Detours and other targets clear the preview with []; NULL is error.
 * Reads only: no mission, selection change or cached unit path is written. */
CIV5CORE_API const char* civ5core_ui_pathfinder_updates(civ5core_handle handle, int x, int y);
typedef struct civ5core_ui_input {
    uint32_t size;
    int32_t interface_mode, interface_mode_value;
    int32_t focused, focused_widget, popup_up, city_screen_up;
    int32_t alt, shift, ctrl;
} civ5core_ui_input;
/* Atomic validated input snapshot; booleans must be 0/1. Not save-file state. */
CIV5CORE_API int civ5core_ui_set_input(civ5core_handle handle, const civ5core_ui_input* input);
/* Separate ordered copy of UI/engine callbacks; does not consume CL3 events.
 * Payload fields/strings are copied. Up to 4096 records; drain until [].
 * notifications is the active player's native callback cache, not save history.
 * Rebroadcast only schedules; update runs native notification expiry/broadcast,
 * takes a fresh audit boundary by default, and never advances the game turn.
 * With ui_idle_audit_deferred=1, retains the last completed audit boundary instead;
 * native Update, failures, callback delivery and native_updates are unchanged.
 */
CIV5CORE_API const char* civ5core_ui_drain_callbacks(civ5core_handle handle);
CIV5CORE_API const char* civ5core_ui_notifications(civ5core_handle handle);
CIV5CORE_API int civ5core_ui_rebroadcast_notifications(civ5core_handle handle);
CIV5CORE_API int civ5core_ui_update_notifications(civ5core_handle handle);
/* -1 = error, 0/1 = exact DLL MayUserDismiss result, no dismissal performed. */
CIV5CORE_API int civ5core_notification_can_dismiss(civ5core_handle handle, int lookup_id);
/* 7 copied Lua scalar results in NotificationAdded order, or 0/error and no
 * stack change for an absent current callback record. X/Y remain metadata.
 */
CIV5CORE_API int civ5core_lua_push_notification(civ5core_handle handle, lua_State* state, int lookup_id);
/* Queues a renderer request; returns metadata/status pending_renderer, never a
 * successful texture broadcast. Map cells are not texture pixels or padding.
 */
CIV5CORE_API const char* civ5core_ui_request_minimap(civ5core_handle handle);
/* Execute the DLL's InitLuaFramework on a coroutine of the attached CLIENT root.
 * Caller first provides plain Threads and IncludeFileList tables (with the
 * actual VPUI_core.lua import), and opens standard Lua libraries. Call before
 * building context environments; repeat success is idempotent. 1 means the
 * native registration ran, NOT that VPUI_loader was found or loaded. Client
 * context creation/LoadNewContext stays client-owned, including real failures.
 * Internal synchronous GameEvents ownership is unchanged by this API.
 */
CIV5CORE_API int civ5core_lua_init_framework(civ5core_handle handle, lua_State* root);
/* CL5 opt-in turn continuation. Same owner OS thread throughout; no worker.
 * Returns pending_decision with immutable copied legal/dialog/deal JSON, or the
 * normal final command reply. Answer using submit, then call again to resume.
 * timeout bounds engine execution (1..90000 ms), excluding time returned to UI.
 * A suspended turn keeps its timeout. Observe/legal/events/submit remain usable;
 * During diplomacy only its answers may mutate state; save is refused. A mandatory
 * human checkpoint permits its choices and save v2. Close cancels/unwinds the turn.
 * The existing synchronous end_turn and scripted callback contract are unchanged.
 */
CIV5CORE_API const char* civ5core_end_turn_interactive(civ5core_handle handle, uint32_t timeout_ms);
/* Read-only copied state for reload/UI reconstruction; safe while waiting for a
 * decision. Runtime clocks are separate and are not persistence equality fields. */
CIV5CORE_API const char* civ5core_ui_state(civ5core_handle handle);
CIV5CORE_API const char* civ5core_turn_timer(civ5core_handle handle);
/* CL6 opt-in loaded-session PreGame reads. Install on the attached idle root.
 * Existing PreGame table identity/unrelated fields are retained. Option misses
 * return zero Lua results; missing base interfaces are errors. JSON is copied
 * native state in slot/provider order, not a reconstructed client lobby.
 * CL10 admits exactly GetCivilization/GetCivilizationColor/
 * GetCivilizationShortDescription/GetGameSpeed/GetLeaderName/IsInternetGame/
 * IsMultiplayerGame/IsVictory in the installed pending/progress windows.
 * Other PreGame methods and the aggregate civ5core_pregame remain idle-only.
 */
CIV5CORE_API int civ5core_lua_install_pregame(civ5core_handle handle, lua_State* root);
CIV5CORE_API const char* civ5core_pregame(civ5core_handle handle);
/* Provider-index order, skipping NULL infos without renumbering their IDs.
 * Push adds one dense 1-based array; native index/ID are explicit row fields.
 */
CIV5CORE_API const char* civ5core_unit_combat_infos(civ5core_handle handle);
CIV5CORE_API int civ5core_lua_push_unit_combat_infos(civ5core_handle handle, lua_State* state);
/* Actual loaded ArtDefine rows with SQL rowid provenance. Native renderer
 * registry indices/order are unavailable in the open DLL, explicitly null;
 * this diagnostic MUST NOT be installed as ArtInfo/framework completion.
 */
CIV5CORE_API const char* civ5core_art_data(civ5core_handle handle);
/* Exact supplied engine mod registry, including versions/names/input order.
 * It is not the nine-mod UI activation/VFS registry: entry points and include
 * winners are null until that session provider exists (CL6-03).
 */
CIV5CORE_API const char* civ5core_mod_registry(civ5core_handle handle);
/* CL6 opt-in HUD state: city-screen native blocking/timer semaphore and a
 * separate popup semaphore. Install after CL4 UI, before contexts/input.
 * Existing CL4 set_input remains a raw adapter snapshot; do not mix its city/
 * popup flags with these transitions. City result: 1 accepted (also unchanged),
 * 2 native-blocked, 0 error. Unblocked calls always queue ui.updateCityScreen;
 * transitions additionally queue CL6.CityScreenChanged. No rendering is implied.
 */
CIV5CORE_API int civ5core_lua_install_hud_ui(civ5core_handle handle, lua_State* root);
CIV5CORE_API int civ5core_ui_set_city_screen(civ5core_handle handle, int up);
CIV5CORE_API const char* civ5core_hud_ui(civ5core_handle handle);
/* CL7 owned player action state. Borrowed JSON; owner thread, healthy loaded
 * core, including a returned pending decision. Does not consume command IDs.
 * Readback includes citizens/purchases, unit religion, own routes and spies.
 */
CIV5CORE_API const char* civ5core_player_state(civ5core_handle handle);
/* CL7 loaded en_US formatter. Types: 0 int32, 1 int64, 2 float, 3 double,
 * 4 UTF-8 text/text key. At most 32 arguments; form is a 1-based string form.
 * Returns borrowed UTF-8 (not JSON), NULL plus last_error for invalid arguments.
 * Unsupported grammar retains the native explicit exit-78 policy.
 */
typedef struct civ5core_text_argument {
    uint32_t type;
    int64_t integer;
    double decimal;
    const char* text;
} civ5core_text_argument;
CIV5CORE_API const char* civ5core_localize(civ5core_handle handle,const char* key,
    const civ5core_text_argument* arguments,uint32_t count,int form);
/* CL8 opt-in, install immediately after CL4 on the root before caching bindings.
 * Native functions keep idle behavior; while interactive diplomacy is suspended
 * only the explicit read list and shared-boundary answers are admitted.
 * CL12 callback_reads adds GetEspionageSpies for the current message recipient
 * and the audited NotificationPanel continuation (see pending_lua_operations).
 * State-12 callbacks may ClearItems on the actual UI scratch deal outside a
 * response transaction (zero serialized bytes; not a gameplay deal mutation).
 * State-4 callbacks may initialize only that scratch deal's From/To participants
 * to the current recipient/speaker. No gameplay proposal is modified.
 * A dispatcher callback receives the original five AILeaderMessage arguments.
 * Dispatch returns 1 delivered, 0 no new message, -1 error; it preserves the stack.
 * The callback index refers to a function on this state's stack (not a registry ref).
 */
CIV5CORE_API int civ5core_lua_install_pending(civ5core_handle handle, lua_State* root);
CIV5CORE_API int civ5core_lua_dispatch_pending(civ5core_handle handle, lua_State* state, int callback_index);
// Execute an original button handler atomically: one staged player_v1 answer on success.
// In this call, scratch ClearItems remains state-4 offer-refusal preparation only.
// CL13: UI.HasMadeProposal(recipient) and UI.IsAIRequestingConcessions() are readable inside it
// ("response_reads"); after a staged ClearItems, non-Deal reads that do not pass the scratch deal remain.
// CL14: the staged ClearItems clears the scratch deal at the original point (before DequeuePopup);
// pure reads of the cleared deal (receiver or argument) are admitted and a refused response
// restores the scratch deal from a backup copy. Mutations and second answers stay refused.
CIV5CORE_API int civ5core_lua_pending_response(civ5core_handle handle, lua_State* state, int callback_index);
CIV5CORE_API const char* civ5core_pending_lua_operations(civ5core_handle handle);
/* Connect the client's existing C4l GameEvents namespace to native synchronous
 * dispatch. Its methods return ONE aggregate (nil means no handlers).
 * Hook initializes false; tests preserve unhandled outputs; accumulators ADD to
 * the incoming seed. Connect/disconnect are idle-only and do not replace the
 * client's namespace/listeners. Lua close disconnects before native teardown.
 */
CIV5CORE_API int civ5core_lua_connect_gameevents(civ5core_handle handle,lua_State* root);
CIV5CORE_API int civ5core_lua_disconnect_gameevents(civ5core_handle handle);
/* Opt-in attached Lua callback between interactive-turn native frames. Receives
 * one immutable progress JSON string. Set a function stack index, or nil to
 * disable, while idle. Read-only CL8 native queries are admitted; all commands
 * and ordinary CL4 operations remain refused. Each callback has a deterministic
 * 100000-instruction budget, and errors are copied as CL8.AIProgressError events.
 * Human decision waits invoke no progress callback and retain CL5's no-deadline rule.
 */
CIV5CORE_API int civ5core_lua_set_ai_progress(civ5core_handle handle,lua_State* root,int callback_index);
/* CL20 (C5o Q4, C4-STATE-08): the native core-busy predicate for the attached client: 1 inside an AI-progress
 * callback (the AI turns run), 0 at every other call, -1 on error. Admitted in every client window. The optional
 * Lua installer sets the global IsGameCoreBusy() on the attached root to the same predicate (replacing a client one).
 */
CIV5CORE_API int civ5core_ui_core_busy(civ5core_handle handle);
CIV5CORE_API int civ5core_lua_install_core_busy(civ5core_handle handle,lua_State* root);
/* Install native loaded-language Locale.ConvertTextKey, ToNumber, ToUpper and
 * ToLower on the attached root's existing table (or create it). Other entries survive.
 * ToNumber accepts the common #/0/comma/decimal grammar, including "#,##0";
 * unsupported patterns and nonfinite values produce Lua errors. These are
 * explicitly read-only operations in CL8 pending/progress/hook windows.
 * CL10 missing positional arguments return one empty string plus a diagnostic.
 * CL11 case conversion resolves text keys first, then uses generated Unicode
 * 5.1.0 full-string mappings through UTF-16, without normalization. The loaded
 * formatter locale is en_US; general dictionary/locale switching is not supplied.
 * Malformed UTF-8, embedded Lua NUL and over-limit results refuse. The same
 * upper/lower modes extend civ5core_localize and native String formatting;
 * existing modes and CL10 missing-argument handling keep their meanings.
 */
CIV5CORE_API int civ5core_lua_install_locale(civ5core_handle handle,lua_State* root);
/* CL10 idle-only Modding.AnyActivatedModsContainPropertyValue. Supply a private
 * Mods/ModProperties database copy whose activated ID/version pairs include the
 * loaded core registry; UI-only activated mods also participate in the query.
 * Opens read-only; preserves other entries in the Modding table.
 * No implicit owner database, activation inference, or client installation.
 */
CIV5CORE_API int civ5core_lua_install_mod_properties(civ5core_handle handle,lua_State* root,const char* database);
/* Shared player_v1 city_select: owned plot, native production prompt when empty,
 * selected city/plot and city-screen timer semaphore. Requires idle or returned
 * mandatory human choice, never pending diplomacy. JSON is the command reply.
 * Existing civ5core_ui_select_city remains a selection-only CL4 operation.
 */
CIV5CORE_API const char* civ5core_ui_select_city_at_plot(civ5core_handle handle,int x,int y);
CIV5CORE_API int civ5core_lua_install_city_select(civ5core_handle handle,lua_State* root);
/* CL9: expose an already-loaded native mandatory blocker without advancing a
 * turn or consuming a sequence. Resume via end_turn_interactive(handle,90000).
 * Useful after import/reload; refuses when no mandatory blocker is present.
 */
CIV5CORE_API const char* civ5core_begin_mandatory_choice(civ5core_handle handle);
/* Install after CL8 pending + CL6 HUD UI, before contexts cache native bindings.
 * Explicit mandatory reads and original answer calls only. Answers require the
 * response below; each original answer call stages exactly one player_v1 tuple.
 * Callback returns are ignored. Handler errors submit nothing. Otherwise calls
 * submit in order, stopping on the first refusal (no rollback of accepted calls).
 * NULL = handler/ABI error; otherwise last command JSON plus choice_commands and
 * unsubmitted count. No raw mutation is invoked. Refresh after any refusal.
 */
CIV5CORE_API int civ5core_lua_install_choices(civ5core_handle handle,lua_State* root);
CIV5CORE_API const char* civ5core_lua_choice_response(civ5core_handle handle,lua_State* state,int callback_index);
CIV5CORE_API const char* civ5core_choice_lua_operations(civ5core_handle handle);
/* CL9 private persistence. Absolute local-drive paths use lossless Windows ANSI;
 * private-root ancestors must exist and be ordinary directories. Outputs must be
 * inside that root and new, including .pending/.tmp/.metadata/.journals companions. No implicit
 * owner folders, overwrite, deletion, cloud or map-preview service.
 * save_private: healthy active human, idle or mandatory choice; v2 and hash-bound
 * metadata, borrowed JSON or NULL/error. A publication failure retains new files.
 * read_save_header: header/file-integrity only, no native load or decompression.
 * import_save_copy: original layout-8 source copied verbatim into the private root.
 */
CIV5CORE_API const char* civ5core_save_private(civ5core_handle handle,const char* private_root,const char* path);
CIV5CORE_API const char* civ5core_read_save_header(const char* private_root,const char* path);
CIV5CORE_API const char* civ5core_import_save_copy(const char* private_root,const char* source,const char* path);
/* Fresh generation only, before Lua attachment. Restore hash-bound gameplay
 * journal companions; preserve new native-load diagnostics as .jsonl.load files.
 * The original load_save remains unchanged and does not consume companions.
 */
CIV5CORE_API int civ5core_load_private(civ5core_handle handle,const char* private_root,const char* path);
/* Prevalidate header/current identities and fresh database/registry hashes while
 * the old game remains healthy. Native compressed payload validation still occurs
 * at the new load. Never rewrite a producer identity to cross core/EXE boundaries.
 */
CIV5CORE_API int civ5core_validate_reload(civ5core_handle handle,const char* private_root,const char* path,
    const char* database,const char* localization,const char* mods_registry);
/* Enable once before load. Take only at a saving-permitted human boundary. Each
 * native AutoSave(initial,postTurn) request retains its original turn/player and
 * sequence; client chooses cadence/retention. This service never writes a save.
 */
CIV5CORE_API int civ5core_enable_autosave_requests(civ5core_handle handle);
CIV5CORE_API const char* civ5core_take_autosave_requests(civ5core_handle handle);
/* Disconnect GameEvents, pending response/leader state, AI progress, city input
 * and Locale in that order. Then only lua_close and core close remain usable.
 * Caller closes contexts first, calls this at a healthy human boundary, closes
 * Lua/core, creates fresh DB copies, opens/loads a fresh generation and attaches a
 * fresh Lua root. Failure after this preparation cannot resume the old game.
 */
CIV5CORE_API const char* civ5core_lua_prepare_reload(civ5core_handle handle,lua_State* root);
/* Optional CIV5_R7_PERF=1 wall-time attribution; healthy idle calls only. Returns
 * counters before optionally resetting them. Instrumented times include timer cost.
 * Scopes never span a fiber yield; self times are exclusive of nested scopes.
 * CIV5_CL9_FAST_JOURNAL=1 caches SUMMARY at generation open, reset at close.
 * Without that opt-in the historical dynamic environment semantics are unchanged.
 */
CIV5CORE_API const char* civ5core_performance(civ5core_handle handle,int reset);
/* CL16 (additive): Events.GameplaySetActivePlayer(iActivePlayer, iPrevActivePlayer) for the loaded save,
 * {"event","args":[active,previous],...}. Previous is the pregame active player before the save was read
 * (NO_PLAYER -1 for a fresh core). The DLL publishes it only from CvGame::setActivePlayer when the player
 * changes and graphics are initialized; the original first-load producer is exe-internal (not established).
 * Interim contract: deliver it once after the contexts are created at load, before the initial
 * notification rebroadcast. Healthy idle read; changes nothing.
 */
CIV5CORE_API const char* civ5core_load_active_player(civ5core_handle handle);
#ifdef __cplusplus
}
#endif
#endif
