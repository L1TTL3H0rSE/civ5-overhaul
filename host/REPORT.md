# P0 / P1 report, 2026-10-07

Branch `work/p0p1` (from `main` 4c3957e). Nothing pushed. Statuses below are from runs on this machine; every run
directory named here is under `stand/runs/` (git-ignored) and holds `manifest.json`, `host.log`, `result.json`,
`verdict.json`, `snap_*.json`, the database copies and the DLL's logs.

## Inputs (sha256)

| input | value |
|---|---|
| DLL `MODS\(1) Community Patch\CvGameCore_Expansion2.dll` (our 5.4.6 build, 43 civs, 2026-10-07 13:24) | `23fb48dd8054bfb7107fa3163c86124f9a315f907f6b56c3e25c63cea791b4c7`, 16,982,016 bytes |
| gameplay DB `host/work/modded.db` (= game `cache\Civ5DebugDatabase.db` after Mods -> Next) | `91a0816138851fac5c5cb0f08ab5ceb3d8e52087e0fde918a62ea17c08cc29e4` |
| localization `host/work/localization.db` (= `cache\Localization-Merged.db`) | `38fcd7bbb2d78e9e031ef3e1458a283eca5a6d116c01ebe4b4b6ab3a0d0e466b` |
| map script `host/fixtures/tiny_map.lua` | in git |
| turn-0 autosave `ModdedSaves\single\auto\AutoSave_Initial_0000 BC-4000.Civ5Save` (written by the game, 2026-10-07 15:23) | `664f4120…67020d`, 214,960 bytes (personal save, not in git) |
| QuickSave (turn 135, 2026-10-06) | `cc75a803…f937c`, 1,813,118 bytes |
| build | clang-cl LLVM 19 + Windows SDK 7.0 / VC9 headers, defines in `host/build.py` (`MOD_GLOBAL_MAX_MAJOR_CIVS=43`) |

Mods in the saves' headers: (1) Community Patch, (2) Vox Populi, InfoAddict (read by `host/save.cpp`).

## Commands and statuses

| what | command | status |
|---|---|---|
| build | `python host/build.py` | ok, ~20 s |
| init only | `python stand/run.py --scenario init` | PASS |
| P1 scenario | `python stand/run.py --scenario new --map host/fixtures/tiny_map.lua --turns 1 --repeat 3` | 3/3 PASS, snapshots agree (`20261007-161411-new-1..3`) |
| load turn-0 autosave + 1 turn | `python stand/run.py --scenario load --save <autosave> --turns 1 --command none --repeat 3` | 3/3 PASS, snapshots agree |
| load QuickSave (turn 135) | `python stand/run.py --scenario load --save <QuickSave>` | PASS (`20261007-162155-load-1`) |
| negative + self-tests | `python -m unittest stand.test_stand` (with `CIV5_FIXTURE_SAVE` = the autosave) | 21/21 OK |

P1 stages verified in the `new` run: init -> create (ICvPreGame1 + Init/Init2/DoGameStarted, map script) ->
validate -> command (warrior 1002 (3,4)->(4,4) via `ResponsePushMission`, moves 120 -> 60) -> turn (3 units
skipped, End Turn via `Game.DoControl(CONTROL_ENDTURN)`, 7 frames, turn 0 -> 1, human active again, warrior moves
120; the AI founded Athens at (12,6), 7 plots owned) -> snapshot -> teardown, exit 0.

| status | result |
|---|---|
| P1 execution | PASS (new game); PASS also for the game-written turn-0 autosave loaded and played one turn |
| repeatability | PASS: 3 fresh processes, fresh input copies, identical `snap_initial/after_command/final.json` |
| conformance with the original client | see the bottom of this file |

## Negative cases (all FAIL/USAGE/CRASH/TIMEOUT as required, never PASS)

missing save -> USAGE (exit 3, no stage); empty save, 1 KB random, autosave cut to 50 % / minus 1000 bytes / 20
bytes -> stage load `fail`, exit 2, no assert; `--inject assert|unsupported` -> stage init `fail`, exit 2;
`--inject crash` -> CRASH; `--inject hang` -> TIMEOUT, process tree killed; `--inject stuckturn` -> stage turn
`fail` ("turn did not complete") at the frame bound, exit 2. The injections test the runner and the host's
stage logic, not the engine.

## Engine coverage (`python host/gen_stubs.py --report`)

engine 255 methods: 33 implemented, 25 noop, 197 unsupported; ui 148: 28 implemented, 13 noop, 107 unsupported;
script 11: 11 implemented. Reaching an unsupported method fails the run. No-ops and their reasons:
`host/engine_policy.txt`. Not driven at all: diplomacy screens, popups and notifications (recorded, never
answered), autosave, mod Lua (GameEvents without listeners), trade/visual layers.

## Save loading (Agent A)

Root cause of the earlier "bitfield size mismatch": the game data is a zlib stream cut into `[u32 len][<=65536
bytes]` chunks after a `u32 2`; the old probe inflated the chunk lengths as data. Layout and checks:
`host/save_format.md`. All four saves load with every block ending exactly where the next begins.
