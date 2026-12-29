# Civilization V and Vox Populi on x64

This project runs Civilization V's Vox Populi game core in a 64-bit Windows process. A headless host runs repeatable AI and save tests. An independent C++ client loads the game's Lua scripts and XML layouts and draws the map with Direct3D 11.

**Development is paused.** This repository contains source code, test cases and research notes. No installer is available. The [standalone preview](#try-the-map-renderer) can display synthetic scenes without a game installation.

## Where to start

| Area | Start here |
| --- | --- |
| Save research for Vox Populi and VP64 | [State that affects the next turn](host/save_format.md) and [how reading a 32-bit hash as 64 bits shifted the save stream](mods/upstream/r10-x64-game-name-hashes.md) |
| AI experiments for Vox Deorum and other clients | [Episode runner](stand/bench/run_episode.py), [decision logs and fog checks](stand/bench/README.md), [test positions](stand/bench/states/README.md) |
| Embedding the game core | [C API](host/core/civ5core64.h) and [lifetime, threading and Lua binding rules](host/core/README.md) |
| Lua and XML compatibility | [UI API usage catalog](client/spec/ui-api-catalog.md), [control behavior](client/spec/contracts/README.md) and [tooltip test cases](client/spec/contract-vectors/C2-TOOLTIP.json) |
| Rendering and map inspection | [Standalone preview](client/preview/README.md) and [exporting a scene from a player's observation](client/preview/from_observation.py) |

## Why a reload changed the next turn

In a 43-civilization test, the host saved the game on turn 100 and kept playing through turn 105. Two fresh processes loaded the same save and played those five turns again. On turn 101, two route scores fell from 2,171 to 2,161 and from 1,535 to 1,525 in both reloads.

In the uninterrupted run, two workers finished improvements before the AI planned routes. In a [controlled replay](host/r8/README.md), dropping only the worker assignment table (`m_assignedDirectives`) from the restored state reproduced the discrepancy. The official Vox Populi 5.4.6 x86 DLL showed the same score changes in the test host.

Our [extended x64 checkpoint format](host/vp_runtime_save_v2.patch) preserved the assignments and other state the AI used. The serialized game state then matched the uninterrupted run byte for byte at each of six checkpoints in both reloads. The format requires matching binaries. This test covers one scenario and leaves multiplayer synchronization unverified.

The [measurement notes](host/save_format.md#r10-supported-layout-v2) list the state each subsystem needed. The comparison tools [locate the first differing byte](host/r8/compare_raw.py) and [compare individual fields](host/r8/compare_fields.py) using traces from the instrumented build.

## What an AI player can see

The [Rust runtime](runtime/README.md) checks commands and observations. The benchmark gives the agent a player's view and keeps full-state diagnostics separate. Each `steps.jsonl` entry links an observation to the agent's decision, the submitted command and the engine's response. Keeping timings in `latency.jsonl` lets you compare decision logs byte for byte.

Even a path preview can leak information. In a [controlled test](mods/upstream/r12-player-path-zoc.md), an unseen enemy city changed the movement remaining on a visible path from 60 to 0 in the engine's movement units. The [path preview design](mods/upstream/r12-player-path-preview.md) separates the player's route query from the rules the engine uses to execute a move.

## Two notification bugs to check in a Vox Populi fork

The headless host caught these missing localization arguments while replaying a campaign. Compare the calls and text templates in your target version before applying either patch.

| Notification | Diagnosis | Patch |
| --- | --- | --- |
| Great Diplomat mission | [The fourth argument, the change in minimum influence, is missing](mods/upstream/r11-great-diplomat-notification.md) | [CvUnit.cpp](host/vp_great_diplomat_notification.patch) |
| Allies listed in a peace notification to a third party | [The template expects a team name before the list](mods/upstream/r12-peace-notification.md) | [CvTeam.cpp](host/vp_peace_notification.patch) |

## Try the map renderer

The [3D client test](docs/plans/2026-11-23-playable-unit-figures.md) covered moving a Warrior, advancing to turn 130, saving, exiting and reloading in a fresh process. The player observations matched. Several unit types still use placeholder art.

The preview shares the client's terrain renderer and camera. It opens synthetic scenes with [units](client/preview/scenarios/units.json) or [settlements](client/preview/scenarios/settlements.json) without the game core, saves or Lua interface. Follow the [preview build instructions](client/preview/README.md#build), then run these commands from the repository root in PowerShell.

```powershell
.\client\out\preview\civ5-preview.exe --self-test
.\client\out\preview\civ5-preview.exe --scene units
```

The first command checks geometry and camera framing on the CPU. The second opens the scene. Press **1**, **2** or **3** to switch views.

## Running experiments and using patches

- **Game inputs.** Native gameplay tests require your own Civilization V installation, matching Vox Populi sources and data, and local copies of the game databases. See [test setup](stand/README.md#local-inputs-not-in-git). Some reports refer to private saves, build directories and captures that are unavailable in this checkout.
- **Toolchain.** The [client build script](client/build.py) expects LLVM 19, Windows SDK 7.0, Visual C++ 9 libraries and Lua 5.1 headers in specific locations. Check those paths before building.
- **Patch scope.** The [patch notes](mods/upstream/) include historical findings. Upstream has already addressed [espionage counter loading](https://github.com/VoxPopuliTeam/Vox-Populi/pull/13527) and [unit name handling](https://github.com/VoxPopuliTeam/Vox-Populi/pull/13530).
