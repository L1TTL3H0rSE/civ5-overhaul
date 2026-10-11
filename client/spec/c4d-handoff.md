# C4d — ordered second M2 implementation pass

C4c is the **ANALYST under 14a**. C4d receives **client/spec only**, including
the new rules, vectors and source identities. Do not read the analyst's
Ghidra project, disassembly, private notes, extracted routines or Firaxis
binaries. Confirm this boundary in C4d's status. CL4 supplies the engine
bridges; the labels below describe required behavior, not a proposed ABI.

Read [c4c-contract.md](c4c-contract.md), the six new families, the appended
C4c addenda and [c4c-unresolved.md](c4c-unresolved.md). Existing M2 scope,
draw ownership and Astra acceptance gates still apply. All original rules
and vectors remain present. Apply each refinement only in its stated domain.

## Ordered work and the exact frontier it can remove

The following counts refer to C4b's retained candidate run, not expected
counts in C4d. Removing an earlier failure can expose more contexts/calls.
The source aliases and full context identities are in
[c4c-frontier.json](c4c-frontier.json).

| Order | Implement/consume | C4b frontier and source | What becomes testable; what still blocks |
|---|---|---|---|
| 1 | Keep a qualified source registry; implement C4-SOURCES-01–07 and conditional -10/11 | 12 XML/source failures, seven unselected Lua companions; rootless EUI hash `86e0a4d4…` | Four empty XML definitions succeed; empty Instance registers; both malformed pairs parse. Collision algorithms can be tested with supplied rows. Concrete winners and Shared activation still require source evidence, below. |
| 2 | C4-PROVIDERS-01–04 and C4-AUTOSIZE-01–03 | `VPUI_common.lua:12`, `DebugMenu.lua:8` (next :9), `TaskList.lua:50` (also :44); one diagnostic each for the three reached APIs | Fresh activated-mod rows, current PreGame seed reads and Grid arithmetic have isolated vectors. Obtain valid PreGame from CL4; do not substitute zero. Preserve session Activated flags and the owner's persisted DB. |
| 3 | C4-ENV-01/02 with **CL4-LUA-FRAMEWORK** | Shared EUI/VPUI guards; `EUI_utilities.lua:7–15`, `EUI_core_library.lua:1`; C4b public ABI preamble | One cached GameCore generation shares MapModData references. Execute original includes and attach InitLuaFramework to the real runtime/root. Existence of a guard table does not prove bootstrap completion. |
| 4 | C4-PROVIDERS-05–07 with **CL4-SCRATCH-DEAL** and **CL4-SELECTION** | 67 GetScratchDeal failures starting `InGame/CivilopediaScreen`, `EUI_core_library.lua:42`; downstream TopPanel/NotificationPanel/UnitPanel initialization | Forward real Deal/Unit/City pushes and valid null selection. Exercise no-selection, live selection and delayed-death unit cases. Missing provider/bridge remains a failure; loaded=false is not a nil shortcut. |
| 5 | C4-PROVIDERS-08 with **CL4-MINIMAP**, **CL4-NOTIFICATIONS** and lifecycle attachment | `MiniMapPanel.lua:92`; one colon-form request; absent real notification population and scheduled HUD updates | Accept colon/dot request, zero results, use actual EXE-side metadata cache. CL4 supplies producer/lifetime and callback transport. Event delivery phase/order is an independent gate, not a vector-derived schedule. |
| 6 | C4-GLYPHS-01–05 and C4-WIDGETS bounded rules | Nine render failures: two MPTurnPanel Meters plus TopPanel GoldenAgeString, each in three attempts; 256 inline occurrences, two FlipAnim, 35 RadioButton, 18 hover groups, one ReplayMap | Missing named style ceases to be a native error; icon geometry, explicit Flip frames, Radio setters and structural hover groups have contracts. Meter raster, TextButton states, Flip timing, hover transitions and Replay raster/returns remain UNKNOWN. |
| 7 | Re-run the unchanged corpus and produce the new frontier | All 125 attempted in-game contexts plus ToolTips; two deferred contexts; addins/bootstrap/lifecycle work not run by C4b | Report actual per-context XML selection, Lua selection/completion, diagnostics, callbacks, first draw and deferred reasons. A Lua return is insufficient for clean-context status. |
| 8 | Consume independent A5/A6 evidence, then compare | T128/T129 phase, expected regions, source order, minimap/world compositing and state pixels | Separate execution, repeatability, coverage and native conformance. A stable own frame or schema PASS does not close the independent native gate. |

Step 1 and the bounded parts of steps 2/6 can progress before CL4. Actual
loaded provider execution in steps 3–5 must use CL4's delivered interface
contract and lifetime rules. Do not make a local bridge design to advance
this list.

## Source selection checklist

The 12 retained XML failures are individually identified by ledger ordinal:

| Class | Ordinals and context suffixes | C4d action |
|---|---|---|
| Declaration-only XML | 13 PlotHelpText; 30 TechPopup; 32 DiploList; 90 ProductionPopup | C4-SOURCES-04/05; retain context and independently select paired Lua |
| Shared/UI | 18 NotificationPanel/ConfirmKick; 22 MPList/ConfirmKick; 40 StagingRoom/ChangeSmtpPassword; 42 StagingRoom/ConfirmKick | Qualified Common package index under -10/11; record its eligibility, ordering and override inputs; retain MEASURE-C4C-SHARED |
| XML collision winner | 47 DeclareWarPopup; 69 HappinessInfo; 84 EspionageOverview; 95 CultureOverview | Apply -01–03 only to qualified native evaluated rows; no mod-name/version sort |

The seven paired-Lua failures are WorldView (9), GPList (28), EconomicGeneralInfo
(68), GlobalPanel/DiploGlobalRelationships (73), EndGameDemographics (78),
Demographics (79), and LeagueOverviewPopup/LeagueOverview (91). Their XML
success does not authorize skipping Lua. All candidates/hashes remain in
the inventory. The same source trace must decide the other collision groups,
including imported utility and map-script names even when no current HUD
context loads them.

For all **24** different-byte names, last successful existing import in the
supplied query sequence wins within that mount. For all **47** absent
descriptor paths, native skip/continue is conditional on that being the
actual evaluated query path. Missing does not erase an earlier entry.
MEASURE-C4A-SOURCES still owns the concrete query rows, sequence, active
mount order and include enumeration. Keep both algorithm-test results and
unqualified session inputs visible.

Specific construction corrections:

- NotificationPanel.xml:329 has `Instance Name=""` with one Container root:
  C4-SOURCES-06, not missing Name or multiple roots.
- UnitPanel.xml:69 `Size="15;1"` parses as (15,15).
- LeagueProjectPopup.xml:46 `Size="385"` parses as (385,385); the Label may
  subsequently measure differently. These are parsing expectations, not
  final screen rectangles.

## CL4 dependencies to receive explicitly

| Handoff label | Required result from CL4 | Client-side boundary |
|---|---|---|
| CL4-SCRATCH-DEAL | Current scratch Deal push/access, ownership and invalidation | C4-PROVIDERS-05; one real binding or legitimate core null, never a substitute deal table |
| CL4-SELECTION | Current selected unit/city, delayed-death observation, push/lifetime | -06/07; keep selected-unit-ID behavior separate |
| CL4-PREGAME | Valid PreGame sync/map seed reads and temporary-interface lifetime | -03/04; no RNG draw and no zero-on-unavailable fallback |
| CL4-LUA-FRAMEWORK | InitLuaFramework tied to the same attached Lua runtime/root, bootstrap callback route and shutdown order | C4-ENV, C4-CORE; original LoadNewContext error behavior; no replay of two historical failures |
| CL4-NOTIFICATIONS | Real population/rebroadcast/update and core-to-client callback transport/lifetimes | Existing C4-EVENT payload contract; no synthetic historical list |
| CL4-MINIMAP | Actual map resource/metadata production, publication and invalidation | C4-PROVIDERS-08 and C4-MINIMAP-09; cached request semantics alone supply no resource |

These are named dependencies only. Their availability was not verified by
C4c against the concurrent CL4 branch. No completion/ABI claim is made on
CL4's behalf. Before/after-load values and native emission ordering stay in
the phase proposal even after a bridge is delivered.

## Validation and acceptance reporting

The default contract corpus is **947 original + 132 new = 1079 vectors** in
48 families. The separate 3d suite remains 303 in eight families. Schema and
reference checks, including self-tests, are C4c's documentary validation;
C4d must report actual outcomes for its implemented operations. Do not turn
an UNKNOWN into an unconditional expected PASS or count a supplied native
input as independently observed.

Retain M1's existing 707-vector implementation checkpoint and its own-frame
comparison under C4d's brief. New families contain computational/provider
tests, not a target context count. C4b's two deferred rows are
InGame/EndGameMenu/EndGameReplay (77) and InGame/GameMenu/TouchControlsMenu (110).
The 22 addin entrypoints, initial EndTurn dirty work, scheduled TopPanel/ribbon
updates and real notification producers require their own actual execution
records; none is certified by the 24 previously clean contexts.

For inline icons, preserve all 256 occurrence dispositions, matching anonymous
controls by context and source position. For the four lesser control types,
separate constructor/state tests from input/timing/pixel acceptance. For Meter
and TextButton, consume the exact A6 requests in c4c-unresolved.md. An absent
draw is NOT RUN, not evidence of zero coverage.

C4d's final handoff should list each removed/remaining original diagnostic,
newly exposed calls, actual source identities, CL4 dependencies used, vector
outcomes and the still-open independent gates. Keep the world/map ownership
boundary and predeclared HUD regions; do not hide mismatches by changing masks,
fonts, percent values, alpha or the installed corpus.
