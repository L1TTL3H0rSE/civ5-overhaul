# Vox Deorum boundary — read-only P1.5 inspection

For continuing this work on another PC, read the [VD fork handoff](https://github.com/L1TTL3H0rSE/vox-deorum/blob/codex/strategic-routing/docs/developers/handoff.md). This preflight branch starts at `0ea0b35`; engine `main` has advanced to x64 and interactive work. Start new integration from its latest handoff in an isolated checkout and bring across the preflight change as needed. The contract below records the older pinned inspection and still requires validation against the chosen VD/host profile. Its Win32 prerequisite checker does not qualify the newer x64 runtime.

Inspected 2026-10-07. No services, game, provider, installer, or dependency setup was run. No adapter was built.
The adjacent source-only clone is `C:/Dev/_Personal/_Mods/vox-deorum-p15-reference`.

| Source | Pinned revision / evidence |
|---|---|
| Vox Deorum | `8ddbbe2e5a672fee59f1e71db29ec5870ab35732`; [architecture](https://github.com/vox-deorum/vox-deorum/blob/8ddbbe2e5a672fee59f1e71db29ec5870ab35732/docs/developers/architecture.md), [testing](https://github.com/vox-deorum/vox-deorum/blob/8ddbbe2e5a672fee59f1e71db29ec5870ab35732/docs/developers/testing.md), [protocol](https://github.com/vox-deorum/vox-deorum/blob/8ddbbe2e5a672fee59f1e71db29ec5870ab35732/docs/developers/protocol.md) |
| Its DLL submodule | `9174e802856c1d15a909ae73bc651df70d35e033`; [CvConnectionService.cpp](https://github.com/CIVITAS-John/vox-populi/blob/9174e802856c1d15a909ae73bc651df70d35e033/CvGameCoreDLL_Expansion2/CvConnectionService.cpp), [CvGame.cpp](https://github.com/CIVITAS-John/vox-populi/blob/9174e802856c1d15a909ae73bc651df70d35e033/CvGameCoreDLL_Expansion2/CvGame.cpp). Raw files inspected at the pin; submodule not installed/built. |
| Current host's VP source | `dcb33a654cd9e8efb038a0733b4025e19cbcd8ba`; local `vp-src` has no `CvConnectionService.cpp`. The working DLL remains the scenario's separately pinned SHA256. |
| civ-bench | HEAD `482aedc487e3d17a683164a5c5d02b90a6f2c35e`; [README](https://github.com/vox-deorum/civ-bench/blob/482aedc487e3d17a683164a5c5d02b90a6f2c35e/README.md). Input is game SQLite data + JSON run-spec, producing canonical CSVs, estimators, analyses and reports. It is downstream analysis, not a host, turn driver, or IPC replacement. |

## Existing chain and five gaps

`DLL CvConnectionService -> named pipe -> official bridge-service -> REST/SSE -> official mcp-server -> MCP client/vox-agents`.
Only vox-agents needs a model. A fixed MCP client can exercise the lower layers without running it.

| Boundary | Observed upstream contract | Remaining host gap / acceptance evidence |
|---|---|---|
| DLL / pipe | DLL owns the server `\\.\pipe\tmp-app.vox-deorum-bridge` (override `VOX_DEORUM_PIPE_NAME`); bridge is its sole client. JSON frames end in `!@#$%^!`; `lua_execute`, `lua_call`, replies and `game_event` travel on the same channel. | The host's VP source is a different fork without the connection service. Loading and ABI compatibility of the official fork, its getters and its save schema are untested; do not infer compatibility from ordinary VP host PASS. |
| Pause / safe state access | Pipe thread only queues bytes; `ProcessMessages` drains on the game thread. `CvGame::update()` drains before pause gates, rechecks `ShouldPauseGameCore()` after player changes, and can keep serving Lua while turn progression is paused. Disconnect clears the DLL's paused-player set. | Host needs bounded update pumping while paused and observable player/turn checkpoints. A successful HTTP pause response is only enqueuing (`sendNoWait`), not proof the requested phase was reached. UI drain's `IsGameCoreOnlyMessageType` currently returns false; it does not enforce safe mutation. Verify on a game-core pump. |
| Activation / callbacks | [Options SQL](https://github.com/vox-deorum/vox-deorum/blob/8ddbbe2e5a672fee59f1e71db29ec5870ab35732/civ5-mod/SQL/VoxDeorum_Options.sql) enables `IPC_CHANNEL` and `EVENTS_*`. `VoxDeorumTest.lua` listens to `LuaEvents.VoxDeorumAction`/`VoxDeorumPlayerInfo`; `Game.BroadcastEvent` relays render events. MCP preregisters `registerAction`/`setPlayerInfo`. | Current host loads no mod Lua; its GameEvents table has no listeners, and its modded DB is not proof of Vox activation. Verify SQL values, callback registration and one observed action/turn event; do not silently replace absent UI/Lua hooks with no-ops. UI render hooks remain outside headless coverage unless explicitly supported. |
| Bridge / MCP | Official services reconnect and use a knowledge store; `pause-game`/`resume-game` call per-player HTTP pause routes. Manual `/external/pause` is separately implemented with a Windows `TurnByTurn` mutex. | No real service-to-host connection has been exercised. `isGamePaused` reports the manual mutex, not proof of a per-player DLL pause. The MCP `test:real` setup starts a mock DLL bridge; vox-agents' real tier is an empty `--passWithNoTests` tier. Neither establishes headless live compatibility. |
| Results / evaluation | civ-bench consumes persisted game observations and metadata, then derives skill/progress reports. | Our version 2 snapshots/commands are a conformance projection, not the upstream per-game knowledge SQLite contract. Event visibility, game IDs, source turns and metadata need evidence before feeding runs into civ-bench. No export/conversion layer is justified yet. |

## One proposed smoke, no LLM — not executed

After the fork/SQL/Lua gaps above are handled, use one private fixture run and the **real official** bridge and
MCP processes. Start their already-built entry points separately (`npm run start:dist --workspace bridge-service`
and `npm run start:dist --workspace mcp-server`); do not use `start:mock`, test setup, vox-agents, or a provider.
Use one normal MCP SDK client, the same transport as an agent, with a 30-second bound per operation.

1. Subscribe to the official bridge event feed and MCP notifications; record DLL connection, game identity and
   turn. Call `pause-game` with `{"PlayerID":1}` before the fixed human commands release Austria's turn.
2. Advance only the fixture's declared human skips/End Turn. Require `PlayerDoTurn` for player 1 and confirm
   `Players[1]:IsTurnActive()` plus the expected turn through the official `lua-executor` read path. Re-read
   while paused to prove the game-core pump still answers and the phase stays fixed; pause registration alone
   is insufficient.
3. At that verified safe phase, issue one official `keep-status-quo` call with
   `{"PlayerID":1,"Turn":0,"Mode":"Strategy","Rationale":"P1.5 fixed smoke"}`. Require its successful result,
   the corresponding `registerAction`/`VoxDeorumAction` callback evidence, and a preserved request/result journal.
   This is a fixed service command, not an LLM turn or an engine-equivalence claim.
4. In `finally`, call `resume-game` with `{"PlayerID":1}` (and release only this smoke's manual pause if one was
   created). Require the subsequent turn-completion event and human turn 1 snapshot. On timeout, record the
   missing phase/event and fail, attempt bounded resume, then stop only the processes owned by this smoke.

Pass requires command + safe phase + event + resume through these real services. At this inspection the smoke
is **BLOCKED / NOT RUN** by the unqualified fork and callback runtime; a mock pass must not replace it.

Before arranging a run, inspect paths and Vox option rows with `python stand/vd_preflight.py --host-exe <host.exe> --vd-dll <CvGameCore_Expansion2.dll> --modded-db <private-modded.db> --localization-db <private-localization.db> --game-dir <Civ5-install> --vd-options-sql <VoxDeorum_Options.sql> [--fixture <save>]`. It opens the DB read-only and always reports `full_smoke_execution: NOT_RUN`; ABI compatibility, Lua callbacks, the safe game-core pump, and the bridge/MCP protocol remain unverified until the real smoke runs.

Future model replay must record responses together with requests, tool versions and the player's visible
context, and refuse to apply a response to a different state. A full-world debug snapshot must not replace
that player's observation or bypass fog of war. A fixed seed does not make live model responses deterministic.
These are next-stage requirements; this inspection does not build or authorize an LLM harness.
