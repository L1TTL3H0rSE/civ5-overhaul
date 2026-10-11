# C4c — second M2 client contract pass

**Role: ANALYST under decision 14a. C4d receives client/spec only.** This
pass answers all six numbered questions in `c4b-open-questions.md`, its
registration/MapModData preamble, and the named control frontier. It specifies
the EXE side of Lua; CL4 owns the core bridges. No game or engine was run.

The starting point is main `3a458cb1b87d6702f0371c048ef868283adf56a0`, which
contains C4b and C5a. Baseline `host/REPORT.md` C4b section lines 155–329 and
`stand/evidence/c4b-m2.json` describe a **candidate** T128/player0/map166x118
run: 125 in-game contexts attempted, 24 clean, plus one clean ToolTips support
context. Nothing here turns that partial frame into a native reference.

Each normative rule carries CORPUS, DATA, BINARY area identity, or UNKNOWN
with a named proposal. Hashes and scope are in [c4c-provenance.md](c4c-provenance.md)
and [c4c-source-index.json](c4c-source-index.json). The [frontier inventory](c4c-frontier.json)
preserves all 24 collision groups, 47 absent declarations, seven paired-Lua
failures, 12 XML/source failures, and all 256 inline-alignment occurrences.

## 1. Scratch deal, selected objects and the public core frontier

**EXE call/nil semantics resolved; actual bridge/lifetime is CL4.**
[C4-PROVIDERS-05–07](contracts/C4-PROVIDERS.md) refine C4-STATE-01–04:
scratch deal is the current core-pushed Deal; selected unit is nil only on
no-selection/delayed-death routes; selected city is passed through the core
bridge, including its null-to-nil route. Queries read current providers on
each call. IsLoadedGame is not a wrapper-level nil switch. A missing bridge
must remain an integration error, rather than becoming a cold-menu null.

The first recorded call is
`mods/(3a) VP - EUI Compatibility Files/LUA/EUI_core_library.lua:42`, reached
first from InGame/CivilopediaScreen and failing 67 times across the candidate
contexts. Its cascade includes TopPanel, NotificationPanel and UnitPanel.
These counts are DATA from C4b, not 67 independent native API contracts.

The named dependency **CL4-SCRATCH-DEAL** must deliver the real scratch object
and push operation; **CL4-SELECTION** must deliver current selected interfaces
and their valid lifetimes. These are dependency labels for this handoff, not
claims that a particular C ABI has already shipped. Actual values before
load, after attachment and after selection changes remain
**MEASURE-C4C-PHASE**; see [the phase proposal](c4c-unresolved.md).

**CL4-LUA-FRAMEWORK** also remains necessary: connect InitLuaFramework to the
attached root/runtime. RegisterScriptData alone is insufficient. Client-side
LoadNewContext keeps its ordinary success/failure behavior; do not replay the
two old bootstrap failures. **CL4-NOTIFICATIONS** owns genuine population,
rebroadcast/update and callback transport. Passing notification payload
vectors does not supply a producer or a historical notification list.
Provenance: C4-PROVIDERS-10, C4-CORE and C4-EVENT, plus C4b's public ABI frontier.

## 2. Minimap request

**EXE request semantics resolved; producer, lifetime and delivery phase remain
dependencies/UNKNOWN.** At
`mods/(1) Community Patch/Core Files/Overrides/MiniMapPanel.lua:92`, the
actual source uses `UI:RequestMinimapBroadcast()` (colon). The native wrapper
accepts this form, returns zero results and packages the EXE's cached
metadata; it does not directly call the core or allocate a new texture.
See C4-PROVIDERS-08 and C4-MINIMAP-09.

**CL4-MINIMAP** supplies the real map/world resource and cache publication
boundary. The client must not interpret the request as permission to create
an arbitrary handle, replay guessed dimensions or deliver a synchronous
event before metadata exists. Cold cache contents and request-to-event timing
remain **MEASURE-C4C-PHASE / MEASURE-C4A-MINIMAP**. The one recorded failure
at this line is not proof that the first request created the native resource.

## 3. DoAutoSize, activated mods and random seeds

**Resolved for the reached call groups**, with the explicit limits below.

