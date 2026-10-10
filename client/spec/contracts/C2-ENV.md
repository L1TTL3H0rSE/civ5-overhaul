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
