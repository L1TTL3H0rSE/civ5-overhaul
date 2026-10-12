# C4i remaining M2 boundaries

C4i is the 14a IMPLEMENTER. These are observed integration gaps and contract
conflicts, not new native behavior contracts. See `stand/evidence/c4i-m2.json`
for the baseline, CL6-bound and final fixed 125-context ledgers. Addin
completion retains C4h's **root-chunk** definition; nested includes, callbacks
and teardown remain separately recorded. Root completion is not full addin
lifecycle acceptance.

| ID / existing contract | Reached boundary | Required next evidence or provider |
|---|---|---|
| CL-C4G-NETWORK-COMMANDS; C4-PROTOCOLS-01 | InGame reaches `Network.IsPlayerKicked`; ActionInfoPanel reaches `UI.WaitingForRemotePlayers` (SESSION-REMOTE-WAIT). | Real session/network state. Loaded PreGame seeds and slots do not establish either answer. |
| CL-C4G-PREGAME | After decoding the explicit EuroGiant map path (version 12, 166 by 118), GameMenu reaches `PreGame.IsVictory`, which is absent from CL6's 46 supplied methods. | A qualified loaded victory-option provider. No GameInfo or cold-menu answer is substituted. |
| MEASURE-C4G-MOTION; C4-MOTION-08; MEASURE-C2B-SCROLL | T129 reaches the uncontracted `OneBounce` cycle and visible ScrollAnim raster/phase. The retained first attempt exits after one frame. | Qualified cycle semantics, timing and ScrollAnim pixels. The client records an unsupported animation, leaves its state unchanged at the rejected boundary and excludes its drawable branch while continuing other controls; this is diagnostic containment, not animation completion. |
| CL-C4G-WORLD-C6; CL4-MINIMAP | UnitFlagManager and MiniMapPanel stop at the absent renderer; CityBannerManager/CameraView need grid-to-world, PlotHelpManager needs picking, YieldIconManager needs a plot-coordinate/visibility consumer, and the debug terrain panel needs water resources. | Qualified world/view/picking/resource providers and a live minimap texture. The XML minimap image and core map dimensions are not substitutes. |
| CL-C4G-GAMECORE-SURFACE; C4-SIGNALS-13; C5-EVENT-08 | NotificationPanel, DiploCorner and GlobalCityBombardRange require synchronous dynamic GameEvents hooks and aggregation. | A real core hook bridge. Queued event replay or a client-local subscription cannot supply earlier TestAll/Accumulate decisions. |
| CL-C4G-UI-SELECTION; C4-STATE-09/13 | UnitPanel and TechTree reach owner-specific portrait/flag overrides (unit types 83 and 0, owner 0). | Qualified owner art override selection. The no-owner Units-table route is a different contract. |
| CL-C4G-LOCALIZATION; MEASURE-C4G-LOCALE | TopPanel needs `ToNumber` pattern `#,##0`; EconomicOverview `#,##0.00`; Demographics `#,###,###,###`. TechPanel/RelationsPanel reach `textkey`; GameMenu reaches a whitespace-prefixed `upper` transform. | An installed-language transform provider and bounded grammar. CL6's real `Game.GetTurnString()` fixes the integer date path only. A core date does not fill a failed `CurrentDate` control. |
| CL6-LOCALIZATION-FLOAT | With the pinned CL6 bundle, real `City.GetYieldRateTooltip(6)` from CultureOverview.lua:845 terminates the process at `Localization::String::PushArgument(float)`; retained `c4i-vfs` exit is 78. | Engine float-localization support. C4i's exact-bundle/exact-call hook raises a named Lua error before this process-terminating path; it supplies no return value. Other calls and bundles are untouched. |
| MEASURE-C4G-RECEIVER | MPList's base XML declares `BoxButton`, while the native manifest names `ColorBoxButtonControl`; a qualified XML-tag-to-native-type mapping is absent. CPK notification control inspection also expects a visible metatable with CTypeName. | Concrete receiver and metatable-exposure contracts. No global grant of methods or removal of C2 environment protections. |
| C4i-RICH-TEXT; C4-GLYPHS | Civilopedia reaches `[TAB]`, MilitaryOverview `[LINK=CONCEPT_MOVEMENT]`; DeclareWarPopup, ReligionOverview and LeagueSplash reach unresolved mixed-inline wrapping. | Qualified rich-text token layout, link behavior and wrapping. C4-HANDLES SetSize and context reparent already pass their bounded vectors; earlier markup/world failures can still prevent those owner lifecycles from reaching completion. |
| CL-C4G-DATABASE | InfoAddict/IGE reach `Modding.OpenSaveData` without a qualified retained persistence provider. | Bind the actual loaded save's mod data with working-copy write policy. The presence of an extracted `Civ5SavedGameDatabase.db` alone does not qualify OpenSaveData. No empty replacement store is created. |
| CL-C4G-MOD-REGISTRY; CL6-03; MEASURE-C4J-ACTIVATION | The engine supplies its three registry rows. C4j separately contracts a nine-active UI DATA reconstruction; this is not a captured native activation chronology. YnAEMP also reaches `Modding.GetInstalledMods`, whose metadata provider remains absent. | Capture actual activation/query chronology and qualify installed-mod metadata. C4i uses the supplied UI DATA profile with actual pinned SQLite 3.7.17 query-order checks. |
| MEASURE-C4J-INCLUDE-SECOND-PASS / INCLUDE-ORDER | GenericPopup executes the known ordinary matching prefix; Tutorial_MainGame also uses an all-match include. The additional application index is not captured. | Full native IncludeFileList, additional-index identity and any same-bucket registration ties. Missing additional data is not an empty suffix; a null index would repeat the ordinary branch. |
| CL6-02; MEASURE-C4J-ART-MODE / ART-REFRESH | C4j provides fresh DATA construction, not an engine ArtInfo provider. Normal 1/1 parameters are explicit vector inputs; the owner's final graphics branch is unknown. | Actual scale/count mode and hot-refresh timing. C4i does not publish the test's normal-mode rows as measured owner HUD state. |
| C4i-C4J-STATE-NAME-CONFLICT | Existing C4-RENDERAPI-15 and its vector require `Under Construction`; C4j's era-state vector and Improvements oracle require `UnderConstruction`. The latter produces two FAILs while the existing family stays intact. | Analyst reconciliation of the contradictory expected labels. Five other registry hashes agree; no expectation or existing spec was changed. |
| MEASURE-C4J-PACKED-PATH | Four DDS keys retain identical-payload container ambiguity: isabella, pachacuti, haile_selassie, william_of_orange. | Actual selected container/entry. Equal payload bytes are not physical-source provenance. |
| C4i-DLC04-PAK-MOUNT; MEASURE-C4J-PACKED-PATH | RelationsPanel (fixed ID 71) also requests `CivSymbolsColor32_DLC_04.dds`, absent from the eligible M2 mounts. The own FPK loader found its 8640-byte candidate inside `game/Resource/DX9/DenmarkTextures.fpk`; the package descriptor declares that PAK. | Qualified PAK registration/override state and physical-source selection. Installed payload presence and package metadata alone do not select a native PAK mount. Candidate/container hashes are retained in the evidence. |
| MEASURE-C2D-TOOLTIP; C2-TOOLTIP-11 | Repeated declarations reach malformed/duplicate tooltip-type diagnostics, including addin descendants. | Qualified duplicate-name/multiple-root and owner-destruction behavior. The existing valid single-root construction contract does not authorize replacing duplicates silently. |
| C4i-IGE-CALLBACK | IGE's debug include reaches `LuaEvents.IGE_BeginPaint.Add` with a nonfunction after earlier include/persistence failures. | Re-measure the full IGE include chain after the missing providers are installed; do not replace the callback or suppress the typed argument error. Native root-cause attribution is NOT VERIFIED. |
| C4i-DEFERRED-CONTEXTS | EndGameReplay and TouchControlsMenu are deferred/hidden at the measured ordinary HUD phase. | An authorized relevant lifecycle stimulus; their lack of execution is NOT RUN, not PASS. |
| MEASURE-C4A-FRAME / COMPOSITE | Own frames can be stable while TopPanel displays defaults, labels overlap or date/notification/unit content is absent. | The independent Astra M2 reference and qualified compositing regions. Owner pixels remain NOT VERIFIED. |

