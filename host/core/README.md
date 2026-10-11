# CL3 in-process gamecore integration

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
19 x64 patches. The path-preview patch is x64-only. The checker applies patches only to fresh private source copies; its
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


R12 relaunch admission additionally requires C: free space >=10 GB before builds,
large runs and large evidence writes. Use
`[math]::Round((Get-PSDrive C).Free/1GB,1)`; wait/recheck every 60 seconds if low,
record the waits, and delete nothing. Private run/build folders use D: junctions.
Build with `--jobs 2`. Closing a core discards queued notifications before game
teardown and releases free CRT heap blocks after unloading VP. The CL2 caller and
its retained-memory bound stay unchanged. Run identities and measured limits are
in [R12 evidence](../../stand/evidence/r12-owner-game.json).
