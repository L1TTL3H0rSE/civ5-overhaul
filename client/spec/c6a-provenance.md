# C6a provenance and scope of proof

**ANALYST, decision 14a.** Worktree `civ5-c6a`, branch `codex/C6a`, launch
base `f698c3c972a40a847ce56b9a568712c413920ee6`. C6b receives the clean
`client/spec` deliverables only. Static pass began 2026-10-10 23:43:13 UTC;
all work stayed within the five-hour budget. No game, engine, launcher,
RenderDoc or live-process memory inspection was executed by this session.

## Evidence order and identities

The plan/HANDOFF, C4/M2 contracts and source-selection limits, C1 formats,
C2/C4 families and S1-PLOT/S1-HEX were read first. Game/VP/EUI corpus and
installed/cached DATA were then inspected before native areas. Original
inputs were hashed before use; saves and cached DBs were copied for parsing.
SQLite queries used immutable/read-only copies. Save inspection was limited
to the mod/DLC registry, not a guessed full `.Civ5Save` decoder.

`sv-source-profile.json` contains 257 source identities and the save/DB/INI
and CL3 receipts. The lexical scan retained 3,665 relevant sites in 251
source files; additional directly consulted core headers/bridges are in the
257-file union. This is an inventory, **not** 3,665 executed calls or 257
active runtime sources. Inactive mods/scenarios encountered by the scan do
not become part of the nine-mod loaded profile.

Source aliases:

| Alias in rules | Exact source family |
|---|---|
| CP MiniMapPanel/InGame/WorldView | `mods/(1) Community Patch/Core Files/Overrides/` |
| CP New UI/CameraView | `mods/(1) Community Patch/Core Files/New UI/CameraView.lua` |
| CP YieldIconManager | CP Overrides/YieldIconManager.lua |
| VP WorldView | `mods/(2) Vox Populi/Core Files/Overrides/WorldView.lua` |
| EUI managers | `mods/(3a) VP - EUI Compatibility Files/LUA/` |
| Base ResourceIconManager | `game/Assets/UI/InGame/ResourceIconManager.lua` |
| CvLua*.cpp | `vp-src/CvGameCoreDLL_Expansion2/Lua/` |
| CvPlot/CvMap/CvGame/CvGameCoreUtils/CvDll*.cpp | `vp-src/CvGameCoreDLL_Expansion2/` |
| CvEnums/CvDllInterfaces | `vp-src/CvGameCoreDLLUtil/include/` |

Each identity includes the actual relative path, byte size and SHA-256.
CP MiniMapPanel SHA-256 is
`09707d3cb34e041eb0b74bb149acc879ad0f15c13a9fbf4bb6cedf7723a07529`;
CP WorldView is
`6cb53b3e659c329dc3355955bd1d3b673baf6e955727bc7a1e521a636b988d92`;
VP WorldView is
`50f79d0f54445499a531c541ae992ee614aedbfd209ef06f47c99e92209ae7f2`.
These alternatives are not a native winner trace. Their materially different
air/queued/trade/placement branches are kept conditional.

Primary and secondary save SHA-256 are respectively
`613bc25e528579afc21fa44181edf2b6e74ef301cef72b426ccd04f2e04a2fff`
and `020749c8b98913a56c646bc8bdae2745b22d425b9f9ae82f0245c36e040fa25e`.
The first is a T128 post-save whose real-game resume reaches T129; this is a
reference-phase requirement from the brief, consistent with CL3's committed
README, not an execution claim by this analyst. Neither save was changed.

## Database and asset discovery

The cached modded DB identity is
`0feb99dc6dd96975aa9d66f556ac7e7a02853ecc27ed38ec15f8dfac3f1fe65c`;
core DB is
`df9bfb353796c678e6287eb0858420732cebec1f9a991900f2cc9426a31fd01e`.
The inspected schema actually contains `ArtDefine_StrategicView`, with
columns StrategicViewType, TileType, Asset. The modded table has 274 rows
(7 Terrain, 26 Feature, 43 Resource, 34 Improvement, 164 Unit); base core has
170. DATA joins/fields are preserved for Terrains, Features, Resources,
Improvements, Routes, Units, Civilizations, Controls, InterfaceModes and
PlayerColors. Rows/values are DATA, not evidence of native sampling.

