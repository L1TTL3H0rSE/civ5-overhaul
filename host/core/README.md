# CL3 in-process gamecore integration

The additive attached-client extensions are documented in [CL8](#cl8), [CL9](#cl9), [CL10](#cl10), [CL11](#cl11) and [CL12](#cl12).

`civ5core64.dll` runs the existing x64 host adapters and VP gamecore inside the
caller's process. The public C ABI is [civ5core64.h](civ5core64.h). It supports one
live core and one attached caller Lua state. All ABI calls, Lua binding calls,
and Lua destruction belong on the OS thread that opened the core. Passing work
to another thread while a core is live is unsupported; reopening on a different
thread after close is **NOT RUN**.

| Function | Contract |
|---|---|
| `civ5core_open(game_directory, gameplay_db_copy, text_db_copy, options)` | Returns a nonzero opaque numeric handle; zero means failure. Opens the private DLL bundle and database copies. |
| `civ5core_load_save(handle, save_copy)` | Initializes the core, loads the copy with the R11 post-load recipe, and validates it. Returns 1 on success, 0 on failure. One load per core; close after a failed load. |
| `civ5core_lua_attach(handle, caller_state)` | Registers VP's real `Game`, `Players`, `Teams`, `Map`, enums and other native libraries after loading. Returns 1/0. Repeating a successful attach to the same live state is allowed; a second independent state is refused. |
| `civ5core_last_error()` | Returns a borrowed error string. Copy it before the next ABI call, including cleanup. |
| `civ5core_close(handle)` | Returns 1/0. Refuses while an attached caller state is alive. After successful close, old numeric handles are invalid and cannot attach to a new state. A subsequent open has a new generation. |

Set `options.size = sizeof(civ5core_options)`. `output_directory` must already
exist and should be a fresh private run directory: it receives logs, journals,
and the engine's saved-game database. `mods_registry` is an optional path to a
private JSON registry; supply the matching saved mod/DLC registry for R11 command
and turn work. Paths use Windows ANSI encoding. Database files must be writable
copies, and saves must be copies under this worktree's ignored `host/work/`.
Hash save inputs before and after execution. The ABI does not create or identify
safe copies for the caller.

The default 43-civ build writes its bundle to `host/out/x64-43/`: keep
`civ5core64.dll`, `CvGameCore_Expansion2.dll`, `r1_lua.dll`, `r1_sqlite.dll`,
`zlib1.dll`, and the matching VC90 runtime/manifest dependencies together in the
private deployment. Link the caller against `civ5core64.lib` and `r1_lua.lib`,
and make that bundle available to the Windows loader before creating the Lua
state. `game_directory` points to this bundle, not the installed game directory.
An independently loaded `CvGameCore_Expansion2.dll` is refused.

The caller creates Lua 5.1 with the **same loaded `r1_lua.dll`** used by the core,
as [client/src/lua_host.cpp](../../client/src/lua_host.cpp) does with
`luaL_newstate()` and `luaL_openlibs()`. A separately linked/static Lua runtime
is not compatible. The core does not own or close the caller's state. It has a
separate internal script state for the inherited engine adapters.

Attach to the client's **root state before creating InGame context environments
or caching engine bindings**. Registration builds the engine globals in a fresh
temporary coroutine/global table, then copies only those registered namespaces
into the caller's root globals. Existing read-only `Game`, `Map`, `Players`, and
`Teams` fixture proxies are replaced; caller `UI`, `Locale`, and `Events` services
are preserved. Do not reinstall menu fixture proxies over these namespaces after
attachment. Assembling this core-backed root provider with the client's other
services remains work for the client implementer.

Close the caller Lua state with `lua_close()` **before** closing the core. This
allows native userdata finalizers to run while VP is still loaded. A registry
finalizer releases the attachment; preserve that private registry entry and do
not invoke its finalizer manually. Keep `civ5core64.dll` loaded until both the Lua
state and core are closed. Lua bindings must never be used after their state is
closed. After an attach failure, close that state before further attachment work.

Minimal C++ lifecycle, with the caller's memory admission check performed first:

```cpp
#include "host/core/civ5core64.h"
#include <stdexcept>
extern "C" {
#include <lua.h>
#include <lauxlib.h>
#include <lualib.h>
}

void read_turn(const char* bundle, const char* db, const char* text,
               const char* save, const char* output, const char* mods) {
    civ5core_options options = {sizeof(options), output, mods};
    civ5core_handle core = civ5core_open(bundle, db, text, &options);
    if (!core) throw std::runtime_error(civ5core_last_error());
    lua_State* L = NULL;
    try {
        // Repeat the memory admission gate immediately before this load.
        if (!civ5core_load_save(core, save))
            throw std::runtime_error(civ5core_last_error());
        L = luaL_newstate();
        if (!L) throw std::runtime_error("Lua allocation failed");
        luaL_openlibs(L);
        if (!civ5core_lua_attach(core, L))
            throw std::runtime_error(civ5core_last_error());
        if (luaL_dostring(L, "print(Game.GetGameTurn())"))
            throw std::runtime_error(lua_tostring(L, -1));
    } catch (...) {
        if (L) lua_close(L);
        civ5core_close(core);
        throw;
    }
    lua_close(L);
    if (!civ5core_close(core))
        throw std::runtime_error(civ5core_last_error());
}
```

The caller handles ordinary Lua failures with `lua_pcall`/`luaL_dostring`.
`last_error` reports ABI failures; it does not turn every native failure into a
recoverable error. Inherited unsupported engine operations still journal the
real refusal and terminate the process with exit **78**. Native assertions can
also stop the process. The embedding has the same fault domain as the client.
An injected first attachment allocation failure returns through `last_error`;
an injected allocation failure inside VP's `FLua::Details::CCallWithErrorHandling`
registration path was measured to terminate with 78. That deeper error path
remains unsupported and is retained as failed evidence.

CL3 extends these five functions without changing their meaning. The additional
functions below return borrowed JSON strings unless stated otherwise. Copy a
string before the next JSON-returning call. `NULL` means an ABI/engine error;
copy `last_error` immediately. A normal command refusal is a JSON reply with
`status:"rejected"`, a reason, and a snapshot name. An error after mutation
poisons the core: drain remaining events, close Lua, then close the core.

| Function | Contract |
|---|---|
| `civ5core_observe(handle)` | Existing fog-filtered player observation v2 for the loaded active human. Private full snapshots and observation audits stay on disk. |
| `civ5core_legal_commands(handle)` | Current accepted command candidates, exact wire requests, next sequence number, unit `needs_order`/`can_continue_mission`, and explicit coverage limits. |
| `civ5core_set_ui_idle_audit_deferred(handle, enabled)` | Owner thread, before initialization/load, 0 or 1; default 0 per generation. Refusal preserves policy. Opt-in 1 defers idle notification audits only; no options-layout or environment change. |
| `civ5core_submit(handle, request)` | Existing `player_v1` wire command, shared host parser, native preflight, execution, journals and snapshot/audit. |
| `civ5core_end_turn(handle, timeout_ms, progress, user)` | Submits the next `end_turn` command and runs the shared host turn loop; synchronous progress on the caller's thread. Timeout is 1вЂ“90000 ms. |
| `civ5core_drain_events(handle)` | Pulls up to 4096 ordered copied records; repeat until `[]`. Safe inside a progress callback. |
| `civ5core_save(handle, new_path)` | Returns 1/0. Writes runtime save v2 at a healthy human checkpoint; refuses an existing output path. |

The command wire is `1 ID TURN human_active PLAYER UNIT TYPE X Y SYMBOL`.
IDs start at 1 and advance for every accepted envelope, including a refused
command. Use the returned request verbatim; query again after each command.
The shared boundary validates ownership, turn, phase, readiness and native
applicability. The core additionally checks that a refusal leaves the player
observation and the existing semantic snapshot fields unchanged. This embeds
the host boundary, not the separate Rust process supervisor or every Rust
cross-step guard. `core_requests.jsonl` records requests and replies alongside
the ordinary host command/event/observation audit artifacts.

Route player actions through `submit`/`end_turn`. The attached native Lua
libraries retain their CL2 meaning and are not a security sandbox; directly
calling mutating bindings bypasses this command audit and its guards.

R12 extends legal candidates to fortify/sleep/alert/wake/heal, upgrade, pillage,
every native-applicable build, multi-plot MOVE_TO with visible path data,
embark/disembark, and city combat. Existing policy, promotion, event and Congress
choices remain. The standalone `legal_commands` line returns the shared query
without consuming an ID. See the [R12 command contract](../CONTRACT.md) for exact
wire fields, native validation, trade editing and coverage limits.

Path previews contain only currently visible plots and ignore invisible stacking
units. They use a separate native preview flag; real missions keep flags 0.
A visible-information intent can meet an actual hidden blocker at execution.
Paths through fog are not covered. Attack targets require visibility and war.
Pending AI trade offers now expose Accept and native equalization as well as
Refuse; native-validated edits can be submitted while the callback is pending.
An AI-refused offer remains pending and reports `native_result.status=ai_refused`.
The hostile warning button sends the real MEAN_RESPONSE event, including its
possible war effect. First-contact INTRO has an explicit Back choice.

Turn progress reports the actual start/current turn, active players, frame
count and elapsed milliseconds. The bound is cooperative between native
updates; a single `Update` and the caller's callback are not preempted. The
timeout covers the shared turn loop; validation and snapshot/audit I/O around
that loop add to the full ABI call's elapsed time. The
inherited 100000-frame guard also remains. No worker thread touches VP. The
client must return promptly from progress callbacks. `completed` reports the
engine phase; the final command reply is authoritative if that callback itself
overruns the deadline. An incomplete turn is a
failure, never a successful timeout or a rollback. A direct `submit` of
`end_turn` uses the host's normal 90-second bound without progress callbacks.

An AI diplomacy interruption produces a progress message with
`status:"pending"`, the normal reply fields, and a `legal` command list.
While handling that message the caller may observe, query, drain events and
submit an offered `diplomacy_choice` or native-validated deal edit with the next
request ID. Ordinary commands,
save, close and nested turns remain unavailable. Obtain the player's explicit
choice and submit it before returning from the callback; no answer is selected
by the library. The shared host supports friendship accept/decline, Back,
Sorry/hostile warning, and AI trade acceptance, refusal, editing and equalization.
The observed cooperative-war request also exposes its four native buttons and
engine-supplied target. Generous offers expose Accept/Refuse; refusing one
retains the native follow-up state13 dialog for an explicit second answer.
Other unsupported buttons stay unsupported.
A rejected choice can be corrected inside that callback. Returning without an
accepted choice fails the turn and closes further command access. The outer
turn retains its native stack and finally replies with the latest ID, including
the nested choices. The core deadline is checked again after callbacks return;
it includes response time and cannot interrupt caller code.

Save v2 retains the existing serializer and identity checks. Close the caller
Lua state and core, make fresh copies of the original databases, reopen with
the same DLL bundle and mods registry, then load the v2 file. The host identity
is `civ5core64.dll`; a standalone EXE save has a different host identity and is
not an interchangeable checkpoint. The DLL never overwrites an owner save.

Native events are captured at the engine callback or internal script dispatch,
before returning to VP. Each record has a monotonic `seq`, `kind`, exact `name`
and copied `payload`. Kinds are `ui`, `engine`, `GameEvents`, `LuaEvents`.
UI/engine arguments retain names and types; transient unit/city pointers are
copied as identities, plots as coordinates, and known value objects as fields.
Unknown objects are explicitly opaque. Combat damage getters that fire another
GameEvent are not reread for serialization. Lua scalar arguments preserve
nil/boolean/number/string values; nonscalar values are typed opaque records.
The queue preserves production order across pulls, has no silent dropping,
and is discarded on close. Drain during long turns to bound retained memory.
This is the native engine notification stream, including full-world callbacks;
it is not fog-filtered `player_v1` input. The client must respect the player's
observation and visibility when presenting these notifications.

GameEvents retain their original listeners and Call/TestAll/TestAny/Accumulate
return semantics in the internal Lua state. The pull stream is a notification
copy; it cannot provide a synchronous test/accumulator result back to VP.
LuaEvents are captured when actually fired in that state. This host does not
load the gameplay mod Lua context stack, so a zero LuaEvents count is valid.
Client-originated events in the separate caller state remain the client's job.
No callback executes caller Lua automatically.

The client must consume native `ui.setDirty`, popup, gameplay and publish
callbacks and implement its own UI contexts, subscriptions and timing. Open
VP/EUI sources identify dependencies on `Events.SerialEventGameDataDirty`,
`SerialEventCityInfoDirty`, `SerialEventUnitInfoDirty`,
`SerialEventGameMessagePopup`, popup shown/processed notifications,
`GameplaySetActivePlayer`, and `SequenceGameInitComplete`; UI load/show/input
and animation-complete events also need client implementation. Exact original
executable mapping, coalescing and timing are unknown. Open TechTree Lua itself
emits popup shown/processed notifications, and LoadScreen Lua explicitly fires
`LoadScreenClose`; these are UI-side responsibilities, not all literal exe
emissions. These are known integration gaps, not
fabricated native events or acceptance of the unchanged VP/EUI HUD. No original
executable was inspected.

The CL3 probe owns its own Lua state and compares the DLL and standalone host
with identical requests. The owner's **Post T128** copy has zero movement for
all four human units and is already ending its turn. Its honest script resumes
T128в†’T129 first, then exercises legal movement/production and resolves unit
orders at T129. It does not reset movement or invent a T128 unit command.
Final results and limits are in `stand/evidence/cl3-turn-in-process.json`;
earlier CL2 evidence remains `stand/evidence/cl2-core-in-process.json`.

Run from this worktree. The measured owner-save recipe requires all three
environment variables below. Before **each compiler/linker invocation and each
core load**, require at least **6144 MB free system commit** (8192 MB before the 43-civ DLL link) using the exact
PowerShell query. If lower, wait 60 seconds, record the wait, and recheck; never
kill another process. The build/probe memory gate logs its samples and waits.
The ABI also checks commit at open/load and refuses low commit; it does not wait.

```powershell
$env:CIV5_R1_JOURNAL_SUMMARY='2'
$env:CIV5_R1_JOURNAL_PERSISTENT='1'
$env:CIV5_R7_PERF='0'
(Get-CimInstance Win32_PerfFormattedData_PerfOS_Memory | % { ($_.CommitLimit - $_.CommittedBytes)/1MB })
```

The core and executable retain the **17 unchanged x64 VP patches, in order**,
then R12 adds `vp_peace_notification.patch`, `vp_player_path_preview.patch`
and `vp_player_path_zoc.patch` (12 x86 / 20 x64 in the opt-in check).
The source checker keeps the original 11/17 defaults; `--r12` checks 12 x86 /
20 x64 patches. The path-preview patches are x64-only. The checker applies patches only to fresh private source copies; its
x86 branch is a source-only check, not an engine run. The build expects a full
private source tree with that x64 sequence already applied. Use two build jobs;
the existing `civ5host64.exe` is built alongside the added DLL.

```powershell
python host/check_v3_patches.py --out host/work/cl3/patch-check-new
python host/build_x64.py --vp "<private applied full VP tree>" --major-civs 43 --jobs 2 --core
python host/cl3_probe/run.py --out host/work/cl3/probe-new
python host/cl3_probe/regression.py --out host/work/cl3/regression-new
python host/cl3_probe/timeout.py --out host/work/cl3/timeout-new
python host/cl3_probe/run.py --out host/work/cl3/full-turn-new --finish-edited-turn
python host/cl3_probe/callback_timeout.py --out host/work/cl3/callback-timeout-new --timeout-ms 59000
python -m unittest host.test_core_events host.cl3_probe.test_run host.cl3_probe.test_timeout host.cl3_probe.test_callback_timeout host.test_cl3_regression host.test_memory_gate stand.test_cl2_compare
```

The Python probe requires 64-bit Python and creates Lua through the bundled
`r1_lua.dll`. Its copied inputs live directly under `host/work/cl3/`; `--out`
must name a fresh child directory. The regression helper uses a private
`host/work/cl3/cl2-baseline/` bundle whose hashes must match the tracked CL2
evidence. It runs the unchanged CL2 caller beside copies of the new DLLs, then
compares both T128/T139 host load cases byte-for-byte. No original game process
is needed by either probe.


## CL7

The two exports below are additive; all 43 preceding core exports retain their
meaning. Gold tribute's external Steam statistic is unavailable (CL7-42):
Get/Set return false, Get leaves its output untouched, and no external value is
persisted. Core/host journals record that failure separately from native gold.

CL7 extends `player_v1` through the same parser, native preflight, journal and
execution path in the core and standalone host. The tuple remains
`1 SEQUENCE TURN human_active PLAYER ENTITY TYPE X Y SYMBOL`; existing command
meanings and refusal/sequence rules are unchanged. The complete new tuple table
is in [CONTRACT.md](../CONTRACT.md#cl7-player-vocabulary-and-localization).
`legal_commands` includes currently applicable native examples and must be
refreshed after a command. It does not grant an operation independently of its
second native validation at submission.

The private bundle is `host/out/cl7`, under
`D:\civ5-cl7-20261012\out\cl7`. Keep its dependencies together. The frozen
CL6 bundle used by C4i is not replaced. No VP source or patch is changed.

| Additive C ABI | Result and lifetime |
|---|---|
| `civ5core_player_state(handle)` | Borrowed JSON for the owned player's purchases/citizens, capture flags, religious units, own routes, spies and met city-state relations. Healthy loaded opening-thread core, including a returned pending decision. No sequence consumed. |
| `civ5core_localize(handle,key,args,count,form)` | Borrowed UTF-8, **not JSON**, through the loaded en_US native formatter. Healthy loaded idle opening-thread core; up to 32 typed arguments, 1-based output form. Copy before another ABI call. Invalid envelope/type/value/form returns NULL and `last_error`. Unsupported grammar keeps explicit exit 78. |

`civ5core_text_argument` uses type 0=int32 (`integer`), 1=int64 (`integer`),
2=float (`decimal`, narrowed to finite float), 3=double (`decimal`), and
4=UTF-8 text/text key (`text`). Unused members are ignored. There is no new
language initializer, fallback locale, client `Locale` installation or renderer
provider. Integer grouping avoids floating-point conversion, including both
int64 endpoints. Numeric patterns support the en_US grouping, decimal precision,
quoted affixes and positive/negative alternatives reached by the 435-source
audit. Top-level `|` forms preserve separate plurality/gender metadata; choice
branches can contain references to the original argument list. Dynamic keys,
other locale rules and unmeasured grammar remain named limits in the evidence.

The standalone session additionally accepts `player_state` as a read-only line.
Its response is exactly the new core JSON. Existing `ui_state`, `turn_timer` and
observation versions are unchanged. Boolean state flags are native 0/1 integers.
Readback arrays use native IDs/order:
city `buildings` columns are `[building_id,count,specialists,forced_specialists]`;
`building_investments` contains the invested building-class IDs.
`plots` columns are `[city_plot_index,x,y,revealed_owner,worked,forced]`;
`religions` columns are `[religion_id,followers,accumulated_pressure]`;
`technologies` columns are `[tech_id,known,research_progress_times100]`.
Golden-age duration and progress, and research overflow, are separate counters:
VP's Artist mission can grant progress without immediately adding duration.
Purchase cooldowns are
`[gold_military,gold_civilian,faith_military,faith_civilian,building]`.
Other players' hidden cities, units and plots are not supplied.

Purchases retain the loaded VP rules: a gold building purchase can invest in
construction instead of instantly completing the building. Observe the native
investment, currency and production state; an accepted tuple does not promise
an immediately completed building.

Native dispatch is in `cl7_native.cpp`; `cl7_readback.cpp` adds observational
fields that existing projections did not expose. Great-person improvement
actions reuse the existing native `build` command. Actions that consume a
previously moved unit retire that unit's movement-restoration expectation only
when the accepted native action actually removes it or marks delayed death.
The existing full-turn, AI-activity, refusal and persistence guards remain.

`GameplayUnitResetAnimationState` now copies the unit identity into the existing
CL3/CL4 callback queues and journals an `animation_resets.jsonl` request with
`status:"pending_renderer"`. A missionary with spreads remaining reaches this
callback after applying religious pressure. The probe requires the exact queued
identity and equal core/standalone request journals. It does not claim that a
renderer reset an animation. Null identity or journal failure fails the stage;
the unsupported-call policy is unchanged.

`host/cl7_probe/cases.py` records legal/refused pairs, unchanged refusal state,
native effects, and exact core/standalone boundaries and gameplay journals.
Every scenario is explicitly labelled as a native setup on the copied owner
T139 session. `Civ5CL7Lab` is probe-only: it requires the matching
`CIV5_CL7_LAB_CASE`, active human0 and T139. It does not alter the save input or
the loaded rules database. Missing native legal candidates are NOT RUN with
their measured state, never successful empty choices. Qualification and named
gaps are in [cl7-vocabulary.json](../../stand/evidence/cl7-vocabulary.json).

A refusal-only session exposed a journal-file difference (CL7-43):
core leaves `commands.jsonl` absent, standalone creates an empty file. The
unreachable-action probes therefore perform a real existing `production_pop`
control after measuring refusal; the missing action remains NOT RUN. The
strict journal byte/presence comparison is unchanged, and the original failed
receipt is retained. Probe-only corrections can resume previously passing
cases on identical binaries using a pre-edit source archive; both parent and
worker hashes, archived source content and full refusal snapshots are checked.

```powershell
python host/cl7_probe/build.py --name UNIQUE --jobs 2 host civ5core64 cl4_native r1_closed_data localization-abort civ5host64-link-final civ5core64-link-final CvGameCore_Expansion2-link-final
python host/cl7_probe/cases.py --bundle host/out/cl7 --out host/work/cl7/NEW-VOCABULARY
python host/cl7_probe/player_state.py --bundle host/out/cl7 --out host/work/cl7/NEW-READBACK
python host/cl6_probe/localization_audit.py
python host/cl7_probe/localization.py --bundle host/out/cl7 --out host/work/cl7/NEW-LOCALIZATION
python host/cl7_probe/regressions.py --workers 1 --bundle host/out/cl7 --out host/work/cl7/NEW-REGRESSIONS --deadline-utc 2026-10-12T07:35:00+00:00 --vocabulary host/work/cl7/NEW-VOCABULARY --localization host/work/cl7/NEW-LOCALIZATION
```

The last command verifies completed CL7 receipt hashes against exactly the final
bundle and reuses those native executions; it schedules all 82 named CL6 rows
and the additional provider/deadline checks in one native slot. Unadmitted rows
remain NOT RUN by name. `CIV5_CL7_DEADLINE_LOG` enables native failure-time free
system commit and CPU-counter measurements. CPU utilization is averaged over
the explicitly recorded last native interval. A real 90000 ms deadline failure
gets one fresh-directory retry, retaining both attempts; a second failure is
FAIL. The short controlled deadline probe is a separate historical guard test,
not a change to production limits. No process is killed to enforce the budget.
Initial admission reserves the estimated time for both attempts, even if the
first attempt passes and the retry is not needed.

CL4 also requires its `host/work/cl4/ui-inventory.json` input. This run copied
that manifest byte-for-byte from frozen CL6 and verified its twelve referenced
source/copy files. The first CL4-a attempt failed before native loading because
the manifest was absent; the original failure is retained. Any native rerun
after this preparation correction uses a fresh directory and a separate ledger
that preserves all original attempts and leaves unrelated results unchanged.

R12 expects its four private save/database copies under `host/work/r12/inputs`,
not directly under `r12`. The final driver checks those hashes against the
prepared CL3 copies, and checks the CL4 manifest against frozen CL6, before
scheduling any row. Missing files refuse the queue immediately. This preflight
was added after the recorded queue exposed 33 early R12 input failures; it
does not turn those unexecuted native cases into passes.

The recorded final matrix is 77 PASS / 33 preparation FAIL / 13 NOT RUN of
123. Both independent CL4 repetitions ultimately pass, with the initial
pre-load failure retained. All 26 CL5 cases pass; the 33 failed R12 unit
preparations have no subsequent native qualification. See the evidence for
the complete named ledger and measured limits.

The frozen CL6 completion is independent: `host/cl6_probe/complete.py` verifies
59 retained receipts and runs only the remaining 23 CL5 cases against the frozen
four-binary identities. Its strict reader requires both the outer summary row
and matching per-case worker to finish PASS with exit 0. The result is
[cl6-ledger-completion.json](../../stand/evidence/cl6-ledger-completion.json).
Memory/disk admission, D: accounting, waits and preservation are recorded in
CL7 evidence; no inherited cleanup/termination test is executed.

## CL6

CL6 adds the HUD providers in [civ5core64.h](civ5core64.h), with measured
[T128/T129 evidence](../../stand/evidence/cl6-hud-providers.json). The private
bundle is `host/out/cl6`, under `D:\civ5-cl6-20261011\out\cl6`. Keep all its
dependencies together, including its unchanged `r1_lua.dll`; do not mix it into
the concurrent C4h/CL5 deployment. Existing CL2/CL3/CL4/CL5 exports and request
tuples retain their meanings. New provider calls use the existing opening-thread,
healthy loaded/idle-core and attached-root checks. Copy borrowed JSON before the
next ABI call. NULL/0 plus `last_error` is unavailable/error, never an empty result.

| Additive ABI | Result and ownership |
|---|---|
| `civ5core_lua_install_pregame(handle, root)` | Adds loaded-session reads to the existing `PreGame` table, or creates it when nil. Table identity and unrelated fields survive. Install before context capture. Returns 1/0. |
| `civ5core_pregame(handle)` | Copied ICvPreGame1 readback: all 64 slots, provider-ordered game/map options, map/sync seeds, session and timer state. Optional ICvPreGame2 availability is explicit; missing pitboss value is null. `game_turn` is the PreGame member, not a replacement for live `Game.GetGameTurn()`. |
| `civ5core_unit_combat_infos(handle)` | `provider_count` and rows in native context index order, with `ID`, `ProviderIndex`, `Type`, localized `Description`. NULL entries are skipped without renumbering. |
| `civ5core_lua_push_unit_combat_infos(handle, state)` | Pushes one dense 1-based array of those copied rows. Return 1 is success; 0/error leaves the original stack intact. Array position is not the combat ID or minimap mode. |
| `civ5core_art_data(handle)` | Typed rows from five loaded ArtDefine tables, with SQL rowid provenance. `native_registry_available=false`, `native_registry=null`, `gap=CL6-02`. Never install these diagnostics as ArtInfo. |
| `civ5core_mod_registry(handle)` | Exact supplied engine mod metadata in JSON input order; absent registry is `available=false, mods=null`. The nine-mod UI registry, entry-point activation order and include winners remain unavailable/null, CL6-03. |
| `civ5core_lua_install_hud_ui(handle, root)` | Opt-in addition to the already installed CL4 UI table: `SetCityScreenUp`, `IsPopupUp`, `incTurnTimerSemaphore`, `decTurnTimerSemaphore`. Install before setting city/popup input flags. Reinstallation preserves state. |
| `civ5core_ui_set_city_screen(handle, up)` | `up` must be 0/1. Returns 2 when native `IsCityScreenBlocked` refuses, 1 when accepted (including unchanged), 0 on error. Only transitions increment/decrement the native timer semaphore. Every unblocked call queues a refresh. |
| `civ5core_hud_ui(handle)` | Current native block flag, adapter city flag, separate popup counter/boolean and all dirty bits. Uninstalled HUD state is unavailable, not all-false. |

PreGame reads forward to public members in
[lua_bridge_pregame.cpp](lua_bridge_pregame.cpp). Slot readers cover claim,
status, displayed nickname, civilization/leader identity and custom text/key,
team, handicap, color and readiness. Session readers cover map/scenario flags,
speed/size/era, load filename, minor count, private/internet/multiplayer/hotseat,
quick movement/combat, game-started state, seeds and timer. `GetGameOption` accepts
a native enum or name; `GetMapOption` accepts a name. A found zero returns **one
Lua result**, a missing option returns **zero results**. `GetPitbossTurnTime`
also returns zero results when its optional interface is absent. All 64 slots,
both option paths and invalid slots -1/64 were checked on the owner copy.
This closes the specified loaded-read slice of CL4-PREGAME, not all 104 menu,
setter, package or credential bindings. ICvPreGame2 was present on both loads;
its absent-interface branch is NOT RUN.

The core localization fix accepts the integer transform `number #`, keeping
it ungrouped. Real `Game.GetTurnString()` and the unchanged owner's TopPanel
date block return `800 BC` at T128 and `775 BC` at T129 (turn zero: `4000 BC`).
The block is executed with a recording control sink; full HUD rendering is not
claimed. The [localization audit](../../stand/evidence/cl6-localization.json)
hash-checks 435 owner sources and names all 97 text-database transform forms,
including static source reach, pluralities and gender traits. Existing int32
number/text-key and bounded plural/article forms remain implemented. Other
patterns, non-article genders, forms beyond 1 and decimal/int64 arguments remain
explicit CL6-01; the core still fails unsupported transforms with exit 78.
Only its actual en_US initialization is qualified. Dynamic key execution is not
inferred from the static audit.

CL6 HUD transitions emit `CL6.CityScreenChanged` with boolean `up` and
`ui.updateCityScreen` with a null old-city wrapper. These are ordered engine
requests in the existing CL4 callback stream; the client maps enter/exit events
and performs rendering. A blocked call emits neither event and changes no
semaphore or flag. Popup increment/decrement forwards to the same native timer
and maintains a separate counter, floored at zero; `IsPopupUp` uses that counter.
Do not mix these transitions with CL4 `ui_set_input` city/popup fields, which
retain their original raw-snapshot semantics.

CL4 already filters delayed death from the head-unit wrapper, preserves raw
selected ID, caches notification removal and copies ordered dirty callbacks.
CL5 already performs native activation/dismissal through player_v1. CL6 measures
these existing paths: delayed Unit1002 yields nil head/raw ID1002 and refuses
reselection, notification321 removal emits its exact native payload and refuses
a repeat, and 2,867 delivered dirty records reconstruct the final bits exactly.
The native city block and delayed death are explicit copied-session fixtures.
The game DLL adds the probe-only `int Civ5CL6SelectionLab(int blocked)` export.
On an initialized loaded game, it returns 1 only with
`CIV5_CL6_SELECTION_LAB=1`, active human0 at T128/T129
and a 0/1 argument; otherwise it returns 0. It changes the native PreGame city
block flag for the probe. It is separate from the nine public core exports.

CL5-01 is qualified for two distinct `DEFAULT_ROOT/INTRO` messages emitted in
one native Update. Their copied FIFO keeps each speaker/text/provenance and
offers only the current decision. For a queued cohort, modal activation is
published after the update's sequential-player handoff; the native request
(which stores the last speaker) is completed after the final answer. No Update
runs between decisions. Duplicate/excess introductions and other simultaneous
state combinations still fail explicitly. The interactive fiber, synchronous
callback and stdio paths share the same answer logic. Players1/5 in update1,
an invalid answer99, full T128→T129, eight state boundaries and gameplay journals
match the standalone host exactly. The initial fixture exposed a missed-AI-turn
failure; its receipt is retained and the guard was not relaxed.

`host/cl6_probe` contains reproducible provider probes, build/copy receipts and
the final one-slot regression runner. Every build/load is admitted through
6144 MB free commit (8192 MB for the 43-civ DLL link), C:≥10 GiB, D:≥60 GiB and
private D: usage <60 GiB. Low gates wait 60 seconds without cleanup or process
termination. Builds use `--jobs 2`; regressions require `--workers 1`. The final
regression ledger and remaining limits are in the CL6 evidence/REPORT section.
Neither original executable, installed inputs, VP source, other worktrees nor
the concurrent CL5 bundle are modified. No new VP patch is needed.

The provider probes are `localization.py`, `pregame.py`, `data.py`, `mods.py`,
`selection.py` and `diplomacy.py` under `host/cl6_probe`. Each accepts
`--out host/work/cl6/NEW-NAME`, refuses an existing output directory and uses
the private `host/out/cl6` bundle plus copied owner inputs. Run them one at a
time. `localization_audit.py` performs the read-only source/database inventory.
After preparation, the final regression command is:

```powershell
python host/cl6_probe/regressions.py --workers 1 --out host/work/cl6/NEW-REGRESSIONS --deadline-utc 2026-10-11T19:17:53+00:00
```

The deadline is an admission cutoff, never a process-termination timer. The
checked-in ledger uses `final-regressions`; `evidence.py` assembles that completed
ledger and the named provider receipts into the bounded evidence artifact.

## CL5

CL5 adds three C exports without changing the existing synchronous functions:
`civ5core_end_turn_interactive(handle, timeout_ms)`, `civ5core_ui_state(handle)`
and `civ5core_turn_timer(handle)`. JSON results are borrowed until the next ABI
call; copy them immediately. The command wire remains `player_v1`, documented
in [CONTRACT.md](../CONTRACT.md). The standalone session additionally accepts
read-only `ui_state` and `turn_timer` lines without consuming a sequence number.

The interactive state machine is:

| State | Caller operation | Result |
|---|---|---|
| Healthy human checkpoint | `end_turn_interactive(1..90000)` | Starts the existing shared turn loop on an owner-thread Windows fiber. |
| Native update returned with diplomacy | Return `pending_decision`, `decision_kind=diplomacy` | Native stack stays suspended; no background update or human deadline. |
| Waiting for diplomacy | Observe, legal commands, copied UI state, timer, event drains | Read-only data remains available. Ordinary Lua/CL4 bridge operations keep their existing idle-only guards. |
| Waiting for diplomacy | `submit` with a listed diplomacy/deal request | Exact existing validation and native response. A refused answer preserves state and consumes its request sequence. A trade edit can leave the same dialogue pending. |
| Waiting, answer incomplete | `end_turn_interactive` with the original timeout | Returns the pending description again. No automatic answer. |
| Waiting, answer complete | `end_turn_interactive` with the original timeout | Resumes the same turn stack at the native update boundary. Another dialogue may suspend it again. |
| Human turn returned with mandatory choice | `pending_decision`, `decision_kind=mandatory_choice` | Supplies blocking type, observation and legal requests. Answer via ordinary `submit`, then resume. Unit-order/stacking/ranged-attack blockers remain ordinary human UI work. |
| Human turn ready | `ok` | Releases the continuation. |
| Waiting and caller closes | Destroy attached Lua, then `close` | Cancels and unwinds the continuation before destroying the core. |

The same OS thread owns the core, attached Lua and both fibers. This is not a
worker-thread API and is not reentrant native `Update`. The adapter converts
the caller thread to a fiber only when necessary, restores it after completion,
and refuses resuming from another caller fiber or changing the suspended turn's
timeout. Engine execution retains the existing bounded timeout. Time spent
returned to the human is excluded; the DLL's own timer values are held and
resynchronized separately. The old scripted progress-callback mode remains
available with its previous synchronous behavior.
Closing from an old synchronous progress callback remains refused even when
no caller Lua state is attached. Only a returned interactive continuation may
be cancelled by closing; this does not relax the existing busy-call guard.

For diplomacy, `legal.diplomacy` supplies speaker, state, target when applicable,
message, legal answers and the R12 trade table. `native_message` is the original
callback text without the adapter's appended trade explanation.
`message_provenance` records the actual localization lookup key, resolution
status and typed arguments captured by the open localization implementation.
It does not reverse-match a database key. Ambiguous or unavailable provenance is
explicitly labelled, with null key/arguments. A string argument's `base_text`
may itself be an unresolved `TXT_KEY_*` passed by the DLL; null `lookup_input`
means no lookup provenance was observed for that argument. Pending mandatory
choices currently have null message provenance. Localization history is bounded
to 256 rendered records / 512 KiB and is cleared on shutdown.

`ui_state.native` reads actual DLL state: unit activity, automation, moves,
readiness, busy state, mission timer, linked/group flags, promotions and mission
queues; native unit-cycle order; city production amounts and queues; active city
events; research queue/free-tech count; policies/branches/ideology; religion,
belief domains and custom name; mandatory blocker; notification ring including
lookup ID, payload, dismissal permission and wait-extra-turn; Congress budgets.
Mission queue rows are `[mission,data1,data2,flags,push_turn]`; production rows
are `[order,data1,data2,save,rush]`. `selection` and `diplomacy` describe the
adapter's current runtime state. These are copied descriptions, not mutation
handles. Notification rebroadcast is a load-time operation: native serialization
sets `m_bNeedsBroadcast=true` on load, so that transient delivery flag is not a
persistence equality field.

Save v2 remains producer-bound and refuses overwrite. A mandatory-choice pause
at a healthy human checkpoint may be saved; pending diplomacy and an executing
AI turn may not. On reload, clients reconstruct their UI from native state and
CL4 notifications. Selection, camera, open panels, popup stack, keyboard focus,
modifier state, file picker, autosave scheduling/retention and renderer timing
remain client-owned. The core does not persist an arbitrary client UI session.
The suspended fiber is not serialized: reload opens a new player_v1 session,
with fresh sequence numbers and the saved native blocker. Read that blocker and
submit its choice before requesting another turn.

The timer export reports `enabled`, maximum turn length, current-turn and
since-turn-start seconds, native semaphore/pause delta and `held_for_human`.
These counters belong to the **open DLL**, not solely to the executable. They
are runtime clocks and are excluded from save equality. The owner save has the
turn-timer option disabled; timer-enabled gameplay and the original countdown
presentation remain NOT RUN.

Reproduction lives in [cl5_probe](../cl5_probe): `interactive.py` exercises a
real dialogue with a >90-second wait, corrected refusal, resume and host replay;
`run.py` performs the canonical Library/fortify prefix and ten M4-P1 rounds;
`reload.py` checks a separate process and H141, using each producer's own v2;
`cases.py` runs legal/refused command pairs on fresh copies; `regressions.py`
replays the unchanged R12 integration task matrix. `guard.py` exercises the
synchronous close refusal after destroying caller Lua, then answers and finishes
the real turn. `core_regressions.py` executes final-core R12 cases and can compare
them with retained actual standalone runs only when the host and every dependency
DLL are byte-identical. It verifies request/answer ledgers, all recorded states,
player observations and gameplay journals; an unfinished run is NOT RUN.
All native loads/builds use
the mandatory commit and C: disk gates. Results, final bundle hashes and the
remaining CL5-xx limits are authoritative in
[cl5-interactive-turn.json](../../stand/evidence/cl5-interactive-turn.json) and
the CL5 section of [REPORT.md](../REPORT.md). No client UI acceptance is implied.

## R12

R12's commands and native validation above share the same adapters with CL4.
The merged core retains CL4's cached native scratch deal across trade closure;
gameplay edits and acceptance still go through the shared `player_v1` boundary.
Close disconnects both event streams and releases both queues before native
teardown. Existing CL2/CL3 callers do not enable the second queue.

The merged CL4 probe checks client-only selection in its own fresh load, then
closes and reloads the original copy before replaying the common gameplay inputs.
Both selection callback streams are preserved separately. Gameplay journal
comparison still requires exact bytes, including any engine-driven selection;
the standalone host is never credited with client inputs it did not receive.

The R12 integration caller enables CL4 UI and caches the real scratch Deal before
each owner load's command checks. It reuses the existing legal/refusal and host
replay assertions, including producer-specific save/reload:

```powershell
python host/r12_cl4_probe.py host/r12_units.py --bundle host/out/x64-43 --out host/work/r12/new-fortify --case fortify --query-legal
python host/r12_cl4_probe.py host/r12_probe.py --bundle host/out/x64-43 --out host/work/r12/new-trade --trade accept --hostile --turns 6 --query-legal
```

R12 relaunch admission additionally requires C: free space >=10 GB before builds,
large runs and large evidence writes. Use
`[math]::Round((Get-PSDrive C).Free/1GB,1)`; wait/recheck every 60 seconds if low,
record the waits, and delete nothing. Private run/build folders use D: junctions.
Build with `--jobs 2`. Closing a core discards queued notifications before game
teardown and releases free CRT heap blocks after unloading VP. The CL2 caller and
its retained-memory bound stay unchanged. Run identities and measured limits are
in [R12 evidence](../../stand/evidence/r12-owner-game.json).

## CL4

CL4 is an opt-in addition: after the existing load/attach, call
`civ5core_lua_install_ui(handle, root)` before constructing UI contexts. It adds
the documented methods to the caller's existing `UI` table, preserving other
services. Existing CL2/CL3 callers need no changes. One loaded `r1_lua.dll` is
still required; the caller and the inherited internal script state use it.

`UI.GetScratchDeal()` (or `civ5core_lua_push_scratch_deal`) calls the DLL's
`ICvScriptSystemUtility1::PushCvDealInstance` on the adapter's actual scratch
deal. First access creates that workspace through native `CreateDeal` if no
trade has populated it. It is not a saved diplomatic agreement. In this VP
source, the native object is a Lua table with a lightuserdata `__instance` and
the native `LuaTypes.Deal` metatable, not full userdata. CL4 constructs neither
a replacement object nor its methods. Repeated pushes use the DLL's identity
cache. `civ5core_ui_read` exposes independent native interface getter values.
On the measured owner T128 copy (`613bc25e...`), both routes report from/to −1,
start/duration/end 0; native `GetNumItems()` is 0. This workspace is created on
first access, not recovered as a persisted deal from the save.

The DLL owns scratch storage. After it is published, the core-only adapter
retains that allocation through trade-screen releases until core teardown:
unchanged EUI caches the Deal across turns. Native `SetScratchDeal` still copies
into the same object; native trade commands still operate on it. The ordinary
host and core callers that never request this bridge retain their old release
behavior. No command parser or diplomacy choice was changed. Treat contents as
live, use commands through `submit`/`end_turn`, and close caller Lua before core.
After the measured T128→T129 trade-screen close, this same object is empty but
has from/to 16/0 and native unsigned start/duration/end values 4294967295.
The readback preserves those values; it does not recast them as signed −1.

All bridges run on the opening thread. Lua coroutines sharing the attached
registry may query; an independent state is refused. An object push returns 1 and adds
exactly one result, or 0 with `last_error` and no result. The in-process fault
domain and inherited allocation/assertion limits documented above still apply.
Only `ui_drain_callbacks` may reenter an in-progress engine operation. Other
CL4 calls require the healthy idle core; the CL3 pending-command exception is
unchanged. Copy borrowed JSON before making another JSON-returning call.

Selection/input additions:

| ABI / installed Lua method | Meaning |
|---|---|
| `lua_push_head_unit` / `UI.GetHeadSelectedUnit()` | DLL-pushed native Unit, or one nil for no unit/delayed death. |
| `lua_push_head_city` / `UI.GetHeadSelectedCity()` | DLL-pushed native City, or one nil. |
| `lua_push_selection_plot` / `UI.GetSelectionPlot()` | DLL-pushed native Plot, or one nil. |
| `UI.GetSelectedUnitID()` | ID of the raw selection, or −1; deliberately does not filter delayed death. |
| `ui_select_unit(player,id)` | Owned, live single-unit replacement through the shared host `selectUnit`; (−1,−1) clears. |
| `ui_select_city(player,id)` | Owned city selection without production testing/actions; (−1,−1) clears. |
| `ui_select_plot(x,y)` | Explicit in-bounds selection plot; (−1,−1) explicitly selects no plot. |
| `ui_set_input(&input)` | Validated mode/value, focus/widget-focus, popup/city-screen flags and alt/shift/ctrl. |
| `UI.GetInterfaceMode/GetInterfaceModeValue/IsCityScreenUp` | Reads these adapter values. |
| `UI.SetInterfaceMode(mode)` | Validates/stores the mode through the adapter, zero Lua results; executes no mission. |
| `UI.SelectUnit(unit,true,0,0)` | Native Unit decoding and shared host replacement selection, zero results. Other flag combinations explicitly refuse. |

ABI names in this table have the `civ5core_` prefix. Unit/city selection replaces
the other head selection and resumes deriving the selection plot from the live
entity. A later explicit plot selection overrides that derivation, including
an explicit nil. Missing entities clear stale adapter IDs. Unit/city/plot Lua
values borrow native storage: reacquire after gameplay mutations, especially
deletion/capture, and never use them after core teardown. The input snapshot
is transient UI state; the existing save-v2 selection contract is unchanged.

At T128 the opt-in adapter has no selected unit/city/plot, mode 1, mode value 0,
and false focus/modifier/popup/city-screen flags. These are this host's measured
loaded values, not a claim about the original executable's first-frame choice.
The probe selects actual Warrior1002 and Rome1174, checks native object identity,
clears to nil, and checks refusals without changing the player observation.
Changing focus changes the real `Game.CanDoControl(CONTROL_SELECTCAPITAL)` result.
The native `CanDoInterfaceMode` query delegates to the selected unit. UnitPanel's
visible-action loop is exercised with its real `(id,plot,testVisible)` arguments;
invisible target-bearing missions must not be queried without their targets.
VP's `canDoControl(CONTROL_TOGGLE_STRATEGIC_VIEW)` itself calls the UI. That
request is preserved as `ui.ToggleStrategicView`; only the client changes its
renderer state. The core does not claim a rendered strategic view.

G02 is only partly covered. Multi-selection/toggle/audio semantics, cycling,
`DoSelectCityAtPlot` with production effects, `HandleAction`, mode-targeted
missions and other gameplay changes require the shared player_v1 entry points
owned by R12. CL4 neither calls mutating native Lua as a substitute nor guesses
a wire request. Client window/context focus, popup lifecycle and render state
remain client inputs; selection alone does not imply a city screen is visible.
In particular, UnitPanel:667's `UI.SelectUnit(unit)` converts the omitted second
argument to **false** under C5-SELECT-02. It explicitly refuses here because the
shared host currently requires `clear=true`; it must not be silently normalized
to true. R12 must qualify the `selectUnit(unit,false,false,false)` shared path
before C4d can use that unchanged click handler. The probe retains this refusal.

Notification/HUD services:

- `civ5core_ui_drain_callbacks` has its own ordered queue of copied UI/engine
  callbacks, including notification Add/Remove, dirty flags, popups and native
  minimap marks. Pulls do not consume `civ5core_drain_events`. Both streams
  preserve native parameter names/types and production order. The HUD stream
  omits GameEvents/LuaEvents; its sequence numbers are independent. Drain in
  batches until `[]`; strings are borrowed until the next JSON-returning call.
  The UI installer (or the first callback drain) enables that second queue and
  copies still-undrained load callbacks from CL3's queue. Install before draining
  CL3 if those earlier UI records are needed; already consumed history cannot
  be recovered. Old callers that never enable CL4 do not allocate this queue.
- `civ5core_ui_notifications` returns the active player's callback cache, keyed
  by player and native lookup ID, sorted by ID for inspection. It is not a
  fabricated saved list or a UI bundle order. An Add for an existing ID updates
  its copied record; Remove erases it. Raw callbacks retain every occurrence.
- `UI.RebroadcastNotifications()` / `civ5core_ui_rebroadcast_notifications`
  calls native `Rebroadcast` and produces no immediate Add events. At a chosen
  UI update boundary, `civ5core_ui_update_notifications` invokes the DLL's real
  `CvNotifications::Update` for the active human. It expires/broadcasts native
  entries, writes a fresh command audit boundary by default and does not advance the turn.
  With `civ5core_set_ui_idle_audit_deferred(handle,1)` before load, the real
  notification Update, its native failure checks, UI callback delivery machinery
  and `native_updates` are retained. This idle snapshot is omitted and the last
  completed boundary remains current.
  In this mode every admitted command envelope gets a full `pre_command_ID`
  checkpoint, read before semantic validation/execution. Rejection proof uses
  those local before-values and the existing full post-command audit, including
  nested diplomacy IDs. Checkpoint failure stops the operation. Fewer idle
  diagnostic artifacts do not imply a fresh checkpoint or complete game semantics.
  Full snapshots also invoke real synchronous `GameEvents/TestAll` queries:
  deferral reduces idle snapshot-generated query traffic and changes its schedule
  (and potentially its count) at command/decision audits. In the qualified core-only
  run, three ordered blocks of 376 queries moved from idle to pre-command audits;
  the other 40,376 events and all 6,176 UI callbacks matched in order. The raw
  GameEvents streams did not match. Captured query copies are diagnostic, not
  replayed as GameEvents by the current client, but the original queries invoke
  connected C4l Lua listeners synchronously. The core-only probe does not connect
  that provider. Listener returns and Lua/UI effects therefore remain unqualified;
  full-client consumer acceptance is pending before any client opt-in.
  This requires the matching open VP DLL's `Civ5CL4UpdateNotifications` export.
- `civ5core_lua_push_notification(handle,L,lookup_id)` pushes exactly seven
  copied scalars: ID, signed type, tooltip, summary, data, extra, player. The
  client calls its NotificationAdded listeners with these arguments. X/Y stay
  metadata, not extra Lua arguments. A missing cached record refuses with no
  stack change. NotificationRemoved uses the callback's ID/player pair. The
  caller owns scheduling; the bridge does not invoke a Lua listener itself.
- `civ5core_notification_can_dismiss` returns the real native permission (−1
  on ABI error). Activation and user dismissal can cause game/policy/deal
  effects: `UI.ActivateNotification` and `UI.RemoveNotification` explicitly
  raise the missing `player_v1 notification_activate/notification_dismiss`
  dependency. R12 must supply that shared boundary before these inputs work.
  No guessed popup or direct gameplay mutator is substituted.

`UI.RequestMinimapBroadcast()` (dot or colon) returns zero Lua values and queues
`CL4.RequestMinimapBroadcast`. Its C ABI counterpart returns
`status:"pending_renderer"`, native map width/height **in cells**, and null
texture handle/width/height/padding. The core does not render a minimap and
cannot supply an original-executable GPU resource. These null metadata fields
are an explicit absent renderer resource, never a successful texture event.
The client/map renderer owns creation, pixel dimensions, padding, replacement,
release and eventual `MinimapTextureBroadcastEvent` delivery. It must not use
166×118 map cells or XML dimensions as measured texture dimensions.

With CL4 UI enabled, actual `AutoSave(initial,postTurn)` requests join the
callback stream; the adapter writes no autosave. The client still owns dirty
mapping/coalescing, popup conversion/acknowledgements, lifecycle events,
animations, and visibility filtering of full-world engine callbacks. These
services answer the C4b producer question and parts of C5a G03/G12, not a
claim of original event timing or complete M3 input support.

Framework bootstrap:

1. Load/attach as before, install CL4 UI, open the standard Lua libraries on the
   **client root**, and provide its plain `Threads` and `IncludeFileList` tables.
   The include list must contain the actual selected `VPUI_core.lua` import.
2. Call `civ5core_lua_init_framework(handle,root)` before creating context
   environments. A small host-owned export in the open DLL calls the unmodified
   `LuaSupport::InitLuaFramework`. Only during that call, `GetScriptSystem`
   creates `VP_LUAAPI` as a coroutine of this root. Its registry `_LOADED._G`
   points at the client globals, so the native listener attaches to the client's
   existing `Threads` table. The temporary registry reference is released;
   native `Threads` retains the coroutine/closures until caller Lua closes.
3. The client creates/registers its real context environments, their StateName,
   base library entries and native registration sequence. Native VP takes over
   context metatables; a fallback-only environment is insufficient for routines
   such as Lua's base `print`, which looks up `tostring` in the current globals.
   The client still supplies actual `GameInfo`, engine namespace exposure,
   ToolTips, `ContextPtr`, mounts and `LoadNewContext`.

Repeat bootstrap success is idempotent. Missing prerequisites refuse before
native execution and may be corrected; an attempted native bootstrap failure
requires a fresh caller state. Errors ignored by VP's `luaL_dostring` wrapper
are recovered from the framework coroutine stack and reported by the ABI.
The old internal framework and synchronous GameEvents/accumulator ownership
remain unchanged: this adds the client framework, not a second dispatch of
internal gameplay hooks. Both Lua states still use the one bundled Lua DLL.

Success means **framework registered**, not VPUI loaded. The probe follows the
actual native thread listener to its `ContextPtr:LoadNewContext('VPUI_loader')`
request. The supplied nine-mod owner inventory has no such context, so the
probe's resolver raises that real absence and native VP records
`ToolTips.VPUI_loader=false`. It never creates a success placeholder or replays
historical failure counts. Loading the complete unchanged VPUI context stack
remains a client/source-resolution dependency; G12 synchronous gameplay hook
ownership and original event scheduling are still open.

CL4 reproduction and C4d handoff:

Use a fresh run parent under ignored `host/work/cl4/` that is a junction to a
private directory on D:. Never delete old evidence to make room. Set
`CIV5_CL4_DISK_GATE_LOG` to its `disk-gates.jsonl`; the shared admission helper
then checks C: before every compiler/linker and core load, waiting 60 seconds
and recording each sample below 10 GiB. Keep the 6144 MiB commit gate and the
8192 MiB 43-civ DLL link gate. The unchanged CL2/CL3 regression callers run with
only their private `WORK` directory configured to this D: run parent.

```powershell
$env:CIV5_TOOLCHAIN='C:\Dev\_Personal\_Mods\civ5\toolchain'
$env:CIV5_VP_SRC='C:\Dev\_Personal\_Mods\civ5\vp-src'
$env:CIV5_CL4_DISK_GATE_LOG='D:\<private-CL4-runs>\disk-gates.jsonl'
python host/cl4_probe/prepare.py
python host/build_x64.py --vp host/work/cl4/vp --major-civs 43 --jobs 2 --core --offline
python host/cl4_probe/build.py
python host/cl4_probe/run.py --out host/work/cl4/resume/probe-a
python host/cl4_probe/run.py --out host/work/cl4/resume/probe-b
python host/cl4_probe/regression.py --kind cl2 --bundle host/out/x64-43 --out host/work/cl4/resume/cl2
python host/cl4_probe/regression.py --kind cl3 --bundle host/work/cl4/cl3-baseline --out host/work/cl4/resume/cl3-baseline
python host/cl4_probe/regression.py --kind cl3 --bundle host/out/x64-43 --out host/work/cl4/resume/cl3-current
python host/cl4_probe/compare.py --baseline host/work/cl4/resume/cl3-baseline --current host/work/cl4/resume/cl3-current --first host/work/cl4/resume/probe-a --second host/work/cl4/resume/probe-b --out host/work/cl4/resume/comparison.json
```

For the additional T130 regression, run both CL3 bundles with
`--finish-edited-turn` and fresh output directories, then compare that pair with
the same helper. This is the inherited Forge/move/skip script, not C5a's separate
canonical Library/fortify acceptance script.

`prepare.py` preserves and hashes existing copies; it refuses a mismatch rather
than overwriting. The regression helpers require the preserved, hash-verified
CL2/CL3 bundles. `--offline` refuses a missing local Lua archive. The reference
probe uses the ordinary host load path and native interface getters, then
destroys its private Deal; it does not change the ordinary host executable.
The CL4 probe also replays its offered commands through the ordinary host and
checks copied save/database/source hashes before and after every process.
The final measured deployment is `host/work/cl4/qualified-bin-4/`: it retains
the full offline VP/host/Lua build and rebuilds the changed core translation
unit. Use its `--bundle` path for the recorded qualification; a fresh full build
from the final sources can instead populate the default output directory.

| C4b / C5a frontier | C4d integration route and remaining boundary |
|---|---|
| Observed 1, 67 scratch calls; C4-STATE-04 | Install UI before EUI includes; `UI.GetScratchDeal` is the actual cached DLL object. |
| Public ABI City/Unit/Plot; G02 | Native pushes plus validated selection/input snapshot; refresh borrowed entities after gameplay changes. Group/cycle/action commands and omitted-flag SelectUnit remain R12 dependencies. |
| Public ABI notifications; G03 | Drain callbacks, request rebroadcast, schedule native update, then deliver seven copied Added scalars/two Removed scalars. Activation/dismissal still require R12. |
| Observed 2; C4-MINIMAP-02/03 | Consume the renderer request and map-cell metadata; the renderer must supply the actual texture and four event numbers. |
| Public ABI InitLuaFramework; G12 | Bootstrap on the attached root before context registration; preserve the observed missing `VPUI_loader` error. |
| Lifecycle producer; G12 | Native autosave/dirty/popup callbacks are available. Client dispatch, synchronous gameplay listener ownership and original timing remain unqualified. |

Observed frontier items 3–6 (other client providers, source/XML resolution,
controls and rendering) are outside this engine bridge delivery. The result is
an engine-probe qualification, not acceptance of the unchanged in-game HUD.


## CL8

CL8 adds an opt-in surface for a retained attached Lua root while the CL5
interactive native fiber waits for a decision. The private x64 bundle is
`D:\civ5-cl8-20261012\out\cl8`; the frozen CL6 client bundle is unchanged.
[Evidence](../../stand/evidence/cl8-attached-client.json) separates owner-save
execution, repeatability, exact replay, and unmeasured client rendering.

Install CL4 UI, CL6 HUD UI, then the CL8 providers on the attached root **before
creating contexts or caching native functions**. The guards wrap native Game,
Map, Fractal and LuaTypes functions; previously cached unguarded pointers are
not a supported installation order. Use the existing shared `r1_lua.dll`.
All entry points stay on the opening OS thread. Existing ABI signatures,
ordinary idle operations, synchronous `end_turn`, and standalone callers retain
their meanings. No VP source or patch was changed.

| Additive C ABI | Contract |
|---|---|
| `civ5core_lua_install_pending(handle, root)` | Idle, attached root after CL4 UI; returns 1/0. Installs explicit native guards and the original diplomacy UI names. |
| `civ5core_lua_dispatch_pending(handle, L, callback_index)` | Returned interactive diplomacy only. Calls the function at this stack index with original `(speaker, state, text, animation, data)`; FIFO, 1 delivered / 0 empty / -1 error. Stack depth is preserved. A delivered event is consumed even if its client callback errors; the native decision remains unanswered. |
| `civ5core_lua_pending_response(handle, L, callback_index)` | Returned interactive diplomacy only. Runs one original button handler, stages its answer, and submits exactly one shared `player_v1` command if the handler succeeds. Returns 1/0 and preserves stack depth. This is a gameplay transaction, not rollback of arbitrary client UI globals. |
| `civ5core_pending_lua_operations(handle)` | Borrowed JSON of explicit reads, answers, UI helpers, response-only preparation, optional providers and mandatory-choice operations. |
| `civ5core_lua_connect_gameevents(handle, root)` / `civ5core_lua_disconnect_gameevents(handle)` | Idle, returns 1/0. Connect requires the guarded attached root and its existing C4l GameEvents namespace. Neither replaces listeners nor creates a second runtime. |
| `civ5core_lua_set_ai_progress(handle, root, callback_index)` | Idle function stack index, or nil to disconnect; returns 1/0. Called between native interactive-turn frames with one copied JSON progress string. |
| `civ5core_ui_select_city_at_plot(handle, x, y)` | Borrowed shared-command reply JSON. Requires CL4 + CL6 HUD UI; idle or returned mandatory human choice, never pending diplomacy or native execution. |
| `civ5core_lua_install_city_select(handle, root)` | Idle 1/0 installer of original `UI.DoSelectCityAtPlot(nativePlot)`, which submits the shared city command and returns no Lua values on success. Invalid/refused selection raises a Lua error. |
| `civ5core_lua_install_locale(handle, root)` | Idle 1/0 installer of native `Locale.ConvertTextKey` and `Locale.ToNumber`; preserves other Locale entries. |

The existing PreGame installer additionally registers `PreGame.IsVictory(index)`;
`civ5core_pregame` adds a `victories` array of `{index, enabled}` from loaded
ICvPreGame1. Indices must be integers in the actual victory registry. This new
read alone is admitted while waiting; old PreGame operations remain idle-only.
Locale number formatting uses the engine CL7 transform, including `#,##0`,
negative values and rounding. Lua ToNumber accepts bounded #/0/comma/decimal
patterns (up to nine fractional positions); unsupported patterns and nonfinite
numbers error. General typed CL7 formatting remains available through the old
idle-only C ABI. Only the loaded en_US profile was qualified.

### Pending diplomacy: exact permitted operations

The following native methods are admitted by name; permission is never inferred
from a Get/Is prefix. They still use the original native argument/type rules.
`Player` means an instance in `Players`, `Team` an instance in `Teams`, etc.

- **Game**: `GetActivePlayer`, `GetActiveTeam`, `GetGameTurn`, `GetGameState`, `GetGameSpeedType`, `GetDealDuration`, `GetPeaceDuration`, `GetNumActiveLeagues`, `GetActiveLeague`, `GetSpyThreshold`, `GetVassalageEnabledEra`, `IsGameMultiPlayer`, `IsHotSeat`, `IsInternetGame`, `IsOption`, `IsUnitedNationsActive`, `IsVictoryValid`, `GetMinimumVassalTurns`, `GetMinimumVoluntaryVassalTurns`, `GetResearchAgreementCost`, `GetRenewDeal`, `GetRenewDealGoldPerTurn`, `GetRenewDealResourceCount`, `IsExeWantForceResyncAvailable`.
- **Player**: `GetID`, `GetTeam`, `GetName`, `GetNameKey`, `GetNickName`, `GetCivilizationType`, `GetCivilizationShortDescription`, `GetCivilizationShortDescriptionKey`, `GetCivilizationDescription`, `GetCivilizationAdjective`, `GetLeaderType`, `GetPlayerColor`, `GetCurrentEra`, `GetApproachTowardsUsGuess`, `GetMilitaryStrengthComparedToUs`, `GetEconomicStrengthComparedToUs`, `GetNumTurnsLockedIntoWar`, `GetTreatyWillingToOffer`, `GetWarDamageValue`, `GetWarDuration`, `GetWarScore`, `GetWarWearinessPercent`, `GetHighestWarWearinessPercent`, `GetNumUnassignedSpies`, `GetSpyPoints`, `GetGold`, `GetGoldPerTurn`, `CalculateGoldRate`, `GetNumResourceAvailable`, `GetResourceExport`, `GetResourceImport`, `GetAlly`, `IsAlive`, `IsEverAlive`, `IsHuman`, `IsMajorCiv`, `IsMinorCiv`, `IsBarbarian`, `IsDenouncingPlayer`, `IsDenouncedPlayer`, `IsDoF`, `IsWantsPeaceWithPlayer`, `IsAITeammateOfHuman`, `WasResurrectedThisTurnBy`, `CalculateDefensivePactLimit`, `GetCachedValueOfPeaceWithHuman`, `GetDealMyValue`, `GetWLTKDResourceTT`, `GetDiplomacyOpinionTable`, `GetDiplomacyOpinion`, `CanCommitVote`, `GetCommitVoteDetails`, `IsCurrentDealOfferChanged`, `IsTradeSanctioned`, `IsResearch`, `IsShowImports`, `Cities`, `GetCityByID`, `GetNumCities`, `GetNumUnits`, `GetScore`.
- **Team**: `GetID`, `GetName`, `GetMaster`, `IsAtWar`, `IsHasMet`, `IsForcePeace`, `IsWarBlockedByPeaceTreaty`, `IsVassal`, `IsVassalOfSomeone`, `IsVassalLockedIntoWar`, `CanChangeWarPeace`, `CanDeclareWar`, `CanSetVassalTax`, `HasEmbassyAtTeam`, `IsResearch`, `IsTechTrading`, `IsDefensivePactTradingAllowed`, `IsAllowsOpenBordersToTeam`.
- **Deal**: `GetFromPlayer`, `GetToPlayer`, `GetOtherPlayer`, `GetStartTurn`, `GetDuration`, `GetEndTurn`, `GetNumItems`, `ResetIterator`, `GetNextItem`, `GetGoldAvailable`, `GetReasonsItemUntradeable`, `GetSurrenderingPlayer`, `IsPossibleToTradeItem`, `BlockTemporaryForPermanentTrade`.
- **City**: `GetID`, `GetName`, `GetX`, `GetY`, `GetPopulation`.
- **League**: `GetID`, `IsInSession`, `GetTurnsUntilSession`, `GetTurnsUntilVictorySession`, `GetCoreVotesForMember`, `GetPotentialVotesForMember`, `GetEnactProposals`, `GetRepealProposals`, `GetResolutionName`, `GetChoicesForDecision`, `GetTextForChoice`.

Additional pending UI reads are `UI.GetScratchDeal`, `UI.GetLeaderHeadRootUp`
and `UI.GetOfferTradeRepeatCount`; `UI.SetLeaderHeadRootUp(boolean)` changes only
the engine-owned leader-view flag. Optional `PreGame.IsVictory`,
`Locale.ConvertTextKey` and `Locale.ToNumber` are read-only in this window.
The existing copied-event drains, CL5 observation/legal/UI-state/turn-timer/answer
lifecycle and CL7 player_state keep their own published pending contracts. All other installed ordinary CL4/Lua operations
retain their refusal, including selection, notifications, saves, installers,
gameplay mutators, and `Player.GetMilitaryMight`.

Original answer calls map to one existing shared command, with legality checked
against the current pending description:

| Original Lua call | Shared operation / restriction |
|---|---|
| `UI.RequestLeaveLeader()` | `diplomacy_choice 0` for blank discussion/introduction; choice 1 for the supported mean-human warning. |
| `Game.DoFromUIDiploEvent(event, speaker, a, b)` | The pending work-with-us, cooperative-war or mean-response event only; speaker/target and choice must match its description. |
| `Players[pendingSpeaker]:DoTradeScreenClosed(true)` | `diplomacy_choice 0` for the current state-4 AI offer. |
| `UI.DoProposeDeal()` / `UI.DoEqualizeDealWithHuman()` | Pending accepted offer / counteroffer choices 1 / 2 only where offered. |
| Scratch `AddGoldTrade` / `ChangeGoldTrade` | `deal_gold`, validated giver and amount. |
| Scratch `AddGoldPerTurnTrade` / `ChangeGoldPerTurnTrade` | `deal_gpt`, exact native deal duration. |
| Scratch `AddAllowEmbassy` / `AddOpenBorders` | `deal_embassy` / `deal_open_borders`, exact participants and native duration where applicable. |
| Scratch `RemoveByType(type, giver)` | Resolve the matching current item index, then one `deal_remove`. |

A full original TradeLogic.OnBack calls `Deal.ClearItems` before refusing its
offer. Call that handler through `civ5core_lua_pending_response`. Within this
explicit transaction, scratch ClearItems is staged only for the pending state-4
offer; it must be followed by that speaker's `DoTradeScreenClosed(true)`.
The shared native decline performs the actual clear. Reads of the staged deal
are refused, rather than returning an invented cleared view. The subsequent
original `UI.SetOfferTradeRepeatCount(0)` and `UI.RequestLeaveLeader()` are the
same response's UI completion, not additional commands. A missing answer,
duplicate answer, wrong speaker, forbidden native operation or Lua exception
refuses the transaction before native submission. Direct ClearItems outside
this transaction stays refused. Resume/submit reentry from the handler is refused.

The original LeaderHeadRoot.OnClose and the **complete** TradeLogic.OnBack
state-4 branch answered the real `(9,12)` and `(16,4)` T128 decisions. The first
wire answer is `diplomacy_choice -1 9 0` in the user's short notation. Resume
continues the same native fiber, reaching R129 after the same 41 frames. The
probe's popup queue is client-owned test state, not a renderer or a success
stub. `CL8.LeavingLeaderViewMode` is an explicitly named copied engine event;
no original scene acknowledgement is fabricated.

The source audit also found apparently read-like functions which are **not
read-only**: `Player.GetTotalValueToMe` / `GetTotalValueToMeNormal` write deal
values through CvDealAI::GetDealValue; `IsTradeItemValuedImpossible` writes the
native valuation cache; `Deal.GetRenewDealMessage` invokes native valuation and
diplomacy message generation. They remain refused. Full TradeLogic population,
all alternative diplomacy states, all include/helper branches, and complete
rendered LeaderHeadRoot/DiploCorner contexts are NOT RUN. Ordinary scratch
participant setters, arbitrary trade item kinds and unrelated diplomacy events
are not opened by CL8.

### Synchronous hooks and AI processing

ICvEngineScriptSystem1 now enters the connected client's retained root
synchronously, using `GameEvents[name].Call/TestAll/TestAny/AccumulateINT/Accumulate`.
The client supplies its C4l aggregation and context ownership. Each method returns
one aggregate, nil when unhandled; it is not a `(handled, value)` pair. CallHook
initializes its boolean output to false; TestAll/TestAny preserve an unhandled
seed; accumulators add the aggregate to the incoming integer/float seed. Arguments
preserve native booleans, strings, ints, floats and nil. The stack is restored;
transport errors emit `CL8.GameEventsError` and report unhandled. Native-created
Lua threads share the same registry with a root-fallback environment; disconnect
releases retained references, and Lua-close disconnects before native teardown.
The inherited private query state remains in the same r1_lua module.

During a synchronous hook, the pending read list is allowed, plus
`Game.GetResourceUsageType`, `Map.GetPlot`, Plot `GetPlotCity/GetWorkingCity/
GetResourceType/GetPlotIndex`, City `GetOwner/GetName/GetGameTurnAcquired/
IsPuppet/IsResistance`, and Player `GetCityByID/AddNotification`. The last is the
explicit native notification effect required by original NotificationPanel
hooks. Other wrapped native Lua gameplay mutation is refused. This is not a
general C-ABI reentry barrier for hooks raised by an otherwise idle Lua query;
reentrant embedding calls in that case are NOT RUN and must stay outside hook
handlers. Original SetPopulation and
CityBoughtPlot handlers ran on the owner T128 turn; a PlayerCanConstruct veto
changed actual DLL eligibility and shared production acceptance, then removal
restored legal construction. This qualifies synchronous return consumption,
not every gameplay hook family.

AI UI callbacks get the read list plus `Game.GetNumGameTurnActive`, optional
read-only providers and existing safe copied-event drains. Commands and ordinary
CL4 mutation remain refused. Each callback runs in a temporary coroutine with a
100,000 Lua-instruction budget; an error is copied as `CL8.AIProgressError`, then
the native turn continues. Native C calls are cooperative and not preempted by
this Lua instruction budget. No callback is scheduled during the human wait,
and the human has no deadline. The probe exercised 43 successful callbacks,
one deliberate budget error, mutation refusals and exact standalone replay.

### City selection and pending snapshots

New shared wire: `1 ID TURN human_active PLAYER CITY_ID city_select X Y -`.
The boundary checks owned city identity/coordinates, active human turn and the
native city-screen block. Execution clears unit selection, selects the city and
plot, opens the city screen once, and holds its native timer semaphore once.
An empty non-puppet, non-razing city's queue calls actual `CvCity::chooseProduction`;
it does not choose a build or clear the mandatory production blocker. The native
result reports `production_requested`. The same boundary serves standalone and
attached clients. Existing CL4 `ui_select_city` stays selection-only.

At a returned **mandatory human choice**, the native method exception is only
Player.GetCityByID and City.Plot; the new UI.DoSelectCityAtPlot and UI.IsCityScreenUp
support the original CityView selection route. The common optional read-only
Locale/PreGame and leader/scratch helpers above retain their own permission.
This is a separate phase from pending diplomacy. Actual R129 empty production,
foreign/blocked refusal, repeated selection, timer semantics, unit clearing and
standalone command parity were measured; full rendered CityView is NOT RUN.

C5B-PENDING-SNAPSHOT is **FOUND**, with no normalization or VP patch. Original
Demographics.GetArmyValue calls Player.GetMilitaryMight for IDs 0..43. Its const
native getter calls updateMightStatistics through const_cast when the cache is
old, writing serialized might/cache-turn fields. An isolated owner-copy run
reproduced `volatile.state_hash_players = 1f2288e10c769211` exactly from baseline
`12e2f2aab57b597d`: 23 changed bytes in the player block, equal serialized length,
all bytes outside players equal, observations byte-equal. The four squad setters
and notification rebroadcast/update did not reproduce the difference. Idle
native getter semantics are preserved; the pending guard refuses this getter.
See evidence for source hashes, offsets, raw dumps and C5b trace identity.

### Reproduction and limits

Run directories are junctions into `D:\civ5-cl8-20261012`; use a new output name,
never delete a prior attempt. `host/cl8_probe/prepare.py` prepares hashed copies
from the read-only CL7 bundle and owner CL0 save directory, including the ignored
R12 astra save and CL4 inventory. The final runner checks every row's required
inputs before any native launch and rechecks per row. A missing path is NOT RUN
with a preparation reason, not FAIL. Optional absent files recorded as null by
the inherited mod catalogue are not required inputs. Files actually read are
hashed before/after. Native slots=1; no test process is killed.

Relaunches retain completed rows only after `host/cl8_probe/ledger.py` verifies
the final source/binary manifest, matching parent/row receipts, unchanged inputs
and report hashes, and reapplies the historical result validator. An interrupted
row is NOT RUN even when its worker left partial output. Fresh repetitions keep
separate directories and attempts; the original stopped ledger is preserved.

```powershell
python host/cl8_probe/build.py --name new-build --jobs 2 civ5core64 civ5core64-link-final
python host/cl8_probe/pending.py --out host/work/cl8/new-pending --ai-progress --full-handlers
python host/cl8_probe/canonical.py --attached host/work/cl8/new-pending --out host/work/cl8/new-canonical.json
python host/cl8_probe/hooks.py --out host/work/cl8/new-hooks
python host/cl8_probe/providers.py --out host/work/cl8/new-providers
python host/cl8_probe/city.py --out host/work/cl8/new-city
python host/cl8_probe/regressions.py --out host/work/cl8/new-ledger --workers 1 --deadline-utc 2026-10-12T14:20:00+00:00
```

Compiler/load admission requires free commit >=6144 MiB, final 43-civ link
>=8192 MiB, C free >=10 GiB, D free >=60 GiB and private D usage <60 GiB.
Failed gates wait 60 seconds and record the wait. Owner loads use
`CIV5_R1_JOURNAL_SUMMARY=2`, `CIV5_R1_JOURNAL_PERSISTENT=1`, `CIV5_R7_PERF=0`.
The lab export `civ5core_cl8_probe_hooks` is enabled only by
`CIV5_CL8_HOOK_LAB=1`; it is qualification instrumentation, not a client service.
No original executable, x86 engine, client renderer, installed game mutation,
fixture/pin replacement, process termination or deletion is part of this work.

With idle-audit deferral enabled, choice-only opening and each mandatory-choice
publication receive full readable `choice_SERIAL` checkpoints. The per-generation
serial does not consume a command ID; overflow or checkpoint failure refuses the
operation. Pending diplomacy and save-final audits remain unconditional.

## CL9

CL9 is an additive engine slice. The authoritative measured statuses, binary
identities and individual NOT RUN rows are in
[`cl9-m4-engine.json`](../../stand/evidence/cl9-m4-engine.json). An attached Lua
harness plays the client's role; original answer handlers and native state are
measured separately from full popup population and rendered client acceptance.

The private bundle is `host/out/cl9`, a junction to
`E:/civ5-cl9-20261016/host/out/cl9`. Its
`cl9-snapshot.json` publishes one gameplay/localization/dictionary identity for
both consumers. Copy that database pair for each generation. The IGE repair
applies eight missing localization XML actions in declared order and supplies
196 English rows; all 1224 gameplay tables and their schema are unchanged.
Every active mod declaration was audited. The completed historical cache has
no per-action execution journal: 281 SQL declarations were inspected without
replaying potentially non-idempotent gameplay SQL; two declared files are
absent, and dynamic addin database effects remain unqualified.
The omission is already in the copied localization database, before dictionary
extraction or native formatting. Its historical source was the game's merged
cache, not a repository action replay; why that cache omitted IGE is unproved.
Of six text-DB metadata tables, five are unchanged; only `sqlite_sequence`
advances, exactly by the inserted French/German/Spanish/Russian/Italian/Japanese
row counts. The only schema additions are `Language_zh_CN` and its unique index.
For 102 XML actions containing non-language entries, the old audit is only an
element inventory, not proof of row/schema action execution. Its `Table` and
`DeleteMissingReferences` labels are XML directives, not SQL table names; their
raw `exists:false` values must not be interpreted as missing database tables.

`civ5core_set_tutorial_settings` accepts a caller's read-only settings copy once,
before load. The source is the owner's `UserSettings.ini`, section
`TutorialSettings`, integer `TutorialLevel`. Missing, fractional, duplicate or
overflow values are errors. The configured `ICvEngineUtility1::GetTutorialLevel`
supplies exactly one integer to the original `TutorialEngine.lua`; an unset
service retains the old explicit failure behavior. The standalone equivalent
is `--tutorial-settings-copy`.

### Mandatory choices

After the normal attached-root setup, install CL6 HUD UI, CL8 pending, Locale,
PreGame and city-select providers, then `civ5core_lua_install_choices`. Install
before contexts retain native functions. `civ5core_begin_mandatory_choice`
exposes an already loaded active-human blocker without advancing a turn or
consuming a command sequence. Both this entry and `end_turn_interactive` return
the existing `pending_decision` shape with `decision_kind=mandatory_choice`.

Use `civ5core_lua_choice_response(handle, root, callback_index)` for the original
answer handler. Each original answer call stages one shared `player_v1`
command. Lua errors, forbidden operations and nested transactions submit
nothing. A successful handler submits its calls in order; a refused command
stops the remaining sequence and does not roll back earlier accepted commands.
Refresh state after a refusal. The JSON contains the last command response,
`choice_commands` and `unsubmitted`. Resume through the same interactive fiber;
human waits do not consume its engine deadline.

| Original call | Shared command |
|---|---|
| `Network.SendResearch` | `research_choice` (including free/stolen/shift tuple) |
| `Network.SendUpdatePolicies` | `policy` or `policy_branch`; tenets remain policies |
| `Network.SendIdeologyChoice`, `SendChangeIdeology` | `ideology_choice`, `ideology_switch` |
| `SendFoundPantheon` | `pantheon` or native reformation belief |
| `SendFoundReligion`, `SendEnhanceReligion` | `religion_found`, `religion_enhance` |
| `SendGreatPersonChoice`, `SendFaithGreatPersonChoice` | New `great_person_choice`, `faith_great_person_choice` |
| `Player.DoEventChoice`, `City.DoCityEventChoice` | `event_choice`, `city_event_choice` |
| `SendLeagueProposeEnact/Repeal`, `SendLeagueVoteEnact/Repeal/Abstain` | Corresponding `league_*` command, one per call |
| `Game.CityPushOrder` | `production_push` with original modifier flags |
| `UI.ActivateNotification`, `UI.RemoveNotification` | Existing notification command; mandatory dismissal still refuses |

The new reward envelopes are
`1 ID TURN human_active PLAYER -1 great_person_choice -1 -1 UNIT_TYPE` and the
faith equivalent. Native eligibility, reward counters, source prerequisites
and an owned spawn capital are required; the response must create one unit and
consume one reward. No direct Lua gameplay mutator is a fallback.

`civ5core_choice_lua_operations` returns the full explicit read/answer/UI lists.
The source list is in `lua_bridge_choices.cpp`, composed with CL8's existing
reads. Pending UI helpers are only head-selected-city, `DoSelectCityAtPlot`,
city-screen get/set, popup state and semaphore increment/decrement. Locale
conversion/number formatting and `PreGame.IsVictory` keep their bounded
permissions. All other wrapped native/UI/Network operations remain refused.
The appended x64 VP patch prevents lazy Great Work yield-cache writes only
inside these opt-in reads; the normal native/standalone cache path is unchanged.
Protected Lua failures restore the previous read scope.
The final readback probe compares 222 values covering 188 distinct allowed
names. Another 197 allowed names have no direct idle/pending value comparison
in that receipt and are individually NOT RUN in the choice evidence. Six
inherited allowlist names are unregistered; they are not success stubs.

Maya, archaeology, legacy diplomatic votes, the legacy minor-quest blocker,
human pending-deal, promotion, city-tile and city-fate popup paths are separately
named NOT RUN. Existing standalone commands do not qualify their original
pending popups. Full CityView population still has excluded dependencies such
as state-writing unhappiness forecasts and advisor/visibility mutations.

The launch reconciliation retains all 18 M4 `ABI_gap` rows in
[`reconciled-m4.md`](../cl9_probe/reconciled-m4.md). C7c's nine named groups have
the following bounded disposition; a supplied service does not imply that its
whole original window ran.

| C7c group | CL9 delivery / remaining CL10 boundary |
|---|---|
| CL-C4O-CASE | CL10: exact old Unicode/locale case tables are unavailable; no OS/current-Unicode substitute |
| CL-C7C-SESSION | D4 loaded/header metadata and capabilities; cloud, listing/retention and map preview are not engine services here |
| CL-C7C-READBACK | D3 explicit pending reads and D4 checkpoint projection; excluded state-writing reads stay refused |
| CL-C7C-POPUP-PRODUCERS | D3 named notification/typed-popup occurrences and D4 AutoSave requests; unreached producers remain NOT RUN |
| CL-C7C-GREAT-PERSON | D3 ordinary free/faith rewards; Maya Long Count and its separate history remain CL10 |
| CL-C7C-CAPTURE | Existing CL7 commands retained; original pending capture/OCC/legacy liberation not qualified, CL10 |
| CL-C7C-PRODUCTION | D3 blocking production answer and CityView popup entry; project purchase/full CityView dependencies remain CL10 |
| CL-C7C-ENDGAME | CL10: no reached owner endgame producer or extended-game occurrence |
| CL-C4O-TOURISM | D3 exact native yield-6 tooltip at the copied checkpoint; zero yield does not qualify nonzero formatting |

### Private persistence and fresh generations

| New C ABI | Contract |
|---|---|
| `civ5core_save_private(handle, root, path)` | Healthy active human or returned mandatory choice; v2 checkpoint and hash-bound metadata; never overwrite |
| `civ5core_read_save_header(root, path)` | Original layout-8 or private v2 metadata and integrity; no decompression or native load |
| `civ5core_import_save_copy(root, source, path)` | Copy an original save verbatim to a new private file; verify source/copy hashes |
| `civ5core_load_private(handle, root, path)` | Fresh generation before Lua attachment; load v2 and restore its hash-bound gameplay journals |
| `civ5core_validate_reload(handle, root, path, db, text, mods)` | Check current producer identities and fresh input copies before teardown; native payload is validated at load |
| `civ5core_enable_autosave_requests(handle)` | Enable native request delivery once, before load |
| `civ5core_take_autosave_requests(handle)` | Drain requests only at a saving-permitted human boundary; retain initial/postTurn, request turn/player and sequence |
| `civ5core_lua_prepare_reload(handle, root)` | Disconnect old services in the documented order, then permit only Lua/core close |

Private-root paths are absolute local-drive paths, shorter than 240 bytes, encoded
losslessly in Windows ANSI. Existing ordinary parent directories are required. Traversal,
device names, streams, reparse ancestors, existing outputs and sidecar collisions
are refused. Resolve worktree junctions to their physical private destination
before calling this service. Original import reads its source as a bounded regular
file and never writes through its path. A failed publication retains its new artifacts.
The engine has no implicit save folder, retention, cloud or map-preview service.
Header fields explicitly distinguish metadata from native-load validation.
The `.metadata` companion binds the checkpoint and each file in the new
`.journals` directory by SHA256. The explicit 25-file gameplay/callback journal
list has a combined 64 MiB bound. Private load preserves new native-load logs
as `.jsonl.load` artifacts and restores the checkpoint's exact bytes/presence;
it does not overwrite or delete an existing artifact. Call tracing, command and
request ledgers, performance measurements and qualification logs are excluded.
Command/request sequences start fresh as required by C7b. `save_trace.py` anchors
the uninterrupted command prefix to the saved header hash, then checks every
remaining native command field and client request token across both reloads;
only their generation-local sequence/ID changes. Raw command-ledger bytes are
not presented as equal.

Close client contexts, then prepare reload. The engine disconnects GameEvents,
pending responses/leader state, AI progress, city selection/input and Locale in
that order, balances its UI semaphores, and clears old delivery queues. Cached
old bindings refuse after preparation. Call `lua_close`, `civ5core_close`, make
fresh database copies, open/private-load a new generation and attach a fresh Lua root.
An error after preparation cannot resume the old generation. Runtime saves
remain bound to their producer identities; no core/EXE identity substitution is
performed. The client decides when to consume native AutoSave requests and
which private saves to retain.

### Measurement and reproduction

`CIV5_CL9_FAST_JOURNAL=1` snapshots the summary level at host/core open and resets
it at close. Without this explicit opt-in the historical dynamic environment
lookup remains. `civ5core_performance(handle, reset)` returns optional
`CIV5_R7_PERF=1` phase and journal counters at an idle boundary. Self times exclude
nested scopes; no scope spans a fiber yield. Native-update self time includes
uncovered adapter work and must not be presented as pure DLL CPU time.
Uninstrumented before/after rounds, instrumented attribution and synthetic
journal-level controls are distinct records.

Use the small scripts in `host/cl9_probe`: `choice_matrix.py`, `readbacks.py`,
`producers.py`, `organic.py`, `save_reload.py`, `choice_checkpoint.py`,
`performance.py` and `journal_controls.py`. Every run name must be fresh.
`regressions.py` uses CL8's receipt ledger with `--workers 1` and an explicit
final `--bundle`; prepare inputs first. Missing inputs and inherited cleanup or
process-termination tests are NOT RUN, never repaired during the queue.

The r4 disk policy supersedes the historical CL8 placement above: C free
>=30 GiB, E free >=100 GiB, combined CL9 E usage <80 GiB. Preserve the existing
`host/work/cl9` junction and count its moved data as well as the new E output
root. Compiler/load commit is >=6144 MiB; the 43-civ link requires >=8192 MiB.
Use jobs 2 with one heavy/native step at a time. A failed gate waits 60 seconds
and records each recheck. Normal owner loads keep SUMMARY=2, PERSISTENT=1 and
PERF=0; only the measured performance runs vary those settings.

## CL10

CL10 supplies bounded pending UI reads and idle HUD providers. The exact
[source table](../cl10_probe/audit.md), [machine-readable occurrences](../cl10_probe/audit.json)
and [native effect qualifications](../cl10_probe/effects.json) cover the C4j
winners, their selected includes and the CL9 mandatory-choice sources. This is
a conservative file closure, including conditional compatibility branches;
it does not claim that every site executes in one callback. The final
[evidence](../../stand/evidence/cl10-pending-reads.json) separates engine probes,
unchanged-client execution, old-bundle attempts and final-bundle regressions.

### Exact permission delta

Installed PreGame admits exactly `GetCivilization`, `GetCivilizationColor`,
`GetCivilizationShortDescription`, `GetGameSpeed`, `GetLeaderName`,
`IsInternetGame`, `IsMultiplayerGame`, and `IsVictory` during returned diplomacy,
mandatory choices and AI progress. Their existing loaded `ICvPreGame1` bodies,
return arity, IDs and missing-option rules are unchanged. The aggregate
`civ5core_pregame` stays idle-only. All 39 installed PreGame operations outside
this list, including `IsHotSeatGame` and `GetSlotStatus`, remain refused in
those windows. `IsHotSeat` and menu setters are not supplied by this bridge.

The three additional pure native reads are `Game.IsNetworkMultiPlayer`,
`Player.GetDominantPolicyBranchForTitle`, and `Player.IsTurnActive`. They extend
the existing shared read list. Permission is never inferred from a method
prefix, and source classification by itself does not grant permission.

The following eleven methods call their original native implementation, with
its cache effects, in the returned diplomacy or mandatory-choice UI window:

- `Player.GetTotalValueToMeNormal`, `Player.GetTotalValueToMe`,
  `Player.IsTradeItemValuedImpossible`, `Deal.GetRenewDealMessage`.
- `Player.GetUnhappinessForecast`, `Game.SetAdvisorRecommenderCity`.
- `Player.CanMajorBullyGold`, `Player.GetMajorBullyValue`,
  `Player.CanMajorStartProtection`, `Player.CountAggressiveMilitaryScore`,
  `Player.GetFriendshipChangePerTurnTimes100`.

These are published separately as `cache_reads`, not inserted into `reads`.
They remain refused during AI progress and synchronous GameEvents hooks. The
existing answer transactions, staged ClearItems restrictions, gameplay
mutator refusals and sequence/legality checks remain in force. A mandatory
popup uses the scratch object retained before opening; CL9 still refuses a
fresh `UI.GetScratchDeal` lookup in that window.

`CvDealAI::GetDealValue` changes deal valuation fields; trade item valuation
writes the value map/turn slice. Unhappiness forecast recomputes intermediate
unhappiness, restoring only its saved total. Advisor city selection rebuilds
recommendation vectors. Bully/protection/friendship reads can update military
might and path caches; aggression scoring can update the closest-city map.
The raw snapshot measures serialized state, not every live heap cache:
`CvDealAI::Serialize` itself has no serialized fields. A zero-byte snapshot
delta therefore does not establish absence of native cache writes. No
snapshot normalization, changed baseline or VP patch is used by CL10.

### Idle providers and formatting

The existing UI installer now supplies `UI.HasMadeProposal(player)` as the
native integer recipient (or -1), and `UI.ProposedDealExists(from,to)` as the
native boolean from `ICvGameDeals1`. Both are idle-only; IDs must be integral
0..63 with exact argument counts. No invented empty proposal state is used.

`civ5core_lua_install_mod_properties(handle, root, database)` installs
`Modding.AnyActivatedModsContainPropertyValue` on the attached idle root.
The caller supplies a private Mods/ModProperties database copy. It opens
read-only, validates activated ID/version identities, requires all loaded
gameplay mods, and also queries additional active UI-only mods. The native
query joins both ID and version, binds the requested name/value, and returns
one boolean. Other Modding entries survive. No implicit owner database is
opened; the unchanged client has not adopted this new installer.
The installer validates activated identities, but does not validate the
`ModProperties` schema. Self-review found that a prepare/bind/step failure in
the property query currently returns `false`, indistinguishable from no match
(`lua_bridge_mods.cpp:33`). The marked valid-schema probe passes; malformed
schema and SQL-error refusal remain NOT RUN and need a follow-up fix.

The installed Locale bridge uses additive `Civ5CL10Localize`: a missing
positional argument returns exactly one empty string for the whole formatted
result and records `CL10.Locale.MissingArgument`. Nested and forwarded
arguments follow this rule too. Existing `Civ5CL7Localize`, the copied
`civ5core_localize` API and ordinary standalone formatting retain their prior
meaning. This is not general recovery for every malformed format string.

`Locale.ToUpper`/`ToLower` resolve native text keys first and implement only
the qualified ASCII case mapping. Non-ASCII resolved text returns a Lua error;
exact historical Unicode/locale tables remain unavailable. CL-C4O-CASE stays
PARTIAL; no current OS/Unicode mapping is substituted. Locale is usable in the
existing safe read windows, with normal attachment/lifecycle guards.

### Reproduction and remaining boundaries

`host/cl10_probe` owns the audited lists and probes. `pregame.py` compares idle,
pending, progress and marked mandatory values and enumerates every unlisted
PreGame function. `cache.py` measures every before/after raw byte, refuses the
unlisted native inventory, and replays the same reads/answers in a separate
stdio host. `cache_contexts.py` checks mandatory reads and hook refusals.
`providers.py` checks the real providers, argument/phase refusals and formatter.
The snapshot export and `cl10_cache_probe` protocol require
`CIV5_CL10_READ_LAB=1`; ordinary host callers do not receive this protocol.
Read indices outside 1..11 and malformed indices refuse.

`client.py build --name NAME` invokes the unchanged `python client/build.py`.
After `prepare_client.py`, `client.py m3 --name NAME --reuse-m1 M1_NAME` invokes
the unchanged C5d driver with `--no-build --resume --m3`. Tracked client sources
are hashed before/after. The frozen C4i whole Mods DB blob was unavailable;
the separate CL10 preparation qualifies current DATA query/order equivalence
and all selected source identities, without weakening the old blob guard.
It does not prove original activation chronology or client acceptance.

The CL9 handoff remains bounded: Maya, original capture/OCC/legacy liberation,
complete CityView/project purchase and original endgame producers are not
qualified by these new reads. M4-G10/G11 are not closed by a cache probe.
The audit leaves `Player.GetOpinionTable` transitively unqualified/refused,
native NYI `Game.GetName` refused and absent compatibility methods unavailable.
The opinion closure calls three `GetScenarioDiploModifier1/2/3` script
accumulators and, conditionally, `GetDiploModifier`; it needs callback-effect
qualification as well as review of its native score helpers.

Final regressions use `regressions.py --workers 1 --bundle host/out/cl10` and
an explicit UTC admission deadline and `--only` selection (excluding the
unavailable frozen CL2 bundle). The evidence retains the full command.
Prepare every input before starting; CL5
interactive/cancel, CL8 pending/original handlers/progress and CL9 pending
rows run first. `--cl10` enables only the named permission deltas; historical
defaults are preserved. Missing-input, unsafe cleanup/termination and
budget-unadmitted rows are named NOT RUN. All output/copies live under
`E:/civ5-cl10-20261016` through this worktree's junctions, total below 80 GiB.
Before compilers/loads require free commit >=6144 MiB, before the 43-civ link
>=8192 MiB, and before builds/loads/large writes C free >=30 GiB and E free
>=100 GiB. Failed gates record 60-second waits. Jobs are capped at 2, with one
native slot and SUMMARY=2, PERSISTENT=1, PERF=0 for owner-save copies.

## CL11

CL11 supersedes CL10's non-ASCII case refusal, unqualified opinion read and
ModProperties SQL-error behavior. The implementation and receipts are bounded
by [cl11-case-opinion.json](../../stand/evidence/cl11-case-opinion.json).
No existing ABI export is removed; client integration remains separate.

### Full case mapping

`Locale.ToUpper` / `ToLower` and formatter `{1: upper}` / `{1: lower}` resolve
the string argument's text key first, then perform strict UTF-8 -> UTF-16 ->
full-string contextual case mapping -> UTF-8, without normalization. The
generated Unicode 5.1.0 table covers expansions, Greek final sigma, Turkish/
Azeri and Lithuanian contexts, and supplementary letters. Later Mtavruli and
Cherokee small letters retain their old-table identity. Invalid UTF-8, NUL,
and input/output over 1 MiB refuse. Existing argument/mode and dictionary
boundaries remain; the loaded dictionary/formatter is still en_US. No general
locale-switch or dictionary-loader API is added.

All 33 C7c vectors were evaluated against ten official UCD versions. Versions
5.1 through 7.0 fit; 5.1 is the earliest fitting candidate, **not uniquely
identified original binary data**. Each download URL/hash was recorded before
parsing. The committed [generator](../cl11_probe/generate_case.py),
[manifest](../cl11_probe/ucd-manifest.json) and [case audit](../cl11_probe/case.md)
retain the selection and limits. Non-root locale tests use an opt-in scoped
formatter lab; production Locale uses its actual active formatter locale.

### Pending opinion callbacks

`civ5core_pending_lua_operations` adds
`"callback_reads":["Player.GetOpinionTable"]`. The receiver must be the
current pending leader, the target the pending recipient, and an optional
third argument a boolean. Idle native behavior is unchanged. This permission
does not extend to AI-progress, synchronous hooks or mandatory-choice windows.

The full [native composition audit](../cl11_probe/opinion.md) includes all
three scenario accumulators, the optional filtered `GetDiploModifier` registry,
score helpers, localization, ordering and value labels. The two real T128
leader windows, original close/back handlers and T129 continuation pass on
the owner DB copy and a separately marked optional-registry copy. Twenty
complete raw snapshot pairs have **zero changed bytes**. Caller Lua handler
state and journals can change; this is not a claim that arbitrary Lua code
has no effects outside serialized game state.

During this read, existing hook guards additionally refuse notifications,
UI answers, leader-root/offer mutation, scratch publication and embedding
reentry. Recursive opinion/cache/mutation calls remain refused. The protected
scope is restored on Lua failure. Historical defaults are unchanged;
`--cl11 --cl10` explicitly selects the newly audited pending refusal profile.
The optional fixture uses a literal Description: arbitrary newly parameterized
Descriptions still hit the existing missing-argument guard during DB metadata
loading. That limit is retained, not bypassed by this qualification.

### ModProperties and reproduction

The installer validates a real `ModProperties` table with `ModID TEXT`,
`Version INTEGER`, `Name TEXT`, `Value TEXT`; malformed tables/views refuse.
Prepare, either bind and step failures raise errors. Only completed iteration
means no match. Tests cover malformed schemas, failed registration/retry,
both bind parameters, actual SQLite lock failure, recovery and a schema change
after installation. See [the installer audit](../cl11_probe/mods.md).

The only added native exports are disabled-by-default test entries
`Civ5CL11CaseProbe` and `civ5core_cl11_probe_mod_sql_fault`; they require their
respective `CIV5_CL11_CASE_LAB=1` / `CIV5_CL11_MODS_LAB=1` switches. They are not
new client providers. Production APIs retain their signatures and ownership.

Use `python -B host/cl11_probe/cases.py --name <fresh-name>`, `mods.py` with
the same name option, and `opinion.py` with/without `--optional`. The final
bundle is `host/out/cl11`, physically under `E:/civ5-cl11-20261016`. The client
harness copies every tracked client source byte-for-byte to that E area,
builds there and invokes the unchanged `client/tools/c4b_check.py --m3` path.
It does not create or edit worktree `client/**` files or output junctions.

`regressions.py --workers 1 --bundle host/out/cl11 --out
host/work/cl8/<fresh-name> --deadline-utc <ISO-UTC>` prepares all row inputs
first and orders the 87 CL10 NOT RUN rows before the other 73. Missing inputs,
unsafe inherited cleanup/termination, unavailable native actions and budget
limits remain named NOT RUN. `ledger.py` verifies final source/binary hashes,
parent/child receipts, inputs and historical validators. No normalization or
success stub is used. All compilation/load/write gates retain CL10 thresholds:
6144 MiB free commit, 8192 for the 43-civ link, C >=30 GiB, E >=100 GiB, task
usage <80 GiB; wait 60 seconds on failure. One native slot, jobs ceiling 2,
owner-save environment SUMMARY=2/PERSISTENT=1/PERF=0. No new VP patches.

## CL12

**Package status: PARTIAL.** `host/out/cl12` contains the rebuilt host/core and
runtime libraries, but retains the accepted CL11 gamecore byte-for-byte: the
8192 MiB link gate was unavailable when the regression bundle was frozen.
Its matching gamecore PDB is unavailable. The nested-text fix below is source
and library-vector work only; the delivered gamecore still emits the raw
Netherlands key. Integrated formatter and full unchanged-client M3 acceptance
are not established by this package.

CL12 extends the existing installers and keeps the public C signatures and
response transaction semantics. The [bounded evidence index](../../stand/evidence/cl12-state12.json)
identifies each measured bundle, raw pair, standalone replay, unchanged-client
run and final regression receipt. Source qualification is in
[the audit](../cl12_probe/audit.md); reproduction commands are in
[the probe guide](../cl12_probe/README.md). Provisional measurements are not
final-bundle regression acceptance.

The final unchanged client hits Back's original handler, but the answer
transaction fails after nested LeaderHeadRoot/NotificationPanel reentry. The
source-correlated boundary is response-time `UI.HasMadeProposal`, still excluded
by the current callback-read contract. The minimal probe's two original answer
bodies do not exercise that full show/hide chain. Provisional command completion
also retained nested callback errors and is not acceptance of the entire Back
flow. These failures are indexed separately from the successful five-subscriber
message dispatch; no sticky refusal or staged-clear guard is waived.

In a returned state-12 diplomacy window, `Deal.ClearItems` is admitted only
on the exact UI scratch receiver with no additional arguments and outside
`civ5core_lua_pending_response`. Original TradeLogic clears this UI buffer
when the message is not a trade screen; it does not reject an offer there.
The scratch allocation is outside the native proposed/current/historical
deal serialization. The nonempty fixture removes its one gold item and the
raw state remains byte-identical; matching standalone reads qualify the
effect, rather than relabeling ClearItems as a pure read. In state 4, the
existing staged ClearItems still requires the matching original offer refusal.

`Player.GetEspionageSpies` is a separate `callback_reads` operation, restricted
to the current recipient and receiver-only arity. It returns the original
dense table, skipping terminated spies without renumbering `AgentID`. Native
rank/state/name, assignment, progress and network-point composition are
documented in the audit. The owner save's empty table is measured. The optional
marked nonempty in-memory fixture has a separate status in the evidence index;
active-city branches are not inferred from an empty read.

Full delivery also reaches NotificationPanel's audited 22 native reads plus
`UI.HasMadeProposal`, enumerated in `cl12_probe/civ-list-reads.json`. These are
callback-only additions, not hook/progress/mandatory permissions. The proposal
query scans native proposed deals for the recipient. `CanMajorWithdrawProtection`
remains refused because it can dispatch a GameEvent and was not reached here.

State-4 TradeLogic initializes the same scratch deal's participants. Its
`SetFromPlayer(recipient)` and `SetToPlayer(speaker)` are additional
`callback_effects`, allowed only on that receiver, in state 4 and outside a
response. `UI.IsAIRequestingConcessions()` reads the existing engine UI flag;
the existing UI installer publishes it at idle and returned diplomacy. It
does not fabricate a default or expose a setter. Wrong arguments, receivers,
states and unsupported callback scopes retain explicit refusals.

DiploTrade's nested original Tutorial callback additionally reads
`Game.GetTutorialLevel`, `Game.IsStaticTutorialActive` and `Game.IsPaused`.
These callback-only reads return the configured CL9 setting and two stored
native flags. A separate raw/value pair covers them; CL12 does not invent a
tutorial setting when the existing pre-load configuration was omitted.

The formatter source's implicit `Localization::String(key)` argument resolves
an uncomposed, form-free `TXT_KEY_` token before substitution, matching the
existing char-pointer/Locale path. The nested civilization/leader vectors
include the France message with **The Netherlands**, ordinary literal text
and missing-key fallback. Composed Strings and grammatical forms preserve
their previous paths. Five library-only vectors pass. The integrated DLL/client
text test is NOT RUN because this changed object is not in the frozen gamecore.

For this owner **Post-turn T128** input, loading restores an already-ended
human turn. Open `CvPlayer::setTurnActive(false)` saves before deactivation;
native `CvGame::update` / `updateMoves` / `CheckPlayerTurnDeactivate` continues
that state, activates the following AI players and stops on diplomacy. The
frame-only laboratory run omits the adapter's End Turn command and matches
the ordinary driver's raw boundaries through T129, including standalone replay.
Calling `civ5core_end_turn_interactive` immediately after this load is therefore
the existing gameplay-equivalent continuation for this fixture. It is a client
load-scheduler responsibility to make that call without waiting for user input,
continue the same suspended operation after original answers, and stop at the
returned human/mandatory-choice boundary. `civ5core_load_save` itself remains
synchronous initialization and does not secretly launch an update loop.

The ordinary driver has an additional adapter `sendTurnComplete` / interface-mode
trace; byte-equal native state does not mean identical trace ordering or qualify
an arbitrary mid-turn save. The laboratory `CIV5_CL12_RESUME_LAB=1` switch is
not a client API. No general auto-end policy is introduced.
The frame-only control still calls `UpdateTestEndTurn`; its traces establish
that this call issued no automatic turn-completion message in the measured run.
Direct inspection through the new turn-flag lab export remains NOT RUN because
the frozen gamecore does not contain that export.

The source emits `ui.PublishActivePlayerTurnEnd` during human deactivation.
Original ActionInfoPanel's active-player-turn-end handler selects PLEASE WAIT;
its dirty handler also waits when the active human is no longer turn-active.
Retained A5 shows transient T128/NEXT TURN, then PLEASE WAIT/AI processing,
then France without an End Turn input. C5h must route the actual event and state
to the original HUD; setting a label alone does not implement this contract.
No claim is made about the closed executable's internal scheduler implementation.

CL12's private E area has a **40 GiB** cap, C >=30 GiB and E >=100 GiB write
gates. Compile/link admission is 6144 MiB free commit, or 8192 MiB for the
43-civ gamecore link; native process admission is 4096 MiB. With the CL12 task
environment, cooperative in-process checks retain a 1024 MiB floor, with logged
60-second waits. The frozen DLL additionally retains its inherited **6144 MiB**
guards in both `civ5core_open` and `civ5core_load_save`. The runner waits before
those calls; the lower task floors do not bypass this binary requirement.
Twenty-seven attempts reached that open refusal before GameCore existed. Their
raw FAIL receipts remain available, but verified empty command/state records
and absence of engine outputs classify them as NOT RUN in the CL12 ledger.
They do not replace the two earlier completed gameplay-comparison failures.
Historical regressions use one native slot, prepared declared
inputs, final source/binary receipts and explicit `--cl12` expectations. Missing
inputs or incomplete verification remain named NOT RUN. No new VP patch is added.

## CL13

CL13 completes the response window that CL12 left at the original Back. The
public C signatures are unchanged; `civ5core_pending_lua_operations` gains the
additive keys `response_reads` and `after_staged_clear`. The bounded
[evidence](../../stand/evidence/cl13-response-window.json) indexes each run,
raw pair, bundle identity, gate log and regression receipt.

### Response-window reads

The original answers execute their nested hide/show chains inside
`civ5core_lua_pending_response`. State 12 is answered by VP DiscussionDialog
`OnBack` (C5e): `UIManager:DequeuePopup` synchronously re-enters
LeaderHeadRoot/NotificationPanel `UpdateCivListNow`, then `UI.RequestLeaveLeader`.
State 4 is EUI TradeLogic `OnBack`: staged `ClearItems`,
`Players[16]:DoTradeScreenClosed(true)`, `UI.SetOfferTradeRepeatCount(0)`,
`DequeuePopup` (TradeLogic hide -> `TryDismissTutorial`, LeaderHeadRoot show ->
`EUILeaderHeadRoot` -> `UpdateCivListNow`) and the follow-up leave.

Enumerated from the installed sources and the CL12 trace, the reads reached in
that window are: the 22 audited NotificationPanel `callback_reads`, recipient
`Player.GetEspionageSpies`, `UI.HasMadeProposal`, `UI.IsAIRequestingConcessions`
and the three Tutorial reads (`Game.GetTutorialLevel`, `IsStaticTutorialActive`,
`IsPaused`), plus CL8 pure reads (`Players`/`Teams` iteration). Before CL13:

- `UI.HasMadeProposal` and `UI.IsAIRequestingConcessions` excluded an active
  response (CL12's measured stop at NotificationPanel.lua:1591). They are now
  admitted there with the same recipient/arity rules as the pending window.
- After a staged `ClearItems` every native call except the matching refusal
  was refused, so the state-4 dequeue chain could not run. Now non-`Deal` CL8
  reads, `callback_reads` and recipient `GetEspionageSpies` remain admitted after
  the staged clear, provided no argument is the (still uncleared) scratch deal.
  `Deal` receivers, cache reads, mutations, scratch arguments, second answers and
  unrelated closes stay refused and invalidate the transaction atomically.

`UI.ProposedDealExists` is not reached: its two NotificationPanel uses
(lines 1255/1257) are in the civ-list tooltip handler, not in `UpdateCivListNow`;
it stays idle-only. `Matchmaking.GetHostID`/`Network.IsPlayerHotJoining` are
multiplayer branches; `CanMajorWithdrawProtection` is reached only under an
active pledge (none in the owner save) and stays refused (it can dispatch a
GameEvent). PreGame/Locale installers did not exclude responses and are unchanged.

### Engine memory gates

`civ5core_open` and `civ5core_load_save` previously refused below a flat
6144 MiB free commit. They now apply decision 113: **4096 MB** to open/load a
native engine. The refusal remains an explicit core error
("free system commit below 4096 MB for native open/load; wait 60 seconds and
retry") and is written to stderr; when `CIV5_ENGINE_MEMORY_LOG` names a file
every check (phase, PID, time, free commit, CommitLimit, minimum, admitted) is
appended there, never into the compared output directory. The 1024 MB floor
inside a running process remains the cooperative running gate; no other flat
6144 check exists in host/core. `host/memory_gate.py` waits 4096 before
`cl3-open-*`/`cl3-load-*` under the CL13 profile; the CL12 profile keeps 6144
for its frozen core.

### Gamecore relink and delivered text

`host/cl13_probe/prepare.py` copies the retained CL10 recipe/objects and the
current open VP sources to `E:/civ5-cl13-20261017`, applying the 21 tracked x64
patches in order; `refresh_aborts.py` drops CL10's obsolete
`PushArgument(float)` abort thunk (as CL12). `build.py --name build-01` then
compiles `db_x64`, `host`, `civ5core64`, `cl4_native`, `r1_closed_data` (CL12's
nested-text fix) and links Lua, SQLite, the host exe, the core and the 43-civ
`CvGameCore_Expansion2` link. All ten commands exit 0. The link gate is the
brief's 6144 MB; it waited 57 logged minutes (free commit 541..4426 MB) and was
admitted at 9.7 GB after the Z: pagefile expanded: CommitLimit 43,028 MB before,
48,840 MB around the link (`commit-limit.jsonl`). Nothing was killed.

`localization.py` on the final bundle compares the integrated native
`Localization::String` export, attached `Locale.ConvertTextKey` and the five
CL12 vectors: all equal. The unchanged client's France message (9,12) is
"Your friendship with The Netherlands is an example to us all, ..." — byte-equal
to the original's displayed sentence (CL12-NESTED-TEXT.01, retained A5 text).

### Bundle

`finish.py` packages `E:/civ5-cl13-20261017/host-out/cl13` (Fable moves it to
`E:/civ5-bundles/cl13`): six AMD64 binaries, five matching PDBs, four import
libraries, the manifest, `build.json` (`completed: true`) and `SHA256SUMS` with
bare file names. This is an incremental open-engine rebuild over hashed retained
CL10 VP objects, not a fresh full VP compilation; zlib is copied.

| File | SHA256 |
| --- | --- |
| civ5core64.dll | e80edbea8dfb53a6c646733d99a9ed3bbd62be84afb74aa4038637009de89a53 |
| CvGameCore_Expansion2.dll | 5acc5e0262b8cf1e27d50ffc1f89ef5a4b3b80ef6810e53ab147dcb5c21dc51c |
| r1_lua.dll | 6811db727c896efb19382eb282d9cf5827f845fdf0558f085b55ca6633f5f35c |
| r1_sqlite.dll | 2e6fcab7bcb5286940a5d66f57ecfdb23db8ae8cf0699e43ff5c0945abc79c76 |
| zlib1.dll | cb7ab3788d10940df874acd97b1821bbb5ee4a91f3eec11982bb5bf7a3c96443 |
| civ5host64.exe | 2ccc457560f093168d168770b19eddf523728a8e8771dff7b411a23704677ad9 |

### Measurements and limits

Final-bundle native probe `state13-03` (attached core + standalone replay): see
the evidence for every pair hash. The unchanged client (`cl13-m3-01`, and
`cl13-m3-02` after the existing C7d x2 font selection in private profiles)
gets Back accepted (`diplomacy_choice 9 0` through `civ5core_lua_pending_response`)
and reaches (16,4) with all subscribers complete; it then stops on its own
C5B-CONTROL REFUSE match although the screen is drawn. R129/H130 through the
client remain NOT RUN for CL13. Regressions: `regressions.py --workers 1
--bundle host/out/cl13 --deadline-utc 2026-10-17T15:00:00Z` and `ledger.py`
give 66 PASS / 0 FAIL / 94 NOT RUN; `cl8-*` rows are past the budget cut.
Reproduce with `host/cl13_probe/{prepare,refresh_aborts,build,finish}.py`,
`state13.py --name N`, `localization.py --name N`, `client.py layout|build|m3-direct`,
`fonts.py`, `deploy_client.py`, `regressions.py`, `ledger.py`, `evidence.py`;
set `CIV5_CL13_BUNDLE` to an absolute path (probes change directory).

## CL14

CL14 completes the state-4 answer that C5h's unchanged client reached on the
CL13 bundle: the original EUI TradeLogic Refuse (`OnBack`, TradeLogic.lua:517)
inside `civ5core_lua_pending_response`. Public C signatures are unchanged;
`civ5core_pending_lua_operations` keeps its keys and only the
`after_staged_clear` text grows. The bounded
[evidence](../../stand/evidence/cl14-refuse-chain.json) indexes runs, raw pairs,
identities, gate logs and the regression ledger.

### Eager clear at the original point

The original `OnBack` calls `g_Deal:ClearItems()` **before**
`UIManager:DequeuePopup`, so the nested LeaderHeadRoot show(false) ->
`LuaEvents.EUILeaderHeadRoot` -> NotificationPanel `UpdateCivListNow` chain
always reads an empty UI scratch deal. CL8-CL13 staged that clear as a flag and
refused every read of the still-filled deal, which stopped C5h at
NotificationPanel.lua:1526. Two variants were possible: emulate an empty view
for each Deal read, or perform the clear at the original point with an atomic
undo. CL14 takes the second, because it can be measured as equal without
re-deriving any CvDeal rule: the reads run on the real native object in exactly
the original state.

- The staged `ClearItems` (same preconditions as before: the exact scratch
  receiver, no extra argument, state 4, no prior clear or answer) first copies
  the scratch deal into a backup (`ICvGameDeals1::CreateDeal` +
  `ICvDeal1::CopyFrom`; `CvDeal::operator=` copies every member), then runs the
  native `ClearItems`.
- A refused response (any refused call, Lua error, no answer, failed submit)
  copies the backup back over the scratch deal; an accepted one drops it. The
  deal counter and the deal list are not serialized (`CvGameDeals` writes neither),
  and the native refusal command clears the scratch deal as well (`trade.h`), so
  an accepted answer ends in the same state as before.
- After the clear, pure CL8 `Deal` reads whose receiver is the scratch deal are
  admitted, as are non-Deal reads that take it as an argument. The trace and the
  installed sources give one Deal read in this chain: `Deal.IsPossibleToTradeItem`
  at NotificationPanel.lua 1526 (gold), 1531 (GPT), 1543 and 1560 (resources,
  both directions); line 1511 is commented out, and the `GetOtherPlayer`/iterator
  uses (867-871) belong to the tooltip handler. The minor-civ rows then reach
  `Player.CanMajorBullyGold` (CityStateStatusHelper.lua:203 via
  `UpdateCityStateStatusIconBG`). This CL10 cache read is already admitted in the
  state-12 response and the pending window; it is now admitted after the clear
  too. The other cache reads in CityStateStatusHelper (`GetFriendshipChangePerTurnTimes100`,
  `CanMajorStartProtection`, `GetMajorBullyValue`) are tooltip-only and stay
  refused after the clear.
- Unchanged: Deal mutations, a second `ClearItems`, cache reads that take the
  deal (`GetTotalValueToMe`), wrong-speaker or duplicate `DoTradeScreenClosed`,
  a second `RequestLeaveLeader` and every unlisted call refuse and invalidate the
  transaction atomically. Nothing is submitted, and the scratch deal is restored.

### Measurements

The native probe `host/cl14_probe/state14.py` runs on the final bundle (attached
core plus standalone replay) and keeps CL13's checks. For state 4 it adds the
NotificationPanel scratch-deal reads and the minor-row `CanMajorBullyGold` to the
in-response chain. On the final bundle (`state14-08`), inside the answerless
response the deal reads `items=0`, `next=nil`. `IsPossibleToTradeItem(gold)`
returns true for all 13 met majors, where the same read on the filled deal (two
open-borders items and a GPT item) returns false for all 13. Without the clear,
the ribbon's gold column would therefore differ from the original. The
resource answers and `CanMajorBullyGold` are equal in both views. The raw pair changes 0 serialized bytes, and the scratch dump
afterwards equals the dump before. Nine atomic refusals each change 0 bytes,
leave the request log unchanged and restore the dump. Installed TradeLogic
`OnBack` submits `1 3 128 diplomacy 0 -1 diplomacy_choice 16 0 -`, and the chain
values inside the accepted answer equal those of the refused one. The run ends
at T129 `pending_decision`/`mandatory_choice`, blocking_type 2, and the
standalone host replay is byte-equal.

### Bundle

`host/cl14_probe/finish.py` packages `E:/civ5-cl14-20261017/host-out/cl14`.
build-01 rebuilt `db_x64`, `host` and `civ5host64`; build-02 rebuilt `civ5core64`
from the final sources. `CvGameCore_Expansion2`, `r1_lua` and `r1_sqlite` (DLL,
PDB, import library) are CL13's, reused byte-for-byte by hash
(`CvGameCore_Expansion2.dll` 5acc5e02...), because their sources are unchanged:
there is no gamecore relink and so no 43-civ link gate. No VP patch was added.

### Unchanged client and the R129 path

The unchanged client built from this worktree (client.exe 877a0e5f..., CL13
recipe `client.py layout|build|m3-direct`, P2 physical, C7d x2 fonts in private
profiles) on build-02's core (`cl14-m3-02`): the original Back answer is accepted
(`9 0`), and the original Refuse enters the response. The whole nested chain
completes, and `civ5core_lua_pending_response` **accepts `16 0`**. The client's
load scheduler continues, and the engine returns the contracted R129 boundary:
T129 `pending_decision`, `mandatory_choice`, blocking_type 2, legal phase
`human_active`. The client stops there with its own "C5d unexpected decision:
null": its M3 loop accepts only the two diplomacy decisions while `m3_pending`
is set, so the production notification, CityView, the fortifies and H130 are
not reached through the client. This is client work (C5i/C5h). On build-01
(`cl14-m3-01`) the same client stopped at CityStateStatusHelper.lua:203, which
is what led to the `CanMajorBullyGold` admission.

The native tail of `state14.py` covers the rest of the M3 script on the final
bundle. `UI.DoSelectCityAtPlot(Rome)` makes the city screen come up. The original
CityView `Game.CityPushOrder(city, 1, Library, ...)` goes through
`civ5core_lua_choice_response` and submits
`production_push 1 0 BUILDING_LIBRARY`. `end_turn_interactive` completes the
suspended T128 operation (T129, `human_active`). Fortify 1002, 1003 and 1758 are
accepted, and End Turn returns at **T130** (`pending_decision`/`mandatory_choice`,
blocking_type 2). No new engine admission is needed on this path. The fortifies
and End Turn use the core's legal commands, not the original UnitPanel or
ActionInfoPanel Lua, because the client does not reach those controls. The live
C5e refusal rules (Escape, stale, duplicate, wrong speaker) are measured natively
only: duplicate close, wrong-speaker close, second clear and second leave refuse
atomically. Live measurement in the client is NOT RUN, because its loop stops at
R129.

### Regressions and memory gate

`regressions.py --workers 1` runs on the final bundle in this order: rows on
the response/deal surface (`cl8-*`, `trade-*`), then CL13's other NOT RUN rows,
then CL13's 66 PASS rows. `ledger.py` verifies the receipts against
`final-source-manifest.json`: **20 PASS / 2 FAIL / 138 NOT RUN**. All seven `cl8-*` rows ran; six PASS and `cl8-refusals` FAILs. All 13 `trade-*` rows PASS except `trade-accept-hostile`, whose engine open refused at 4044 MB before GameCore loaded (admission, not gameplay; its rerun did not fit the budget). Also PASS: `cl5-cancel` and `cl3-t129`. Fifteen `cl9-choice-*` rows stopped at the harness's bundle-path assertion (`CIV5_CL14_BUNDLE` unset) after 0.2 s, before any native step; they are NOT RUN with their raw FAIL receipts kept. The rest are NOT RUN by budget.
`cl8-refusals` fails on a pre-CL12 expectation. Its UI inventory expects
`pcall(UI.HasMadeProposal, 0)` to refuse, but since CL12/CL13 that is a listed
callback read for the pending recipient (`callback_reads`, `civ-list-reads.json`).
CL14 does not touch it, and the row was NOT RUN in CL12 and CL13. Its
expectation needs a CL12-profile allowance: editing the receipt's input after
the run would invalidate the ledger, so the file is left unchanged here.
`host/memory_gate.py` applies decision 118; open/load phases also require raw
free commit >= 4096 because the engine's own check (unchanged) counts only that.


## CL15

CL15 is the engine side of R129: the mandatory production choice that the
T128 continuation returns at T129 (`pending_decision`, `mandatory_choice`,
blocking_type 2), answered through the **original** Lua chains the client runs.
Public signatures are unchanged; every change turns an existing refusal into an
admission inside the returned mandatory-choice window only. The bounded
[evidence](../../stand/evidence/cl15-r129-chains.json) indexes the probe, raw
pairs, commands, the unchanged-client run, the bundle and the regression ledger.

### Admissions in the returned mandatory choice

The window is `cl9ChoiceWindow()` (suspended turn fiber, no diplomacy pending,
caller fiber, no hook/progress) **and** no answer transaction active
(`cl15ChoiceIdle`). Before CL15 these ABI calls refused there with "core calls
cannot reenter an engine operation" — the stop C5i build 08 measured at the
client's R129 refresh:

- `civ5core_ui_read`, `civ5core_hud_ui`, `civ5core_ui_notifications`,
  `civ5core_notification_can_dismiss`, `civ5core_lua_push_notification` (reads);
- `civ5core_ui_set_input` (adapter input snapshot, not save state),
  `civ5core_ui_rebroadcast_notifications` (schedules) and
  `civ5core_ui_update_notifications` (native notification update + default audit
  boundary, as at idle).

During pending diplomacy and inside any response they still refuse.

`civ5core_lua_pending_response` now also accepts a returned mandatory choice:
it runs the original handler as a CL9 choice transaction that must stage
**exactly one** original answer call, submits it and returns 1 when the reply
is `ok` (0 and nothing submitted for a refused handler, no answer or more than
one answer). `civ5core_lua_choice_response` keeps its multi-call meaning.
`civ5core_end_turn_interactive` still resumes the suspended operation after the
answer (unchanged).

CL9's choice-window UI list gains the CityView reads `UI.AltKeyDown`,
`ShiftKeyDown`, `CtrlKeyDown` (handleBuildOrder's key state, inside the answer)
and `UI.GetUnitPortraitIcon`, `GetHeadSelectedUnit` (the refresh; the client's
presentation functions). The CL9 Plot reads gain `GetWorkingCity`
(UpdateWorkingHexesNow; `CvLuaPlot::lGetWorkingCity` returns
`getEffectiveOwningCity()`, a getter — the source comment says getWorkingCity).

### The original chains, measured

`host/cl15_probe/state15.py` answers T128 as CL14 (installed DiscussionDialog
Back, TradeLogic Refuse), then `r129.py` drives the installed files through
`harness.lua`: the core's real guarded natives (every call traced at R129),
GameInfo/`DB.Query`/`GameDefines` over the private `modded.db` copy, include
resolution from `client/spec/vfs-winners.json`, and inert presentation
stand-ins (Controls, ContextPtr, instance managers, UIManager sizes). CityView
loads at idle like the client's contexts and its `SequenceGameInitComplete`
body runs then. Final probe `state15-19` on the final core (9f3ac812…):

| Step | Original code | Commands | Raw bytes changed |
|---|---|---|---|
| R129 refresh ABI (10 calls) | client refresh/pump | 0 | 0 each |
| Rome notification | NotificationPanel `GenericLeftClick` in `pending_response` | `notification_activate 324` | — (command) |
| CHOOSEPRODUCTION popup (`ui.AddPopup`, type 16, Data1 1174) | CityView `SerialEventGameMessagePopup` → `UI.DoSelectCityAtPlot` | `city_select 65 33` | 0 (5 natives) |
| Enter city screen | CityView `SerialEventEnterCityScreen` | 0 | 0 |
| Refresh | CityView `UpdateCityViewNow` (+ `UpdateWorkingHexesNow`) | 0 | 0 (783 natives, 73 names, 0 refused) |
| Library | CityView `handleBuildOrder` → `doCityPushOrder` → `Game.CityPushOrder` in `pending_response` | `production_push 1 4 BUILDING_LIBRARY` | — (command) |
| Resume | `end_turn_interactive` | — | T129 `human_active` |
| Fortify ×3 | UnitPanel predicate `Game.CanHandleAction(MISSION_FORTIFY)` | `fortify 1002/1003/1758` | — |
| End Turn | ActionInfoPanel predicate `Game.CanDoControl(CONTROL_ENDTURN)` | `end_turn` | **T130** |

`y=4` in the production command is the registry default (no modifier): the
original passes `not CtrlKeyDown()` as the sixth argument. Limits: the census
stops at CityView.lua:1917 inside the hex world-anchor presentation of the
harness (inert `HexToWorld`), after the production list and buildings; the
EnterCityScreen handler stops at `Network.SendUpdateCityCitizens`, which the
probe root does not provide. That message is a gameplay command
(`ResponseUpdateCityCitizens` → `DoVerifyWorkingPlots`, citizen reallocation),
not a read; CL9 refuses Network operations in the choice window and CL15 keeps
that. At idle T129 every native keeps its idle behaviour (CL8), so the UnitPanel
and ActionInfoPanel reads need no admission; the client maps their
`Game.HandleAction`/`Game.DoControl` to the commands (m3_actions.cpp), which the
probe mirrors with the same predicates and legal commands.

### Goodbye on the leftover Venice panel

The original TradeLogic Refuse already leaves the leader screen: its
`UI.RequestLeaveLeader` is the admitted follow-up leave of the response, and the
engine emits `CL8.LeavingLeaderViewMode` with `leaderRootUp=false`. The
"Anything else?" panel is therefore not part of the original sequence. The
installed LeaderHeadRoot `OnClose` (Goodbye) at T129 refuses at
`UI.RequestLeaveLeader` ("CL8 UI answer requires returned interactive
diplomacy"): **0 commands, 0 changed bytes**. The client should not click it;
it should hide the panel on the leave event it already receives.

### Unchanged client

Built from this worktree (`client.py layout|build|m3-direct`, C7d x2 fonts in
private profiles, P2 physical) on build-05's core: both answers are accepted
(`9 0`, `16 0`), the continuation returns T129, and the client's
`refreshCoreUI`/`pumpCoreCallbacks` at R129 now complete (C5i's
"cannot reenter" stop is gone). It stops at its own R129 checkpoint, which reads
`state_step_3.bin`: the client environment does not enable binary state dumps.
Notification, CityView, fortifies and H130 are therefore not reached through the
client (client work: C5j).

### Bundle and regressions

`host/cl15_probe/finish.py` packages `E:/civ5-cl15-20261018/host-out/cl15`
(for `E:/civ5-bundles/cl15`): civ5core64.dll
9f3ac8125765246b8035d86599bc8fa493897d70882f8a472138a06194b28153 (build-05;
build-03 rebuilt `db_x64`, which the core link needs). `civ5host64.exe`
(09310030…), `CvGameCore_Expansion2` (5acc5e02…), `r1_lua`, `r1_sqlite` and
`zlib1` are CL14's, reused by hash: host.cpp includes none of the changed core
files, and the gamecore sources are unchanged. No VP patch is added.
Regressions: **48 PASS / 0 FAIL / 112 NOT RUN** on the final bundle (one native slot, two batches): cl8-refusals PASS (CL12-profile allowance for `UI.HasMadeProposal`), trade-accept-hostile PASS, all 15 cl9-choice rows CL14 skipped PASS; CL13's 66 PASS rows: 31 PASS, 0 FAIL, 35 NOT RUN; CL13's 94 NOT RUN rows: 17 PASS, 0 FAIL, 77 NOT RUN (111 by budget, cl2 missing inputs). Batch 1 was stopped at 05:35 local by the agent shell's 2-hour background limit (its in-flight row cl7-case-city_liberate is NOT RUN there and PASS in batch 2).

## CL16

CL16 removes the three engine refusals and supplies the one missing load event that stopped C5j's
client at the R129 production choice. Every change is additive: existing functions keep their
meaning, and the new ABI is one read, `civ5core_load_active_player`. The bounded
[evidence](../../stand/evidence/cl16-r129-window.json) indexes the probe rows, raw pairs, bundle
identity, unchanged-client run and regression ledger.

### The leave after an accepted answer

The original order is kept. The committed Refuse (`OnBack`) runs `UI.RequestLeaveLeader` inside
`civ5core_lua_pending_response`. The engine submits, clears `leaderRootUp` and emits
`CL8.LeavingLeaderViewMode`. The client then delivers `Events.LeavingLeaderViewMode` at the returned
boundary (the C5h rule), which here is the T129 mandatory choice. Moving the leave before the boundary
would mean inventing a delivery point the original does not have, and could not be measured as equal.
Instead, the listener's calls are admitted at the boundary:

- `UI.SetLeaderHeadRootUp(false)` (LeaderHeadRoot `OnLeavingLeader`:370, `OnClose`:361) is admitted in
  the returned mandatory choice, outside an answer transaction (`cl15ChoiceIdle`). It is admitted only
  with `false`, and only when the engine has already left (`leaderRootUp` false). The call therefore
  changes nothing. `true`, and calls inside a transaction, refuse as before.
- `UI.GetLeaderHeadRootUp` is a flag read and is admitted in the choice window.
- `UIManager:DequeuePopup` and the LeaderHeadRoot hide handler (`SetUICursor`) belong to the client.
  NotificationPanel's leave listener (1888) only leaves leader mode and calls `UpdateCivList`, which
  reaches the reads below.

Probe `state16-04`: the leave reaches 2 listeners and dequeues LeaderHeadRoot with no input. It makes
2 native calls, none refused, submits 0 commands and changes 0 raw bytes. Goodbye (`OnClose`) after the
leave still refuses, at `UI.RequestLeaveLeader` ("CL9 UI operation refused during a mandatory human
choice"): 0 commands, 0 bytes. The client does not need it.

### Choice-window reads

These reads are admitted in the returned mandatory choice, outside a transaction (`cl16WindowRead`,
under the CL9 read-only yield-cache scope):

- NotificationPanel `UpdateCivListNow`:
  - the CL12 callback reads;
  - `Player.GetEspionageSpies`, receiver = the active player, no arguments (1403);
  - `UI.HasMadeProposal(active player)`.
- TopPanel per-frame update (3142, `UI.IsPopupUp` was already admitted) → `UpdateTopPanelNow` and
  `ScanGP`:
  - Game `GetTurnString`;
  - 56 Player getters (yields, golden age, happiness, faith, trade routes, resources, GP rate
    modifiers);
  - City `GetUnitFaithPurchaseCost`, `GetBuildingFaithPurchaseCost`, `GetExtraSpecialistPoints`,
    `GetGreatPeopleRateModifier`, `GetSpecialistCityModifier`;
  - League `GetArtsyGreatPersonRateModifier`, `GetScienceyGreatPersonRateModifier`.

  The other reads it makes were already CL8/CL9 reads.

Measured on the final core:

| Update | Natives | Refused | Commands | Changed bytes |
| --- | --- | --- | --- | --- |
| civ list | 3201 | 0 | 0 | 0 |
| TopPanel | 683 | 0 | 0 | 0 |

The census passes match the strict passes. The probe's TopPanel runs the installed
ImprovedTopPanel file over the real natives, so turn, gold, science, culture, faith and happiness all
come from T129. The End Turn button belongs to ActionInfoPanel, whose idle T129 reads are unchanged
(CL15).

What stays refused, and why:

- **In AI-progress callbacks**, only `UI.IsPopupUp` is admitted. It is a client UI flag. TopPanel's
  per-frame body now passes that point. `UpdateTopPanelNow` still refuses at its first game read
  (`Player.GetScienceTimes100`). Those reads would observe player state in the middle of the AI turn on
  the turn fiber, and there is no raw pair or read-cache scope to measure them with. During AI progress
  the top panel therefore stays at its last values until the boundary refresh. `state16-03`/`-04`
  (with progress) and `state16-02` (without) have byte-equal step dumps 1..10 through T130.
- Inside answer transactions nothing changes (CL9 lists).
- `Network.SendUpdateCityCitizens` (CL15) still refuses.

### GameplaySetActivePlayer at load

The producer comes from the open sources. The DLL's only producer is `CvGame::setActivePlayer`
(CvGame.cpp:6276-6323), which calls `gDLL->PublishActivePlayer(new, old)` (`ICvDLLUtility`) only when
the player changes **and** `GC.IsGraphicsInitialized()`. At a single-player load, `CvGame::Read`
(11027-11033) calls `setActivePlayer(first human)`, but `CvPreGame::readArchive` (1726) has already
restored the same active player from the save. This engine also never sets graphics-initialized. So
neither the original DLL nor this engine publishes the event at load. The original's first-load
`GameplaySetActivePlayer` must come from the exe, and its exact point and payload are **not
established** (the exe is not inspected).

**Interim contract (measured):** `civ5core_load_active_player` records the pregame active player
before the save is read and returns `{"event":"Events.GameplaySetActivePlayer","args":[0,-1],...}` for
the owner save. Previous is `-1` because a fresh core's pregame has no active player. The client
delivers it once, after its contexts are created at load and before its initial notification
rebroadcast. NotificationPanel's handler comments that "the new player will rebroadcast" and itself
calls `UI.RebroadcastNotifications`.

Probe at idle load: 4 listeners (NotificationPanel `OnSetActivePlayer`, TopPanel `SetActivePlayer`,
RandomVCPopup `OnActivePlayerChanged`, CityView). It makes 12 native calls, none refused,
and changes 0 raw bytes. RandomVCPopup goes from visible to `ContextPtr:SetHide(true)`.

### Production answer

The production answer equals the original. CityView `handleBuildOrder` passes
`(alt, shift, not CtrlKeyDown())`. CL9 encodes these as y bits 1/2/4, and `ResponseCityPushOrder`
calls `pushOrder(order, data, -1, bAlt, bShift, bCtrl)`, with bCtrl as bAppend. An unmodified click
is therefore `production_push 1 4 BUILDING_LIBRARY` (append). That equals the legal registry default
(commands.h:198, y=4) and the client's answer through the installed CityView with its key snapshot.

### Bundle and reproduction

`host/cl16_probe/finish.py` packages `E:/civ5-cl16-20261018/host-out/cl16`: civ5core64.dll
`312bc742385b0b49032e82db0e3a23b79c3c2d3525dfd5791c0f242120fc4d90` (build-04). civ5host64, the
gamecore, r1_lua, r1_sqlite and zlib1 are reused from `E:/civ5-bundles/cl15` by hash: host.cpp
includes no changed file, and there is no gamecore relink and no VP patch.

To reproduce, run `prepare.py`, `reuse_cl15.py`, `build.py --name N --jobs 2 civ5core64
civ5core64-link-final`, `state16.py --name N [--progress]` (with `CIV5_CL16_BUNDLE` set to an absolute
path), then `client.py layout|build|m3-direct`, `prepare_client.py`, `fonts.py` and `deploy_client.py`.

### Unchanged client

Built from this worktree (C5j's sources, `client.py layout|build|m3-direct`, C7d x2 fonts in private
profiles, P2 3834x2120) on the final core, with the client's own acceptance environment
(`CIV5_STATE_DUMP=1`, journal settings as `client/tools/c5j_dev.py`). Run `cl16-m3-02`:

- `9 0` and `16 0` are accepted, the continuation returns T129 `mandatory_choice`, and the client's R129
  checkpoint is taken.
- `Events.LeavingLeaderViewMode` reaches DiscussionDialog, DiploTrade and LeaderHeadRoot, and all of them
  complete. LeaderHeadRoot dequeues: `leader_root_visible` is false and the HUD is drawn.
- No call is refused at R129.
- It stops at `C5B-CONTROL`: the `Production` button (void1 324) is occluded only by VP's RandomVCPopup.
  The unchanged client does not yet deliver `civ5core_load_active_player`.
- The R129 frame still shows TopPanel "Turn: 128" and "PLEASE WAIT". The engine refuses nothing there.
  The client delivers no TopPanel update request (`SerialEventGameDataDirty`) or ActionInfoPanel
  refresh at the returned boundary, and those requests are what the probe's refresh runs on.
- Inherited: 10 `CL8.AIProgressError` copies of NotificationPanel.lua:1403 inside AI progress. The civ
  list is not admitted mid-AI-turn.

Remaining client work (C5k):

1. Deliver the load event.
2. Deliver the dirty/turn events at R129.
3. Then click Production. The probe shows the engine path from there to T130.

Production click, Library and H130 through the client: NOT reached.

### Regressions

`host/cl16_probe/regressions.py --workers 1 --bundle host/out/cl16` (batches `cl16-batch-1`/`-2`) and
`ledger.py --name final-ledger`: **47 PASS / 0 FAIL / 113 NOT RUN** on the final bundle (one native slot, two batches of ≤105 min): CL14's 20 PASS rows that CL15 never reached 20/20 PASS; CL15's 48 PASS rows 27 PASS, 21 NOT RUN (budget); the 92-row remainder NOT RUN (budget; cl2 missing inputs).

## CL17

CL17 is the engine side of the R129 production answer: what EUI CityView needs, inside the returned
T129 mandatory choice, to build its selection list and to answer from the original Library button.
The Lua surface grows by two UI functions and two admitted reads; the C ABI is unchanged. The bounded
[evidence](../../stand/evidence/cl17-cityview-list.json) indexes probe `state17-08` (final core
`a2cc6a3b`, host `aad40cd3`), the earlier runs, the bundle and the regression ledger.

### The refresh request that builds the list

The installed EUI CityView builds the production list only in `UpdateCityViewNow`, which runs from the
context update scheduled by `UpdateCityView`. Its subscribers are `Events.SerialEventCityScreenDirty`
and `Events.SerialEventCityInfoDirty` (CityView.lua:2722-2723). `SerialEventEnterCityScreen`
(2730) does not refresh. After the CHOOSEPRODUCTION popup's `UI.DoSelectCityAtPlot`, the core
publishes, in order (measured): `ui.ClearSelectionList`, `ui.selectCity` (city 0/1174),
`CL6.CityScreenChanged` (`up` true), `ui.updateCityScreen` (`pOldCity` null) and
`CL8.CityScreenEntered`. C5k's client delivers the third as `SerialEventEnterCityScreen` and keeps
`ui.updateCityScreen` without running it, so the list is never built. Delivering it as
`SerialEventCityScreenDirty()` (no arguments) and then ticking the context update reaches
`UpdateCityProductionQueueNow` -> `SetupSelectionList` (CityView.lua:1715-1726). See
[CONTRACT](../CONTRACT.md) for the full contract.

### What the list reaches

The census of the list chain made 4225 native calls (103 distinct): City `CanConstruct` 568,
`CanTrain` 430, `CanCreate` 18, `CanMaintain` 24, `IsCanPurchase` 2016, the purchase costs, the
production-turn reads, `IsBuildingHidden`, `Game.SetAdvisorRecommenderCity`, and GameInfo iteration
through the harness loader. Before CL17 exactly two were refused:

- `Game.IsUnitRecommended`
- `Game.IsBuildingRecommended`

Both come from `SetupSelectionList`'s advisor marks (CityView.lua:1298). The first refusal aborts
the whole update at the first list item, which explains C5k's empty stacks.

These reads are now admitted in the choice window, outside a transaction (`cl16WindowRead`), and
`IsProjectRecommended` with them. `CvAdvisorRecommender::Is*Recommended` (CvAdvisorRecommender.cpp:164-189)
reads the recommendation that `SetAdvisorRecommenderCity` computed. It indexes `m_aRecommendedBuilds[advisor]`
without a bounds check, so the arguments must be two numbers with an integer advisor in
`[0, NUM_ADVISOR_TYPES)`; anything else refuses. Measured: 0 refused, raw pair **0 bytes**, 18
selection buttons, Library among them with voids (1, 47).

### The original click and its auto-close tail

In the client, the Library `Button`'s registered `Mouse.eLClick` (CityView.lua:1178, voids 1/47) runs
inside `civ5core_lua_pending_response`. `handleBuildOrder` stages exactly
`production_push 1 4 BUILDING_LIBRARY`: an unmodified click, so `not CtrlKeyDown()` sets flag 4. This is the
same value CL15/CL16 obtained by calling `handleBuildOrder` directly.

The handler then continues. `g_isButtonPopupChooseProduction` is true (`g_isAutoClose` with an empty
option store), and the other city already has an order, so it calls `ExitCityScreen` (1194). That
fires `Events.SerialEventExitCityScreen` from Lua, and CityView's own listener (2748-2771) runs inside
the same transaction. Its natives:

- **`UI.ClearSelectedCities` (new).** Absent from both core and client before CL17. It clears the
  adapter's selected city (`clearSelectedCities`). Inside a choice response it is staged and applied
  only after the staged answer is submitted with status `ok`. A refused or failed response leaves the
  selection unchanged. At the returned boundary it applies directly; other busy states refuse.
- **`UI.GetHeadSelectedUnit`.** It was listed in `cl9UiNames` but refused by the reentry check in
  `pushSelected`. It is now admitted in the choice window as the selection read it is, like the head
  city.
- **`UI.GetLastSelectedUnit` (new).** It is backed by `Cl4UserInterface::getLastSelectedUnit`: the
  last unit selected through the CL4 adapter in this session. It returns nil before the first
  selection, which is the case here, so `SelectUnit`/`LookAtSelectionPlot` are not reached. It is
  admitted in the choice window.
- **`UI.SetCityScreenViewingMode(false)`.** This is exe presentation state; the engine has no viewing
  mode. It stays client-provided (the probe uses an inert stand-in).

Result in the probe: the response returns 1, with one command,
`1 6 129 human_active 0 1174 production_push 1 4 BUILDING_LIBRARY`, status ok. Then
`end_turn_interactive` resumes at T129 idle, the three fortifies are each ok, and End Turn reaches
**T130** (`mandatory_choice`, blocking 2).

### TopPanel at T129

After `SerialEventGameDataDirty` and the TopPanel context update in the returned choice (CL16's
admissions; 0 refused, 0 bytes), the installed TopPanel writes `CurrentTurn` = "Turn: 129"
(TopPanel.lua:518-522, `Game.GetGameTurn()` 129, `GetTurnString` "775 BC"). The End Turn state the
original shows comes from `Players[0]:GetEndTurnBlockingType()` = 2
(ENDTURN_BLOCKING_PRODUCTION, the production prompt), with notification 324. ActionInfoPanel itself
is not loaded in the probe.

### Not changed

- `Network.SendUpdateCityCitizens` (SerialEventEnterCityScreen, CityView.lua:2735) is still refused in
  the window. Its listener's remaining lines reset scroll/tutorial presentation only, and the list does
  not depend on it.
- All other in-transaction refusals keep their meaning.
- No VP patch.
- CvGameCore_Expansion2, r1_lua, r1_sqlite and zlib1 are reused from cl16 by hash. civ5host64 is
  rebuilt because host.cpp includes `core/lua_bridge_adapters.h`.

## CL18

CL18 is the engine side of the resume after the R129 production answer: what the client must deliver so that the
original UnitPanel and ActionInfoPanel come alive at idle T129, and the CL17 leftovers. Every change is additive.
The bounded [evidence](../../stand/evidence/cl18-resume-callbacks.json) indexes the probe rows, raw pairs, bundle,
unchanged-client run and regression ledger. The interim resume contract is in [CONTRACT](../CONTRACT.md); every row
is INTERIM until an owner-present measurement.

### Where the callbacks are

C5m saw these callbacks "at the resume": `PublishActivePlayerTurnStart`, `SetEndTurnBlockingChanged` ×2,
`UpdateEndTurn` ×2, `setCycleSelectionCounter`, `setInterfaceMode`, `GameplayUnitShouldDimFlag` and 22 `setDirty`.
They belong to two native frames:

- **The R129 frame.** The T129 activation runs before the production prompt returns. The returned T129 choice
  therefore already holds the T128 end, the AI turns and the activation: `PublishActivePlayerTurnEnd`,
  `setCycleSelectionCounter(1)`, `PublishActivePlayerTurnStart`, `SetEndTurnBlockingChanged(-1, 2)` and
  `UpdateEndTurn`, plus 2,905 `setDirty`, 1,805 `GameplayUnitShouldDimFlag`, 82 `PublishEndTurnDirty`, and so on
  (6,180 records, 2 of them the `CL8.LeavingLeaderViewMode` that CL16 delivers itself). `civ5core_ui_drain_callbacks` returns at most 4096 records per call, so the activation sits at the
  end of a second pull. CL15–CL17's probe pulled once.
- **The resume frame.** The Library answer's tail and `end_turn_interactive` publish `setDirty` 14, 6, 21, 5, 18,
  `SetSpecificCityInfoDirty`, `RemoveNotification(324, 0)`, `SetEndTurnBlockingChanged(2, 3)` and `UpdateEndTurn`.

### Selection at T129: the owner's AutoUnitCycle is off

The DLL requests the automatic selection with `setCycleSelectionCounter(1)` (CvPlayer.cpp:34053). The exe answers
it on a later frame through `ICvGame1::UpdateSelectionList` (CvDllGame.cpp:500 -> `CvGame::updateSelectionList`).
That function returns at once unless `DoAutoUnitCycle()`, the user's AutoUnitCycle option, is on.
`civ5core_ui_cycle_frame(handle, auto_unit_cycle)` (new, idle only) is one such frame. It decrements a positive
counter, and on reaching 0 runs the DLL function with `DoAutoUnitCycle` and `getOriginalPlotIndex` (-1) answered.
Outside that frame they stay unsupported.

The owner's UserSettings.ini has `AutoUnitCycle = 0`. CP ActionInfoPanel's `OnEndTurnBlockingChanged` returns at
`OptionsManager.GetAutoUnitCycle()` too. So no unit is head-selected at T129 idle, which is what C5m saw; it is the
original state, not a missing callback. What C5m lacked was the delivery: with the frames delivered, TopPanel reads
`Turn: 129` and End Turn reads `A UNIT NEEDS ORDERS`. The original first selection is then the End Turn button:
`Actions.SelectUnit(player:GetFirstReadyUnit(), true)`, which selects **1002**. UnitPanel `CycleLeft` (`unit_cycle 1 0`,
CvUnitCycler) then selects **1758**, then **1003**.

### Engine changes

- **`civ5core_ui_cycle_frame`** (above).
- **`UI.SelectUnit` per C5-SELECT-02.** Argument 2 is a Lua boolean conversion; the installed callers pass the unit
  alone. It is admitted as the replacement selection: the selection list holds at most one unit (interim). Toggle
  and sound still refuse.
- **`IsProcessingGameCoreMessages`** answers `false` for the attached client. `Game.IsProcessingMessages()` is the
  first read of the End Turn click. It was an unsupported engine stub, and the first probe ended inside it.
- **CL17 Q7.** `Unit.MovesLeft` joins the CL9 choice reads. The CityView exit listener's `UI.SelectUnit` inside the
  Library response is staged and applied after an `ok` answer, only when nothing is head-selected (cl9UiCall admits
  `SelectUnit` inside a response only).
- **`civ5core_choice_lua_operations`** gains `window_reads` (additive), listing the `cl16WindowRead` names.

There is no gamecore relink, no VP patch, and civ5host64 is CL17's (host.cpp includes the changed adapter header only
under `CIV5_CORE_LIBRARY`).

### Measured

Probe `state18-04` ran on the final core (`005f3b0d`), with host `aad40cd3`, gamecore `5acc5e02` and r1_lua `6811db72`.
Every raw pair was 0 bytes (all 51 steps).

- **R129 frame** (6,180 records), delivered in the returned choice after the leave: 4,266 natives, 1 refused,
  `Player.GetUnitByID`. EUI UnitPanel's ribbon `updateItem` (UnitPanel.lua:486) reads units, which the choice window
  does not admit, so the ribbon refresh waits for T129 idle. TopPanel reads `Turn: 129`; End Turn reads `CHOOSE
  PRODUCTION`.
- **Library.** The click submits `1 6 129 human_active 0 1174 production_push 1 4 BUILDING_LIBRARY` (`ok`). The
  resume returns `ok` at T129.
- **Resume frame** (9 records): 3,980 natives, 0 refused. No unit is head-selected; End Turn reads `A UNIT NEEDS
  ORDERS`.
- **Original controls.** In order:
  1. The End Turn button selects 1002; Fortify submits `1 7 ... 1002 fortify -1 -1 -`.
  2. CycleLeft (`1 8 ... unit_cycle 1 0 -`) selects 1758; Fortify submits `1 9 ... 1758 fortify`.
  3. CycleLeft (`1 10`) selects 1003; Fortify submits `1 11 ... 1003 fortify`.
  4. End Turn now reads `NEXT TURN`. Its `Game.DoControl(CONTROL_ENDTURN)` reaches **T130** (`mandatory_choice`,
     blocking 2).
- **Commands.** Each fortify click submits exactly one command, the per-unit tuple CL14/CL15 recorded
  (`<unit> fortify -1 -1 -`). The order follows the original cycle (1002, 1758, 1003), with two `unit_cycle`
  commands in between.
- **UnitPanel at T129.** Each frame made 4,271–4,311 native calls, 0 refused.

**CL17 Q7, `state18-05` (`--last-selected`).** The variant reproduces the client's load-time bridge selection: it
selects 1002 and clears it, so `UI.GetLastSelectedUnit()` is 1002. Inside the Library response, CityView's exit
listener calls, in order, `ClearSelectedCities`, `GetHeadSelectedUnit` (nil), `GetLastSelectedUnit` (1002),
`MovesLeft` (admitted, > 0), `SelectUnit` (staged) and `LookAtSelectionPlot` (camera). The response returns 1 with
its one command. The selection is applied after the `ok` answer: the resume frame ends with `ui.selectUnit(1002)`.
At T129 idle 1002 is head-selected and UnitPanel shows its Fortify action. The run then goes Fortify 1002,
CycleLeft 1758, CycleLeft 1003 (the same 5 commands), End Turn, and reaches T130. Every pair is 0 bytes.

**Unchanged client `cl18-m3-01`** (exe `6e9cf757`, built from this worktree, i.e. C5m's sources; final bundle; P2
3834x2120; exit 2, 703 s). It answers both T128 decisions, then the production notification, then the Library
(`production_push 1 4 BUILDING_LIBRARY`, `ok`), and the continuation reaches T129 idle. It then reports **BLOCKED
C5B-CONTROL** `unitpanel.xml CycleLeft`: 0 rendered, enabled matches.

The block is expected. The client delivers none of the contract rows yet, and at T129 the original has no head unit
(AutoUnitCycle 0). The original next control is the End Turn button, not CycleLeft.

In its Library tail, CityView's exit listener now gets `MovesLeft` = 120 (admitted; before CL18 it was refused). It
then stops at `UI.SelectUnit` with the *window* refusal ("CL9 UI operation refused during a mandatory human
choice"), which means the client ran that listener after the response had returned. Inside the response, as the
CL17 contract requires for the Lua-fired `SerialEventExitCityScreen`, the selection is staged (`state18-05`).

Client work (C5n):

1. Deliver the frames per the CL18 contract.
2. Call `civ5core_ui_cycle_frame` once per idle frame with the owner's AutoUnitCycle.
3. Dispatch the Lua-fired exit event inside the response.
4. Provide `UI.LookAt` and `UI.LookAtSelectionPlot` (the client reports "provider unavailable for UI.LookAt").
5. Use the End Turn button for the first selection.

### Regressions

**50 PASS / 0 FAIL / 110 NOT RUN** on the final bundle (one native slot, batches cl18-batch-1 and cl18-batch-2b, each within 110 minutes). CL17's 3 FAIL rows: 3 PASS, 0 FAIL. CL17's 93 unreached rows: 47 PASS, 0 FAIL, 46 NOT RUN. CL17's 64 PASS rows: 0 PASS, 0 FAIL, 64 NOT RUN (budget; cl2 missing inputs). The CL17 FAIL causes were stale expectations. The cl9-choice and cl9-readbacks refusal inventories did not know the CL16 window reads (`window_reads`, additive) or the CL15–CL17 returned-choice ABI/UI admissions. cl9-mandatory-checkpoint compared the CL13 `running-memory-gates.jsonl` admission telemetry as a gameplay journal; CL12 already excludes it the same way.

Memory: 784 gate records, 0 waits, minimum free commit 5940 MB. Disk: 1693 records, 0 waits, minimum E 388.1 GB, C 109.3 GB. Nothing was killed; Docker untouched; nothing written to C: (besides the worktree) or D:.

### Reproduction

Run `prepare.py`, then `reuse_cl17.py`. Build with `build.py --name N --jobs 2 db_x64 civ5core64 civ5core64-link-final`.
Run the probe with `state18.py --name N [--last-selected]`, with `CIV5_CL18_BUNDLE` set to an absolute path. For the
client, run `client.py layout`, `prepare_client.py`, `client.py build`, `fonts.py`, `deploy_client.py` and
`client.py m3-direct`. Regressions use `regressions.py --workers 1 --bundle host/out/cl18 --out host/work/cl8/<batch>
--deadline-utc ...`, then `ledger.py`.

## CL19

CL19 reconciles CL18's interim resume contract with the analyst's exe producer rows ([C5p](../../client/spec/c5p-event-producers.md))
and makes the engine publish what that reconciled table needs. Every change is additive and opt-in: a core that
never calls `civ5core_ui_enable_c5p_stream` keeps CL18's stream, dirty set and cycle frame. The single resume table
is at the top of [CONTRACT](../CONTRACT.md); the bounded [evidence](../../stand/evidence/cl19-resume-stream.json)
indexes the probe rows, raw pairs, bundle, unchanged-client run and regression ledger.

### The table

32 rows: **BINARY 14 / CORRECTED 12 / INTERIM 6** (a row is counted by its leading class; rows 12, 22, 25 and 26
carry an INTERIM part). The 37-bit dirty table is restated beside it from C5p's `dirty_table`: 28 bits BINARY,
9 CORRECTED (0, 12, 18, 21, 22, 24, 31, 32, 33; CL18 had no transport for 22, 24 and 32).

### Engine changes (with the C5p stream on)

The UI adapter (`Cl4UserInterface`, core only; civ5host64 is unchanged) now publishes the exe internals C5p found,
as nested records in the existing callback stream:

- **`makeInterfaceDirty`** sets the exe's 16 bits in its order (C5P-DIRTY-05), not all 37 silently.
- **`setInterfaceMode`**: a change publishes `CL19.InterfaceModeChanged(old, new)` and sets bits 10, 14, 6, 17, 23,
  24, 18; the same mode other than SELECTION re-enters as SELECTION (C5P-SELECT-06).
- **`ClearSelectionList`**: a non-empty list publishes `CL19.UnitSelectionCleared`; then `makeSelectionListDirty` and
  `setCycleSelectionCounter(1)` (C5P-SELECT-05).
- **`selectUnit`**: `setNoSelectionListCycle(false)`, `ClearSelectionList` (bClear only; Lua `UI.SelectUnit(unit)` and
  the staged Q7 selection pass bClear false), the selection, counter 0, `makeSelectionListDirty` (C5P-SELECT-03).
  Not reproduced: CvGame::selectUnit's `IncrementFirstTimeSelected`, which writes a saved unit field.
- **`updateCityScreen`**: no direct event; bits 2, 1, 3, 4, 7, 8, 11, 14, 12, 19, 21, 24, then
  `setInterfaceMode(SELECTION)` with a head city (C5P-CITY-01).
- **`civ5core_ui_flush_dirty`** (new): the exe's per-frame flush on the live set: order 31, 18, 21, 22, 19, 8, 11, 13,
  24, 32, 33, 34, 35, 36; one event per set bit; 18 clears 21; 31 and 33 native; 12 never (setDirty posts it); a
  game-turn change drops the still-set bits; a set SelectionCamera bit on the active turn is a camera request.
- **`civ5core_ui_cycle_frame`** (with the stream on): the C5P-SELECT-02 gates, `UpdateTestEndTurn` while the
  counter is ≤ 0, `SetSelectedUnitRevealingNewPlots(false)` before `UpdateSelectionList`, re-arm 1 on a busy unit.
- **`civ5core_ui_enable_c5p_stream`** (new): the opt-in, once per core.

### T129-path admissions

Before CL19 the only refusal on the T129 path was UnitPanel's ribbon `Player.GetUnitByID` (UnitPanel.lua:486) in the
R129 frame (CL18). Admitting it exposed the ribbon's next reads one by one, and delivering C5P-TURN-05's
`AIProcessingStartedForPlayer` reached EUI TopPanel's `OnAIPlayerChanged` (TopPanel.lua:3183). All are reads in the
returned choice (`cl16WindowRead`, listed by `window_reads`; `UI.GetSelectedUnitID` in the CL9 UI list):

- `Player.GetUnitByID`, `UI.GetSelectedUnitID` (UnitPanel.lua:486-487, `UpdateUnit`);
- `Unit.GetMaxHitPoints MovesLeft MaxMoves IsCombatUnit IsOutOfAttacks GetDamage GetBuildType GetPlot IsEmbarked
  IsAutomated IsWork IsTrade GetActivityType IsEverFortifyable` and `Plot.GetBuildProgress GetBuildTime
  GetBuildTurnsLeft` (`updateSmallUnitIcons`, UnitPanel.lua:415-481), all CvUnit/CvPlot const getters;
- `Player.IsObserver` (TopPanel.lua:3183).

Measured in state19-06/07: **0 refusals** in every delivered frame (R129, resume, the three select/fortified frames
and their idle frames) and in the clicks; the installed UnitPanel, ActionInfoPanel, TopPanel, NotificationPanel and
CityView chains ran, every raw pair 0 bytes. UnitFlagManager and CityBannerManager are not among the probe's loaded
contexts (C5n's status in the main checkout is still the interim one), so their chains are NOT RUN here; their
events (`UnitShouldDimFlag` ×1,805, `SpecificCityInfoDirty` ×321 at R129) are delivered with no listener loaded.

### Measured

Probe `state19-06` on the final core (`802c7421`, the dev build-06 bytes) and its repeat `state19-07` on the packaged
bundle: **equal** (commands, delivered events, flushes, cycle frames, refusals, raw-pair deltas, final state step).
Every raw pair 0 bytes (37 steps).

| Frame | Stream | Delivered (direct, then flush) | Natives / refused | Result |
|---|---|---|---|---|
| load (T128 idle) | — | flush: `CityInfoDirty` | 0 refused | — |
| R129 (returned choice, 6,180 records) | 2,905 `setDirty`, 1,805 dim flags, 321 `SetSpecificCityInfoDirty`, 82 status | `ActivePlayerTurnEnd`, 41+41 `AIProcessingStarted/EndedForPlayer`, `ActivePlayerTurnStart`, `EndTurnBlockingChanged(-1,2)`, 86 `EndTurnDirty`, 9 `ScoreDirty` (setDirty 12), 1,805 `UnitShouldDimFlag`, 321 `SpecificCityInfoDirty`; flush 18, 19, 11, 13, 24, 35, 36 (21 suppressed by 18; turn change dropped 2, 4, 6, 12, 14; camera request) | 4,490 / **0** (CL18: 1) | TopPanel `Turn: 129`; End Turn `CHOOSE PRODUCTION` |
| city select (returned choice) | ClearSelectionList, selectCity, CL6 up, updateCityScreen + its 12 bits | `ScoreDirty`; flush 21, 19, 8, 11, 24 (CityScreenDirty from bit 21, no direct event) | 0 refused | the selection list holds 18 buttons incl. Library |
| Library response | — | — | 0 refused | `production_push 1 4 BUILDING_LIBRARY` ok; `civ5core_ui_set_city_screen(0)` after it (the exe's close on SerialEventExitCityScreen) |
| resume (idle T129) | 24 records | `SpecificCityInfoDirty`, `NotificationRemoved(324,0)`, `EndTurnBlockingChanged(2,3)`, `EndTurnDirty`, `ScoreDirty`; cycle frame: counter 1 → 0, `UpdateSelectionList` (AutoUnitCycle 0: no head); flush 18, 19, 8, 11, 24 (21 suppressed) | 4,023 / 0 | no head unit; End Turn `A UNIT NEEDS ORDERS` |
| End Turn click → select 1002 | setNoSelectionListCycle, selectUnit, counter 0, 6/19 | flush `UnitInfoDirty`; cycle frame `UpdateTestEndTurn` | 4,272 / 0 | UnitPanel shows 1002, Fortify enabled |
| Fortify 1002 | changeCycleSelectionCounter 2+1 | `UnitInfoDirty`; 3 idle frames, the 3rd runs `UpdateSelectionList` | 4,271 / 0 | `1 7 129 human_active 0 1002 fortify -1 -1 -` |
| CycleLeft → 1758, Fortify; CycleLeft → 1003, Fortify | ClearSelectionList (non-empty), selectUnit | `UnitSelectionCleared`, `UnitInfoDirty` | 4,273, 4,272, 4,305 / 0 | `unit_cycle 1 0`, fortify `1 9 … 1758`, `unit_cycle 1 0`, fortify `1 11 … 1003` |
| last fortified | SetEndTurnBlockingChanged(3,-1), UpdateEndTurn, setCanEndTurn | `EndTurnDirty` ×2, `EndTurnBlockingChanged`, `UnitInfoDirty` | 4,316 / 0 | End Turn `NEXT TURN` |
| End Turn click | — | `Game.DoControl(CONTROL_ENDTURN)` | 11 / 0 | **T130** (`mandatory_choice`, blocking 2) |

Popup type 16 delivered as `{Type 16, Data1 1174, Data2 1, Data3 62, Data4 0 (iFlags), Data5 0, Option1/2 false,
Text "", Priority 10000}` (C5P-POPUP-01). One command per action: 5 commands after the Library (3 fortify, 2
`unit_cycle`), as CL18.

**Unchanged client `cl19-m3-01`** (exe `a038157a`, built from this worktree; final bundle; P2 3834x2120; exit 2, 771 s). It
answers both T128 decisions, the production notification and the Library (`production_push 1 4 BUILDING_LIBRARY`,
`ok`), reaches T129 idle, then reports **BLOCKED C5B-CONTROL** `unitpanel.xml CycleLeft` (0 rendered/enabled), as
CL18's. Expected: the client does not call `civ5core_ui_enable_c5p_stream`, delivers none of the table's rows and has
no head unit at T129 (AutoUnitCycle 0); the original next control is the End Turn button. Client work (C5n/C5o): the
frame of row F1, the direct events of the table, the flush events, the cycle frame, `civ5core_ui_set_city_screen(0)`
after the Library response, and the End Turn button for the first selection.

### Regressions

**49 PASS / 0 FAIL / 111 NOT RUN** on the final bundle (one native slot; batches cl19-batch-1 02:33–04:21 and cl19-batch-2 04:21–05:03 local, each within 110 minutes; queue started 2 h 49 min before the deadline). CL18's 110 unrun rows first: 49 PASS, 0 FAIL, 61 NOT RUN (budget; cl2 missing inputs); CL18's 50 PASS rows: 50 NOT RUN (budget).

Memory: 1388 gate records, 21 waits (20 cl3-open-core, 1 cl3-load-caller-dlls during regressions, each retried after 60 s), minimum free commit 1198 MB (in-process gate, minimum 1024). Disk: 2509 records, 0 waits, minimum E 382.4 GB, C 109.1 GB. E: use 30 GB (intermediate probe snapshots hashed and deleted). Nothing was killed by me (the harness stopped the first probe, state19-01, at its 10-minute background limit); Docker untouched; nothing written to C: (besides the worktree) or D:.

### Reproduction

Run `prepare.py`, then `reuse_cl18.py`. Build with `build.py --name N --jobs 2 db_x64 civ5core64 civ5core64-link-final`.
Run the probe with `state19.py --name N`, with `CIV5_CL19_BUNDLE` set to an absolute path. For the client: `client.py
layout`, `prepare_client.py`, `client.py build`, `fonts.py`, `deploy_client.py`, `client.py m3-direct`. Regressions:
`prepare_regressions.py`, then `regressions.py --workers 1 --bundle host/out/cl19 --out host/work/cl8/<batch>
--deadline-utc ...`, then `ledger.py`.

## CL20

CL20 closes the engine side of the last cl19 refusals on the M3 path (C5o's audit 4 → engine items a–e) and drives M4 on
the engine: ten turns from H130 through the contract controls, a private save at T140 and a fresh-process reload. Every
change is additive. The rows are added to the single resume table and to the R12 command table in [CONTRACT](../CONTRACT.md)
(rows 29–34, `city_update_citizens`); the bounded [evidence](../../stand/evidence/cl20-m3-m4.json) indexes the probe rows,
the M4 decisions, the save/reload comparison, the bundle, the unchanged-client run and the regression ledger.

### Engine changes

- **(a) Busy predicate** (C5o Q4, C4-STATE-08): `civ5core_ui_core_busy(handle)` and `civ5core_lua_install_core_busy(handle,
  root)` (the global `IsGameCoreBusy`). 1 inside an AI-progress callback (the AI turns run), 0 at every other client call.
  EUI NotificationPanel captures the global at load (NotificationPanel.lua:64), so a client installs it before the contexts.
- **(b) `city_update_citizens CITY -1 -1 -`** (Q5): a `player_v1` command → `ResponseUpdateCityCitizens` (`DoVerifyWorkingPlots`,
  `DoReallocateCitizens(true, true)`), listed once per owned city. `Network.SendUpdateCityCitizens` is installed with the
  CL9 choices: staged inside a choice response, one audited command at the call in the returned choice outside a response
  and at idle, refused in AI-progress callbacks, hooks and other native execution. It is a host source change
  (`host/actions.h`), so civ5host64 is rebuilt.
- **(c) `Unit.IsDead`, `Unit.GetID`** in the returned-choice window reads (UnitMemberOverlay.lua:568, EUI UnitPanel.lua:2002).
- **(d) `UI.CanSelectionListWork` / `UI.CanSelectionListFound`** (Q11) over the engine selection list (at most the head unit):
  `Units.WorkRate > 0` / `Units.Found` of the selected unit, false with no selection; idle and the returned choice.
  `UI.GetInterfaceMode` joins the returned-choice UI reads (CP InGame.lua:926, Bombardment.lua:267).
- **(e) `Deal.ClearItems`** on the UI scratch deal while a returned leader message is pending, in every leader state EUI
  TradeLogic does not open the trade screen for (Q12; TradeLogic.lua:401). CL12–CL14's trade-state response rules are unchanged.

No gamecore relink, no VP patch.

### Measured on the M3 path (state20-03, dev core = final bytes `f0ff9ffa`)

- **(a)** The probe reproduces the C5o client's AI frame: the first AI-progress frame of an end turn routes
  `ActivePlayerTurnEnd` (NotificationPanel.lua:1882 arms `UpdateCivListNow`), every frame ticks NotificationPanel's update.
  T128→T129: 44 frames, `IsGameCoreBusy` true in 44, the update returned at 1394 in all 44, **0 refusals** (C5o's cl19
  client: 1 at 1403 per end turn). T129→T130: 45 frames, 0 refusals. The scheduled update runs at the first non-busy
  frame, the returned R129 choice, where the CL16 window reads admit it (0 refused).
- **(b)** CityView's enter listener (after the CHOOSEPRODUCTION popup → `UI.DoSelectCityAtPlot`, i.e. after the CL6
  city-screen transition up, before the Library response) submits `1 6 129 human_active 0 1174 city_update_citizens -1 -1 -`
  in the returned choice: ok, **0 changed state bytes** around the enter (Rome's citizens were already as the reallocation
  places them). The Library choice is unchanged: the same 18-button list, `production_push 1 4 BUILDING_LIBRARY` accepted,
  now sequence 7 (was 6).
- **(c)** UnitMemberOverlay's installed `OnDimEvent` receives the 1,805 `UnitShouldDimFlag` events of the R129 frame:
  `GetUnitByID` 1,809, `IsDead` 1,796 (cl19: 1,022 refusals) → **0 refused**.
- **(d)** `UnitSelectionCleared` is delivered twice at T129 (CycleLeft); its listener reads both queries: false/false (the
  list is empty when the event fires — InGame clears its recommendations). In M4 the selected worker 1628 reads work true,
  found false; the settler 3531 work false, found true.
- **(e)** see M4 (states 28, 13, 12).
- Whole M3 path: 21 delivered frames and every click, **0 refusals**; every raw pair 0 bytes; End Turn → **H130**.

### M4 (T130 → T140)

Policy: a returned mandatory choice takes the CL5 choice policy (production as `production_push`, research as
`research_choice`, a city event as `city_event_choice`); a returned leader message takes its contract row (R6/R11:
state 12 Back = 0, state 4 TradeLogic Back = 0, state 28 Button1 = 1, state 13 Sorry = Button1 = 1, INTRO 0, state 41
Refuse 0); a unit needing orders gets Fortify, else Sleep; then End Turn. Every pending decision for T130…T139:

| Turn | Decision | State / blocker | Command (contract control) |
|---|---|---|---|
| 130 | mandatory choice | blocking 2, city 2655 | `production_push 1 4 BUILDING_FORGE` |
| 131 | Venice (16) | state 28 "renew our Declaration of Friendship" | `diplomacy_choice 16 1` (DiscussionDialog Button1) |
| 132 | worker 1628 needs orders | no Fortify | `sleep` |
| 133 | player 14 | state 13 "not get too close with Venice" | `diplomacy_choice 14 1` (Sorry, Button1) |
| 133 | player 18 | state 4 open-borders offer | `diplomacy_choice 18 0` (TradeLogic Back) |
| 134 | mandatory choice | blocking 1 (research) | `research_choice 0 -1 TECH_CONSTRUCTION` |
| 136 | mandatory choice; settler 3531 | blocking 2, city 1967; no Fortify | `production_push 1 4 BUILDING_BARRACKS`; `sleep` |
| 138 | mandatory choice | blocking 2, Rome | `production_push 1 4 BUILDING_BARRACKS` |
| 139 | mandatory choice | blocking 26 (city event), city 2655 | `city_event_choice 32 72` |
| 139 | player 7 | state 12 | `diplomacy_choice 7 0` (DiscussionDialog Back) |

**10/10 turns, T140 reached; no state without a contract row** (dev run 01 stopped at T133 state 13 only because the M4
policy table lacked the existing R11 row). In the three non-trade leader states the DiploTrade `ClearItems` ran admitted on
the empty scratch deal (0 items → 0) with an **equal state hash** before/after (no gameplay change).

**Save at T140** (`civ5core_save_private`, the C7d SaveMenu service): layout 2, hash-bound metadata, 4,320,830 bytes;
state hash and observation unchanged by the save. **Fresh-process reload** (`civ5core_load_private` before Lua
attachment): the observation is **equal**; the 51,364,727-byte state dump differs in **one byte** in the players section
(offset 47,146,803: the low byte of an int32, 2131 in the continuing game, 2106 after the reload; its neighbours are equal; the field is not identified — a player value the load recomputes rather than restores; equal in state20-03 and state20-04). Reload equal: observation YES, state hash NO.

### Repeat, client, regressions

**Repeat:** state20-03 (dev core) and state20-04 (the packaged bundle, same bytes) are **equal**: deliveries, flushes,
refusals, raw-pair deltas, commands, the CL20 measurements, every M4 decision and command, the saved state
`222c7407…`, the reload state and the final step.

**Unchanged client `cl20-m3-01`** (C5o's sources from this worktree, final bundle, P2 3834x2120, exit 2, 1,062 s): T128 2/2, notification, Library, T129 idle, fortify ×3 with CycleLeft, End Turn → **H130**; then BLOCKED on the C5b audit with 4 entries. Three are client wiring of the CL20 rows: NotificationPanel 1403 ×2 (the client keeps its own constant `IsGameCoreBusy` instead of installing `civ5core_lua_install_core_busy` before its contexts) and CityView 2731 (`Network.SendUpdateCityCitizens`: the client's "provider unavailable" function replaces the engine binding). One is engine: the UnitPanel update (handler 1988) in the T130 returned choice is still refused (CL8 window) after line 2002 — the next read is not named in the client diagnostic; CL21/C5q.

Regressions on the final bundle: **43 PASS / 0 FAIL / 117 NOT RUN** (one native slot; cl20-batch-1 12:48–14:37 local, within 110 minutes, queue started 2 h 48 min before the deadline; cl20-batch-2/2b re-ran cl9-readbacks). CL19's 111 unrun rows first: 43 PASS, 0 FAIL, 68 NOT RUN (budget; cl2 missing inputs); CL19's 49 PASS rows: 49 NOT RUN (budget). cl9-readbacks first FAILed on two stale expectations of its own body (`host/cl9_probe/readbacks.py`): its inventory of UI functions that must refuse in the returned choice did not know CL19's `GetSelectedUnitID` or CL20's `GetInterfaceMode`/`CanSelectionList*` admissions, and it expected every `Network` function to refuse outside a choice transaction, which row 30 deliberately changes for `SendUpdateCityCitizens` (it refused on its missing city ID, nothing executed). Both lists updated as CL18 updated the same list; PASS in batch 2b. Memory: 1,090 gate records, 32 waits (all `cl3-load-caller-dlls` inside regression rows, each retried after 60 s), minimum free commit 1,660 MB (in-process gate, minimum 1024). Disk: 1,921 records, 0 waits, minimum E 364.9 GB, C 104.3 GB.

### Reproduction

Run `prepare.py`, then `reuse_cl19.py`. Build with `build.py --name N --jobs 2 db_x64 civ5core64 civ5core64-link-final
host civ5host64-link-final`, package with `finish.py N`. Probe: `state20.py --name N --m4 10` with `CIV5_CL20_BUNDLE`
set to an absolute path (`--harness-busy` keeps CL19's constant predicate; `CIV5_CL20_IDLE_CITIZENS=1` adds the idle
citizens check). Compare with `repeat.py A B`. Client and regressions as CL19 (`client.py`, `prepare_regressions.py`,
`regressions.py --workers 1 --bundle host/out/cl20 ...`, `ledger.py`).

## CL21

CL21 answers decision 146: the state-dump field that differed after CL20's fresh-process reload, the next read of EUI
UnitPanel's update in the T130 returned choice, the analyst track's engine requests (C6o Q1–Q3 with C6q/C6r), the chains
outside the M3 path, and the regression remainder. The rows are rows 35–47 of the single resume table in
[CONTRACT](../CONTRACT.md); the bounded [evidence](../../stand/evidence/cl21-engine-requests.json) indexes the runs.
Every engine change is additive except the two C6O alignments (row 35 replaces row 32's rule, row 36 the arity error).

### 1. The reload field: `CvCity::m_aiStaticCityYield`

The CL20 difference (players section, offset 47,146,803, int32 2131 → 2106) was traced with the host's existing
`CIV5_STATE_TRACE` (callers of each state-hash write in a byte range) and `save_trace.py` (state21-01, both processes):
the writes at 47,146,799 are `CvCity::Serialize` line 32407 — `visitor(city.m_aiStaticCityYield)`, a 17-element int32
vector (count 0x11), element 0 = `YIELD_FOOD`. The field is the city's cached `getYieldRateTimes100(eYield, false,
false, false)` (`CvCity::UpdateCityYields` → `SetStaticYield`), which `getYieldRateTimes100(…, bUseCachedValue = true)`
and Lua `City:GetYieldRateTimes100` return. The load path (`civ5core_load_save`, also under `civ5core_load_private`)
runs `DoGameStarted`, then `ICvMap1::RecalculateLandmasses` — the exe's own post-load step (P1.5) —
whose `CvMap::recalculateLandmasses` resets water flags and landmasses and rebuilds the plot yields
(`CvMap::updateYield` → `CvPlot::updateYieldFast` → `CvCity::UpdateCityYields` for a worked plot whose yield
changes during the rebuild), so the reloaded city carries a freshly computed cache while the continuing game carries the
value of its last refresh. Measured (state21-01 on cl20 bytes and state21-03 on the CL21 core): the only static-yield difference between the
continuing game and its fresh-process reload is **Geneva (player 55, city 1166), `YIELD_FOOD` 2131 → 2106**; the read lab
`civ5core_cl21_probe_recalculate_landmasses` (the load path's map step) run once in the continuing process after the save
makes the whole state dump **byte-equal** to the reload (`9806bfac…`, 51,365,367 bytes) and every city's static yields equal.

Decision: **expected difference with a rule** (row 47), not a byte-equal reload: making it byte-equal would mean running
the post-load step in the continuing game (a gameplay-visible cache refresh the original does not make at save time) or
skipping the exe's post-load step on load. Reload equality = observation equal **and** state dump equal to the continuing
game after the same post-load step (the read lab `civ5core_cl21_probe_recalculate_landmasses`, `CIV5_CL10_READ_LAB`,
called only after the save). It is VP's own cache behaviour: the original's reload refreshes it the same way.

### 2. EUI UnitPanel 1988 in the T130 returned choice

`m4.py` runs UnitPanel's `UpdateDisplayNow` (armed by `SerialEventUnitInfoDirty` → `UpdateUnits`) in the T130 returned
choice before the Forge answer, as the unchanged client's frame does: head unit **1003**. On cl20 bytes (state21-01) the
next read after `unit:GetID()` (2002) is **`Game.CanHandleAction`** (UnitPanel.lua:1044, UpdateUnitActions; the GetX/GetY
of 2006, `Events.UnitSelectionChanged` and `MovesLeft`/`GetPlot` pass); a census (refused natives return nil) then reached
`CanHandleAction` ×543 and the portrait/stats reads `HasName`, `IsGreatPerson`, `GetName`, `GetExperience`, `GetLevel`,
`ExperienceNeeded` before it stopped on the nil values. CL21 admits `Game.CanHandleAction` (a query:
`CvGame::canHandleAction` → the head unit's `CanStartMission`/`canDoCommand`/`CanDoInterfaceMode` tests) and the
getters of UpdateUnitActions/Portrait/Promotions/Stats/HealthBar and UpdateCityPortrait read from UnitPanel.lua
1023–1590 (row 45; the static list covers the branches the census could not reach). Measured on the final bundle (state21-04): as loaded and as a census, 1,102 natives, **0 refused**, the update returns normally; state hash equal before/after. (state21-03 on the previous core: the only refusal left was `UI.GetUnitFlagIcon`, admitted in the final core.)

### 3. The analyst track's engine requests (C6o Q1–Q3)

- **Q1 (row 35):** `UI.CanSelectionListWork/Found` now scan the engine selection list through `ICvUnit1::CanWork` /
  `CanFound` (C6O-SELECT-01..04: any resolvable entry, owner 0..63, stale IDs skipped, arguments ignored), replacing
  CL20's `Units.WorkRate/Found` table read of the head unit. The engine list holds at most one entry (non-clearing or
  group inserts are refused as unsupported), so the multi-entry case of C6o Q1 cannot be formed: INTERIM for
  multi-entry lists. Measured (state21-01/03, M4): worker 1628 work true / found false, settler 3531 false / true, the empty list
false / false, the same values with Lua arguments; R129 `UnitSelectionCleared` listener false / false (as CL20).
- **Q2 (rows 36–41):** the busy value per window. `IsGameCoreBusy` with arguments returns no results (C6O-BUSY-01).
  The engine value is `true` only inside an AI-progress callback outside a hook; every window is measured on the engine
  (503/503 AI-progress callbacks true (T128→T140), 0 NotificationPanel refusals; R129 and the 9 M4 returned choices and diplomacy states 0; 10/10 idle turns 0; `select("#", IsGameCoreBusy(1))` = 0); the mapping to the exe's scheduler counter is explicit INTERIM for the AI-progress callback, hooks, the returned
  choice and the returned diplomacy (C6O-UNKNOWN-01: unmeasured exe phases), and a measured match only at idle
  (C6O-BUSY-04). No read admission was widened to lower an audit count.
- **Q3 (rows 42–44):** a report, nothing reordered. The engine has no pending dirty set: `setDirty` inside native
  gameplay goes live with one ScoreDirty per Score record, where C6O-DIRTY-01/02 would replay the last-true bits ascending
  at one merge with one ScoreDirty (R129: 2,905 records, 9 vs 1); there is no merge point (C6O-DIRTY-03). The frame F1
  (one stream, posting order, drained until `[]`) is neither the C6q local pump nor the C6r busy-gated root entry; in
  R129 the 82 intermediate AI-status events precede all 10 gameplay events (820 pairs the local pump would invert).
  UI-thread frames show no difference.

### 4. Chains outside the M3 path

`state20.py --chains` loads the C5o chain contexts (their VFS winners) into the probe with census listeners (inside them
only, a refused native returns nil and is counted per context/event/native; their errors stay in the wrapper).
CityBannerManager 1597: `Plot.GetPlotIndex` admitted, 321 refusals (state21-01) → 0 (state21-04, 331 listener calls); the 1833 `ActivePlayerTurnStart` loop and the branch after 1597 are not reachable in the probe (no city banners are created there: `g_cityBanners` is empty), so their reads are unmeasured. TechHelpInclude 677 (CP TechPanel, `SerialEventGameDataDirty`): `Player.HasTech` ×5 refused (state21-03) → 0 (state21-04, 263 natives). CultureOverview 1679: `GetSwappableGreatWriting` and the great-work reads admitted; refused 8 (state21-01) → 12 next reads (state21-03) → 0 (state21-04, 925 natives; its 1655 error is the harness GameInfo stand-in, not a refusal). InfoAddict: **not admitted** — the DataManager listener at 354 (`SerialEventEndTurnDirty`) also writes `Player.SetReplayDataValue` (80 writes at the idle resume, which change the T140 state: state21-03/04 `7e02e431…` vs CL20/state21-01 `222c7407…`), a state write in the returned choice needs a contract decision, not a read admission; 298 `GetPlayerColors` and 105 `GetRealPopulation`/`GetNumPlots` are admitted and pass, their chains then stop at `Game.GetStartTurn` and `Player.CalculateGrossGold`/`GetMilitaryMight` (refused, left for that decision). Admitted with measurement 3/4 (CityBannerManager only for 1597).

### Measured (state21-04, final bundle)

state21-04 (final bundle 33612e8b): status PASS; R129 PASS; M4 PASS (T130→T140); reload observation equal True, state equal False, rule (row 47) equal True; static-yield differences [{"player": 55.0, "city": 1166.0, "name": "Geneva", "changed": {"0": [2131.0, 2106.0]}}].

### Regressions

32 PASS / 0 FAIL / 128 NOT RUN on the final bundle (one native slot, cl21-batch-1 17:09–18:56 local, within 110 minutes; queue started 3 h 02 min before the 20:11 deadline). CL20's 117 unrun rows first: 32 PASS, 0 FAIL, 85 NOT RUN (budget; cl2 missing inputs); CL20's 43 PASS rows: NOT RUN (budget).

### Reproduction

`prepare.py`, `reuse_cl20.py`, `prepare_regressions.py`; build `build.py --name N --jobs 2 db_x64 civ5core64
civ5core64-link-final`, package `finish.py N` (civ5core64 rebuilt; civ5host64 and the rest are cl20's by hash). Probe:
`state20.py --name N --chains --m4 10` with `CIV5_CL21_BUNDLE` absolute; `CIV5_STATE_TRACE=FROM-TO` plus
`save_trace.py <run>/core --dll <bundle>/CvGameCore_Expansion2.dll` (with `CIV5_TOOLCHAIN` pointing at the toolchain)
symbolizes the state-hash writes in a byte range. Evidence: `evidence21.py --status S --run N [--ledger L]`.
Regressions: `regressions.py --workers 1 --bundle host/out/cl21 --out … --deadline-utc …`, then `ledger.py`.


## CL22

CL22 answers decisions 150–151: the two engine stops on the client's M4 path (C5r Q1 at T132, C5q Q1 at T133), the
InfoAddict writes in the returned choice, the CityBannerManager branches that need banners, and the regression
remainder. Rows 48–51 of the single resume table in [CONTRACT](../CONTRACT.md); the bounded
[evidence](../../stand/evidence/cl22-leader-reply.json) indexes the runs. Every change is additive.

### 1. `ICvUserInterface::GetSelectedUnits` (row 50, C5r Q1)

CP InGame.lua:997/1003 calls `Player:GetRecommendedWorkerPlots()` / `GetRecommendedFoundCityPlots()` when End Turn selects
a worker/settler; VP enumerates `GC.GetEngineUserInterface()->GetSelectedUnits()`, which was an unsupported stub (process
exit 78). `Cl4UserInterface::GetSelectedUnits` (lua_bridge_adapters.h) returns an `ICvEnumerator` over the engine
selection list of row 35 (at most one entry; an unresolvable owner/ID gives an empty enumerator); each `GetCurrent` is a
new `ICvUnit1` the caller owns. Measured (state22-05): worker 1628 → one directive `66,38` build 0; settler 3531 → found
plots `74,31 73,32 61,37`; empty list → nil for both.

### 2. The answered speaker's reply: the reply window (row 48, C5q Q1)

The original: DiscussionDialog `OnButton1` (state 28) calls `Game.DoFromUIDiploEvent(WORK_WITH_US_RESPONSE, …)`; VP answers
with `GameplayDiplomacyAILeaderMessage(Venice, DIPLO_UI_STATE_BLANK_DISCUSSION, "Fantastic.")`, which the exe delivers to
`Events.AILeaderMessage`; DiscussionDialog's `LeaderMessageHandler` shows it (state 12: no answer buttons) and the screen
closes through its own **BackButton** (`OnBack` → `UIManager:DequeuePopup`, `UI.RequestLeaveLeader`). CL8 queued that
message and never consumed it, so at T133 it sat ahead of (14, 13) and `civ5core_lua_dispatch_pending` refused.

Rule chosen: **delivery, not consumption.** When an answer completes the decision and every message posted inside it is
the speaker's (the FIFO held nothing before), the answer opens the *reply window* (`CL22.LeaderReplyOpened`) instead of
leaving the leader view. `civ5core_lua_dispatch_pending` delivers the reply entries (1 each, then 0) to the same
`AILeaderMessage` callback; inside the window the pending-decision reads apply with the reply's speaker/state; no answer
is accepted; `civ5core_end_turn_interactive` is refused while a delivered reply is open. The client's control is
DiscussionDialog's **BackButton**: `UI.RequestLeaveLeader()` after delivery closes the window (no command,
`CL22.LeaderReplyClosed(player, "RequestLeaveLeader")`, then `CL8.LeavingLeaderViewMode`, leader root down); the CL9 UI
gate admits that call and `Set/GetLeaderHeadRootUp` in the window. A caller without the leader screen that continues
without dispatching retires the reply at the continuation (`LeaderReplyClosed(…, "retired_undelivered")`).
Diagnostics: `CL22.LeaderMessageQueued(player, state, size)` per queued message and `CL22.AnswerCompleted(speaker,
before, after, replies)`; with the client UI stream enabled these engine records arrive through
`civ5core_ui_drain_callbacks`.

Measured on the final bundle (state22-05, `state20.py --chains --m4 10`, the C5q client path: every returned diplomacy is
dispatched to the probe's `LeaderMessageHandler` prologue and answered by the installed VP DiscussionDialog / EUI
TradeLogic body inside `civ5core_lua_pending_response`): T130 production (Forge) → T131 Venice 28 → `OnButton1` →
`diplomacy_choice 16 1` → reply window: before delivery `RequestLeaveLeader`/`DoFromUIDiploEvent` refused, dispatch 1
("Fantastic.", state 12) then 0, continuation refused while open, `OnBack` closes it, a second leave refused, dispatch 0,
state dump equal across the window, no request added → T132 worker Sleep (with the worker recommendations) → T133
(14, 13) `OnButton1` → `OnBack(true)` → `diplomacy_choice 14 1`, (18, 4) TradeLogic `OnBack` →
`diplomacy_choice 18 0` → T134 research → T136/T138 production → T139 city event, (7, 12) `OnBack` → **T140**; private
save at T140 and fresh-process reload equal by the row-47 rule (observation equal; state after the post-load step equal).
state22-03 (dev core, the same answers without delivering the reply, i.e. retired at the continuation) reaches the
same T140 state (`f60016c3…`): the window changes no game state.

### 3. InfoAddict in the returned choice (row 49)

`InfoAddictDataManager.lua`'s `SerialEventEndTurnDirty` listener (`EndTurnDetector` → `SavePlayerDataTurnEnd`) reads 28
player stats per major and writes four `Player.SetReplayDataValue` per major. Decision: admit the reads (`GetStartTurn`,
`CalculateGrossGold`, `GetMilitaryMight` — VP's lazy might cache, refreshed once per turn as the original's call does —
and the rest of the list) and the one write, only in the returned choice outside a transaction, where the original's
frame delivers `SerialEventEndTurnDirty`; the write touches the replay-data map only. Repeatability rule: the state hash
includes the replay data, so runs compare equal only with the same contexts loaded. Measured (T130, census listener):
0 refusals, 80 writes, 80 replay rows added (4 `INFOADDICTDATASET_*` sets, turn 130), none removed; dump +640 B
(80 × 8 B, players section); observation and legal commands unchanged. Next read outside the row:
InfoAddictHistoricalData's `ActivePlayerTurnStart` reads `Game.GetTurnYear` (1 refusal, left).

### 4. CityBannerManager 1833 and the branch after 1597 (row 51): NOT RUN

C6y's measured heights were merged into main during CL22 (`3b722ce`, accepted PARTIAL): the banner callback still stops
at the hidden `SVRangeStrikeButton.Anchor` (CityBannerManager.lua:1009) for missing projection/visibility, before the
ordinary `TeamCityBanner` (1041); no banner is created, so `g_cityBanners` stays empty and neither branch is reachable
(the heights are a client provider; the engine probe has none). Banners 0/2.

### Regressions

52 PASS / 0 FAIL / 108 NOT RUN on the final bundle (one native slot, cl22-batch-1 22:17–00:05 local, within 110 minutes;
queue started 3 h 03 min before the 01:21 deadline). CL21's 128 unrun rows first: 52 PASS, 0 FAIL, 76 NOT RUN (budget;
cl2 outside the batch); CL21's 32 PASS rows: NOT RUN (budget). Ledger `E:\civ5-cl22-20261019\work\final-ledger.json`.

### Reproduction

`prepare.py`, `reuse_cl21.py`, `prepare_regressions.py` (host/work/historical → `E:\civ5-cl10-20261016\historical`); build
`build.py --name N --jobs 2 db_x64 civ5core64 civ5core64-link-final`, package `finish.py N` (civ5core64 rebuilt; the
rest are cl21's by hash). Probe: `state20.py --name N --chains --m4 10` with `CIV5_CL22_BUNDLE` absolute. Evidence:
`evidence22.py --status S --run N [--ledger L]`. Regressions: `regressions.py --workers 1 --bundle … --out … --deadline-utc …`,
then `ledger.py`.


## CL23

CL23 answers decision 153: the client's engine requests (C5s), InfoAddict's last refusal, a repeat pair on the final
bundle, the reply window's other shapes and the regression remainder. Rows 48 (amended), 52–53 of the single resume table
in [CONTRACT](../CONTRACT.md); the bounded [evidence](../../stand/evidence/cl23-repeat-turnyear.json) indexes the runs.

### 0. C5s requests (row 54)

`client/spec/c5s-open-questions.md` (C5s worktree) had no engine request at 01:31 and 03:34; at 04:12 C5s added Q4/Q5
"CL requests" (ten refusals in the returned choice; request 1, TechButtonInclude.lua:154 `Player.GetCivilizationBuilding`,
stops M4 at T134 in the TechTree display). My watcher matched only the literal «CL-запрос» and I read it at 04:31, after
the final bundle, the pair and the regression batch: closed **1/10** (request 3 = `Game.GetTurnYear`, row 52). Row 54 holds the
admission design from the VP source for the other nine (argument checks where VP indexes unchecked); NOT RUN.

### 1. `Game.GetTurnYear` in the returned choice (row 52)

InfoAddictHistoricalData's `ActivePlayerTurnStart` listener (`turnStartHandler` → `DrawGraph`) reaches InfoAddictLib.lua:350
`Game.GetTurnYear(turn)`. `CvGame::getTurnYear` → `getTurnYearForGame` is arithmetic over the game speed's turn
increments and the `Months` count (no index from the argument, no write), so it joins `cl16WindowReads`. Measured: the
listener's refusal 1 (CL22) → 0 and its follow-on error (`InfoAddictLib.lua:353`, comparing the refused nil) is gone;
all seven chain contexts have 0 refusals in the R129 frame and the M4 run; T140 state unchanged (`f60016c3…`).

### 2. The reply window's other shapes (row 48)

CL22 opened the window only when the FIFO was empty before the answer and every entry posted inside it was the
speaker's. CL23 opens it whenever the completing answer posts at least one entry by the speaker: the speaker's entries
(posting order) move to the FIFO head — the original's synchronous `Events.AILeaderMessage` shows them on the open
DiscussionDialog — and every other entry (queued before, or another player's posted inside) keeps its order behind them
and is dispatched after the close by the CL8 rule. On the owner's path neither shape occurs: the four M4 answers
(T131, T133 ×2, T139) all report `CL22.AnswerCompleted` `queued_before` 0, and only T131 has replies (1 of 1, the
speaker's); VP's `CvDiplomacyRequests` activates one request at a time. No probe; the T131 window is unchanged on the
final bundle (delivery, refusals, close, dump `ba8ffbb5…` equal across it).

### 3. Repeat pair on the final bundle (row 53)

CL22's T140 agreement came from two different reply paths (state22-03 retired, state22-05 delivered). CL23 ran the same
command twice on the final bundle (`CIV5_CL23_BUNDLE=E:\civ5-cl23-20261020\host-out\cl23`): state23-04 and state23-05 are
**EQUAL** under `repeat.py` (M4 decisions/commands, saved and reloaded state hashes, R129 frame states, deliveries,
requests, units, final step). T140 state `f60016c3…`, reload after the post-load step `d0e24a4f…`, observation equal. A
first attempt, state23-03, stopped at T132 on the turn deadline after nine 60-s running-memory waits (free commit
384 MB, below the 1024 MB in-process floor, while the client track ran); it is excluded, not counted as a pair member.

### 4. Regressions

29 PASS / 0 FAIL / 131 NOT RUN on the final bundle (one native slot, cl23-batch-1 02:41–04:29 local, within 110 minutes;
queue started 2 h 38 min before the 05:19 deadline). CL22's 108 unrun rows first: 29 PASS, 0 FAIL, 79 NOT RUN (budget;
cl2 outside the batch); CL22's 52 PASS rows NOT RUN (budget). The batch waited 37 minutes at the 4096 MB native-start
gate (cl5-case-production 19, cl9-private-refusals 18) while the client track ran. Ledger
`E:\civ5-cl23-20261020\work\final-ledger.json`.

### 5. Bundle

`E:\civ5-cl23-20261020\host-out\cl23`: civ5core64 `bfc8c00c…` (build-02; GetTurnYear and the reply shapes), its pdb and
build.json differ from cl22; civ5host64 `f32a7043…`, CvGameCore_Expansion2 `5acc5e02…`, r1_lua `6811db72…`, r1_sqlite
`2e6fcab7…`, zlib1 `cb7ab378…`, the libs and the other pdbs equal cl22's by hash. SHA256SUMS with bare names.

### Reproduction

`prepare.py`, `reuse_cl22.py` (from `E:\civ5-bundles\cl22` by hash), `prepare_regressions.py` (host/work/historical →
`E:\civ5-cl10-20261016\historical`, read only); build `build.py --name N --jobs 2 db_x64 civ5core64 civ5core64-link-final`,
package `finish.py N`. Probe: `state20.py --name N --chains --m4 10` with `CIV5_CL23_BUNDLE` absolute; pair `repeat.py A B`.
Evidence: `evidence23.py --status S --run N… --ledger L --repeat R`. Regressions: `regressions.py --workers 1 --bundle … --out …
--deadline-utc …`, then `ledger.py --batch …/summary.json`.

## CL24

CL24 answers decision 154: the client's M4 stop at T134 (C5s Q4, the EUI TechTree display in the returned research choice)
and the other C5s Q5 requests. Rows 54 (status), 55 and 56 of the single resume table in [CONTRACT](../CONTRACT.md); the
bounded [evidence](../../stand/evidence/cl24-techtree-requests.json) indexes the runs.

### 0. Watching the client's questions

`client/spec/c5s-open-questions.md` was read at 04:38 and then watched by SHA-256 every 60 s (not by a literal marker; log
`E:\civ5-cl24-20261020\work\c5s-watch.log`, every version copied there). Changes: 05:17 (Q7, save/reload at T133), 05:48
(Q7 "Repeat: YES", line endings), 05:58 (the C5s worktree was removed at its merge; the same file in main is equal to the
05:48 copy). From 06:03 the watcher covers main's file and C5t's `client/spec/c5t-open-questions.md` (created 07:01).
None of these adds an engine request; at 08:52 C5t added Q4 "CL-запрос" (move offers for a fortified or sleeping
head unit) — NOT RUN, row 57 holds the design. C5t Q1 notes that Map reads are refused inside a returned decision: in the returned
mandatory choice they are admitted now (row 56); inside a returned diplomacy decision they stay refused (unchanged).

### 1. TechTree on the client's path (row 55, request 1)

CL22/CL23 answered T134 by submitting `research_choice` directly; the client opens the original UI. `cl24_probe` follows
it: EUI ImprovedTechTree/TechTree.lua is loaded as a context at startup (its body and TechButtonInclude/TechHelpInclude
run on `SequenceGameInitComplete`; `PopupPriority` is the client's c7c table), and at the returned research choice
`m4.techtree` runs NotificationPanel's installed `GenericLeftClick` inside `civ5core_lua_pending_response`
(`notification_activate`), delivers the `ui.AddPopup` record (`BUTTONPOPUP_CHOOSETECH`) to `Events.SerialEventGameMessagePopup`,
and clicks the chosen tech's `TechButton` (its registered `Mouse.eLClick`, `TechSelected` → `Network.SendResearch`) inside
the response. The popup runs twice: as delivered, and with TechTree's full refresh armed by its own
`GameEvents.CityConstructed` listener (a world wonder, TechTree.lua:760) — the full refresh is where TechButtonInclude's
`AddSmallButtonsToTechButton` reads the chain the client met (154 `GetCivilizationBuilding`, 242 `AnyoneHasWonder`,
224 `IsCorporationFounded`, 381 `GetSpecificUnitType`, 455 `GetCivilizationBuilding`).

Core: those reads join `cl16WindowRead` with argument checks (row 55). Probe fixes found on the way: the exe's
`Locale.Length`/`Locale.TruncateString` (TechTree.lua:100/362; state24-01 stopped TechTree's init there); GameInfo
table conditions evaluated as the engine's SQL (case-insensitive column names, boolean = 1/0 — VP's `Units.PrereqTech`
against TechButtonInclude's `{PreReqTech=…}`; before the fix the chain's unit/building loops were empty in the probe);
the probe's `UI.GetUnitPortraitIcon` returns the unit's own portrait (CL18 returned an empty atlas, and VPUI_core.lua:133
`IconHookupOrDefault` then indexed a nil atlas inside TechTree's init — state24-03).

Measured: state24-02 (dev bundle = cl24 binaries by hash, TechTree listeners as a chain census): 0 refusals in both popup
deliveries (773 / 1,152 natives), 82 TechButtons with a click callback, the click submits `research_choice 0 -1
TECH_CONSTRUCTION` (the CL5 policy's choice) with 0 refusals; M4 continues T135 → T140 and the T140 private save reloads
equal in a fresh process (row-47 rule). T140 state `a9ef66f3…` differs from CL23's `f60016c3…`: the client's
`notification_activate` now precedes the answer.

Final bundle (build-02), TechTree listeners as the client's (state24-04, T130 → T135): the popup as delivered (773
natives) and the full refresh (1,805 natives: `GetCivilizationBuilding` 231, `GetSpecificUnitType` 182, `AnyoneHasWonder`
155, `UI.GetUnitPortraitIcon` 95, `IsCorporationFounded` 8) have **0 refusals** and 0 listener errors; 82 buttons are
clickable; the click submits `research_choice 0 -1 TECH_CONSTRUCTION`; T135 save and fresh-process reload are equal by
the row-47 rule. T135 state `c3dd296b…` equals state24-03's (build-01). No T140 run on build-02 (budget: one native slot,
the regression batch followed).

### 2. The other requests (row 56)

Request 5's call is `Player.GetOthersGreatWorks` at CultureOverview.lua:1796 (`DisplayOthersWorks`), not inside
`SelectOthersWork`. Requests 2, 4–10 are admitted (plain getters, or argument-checked where VP indexes unchecked) and
measured in the T130 returned choice: the client's call forms admitted, the out-of-bounds forms refused or nil, 27/27
(build-01), 32/32 with request 2's next reads (build-02: TechPanel's unit tooltip `Player/City.GetUnitProductionNeeded`,
`Player.GetUnitUpgradeCost`, Units IDs only), state equal. CultureOverview's listener has 0 refusals; TechPanel's now
reaches its building tooltip and meets `Player.GetTradeBuildingModifier` and `Game.IsWorldWonderClass` there (not
admitted in CL24; the listener fails, M4 is not blocked). Listener-level measurement of CityBannerManager,
PlotHelpManager, YieldIconManager, CityView 1865, Destination and Squads stays with the client (no banners / mouse-over /
city-screen loop / contexts in the engine probe).

### 3. Regressions

**PASS 9 / FAIL 0 / NOT RUN 151** of 160 (CL23's 131 NOT RUN rows: 9 / 0 / 122; CL23's 29 PASS rows not queued). One native slot, cl24-batch-1 07:37–09:10 local (93 min, capped at 09:10); the queue started 2 h 01 min before the 09:38 deadline — later than the 2.5 h rule, because the final-bundle run state24-04 (the item-1 measurement) went first. Ledger `E:\civ5-cl24-20261020\work\final-ledger.json` (receipt host/work/cl8/cl24-batch-1/summary.json).

### 4. Bundle

`E:\civ5-cl24-20261020\host-out\cl24`: civ5core64 `3348ee8d…` (build-02, the only rebuilt binary; its pdb, lib and
build.json differ from cl23; build-01's package `3c154690…` is kept as `cl24-build01`); civ5host64 `f32a7043…`, CvGameCore_Expansion2 `5acc5e02…`, r1_lua `6811db72…`, r1_sqlite
`2e6fcab7…`, zlib1 `cb7ab378…` and the other pdbs/libs equal cl23's by hash (`reuse_cl23.py` from `E:\civ5-bundles\cl23`).
SHA256SUMS with bare names.

### Reproduction

`prepare.py`, `reuse_cl23.py`, `prepare_regressions.py` (host/work/historical → `E:\civ5-cl10-20261016\historical`, read
only); build `build.py --name build-02 --jobs 2 db_x64 civ5core64 civ5core64-link-final`, package `finish.py build-02`.
Probe: `state20.py --name N --chains --m4 10` with `CIV5_CL24_BUNDLE` absolute (`CIV5_CL24_TECHTREE_CENSUS=1` runs TechTree's
listeners as a chain census). Evidence: `evidence24.py --status S --run N… --ledger L`. Regressions: `regressions.py
--workers 1 --bundle … --out … --deadline-utc …`, then `ledger.py --batch …/summary.json`.

## CL30

CL30 answers decision 171: the RG1 runner on cl27 (reconciled, detached, window rule), the measurement of CL29's rows 70–78
on cl27 + CL29's commits (bundle cl30), `Player.HasReachedEra` (row 59) and trade-gift's evidence at decision turns only.
Probe `host/cl30_probe` (cl29_probe + cl27_probe's queue and TechPanel lines; `CIV5_CL30_BUNDLE` absolute;
`CIV5_CL30_DEADLINE` for batches that outlive the session). Evidence `stand/evidence/cl30-longgame-runner.json`; RG1 in
[stand/regress/README.md](../../stand/regress/README.md#running-on-cl27-cl30).

### 1. RG1 runner on cl27

- Inputs: `host/work/historical` → `E:\civ5-cl10-20261016\historical` (junction, read only); `prepare_regressions.py` copied
  20 inputs by hash into `E:\civ5-cl30-20261021\historical\<family>` (junctions `host/work/cl3..cl9, r12, astra`), missing 0;
  `E:\civ5-bundles\cl27` → `host-out\cl27-base` by hash (18 files). Preflight: 160 rows, 1 with a missing input (as before).
- Reconciliation (RG1 item 5): `unit-build_remove_forest` directly (`regressions.py --only`, 120.2 s) and through the runner
  (`regress-check`, all other rows excluded, 119.9 s): PASS = PASS, inputs equal, 22 sha256 fields of the two `run.json`
  equal; 6 differ, all journals carrying the run directory name or wall-clock samples (`calls.jsonl` +10 bytes = the longer
  directory name, `core_requests.jsonl`, two memory-gate logs, a per-turn memory sample).
- Started detached 05:21 UTC (pid 19896), data `E:\civ5-cl30-20261021\regress`, queue 159 (cl2 excluded), history = the
  cl22/cl23/cl24 final ledgers and CL27's batch-1 ledger. First batch `cl5-canonical` + `cl5-fresh-reload`: PASS 800 s +
  PASS 116 s (memory wait 1 s). PAUSE held 05:37–08:25 UTC for this session's own native measurements.
- Window rule (decision 170 (c)): `<data>/UNTIL`; a row is admitted only if its typical length (own last duration → median in
  the history files → mean of this ledger) fits before it; otherwise the next fitting row runs, and with none the runner waits.
  Test `test_window_admits_rows_that_fit` (7/7 on the stand-in core).

### 2. Long game on cl30 (rows 70–79, 83)

Build `host/cl30_probe/build.py` (civ5core64 over the dev-cl26 tree, binaries replaced by cl27's by hash): build-01 (CL29
providers + HasReachedEra for Eras IDs), build-02 (spy check), build-03 (HasReachedEra any int32), **build-04 = bundle cl30**
(CL29 reads inside the click's response). Run `state20.py --name state30-0N --chains --m4 30` with `CIV5_CL29_POPUPS=1` and
`CIV5_CL30_EVENT_T139=1` (the T139 city event is censused too; CL29 started at T140).

| run | build | result |
| --- | --- | --- |
| state30-01 | 01 | T140 = state26-01 (`a9ef66f3…`); FAIL at T141 — the reads census's `IsCityEventChoiceValidEspionage(0,-1,0,0)` without spies hit VP's `GetSpyByID` PRECONDITION; TechPanel census 67/67, listener 12 refusals |
| state30-02 | 02 | stopped by this session during setup (rebuild for the HasReachedEra rule) |
| state30-03 | 03 | FAIL at T139: the census click consumed a request sequence, the prepared answer was stale; TechPanel 69/69, **0 refusals** |
| state30-04 | 03 | STOP at T143: the second research choice reused TechTree's state label; reads inside the response 2/23 |
| **state30-05** | **04** | **PASS T130→T160**; T160 save `6f419f73…` (state `08d245ae…`), fresh-process reload equal by row 47 |

state30-05, windows met T130→T160 (35 decisions): production choice ×11 (blocking 2), research ×2 (1; EUI TechTree T134 and
T143 PASS), city event ×1 (26, T139), policy ×1 (0, T143), leader windows ×20. New blocking windows censused in the client form
(blocking notification `GenericLeftClick` → `notification_activate` → the queued `BUTTONPOPUP` record →
`Events.SerialEventGameMessagePopup` to the 15 installed popup contexts):

- T139 `BUTTONPOPUP_MODDER_8` (CITY_EVENT_NOMADS): EventChoicePopupCity 21 natives, **0 refusals**, state equal around the
  delivery. The click itself changes the serialized state (`d3d38e2f…` → `be994373…`), so the client path's T140 is
  `0db5dc64…` (reproduced in state30-04 and -05), not the policy path's `a9ef66f3…` (state30-01 without the click).
- T143 `BUTTONPOPUP_CHOOSEPOLICY`: SocialPolicyPopup 21 natives, **0 refusals**, state equal (row 79).

Rows 70–77 reads at the T141 production choice (`cl29.READS`, capital, the first other major): **39/39** (idle; the refused
forms refused), state equal; inside an answer transaction that stages nothing **23/23** admitted (build-04; 2/23 before).
Staged-answer routes 11/11, state equal: archaeology, Maya, UN vote, raze/puppet/liberate an own city and sell the palace each
staged once and rejected by the engine preflight (no such blocker); disband, project purchase, `ChooseProduction` without an
annex and the 2-argument vote refused by the bridge. Row 77 CityView controls 5/5 (focus there/back, avoid growth there/back,
`Game.CityPurchaseUnit` → `city_purchase` UNIT_WORKBOAT), one command each; no buyable plot. Row 78 leader reads at T131
(speaker 16): **24/24**, state equal. TechPanel (row 59) at T130: 69/69, listener 0 refusals.

Not met by T160 (NOT RUN): League (70), city capture (71), archaeology (72), player and espionage events (74), Maya (75), UN
vote (76), unseen AI message states (78), religion/free item/pantheon/ideology/faith great person (79), splashes (83, the census
covers blocking popups only). The labs (`cl7-case-city_*`, `minor_*`, `cl9-choice-league_*`) were not run: they answer through
the CL9 call sites, not the popup delivery, and a census harness for them is not written.

### 3. Row 59: `Player.HasReachedEra`

InfoTooltipInclude.lua:3713 calls `pActivePlayer:HasReachedEra(iNumEras - 1)` with `iNumEras = #GameInfo.Eras` (line 19) —
the raw length of a GameInfo table (in the client's Lua, 0 → the argument −1). `CvPlayer::HasReachedEra` compares the team's
current era with the argument (no index), so any int32 is admitted (`cl16WindowRead`); non-integers, strings and
out-of-int32 values are refused. Build-01 admitted only Eras IDs: state30-01's TechPanel listener still refused 12 calls;
build-03: census 69/69 (`HasReachedEra(#GameInfo.Eras - 1)`, `(100000)` admitted; 0.5, a string, 2^31 refused), state equal,
**TechPanel listener 0 refusals** (state30-03/04/05).

### 4. trade-gift at decision turns (decision 170 (b))

`r12_probe.py --evidence-at-decisions` (only trade-gift, added by `host/cl30_probe/regressions.py`): the pending copy, its
deferred audit and the `legal_commands` query are taken only at the deal's decision (the gift, leader state 41); other AI
dialogs are answered with the next sequence (`reply id + 1`, checked against `legal_commands` at every decision); the boundary
audit runs only after a decision turn and on the last turn; the standalone replay compares pending legal lists and pending
boundaries only where they were taken (`host/cl3_probe/run.py`). The persistence check is unchanged (save at the final
boundary, fresh-process reload compared on the final state, standalone v2 reload).

Measured on cl27 (`host/work/cl8/cl30-direct-trade-gift`, 0 s memory waits) against CL26's full-evidence run on cl26
(`cl26-batch-1-trade-gift`, read only; 360 s of its 2354 s were memory waits), `host/cl30_probe/trade_gift_compare.py`:
**PASS, result equal** — same 28 turns (139→167), the same 41 commands and 24 dialog answers, final boundary `step_65`
with equal semantic paths and observation bytes, reload comparison equal, standalone v2 reload PASS. Pending copies 24 → 1
(the one gift decision, T166), boundary audits 41 → 1. Time 2354 s → **1774 s**; without the old run's memory waits
1994 s → 1774 s (−220 s: core turns 1064 → 928 s, standalone replay 802 → 737 s). The AI turns dominate; CL27's ~10 min
estimate was optimistic.

### 5. Fixes found by the measurement

- **Espionage reads (row 74):** `City.IsCityEventChoiceValidEspionage(choice, -1, 0, 0)` by a player without spies hit VP's
  `CvPlayerEspionage::GetSpyByID` PRECONDITION (fatal in this build; state30-01 T141, the run ended). The spy must now be one of
  the spy owner's (`0 ≤ spy < Player.GetNumSpies()`, read through the unwrapped native); `GetEspionageValues(event, spy)` the
  same for a real event (event −1 reads no spy). QUIRKS Q-010 (a declared deviation: the release DLL answers false/"").
- **Sequence after a census (probe):** the popup census clicks the blocking notification (`notification_activate`) and the
  routes/CityView steps submit their own requests, so the answer chosen before them carried a stale sequence (state30-03 T139,
  "invalid request id"); m4 now re-chooses it from a fresh `legal_commands`.
- **Reads inside the click's response:** CL29's popup reads were admitted idle only (`windowRead`); inside
  `civ5core_lua_pending_response` 21 of 23 were refused (state30-04 T141). `cl29Read` is now part of that branch (build-04).
- **Snapshot labels (probe):** a step met again (second research choice T143) reused its state label, which the core refuses;
  labels met again are numbered.

## CL27

CL27 answers decision 160: C5v's engine requests, the regression queue from `unit-build_remove`, the reload and repeat
pair on cl26, and TechPanel's last three reads (row 59). Row 59 (extended) of the single table in
[CONTRACT](../CONTRACT.md); the bounded [evidence](../../stand/evidence/cl27-regressions-reload-techpanel.json) indexes
the runs. Probe: `host/cl27_probe` (cl26_probe with CL27 paths; `CIV5_CL27_BUNDLE` absolute).

### 0. Watching the client's questions

C5v's `client/spec/c5v-open-questions.md` (C5v worktree, read only; main had no copy) was watched by SHA-256 every 60 s
(log `E:\civ5-cl27-20261020\work\watch\c5v-watch.log`, each version copied beside it). The file appeared at 20:17
(`0ee718ad…`): Q1 Stack wrapping (client fix), Q2 camera edge/arrow keys (client), Q3 unit hot keys (client, analyst
question), Q4 row 60 on the client's T138 path — the client copies the engine's `UI.SelectCity` into each context's `UI`
table; its measurement (m01/m02) is the client's. **No CL-запрос** (the only occurrence is the header's explanation). Unchanged
to the status. `UI.SelectCity` on the client's path: not measured by the client before the status — NO.

### 1. Regressions

Queue (`host/cl27_probe/regressions.py`): CL26's order without CL26's 13 PASS rows (146 rows, cl2 not queued), first
`unit-build_remove`. Batch 1 (`cl27-batch-1`, 18:35–20:25, its own background command running regressions.py directly,
started 3 min after launch) on the cl26 binaries (`E:\civ5-bundles\cl26` copied by hash to `host-out\cl26-base`,
civ5core64 `ec212765…`): 11 PASS, 0 FAIL; cl5-canonical admitted, waited 37 min for memory and was cut by the batch's
admission deadline (NOT RUN). Ledger `E:\civ5-cl27-20261020\work\ledger-batch1-cl26base.json` (manifest
`cl26-base-source-manifest.json`). Batch 2 NOT RUN: the session stood still from 20:44 to 22:40 (no output from my processes — likely a session pause; the
background commands were ended at resume), which also stopped state27-01; the remaining time went to the TechPanel measurement.

Row durations (minutes; memory waits = gate WAIT records × 60 s):

| row | status | min | memory waits |
| --- | --- | --- | --- |
| unit-build_remove | PASS | 24.4 | 22 |
| unit-build_remove_forest | PASS | 2.0 | 0 |
| unit-build_remove_jungle | PASS | 2.1 | 0 |
| unit-build_remove_marsh | PASS | 2.2 | 0 |
| unit-build_repair | PASS | 2.0 | 0 |
| unit-build_road | PASS | 2.0 | 0 |
| unit-build_scrub_fallout | PASS | 2.0 | 0 |
| unit-build_trading_post | PASS | 2.1 | 0 |
| unit-build_villa | PASS | 21.9 | 19 |
| unit-build_well | PASS | 2.4 | 0 |
| unit-disembark | PASS | 2.3 | 0 |
| cl5-canonical | NOT RUN | 45.3 | 37 |

**Where the long rows' time goes** (CL26 receipts, gate timelines): trade-embassy-duplicate 57 min = 43 min memory waits
(`cl3-open-reload`) + 10 AI turns; trade-gold 30 min = 25 min memory waits (`cl3-load-caller-dlls`), its own work ~5 min
(trade-gpt, same shape, 5 min with no waits); trade-gift 39 min = its check plays 28 AI turns (`--turns 28`; 630 s of turn
time) with a pending-copy snapshot/audit and a legal query after each turn (~15 min) plus 6 min of memory waits. In CL27
unit-build_remove (24 min) and unit-build_villa (22 min) are 2-minute rows that waited 22 and 19 min. **Proposals
(owner's decision):** (a) run batches when no client process holds ~10 GB of commit (C5v's `client` held 9.8 GB; the 4096 MB
native-start gate then waits) — or give the regression slot the window between client runs; (b) trade-gift: keep the 28
turns but take the pending snapshot/audit and the legal query at the deal's decision turns and the last turn instead of every
turn (the persisted-gift check reads the final state; ~10 min saved); (c) start long rows only when ≥ their typical length
remains before the admission deadline (cl5-canonical was admitted 45 min before it and cut).

### 2. Reload and repeat pair on cl26

state26-01's T140 save (`T140.c5rt` `4c996303…`, copied by hash with its journals to `work\state26-01-copy`) reloaded in a
fresh process on the cl26 binaries (`state26-01-reload27`, 20:26–20:37, 10 min of memory waits): PASS, state
`4f048e3b…` and observation `0e361433…` — the observation equals the saved one and the state equals CL25's reload of the
same T140 state (`a9ef66f3…` → `4f048e3b…`, row 47's one-byte post-load rule). **Reload YES.** Repeat pair on cl26: NOT RUN
(no native slot left after the stall).

### 3. TechPanel (row 59)

Admitted (host/core/lua_bridge_pending.cpp `cl16WindowRead`, declared in `window_reads`): `Game.GetBuildingYieldChange` /
`Game.GetBuildingYieldModifier` (building, yield) — `GC.getBuildingInfo`/`getYieldInfo` then `CvBuildingEntry::GetYieldChange/
GetYieldModifier(yield)` index per-yield arrays → Buildings and Yields IDs only; `Player.GetScalingNationalPopulationRequired`
(building) → a Buildings ID only. Measured on the final bundle (state27-02, cl27, from 22:42): T130 census **63/63**, state equal
(client forms admitted; `GetBuildingYieldChange(-1, 0)`, yield 100000, yield 0.5 and `GetScalingNationalPopulationRequired(-1)`
refused). TechPanel's `SerialEventGameDataDirty` then reaches **`Player.HasReachedEra`** (12 calls, not admitted — no build and
measure cycle left): **0 refusals NO**. M4 not blocked. state27-01 (20:37, same bundle) was stopped by the stall before T130.
The same run went on to T140 on cl27 (decisions as CL26; the T138 `select_city` step again NOT RUN — no other own city with an
empty queue on the probe path): state `a9ef66f3…` (= CL24–CL26), save written, fresh-process reload differs by row 47's one
byte and the continuing game's post-load step gives the reload's `4f048e3b…` (equal) — the CL27 admissions do not change play.

### 4. Bundle

`E:\civ5-cl27-20261020\host-out\cl27`: civ5core64 `7d65bc4d…` (build-03: `db_x64 civ5core64 civ5core64-link-final`; build-01
compiled without linking, build-02 linked without db_x64 — both discarded), everything else = `E:\civ5-bundles\cl26` by hash
(`reuse_cl26.py`; CvGameCore_Expansion2 `5acc5e02…`, civ5host64 `f32a7043…`, r1_lua `6811db72…`, r1_sqlite, zlib1, libs,
manifest). SHA256SUMS with bare names, 17/17 OK. Not copied to `E:\civ5-bundles` (lead's step).

## CL26

CL26 answers decision 158: the regression debt (two one-slot batches), C5u's engine request (Q3), and the rest of
TechPanel's tooltip reads (row 59). Rows 59 (extended) and 60 of the single table in [CONTRACT](../CONTRACT.md); the
bounded [evidence](../../stand/evidence/cl26-regressions-techpanel.json) indexes the runs.

### 0. Watching the client's questions

C5u's `client/spec/c5u-open-questions.md` (C5u worktree, read only; main has no copy yet) was read at 14:00 and watched
by SHA-256 every 60 s (log `E:\civ5-cl26-20261020\work\watch\c5u-watch.log`, every version copied beside it). Changes:
14:52 (Q2: the T134 TechButton click through the engine's `Network.SendResearch`, no request; **Q3: CL-запрос** —
`UI.SelectCity` in the returned production choice), 16:27 (Q4: cl25 rows 57/58 on the client's path, no request; Q5:
camera input, an analyst question). 17:49 the same file appeared in main (identical content), 17:54 the C5u worktree was removed; main's copy watched to the status.

### 1. Regressions (decision 158)

One native slot, each batch its own background command (no waiting wrapper). Queue (host/cl26_probe/regressions.py):
CL25's interrupted row (trade-embassy-duplicate), then the 67 rows not run since CL21 or earlier (earlier-stage PASS
first), then the PASS rows of CL22, CL23, CL24, CL25 (oldest first); cl2 is not queued (missing baseline input). Batch 1
ran on the cl25 binaries (`E:\civ5-bundles\cl25` copied by hash to `host-out\cl25-base`, civ5core64 `ed4fb2a2…`),
batch 2 on the final cl26 bundle; each has its own ledger (`--manifest`), the evidence combines them (a completed result
replaces an earlier NOT RUN). Batch 1 (13:59–15:45): trade-embassy-duplicate PASS (57 min; CL25's interrupted row), trade-gift PASS (39 min), trade-gold cut at the admission deadline (NOT RUN, `Admission budget expired before this row completed`). Batch 2 (17:16–18:25, after state26-01): trade-gold, trade-gpt, trade-malformed, trade-t139-accept and seven unit-build rows (fort, lumbermill, mine, pasture, plantation, quarry, railroad) PASS — 11 PASS, 0 FAIL; the admission deadline (18:25) left the rest NOT RUN. **Combined: PASS 13 / FAIL 0 / NOT RUN 147** (160 rows); ledgers `E:\civ5-cl26-20261020\work\ledger-batch1-cl25base.json`, `ledger-batch2-cl26.json` (receipts host/work/cl8/cl26-batch-1, -2). The queue for the next stage continues at unit-build_remove.

### 2. `UI.SelectCity` in the returned production choice (row 60, C5u Q3)

EUI CityView's list click in a CHOOSEPRODUCTION popup (CityView.lua:1178–1190) runs `handleBuildOrder` (the staged
`production_push`) and then, for the next own city with an empty queue, `UI.SelectCity(city)` and
`UI.LookAtSelectionPlot()`. The client's entry had no provider (C4-NATIVEUI-10), so the original handler failed at T138.
The core now installs `UI.SelectCity` with the CL9 choice surface (`cl26SelectCity`): an own, non-puppet native City.
Inside a returned-choice response it is staged once and applied only after the staged answer returns ok, as the shared
`city_select` (the `DoSelectCityAtPlot` command: head-selected city, city screen, the native production prompt for an
empty queue) — the same pattern as CL18's staged `UI.SelectUnit`; its reply is appended to `choice_commands`, and the
response's one-answer rule (`exact`) is unchanged. A second call, a foreign city or no argument invalidates the response
(nothing submitted). Outside a response it is that `city_select` at once. `UI.LookAtSelectionPlot` is admitted in the
choice window (camera; the client records it). Both are declared in `civ5core_choice_lua_operations` `ui`.

**Measurement: NOT RUN.** The probe step (host/cl26_probe/m4.py `select_city`, from T138: refused forms, then
CityPushOrder + SelectCity + LookAtSelectionPlot through `civ5core_lua_pending_response`) found no other own city with an
empty queue at the probe's T138 production choice (the probe's earlier answers differ from the client's), so it did not
run. It needs the client's T138 path (C5u m4b) or a probe city with an empty queue.

### 3. TechPanel's tooltip (row 59)

The four reads CL25 left are admitted with argument checks: `Player.GetBuildingProductionNeeded` and
`City.GetBuildingProductionNeeded` (InfoTooltipInclude.lua:1890/1889; `GC.getBuildingInfo(building)` dereferenced
unchecked → Buildings IDs), `Player.GetBuildingClassCount` and `Player.GetBuildingClassMaking` (1944/1945;
`m_paiBuildingClass*[class]` behind PRECONDITIONs only → BuildingClasses IDs). The probe-harness `Locale.Lookup` "text
arguments must be numbers or strings" was not a harness check: `AddTooltip` received the refused calls' nil results; it
is gone with the admissions. state26-01 (cl26), T130 census **56/56**, state dump equal; refused forms
`GetBuildingProductionNeeded(-1 / 100000)`, `GetBuildingClassCount(-1)`, `GetBuildingClassMaking(0.5)`.
**Not yet 0 refusals:** the tooltip now reaches `Game.GetBuildingYieldChange` (12 calls), `Game.GetBuildingYieldModifier`
(12) and `Player.GetScalingNationalPopulationRequired` (1). M4 is not blocked.

### 4. M4 on cl26 (state26-01)

T130 → T140 through the same decisions as CL25 (T134 TechTree click `TECH_CONSTRUCTION`, PASS); T140 state
`a9ef66f3…` (= CL24, CL25), private save `T140.c5rt` `4c996303…`. The fresh-process reload is NOT RUN: the run waited
~40 min for memory at start (C5u's client) and my 90-minute background limit stopped it after the save.

### 5. Bundle `E:\civ5-cl26-20261020\host-out\cl26`

civ5core64.dll `ec212765ab7823f03e438461849cb0b1b5c0552ad0c9402681b25ef5e4d3139d` (build-02, the only rebuilt binary;
pdb and build.json differ), everything else = cl25 by hash (host/cl26_probe/reuse_cl25.py from `E:\civ5-bundles\cl25`):
civ5host64 `f32a7043…`, CvGameCore_Expansion2 `5acc5e02…`, r1_lua `6811db72…`, r1_sqlite, zlib1, libs, manifest.
SHA256SUMS with bare names. build-01 (TechPanel reads only, `ebc76167…`) kept as `host-out\cl26-build01`.

## CL25

CL25 answers decision 156: C5t's engine requests (Q4 move offers for a fortified/sleeping head, Q1 Map reads inside a
returned decision), CL24's two remaining TechPanel refusals, M4 to T140 on the final bundle with a repeat pair, and the
regressions CL24 left. Rows 57 (now in force), 58 and 59 of the single table in [CONTRACT](../CONTRACT.md); the bounded
[evidence](../../stand/evidence/cl25-moves-snapshot.json) indexes the runs.

### 0. Watching the client's questions

C5t's `client/spec/c5t-open-questions.md` (C5t worktree, read only; main has no copy yet) was read at 09:32 and watched by
SHA-256 every 60 s (log `E:\civ5-cl25-20261020\work\watch\c5t-watch.log`, every version copied beside it). Changes: 10:54
(Q5: on cl24 the client's TechTree shows no clickable button at T134 — client side, "not yet an engine request"), 11:26
(Q4 restated: no original UnitPanel Wake button exists for such a head, so "CL-запрос: implement and measure row 57" —
done here). 11:34 the same file appeared in main (C5t merged), 11:38 the C5t worktree was removed; main's copy watched to 13:35 and later, no further change.

### 1. Move offers for a sleeping, fortified or alert head (row 57, C5t Q4)

VP's selection-list move (`CvGame::selectionListMove` → `selectionListGameNetMessage`) needs only an own, not busy head;
`CvUnitMission::PushMission(MISSION_MOVE_TO)` clears the mission queue, so the unit's sleep/fortify (`ACTIVITY_SLEEP`) or
alert (`ACTIVITY_SENTRY`) ends with the move. `moveHeadReady` (host/player_move.h) is now the readiness of the path
commands (`move_to`, `move`, `embark`, `disembark`) in `civ5core_legal_commands` and in the shared submit check:
`ReadyToSelect`, or the same conditions with the activity relaxed to sleep/sentry (moves left, empty queue, not
automated, not delayed death, not a linked follower). `skip`, `found`, `build`, the attacks and `group_move_to` keep
`ReadyToSelect`; heal stays excluded; `needs_order` is unchanged, so M4's order loop is unchanged.

Measured at the idle T140 after the save (state25-03 on the final bundle, same in state25-02): fortified 1002/1003/1758 and
sleeping 1628/3531 offer `move_to` (14–83) and `move` (4–6) and nothing ready-only; the legal query leaves the state dump
equal; `move_to 66 31` for fortified warrior 1002 and `move 67 35` for sleeping worker 1628 are accepted, the units move and
are awake with fortify turns 0. No alert unit existed (NOT RUN). civ5host64 (the standalone host process) is CL24's by hash
and does not carry the rule.

### 2. The client's snapshot inside a returned decision (row 58, C5t Q1)

The calls of C5t's `sv_snapshot.lua` are admitted as decision reads (`cl25SnapshotRead`): const getters by name, and the
per-team reads (`Plot.IsRevealed/IsVisible/GetRevealed*/GetResourceType`, `Unit.IsInvisible`) only for a team slot
`0..MAX_TEAMS-1` without the debug form. In the returned mandatory choice outside an answer (`cl15ChoiceIdle`) and in the
leader/reply window outside a response; `UI.GetHeadSelectedUnit` also in the leader/reply window. The core declares them
(`decision_snapshot_reads`, `window_reads`); the CL8 census of unlisted natives at T128 admits only declared names and still
requires every other native to be refused (state25-01 stopped on it before the declaration — build-02).

Measured (state25-03): the snapshot as delivered inside the T130 mandatory choice and the T131 leader message (player 16,
state 28): ok, 19,588 plots, **0 refusals, state equal** in both. So the client can draw a fresh snapshot in a decision
instead of `stale_in_decision`.

### 3. TechPanel's building tooltip (row 59) — not yet 0 refusals

Admitted: `Player.GetTradeBuildingModifier`, `Game.IsWorldWonderClass` (BuildingClasses IDs), and the next two the
census found (state25-02): `Game.GetStartEra`, `Player.GetNumTimesAccomplishmentCompleted` (Accomplishments IDs). T130
census 48/48, state equal. On the final bundle the tooltip goes on to its production lines and meets
`Player.GetBuildingClassMaking`, `Player.GetBuildingClassCount`, `Player/City.GetBuildingProductionNeeded` (not admitted)
and a probe-harness `Locale.Lookup` argument check. M4 is not blocked.

### 4. M4 to T140 on the final bundle and the repeat pair

state25-03 (final bundle, 10:46–11:30): T130 → T140 PASS through the client's path (TechTree at T134), T140 state
`a9ef66f3…` (= CL24's state24-02), private save and fresh-process reload equal by the row-47 rule (reload `4f048e3b…` =
the continuing game after the load path's post-load step; observation equal). Repeat: state25-04 (final bundle, 12:46–13:47) equals state25-03 in every compared field (repeat.py: commands, delivered events, flushes, states, refusals, raw pair deltas, M4 decisions/commands, save and reload hashes; final `state_step_37` `2a92ecb8…`) — **EQUAL**. state25-02 (build-02) vs
state25-03: equal in every field except the delivered frames' TechPanel refusal names (the admission change).

### 5. Regressions

**PASS 2 / FAIL 1 / NOT RUN 157** of 160 (CL24's 151 NOT RUN rows: 2 / 1 / 148; CL24's 9 PASS rows not queued; cl2 outside the batch). One native slot, cl25-batch-1 started 11:30:44 local, 3 h 01 min before the 14:32 deadline (rule ≥ 2.5 h kept), cap 13:20. Rows ran long (trade-edit-full 24 min, trade-embassy 38 min, both PASS). At 12:46:40 the session's 2-hour background limit stopped the bash wrapper that had queued the batch at 10:47 (it waited for state25-03), and the batch process ended with it: **trade-embassy-duplicate was cut after 836 s** (its disk-gate PowerShell failed to start, 0xC0000142) and is recorded FAIL — an interruption of the run, not a measured product failure; the rest NOT RUN. The one slot then went to the repeat run state25-04; the batch was not restarted. Ledger `E:\civ5-cl25-20261020\workinal-ledger.json` (receipt host/work/cl8/cl25-batch-1/summary.json).

### 6. Bundle

`E:\civ5-cl25-20261020\host-out\cl25`: civ5core64 `ed4fb2a2…` (build-05, the only rebuilt binary; its pdb, lib and
build.json differ); civ5host64 `f32a7043…`, CvGameCore_Expansion2 `5acc5e02…`, r1_lua `6811db72…`, r1_sqlite `2e6fcab7…`,
zlib1 `cb7ab378…` and the other pdbs/libs equal cl24's by hash (`reuse_cl24.py` from `E:\civ5-bundles\cl24`). SHA256SUMS
with bare names. Earlier packages kept: `cl25-build01` (`9c9d1bad…`), `cl25-build02` (`8e4360d3…`).

### Reproduction

`cl25_probe`: `prepare.py`, `reuse_cl24.py`, `prepare_regressions.py` (host/work/historical → `E:\civ5-cl10-20261016\historical`,
read only); build `build.py --name build-05 --jobs 2 db_x64 civ5core64 civ5core64-link-final`, package `finish.py build-05`.
Probe: `state20.py --name N --chains --m4 10` with `CIV5_CL25_BUNDLE` absolute (reads C5t's `sv_snapshot.lua` from the C5t
worktree, else main). Repeat: `repeat.py A B`. Evidence: `evidence25.py --status S --run N… --repeat R --ledger L`.
Regressions: `regressions.py --workers 1 --bundle … --out … --deadline-utc …`, then `ledger.py --batch …/summary.json`.