The two inherited standalone stimuli requiring a live Unit with ID 17 and an
already available minimap renderer cache are **NOT RUN**. They were previously
reported FAIL because the harness invoked them without those prerequisites.
This is a classification correction, not two fixed behaviors. Real CL6
selection/request checks are retained separately. The pre-init event vector
now consumes a hashed observation from the same executable's actual loaded
M2 lifecycle instead of attempting that loaded phase in a cold Lua fixture.

C4j's new contracts were read only from `client/spec` at commits `0f3ae4b`,
`8584c01`, `9effd50` and `0222ad5`. No analyst working artifacts or original
Firaxis executables/libraries were opened. CL7's concurrent engine work was
not substituted for the explicitly pinned CL6 bundle.

## C4l addendum — analyst contract follow-up

[c4l-contract.md](c4l-contract.md) and its eight `c4l-*` families provide the
follow-up contracts for this exact 32-context frontier. Read the final
[handoff](c4l-handoff.md) for each context's expected next outcome and the
[unresolved ledger](c4l-unresolved.md) for measurements/provider dependencies.
The two failed C4-ARTREG expectations are explicitly superseded through
[c4l-supersessions.json](c4l-supersessions.json), without changing this run's
historical results. C4l executes no client/game/engine, so none of these
addenda upgrades a C4i runtime result to PASS.