Other discovered art tables are ArtDefine_LandmarkTypes (142),
ArtDefine_Landmarks (497), ArtDefine_UnitInfos (204),
ArtDefine_UnitInfoMemberInfos (302), ArtDefine_UnitMemberInfos (291),
ArtDefine_UnitMemberCombats (291) and ArtDefine_UnitMemberCombatWeapons (284).
They are not silently repurposed as strategic route/border/fog schemas.
No Route, City, Border or Fog category exists in ArtDefine_StrategicView in
the pinned snapshot. Routes has no ArtDefineTag. UnitInfo/flag/portrait and
3D member/landmark art are distinct from a resolved strategic icon selector.

The FPK inventory inspected 147 containers / 30,557 entries. C6's conditional
closure retains **415 files / 20,016,423 payload bytes**, including **337 DDS
/ 17,513,584 bytes**, 12 owning containers and 296 logical requests. There
are zero unresolved requested names. Thirty-five requests have multiple
candidates; only **sv_greatartist.dds** and **sv_tercio.dds** have
different-byte alternatives. Runtime precedence still matters; equal-byte
duplicates do not prove a mount algorithm.

DDS formats are 328 DXT5, 7 DXT1, 2 BGRA8, with per-file dimensions and mip
counts recorded. No DX10, numeric-FourCC/FIC, tile-index companion or other
new decoder variant was encountered in this C6 texture envelope. Existing
C1/C2 texture/FPK/font coverage is reused. Generated render targets, shader
bindings and dynamic map surfaces remain native-pipeline questions; no file
format is invented for them. Cursor/ANI art is not added to the cursorless
reference closure. The listed closure is neither GPU residency nor a
measured minimal complete runtime asset set.

At **2026-10-11 00:31:19 UTC**, final streaming SHA-256 checks matched
**302/302 original file identities**, with zero drift; packed members are
covered by their unchanged owning-container hashes. This includes the two
original saves, selected databases/settings, source identities, executable,
loose assets and containers. Details and scope are in
`c6a-input-verification.json`. No protected originals were written.

## Native static analysis, by area

Original `CivilizationV_DX11.exe`: 16,982,584 bytes, SHA-256
`5676bbd768f03f5a3b35bacbd9bddb1aa2e1610ed7bf47da14edc15d685c27bf`.
Ghidra 11.0.3 was read from the owner-provided tools directory. A C4a seed
project was copied into this worktree's ignored analysis area; the copied
program's stored executable hash was independently read back and matches
the input. Shared projects were never edited.

Eight bounded headless target batches made 125 target visits over 124 unique
locations, followed by one project-identity audit. Every requested output
was produced. **This is not 124 resolved behaviors**: targets include API
documentation helpers, repeated/exploratory callees and partial frontiers.
Ghidra return success and mechanical function labels were not treated as
proof. Ambiguous stack reconstruction and legacy labels were cross-checked
against static instructions, caller relationships, literal constants and
open interface declarations, or left UNKNOWN. No native code was run.

`c6a-native-areas.json` supplies the 20 public area IDs, bounded scopes,
rule links and private-artifact-set digests. The digest enables analyst
readback without exposing any executable location or decompilation to C6b.

| Area ID | Resolved boundary |
|---|---|
| UI-C6-VIEW | Toggle arity, absent view and requested mode |
| UI-C6-EVENT | Two booleans and Lua truth conversion |
| UI-C6-HEX-CENTER | Intrinsic lattice and height basis |
| UI-C6-PROJECTION | Strategic orthographic setup |
| UI-C6-SCREEN-MAP | Pan/zoom conversion |
| UI-C6-VIEWPORT | Resize adjustment |
| UI-C6-WRAP | X visual repeat period |
| UI-C6-ZOOM-SETUP | Configured float32 bounds only |
| UI-C6-ART-TABLE | Category-filtered art dictionaries/candidates |
| UI-C6-RELIEF | Eligible hill/mountain texture choices |
| UI-C6-ART-STARTUP | Fixed texture requests and examined city base |
| UI-C6-MOVEMENT-TEXTURES | Ordered movement resource names |
| UI-C6-TEXTURE-MIPS | HD versus retained mip chain |
| UI-C6-ICON-MODE | Five enable/split configurations |
| UI-C6-FEATURE-FOG | Independent feature/relief/fog switches |
| UI-C6-OVERLAY | Nine-index dispatch, not complete colors |
| UI-C6-LAYER-DISPATCH | Partial CPU enqueue order, not GPU order |
| UI-C6-RESOURCE-PLACEMENT | Bounded resource icon primitive and index guard |
| UI-C6-INPUT-QUERY | Grid and boolean provider surfaces |
| UI-C6-CITY-HIT | Ordered inclusive city-label rectangles only |

