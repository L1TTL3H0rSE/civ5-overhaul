# C4-ENV — C4c shared in-game guard table

Provider/identity family. This narrows C2-ENV-06/10 for in-game contexts
exposed to one cached GameCore environment. It does not change M1's profile.

| Rule | Class | Evidence | Required observable behavior |
|---|---|---|---|
| C4-ENV-01 | BINARY | UI-C4C-GAMECORE-ENV | The EXE lazily creates and caches one GameCore environment in the shared UI runtime. Its setup creates a MapModData table before invoking the core's script-data registration. Exposing this cached environment to a context shallow-copies its entries into that context environment; values are retained Lua references, not deep copies. |
| C4-ENV-02 | BINARY | UI-C4C-GAMECORE-ENV | Two in-game contexts exposed to the same cached GameCore generation, with no intervening replacement of MapModData, receive the same table identity. A field mutation through either is visible through the other. A nested guard table remains the same nested table. Rebinding the global MapModData name in one context does not rebind that name in the other context or replace the cached table. |
| C4-ENV-03 | CORPUS | EUI_core_library.lua:1; game/Assets/DLC/UI_bc1/Core/EUI_utilities.lua:7-15; C2-ENV-08 | EUI/VPUI existing-value guards must operate on their Lua-created values. Shared table identity permits reuse; it is not permission to prepopulate UI_bc1, fake a VPUI object, skip the original includes or suppress a missing provider exception. |
| C4-ENV-04 | UNKNOWN | MEASURE-C4C-ENV; C2-ENV-06 | Exact replacement/reset points across game unload/reload, contexts with no GameCore exposure, explicit core/mod rebinding and shutdown are not covered. Neither _G/LuaTypes identity nor userdata equality, metatables, weak-reference/GC timing or all M1 contexts are resolved. Observe a disposable sentinel and rawequal before/after the real attach/include/shutdown lifecycle as specified in c4c-unresolved.md. |

Vectors name symbolic table identities only. C4d must use the attached Lua
runtime and retained references, not serialize/reconstruct this table for
each context. CL4's InitLuaFramework/root attachment remains a dependency;
the EXE identity rule does not prove that the current candidate attachment
already follows it.
