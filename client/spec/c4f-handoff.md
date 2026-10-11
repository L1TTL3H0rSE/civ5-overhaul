# C4f — ordered M2 implementation handoff from C4e

**C4e role: ANALYST. Implementer input: `client/spec` only.**
Use [c4e-contract](c4e-contract.md), its eight new families/vectors, the
append-only C4e family addenda and [provenance](c4e-provenance.md).
Private analysis is not an implementation source. C4f's own task must
authorize its implementation/execution; this handoff launches nothing.

Base is C4d at `61ed4d010b535798432af032199eaeed9388b8dc`:
65/125 clean in-game contexts, C4 181 PASS / 3 FAIL / 32 NOT RUN,
M1 707/707. Keep separate counts for construction, callbacks, vector
execution, source/profile coverage and owner pixels. A fixed first error
must not turn a partially initialized context into a clean one.

## 1. Preserve source and core identities first

Use the current source manifest and selected database generation. Compare
actual files with [c4e-source-index](c4e-source-index.json). Retain separate
selected XML and Lua identities for each context, plus the include list.
Do not change installed corpus, activation, cache DBs, fixtures, pins or
reference bundle to make loading succeed.

| C4d frontier rows | Exact reached source | Rule/action | Dependency |
|---|---|---|---|
| N11/N22/N31/N32, T10/T21/T30/T31; N62/N66/N69/N70 | SimpleDiploTrade.lua:6; DiploCurrentDeals.lua:5; ChooseInternationalTradeRoutePopup.lua:10; TradeRouteOverview.lua:9 | C4-PROFILE-01/02/03/09. Apply known selection only to an explicit ordered native input; concrete TradeLogic/TradeRouteHelpers winners remain UNKNOWN. | MEASURE-C4E-SOURCES; C2-LOAD/C4-SOURCES |
| N78–N92 | Original context/source-selection diagnostics, retained verbatim in frontier map | Preserve all import collisions, missing declarations and XML/Lua independence. Specifically EspionageOverview.xml, LeagueOverview.lua and CultureOverview.xml are not selected by guess. | Ordered Activated ModFiles rows, actual mount rank and evaluated paths |
| N01/N37/N93/N94, T01/T36 | VP InitLuaFramework embedded chunk:92 | C4-PROFILE-04–07. Allow qualified ToolTips/VPUI_loader context creation with no physical companion; retain missing-Lua diagnostic and environment. | CL4-LUA-FRAMEWORK in the same Lua runtime/root |

The source list has 22 declared addins; zero current Activated rows is not
the historical active profile. A selected alternate source may change the
reachable methods. Record it and reconcile the inventory before interpreting
new results. Current branch R12/C6e work is not implicitly present in this
launch base; Fable owns the merge.

## 2. Install environment exports and providers before Lua capture

| C4d frontier rows | Exact source/line | Rules | Required implementation input |
|---|---|---|---|
| N77 | CP InGame.lua:197 | C4-EXPORTS-01/02 | MouseEvents.PointerUp=583, with native PointerDown/Update exports |
| N44/N52, T37/T42 | YieldIconManager.lua:545 and retained CityView callback | C4-EXPORTS-03 | Native YieldDisplayTypes table before local capture |
| N61 | game InfoCorner.lua:5 | C4-EXPORTS-04/05 | Mutable five-entry native table; let unchanged Lua add Resources/GP |
| N02/N50, T02 | VPUI_common.lua:13 | C4-SESSION-01/02 | ModProperties query using selected registry identity; no activation filter |
| N03/N53, T03 | ResourceIconManager.lua:14 | C4-OPTIONS-01 | Real current resource option |
| N07/N57, T07 | CP MiniMapPanel.lua:156 | C4-OPTIONS-01/02 | Real current trade/grid/yield options and all inventoried current getters |
| N08/N58 | CP ActionInfoPanel.lua:427 | C4-SESSION-03/10 | SESSION-REMOTE-WAIT producer; no false fallback |
| N09/N59, T08 | CP MPList.lua:64 | C4-SESSION-04/05/10 | CL4-PREGAME slotClaim interface |
| N16/N33/N35/N63/N71/N73, T15/T32/T34 | CP SaveMenu.lua:14 | C4-SESSION-06 | Native constant 10; do not enumerate/write cloud saves |
| N23/N67, T22 | VP DiploRelationships.lua:10 | C4-SESSION-09/10 | CL4-PREGAME claims/nicknames/status plus localization |
| N38/N39 | EUI PlotHelpManager.lua:66 | C4-SESSION-11 | C6 current mouse-over coordinate pair |
| N36/N76, T35 | game DebugMenu.lua:8 | Existing C4-PROVIDERS-03/09 | CL4-PREGAME sync seed; absence is a bridge gap |
| N45/N46, T43/T44 | EUI ImprovedTechTree/TechTree.lua:54 | C4-SESSION-07/08/10 | Export function before capture. Ordinary research maps to existing CL3; free/theft/shift need R12-RESEARCH-TUPLE. |

