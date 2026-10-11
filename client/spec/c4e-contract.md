# C4e — third M2 contract pass

**Role: ANALYST under mandate 14a. C4f receives `client/spec` only.**
Launch base: `61ed4d010b535798432af032199eaeed9388b8dc`, branch
`codex/C4e`, 11 October 2026. This pass contracts the C4d cold and T129
frontiers; it neither implements nor executes a client, core, game or engine.
The C4d baseline remains **65/125 clean in-game contexts**, C4 vectors
**181 PASS / 3 FAIL / 32 NOT RUN**, and M1 **707/707**. These are inherited
results, not a C4e rerun or a claim that the owner's HUD is complete.

The [frontier map](c4e-frontier-map.json) preserves all **94 Next frontier**
and **55 T129 callback frontier** rows, including cascades and duplicates,
with the original status line, Lua file/line when present, rule, answer
class and engine dependency. Every row has a bounded answer or an explicit
UNKNOWN proposal. The [ordered C4f handoff](c4f-handoff.md) is the execution
order, and [unresolved work](c4e-unresolved.md) is the limit of that order.

## 1. InGame addin blocker

**CORPUS + BINARY; C4-EXPORTS-01/02.** At CP `InGame.lua:197`, the nil key
is **MouseEvents.PointerUp**, not a missing interface-mode handler or addin
path. Its EXE environment registration supplies **583**; PointerDown=582
and PointerUpdate=581 belong to the same export table. The preceding
LButtonUp/RButtonUp assignments use the same handler table. Install these
exports before evaluating the unchanged Lua.

The later `InGame.lua:1325-1349` loop still needs the real active-entrypoint
query, evaluated paths and synchronous context load contract. The declared
owner profile has **22 InGameUIAddin entries**, individually listed in
[profile evidence](c4e-profile-frontier.json). Supplying PointerUp permits
the earlier statement; it does not certify any of those 22 initializations.
The current registry's nine Enabled and zero Activated rows cannot replace
the historical active-session input.

Also supplied before capture: native YieldDisplayTypes and the five initial
InfoCornerID entries. InfoCorner's Resources/GP are later Lua extensions.
CommonBehaviors' differently spelled Mouse.eLclick needs the native
Button:RegisterCallback explicit-nil-to-slot-zero conversion, not a new
enum alias (C4-CONTROL-16).

## 2. Reached control methods and the next methods in their files

**BINARY with receiver-specific bounds.**

| Method/group | Contract | Distinction needed by C4f |
|---|---|---|
| ChangeParent | C4-CONTROL-01/02 | Detach then append; same-parent moves to end. Root context follows target; no recursive descendant rewrite, destruction or implicit reanchor. |
| GetGrid | C4-CONTROL-03 | Existing PullDown chrome, not a newly built grid or an entry. |
| GetOffsetY | C4-CONTROL-04 | Stored logical offset, not absolute/anchored Y. |
| SetWrapWidth | C4-CONTROL-05/06 | Stack stores width; Label also disables truncation and rebuilds text. |
| SetColor | C4-CONTROL-07/08/09 | Image/ColorBox RGBA versus Text's explicit palette index; EUI Civ5 supplies a vector. |
| SetTextureSizeVal, NormalizeTexture | C4-CONTROL-10/11 | Source crop and explicit UV normalization, separate from destination size. TopPanel uses both in order. |
| SetTextureAndResize, ColorBox setters | C4-CONTROL-12/13 | Resource-success/failure paths and channel updates, with no universal control fallback. |
| RegisterAnimCallback | C4-ANIMATION-01 | Retained callback replacement, no immediate call. |
| BranchResetAnimation, SetToBeginning | C4-ANIMATION-02/03/04 | Running recursive reset versus stopped receiver-only reset. |
| Play, Reverse, state getters, SetProgress | C4-ANIMATION-04/05/06; C4-CONTROL-17 | Reads do not step; stored progress does not itself apply AlphaAnim. |
| AlphaAnim supplied-delta step | C4-ANIMATION-07/08 | Pause consumes its step; endpoint/bookkeeping precedes the bounded callback. Native frame timing remains UNKNOWN. |
| ScrollPanel chrome export | C4-CONTROL-15 | Export declared ScrollBar/UpButton/DownButton IDs before paired Lua; closes Civilopedia's missing ScrollBar. |
| RegisterCallback(nil,fn) | C4-CONTROL-16 | Explicit nil slot converts to zero; callback must still be a function. |

