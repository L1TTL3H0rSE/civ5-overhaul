# Strategic view — C6a first contract pass

**ANALYST under decision 14a. C6b receives `client/spec` only.** This is the
authoritative M3 map contract under decision 62, on top of C4b's C++ HUD.
It does not implement a renderer, execute the core, or establish native pixel
acceptance. Resolved rules and explicit UNKNOWN gates are separated below.

## Scope and reuse

The map line now includes the flat strategic map, its minimap terrain,
world-anchored city banners/unit flags, plot help, highlights and input. C5a
continues to own the M3 turn/session contract and C5 families; its earlier
map-free scope does not define this map. C4/C2 retain context loading, Lua,
events, controls, text, textures, input routing and scale semantics. Reuse
`texture-and-font-formats.md`, `fpk-container.md`, `asset-inventory.md`,
`m2-hud-contract.md`, `m2-event-sequence.md` and C2/C4 families unchanged.

CORPUS: S1-PLOT's map-file field meanings can be reused for a `.Civ5Map`
import. Neither its byte parser nor the S1 benchmark fixture replaces the
loaded `.Civ5Save` core. S1-HEX explicitly defines a benchmark convention:
radius-one perspective geometry, camera, tessellation and synthetic crop
are **not** recovered strategic-view behavior. C6-HEX contracts the distinct
native 2D coordinates. Loaded core plot IDs, dimensions, wrap flags, owners,
terrain, rivers, resources and revealed state remain core facts.

The deliverable index is `sv-contract-families.md`; commands are in
`sv-command-map.json`; implementation order is `c6b-handoff.md`. Every family
rule carries its class and source or bounded binary area. Remaining work and
the exact capture request are in `c6a-unresolved.md`; provenance and limits
are in `c6a-provenance.md`. UNKNOWN rules have no passing vectors.

## Inputs and reference phase

DATA identities, including hashes before parsing, are in
`sv-source-profile.json` and `sv-assets.json`. Saves were copied into ignored
analyst storage before their mod/DLC registries were parsed; no game state
was reconstructed from guessed save offsets.

| Input | SHA-256 | Use |
|---|---|---|
| AutoSave_Post_0128 BC-0800.Civ5Save | 613bc25e528579afc21fa44181edf2b6e74ef301cef72b426ccd04f2e04a2fff | Primary M2/M3 load input; native game resumes into T129 |
| astra-cl0-20261010.Civ5Save | 020749c8b98913a56c646bc8bdae2745b22d425b9f9ae82f0245c36e040fa25e | Separate T139 coverage, never substituted for the primary reference |
| Civ5DebugDatabase.db | 0feb99dc6dd96975aa9d66f556ac7e7a02853ecc27ed38ec15f8dfac3f1fe65c | Cached modded art/game data; runtime identity must be confirmed |

The target is the first stable **human-active T129** checkpoint reached by
the normal load/resume of the primary input, then strategic view entered
through its normal button/F10 route. Record actual calendar text, active
player/team, selection, interface mode, popups and the automatic remainder.
Do not call a still-ending T128 snapshot equivalent. A pending decision is
an obstruction to record, not permission to auto-answer. The target has no
new player order or End Turn. T139 is an independent secondary case.

DATA: both save registries name Community Patch 151, Vox Populi 17 and
InfoAddict 22 plus 13 DLC. Reuse C4's nine-mod UI candidate profile. The
cached mod registry and matching filenames do not prove live activation,
companion selection or include order. In particular CP and VP WorldView
remain conditional source alternatives; VP-specific rules are marked.

DATA: the inspected INIs have HDStrategicView=1, MSAASamples=8, GridOn=0,
ResourceOn=1, YieldOn=1, CivilianYields=0. `config.ini StrategicView=0` is the
**system-disable flag set to zero**, not proof that the loaded view is off.
EUI option DB values, including Clock=1, inherit C4. A reference records
live settings rather than silently overwriting them with this snapshot.

## Entering, options and screen UI

CORPUS/DATA, C6-VIEW: MiniMapPanel's button calls `ToggleStrategicView()`;
Controls.CONTROL_TOGGLE_STRATEGIC_VIEW identifies unmodified KB_F10. The
gamecore control forwards to the engine UI toggle. Reuse C4's view queries
and the five icon/nine overlay localization-key lists. Native state delivery
has two booleans: the view state and the flag consumed as city-banner
visibility. Their delivery timing and load-time sequence remain unmeasured.

CORPUS: MiniMapPanel disables the ordinary resource checkbox while strategic
view is active, switches toggle art, updates legend/options, and exposes its
strategic controls. Its lazy per-player Lua defaults are icon/overlay index
1 and features/fog true. These are not evidence of save serialization.
Grid, yields, resource, trade and recommendations use existing option
providers. The EUI flag manager hides ordinary civilian/military/airbase/
selected flag containers in strategic view; garrison and city banners also
depend on the second event flag. City strike buttons have a separate
strategic WorldAnchor. Selection, tooltips and the rest of the HUD still run.

