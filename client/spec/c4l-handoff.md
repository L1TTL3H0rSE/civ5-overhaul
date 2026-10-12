# C4l handoff — the 32 remaining M2 contexts

**STATUS: PARTIAL. ANALYST under decision 14a; implementers receive `client/spec` only.**
The contract delivery is complete: [main contract](c4l-contract.md), eight
new families, **54 rules (46 resolved, eight UNKNOWN)** and **222 new vectors**.
The correction is **DONE**: DATA input `UnderConstruction` exports Lua
`StateName = "Under Construction"`. Both conflicting old vector bodies remain
unchanged and are explicitly superseded by [new vectors](c4l-supersessions.json).

**22 of 32 contexts have a bounded contract for their recorded cause or a
source-owned deferred disposition.** This count includes two hidden
DeferLoad children whose correct ordinary state remains NOT RUN. It is not
a prediction of 115/125 completed contexts: world data, actual activation,
engine/session providers and later errors can still matter after the first
boundary. All 32 rows below retain their expected outcome and remaining
conditions. The machine-readable companion is
[c4l-context-outcomes.json](c4l-context-outcomes.json).

C4i's historical result remains **93/125** complete contexts, **22/22** addins
executed with **19** root chunks complete, and **1607 PASS / 2 FAIL / 231 NOT
RUN** of 1840 historical C4 vectors. C4l ran no client/game/engine and claims
no new lifecycle, behavior-adapter, native-camera or owner-pixel PASS.

## Implementation order and ownership

| Priority / cause | Contract result | Required implementation connection |
|---|---|---|
| 1. C4i-RICH-TEXT — 5/5 recorded causes | [C4-RICHTEXT](contracts/c4l-richtext.md): bracket grammar, missing tokens/icons, colors, escaped bracket, bitmap runs, wrap/truncate and GetText. [Font DATA](c4l-font-icons.json): 224 mappings, four textures, 244 colors. | Apply the shared text path to selected controls. Bind actual font metrics/resources; do not fix the owner's misspelled token or create implicit hyperlink hit targets. MEASURE-C4C-INLINE retains native resource/pixel qualification. |
| 2. CL-C4G-WORLD-C6 — 5/6 recorded causes | [C4-WORLDHUD](contracts/c4l-world.md): yield payload/unused radius, strategic mouse delivery, predicate, anchors, water storage and supplied-basis height arithmetic. | Use the same C6 camera/picker/renderer state as the map. CityBannerManager's actual loaded world basis/terrain provider is still UNKNOWN; grid-derived anchors can use the qualified composed C6 projection without mislabelling an invented native world tuple. 3D projection remains separate. |
| 3. CL-C4G-GAMECORE-SURFACE — 2/2 contracts | [C4-GAMEEVENTS](contracts/c4l-gameevents.md): dynamic names, context-local wrappers/shared bus, Add/Remove/Count, protected errors and exact aggregations/native handled/seed behavior. | UI/runtime owns the adapter. CL owns real synchronous emission and decisions through **ICvEngineScriptSystem1 CallHook, CallTestAll, CallTestAny and both CallAccumulator overloads**, typed arguments and shared script-state lifetime. A client-only namespace or queued event replay cannot implement that dependency. |
| SP wait/kick — 2/2 | [C4-SPSESSION](contracts/c4l-session.md): reset state and eligible-participant predicate. | Initialize an explicit real SP session service; return false from qualified state, not from a universal bool fallback. |
| Receiver mapping — 2/2 | [C4-RECEIVERS](contracts/c4l-receivers.md): BoxButton→ColorBoxButtonControl→ButtonControlBase and visible CTypeName metatable. | Map the actual selected XML instance handles; preserve environment guards and receiver checks. |
| Include second pass — 2/2 | [C4-LIFECYCLE](contracts/c4l-lifecycle.md), [complete secondary DATA](c4l-include-index.json): same registered Modding index, 260 paths, query-derived bucket ties; complete matches are GenericPopup 21 and TutorialInclude 2. | Keep both enumeration passes and repeated imported paths. Tutorial includes run Expansion2 then Expansion1; matched path and VFS-opened source remain distinct. Do not replace the entire secondary index with an empty index because these two patterns have empty suffixes. |
| Deferred children — 2/2 dispositions | [C4-LIFECYCLE](contracts/c4l-lifecycle.md): real Replay/Touch Help show paths. | Preserve ordinary NOT RUN; exercise the real eligible actions later and count activated descendants separately. |
| Owner selection remainder — 2/2 | [C4-UNITICONS](contracts/c4l-uniticons.md), [unit DATA](c4l-unit-art.json): no-era lookup, NULL index defaults and independent atlas pairs for types 0/83. | Keep real owner identity even though these DATA rows make the returned icon pairs invariant across their available culture candidates. |
| PreGame remainder — 0/1 full row | Loaded victory-vector lookup is specified in C4-SPSESSION-03. | Supply shared loaded ICvPreGame1 state and the separate whitespace-prefixed upper locale modifier. |
| CL localization/float — 0/7; ArtInfo mode — 0/1 | Exact recorded dependencies preserved in the [unresolved ledger](c4l-unresolved.md). | Consume qualified CL work by exact bundle/call. Do not substitute C4j's explicit 1/1 art test profile for the native loaded graphics mode. |