Capturing Network.SendResearch sends no command. Preserve its four inputs
at dispatch and obtain acting player/turn/sequence from the live legal
command boundary, never from its stealFrom field. Audit merged R12 support
before implementing the wider mapping.

Use the [83-read-member OptionsManager inventory](c4e-options-inventory.json)
to install the whole declared getter surface, with current and cached state
separate. Capability values remain backend inputs. Do not make later commit,
sync, defaults or setters silent just because getters now exist.

## 3. Implement typed control and data operations together

| C4d frontier rows | Exact source/line | Rules / necessary adjacent operations |
|---|---|---|
| N04/N54, T04 | EUI UnitFlagManager.lua:73 | C4-CONTROL-01/02 ChangeParent; preserve identity/order and bounded context semantics |
| N05/N55, T05 | game TurnProcessing.lua:129 | C4-ANIMATION-01–08; RegisterAnimCallback plus reset, reverse/play, state reads and GetAlpha (C4-CONTROL-17) |
| N06/N56, T06 | CP MPTurnPanel.lua:26 | C4-CONTROL-05/06 SetWrapWidth, dispatch by Stack/Label |
| N12–N15, T11–T14 | EUI DiploCorner.lua:77 and synchronous refresh at :253 | C4-CONTROL-03 GetGrid; retain existing embedded grid |
| N17/N18/N20/N21/N24–N29/N34/N40/N41/N72, T16/T17/T19/T20/T23–T28/T33/T38/T39 | EUI_core_library.lua:633, with recorded callbacks/cascades | C4-CONTROL-07/08/09/13 SetColor and typed ColorBox setters; valid Civ5 vector-color branch |
| N42/N43, T40/T41 | EUI UnitPanel.lua:916 | C4-CONTROL-04 GetOffsetY |
| N47/N48, T45/T46 | EUI ImprovedTopPanel/TopPanel.lua:3081–3082 | C4-CONTROL-10/11 SetTextureSizeVal followed by NormalizeTexture; preserve bound atlas and destination size |
| N51 | VP CivilopediaScreen.lua:175; XML:678–681,1418–1420 | C4-CONTROL-15 declared ScrollPanel chrome IDs |
| N64 | EUI SocialPolicyPopup.lua:78 → game CommonBehaviors.lua:78 | C4-CONTROL-16 explicit nil callback slot converts to zero; no enum alias |
| N19/N65, T18 | CP NaturalWonderPopup.lua:140 | C4-CALLBACKS-09 Add(nil) leaves dense list unchanged and returns nil; no invented OnClose |
| N10/N60, T09 | CP Includes/TechButtonInclude.lua:380, then :387 | C4-DATA-01–05 native SQL identifier resolution for Units/Buildings PreReqTech; preserve actual schema/row-key spelling |

