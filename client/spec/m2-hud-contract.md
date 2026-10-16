# M2 — static screen HUD over the owner's loaded game

ANALYST, C4a, decision 14a. C4b receives `client/spec` only. This is a first
contract pass alongside the M1 tail, not implementation or native acceptance.
The 27 C2 framework families and their 707 vectors remain unchanged.

**Status: CONDITIONAL CONTRACT; native first-frame trace and pixel acceptance
NOT RUN.** All source identities below were measured read-only. An inventory
of declarations, a callback body, and CL1's mixed-session counts are three
different kinds of evidence; none is labelled an observed first-frame call.

## 1. Identity and target phase

| Input | Bytes | SHA256 |
|---|---:|---|
| `AutoSave_Post_0128 BC-0800.Civ5Save` | 1,842,543 | `613bc25e528579afc21fa44181edf2b6e74ef301cef72b426ccd04f2e04a2fff` |
| `astra-cl0-20261010.Civ5Save` — secondary T139 diagnostic, never a substitute | 1,983,032 | `020749c8b98913a56c646bc8bdae2745b22d425b9f9ae82f0245c36e040fa25e` |

The source is the owner's CL0 game-session directory. Only verified copies
were parsed, using the existing save-registry reader; no gamecore was run.
The T128 input is Rome on Europe Giant, with 20 civilizations according to
the task/CL0 evidence. Its registry records CP 151, VP 17 and InfoAddict 22,
plus 13 DLC. It cannot encode the whole UI profile: six other historical
active mods have `AffectsSavedGames=0`.

`m2-source-profile.json` records nine mod descriptors, versions, hashes,
entry points, package roots, database identities and EUI settings. CL0
`Lua.log:104-112` independently lists all nine active mods. Its enumeration
order is **not** proof of import registration order. The current Mods DB has
nine Enabled rows and **zero Activated rows**. It is DATA, not a live load
transcript. C4b must not use Enabled as a replacement for Activated or patch
the owner's DB. There are 22 matching InGameUIAddin declarations in both the
installed descriptors and Enabled-mod DB rows, and no MiniMapOverlayAddin
entry in that selected set.

The requested state is the HUD following load of this T128 input, with no
unit or city selected, no hover, no open popup, no player-issued turn/order,
ordinary world view, and the save's restored camera. CL0's first recorded
stable point was **T129/775 BC after the saved AI remainder**, and diplomatic
dialogs were dismissed before its screenshot. That is not evidence for an
untouched T128 HUD. MEASURE-C4A-FRAME must identify the first presented HUD
phase and whether it is available before automatic advancement. Until that
is resolved, neither T129 nor an edited/frozen save may silently replace the
requested target. Record camera state even though world pixels are excluded.

## 2. Source selection and construction

Apply C2-LOAD-02/03/10/13–17/25, including **BaseGame plus exactly the selected
Expansion2 set**, Common/current platform, eligible package state and native
mount flags. Expansion1 gameplay/art availability does not enable its UI set.
XML and Lua resolve independently. Under this declared owner profile:

| Companion | Conditional winner | Basis |
|---|---|---|
| InGame.xml | `game/Assets/DLC/Expansion2/UI/InGame/InGame.xml` | DATA: unique eligible overriding candidate; no imported InGame.xml |
| InGame.lua | `mods/(1) Community Patch/Core Files/Overrides/InGame.lua` | DATA: imported companion |
| WorldView.xml | CP `Core Files/Overrides/WorldView.xml` | DATA: imported companion |
| WorldView.lua | CP and VP imports differ; winner UNKNOWN | C2-LOAD-16: duplicate import order required |
| TopPanel XML/Lua | `(3a) .../ImprovedTopPanel/TopPanel.*` | DATA: selected import candidates |
| NotificationPanel, UnitPanel, DiploCorner | `(3a) .../LUA/` | DATA: selected import candidates |
| MiniMapPanel, TechPanel | CP `Core Files/Overrides/` | DATA: selected import candidates |
| ActionInfoPanel | Expansion2 XML, CP Lua | DATA: independent companion lookup |
| InfoCorner | Assets/UI/InGame | DATA: fallback candidates |