## Every remaining context

Names below omit the common `InGame/` prefix except the root. IDs are C4i's
fixed context IDs, not new sequence numbers. “Covered recorded cause” is the
definition above; all C4l executions are NOT RUN.

| ID | Context | Contract coverage | Expected after implementation; remaining boundary |
|---:|---|---|---|
| 0 | InGame | Covered recorded cause; C4-SPSESSION-02 | Initialize the explicit SP session and its reset kicked flags; IsPlayerKicked(0) returns false from that state. **Still required:** Supply session lifetime/reset state; later networking transitions remain separate. |
| 1 | CivilopediaScreen | Covered recorded cause; C4-RICHTEXT-01/02/08 | SetText consumes complete TAB/STYLE/unknown label tokens without glyphs, preserves stored text, and no longer rejects this Civilopedia token. **Still required:** Bind the actual selected bitmap font; verify the unchanged source and native pixels later. |
| 2 | YieldIconManager | Covered recorded cause; C4-WORLDHUD-01/02 | Deliver mode/radius/grid vector to the selected YieldIconManager; allow non-AREA modes whose listeners ignore the unspecified radius. **Still required:** Grid-derived world anchors still need qualified world data; do not assert radius=0 outside mode 8. |
| 3 | PlotHelpManager | Covered recorded cause; C4-WORLDHUD-03; C6-PICK | Use the shared C6 picker in the enabled strategic branch; store narrowed grid coordinates before mouse-over-hex delivery, including rejected raw winners. **Still required:** Use actual renderer-local cursor/camera state; physical input quantization and 3D picking remain unmeasured. |
| 6 | UnitFlagManager | Covered recorded cause; C4-WORLDHUD-04/05/06/07 | InStrategicView reads the real C6 mode and source-owned flag visibility proceeds. Grid/Z-offset anchors compose with the C6 projection when world calibration is supplied. **Still required:** The next reached GridToWorld call still needs the world tuple provider; this row closes its recorded strategic-predicate failure only. |
| 7 | CityBannerManager | PARTIAL / dependency; C4-WORLDHUD-04/05/09/11 | Implement the supplied-basis world transform, height lookup and strategic anchor projection; keep the loaded native tuple unavailable until its basis/terrain state is qualified. **Still required:** UNKNOWN MEASURE-C4L-WORLD-BASIS, A6-C6C-BASE/CAMERA. A zero tuple is only the no-map branch. |
| 14 | WorldView/MiniMapPanel | Covered recorded cause; C4-WORLDHUD-06; C6 renderer | InStrategicView reads the loaded C6 renderer mode and no longer treats the loaded view as absent. **Still required:** The live minimap texture/cache and its existing provider qualification remain required if reached. |
| 15 | WorldView/ActionInfoPanel | Covered recorded cause; C4-SPSESSION-01 | An explicitly initialized SP session with one eligible participant returns false for WaitingForRemotePlayers, including a start-wait request. **Still required:** Preserve the separate T129 OneBounce/ScrollAnim and turn-state qualifications; no animation fix or new runtime result is claimed. |
| 16 | WorldView/ActionInfoPanel/NotificationPanel | Covered recorded cause; C4-GAMEEVENTS-01 through 10 | PlayerDoTurn.Add reaches a context-local wrapper on the shared dynamic bus; the actual core hook enters that same runtime synchronously. **Still required:** Implement CL-C4G-GAMECORE-SURFACE / ICvEngineScriptSystem1, not a queued replay or disconnected UI-only table. |
| 19 | WorldView/UnitPanel | Covered recorded cause; C4-UNITICONS-01 through 04 | For owner 0, unit type 83 resolves portrait (3,UNIT_ATLAS_1) and flag (3,UNIT_FLAG_ATLAS) in the identified DATA, after the no-era owner-art lookup. **Still required:** Keep the real owner/session identity; broader era/invalid-owner art is outside this rule. |
| 20 | WorldView/MPList | Covered recorded cause; C4-RECEIVERS-01/03 | Base-XML BoxButton instance handles are ColorBoxButtonControl and inherit ButtonControlBase.RegisterCallback for selected CP MPList Lua. **Still required:** Keep the selected XML/Lua pairing and concrete receiver checks. |
| 28 | WorldView/InfoCorner/TechPanel | PARTIAL / dependency; CL-C4G-LOCALIZATION; MEASURE-C4G-LOCALE | After CL supplies qualified installed-language textkey behavior, TechPanel can pass its recorded Locale.Lookup boundary. **Still required:** UNKNOWN textkey grammar/provider and selected-language evidence; C4l does not supply a generic replacement. |
| 30 | WorldView/DiploCorner | Covered recorded cause; C4-GAMEEVENTS-01 through 10 | DiploCorner registers PlayerDoTurn on the shared named bus and receives the synchronous real engine hook with the specified aggregation/error rules. **Still required:** Same retained CL-C4G-GAMECORE-SURFACE / ICvEngineScriptSystem1 dependency as context 16. |
| 35 | WorldView/Tutorial | Covered recorded cause; C4-LIFECYCLE-01/03/04/06/07 | Tutorial_MainGame all-match TutorialInclude[%w_]+.lua returns/executes Expansion2 then Expansion1. The verified Modding second pass adds no matching path. **Still required:** This qualifies source order for ordinary owner-nine-active, not successful chunk execution or separately mounted tutorial scenarios. |
| 37 | TechTree | Covered recorded cause; C4-UNITICONS-01 through 04 | For owner 0, unit type 0 resolves portrait (0,UNIT_ATLAS_1) and flag (0,UNIT_FLAG_ATLAS); cultural art rows with SQL-null icon indices fall back to Units. **Still required:** Use the actual owner suffix; supplied Austria/Rome examples are not a claim about player 0 civilization. |
| 44 | GenericPopup | Covered recorded cause; C4-LIFECYCLE-01/03/04/06/07 | GenericPopup has 21 complete matches in the existing C4j order. Process the full second pass, whose matched suffix is empty for this pattern. **Still required:** Reopen each matched path through the qualified VFS rule; retain repeated opened winners and all side effects. Execution remains NOT RUN. |
| 46 | DeclareWarPopup | Covered recorded cause; C4-RICHTEXT-01 through 08 | Mixed bitmap runs use qualified wrap/truncation geometry. Missing ICON_RES_ALUMINNUM consumes no glyph; do not edit the selected XML typo. **Still required:** Bind native-selected font/texture/tint state and verify pixels later; the typo is not remapped to ALUMINUM. |
| 49 | NotificationLogPopup | Covered recorded cause; C4-RECEIVERS-02/03 | CPK control inspection receives an inspectable native-control metatable and its CTypeName, so it does not index a boolean lock. **Still required:** Do not relax C2 global/environment protections or apply this rule to event wrappers. |
| 67 | EconomicOverview/EconomicGeneralInfo | PARTIAL / dependency; CL-C4G-LOCALIZATION; MEASURE-C4G-LOCALE | With a qualified ToNumber provider, EconomicGeneralInfo formats #,##0.00 in the installed language. **Still required:** UNKNOWN formatting grammar, rounding and locale symbols; CL contract/implementation evidence is still needed. |
| 71 | DiploOverview/RelationsPanel | PARTIAL / dependency; C4-RICHTEXT; CL-C4G-LOCALIZATION; C4i-DLC04-PAK-MOUNT | C4l removes the bounded mixed-inline uncertainty only. RelationsPanel still needs textkey/positional-argument handling and a qualified CivSymbolsColor32_DLC_04.dds mount. **Still required:** UNKNOWN missing positional argument 2; textkey; PAK registration/container selection. An installed DenmarkTextures payload alone is insufficient. |
| 73 | MilitaryOverview | Covered recorded cause; C4-RICHTEXT-01/08 | The ordinary text label consumes LINK=CONCEPT_MOVEMENT and ENDLINK without glyphs or creating link hit targets; GetText retains the literal markup. **Still required:** This is not a hyperlink-control contract; qualify selected label geometry/pixels separately. |
| 76 | EndGameMenu/EndGameReplay | Covered recorded cause; C4-LIFECYCLE-02/05 | Ordinary hidden DeferLoad remains NOT RUN. A valid ReplayButton/OnReplay show request constructs and initializes EndGameReplay once per live generation. **Still required:** Reach the real replay prerequisites later; activated child execution and descendants are NOT RUN. Do not force eager construction to increase coverage. |
| 77 | EndGameMenu/EndGameDemographics | PARTIAL / dependency; CL-C4G-LOCALIZATION; MEASURE-C4G-LOCALE | With the qualified installed-language ToNumber provider, EndGameDemographics passes #,###,###,### at the selected Demographics.lua line. **Still required:** UNKNOWN same formatting dependency as context 78; do not parse or round with an invented generic grammar. |
| 78 | Demographics | PARTIAL / dependency; CL-C4G-LOCALIZATION; MEASURE-C4G-LOCALE | With the qualified installed-language ToNumber provider, Demographics passes #,###,###,###. **Still required:** UNKNOWN shared formatting provider; retain separate context execution coverage. |
| 85 | ReligionOverview | Covered recorded cause; C4-RICHTEXT-01 through 08 | ReligionOverview uses one bitmap pen across text, icon and color runs, with native word-equality and atomic truncation rules. **Still required:** Native-selected resources and pixels remain MEASURE-C4C-INLINE. |
| 95 | CultureOverview | PARTIAL / dependency; CL6-LOCALIZATION-FLOAT | The exact City.GetYieldRateTooltip(6) call must reach a qualified float-localization provider and return a real tooltip without the pinned-CL6 terminating path. **Still required:** UNKNOWN/CL7 dependency; retain C4i containment until a new exact bundle/call is qualified. No host code changed here. |
| 102 | LeagueSplash | Covered recorded cause; C4-RICHTEXT-01 through 08 | LeagueSplash no longer rejects bounded mixed text/icon wrapping/truncation; preserve glyph-specific advances and main-font line metrics. **Still required:** Native-selected resources, clipping/tint and pixels remain unverified. |
| 103 | TopPanel | PARTIAL / dependency; CL-C4G-LOCALIZATION; MEASURE-C4G-LOCALE | After qualified ToNumber #,##0 behavior is supplied, TopPanel can fill its failed numeric controls. **Still required:** UNKNOWN localization transform; the already qualified turn-date getter does not fill failed controls by itself. |
| 104 | GameMenu | PARTIAL / dependency; C4-SPSESSION-03; CL-C4G-PREGAME; CL-C4G-LOCALIZATION | PreGame.IsVictory uses the shared loaded victory vector with the public nonnegative-index bounds. GameMenu also needs the whitespace-prefixed upper localization modifier. **Still required:** UNKNOWN loaded victory-vector provider/identity and remaining locale modifier; the context is not counted covered by the getter rule alone. |
| 110 | GameMenu/TouchControlsMenu | Covered recorded cause; C4-LIFECYCLE-02/05 | Ordinary hidden DeferLoad remains NOT RUN. In an eligible touch session, the source-owned Touch Help action shows and initializes TouchControlsMenu once. **Still required:** Desktop non-touch does not expose the action. Activated execution/descendants remain NOT RUN; do not synthesize a touch session silently. |
| 118 | DebugMenu/DebugMode_Panel | PARTIAL / dependency; C4-ARTLABELS; C4-ARTREG; CL6-02; MEASURE-C4J-ART-MODE | Apply corrected Under Construction output while retaining the loaded ordered ArtInfo provider requirement. **Still required:** UNKNOWN actual scale/count mode and refresh timing. C4j normal 1/1 DATA is an explicit test profile, not the owner native setting. |
| 120 | DebugMenu/Terrain_Panel | Covered recorded cause; C4-WORLDHUD-06 | Water_SetFlowParameters stores the three converted parameters and safely takes the established no-resource branch when C6 explicitly has no water resource. **Still required:** Bind actual resource presence/absence; unknown presence cannot be represented as absent, and the loaded view cannot use the no-view fallback. |