| C4b callsite | Contract | Result and implementation consequence |
|---|---|---|
| `game/Assets/UI/InGame/TaskList.lua:50` (also :44) | C4-AUTOSIZE-01–03 | Grid self only; zero results. Recompute direct inside-child extents including offsets and hidden children, then add twice padding. TaskStack is calculated first. The family includes the exact TaskList child formula. Do not implement it as a visible-child bounding box or generalize to GridButton. |
| `mods/(1) Community Patch/Core Files/VPUI/VPUI_common.lua:12` | C4-PROVIDERS-01/02 | One dense array of fresh `{ID=string, Version=integer}` row tables from Activated=1. Preserve database row order; no ORDER BY. Empty query success and preparation failure have different return arity. |
| `game/Assets/UI/InGame/DebugMenu.lua:8` | C4-PROVIDERS-03 | One integer from the current PreGame syncRandomSeed; no random draw/advance or network event. |
| `game/Assets/UI/InGame/DebugMenu.lua:9`, adjacent next call | C4-PROVIDERS-04 | Same contract for the separate PreGame mapRandomSeed. This narrow adjacent rule avoids moving the same context to an immediately identical unknown. |

DoAutoSize and both seed reads have no game-state algorithm of their own.
The seed provider still needs CL4's valid PreGame interface; a missing core
interface is not a documented zero seed. Concrete phase values and high-bit
integer conversion are retained as UNKNOWN. Activated flags must come from
the session's explicit registry state, never inferred from Enabled or silently
written into the owner's persisted database.

## 4. Source/XML construction and import registration

**Declaration-only XML and the import collision/missing-row algorithms are
resolved. Shared Common-index construction is resolved conditionally; actual
session activation/precedence and all 24 concrete collision winners remain
UNKNOWN.** See [C4-SOURCES](contracts/C4-SOURCES.md).

The 12 XML/source failures separate into four declaration-only files, four
Shared/UI context attempts, and four different-byte XML winner failures.
The four identical 38-byte EUI definitions are successful empty definitions;
retain the context and independently select/run paired Lua. Never repair the
installed XML or fall through to its base version. This closes precisely
C2-DEFAULTS-07's reached rootless case.

Shared/UI is reachable through a package's Common recursive index even without
a UISkin. The rule is package-scoped, with native exclusion filters. ConfirmKick
is physically under `Shared/UI/InGame/Popups`; ChangeSmtpPassword is under
`Shared/UI/FrontEnd/Multiplayer`. C4b's latter requested path omits Multiplayer;
basename lookup under C2-LOAD-10 makes that path discrepancy compatible once
the proper mount is eligible. Do not add a guessed global DLC search. The
actual enable/rank/override trace remains **MEASURE-C4C-SHARED**.

The seven contexts whose XML exists but Lua is unselected are:

| Context | Unresolved Lua basename |
|---|---|
| InGame/WorldView | WorldView.lua |
| InGame/WorldView/InfoCorner/GPList | GPList.lua |
| InGame/EconomicOverview/EconomicGeneralInfo | EconomicGeneralInfo.lua |
| InGame/DiploOverview/GlobalPanel | DiploGlobalRelationships.lua |
| InGame/EndGameMenu/EndGameDemographics | Demographics.lua |
| InGame/Demographics | Demographics.lua |
| InGame/LeagueOverviewPopup | LeagueOverview.lua |

Every row retains CP/VP candidates with distinct hashes in the inventory.
There is no new rule allowing these companions to be omitted. The four XML
collision failures are DeclareWarPopup, HappinessInfo, EspionageOverview and
CultureOverview. Their physical winners require the same source-order trace.

For **each** of the 24 collision groups, the conditional answer is: the last
successfully registered existing evaluated path in the native import-query
sequence wins that basename within the Modding mount. Same bytes receive no
special treatment. For **each** of the 47 missing declarations, the answer is:
if the captured evaluated path is likewise absent, skip that row, retain any
earlier entry and continue. All 47 paths were checked read-only and remain
absent; that does not establish the native session's evaluated paths. The
native query has no ORDER BY. **MEASURE-C4A-SOURCES stays open** for those
concrete rows/order and include enumeration. Each inventory entry names its
rule and remaining unknown, rather than replacing the list with a count.

## 5. Meter and GoldenAgeString draws

**Meter construction, source-window geometry and submission order are
resolved; radial raster/pipeline remains UNKNOWN.** C4-WIDGETS-12–15 add
static detail to C4-PROGRESS-11: two half-width windows, independent percent
angles, separate shadow submissions, and an odd-width distinction between
foreground and shadow source offsets. The native attribute is ShadowAlpha;
MPTurnPanel's ShadowColor does not supply the shadow's color/alpha. These
facts do not identify the complete bound GPU shader and compositing state.

The exact inputs are
`game/Assets/UI/InGame/WorldView/MPTurnPanel.xml:29–30`, IDs EndTurnTimeMeter
and EndTurnTimeMeter_TurnEnded, Size100x100, HasShadow=1, Color=White.255,
ShadowColor="0,0,0,100", with TimerMeter and TimerMeter_TurnEnded textures.
The two controls fail in each of C4b's three render attempts: six diagnostics.
**MEASURE-C4C-METER** gives A6 the requested draw/resource/shader observations.

