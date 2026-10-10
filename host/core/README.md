# CL2 in-process gamecore integration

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
copies, and saves must be copies under this worktree's ignored `host/work/cl2/`.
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

This is a binding and lifecycle integration, not acceptance of the unchanged
VP/EUI HUD. Engine callbacks/GameEvents still use the internal script state;
forwarding them into the client's Lua event/context system is not implemented.
The ABI does not supply the executable's UI framework or prove all HUD bindings
work. Final comparison, lifetime, timing and memory results belong in
`stand/evidence/cl2-core-in-process.json`; no preliminary timing is promised here.

M3 additionally needs the existing `player_v1` command validation and turn
lifecycle, native callbacks/events delivered to the client, and the observation
and rejected-command guards. This ABI does not expose commands, advance a turn,
or provide the runtime save-v2 write/reload integration.

Run from the CL2 worktree. The measured owner-save recipe requires all three
environment variables below. Before **each compiler/linker invocation and each
core load**, require at least **6144 MB free system commit** using the exact
PowerShell query. If lower, wait 60 seconds, record the wait, and recheck; never
kill another process. The build/probe memory gate logs its samples and waits.
The ABI also checks commit at open/load and refuses low commit; it does not wait.

```powershell
$env:CIV5_R1_JOURNAL_SUMMARY='2'
$env:CIV5_R1_JOURNAL_PERSISTENT='1'
$env:CIV5_R7_PERF='0'
(Get-CimInstance Win32_PerfFormattedData_PerfOS_Memory | % { ($_.CommitLimit - $_.CommittedBytes)/1MB })
```

The core uses the same **17 unchanged x64 VP patches, in order** as the
executable. The checker applies patches only to fresh private source copies; its
x86 branch is a source-only check, not an engine run. The build expects a full
private source tree with that x64 sequence already applied. Use two build jobs;
the existing `civ5host64.exe` is built alongside the added DLL.

```powershell
python host/check_v3_patches.py --out host/work/cl2/patch-check-new
python host/build_x64.py --vp "<private applied full VP tree>" --major-civs 43 --jobs 2 --core
python host/cl2_probe/build.py --bundle host/out/x64-43
python host/cl2_probe/run.py --out host/work/cl2/probe-new
python -m unittest stand.test_cl2_compare
```