Explored but unresolved frontiers include the native view-dependent hex
basis/world-anchor bridge, cache population/retained fog knowledge,
unit/city stacking, route/border/fog stages, full overlay color logic and
click action routing. Export helpers' SV_Unit/SV_Settler fallbacks were not
mislabelled renderer behavior. Native artwork constants were not replaced
with S1 benchmark values. Static resource and primitive setup was not
mislabelled a captured D3D11 draw pipeline.

All raw artifacts/scripts/projects remained in ignored analysis areas
`ui/C6-DATA`, `ui/C6-NATIVE`, `ui/C6-VERIFY` of this worktree. No addresses,
offsets, disassembly, decompiled source or game assets enter the spec. Rules
are prose/arithmetic observations, not copied code; no rule has more than
ten lines of pseudocode.

## Memory, processes and runtime evidence

Before every headless invocation the prescribed free-commit CIM calculation
was recorded: **9 gates, 0 waits**, minimum **21,612.609375 MiB**, threshold
6,144 MiB. JVM maximum heap was 3G, with two analysis CPUs. Nothing was
killed, no background monitor was started, and the owned headless/static
processes finished. Data/PE/JSON work used bounded file reads and did not
require a process expected to exceed 1 GiB.

At the final static-pass check recorded in `c6a-input-verification.json`,
`C:/Dev/_Personal/_Mods/civ5-a6/host/work/analysis` did not exist. Thus zero
A6 captures were consumed, and there are **zero MEASURED rules**. The
RenderDoc receipt was read: SHA-256
`fbb5e1e48e3b2724cb46e00b418387df1b19dbb53c8a7169271f0bae0c75cd91`,
1,225 bytes. Its recorded signatures were not independently reverified by
C6a; no download or tool execution occurred. The A6 plan in
`c6a-unresolved.md` requests exact frames, draws, state and pixel histories,
with P0 priority compatible with A6's primary M1 assignment.

## CL3 provenance and validation

CL3 header and README were read using `git show` at the same committed
`b798d5e7ddbf5ac3626627cd7296bf846db732ee`, after resolving the branch ID.
Header SHA-256:
`93f3b25728b7cd026de4d441a88d3b0dae8ab9295456a156c774a4d89a1ae01a`;
README SHA-256:
`1bb2fb885821eff168d367092addbb099e605f2cdd0a65691e8298f2f27af902`.
The map is provisional until merged. Host CONTRACT at the launch commit is
separately hashed in `sv-command-map.json`. No engine code was changed or
executed. The three mapped commands are narrow documented capabilities;
26 command gaps are not satisfied by the existence of mutable Lua APIs.

Final family counts: **67 rules = 31 CORPUS + 3 DATA + 20 BINARY + 13
UNKNOWN**; CORPUS-public=0, MEASURED=0. All 54 resolved rules have vectors.
`c6a-vector-validation.json` records these checks:

| Check | Result and limit |
|---|---|
| Default suite | 34 families / 791 vectors; schema/references PASS |
| Default self-test | 34 synthetic sets / 36 rejection cases PASS |
| 3D suite | 8 families / 303 vectors; schema/references PASS |
| 3D self-test | 8 synthetic sets / 27 rejection cases PASS |
| Strategic suite | 7 families / 225 vectors; schema/references PASS |
| Strategic self-test | 7 synthetic sets / 23 rejection cases PASS |
| Existing contract/vector identities | 84 files byte-identical to the recorded launch baseline |
| Actual UI/core/native vector outcomes | NOT RUN |
| Independent native repeat / pixel comparison | NOT RUN |

The only tool edit is the additive strategic registry/suite selection and
its known source/input manifest references. Existing validation predicates
are unchanged. Small ignored generation/audit scripts assert document size,
unique IDs, resolved-rule coverage, command-map shapes and evidence-area
coverage; they are not a second client implementation or behavioral oracle.
The final scope audit's first attempt hit Windows' default text decoding on
the Russian HANDOFF title; its ignored helper was corrected to explicit
UTF-8 and rerun. No contract expectation or protected file was changed to
make that check pass.

No change to client/src, client/out, host implementation, S1 worktrees,
fixtures, pins, reference bundles, vp-src, installed game/mods/saves/launcher,
main or other branches. The requested final HANDOFF paragraph and host
REPORT section are the explicit documentation exceptions; HANDOFF's H1
remains on line 1. The only cross-worktree write is the user-requested C6a
status file. No `.env` was read; no push/merge, download or message to another
session was sent. Commits and final worktree disposition are in that status.

Execution of the static/schema pass is complete; native repeatability,
conformance and full map coverage remain unverified. These are separate
claims. The handoff retains every active gate rather than treating a missing
capture, unavailable mode or schema PASS as native acceptance.