The scan includes **all 435 M2 source identities**, then the conservative
**1249 Lua/XML/modinfo-file installed UI/nine-mod envelope**, with comments
and Lua strings masked for colon-call extraction. It is not restricted to
the first failing lines. [Control inventory](c4e-control-inventory.json)
contains **140 names / 16,429 callsites** matching recognized native
registration spellings: **80 bounded by referenced receiver rules, 2 partial,
58 UNKNOWN**. Bounded does not mean every receiver overload is covered.
Each retained unknown has a named next static area and observation proposal.

[Other receivers](c4e-other-receiver-inventory.json) retain the other **1497
distinct colon names** with counts/examples, rather than incorrectly
declaring every core/Lua helper an EXE control. The [extended envelope](c4e-control-envelope.json)
preserves additional occurrences and eight extra native spellings outside
the M2 closure. Lexical presence includes inactive variants, callbacks,
FrontEnd and other-game branches; it is neither runtime reachability nor
selected-source evidence. Source IDs resolve to paths and SHA256 in the
[source index](c4e-source-index.json).

## 3. Executable providers

| Requested provider | Answer class and rule | C4f input/dependency |
|---|---|---|
| Modding.GetModProperty | BINARY, C4-SESSION-01/02: ModID+Version+Name lookup; found text is one result, miss/preparation failure is zero results | Selected Mods registry; no Enabled/Activated filter and no descriptor fallback |
| OptionsManager.GetResourceOn/GetShowTradeOn and other current getters | BINARY, C4-OPTIONS-01/02: 19 distinct current getters, correct boolean/numeric type and arity | Actual current option state, separate from cached state |
| Other in-game OptionsManager reads | CORPUS + inherited BINARY, C4-OPTIONS-04; full 83-read/156-member inventory | Existing cached getter/capability/desktop/SMTP-mask contracts; pending change/apply semantics remain UNKNOWN |
| UI.WaitingForRemotePlayers | BINARY wrapper + UNKNOWN producer, C4-SESSION-03/10 | SESSION-REMOTE-WAIT; no constant false or IsLoadedGame shortcut |
| PreGame.GetSlotClaim | BINARY + CORPUS-public, C4-SESSION-04/05 | CL4-PREGAME; actual slotClaim 0/1/2, distinct from slot status |
| Steam.GetMaxCloudSaves | BINARY, C4-SESSION-06 | Exactly one integer 10; no Steam call and no save write |
| Network.SendResearch | BINARY + CORPUS-public, C4-SESSION-07/08 | Forward tech, discover, stealFrom, shift. Launch-HEAD CL3 covers ordinary legal research only; R12-RESEARCH-TUPLE is the remaining ABI gap |
| Matchmaking.GetPlayerList | BINARY, C4-SESSION-09 | Actual PreGame claims/names/status plus localization; no qualifying slots yields zero results |
| UI.GetMouseOverHex | BINARY, C4-SESSION-11 | Current stored signed coordinate pair from C6 picking/session state |

The [options inventory](c4e-options-inventory.json) gives every M2 callsite;
the [outer options envelope](c4e-options-envelope.json) records alternatives
outside that closure. No credential values were read or published. A getter
contract is not permission to stub CommitGameOptions, defaults or setters.
No research command was sent. The concurrent R12 branch is not assumed to
have already changed the launch-HEAD ABI.

## 4. GameInfo and profile/source frontier

**PreReqTech: CORPUS + DATA + BINARY, C4-DATA-01–05.**
`TechButtonInclude.lua:380` calls `GameInfo.Units{PreReqTech=...}`;
line 387 does the same for Buildings. Both captured schemas spell the
column **PrereqTech**. The native GameInfo callable-table adapter builds a
parameter-bound SQL equality query without a case-exact client-side column
precheck. SQLite resolves those ASCII identifier spellings to the same
column. Fix the adapter's name resolution, preserve the schema, and retain
Lua row keys' ordinary case sensitivity. [Read-only data checks](c4e-data-profile.json)
cover both tables and three spellings. EUI.GameInfoCache is a separate layer.

**TradeLogic and three imports: UNKNOWN concrete winner, bounded conditional
selection.** Candidate hashes are retained for TradeLogic, TradeRouteHelpers,
EspionageOverview.xml, LeagueOverview.lua and CultureOverview.xml. C4-PROFILE-02
reuses C4-SOURCES' last successfully registered import rule for a supplied
ordered query. Includes additionally need the captured IncludeFileList and
Lua pattern search (C4-PROFILE-03). Neither installed file presence nor
current Enabled rows proves that order. The other 24 collision groups and
47 missing declared imports remain visible; none was silently dropped.