**Missing named style behavior is resolved.** C4-GLYPHS-01 selects style zero
when a valid font lacks the requested named style. More specifically,
GoldenAgeString at TopPanel.xml:84 inherits TwCenMT16/Base, while its inline
icon uses a dedicated glyph path that does not demand Base from FontIcons.
C4-GLYPHS-02–05 describe that path. The three candidate missing-Base render
failures should not be preserved as native errors. TextButton state/layer
transitions and final pixels still need **MEASURE-C4C-TEXTBUTTON**.

## 6. Other reached framework diagnostics

| Exact C4b input | Answer class and rule | Remaining limit |
|---|---|---|
| NotificationPanel.xml:329, Instance Name="", one Container root | Resolved: C4-SOURCES-06; empty name is present and registers a template | Does not generalize arbitrary malformed/multiple-root recovery |
| UnitPanel.xml:69, Container Size="15;1" | Resolved parsed pair (15,15), C4-SOURCES-07 | Not (15,1); no installed-source edit |
| LeagueProjectPopup.xml:46, ProjectInfoLabel Size="385" | Resolved parsed pair (385,385), C4-SOURCES-07 | Label text measurement may subsequently replace size |
| Two FlipAnim diagnostics, UnitPanel:29 and CityView:255 | Resolved construction and explicit frame crop, C4-WIDGETS-01–03 | Phase, pause/loop cadence and native first frame: MEASURE-C4C-FLIP |
| 35 RadioButton diagnostics | Resolved group scoping and programmatic checked/peer-callback operation, C4-WIDGETS-05/06 | Raw input, reentrant callbacks, state pixels: MEASURE-C4C-RADIO |
| 18 HideOnMouseOver groups in SocialPolicyPopup | Resolved structural construction, C4-WIDGETS-07 | Hover transitions/order: MEASURE-C4C-HOVER |
| ReligionMap ReplayMap, ReligionOverview.xml:334; Lua:142,866,905 | Resolved resource/state boundary and argument positions, C4-WIDGETS-09/10 | Color sentinel, returned stack values, raster: MEASURE-C4C-REPLAY |
| 256 inline-alignment occurrences / 85 context-ID keys | Resolved common icon quad/advance/baseline composition, C4-GLYPHS-02–04 | Verify every occurrence's actual font/mapping/line layout; rich wrapping/truncation and pixels stay measured |

The full declaration attributes and candidate text/font/visibility/rectangles
are retained in the inventory. Candidate rectangles are explicitly **not**
expected native geometry. Empty control IDs can be ambiguous; match source
declaration position as well as context before claiming coverage.

## MapModData guard identity

**Resolved for two in-game contexts exposed to the same cached GameCore
environment without rebinding.** C4-ENV-01/02 establishes shared table identity
through a shallow environment copy, including nested guard-table identity.
Field mutations are shared; rebinding one context's global name is local.
This supports the narrow identity used by C4b but does not validate its entire
attachment. InitLuaFramework connection remains CL4's job. Cross-load reset,
FrontEnd contexts, _G/LuaTypes and userdata/GC remain **MEASURE-C4C-ENV**.

## Vectors and implementation boundary

| New family | Vectors | Scope |
|---|---:|---|
| C4-PROVIDERS | 24 | At least three each for activated mods, sync seed, map seed, deal, unit, city and minimap request |
| C4-SOURCES | 32 | Registration, missing rows, rootless/paired XML, empty template, pair parsing and conditional Common indexing |
| C4-AUTOSIZE | 15 | Grid arithmetic, exact TaskList child inputs and arity |
| C4-GLYPHS | 15 | Style lookup and supplied icon metrics/line pens |
| C4-WIDGETS | 40 | Flip frames, Radio setters, structural hover group, Replay input boundary and Meter submission |
| C4-ENV | 6 | Shared table/guard identity and local rebinding |

All 947 existing default-suite vectors remain byte-identical. Additive
registration brings the default suite to 48 families/1079 vectors. The 3d
suite remains eight families/303 vectors. Validator/self-test success checks
schema and references only; it is not execution of these contracts in C4d,
native repeatability, visual coverage or conformance.

New vectors use physical viewport 3834x2120, scale2, and explicit synthetic
provider/geometry inputs unless identified as corpus data. Supporting assets
remain within the existing M2 asset manifest; additional source identities
are in the new C4c index. No UNKNOWN rule is a passing vector. The ordered
next pass is [c4d-handoff.md](c4d-handoff.md); every remaining probe and its
required evidence is in [c4c-unresolved.md](c4c-unresolved.md).
