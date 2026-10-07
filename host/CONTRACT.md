# Headless host: run contract

One run = one process of `civ5host.exe` on private copies of its inputs, writing everything into `--out`.

## Command line

    civ5host.exe --mode init|new|load --out <dir> [--game <dir>] [--dll <file>] [--db <file>] [--text <file>]
                 [--save <file>] [--map <lua>] [--turns N] [--command move|none] [--inject <fault>]

- `--db`, `--text`: SQLite copies the run may write to (the DLL writes computed defines). Never the game's live files.
- `--mode init`: stops after the database is cached. `load`: `--save` is read through the DLL's own Read
  interfaces. `new`: a game is created through `ICvPreGame1` + `ICvGame1::Init/Init2` with `--map` as the map script.
- `--turns N` (default 0): after the state is valid, play N full turns; `--command move` (default with turns > 0)
  first moves one unit of the human player through the DLL's net message handler.
- `--inject <fault>`: test injection for the runner (`assert`, `unsupported`, `hang`, `crash`); the result says
  `"injected"` so a fault test is never mistaken for an engine check.

## Stages, in order

`init` -> `create` | `load` -> `validate` -> `command` -> `turn` -> `snapshot` -> `teardown`

Each stage is `pass`, `fail`, `skipped` (not part of the requested mode) or `running` (process died in it).
A stage fails on: its own error, any DLL assert not allow-listed, any unsupported engine stub reached.
`init` mode legitimately skips everything after `init`.

## Exit code and result.json

`<out>/result.json` is rewritten at every stage change (so a crash leaves the last stage `running`):

    {"mode": "new", "status": "running|pass|fail", "stages": {"init": "pass", ...},
     "error": {"stage": "turn", "message": "..."} | null,
     "asserts": ["Message: ...", ...], "unsupported_calls": {"ui.AddPopup": 3}, "engine_calls": {"engine.GetAudioTagIndex": 13},
     "injected": "assert" | null, "game": {"turn": 1, "players_alive": 2}, "snapshots": ["snap_before.json", ...],
     "inputs": {"dll": "...", "db": "...", "text": "...", "save": "...", "map": "..."}, "elapsed_ms": 1234}

Exit code: `0` only with `"status": "pass"` after `teardown`; `2` scenario failed; `3` usage / missing input;
`4` the DLL could not be loaded. Anything else = crash or trap (the DLL's assert handler traps with 0xC000001D).
A runner must read `result.json`, never grep stdout.

## Asserts and stubs

- The DLL's assert dialog is redirected (import table) to the host. Default: record, mark the stage failed,
  write `result.json`, answer "Cancel" so the DLL traps itself (minidump in `crashlogs/` of the CWD).
  `assert-allow` lines in `engine_policy.txt` continue instead (answer "OK"); each needs a reason.
- Engine methods: overridden in host.cpp = implemented; `noop` in `engine_policy.txt` = counted, justified;
  anything else reached = unsupported -> recorded in `unsupported_calls`, stage fails, run stops at the stage end.

## Snapshot (`snap_<name>.json`)

Diagnostic projection, not a save state. Stable key order, entities sorted by id, no pointers, no wall clock:

    {"turn": 1, "game_state": 0, "rng": {"jon": <seed>, "map": <seed>},
     "players": [{"id": 0, "civ": "CIVILIZATION_ROME", "human": true, "alive": true, "turn_active": true,
                  "gold": 0, "culture": 0, "faith": 0, "num_cities": 0,
                  "cities": [{"id": 8192, "name": "...", "x": 3, "y": 4, "pop": 1}],
                  "units": [{"id": 8192, "type": "UNIT_SETTLER", "x": 3, "y": 4, "moves": 2, "hp": 100}]}],
     "map": {"w": 16, "h": 10, "plots_hash": "<fnv64 of plot type, terrain, feature, owner, improvement, route per plot>"},
     "excluded": ["diplomacy", "religion", "policies", "deals", "notifications", "espionage", "replay", "tactical AI state"]}

Taking a snapshot reads through `ICv*` getters only and must not consume RNG.

## Artifacts in `--out`

`result.json`, `snap_*.json`, `host.log` (stdout, written by the runner), `asserts.log`, the DLL's logs
(`Lua.log`, ...), the run's database copies. The runner adds `manifest.json`: git HEAD, host build flags,
hashes of DLL / databases / fixture, mods list, command line, timeout.
