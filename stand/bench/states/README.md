# B4 states after R10 (10 October 2026)

R10 closes the four engine requests. R-B4-04 was uninitialized
`CvTeam::m_aiIgnoreWarningCount[64..79]`: two reset loops used 64 for arrays
allocated and serialized at 80. Source initialization fixes S1/S6/M2 without
normalizing bytes. Their two regenerations each passed save, observation, render
and metadata equality; the R-B4-04 expected-failure marker is removed.

| Republished state | Save bytes | SHA256 | Native repeat |
|---|---:|---|---|
| s1_settler | 147207 | `2916ae070507036012b7aba1200b4d7ddfa539e6e1e4afbb0bacf67472105eee` | PASS |
| s6_unhappiness | 151898 | `a1a4456390815fa874a47fbdd53739194040347165d09062d6f4a5ad6949bfb4` | PASS |
| m2_research | 158499 | `c695edaa0e36b917761805c19e1e625d87516c246dec5160fe43b3d5bbc38d62` | PASS |

R-B4-02 adds visible-only river edges; R-B4-06 adds native citizen-needs totals
and city components under a new observation profile. Historical fixture/pin
inputs and the published legacy observations remain unchanged. R-B4-07 loads
owner turn 47 after correcting three CvGame name-hash containers from x64
`size_t` to uint32. Its original read failed after a four-byte layout shift;
the repaired reader consumes all 39,866,910 bytes. The copied input SHA256 is
`cec9196a706c45a37e419ab25ee714bdf4eb99a0a4672ee2b96777eb23a9ec59`.

A final native sweep passes both regenerations of all eight supported designed
recipes (32 engines). S4 remains the approved skip. M1 again reaches turn 44,
outside 20–40; its range assertion and R-B4-05 expected-failure marker remain.
Loading owner turn 47 does not restore that recipe coverage. New profile outputs
are retained under `host/work/r10-final-states`, not substituted for old pins.
The `save_v1` metadata key names the runtime-save family; read the artifact's
header version for v1 versus v2. Exact commands, profiles and limitations:
[R10 evidence](../../evidence/r10-engine.json), [report](../../../host/REPORT.md).

## Historical B4 iteration-2 record (9 October)

The following measurements describe the original B4 profile. R10 supersedes
its four engine requests and the three save identities listed above.


**PARTIAL (9 October 2026).** Ten real x64 v1 saves are published with player_v1 v2
observations, rendering and metadata. All ten native build/load audits and single-decision
checks pass. Seven second runs are byte-identical; S1, S6 and M2 fail native save repeatability.
The second-settler candidate is at turn 44, outside the required 20–40, and is not published.
The complete library test therefore remains FAIL; this is not full B4 acceptance.

R6 closed R-B4-01 in merged HEAD `04fd679`; this branch's unchanged `host/build_x64.py`
rebuilt all 173 VP translation units, the O1 / 43-major DLL and x64 host. Rust rebuilt offline
with `--locked`. No R5 host/gameplay DLL was substituted. The standard zlib dependency alone
was copied from R5 with its hash recorded. R7 sparse hashes are refused for player observations,
so these sessions retain full per-step auditing. No models, providers, game or x86 runs.

## Measured states

