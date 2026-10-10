# C2b unresolved observations and measurement proposals

ANALYST handoff, 10 October 2026. These are explicit UNKNOWNs, not defaults,
passing vectors or permissions to run the original client. A later Astra
session needs its own runtime authorization. Record source/data/binary hashes,
provider inputs, return arity and Lua types alongside every observation.
Keep an owner Steam-connected reference separate from the own-client
no-Steam/no-lobby profile.

## Questions affecting the first-frame path

| ID / contract | What remains UNKNOWN and why | Later measurement / completion condition |
|---|---|---|
| MEASURE-C2B-LOAD — C2-LOAD-19, residual 09 | Active eligible packages/skin roots, equal-priority EUI/VPUI discovery order, loose/packed override flags, duplicate active mod-import winner and concrete within-mount include order. Static analysis supplies selection/traversal rules; data supplies descriptors, not the live registry. | Capture mount registration/ranks/flags and resolved full path+SHA256 for every M1 XML/Lua/style/font companion before and after cold ActivateDLC. Capture complete IncludeFileList, executed matches and include exceptions separately. Use existing collisions, without modifying assets. Repeated runs must reproduce the recorded source trace or explain the state difference. Retain original non-ASCII/XML Include/recovery probes separately. |
| MEASURE-C2B-GAME-CAPS — C2-GAME-menu-13 | Actual AreMediumLeadersAllowed and display-mode tuples/order, with OptionsManager's selected indices. Static reading proves types and query behavior, not current GPU/monitor state. | Before Options construction, record capability boolean, mode count and all valid-index six-value tuples, selected indices, graphics backend, Windows DPI and client bounds. Confirm the resource-derived version string and its displayed prefix. A supplied own-client mode fixture is a test input, not this capture. |
| MEASURE-C2B-GAME-STATE — C2-GAME-menu-14 | Game/PreGame/Map exposure, scratch deal availability and map-preview results/cache lifetime for the selected gamecore. The open VP provider is evidence of its source contract; it does not establish exposure in every native FrontEnd environment or a loaded game. | Record type/identity of these tables before EUI_core_library. Record GetScratchDeal only when its actual branch calls it. Record GetMapFiles, filter results, preview arguments and result fields for the actual unfiltered list. Never substitute nil for all valid maps or remove Game solely to skip the branch. Pending invitation navigation is a separate non-M1 profile; test it independently if later authorized. |
| MEASURE-C2B-MOD-ACTIVATION — C2-MOD-menu-20 | Effective GetAllPackageIDs eligibility/order/duplicates, duplicate-GUID lookup, active content flags and ActivateDLC reload/event ordering. Install descriptors and cached last-game mod flags cannot establish these session values. | Record the full returned array, return types and IsUpgrade/description/IsActive(COMMON/GAMEPLAY/UISKIN) for every ID. Trace cold and already-matching ActivateDLC through data/VFS changes, context replacement, show/hide and system events. Demonstrate when an unchanged-state fast path is valid. Do not deduplicate the API result based solely on its 18 distinct installed GUIDs. |
| MEASURE-C2B-MOD-BROWSER — C2-MOD-menu-21 | Nonempty CanEnableMod dependency/version/conflict statuses, live download/install state, concrete map enumeration and UserData failure/locking/concurrency semantics. The owner has local installed mods, so empty-array shortcuts are invalid. | Capture the exact database/content snapshot, installed list and batched CanEnableMod input/output pairs in order; record downloads/install status independently. Read the three existing stores without mutation. Use separately authorized disposable stores for create/write/reopen/lock/error cases, checking SQL storage type as well as Lua type. No failure experiment may alter the owner's databases. |
| MEASURE-C2B-TEXT — C2-TEXT-16, residual 09 | Color/icon markup, missing localization arguments, non-ASCII word rules and ReduceOnTruncate. Of C3's 52 Locale/XML.String entries, only 30 are wrap diagnostics; 22 are argument failures. ContentSwitch's callback fails on inline markup. | Capture resolved text, full GetText, line advances/bounds and glyph layers for actual Options/LoadTutorial strings around exact-fit wrap boundaries. Probe one missing argument separately from wrapping. Capture ContentSwitch's actual color/icon string with the same font pages at scale 2. Never count all 52 as resolved by plain-space wrapping. |
| MEASURE-C2B-ENV — C2-ENV-10, residual 06 | Cross-context MapModData identity and later gamecore additions. Native creation of a table and EUI's Lua assignment are established, but not all sharing/lifetime behavior. | In authorized disposable contexts, record type/rawequal and a sentinel before/after includes, hide, EUI_context shutdown and collection. Preserve ordinary missing-field nil behavior. Distinguish context-local EUI, shared table identity and Lua field assignment; do not fabricate an exe UI_bc1 provider. |

## Valid-load rules versus later interaction