Full paths and hashes are in `m2-contexts.json` and `m2-hud-assets.json`.
No abbreviated path in this table is an additional lookup rule. The
25 collision records in `m2-source-profile.json` include repeated requests
and identical-byte alternatives; they are not 25 distinct failing names.
Different-byte CP/VP/EUI companions remain alternatives, not guessed winners.
The installed cache also contains stale ModFiles paths; descriptor/file
agreement is checked separately from the native evaluated-path provider.

The source graph contains **183 conditional context instances**: the InGame
XML tree has 125, two conditional shared contexts are added, and 22 addin
roots plus their children and InfoAddict's three explicit dynamic roots
complete the graph. **135 are hidden by their own declaration, an ancestor
declaration or a root flag; 48 lack such a hide.** These are declaration
counts, not visible/hidden counts after executing Lua. Two are deferred:
EndGameReplay and TouchControlsMenu. The other 181 candidate instances are
eager or conditionally created, including hidden windows. Actual native
creation, final visible count and final hidden count remain UNKNOWN.

The JSON lists every context separately, its owning context, both companion
candidate lists and hashes, declared/inherited hide state, deferred state
and a source-walk postorder. Structural routes include ordinary XML
containers and must not be treated as literal native LookUpControl paths.
`hidden_declared=114` counts only LuaContext Hidden attributes; it is a
different metric from 135 effective declaration hides.

`context_groups` supplies separate XML-hidden, XML-unhidden and deferred ID
lists; actual native visible/hidden lists remain null pending measurement.
InfoAddictScreen's explicit Lua hide occurs after construction and is recorded
separately, without changing those XML counts.

Hidden windows must execute unchanged: Civilopedia, CityView, TechTree,
policy/religion/diplomacy/economy windows, GameMenu and its children, mod event
windows, Squads, InfoAddict and IGE. IGE's hidden Container has its own TopPanel
and other contexts; these cannot be pruned because an editor window was never
opened. Squads explicitly hides its context in Lua. InfoAddict loads its data
manager, screen and hooks synchronously, then hides the screen. See C4-LOAD.

EUI_context is conditional on the existing shared EUI value and the parent
being InGame. VPUI_common is conditional on MapModData.CommonContext; its first
creator/parent and whether it already exists require observation. ToolTips
is a pre-existing global support dependency outside this count. The DLL's
VPUI_loader bootstrap attempts are also outside this tree: that file is
missing in this installation, and CL0 logs two failures. Preserve the actual
failure path; do not invent a successful dummy context. Application-state
LoadScreen/WaitingForPlayers/LeaderHeadRoot contexts require a separate
creation trace, rather than being invented as InGame children.

## 3. Static HUD scope and visibility

Every declaration in the 13 selected HUD/conditional-panel XML sources is
classified in `m2-hud-controls.json` (1,624 nodes, including templates and
hidden controls). The following ownership rules also classify instances
created later from those templates. Visibility depends on Lua and providers;
the table is not a claim that every conditional element is present at T128.