BINARY, C6-LAYERS: ALL icons enables units/resources/improvements and split
placement; NONE disables those three; each remaining mode enables its named
category alone. Feature/fog switches are independent of this icon choice.
Changing a visual switch does not change the active team or grant revealed
knowledge. The exact native content when fog drawing is disabled is an
explicit capture gate, not an invented reveal-all rule.

## Data and asset closure

DATA: discovery found `ArtDefine_StrategicView(StrategicViewType, TileType,
Asset)` in the installed game's cached databases. The modded snapshot has
**274 rows: Terrain 7, Feature 26, Resource 43, Improvement 34, Unit 164**.
The core snapshot has 170 rows. Full rows and joining fields are retained
in `sv-assets.json`; use the modded profile, not the base row count.

| Layer | Source and boundary |
|---|---|
| Terrain | Terrains.ArtDefineTag → StrategicViewType, TileType Terrain; seven terrain textures; hills/mountains are separate relief |
| Feature/natural wonder | Features.ArtDefineTag → Feature art; separate native ordinary/wonder selection; live filtering/variants still need capture |
| Resource | Resources.ArtDefineTag → Resource art; core team/technology revelation before display; alternative/heavy 3D columns are not proven strategic selectors |
| Improvement | Improvements.ArtDefineTag → Improvement art; revealed rather than current hidden improvement state |
| Unit | Units.UnitArtInfo plus core art-tag/culture/era providers → Unit art; exact native override/stack priority remains open; do not substitute UnitFlagAtlas |
| City | Native fixed strategic city-base texture plus separately generated labels and EUI city banners; native era/culture appearance not inferred from texture names |
| River | Core NE/W/NW edge facts and native SV_Rivers/SV_RiverWidget resources; flow orientation and atlas selection still open |
| Route | Routes has ROAD/RAILROAD rows but no ArtDefineTag and no Route TileType; native geometry/material and pillage appearance are open |
| Border/fog | Active-team revealed ownership/visibility plus native procedural/color stages; no Border/Fog TileType was found |
| Grid/yield/selection/path | Existing UI/events plus native highlight and movement-node resources; core path/range data; GPU placement/blend gates remain |

The hashed conditional closure contains **415 files / 20,016,423 payload
bytes**, including **337 DDS / 17,513,584 bytes**, from 12 FPK containers and
loose candidates. All 296 logical requests resolve to at least one candidate.
DDS headers: **328 DXT5, 7 DXT1, 2 BGRA8**. Width, height, mip count, size and
SHA-256 are recorded per file. No newly encountered DDS/FIC variant requires
a new format contract. Reuse C1/C2 decoding, FPK and font contracts unchanged.

This envelope includes the complete base StrategicViewTextures package and
bounded native texture-name candidates. It is not a measured minimal load,
unique-name VFS winner, resident memory estimate or complete dynamic GPU
closure. Multiple candidate bytes remain explicit. Existing HUD art/atlases
and fonts remain the M2 closure. No asset bytes enter git.

BINARY, UI-C6-TEXTURE-MIPS: the strategic loader's HD flag changes the
selected mip chain of the same DDS: with HD disabled and more than one mip,
the largest level is omitted. It does not select a guessed alternate HD
filename. Resource creation, sampler, gamma and blending require A6.

## Projection, layers and visibility

BINARY, C6-HEX: strategic rendering uses an off-center orthographic matrix,
not the normal tilted 3D camera. In intrinsic artwork coordinates, a valid
canonical grid plot has center `X=128+222*x+111*(y mod 2)`,
`Y=128+192*(H-y)`. The 222/192 lattice is not replaced by idealized
sqrt(3) hexes. At a positive zoom, renderer screen coordinates are
`screen=viewportCenter+zoom*(art-pan)`. UI logical scale is a separate C2
boundary; the actual P2 viewport-to-renderer bridge must be captured.

The ordinary terrain placement and icon placement use different primitive
bounds; 256-square texture dimensions do not define a hex hit polygon.
Native row parity is global. X wrap repeats visual strips separated by
222 times map width, preserving canonical plot identity. No Y-wrap rendering
equivalence, exact edge tie-break or seam pick rule has been established.
Core grid↔axial arithmetic is reused, while native Lua hex conversion has
an additional view-dependent basis. Do not equate those coordinate spaces.

BINARY, C6-LAYERS: the inspected dispatcher enqueues terrain before rivers,
ordinary features/natural wonders, relief, resources, improvements, city
bases, selection, units and city labels, with additional unresolved stages
interleaved. This is a **partial CPU order**, not proof of final GPU draw
order or alpha/depth behavior. Resource icons in ALL use half-size split
placement; categories alone use their full icon placement. Unit stacking,
city hit areas, fog edge geometry and overlays require their stated gates.

CORPUS, C6-PLOT: use the active team, revealed owner/improvement/route and
team-qualified resource APIs. `GetResourceType()` without a team returns
raw information and is unsuitable as a display filter. Core visibility and
resource-tech rules are distinct from plot revelation. Hidden enemy units
must not leak through full-world CL3 events/private snapshots, preview candidates,
tooltips, city labels or pick targets. Native retained-cache/ghost rendering
and debug/observer behavior remain separate from the human reference.