## Applying the correction

[c4l-art-labels.json](c4l-art-labels.json) changes exactly **141 StateName
values in 56 Improvements rows**, with the other five registry hashes
unchanged. Corrected Improvements canonical SHA256 is
`1913db1df04007f090ebe018b097dc173905f797993bf336150e4ac5abd7338d`.
Keep `art-registries.json` and the old C4-ARTREG bodies as historical inputs.
Use the explicit supersession mapping to identify the two replacement
C4-ARTLABELS expectations; do not count both conflicting versions as current
behavioral requirements or silently relabel the old C4i FAIL observations.

## Validation and next acceptance

All suite/schema and self-tests pass. Existing counts stay **1840 / 303 /
1068 / 191 / 200** for default / 3d / sv / m4 / c5c; `--suite c4l` adds **222**.
All **3,602** inherited vector bodies in **109** documents are unchanged.
The new validator checks shape, source/rule references, provenance and group
coverage; it does not execute a UI adapter. Each resolved group has at least
three vectors, and each computational family at least ten.

The next implementer should run the actual adapters and the same fixed
125-context ledger after binding the dependencies, retaining source/profile
identities and repeated T128/T129 results. Report execution, repeatability,
bounded conformance and coverage separately. Keep deferred stimuli, addin
descendants, native camera/resources and A5 owner pixels distinct. No such
runtime work was authorized or performed by this analyst task.