| Element/subtree | M2 treatment | Initial-state evidence/uncertainty |
|---|---|---|
| EUI TopPanel: science, gold, trade, happiness, culture, faith, great people, turn/date, clock | Screen HUD, including progress bars, text and click targets | Most initialization waits for SequenceGameInitComplete; values come from core/data/options |
| ActionInfoPanel: end-turn frame/text and blocking-state treatment | Screen HUD | Explicit initial OnEndTurnDirty plus subsequent dirty/blocking events; exact blocking state is core data |
| NotificationPanel: notification icons/stacks, civ ribbon, alerts/chat controls | Screen HUD | Init event, active-player reset, notification rebroadcast and update callback; counts/order are not hardcoded |
| UnitPanel: city/unit ribbons, category controls, selected-unit/action area | Screen HUD | Init callback unhides context; no selection hides Panel/Actions but does not mean empty ribbons |
| InfoCorner pulldown and its selector | Screen HUD | Active-player handler normally asks for None if no prior per-player state |
| TechPanel/research meter | Screen HUD when shown; baseline state must be recorded | XML hidden; OpenInfoCorner/choose-tech events can show it; not automatically visible because research exists |
| Policy/diplomacy/espionage/congress/menu/civilopedia buttons in TopPanel/DiploCorner | Screen HUD | Feature/options/core predicates control visibility and labels |
| MiniMapPanel frame, surrounding trim, strategic/map-options buttons and closed option controls | Screen HUD | The event resizes the Minimap content control; resolve the surrounding frame independently through C2 layout |
| MiniMapPanel `Minimap` image/terrain and any selected overlay inside it | **Map line**, excluded from M2 pixels | GPU-produced texture; its handle and dimensions still cross the UI boundary |
| IGE Window MainButton | Screen HUD, if current IGE options show it | Editor Container is hidden separately; button is outside it |
| NewTurn, TurnProcessing, MPTurnPanel, EnemyUnitPanel, popup/modal windows | Screen-anchored conditional UI | Must execute; baseline visibility and settling phase UNKNOWN; no popup may be silently masked |
| Terrain, units, routes, fog, strategic-map image | **Map line** | No 3D renderer requirement in M2 |
| City banners, unit flags, resource/yield icons, WorldAnchor descendants, path/plot help, plot tooltips, world popups, combat/world overlays | **Map line** even when drawn by 2D controls | World/camera/plot dependency defines ownership |
| InGame/WorldView full-screen containers, screen-edge scrolling and input catchers | Execution/input owners | Not full-screen comparison regions merely because their Size is Full |
| General tooltip host, modal backdrops and hidden instance templates | Execute through existing framework | No-hover baseline does not request tooltip pixels; any unexpected visibility fails state gating |

Changing camera must not move M2 control anchors. A control that displays a
unit/city statistic in a fixed ribbon remains M2; a control anchored to that
unit's map location belongs to the map line. World-dependent contexts can
still register handlers and query the core during load. Scope exclusion
does not authorize missing providers, arbitrary success/no-op returns, or
skipping their Lua.

## 4. Asset closure and new surfaces

`m2-hud-assets.json` contains **1,752 static dependency candidates /
117,556,114 payload bytes**, plus a separate cached-atlas extension. Their
union is **2,653 files / 226,646,169 bytes**. Four extra companion identities
are retained for deferred contexts. These are hashed conditional source
envelopes, not measured resident memory, decoded/GPU bytes, a complete runtime
minimum, or a native file-open trace.

C1's 1,015 / 46,824,554 static candidates deliberately did not traverse hidden
contexts. This pass includes them, the complete declared addin trees and
source includes, and applies selected-set eligibility; it therefore need not
be a smaller list. C1's 2,075 / 253,448,846 extended candidates used a different
superset/ranking. Counts must not be compared as an optimization result.
The current extension resolves cached IconTextureAtlases and IconFontTextures
through the same conditional asset view. Runtime atlas row/size/portrait
selection still requires observation.

Measured DDS formats are BGRA8 1,093; L16 571; L8 358; A8 30; DXT1 75;
DXT3 32; DXT5 54. There are no DX10, numeric-FourCC/FIC or nonstandard header
variants in this envelope. Reuse C1 texture/font/FPK contracts and C2-TEXTURE;
these header counts do not prove native sampling/blending parity. There are
262 Lua, 173 XML and 9 GGXML identities. The cursorless reference does not
claim a cursor/ANI closure. Exact per-file dimensions are in
`m2-hud-formats.json`.