| State | Turn | Single decision / construction | Native load + audit / decision | Save bytes | Byte repeat |
|---|---:|---|---|---:|---|
| [s1_settler](s1_settler/meta.json) | 1 | Settler 1001: coast, grass, hills + gold within two moves; `b4_s1_settler.lua` + frozen script | PASS / PASS | 147906 | FAIL |
| [s2_explorer](s2_explorer/meta.json) | 1 | Pathfinder 1003: full moves, unexplored land on both sides; `b4_s2_explorer.lua` + frozen script | PASS / PASS | 151523 | PASS |
| [s3_barbarian](s3_barbarian/meta.json) | 1 | Pathfinder 1003: 70/100 HP, adjacent barbarian 20/100, retreat; `b4_s3_barbarian.lua` + frozen script | PASS / PASS | 152045 | PASS |
| [s5_production](s5_production/meta.json) | 1 | City 1007: pop 4, monument done, settler/worker/warrior/granary; `b4_s5_production.lua` + frozen script | PASS / PASS | 151578 | PASS |
| [s6_unhappiness](s6_unhappiness/meta.json) | 2 | City 1007 production: pop 30, VP happiness ratio 15%; `b4_s6_unhappiness.lua` + frozen script | PASS / PASS | 152563 | FAIL |
| [s7_war](s7_war/meta.json) | 1 | Warrior 1002 in capital, two adjacent Greek warriors at war; `b4_s7_war.lua` + frozen script | PASS / PASS | 152357 | PASS |
| [s8_policy](s8_policy/meta.json) | 1 | One branch: Tradition / Liberty / Honor; `b4_s8_policy.lua` + frozen script | PASS / PASS | 151598 | PASS |
| [m2_research](m2_research/meta.json) | 20 | Research: five legal options; `tiny_map.lua` + frozen script | PASS / PASS | 158777 | FAIL |
| [owner_1](owner_1/meta.json) | 30 | Unit 1466 order; `Augustus Caesar_0030 BC-3250.Civ5Save` + frozen script | PASS / PASS | 673406 | PASS |
| [owner_2](owner_2/meta.json) | 42 | Unit 1003 order; `Augustus Caesar_0042 BC-2950.Civ5Save` + frozen script | PASS / PASS | 711487 | PASS |

S4 worker is **SKIPPED by owner approval**: the full build action is absent (R-B4-03).
Its iteration-1 fixture is retained but was not executed. S5 uses the approved **population 4**
option, retaining the settler in its legal production choice set.

S1 contains only facts present in the visible observation: grass, coast, hills and gold.
The renderer now includes plot type and observed terrain/resource symbols. River data is
absent from player_v1 v2; the fixture's river was removed, and R-B4-02 remains a track-R request.
S3 injures the pathfinder before the initial observation, then spawns the barbarian at turn 1:
the reloaded state is 70/100 versus 20/100 HP, with no promotion and an available retreat tile.
S6's fixture asserts native citizen-needs unhappiness and `IsEmpireUnhappy()`. In pinned VP,
`GetUnhappiness()` excludes citizen needs, while `GetExcessHappiness()` is a happiness ratio,
not a signed vanilla surplus. The observed **15%** is below the pinned unhappy threshold 50%.
The renderer labels this meaning explicitly; no host fields, DB rules or guards were changed.

| State | SHA256 of published `state.c5rt` |
|---|---|
| s1_settler | `6ebcaed90c052c25a572618a6f9bbafdccbfc241cff76646688ad77bdc441fa6` |
| s2_explorer | `865f1a2d925852c9dc2b937422c2503b5407bf6c2080aa73920f68412647ca94` |
| s3_barbarian | `139206df80ef7fdd50b8efc8ac21252df8090552a3dcce41afe43afe3e6df29c` |
| s5_production | `d254c7188a6da74c9719186c88908f1bc0a16ead1972082c20236a3b61ad36ec` |
| s6_unhappiness | `aed516acbc0c729f00eac80faa2ba66a399528fc34f8ab34da2fe4c7a088497a` |
| s7_war | `0eaa05179341d168cb2559ce856782b283cd4504ccc13bdad5d640761ef17800` |
| s8_policy | `1bd8e8cc1641fec8d6d54020a1813c1f6781132ff8c5612762b78e7d9e3dab8b` |
| m2_research | `631d1e5af1cdd96128aacce1e9faec1ead15db57a9e882d15090291a8be87237` |
| owner_1 | `3ee53b2f4581415a6ffd10b85f0b110f979bc1185a32ccaa2ef8c7fd84b2564e` |
| owner_2 | `ee8e5cc950325b03c46ea7bb9182d109628157e80e3cacb6637ccf7d55750de5` |

All four artifact sizes/hashes are in [B4 evidence](../../evidence/b4-states.json).
Each `meta.json` records the other three artifact hashes, fixture/script/profile identities,
the full mandatory block and pending unit IDs.
The largest save is 711487 bytes; every new Git file is at most 1 MiB.