The ten rows still not contract-covered are **7, 28, 67, 71, 77, 78, 95, 103,
104, 118**. [c4l-unresolved.md](c4l-unresolved.md) gives their proposals and
the narrower unqualified edges of the resolved families.

## Delivery and operational limits

Local branch `codex/C4l`, from main `48ce06e329118a81682417c6c0c8a62407f0095b`.
Commits: **65189f8** contract/initial DATA; **6b8e93c** families/vectors and
additive validator/corrections; this handoff/report commit is recorded by its
final hash in the requested pipeline status. No push or merge.

[Provenance](c4l-provenance.md) records 15 Ghidra11 runs with MAXMEM=3G,
one static REA session, 145 preserved REA records and successful close.
All 21 gate samples passed; zero waits, no monitor. All new files are below
1 MiB. C5b/CL7 implementation code, installed corpus, saves, fixtures, pins,
reference bundle, vp-src, main and other worktrees were unchanged, apart
from the explicitly requested external pipeline status file. No `.env` read,
download, npm/npx, REA registration, CEG, live memory or dynamic analysis.

## C6h addendum — native world basis and the remaining loaded provider

**PARTIAL; ANALYST 14a. Implementers receive `client/spec` only.**
[C6h contract](c6h-contract.md), [hashed world basis](c6h-world-basis.json),
[new families/vectors](c6h-vectors.md) and [UNKNOWN proposals](c6h-unresolved.md)
refine C4-WORLDHUD-09/10. The integer grid/hex orientation, padded native XY
matrix, terrain scales/sampling arithmetic, 3D perspective anchor path and
normal-view fixed-plane hover are established. The complete observable loaded
GridToWorld result is still conditional on the composed height raster.