| ID / contract | Remaining boundary | Later measurement / completion condition |
|---|---|---|
| MEASURE-C2B-NET — C2-NET-menu-09 | Online lobby/host transitions, reconnect recovery, overlay actions, failure ordering and asynchronous events. The declared absent-session M1 values are resolved. | Capture absent-interface, initialized-offline and online states separately with return arity/types, Internet/Reconnect visibility/disabled state and event order. Do not trigger an online action merely by constructing the menu. Positive-session tests are outside ordinary M1. |
| MEASURE-C2B-INSTANCE — C2-INSTANCE-11 | Missing/malformed templates, multiple roots, duplicate IDs, malformed output/parent arguments, wrapper rawequal and stale-handle errors. Valid real menu templates/ownership are specified. | Use real LoadButton/ListingButtonInstance/InstanceOne templates in disposable probe contexts. Record root/descendant handles, table fields and identities, receiving context versus actual parent, then clear/destroy and make protected stale-handle calls. Do not use a stale object as though native ownership were retained by Lua. |
| MEASURE-C2B-EDIT — C2-EDIT-15 | Keyboard/IME/focus/selection, overlength/non-ASCII MaxLength, obscure glyphs, user check/slider/PullDown callback payloads, malformed sections and SpaceForScroll edges. Programmatic setters and EditBox's one-function RegisterCallback overload are resolved. | Record each programmatic setter separately from actual mouse/keyboard actions on Options/SetCivNames/InstalledPanel controls. Log return arity, text/value, rects and callback counts/arguments. Include exact-limit/one-over-limit strings and visible selection; capture screenshots. No typing/save/persistence result is inferred from setter success. |
| MEASURE-C2B-SCROLL — C2-SCROLL-11 | Wheel/drag/repeat timing, callbacks, FullClip/outside-child clipping, degenerate geometry, explicit HideScrollBar with automatic chrome and ScrollAnim pixels/phase. Positive finite geometry and non-auto hidden-versus-disabled behavior are resolved. | Record child/viewport/internal/track/shuttle rectangles and states for empty/fitting/overflowing content. Then apply separate input actions and trace values/events. Capture advisor ScrollAnim at known update times only when its panel is shown. Hidden-construction vectors do not validate its shader or motion. |

## Next provider frontier exposed by the corpus

This list prevents a false “two startup methods fixed, therefore M1 complete”
claim. It is not an expansion of C2b into full gamecore/OptionsManager contracts.
The original 27 labels are failure frontiers, not a complete reached API list.

| Corpus site | Still-required service | Completion proposal |
|---|---|---|
| UI_4K OptionsMenu.lua:1608-1695 and UpdateOptionsDisplay | OptionsManager cached options/mode indices, PreGame tutorial state and localization data, alongside the now-specified UI/ContentManager/P1 controls | First audit the existing open provider/data corpus against the actually resumed call trace; specify unresolved return types/defaults in a separate bounded contract pass. In later Astra capture the corresponding reads before/after Options initialization; do not persist options while measuring construction. |
| EUI_core_library.lua:23-39,519-572 | DB.Query, GameInfo/GameDefines, PreGame player-slot values, ContentType/TradeableItems and conditional Game/Map exposure | Record exact table/function exposure and data reads for the real include. Reuse available open database schemas/corpus before proposing native analysis. An empty GameInfo/DB table or false Game value chosen to bypass code is not established behavior. |
| SelectMapType.lua:119-239,399 | GameInfo Maps/Map_Sizes/folders, Path helpers and initialized data used with GetMapFiles/GetMapPreview | Capture the filtered map list and preview results with the selected database. Establish a coherent data provider, rather than reporting every map invalid. |
| SetCivNames.lua:174-181,185-236,305 | After correcting the EditBox registration overload, top-level LoadDefaults reads PreGame and GameInfo | Resume unchanged Lua and retain the newly reached calls. Resolve these input values separately from EditBox text/callback behavior; hidden state does not suppress top-level LoadDefaults. |
| MainMenu.lua:19-41 | PreGame.LoadPreGameSettings after ActivateDLC and before RestoreUI | Trace the no-change and rebuilding activation cases together with loaded pregame state. Preserve call ordering and report newly reached errors rather than convert them to success. |

These are CORPUS dependencies and an UNKNOWN completion boundary. No C3b
runtime has been run in C2b. Existing C2 uncertainties in rendering/sampling,
reentrant lifecycle, event/update cadence, fonts/clipping and reference pixels
remain in [c2-unresolved.md](c2-unresolved.md). The unchanged main-menu sequence
and acceptance criteria are in [m1-main-menu-contract.md](m1-main-menu-contract.md).

No UNKNOWN rule has been converted into a passing vector. The analyst work
can be complete while M1 execution and original-client conformance remain
NOT VERIFIED.
