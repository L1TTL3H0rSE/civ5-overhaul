# C2-ENV — context identity and Lua ownership

| Rule | Class | Evidence | Required observable behavior |
|---|---|---|---|
| C2-ENV-01 | BINARY | UI-ENV-CREATION | Each context uses a Lua thread with a fresh context environment, within the shared Lua runtime. Ordinary assignments in one context do not populate another context's environment. Paired Lua and its includes execute in the same context environment. This is not one independent Lua VM per include. |
| C2-ENV-02 | BINARY | UI-ENV-CONTROLS | Create a fresh Controls table for each context before its XML controls are registered and before paired Lua executes. ContextPtr denotes that context, and UIManager denotes the common manager. A child LuaContext's internal Controls are owned by the child; a parent binding for the child is a context handle, not a merged copy of its Controls table. |
| C2-ENV-03 | BINARY | UI-ENV-LIBRARIES | The UI environment receives selected base functions and read-only proxy tables for coroutine, string, table, math and os. Proxy metatables are hidden (`getmetatable` returns false); assigning a new library member goes through the native rejection path. Existing library functions are shared callable objects, not Lua source reimplementations. os exposes clock, date, difftime, time, tmpname; no os.execute/io export is supplied by this setup path. |
| C2-ENV-04 | CORPUS | `game-ui:FrontEnd/MainMenu.lua:5-16,19-41,121-124,228`; `game-dlc:UI_bc1/FrontEnd/FrontEnd.lua:6-26` | Menu closures retain their context's Controls and ContextPtr. os.date supplies the dated promotion branch; event and show/hide handlers are registered as functions and must retain their upvalues. Do not replace these Lua handlers with native menu logic. |
| C2-ENV-05 | BINARY | UI-ENV-LIFETIME | Handler registrations retain Lua references until replaced/cleared or the context is cleaned up. Cleanup releases the context's Lua thread and control ownership. A destroyed native control is not made live again merely because a Lua variable still refers to it. Exact stale-handle errors are not established. |
| C2-ENV-06 | UNKNOWN | MEASURE-ENV | `_G` identity/exposure, MapModData/LuaTypes cross-context identity, VP's added bridge, userdata equality/metatable contracts, shared cache mutation and garbage-collection timing remain unresolved for M1 startup. Later log type/rawequal and isolated sentinel writes in two authorized probe contexts, before/after include, hide and destruction; collect twice and log weak references. Probe the VP bridge separately without replacing its Lua helpers. |

The selected base exports observed in UI setup are assert, collectgarbage,
error, getmetatable, ipairs, loadstring, next, pairs, pcall, print, select,
setmetatable, tonumber, tostring, type, unpack, `_VERSION`, where and xpcall.
The debug library depends on EnableLuaDebugLibrary. **BINARY
UI-ENV-LIBRARIES**, part of rule 03. This list is not proof of the absence of
later gamecore additions, nor does it assert the exact `_VERSION` string.

## C2b addendum — MapModData and EUI initialization

Rules 01–06 remain unchanged. The table's creation and EUI's ownership can be
resolved without asserting its still-unmeasured cross-context identity.

| Rule | Class | Evidence | Required observable behavior |
|---|---|---|---|
| C2-ENV-07 | BINARY | UI-ENV-MAPMODDATA | UI setup creates a Lua table and exposes it as MapModData. It does not initialize a native UI_bc1 member in that setup. A missing table field is an ordinary nil read, not a call to a missing-provider exception. This establishes a mutable table interface, not a fabricated EUI object or proof of all cross-context identities. |
| C2-ENV-08 | CORPUS | `game-dlc:UI_bc1/Core/EUI_utilities.lua:7-15`; `game-dlc:UI_bc1/Core/EUI_core_library.lua:1`; `game-dlc:UI_bc1/Core/EUI_context.lua:20-24` | EUI_utilities reuses local EUI or MapModData.UI_bc1 when present. EUI_core_library creates EUI in its executing environment. EUI_context assigns that Lua-created EUI to MapModData.UI_bc1 and clears it on shutdown. UI_bc1 is EUI-owned Lua state; it is not a separately implemented exe provider API. |
| C2-ENV-09 | CORPUS | `game-dlc:UI_bc1/Core/EUI_utilities.lua:7-15`; `game-dlc:UI_bc1/Core/EUI_core_library.lua:23-39,519-572` | For declared FrontEnd parents, an absent EUI/UI_bc1 takes the core-library include branch, not LoadNewContext(EUI_context). The core library captures providers and runs ResetCache during include. Missing ContentManager/GameInfo/PreGame can then fail that include. Do not repair this cascade by prepopulating UI_bc1 or making the include an empty success. |
| C2-ENV-10 | UNKNOWN | MEASURE-C2B-ENV | MapModData table identity across actual FrontEnd/InGame contexts, later gamecore additions and Game/PreGame exposure at EUI include time remain rule 06's measurement boundary. Later record type/rawequal and a disposable sentinel before/after the real include and EUI-context shutdown. Keep native table creation, Lua field assignment and provider exceptions as separate trace events. |

The six C3 `Lua.callback` failures have distinct causes. This is diagnostic
classification, not six newly specified Lua callback semantics:

| Callback site | Root cause | Contract / remaining boundary |
|---|---|---|
| SinglePlayer.lua:94 | Missing Modding.GetInstalledFiraxisScenarios iterator | C2-MOD-menu-06/08 |
| MultiplayerSelect.lua:154 | Missing Network.IsConnectedToSteam | C2-NET-menu-01/07 |
| ModsMultiplayer.lua:87 | Missing Network.IsConnectedToSteam | C2-NET-menu-01/07 |
| DedicatedServer.lua:5 | Missing Matchmaking.IsLaunchingGame | C2-NET-menu-02/07 |
| FrontEnd/ContentSwitch | Label's inline font-color/icon text unsupported | C2-TEXT-09/16, UNKNOWN |
| EUI FrontEnd.lua:10 | Missing UI:CheckForCommandLineInvitation | C2-GAME-menu-04 |

The 20 `MapModData.UI_bc1` diagnostics are the stub's rejection of a field
read that should yield nil in the ordinary menu state. Later EUI include
failures may have other provider causes. Their count is not evidence that
EUI_context must have run first or that all 65 Lua.execute failures share one
root cause. Input hashes and the full 27-label accounting are in
[c2b-provenance.md](../c2b-provenance.md).


## C2d addendum — cold-menu native globals and Path

Rules 01–10 are preserved. These additions identify executable UI providers;
they do not expose Game/Map/Players/Teams in the cold menu or implement M3.

| Rule | Class | Evidence | Required observable behavior |
|---|---|---|---|
| C2-ENV-11 | BINARY | UI-C2D-ENV-NATIVE-GLOBALS | InStrategicView is registered as a callable global by native UI bootstrap before the gamecore-exposure gate. It is present in a cold menu context. InStrategicView() returns one boolean; with no game view it is false. A global value false or nil is not an equivalent substitute for the function, even though an ordinary call returns false in this profile. |
| C2-ENV-12 | CORPUS | `game-dlc:UI_bc1/Core/EUI_core_library.lua:2,333-345,540-556`; `game-dlc:UI_bc1/Core/EUI_tooltip_library.lua:9` | EUI tests InStrategicView ~= nil to select Civ5 behavior; it does not call it for that feature test. With the native global present, EUI's Color result is a table with x/y/z/w components, defaults 0/0/0/1. The alternative packed numeric representation belongs to its other branch. Missing the global explains the 28 C3c diagnostics and the three GAMECORE color-vector mismatches; changing color expectations would conceal the environment error. |
| C2-ENV-13 | BINARY | UI-C2D-ENV-PATH-REGISTRATION | Path is a native UI namespace installed during context environment setup, independently of loaded gamecore. It supplies GetDirectoryName, GetExtension, GetFileName, GetFileNameWithoutExtension, GetAltDirectorySeparatorChar, GetDirectorySeparatorChar, GetExtensionSeparatorChar, GetPathSeparatorChar, GetVolumeSeparatorChar, NormalizePath and UsesExtension. These are string helpers, not the UI VFS/include resolver and not filesystem existence checks. |
| C2-ENV-14 | BINARY | UI-C2D-ENV-PATH-NAME | For ordinary non-NUL strings, GetFileName(path) returns one string after the last slash or backslash; a trailing separator or empty input gives ''. Preserve case. GetFileNameWithoutExtension applies the extension removal to that filename. GetDirectoryName returns the prefix with the separating character removed when a basename exists, '' for a bare filename, and the original input when no basename exists (including a trailing separator). Do not replace these behaviors with platform Path.resolve or normalize drive/root semantics. |
| C2-ENV-15 | BINARY | UI-C2D-ENV-PATH-EXTENSION | GetExtension(path) returns one string from the last dot to the end of the supplied string, including the dot; with no dot it returns ''. This examined helper does not stop its dot search at a directory separator. A final dot returns '.', and a directory dot can therefore produce an extension containing a slash. UsesExtension(path,extension) returns one boolean from equal-length, case-insensitive comparison with that extension, including its leading dot. The established case behavior is bounded to ASCII. |
| C2-ENV-16 | BINARY | UI-C2D-ENV-PATH-NORMALIZE | NormalizePath(nonemptyPath) returns one string with both slash forms converted to the native backslash. It preserves letter case, repeated separators and dot segments; it does not canonicalize or choose a mounted file. Empty string takes the native zero-result path. GetFileNameWithoutExtension('folder/.hidden') returns '' under rule 14 rather than treating .hidden specially. |
| C2-ENV-17 | BINARY | UI-C2D-ENV-PATH-SEPARATORS | The five zero-argument separator getters each return one single-character string: alternative directory '/', directory backslash, extension '.', path-list ';', volume ':'. These are the examined Windows client's constants, not the host of an eventual implementation. |
| C2-ENV-18 | UNKNOWN | MEASURE-C2D-ENV | Non-ASCII case comparison in UsesExtension, embedded NUL/type errors, UNC/device/drive-relative edge cases and hot-loaded/active-game InStrategicView transitions remain outside the menu subset. Later Astra should record type(global), call arity/value at FrontEnd, then a non-mutating labelled path-string matrix. Active-game transitions require a separate M3/runtime scope. |

CORPUS consumer: `game-ui:FrontEnd/GameSetup/SelectMapType.lua:194,203,222`
uses the filename helpers during its eager map-list construction. Path must
be available before that Lua executes, including in all three setup routes.