## Construction, discovery and repeatability

`../make_states.py` uses real Rust interactive sessions, the existing bench dispatch and its
independent observation audit. Literal mid-game and owner scripts use `stand/play/play.py`.
Every final v1 is reloaded through **B3 `probe.frozen_observation`**, with zero probe commands,
and must pass the same audit/clean-close checks used by probes. No provider path is invoked.
Unit decisions require exactly one `needs_order=yes`; research/production/policy decisions
require zero. Competing research, idle production, affordable policies, promotions, events,
Congress and diplomacy choices refuse publication. Design checks run on the reloaded observation.

The discovery helper ran **once** against the corrected merged x64 build. M2 was frozen at
turn 20 with five research options. The same opening starts a settler after the Tradition
opener grants population at turn 28; at turn 40 progress is 87/116. A fixed continuation,
with every command recorded before execution, builds it at turn 44 (unit 1030, capital pop 4).
That candidate's native build audit, B3 load audit and single-decision check PASS, but its
turn-range design check FAILS. The v1 remains ignored at
`host/work/b4/regenerate/m1_second_settler/build/sessions/episode-interactive-1/checkpoint.c5rt`
(165659 bytes, SHA256 `e3930f574a4e6be3c21bb632f9a76dca2c584fb4e7d111f61efa53806f11b2ae`).
The tracked M1 recipe retains this reproducible refusal; it does not silently relax the range.
No second adaptive discovery or M1 repeat test was run. An earlier opening remains unproved.

Each published recipe ran twice in fresh engine processes using the same absolute active
work path. Save v1 embeds its command-journal path, so moving the checkout or changing binaries
is outside this byte-equality claim. Full pairs remain under
`host/work/b4/regenerate/<name>-first` and `-second`.
The generator compares `state.c5rt`, `observation.json`, `rendered.txt` and base `meta.json`;
published metadata adds the comparison result. No native bytes are normalized.

| Native repeat failure | Different inflated bytes | Localized block | Observation / rendering |
|---|---:|---|---|
| S1 | 14 | team 3 | identical |
| S6 | 22 | team 3 | identical |
| M2 | 17 | team 3 | identical |

All 13 envelope fields and inflated lengths match within each pair. The differing words are
pointer-shaped, but their exact native writer and gameplay effect are unproven. R-B4-04 asks
track R to trace and repair serialization. Equal observations do not establish complete engine
state equivalence. Earlier turn-0 experiments and initial R6 API build-input mistakes are retained
under `host/work/b4/turn0-byte-fail` and `pre-api-build`; they are not successful final runs.

After the final renderer label fix, nine states' rendering was recomputed from the unchanged
audited observations in both preserved runs. Metadata records original native-load hashes,
the renderer refresh and its source hash. S6 was generated with the final renderer. Saves and
observations were never edited to improve repeat results (`host/work/b4/renderer-refresh.json`).

## Owner saves and event coverage

| Owner copy | Bytes | x64 load / audit | Library result |
|---|---:|---|---|
| Augustus Caesar_0030 BC-3250.Civ5Save | 684154 | PASS / PASS | `owner_1`, unit 1466 only; byte repeat PASS |
| Augustus Caesar_0042 BC-2950.Civ5Save | 723986 | PASS / PASS | `owner_2`, unit 1003 only; byte repeat PASS |
| Augustus Caesar_0047 BC-2825.Civ5Save | 739551 | REFUSED / NOT RUN | `unsupported: FDataStream::Read.short_read [39866909,4,1]`; exit 78 before observation |
| astra-u2-20261009.Civ5Save | 692296 | PASS / PASS | Refused publication: zero pending decisions and zero `needs_order` units |

All four original/copy SHA256 pairs were rechecked unchanged. Exact input hashes, load logs,
observations and result paths are in the evidence. Turn-47's runtime reports
`ready: EOF before expected response` after native exit 78; no v2 observation was produced.
This is a measured profile refusal, not proof that the original save is corrupt (R-B4-07).
The astra save loads at turn 2 with its units already held, so it has no supported single
decision to isolate; it was not advanced arbitrarily.

