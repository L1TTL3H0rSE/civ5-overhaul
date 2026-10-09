# B4 frozen states

**BLOCKED — no qualified native states published yet.** The branch's x64 build fails:
`host.cpp:641: class member cannot be redeclared`, previous `GameplayEraChanged` at line 622.
The brief prohibits editing that file. R-B4-01 requests a single implementation preserving
both `era_changed.jsonl` and `era_art.jsonl`. The proposed patch is retained under
`host/work/b4/R-B4-01.patch`; it has not been applied.

The R5 binary-copy option is unavailable: its host/runtime sources differ from this branch.
No model calls, `.env` reads, game launches or x86 engine runs were performed.

| State | Intended single decision | Construction | Native check | Save bytes |
|---|---|---|---|---:|
| S1 settler | Settle/move the settler | `b4_s1_settler.lua`, hold warrior/pathfinder | NOT RUN | — |
| S2 explorer | Pathfinder exploration | `b4_s2_explorer.lua`, found, research, production, hold warrior | NOT RUN | — |
| S3 barbarian | Wounded pathfinder attack/retreat | `b4_s3_barbarian.lua`, one-time turn-1 setup, hold warrior | NOT RUN | — |
| S4 worker | Farm/mine/pasture direction | `b4_s4_worker.lua`, turn-1 worker and relevant techs, other units held | NOT RUN | — |
| S5 production | Pop-3 capital, monument done, settler among choices | SKIPPED: VP requires pop **4** for settlers | NOT RUN | — |
| S6 unhappiness | Production to address unhappiness | `b4_s6_unhappiness.lua`, pop-30 capital, other decisions resolved | NOT RUN | — |
| S7 war | Warrior defends capital | `b4_s7_war.lua`, two adjacent Greek warriors and declared war | NOT RUN | — |
| S8 policy | Open one of at least two branches | `b4_s8_policy.lua`, one policy's culture, all units held | NOT RUN | — |
| M1 second settler | Second settler order, turn 20–40 | `tiny_map.lua`; discovery helper prepared in ignored work | NOT RUN; recipe pending | — |
| M2 research | Research with at least five options, turn 20 | `tiny_map.lua`; literal `play.py` stdin derived from existing scenario | NOT RUN | — |

These are candidate recipes, not engine-qualified states. S5's refusal is established by
the pinned DB (`CITY_MIN_SIZE_FOR_SETTLERS=4`) and `CvCity::canTrain`; lowering that value or
silently changing the requested population would change the task. The other designs still
need their actual API calls, unit IDs, turn transitions and loaded observations checked.

## Construction and validation

`../make_states.py` has no model/provider execution path. New map fixtures use the existing
Rust interactive transport, bench dispatch and independent player observation audit.
Scripted mid-game and imported owner saves use public `stand/play/play.py` stdin.
Every candidate save is then loaded by **B3's `probe.frozen_observation`** with zero commands:
same v1 decoder, real v2 player observation, audit and clean-close checks used before a probe.

Publication requires an active living player, exactly the declared pending unit or mandatory
choice, no other idle research/production, no affordable policy, no pending promotion and no
unsupported blocker. Held units retain movement but must render `needs_order=no`. Unit
states need exactly one `needs_order=yes`; research/production/policy states need zero.
The complete mandatory block and pending IDs are recorded in `meta.json`.

`check_design` additionally checks the requested units, HP, adjacency, resources, population,
unhappiness, war and choice counts on the **reloaded** observation. The S1 river requires a
fixture-side native `IsRiver` assertion: current player_v1 v2 has no river field. The current
ASCII renderer also lacks a dedicated hill/river layer; this limits what a future model can
infer about settlement sites (R-B4-02). No observation fields or renderer facts are invented.
R-B4-03: the unchanged model command list has no `build`, and the host/Rust action path
accepts only `BUILD_FARM`. S4 can expose a worker movement decision toward the three sites;
an explicit farm/mine/pasture construction probe is not supported by this profile.

After the branch build blocker is resolved:

```powershell
python stand/bench/make_states.py
python stand/bench/make_states.py --owner-saves
python -m unittest stand.bench.test_states -v
```

The default generator repeats each recipe twice at the same absolute work path and compares
`state.c5rt`, `observation.json` and `rendered.txt` byte for byte. Both full runs are preserved
under `host/work/b4/regenerate/<name>-first` and `-second`. Existing run/publication directories
are refused; archive them before another regeneration. This matters because save v1 embeds
the absolute command-journal path. Different checkout paths or rebuilt binary identities are
not promised to produce the same v1 envelope. A differing native save is recorded as **FAIL**,
never normalized or relabeled as a successful byte comparison.

Each published directory contains the save, exact B3 observation/rendering, and metadata with
recipe, fixture/profile hashes, mandatory block, pending units, sizes and repeatability result.
Files above 1 MiB remain ignored under `host/work/b4`, with their path/hash in metadata.
Git text conversion is disabled for this directory so hashes survive a checkout.

Future owner-authorized probes use a **file**, not a library directory (directories mean
episode+step to B3): `probe.py ... --state stand/bench/states/<name>/state.c5rt --host <matching-host>`.
No paid probe is authorized or performed by B4.

## Build and owner inputs

The build uses this checkout's unchanged `host/build_x64.py`, cached Lua archive, local
read-only toolchain and an isolated copy of clean VP Release 5.4.6 with all eight current
tracked host patches. Inputs/manifests and build logs are under `host/work/b4/`.
Rust was built from this branch with `--offline --locked`, using a copied Cargo cache.

All four requested original saves were copied without mutation; SHA256s are in
`host/work/b4/owner-copies.json` and `stand/evidence/b4-states.json`. Their loads and audits
are **NOT RUN** until a matching branch x64 profile exists. Event blocker 26 is an expected
possible finding, not a measured result of this run. A save joins the library only after
actual load/audit PASS and the same single-decision check.

The five pure single-decision tests pass, including the three B3 round-2 contamination cases.
The complete library test deliberately fails if no native states exist; zero coverage is
never a library PASS. Current evidence and remaining requests: `stand/evidence/b4-states.json`.
