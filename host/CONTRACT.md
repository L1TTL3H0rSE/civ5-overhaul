# Headless host: run contract

One run = one process of `civ5host.exe` on private copies of its inputs, writing everything into `--out`.

## Command line

    civ5host.exe --mode init|new|load --out <dir> [--game <dir>] [--dll <file>] [--db <file>] [--text <file>]
                 [--save <file>] [--map <lua>] [--seed N] [--turns N] [--command move|none] [--inject <fault>]

- `--db`, `--text`: SQLite copies the run may write to (the DLL writes computed defines). Never the game's live files.
- `--mode init`: stops after the database is cached. `load`: `--save` is read through the DLL's own Read
  interfaces. `new`: a single-player duel (human Rome, AI Greece, no city states, Prince, standard speed, ancient era)
  created through `ICvPreGame1` + `ICvGame1::Init/Init2/DoGameStarted` with `--map` as the map script and `--seed`
  (default 12345) as both the map and the sync random seed.
- `--turns N` (default 0): after the state is valid, play N full turns; `--command move` (default with turns > 0)
  first moves the human's first combat unit one plot through the DLL's net message handler (`ResponsePushMission`).
  A turn = the scripted human skips every unit still awaiting orders (`MISSION_SKIP`), presses End Turn
  (`Game.DoControl(CONTROL_ENDTURN)` once the DLL's `UpdateTestEndTurn` allows it), then frames (`ICvGame1::Update`)
  until the next game turn has started with the human active again. Every AI and the barbarians play in between.
- `--inject <fault>`: test injection for the runner (`assert`, `unsupported`, `hang`, `crash` in the init stage;
  `stuckturn`: the scripted human never ends the turn, so the turn stage must fail at its frame/time bound); the
  result says `"injected"` so a fault test is never mistaken for an engine check.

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
`4` the DLL could not be loaded. Anything else = crash or trap: the DLL's assert handler traps with 0xC000001D after
the host recorded `"error": "assert: ..."`; the DLL's own crash handler reports through the same dialog, so an access
violation inside the DLL leaves `"error": "crash: Exception ...; Location ..."` with the stage `fail` and then exits
with the exception code; a crash the DLL does not catch leaves the stage `running`. A runner decides by the exit
code first, then reads `result.json`; it never greps stdout.

## Asserts and stubs

- The DLL's assert dialog is redirected (import table) to the host. Default: record, mark the stage failed,
  write `result.json`, answer "Cancel" so the DLL traps itself (minidump in `crashlogs/` of the CWD).
  `assert-allow` lines in `engine_policy.txt` continue instead (answer "OK"); each needs a reason.
- Engine methods: overridden in host.cpp = implemented; `noop` in `engine_policy.txt` = counted, justified;
  anything else reached = unsupported -> recorded in `unsupported_calls`, stage fails, run stops at the stage end.

## Snapshot (`snap_<name>.json`)

`snap_initial` (after validate), `snap_after_command`, `snap_final` (the snapshot stage, after the last turn).
Diagnostic projection, not a save state. Stable key order, entities sorted by id, no pointers, no wall clock:

    {"turn": 1, "game_state": 0, "active_player": 0, "rng": {"jon": <ICvRandom1::GetSeed of the game RNG>},
     "players": [{"id": 0, "civ": "CIVILIZATION_ROME", "human": true, "alive": true, "turn_active": true,
                  "gold": 0, "num_cities": 0,
                  "cities": [{"id": 8192, "name": "TXT_KEY_...", "x": 3, "y": 4, "pop": 1}],
                  "units": [{"id": 1002, "type": "UNIT_WARRIOR", "x": 4, "y": 4, "moves": 60, "damage": 0}]}],
     "map": {"w": 16, "h": 10, "land": 112, "owned": 7,
             "plots_hash": "<fnv64 of plot type, terrain, feature, owner, improvement, route, resource, unit count per plot>"},
     "excluded": ["diplomacy", "religion", "policies", "techs", "deals", "notifications", "espionage", "replay",
                  "tactical AI state", "city yields/production", "map RNG"]}

Players listed: every slot that was ever alive (the two majors and the barbarians; observers are not). `moves` is in
MOVE_DENOMINATOR units (60 per move). Taking a snapshot reads through `ICv*` getters only and consumes no RNG.
Equal snapshots prove the projection equal, not the whole world.

## Coverage boundary of the `new` scenario

Fixture map `host/fixtures/tiny_map.lua`: 16x10 grassland with a coast border, no features, rivers or resources,
fixed starting plots; no AssignStartingPlots, no city states, no mod Lua (GameEvents have no listeners), no autosave,
all user options at their defaults except "Wait at end of turn". One AI turn exercises the DLL's own AI (the AI
founded its capital in the first turn); diplomacy screens, popups and notifications are not driven.

## Artifacts in `--out`

`result.json`, `snap_*.json`, `host.log` (stdout, written by the runner), `asserts.log`, the DLL's logs
(`Lua.log`, ...), the run's database copies. The runner adds `manifest.json`: git HEAD, host build flags,
hashes of DLL / databases / fixture, mods list, command line, timeout.