## Input and engine boundary

CORPUS/BINARY, C6-INPUT/C6-PATH: reuse the UI framework's consumed-input
routing. A strategic click first calls `ProcessStrategicViewMouseClick`;
only an unconsumed result reaches ordinary plot location selection. Plot
help consumes grid coordinates from `UI.GetMouseOverHex`, distinguishes
strategic resource hover, and applies active-team revelation. Camera/view
changes reset its timers. Core-generated paths and ranges supply legality,
turns and movement remaining; a client BFS is not a substitute.

`sv-command-map.json` distinguishes local UI actions, core read providers,
bounded CL3 commands and ABI gaps. CL3 is pinned to committed
`b798d5e7ddbf5ac3626627cd7296bf846db732ee`, provisional until merged. Submit
the returned legal request verbatim and refresh after each command. C5a owns
turn progress, interruption handling and shared command sequencing. Attached
mutating Lua functions bypass CL3 auditing; their presence is not authority
to use them as a command fallback. `civ5core_observe` is the fog-filtered
player observation; it is distinct from the full-world event stream. Do not break a multi-hex/queued/group
order into convenient adjacent commands and call it native behavior.

## Acceptance P2 — declaration, NOT RUN

Reuse M1/M2: physical client **3834×2120**, logical **1917×1060**, scale **2**,
windowed, DPI **144 / 150%**, smooth scaling **1**, locale **en_US**. Record
actual client origin, DPI awareness, drawable extent, renderer viewport,
camera/zoom/pan, selection/mode, active player/team, full option state,
shader/resource identities, clock and animation phase. Default vector
viewports are stimuli, not replacements for P2. Do not alter owner settings
to force this profile; a mismatch is NOT READY.

The **whole client composite** is now in scope when strategic view, sources,
state, camera and pipeline are established. The map under translucent HUD
must be independently rendered. No M2 screenshot is a background plate.
Predeclare and hash a region ledger before either image comparison:

1. Strategic world coverage, including revealed, visible and unexplored
   areas, borders, rivers, wrap seams, icons, labels, highlights and previews.
2. Minimap content and camera rectangle; C4 frame/button ownership retained.
3. World-anchored city/strike/flag controls and plot tooltip adornments.
4. All C4 HUD controls and their actual clips/adornments/translucent pixels.

Ownership may overlap for diagnosis; the final union covers the full client
area. Transparent containers are not independent opaque masks. Missing map,
unknown camera, unresolved world-anchor mapping or unsupported active layer
is NOT READY, not a smaller passing region. A selection/hover/overlay test
has its own sealed state/region ledger. No exclusion learned from a diff.

Reuse tolerances without widening: exact geometry, visibility, order and
content; existing numeric tolerance 1e-9; non-text/glyph interiors maximum
absolute error 2/255 per channel; only a predeclared one-physical-pixel glyph
AA rim may use maximum 16/255 and per-label RMSE 4/255. No map-wide AA
exemption, resampling, translation search, blur, palette tuning or masks
created after comparison. Capture three lossless cursorless client PNGs at
least 500 ms apart. Unresolved animation/clock stability is NOT STABLE.

## Owner-away reference and RenderDoc procedure

This requests work from Astra A5/A6, not execution by this analyst. Follow
decisions 61/63 and the A5 ownership model:

1. Fable backs up and hashes the save directory and records protected input,
   mod, launcher/settings/reference identities. Record any already running
   game; do not interrupt it. Astra uses the owner's normal launch route.
2. Record live profile and source evidence available through approved
   surfaces. Load the exact primary save; record all automatic advancement,
   prompts and **the game's own autosaves**, with timestamps and hashes.
   Neither analyst nor Astra rewrites the original save or invents a save.
3. At the human checkpoint record default view/camera and pending UI. Enter
   strategic view once through the normal button, then separately verify
   F10 exit/reentry. No orders/End Turn for the base reference. Record every
   reversible view/selection/hover action used to establish each case.
4. Capture the base P2 triplet and the exact A6 frame/draw/state matrix in
   `c6a-unresolved.md`. The approved RenderDoc 1.46 receipt must match before
   A6 uses it. This permission does not authorize other injection/memory
   tools, analyst execution, patches or installed-file changes.
5. Repeat the primary load independently and compare phase, settings,
   camera and stable frames. A single reference is not repeatability.
   T139 is separate coverage. Missing cases are NOT RUN, not PASS.
6. Exit normally without manually saving. Fable inventories new autosaves,
   preserves evidence and restores the backed-up save directory according
   to the owner-approved A5 procedure. Recheck protected identities and
   report drift. Do not overwrite M1/M2 reference bundles with this work.

GPU capture can resolve projection, resources, draws and pixel composition;
it cannot alone establish Lua event ordering, provider arity or command
semantics. Those require a separately approved observable trace or remain
UNKNOWN. Deliver execution, repeatability, conformance and coverage results
separately. This first pass provides schema-validated contracts, not those
runtime results.