Fourteen unresolved reference occurrences are listed explicitly, including
five tutorial-only includes, IntrigueHelper/RSD_Utils, optional specialist
art, BC-tagged Blank.dds's missing index and the cached
ExpScen_CivSymbolsWhite256 atlas. An absent include can return an empty list
under C2-LOAD; do not convert every missing reference into a load crash, or
every one into an intentional optional dependency without checking its call
site. No substitute images or blank providers are supplied.

New visible control behavior includes Bar, TextureBar and Meter. C4-PROGRESS
contracts the inspected bounded arithmetic; C4-TEXTBUTTON resolves additional
TextButton XML state setup. Remaining TextButton states, RadioButton and
FlipAnim/SlideAnim/Line/ReplayMap or related hidden-screen behavior must be
checked against existing C2 coverage and the explicit remaining proposals;
XML recognition alone is not conformance. Minimap texture-handle lifetime
and GPU content are a new provider boundary, not a DDS format.

## 5. Providers, events and core boundary

The source ledgers retain 5,143 EXE/provider reference sites and 1,614 event
sites, with member reads separated from calls and lexical enclosure recorded.
They include hidden contexts and later callbacks. `m2-event-sequence.md`
separates known local ordering constraints from the **UNKNOWN engine-fired
total sequence, multiplicities, native cross-context order and payloads**.
In particular, the three EUI panels initialize in SequenceGameInitComplete
callbacks. Notification rebroadcast marks core notifications for a later
update; it is not permission to inject a guessed list synchronously.

`m2-gamecore-calls.json` identifies 1,412 source binding/enum symbols, including
966 registered methods, with 5,619 lexical call sites and 2,523 member-read
sites. Source aliases are conservative; the separate 4,464 receiver-gap sites
include possible control/Lua false positives. The exact executed subset is
UNKNOWN. Do not label all these methods mandatory first-frame calls.

Game, Players, Teams, Map and object bindings come from the **in-process x64
core, CL2**. Their behavior is not reimplemented in client providers. EXE UI
selection and scratch-deal wrappers use the core's object-push bridge;
DB/GameInfo/GameDefines and OptionsManager remain EXE providers. CL1's 340
client-only native interface entries are all retained in
`m2-engine-dll-calls.json`, with measured initial/session counts and bounded
HUD attribution. CL1's initial interval includes the AI remainder, and its
session includes other screens. It cannot establish a HUD-only requirement
set or a one-to-one mapping from C++ calls to Lua bindings.

## 6. Acceptance profile P2 and predeclared regions

Physical client area **3834×2120**, scale **2**, logical viewport **1917×1060**,
windowed, Windows DPI **144 / 150%**, smooth scaling **1**, `en_US`. This reuses
M1's measured P2 profile, not the default 3840×2160 vector viewport. Record the
actual client origin, DPI awareness and owner launcher/config identities;
never change the owner's settings to make a mismatched client pass.

`m2-hud-regions.json` freezes control/template membership before capture.
Rectangles are derived from the expected control tree, C2 layout/stack/clip/
font/scale rules and the captured state. Seal the resulting geometry JSON and
its hash **before** either image is compared. Include image adornments outside
parent bounds, glyph outlines/shadows and active instance children, subject
to actual clipping. Transparent containers do not contribute full-screen
rectangles. The minimap's content is excluded by named control ownership in
this contract, never by looking at an error image. Unresolved geometry or
visibility means NOT READY, not a smaller passing region set.

All declared HUD pixels, including translucent treatments, remain subject to
comparison. Their composited RGB depends on the world behind them. A flat
color cannot establish native RGB parity. MEASURE-C4A-COMPOSITE must supply
either an independently captured world-only plate through a verified,
reversible native UI visibility route, or an authorized HUD-layer reference.
If neither is available, full HUD pixel acceptance remains BLOCKED. Never
use the HUD-bearing reference itself as a background, infer its hidden world
pixels, or delete translucent pixels from the regions. A world-only plate is
a static acceptance input, not a requirement to implement 3D in M2.