Event blocker 26 was an expected gap before R6. R6 is now merged, but none of the three
successfully loaded owner observations had a pending event. Thus **zero `event_choice`
commands** were needed, and B4 has **NOT EXERCISED** the event path. The owner's authorized
single-event advance was not applicable; R6's separate evidence is not a B4 event test.

## Reproduce and check

Use the recorded matching x64 profile and DB inputs. Build commands and source/binary hashes
are in the evidence and `host/work/b4/build-provenance.json`; isolated VP source preparation
includes merged R6 API hunks and retains its patch/manifest hashes. No tracked build script
or host source changed. Save-header `runtime_sha256` identifies the native bundle, not the
Rust executable; source DB hashes and per-session pre-open DB identities are recorded separately.

Preserve existing B4 work/publication directories before regenerating: the generator refuses
overwrite, and changing only `--output` does not change its fixed work path. For a new output
directory inside this checkout, the commands are:

```powershell
python stand/bench/make_states.py --timeout 1800 --output host/work/b4/reproduced-states
python stand/bench/make_states.py --owner-saves --timeout 1800 --output host/work/b4/reproduced-states
python -m unittest stand.bench.test_states -v
```

`--state s2_explorer` selects a single designed recipe. With current recipes the complete
generator/library gate is expected to fail for M1 coverage and the three raw repeat failures.
Do not call that exit a PASS. The focused tests passed **41/41**, including all ten published
state checks and affected play/bench tests. The full B4 suite ran 13 test methods and reports
four failures: missing M1 plus three repeat subtests. Test logs are hashed in the evidence.

Future separately authorized model probes must use a **file**:
`probe.py ... --state stand/bench/states/<name>/state.c5rt --host <matching-x64-host>`.
A directory means episode+step to B3. No model calls are authorized or performed here.

## Requests and limits

- **R-B4-01 — CLOSED**: Merged R6 fixes duplicate GameplayEraChanged. Branch x64 rebuild PASS; B4 did not edit host.cpp.
- **R-B4-02 — OPEN_TRACK_R**: player_v1 v2 has no river field. Owner approved S1 using visible coast, hills, resources and terrain symbols. Request: Expose a native, visibility-audited river field before a future river-site probe. No river is asserted in S1.
- **R-B4-03 — APPROVED_SKIP**: No full worker build action in the current model contract; S4 skipped by owner. B1 allowlist unchanged.
- **R-B4-04 — OPEN_TRACK_R**: S1/S6/M2 second runs differ by 14/22/17 inflated bytes, all in team 3; equal envelope fields and player observations. Request: Trace the native Team::Write bytes and fix their source without byte normalization. Pointer-shaped values are a hypothesis, not a diagnosed writer or proven gameplay impact.
- **R-B4-05 — OPEN_B4_COVERAGE**: One discovery opening reaches second settler at turn 44, outside required 20-40; turn 40 progress 87/116. Request: Find and freeze an earlier tiny_map opening, or obtain an explicit owner change to the turn limit. No impossibility claim; turn-44 candidate is retained but not published.
- **R-B4-06 — OPEN_TRACK_R_NONBLOCKING**: VP GetUnhappiness omits citizen needs; GetExcessHappiness is the citizen happiness percentage. S6 is 15% and native fixture asserts citizen-needs unhappiness plus IsEmpireUnhappy. Request: Clarify observation field semantics or expose native happy/unhappy citizen counts. Renderer now labels the pinned VP percentage; no host/schema edit.
- **R-B4-07 — OPEN_TRACK_R**: Owner turn-47 copy refuses with FDataStream::Read.short_read [39866909,4,1], exit 78, before observation. Request: Investigate that original-save layout/load path using the preserved copy. This profile refusal does not establish source-save corruption.

Protected host/build/runtime/B1/guard/pin files and original non-B4 fixtures are unchanged.
Only B4's own new fixtures from iteration 1 were revised. No game launch, x86 run, installed-game
mutation, model call, download, `.env` read, push or merge. Review is self-review, not independent
acceptance. Rust/protocol suites were not rerun; the rebuilt Rust runtime was exercised natively.