The [140-name control inventory](c4e-control-inventory.json) is the checklist
for all recognized native spellings in the M2 closure, including successors
in these same files. For each reached receiver use the exact typed rule;
the 58 retained UNKNOWN names and 2 partial names are not a no-op list.
Use the outer-envelope and other-receiver files when a newly selected
source reaches something outside the original 435 identities.

## 4. Reconstruct the generation, then run the real initialization

After fixing environment and early synchronous errors, discard/reconstruct
the affected generation under existing lifetime rules. Re-execute unchanged
context Lua in the established source order. Keep registration effects
separate from successful completion; listeners registered before a thrown
error do not prove the context initialized.

Allow InGame's own addin loop to request all 22 source-qualified entrypoints
through the real active profile. Record requested, constructed, Lua-complete
and callback-clean states individually. Do not call their entry chunks as
an independent substitute for the native load route, suppress an error, or
pretend that 22 declarations means 22 successful contexts.

For TopPanel, finish the init handler including the icon crop/normalize
sequence and later option reads, then let its actual Context.SetUpdate and
core dirty/event paths perform UpdateTopPanel. Require changing real player
values in that update evidence, not merely a registered function or drawn
old text. Context.SetUpdate registration itself remains silent. Accepted
frame timing/clock phase still needs the existing C2-TIME/A6 contract.

## 5. Exercise the recorded callback frontier with real providers

| Rows | Exact failure | Required result and dependency |
|---|---|---|
| T47–T52 | EUI NotificationPanel.lua:651 BranchResetAnimation | C4-ANIMATION-02/03: reset eligible real child branches without calling the animation callback immediately. |
| T53 | EUI NotificationPanel.lua:354 g_maxTotalStackHeight | C4-CALLBACKS-01/02: its local must have been assigned by OnChatToggle at :1844 after successful earlier refresh. Keep the real core notification producer/rebroadcast transport. |
| T54 | CP MiniMapPanel.lua:261 GetOverlayLegend | C4-CALLBACKS-03–05: global exists in ordinary view too; provide actual mode and core UnitCombatClass data, exact ordered rows/colors. |
| N49/T55 | EUI CityBannerManager.lua:998 GridToWorld; capture at :64 | C4-CALLBACKS-06–08: global before capture, four results from qualified C6-MAP-WORLD provider; preserve Lua's position adjustment. |

Do not replay init-complete into the old failed generation to force a
notification height. Do not substitute synthetic notifications, a fake
city/unit or zero world positions for an absent provider. Record callback
arity, errors, ordering and originating core/event generation.

## 6. Preserve explicit open work and acceptance limits

N30/N68/T29 (ReligionOverview.lua:142) retains C4-WIDGETS-09–11: state input
is contracted, Lua returned stack/raster is UNKNOWN. N74 DebugMode.lua:197
ArtInfo and N75 TerrainPanel.lua:24 Water_SetAutoReload need debug/tool
provider analysis (C4-PROFILE-10). Source winner/order, remote-wait producer,
loaded GridToWorld basis, option application and accepted animation/pixel
state remain named gates in [c4e-unresolved](c4e-unresolved.md).

The [complete frontier map](c4e-frontier-map.json) is authoritative for
all 149 original row associations; missing source/line in an original
cascade remains missing, not an invented attribution. Adjacent vectors
without a C4d row prevent the next immediate method failure; they do not
assert that C4d already reached that method.

Validate default **1332**, 3d **303** and sv **435**, including self-tests;
preserve all 1079 old default vectors and old 3d/sv files. C4f must separately
run its authorized implementation checks and report new PASS/FAIL/NOT RUN
and per-context/callback coverage. A schema PASS is not execution evidence.
Keep M1 behavior and pixel reference unchanged.

Owner HUD acceptance remains the P2 profile, real core/state, complete
declared source-qualified regions, independent compositing input and native
A6/Astra comparison in m2-hud-contract. Steam restart currently blocks the
owner measurement. Never relabel a test camera, conditional source choice,
supplied vector tuple or a masked/clipped region as the owner's accepted HUD.