| Context / consumer | What C6h supplies | Still required for acceptance |
|---|---|---|
| 7 — CityBannerManager | GridToWorld's four-number shape; computed owner XY, loaded w=1; source banner +35 Z and strike ground Z; native 3D anchor projection/cull/rounding. | Real ground Z for the loaded plot, qualified current camera/viewport and fresh lifecycle/callback execution. Install the global before local capture. No context-7 completion is claimed. |
| 2 — YieldIconManager downstream calls | The same grid provider and unadjusted supplied world tuple for yield anchors; explicit separation from C4l's mode/radius payload rules. | Loaded raster Z and camera/calibration. C4l's resolved delivery cause remains resolved, but it does not certify a later renderer call. |
| 6 — UnitFlagManager downstream calls | The same world provider; unit +35 Z, airbase +25 or +35 at a city; source-owned mode/visibility and native projection. | Real renderer mode, terrain Z, movement position provider and current camera. No flat-height or absent-view substitute. |
| Plot help / hover consumers | Normal 3D unprojection to Z=12, cube tie repair and signed16 store-before-event; Map.GetPlot stays downstream. | Actual window/cursor conversion and invalid-ray disposition. Strategic C6 picking and C5 legality stay unchanged. |

Owner identity is **166×118, wrapX=false, wrapY=false**: the installed EuroGiant
flags and the serialized T128 map agree, contrary to the brief's X-wrap phrase.
Generic X-wrap formulas/vectors are separate profiles. Seven owner XY results
and three non-collinear samples are calculated, with hashes; all seven ground Z
values remain null. The base-constructor camera matrix and startup view matrix
are supplied with phase labels; neither is the completed owner load camera.

This addendum narrows the numerical dependency, and supersedes only the earlier
statement that every loaded XY constant is unavailable. C4-WORLDHUD-09 remains
UNKNOWN for the full world tuple/calibration; rule 10 retains owner viewport,
camera and clipping measurements. C4l's 222 vectors and recorded context outcomes
are untouched. Do not raise its 22-of-32 disposition count from static analysis.

C6h adds **25 rules (20 resolved, five UNKNOWN) and 141 isolated vectors**.
All seven suite/self-tests pass; inherited counts remain
1840/303/1068/191/200/222. This is schema/reference and analytical verification,
not adapter execution, native pixels or a new 125-context lifecycle run.