Clock/alarm text, blinking end-turn treatments and animation phase are
declared state inputs. EUI Clock=1 in the saved options. Do not mask the clock,
disable it or freeze native time without an approved measurement procedure.
Capture three lossless, cursorless client-area PNGs at least 500 ms apart.
Use the M1 stable-frame requirement where the declared HUD is stable; if an
active treatment changes, report NOT STABLE and resolve phase sampling before
claiming pixel acceptance. Image capture is not permission to advance a turn.

Reuse M1 tolerances without widening:

- Geometry, visibility, ordering, glyph/string content and numeric/provider
  results are exact (existing vector numeric tolerance remains 1e-9).
- Non-text and glyph interiors: maximum absolute error 2/255 per channel.
- Only the predeclared one-physical-pixel glyph-edge AA rim: maximum 16/255,
  per-label RMSE at most 4/255. Declare the rim from glyph geometry before diff.
- No resampling, translation search, blur, font substitution, post-hoc masks,
  region deletion or changing expected values to match an implementation.

## 7. Astra reference procedure — proposal, NOT RUN

This procedure follows M1 A4b's owner-away capture/restore model. It is not
authorization for this ANALYST session to launch anything.

1. Confirm the owner is away and the session is authorized. Record protected
   file hashes, running-game state and the requested P2 profile. Do not
   interrupt an existing game. Use the owner's ordinary launcher route.
2. Select the already identified nine-mod profile through the normal UI;
   record active versions, selected UI set, companions and include order
   where an authorized trace surface exists. A screen capture alone cannot
   supply an event/provider trace. If no approved read-only tracing surface
   exists, leave the corresponding proposal BLOCKED; no binary patch,
   injection, live-process memory read or installed-file edit is implied.
3. Load the exact T128 input without resaving it. Capture loading transitions,
   actual first-frame turn/date and any automatic remainder/popups. Do not
   dismiss a decision or choose a response merely to force a clean HUD.
   Resolve the phase discrepancy before declaring a reference target.
4. Record restored camera, strategic state, active player, no-selection
   queries, game options/EUI options, modal/hover state and animation/clock
   inputs. Use only a verified non-gameplay deselection action if needed;
   record it and confirm no game state changed. No order or End Turn.
5. Record engine event emissions and deliveries with sequence numbers,
   payload arity/types/values, context identity and frame boundary via the
   separately approved mechanism in MEASURE-C4A-EVENTS. Preserve distinctions
   between core→EXE callbacks, queued events and Lua-origin emissions.
6. Resolve the independent compositing plate/layer gate, build and hash the
   declared region geometry from the control tree, then capture the three
   P2 PNGs. Record timestamps and hashes. Do not update the M1 reference bundle.
7. Exit normally without saving. Recheck protected hashes and absence of
   processes started for this capture. Report any drift or popup obstruction.
   Analyst contracts and schema vectors may pass while this remains NOT RUN.

## 8. Delivery and stop conditions

The ordered implementation handoff is `c4b-handoff.md`; new family index is
`m2-contract-families.md`; unresolved gates and provenance are
`c4a-unresolved.md` and `c4a-provenance.md`. Assets remain in the owner's
installation. The JSON documents contain identities, declarations and
callsites, not redistributed game code, art or a substitute gameplay model.

M2 acceptance requires a coherent in-process core, completed eager contexts,
correct event delivery, stable declared state, sealed regions and the P2
comparison. A successful loader, schema validator, a CL1 count match or a
rendered approximation does not establish this acceptance.

## C4u addendum — A5 measurement addendum to §7

Append-only amendment, 17 October 2026, ANALYST 14a. The original §7 proposal
and all preceding rules remain intact. This section records which parts of
that proposal A5 run 6 actually measured on 16 October and refines the phase
target under decision 111. It does **not** turn the whole procedure into PASS.
No new Astra run is authorized by this addendum.