**VPUI_loader: CORPUS-public + DATA + BINARY, C4-PROFILE-04–07.**
VP's public InitLuaFramework explicitly requests a ToolTips child context
named VPUI_loader and obtains its environment for native API registration.
It is part of that owner's VP framework route, not one of the 22 addins.
No Lua/XML companion exists in the scanned installed envelope. The retained
native CL0 log reports missing Lua followed by **"New api context created!"**
twice; the statically examined load path preserves a created context after
that missing-file diagnostic. Admit this qualified **source-absent support
context** and preserve the diagnostic. Do not invent a source path/file.
Earlier "two bootstrap failures" wording in C4c was too broad: those lines
alone do not prove failed context creation. Complete framework registration
still requires CL4's attachment to the same runtime.

## 5. Callback failures after initialization

**NotificationPanel.lua:354 — CORPUS, C4-CALLBACKS-01/02.**
g_maxTotalStackHeight is a local initialized by OnChatToggle at line 1844.
The preceding dropdown refresh at 1834 reaches the earlier GetGrid/SetColor
failures and can abort initialization while listeners already exist. Repair
the earlier failures and construct a fresh generation before real notification
delivery. Do not install an EXE global, zero-height fallback, fake producer
or notification suppression.

**MiniMapPanel.lua:261 — BINARY + CORPUS, C4-CALLBACKS-03–05.**
GetOverlayLegend is an EXE global, required even before Lua checks strategic
view. Its native modes 4/5/6/7/9 return ordered Name/Color rows; others return
zero results. Mode 6 uses real **UnitCombatClass** infos, not terrain.
[Legend data](c4e-overlay-legend.json) gives fixed localization keys and
float32 colors/palette. Actual mode/core-info state remains an input.

**CityBannerManager.lua:998 — BINARY shape + UNKNOWN loaded conversion,
C4-CALLBACKS-06–08.** Export global GridToWorld before its local capture at
line 64. It returns **four numbers**; explicit native no-map returns four
zeros. In a loaded session forward C6's real map/world conversion. The
first-three-component consumer does not establish a world basis, terrain
height or the fourth component's meaning.

An additional source-looking frontier is now bounded:
GameplaySetActivePlayer.Add(nil) returns one nil and leaves an ordinary
dense subscriber list unchanged (C4-CALLBACKS-09). NaturalWonderPopup's
undefined OnClose does not require a source patch or a fabricated function.
Debug ArtInfo/Water_SetAutoReload and ReplayMap's unresolved return/raster
semantics retain explicit proposals.

## 6. Rule/vector package and validation boundary

| New family | Rules (including UNKNOWN) | New vectors |
|---|---:|---:|
| [C4-EXPORTS](contracts/C4-EXPORTS.md) | 7 (1) | 26 |
| [C4-CONTROL](contracts/C4-CONTROL.md) | 17 (1) | 51 |
| [C4-ANIMATION](contracts/C4-ANIMATION.md) | 10 (1) | 35 |
| [C4-OPTIONS](contracts/C4-OPTIONS.md) | 5 (1) | 57 |
| [C4-SESSION](contracts/C4-SESSION.md) | 11 (1) | 30 |
| [C4-DATA](contracts/C4-DATA.md) | 6 (1) | 15 |
| [C4-PROFILE](contracts/C4-PROFILE.md) | 10 (2) | 15 |
| [C4-CALLBACKS](contracts/C4-CALLBACKS.md) | 9 (1) | 24 |
| Total | **75 (9)** | **253** |

The five computational families each exceed ten vectors. Every newly
contracted provider group has at least three supplied-state cases; each of
the 19 new current option getters has three. UNKNOWN rules are not passing
vectors. Conditional source winners, supplied provider states and world
tuples are explicitly inputs, not measurements.

Only additive family registration changes `contract_vectors.py`. The
original **1079 default**, **303 3d** and **435 sv** vectors remain byte-for-byte
unchanged. Expected new default total is **1332**. Run all three suites and
their self-tests; the final [validation receipt](c4e-validation.json) records
actual results, old-file hash preservation and scope checks. Schema success
does not execute these expected behaviors or establish conformance.

All new rules carry CORPUS, CORPUS-public, DATA, BINARY area identity, or
UNKNOWN plus proposal. [Provenance](c4e-provenance.md) records source hashes,
31 accepted static areas, rejected attempts and memory/disk gate receipts.
Private analysis is excluded from the implementer package. M2's sealed
regions, real core, real owner profile, accepted frame and A6/Astra pixel
requirements remain exactly those of [m2-hud-contract](m2-hud-contract.md).