**Provenance: MEASURED** for A5 capture/profile/observer-event facts, independently
read and hashed by C4u. Source: `stand/evidence/a5-m2-reference.json`, SHA-256
`718af946ef5e817d4efcd1cbf2f9d05eab1d85c58f70a80a4397a42d4e800421`.
The retained originals reside under `E:\civ5-a5-20261016\astra\20261016-a5\`;
only hashes, coordinates and analytical descriptions enter `client/spec`.
Full phase timings and limitations are in [c4u-reference-phases.md](c4u-reference-phases.md).
Source-derived control geometry and call chains are **CORPUS/DATA**, not a
new native control-tree measurement; see [c4u-hud-gaps.json](c4u-hud-gaps.json).

### What A5 measured

Two loads of the identified T128 save reached a transient T128 / 800 BC HUD,
then resumed AI processing without End Turn or any gameplay input and stopped
at the first France discussion. The native game **never idled at T128 in
either observed load**. Load 2 provides R1 at 20:54:53.353267–53.632149 UTC,
R1′ processing at 20:54:54.246048–54.509682 and Morocco at
20:54:55.122838–55.383995. France was observed by 20:55:03.536 UTC. Load 1's
first HUD and popup observations were 20:46:58.249 and 20:47:10.696 UTC.
These are capture/observer timestamps, not GPU frame or engine event timings.

The six required reference PNGs are all **R2**, Napoleon the Mighty of France,
FRIENDLY, the Netherlands friendship message and Back. The right civilization
ribbon persists. Source/C5e mapping is LeaderHeadRoot + DiscussionDialog,
speaker 9/state 12; Back maps to the recorded
`1 2 128 diplomacy 0 -1 diplomacy_choice 9 0 -` through UI.RequestLeaveLeader,
without FromUIDiploEvent. A5 did not click it, so this mapping remains
CORPUS/DATA corroborated visually, not a measured native answer trace.

Actual profile: client-only **1914×1051**, desktop 1920×1080, origin (3,26),
DPI 96, effective scale 1, visible English. Logical size is inferred from
client pixels and the verified scale branch, not a captured UIManager query.
The cursorless PrintWindow samples recorded the OS pointer at client
(359,-15); a Coast tooltip in R1′ prevents calling internal hover cleared.
Native scale 1 uses the game's own 1x glyph pages. The C4t 1917×1060 preview
is derived from P2 and is not a native FHD or P2 acceptance oracle.

Top-panel visible numbers match C4t; font/spacing and icon/ribbon differences
remain. C4t's clock already updates; different clock strings are capture-time
state, not proof of a missing feature. R2 small rows below major portraits
are associated with CityStateInstance/MinorStack by source/geometry. Exact
notification IDs/types and which small items belong to SmallStack remain
UNKNOWN; the A5 descriptive label “notifications” does not supply that trace.

### Lossless capture identities

All nine rows are original 1914×1051 PNGs. SHA-256 values were rechecked in
place; no game pixels were copied into git or this specification.

| Phase / original file | SHA-256 |
|---|---|
| R1 `r6-load2-early-1.png` | `e8a15a97a16089c049731d484fdc3828ac6b9f173b032a02ac610818ca95975e` |
| R1′ `r6-load2-early-2.png` | `5b079942a980477706364cc9e753e7b6d58c507f06acac0999a6278163e09bcd` |
| R1′ `r6-load2-early-3.png` | `e3acea72af77b7ea74deb1ac1735cb93b529be395294e26a5d082803c46d3110` |
| R2 `r6-load1-ref-1.png` | `8f1c6d0d0f8e0691a647f08d6367b3b194c4c0970adfa8c4153c3662b7bbe74d` |
| R2 `r6-load1-ref-2.png` | `86e079e862ac10996171347b142e95c97515a597b69fda52e7db3067b9658adb` |
| R2 `r6-load1-ref-3.png` | `275d80a02159a2af3fcb446f6eaf81e457bff85ec8d9729416cb0265b44989bb` |
| R2 `r6-load2-ref-1.png` | `a01fb3d424e0f3b06b9b342e6652a6169bfd4d239dd9db7f424ebbcdad435dd5` |
| R2 `r6-load2-ref-2.png` | `56adfc5f2588ad693826104192f57dcf1aeb33526741971f9b7c833d36b6fd4c` |
| R2 `r6-load2-ref-3.png` | `850c13fdf6f8882fbebec626eb2b1569b5b57c368389eaf5b2f2e4b545af48b8` |

The two R2 triplets are animated; first-to-second differences are 1,134,870
and 1,410,481 pixels of 2,011,614. C4u independently reproduced those counts.
They are full-image changes, not a HUD error score or per-region stability
test. Numbered transition diagnostics decode as JPEG despite `.png` names;
side-by-side panels resample native images. Neither replaces these originals.

### Phase-qualified criterion proposed for subsequent acceptance

Use the **first available R1 for HUD** and the **first available R2 for the
leader overlay**, with R1′ as an explicit processing-state test. Do not wait
for a nonexistent settled T128, suppress AI, edit the save or issue an order
to manufacture it. Retain native phase-dependent treasury, movement, tooltip,
clock and visibility changes. R2 does not certify its hidden TopPanel,
city/unit ribbons, normal action row or minimap.

Existing region IDs/membership remain unchanged. HUD-TRANSIENT-GUARD now has
an explicitly declared R1′/R2 phase baseline through this addendum; an admitted
phase does not waive its state/ownership checks. C5e owns the separate R2
speech/buttons; NotificationPanel continues to own its reparented CivPanel.
Derive and seal actual geometry before future comparison. A5's ten region
results are **INAPPLICABLE with null hashes**, not PASS and not sealed masks.

The §6 tolerances, all translucent pixels, the clock and animation treatment,
and the independent world-only plate or authorized HUD-layer requirement are
unchanged. A5 establishes FHD presence/content and phase facts; it does not
establish full RGB HUD parity. The later owner-planned P2 run must retain its
own profile and three cursorless samples ≥500 ms apart where available. If R1
does not persist for a stable triplet, report that fact and capture its
transition; do not pause processing to satisfy a stability premise.

### What remains UNKNOWN or NOT RUN

| Gate | Status after A5 / next measurement |
|---|---|
| Native P2 HUD/leader comparison | NOT RUN; later authorized 4K capture after the owner's monitor returns |
| Typed active-player, selection, phase/event and popup queue trace | UNKNOWN; approved read-only synchronized trace, including the automatic load remainder |
| Exact visible instance IDs, notifications, runtime source/atlas winners | UNKNOWN; source hashes and pictures alone do not establish native lookup/provider results |
| Internal hover and tooltip timer | UNKNOWN; record engine hover/picking state, not only OS pointer |
| Native glyph pages/bounds, clip/scissor and sealed draw supports | UNKNOWN; source-derived candidates need a qualified runtime control/layout readback |
| Clock/animation phase equivalence | NOT ESTABLISHED; record real time/format/phase without freezing or masking |
| Independent world-only plate/HUD layer | NOT RUN; §6 composite gate remains open |
| M1 runtime regression on a new implementation, complete M2 ledger | NOT RUN by C4u; historical receipts are not a fresh accepted build |
| Back execution, second decision, R129/H130 and M4 save/reload | NOT RUN by A5/C4u; original-control M3/M4 evidence required |
| Minimap/world/leader scene rendering | Stage 3/C6 and stage 4/S-track; not certified by M2 context completion |

The ordered work and exit gates are [c4u-handoff.md](c4u-handoff.md).
No existing vector is changed and no new vector is added by this addendum.
