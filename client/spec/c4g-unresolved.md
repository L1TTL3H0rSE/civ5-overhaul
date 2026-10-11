# C4g — unresolved clauses and measurement proposals

**ANALYST.** This file is part of the contract, not permission to substitute generic results. The full native registration inventory is separate from behavioral, provider and execution qualification. C4h consumes this public file only.

## Call-site resolution limits

| Disposition | Count | Meaning |
|---|---:|---|
| Exact native entry | 23,348 | Static native entry link; actual execution and selected include winner are separate. |
| Lua-defined | 10,118 | Same-source declaration, supplemental declaration, named Lua factory or selected-runtime witness. |
| mod-defined | 5,630 | Public core/mod registration; CL-C4G-GAMECORE-SURFACE, not EXE control behavior. |
| native-candidates | 3,984 | Possible native receiver/entry links, including 1,644 reused or shadowed instance names. |
| UNKNOWN | 7,666 | Receiver ownership, computed call target or source binding not proved; every row carries a proposal. |

No site was labelled dead code. The 50,746 sites include unexecuted function bodies. 896 native entries have at least one exact static call site; none has an UNKNOWN normal return-shape clause. Twenty further entries occur only among candidate links. This does not establish complete behavior of their providers or unsafe input domains.

The call-site parts preserve source ID, coordinates, expression, explicit argument count/types, colon convention and possible final-argument expansion. Embedded framework lines are virtual Lua coordinates under the original C++ identity. UNKNOWN counts cannot be subtracted from the native surface count to produce a coverage percentage.

## Explicit return/edge clauses

| Entry | Exact call sites | Remaining clause | Proposal |
|---|---:|---|---|
| UI.RequestLeaderboardScores | 0 | One reported result without a qualified replacement stack value on all paths; asynchronous service completion and empty-stack domain remain open. | MEASURE-C4G-BINDING |
| UI.TestLeaderMessage | 0 | One reported result with no qualified pushed replacement; side-effect request and short-stack outcome must not be invented. | MEASURE-C4G-BINDING |
| PreGame.GetLeaderPackageTextKey | 0 | String/result ownership through the provider helper is not qualified on all paths. | MEASURE-C4G-BINDING |
| Network.URLEncode | 0 | Empty/nonempty and capacity-dependent helper result needs an explicit byte-string contract. | MEASURE-C4G-BINDING |
| Network.URLDecode | 0 | Malformed escape, embedded zero and buffer/result paths remain unqualified. | MEASURE-C4G-BINDING |
| Modding.DeactivateDLC | 0 | One reported result without a qualified replacement stack value on all paths; do not deactivate DLC to probe it. | MEASURE-C4G-BINDING |
| Locale.IsUTF8 | 0 | Examined loop does not advance on nonempty valid input. Do not reproduce a hang or authorize a live probe. | MEASURE-C4G-BINDING |
| Matchmaking.JoinIPAddress | 0 | The valid at-least-two-argument path returns the last two actual arguments. Fewer than two remains unqualified; it is not an acknowledgement tuple. | MEASURE-C4G-BINDING |
| debug.* | 0 | Conditional runtime debug table is not a finite EXE-owned name table. Selected runtime/phase determines members. | MEASURE-C4G-BINDING |

All nine rows have zero exact M2 calls. Zero-call does not mean dead, removable or safe to replace. For unsafe native paths, the proposal is a safe domain/compatibility decision or further bounded static analysis; it is not a request to execute undefined behavior.

## Native event producers versus delivery

All 256 fixed native event names have a qualified native-to-Lua delivery shape. Lua producer qualification is separate: 103 scalar tuples, 97 no-payload adapters, 27 bounded structured adapters, 13 explicit rejection adapters, 13 partial adapters and three UNKNOWN readers. A native-only event may deliver normally while rejecting Lua Call.

| Lua producer | Exact producer sites | Remaining clause | Proposal |
|---|---:|---|---|
| Events.AddPopupTextEvent | 0 | listed direct conversions only; nested tables, branch-dependent defaults and exact count not established here | MEASURE-C4G-EVENT-PAYLOAD |
| Events.AILeaderMessage | 0 | UNKNOWN: empty Lua reader does not establish initialized five-field payload | MEASURE-C4G-UNSAFE |
| Events.CityRuinsCreated | 0 | listed direct conversions only; nested tables, branch-dependent defaults and exact count not established here | MEASURE-C4G-EVENT-PAYLOAD |
| Events.LocalMachineUnitPositionChanged | 0 | listed direct conversions only; nested tables, branch-dependent defaults and exact count not established here | MEASURE-C4G-EVENT-PAYLOAD |
| Events.MinimapTextureBroadcastEvent | 0 | listed direct conversions only; nested tables, branch-dependent defaults and exact count not established here | MEASURE-C4G-EVENT-PAYLOAD |
| Events.MultiplayerJoinRoomFailed | 0 | listed direct conversions only; nested tables, branch-dependent defaults and exact count not established here | MEASURE-C4G-EVENT-PAYLOAD |
| Events.SerialEventCityCaptured | 0 | listed direct conversions only; nested tables, branch-dependent defaults and exact count not established here | MEASURE-C4G-EVENT-PAYLOAD |
| Events.SerialEventCityCreated | 0 | listed direct conversions only; nested tables, branch-dependent defaults and exact count not established here | MEASURE-C4G-EVENT-PAYLOAD |
| Events.SerialEventTerrainOverlayMod | 0 | listed direct conversions only; nested tables, branch-dependent defaults and exact count not established here | MEASURE-C4G-EVENT-PAYLOAD |
| Events.SerialEventUnitCreated | 0 | listed direct conversions only; nested tables, branch-dependent defaults and exact count not established here | MEASURE-C4G-EVENT-PAYLOAD |
| Events.SerialEventUnitMove | 0 | listed direct conversions only; nested tables, branch-dependent defaults and exact count not established here | MEASURE-C4G-EVENT-PAYLOAD |
| Events.SerialEventUnitMoveToHexes | 0 | listed direct conversions only; nested tables, branch-dependent defaults and exact count not established here | MEASURE-C4G-EVENT-PAYLOAD |
| Events.UnitMemberOverlayAdd | 0 | listed direct conversions only; nested tables, branch-dependent defaults and exact count not established here | MEASURE-C4G-EVENT-PAYLOAD |
| Events.UnitMemberPositionChanged | 0 | listed direct conversions only; nested tables, branch-dependent defaults and exact count not established here | MEASURE-C4G-EVENT-PAYLOAD |
| Events.UnitTypeChanged | 2 | UNKNOWN: Lua producer copies input bytes without terminating NUL into uninitialized storage | MEASURE-C4G-UNSAFE |
| Events.WonderTypeChanged | 0 | UNKNOWN: Lua producer copies input bytes without terminating NUL into uninitialized storage | MEASURE-C4G-UNSAFE |

UnitTypeChanged has two retained debug-action producer sites. Its fixed-buffer reader, and WonderTypeChanged, copy bytes without establishing a terminating zero; a deterministic string-tail result cannot be inferred. AILeaderMessage has an empty reader for a five-field native payload. These are explicit UNKNOWNs, not successful vectors. None of the thirteen partial producers has an exact corpus producer invocation; native subscriptions/delivery remain contracted.

Other bounded domains remain intentionally distinct: RequestYieldDisplay radius is unspecified outside mode 8; UnitDataEdited oversized keys/counts and malformed tables are unqualified; string truncation counts bytes where specified, not Unicode characters by default. Do not zero-initialize unspecified fields to create a claimed match.

## Proposed evidence, in dependency order

| Proposal | What to resolve | Safe evidence and acceptance condition |
|---|---|---|
| MEASURE-C4G-CALLTARGET | Computed calls, Lua factory/metatable methods, public-core receiver aliases | First inspect the selected source and its enclosing assignment/parameter flow. If still unresolved, record actual receiver owner/type and target at the call in an authorized own-client run. Link source/hash/site ID; never infer from method spelling alone. |
| MEASURE-C4G-RECEIVER | XML/instance candidate links, shadowed or reused locals, inherited overrides | Record actual context/template and handle type at each candidate site in a fresh generation. Preserve nil and Lua-table receivers. Promote only observed or statically proven sites, retaining the remaining candidates. |
| MEASURE-C4G-BINDING | Nine return/edge clauses and helper-dependent arity/domain | Finish bounded static helper paths where safe; otherwise propose a side-effect-free supplied-state adapter observation with explicit arguments and exact Lua result count/types. Unsafe/hanging/native external actions are excluded. |
| MEASURE-C4G-EVENT-PAYLOAD | Thirteen structured producer adapters | Follow each producer reader and nested table decoder by area, separately from native delivery. If static evidence cannot settle a branch, retain the branch UNKNOWN and request a safe authorized observation of the boundary. |
| MEASURE-C4G-UNSAFE | Uninitialized event tails, empty producer readers and nonadvancing UTF8 path | Establish the safe compatibility domain or retain explicit unsupported behavior. Never emulate uninitialized memory, overrun a fixed buffer or run a known hang for a measurement. |
| MEASURE-C4G-UI-PHASE | Queue drain, pending modal removal, framework completion, native event callback order | Fresh source/core generation; timestamped init/input/update/event/shutdown ledger with retained support context. Keep Call, CallImmediate and Dispatch separate. Later original-reference phase requires owner authorization and the Steam restart gate. |
| MEASURE-C4G-ANIMATION | Driver cadence, initial phase, reentrancy and accepted visible animation | Compare declared input/time sequence and drawable state before accepted-frame comparison. Concrete Slide/Scroll/Flip application is qualified; no hidden tick loop or frozen timestamp. |
| MEASURE-C4G-WORLD | Loaded camera/world/grid conversion and resource lifetime | Qualified C6 provider, actual map/camera/orientation/height/wrap and texture generations; no-map fallback only when the real state is no map. |
| MEASURE-C4G-SERVICE | Live session/cloud/leaderboard/replay rows and platform effects | Use actual read-only provider state or documented supplied fixtures with exact field/absence semantics. Unreached leaderboard and replay requirement row details remain a provider gap despite known outer return tables. |
| SOURCE-C4G-WINNERS | Active ModFiles order, imports, IncludeFileList and Shared collisions | Owner profile/source registry receipt proving eligibility and winner per logical path. The 622 supplemental declaration witnesses establish ownership only, not active precedence. |
| A6-RENDERDOC / Astra M2 | Independent original-reference phase, compositing and all-pixel comparison | Blocked until owner restarts Steam without admin. No original game/engine is launched by C4g. Later authorized capture must preserve clock differences and real viewport. |

## Existing boundaries retained

The C4e UNKNOWN crosswalk is in [c4g-contract.md](c4g-contract.md). It retains stale/cyclic handle and malformed-value domains, resource lifetime, current provider values, GameInfo generation, active source winners and native phase. C4g closes registration/adapter clauses, including all 58 adjacent UNKNOWN spellings and both PARTIAL replay spellings, only for the documented bounded paths.

The named CL-C4G dependencies in [c4h-handoff.md](c4h-handoff.md) remain required. In particular: unit-combat enumeration; real PreGame slot/name/status/seed interfaces; selected Unit/City/Deal identity; R12-RESEARCH-TUPLE; remote wait; the core date transform `number #`; ArtInfo registry order; actual minimap texture and C6 conversion. These are not client-authored gameplay rules.

C4f also retains geometry/assets and observation gaps: overlapping default TopPanel labels, clipped notification titles, an empty minimap, absent eligible LeaderPortraits64_DLC_04.dds, no selected-unit content, and clock-region variation. Completing API names does not establish visible coverage or accepted owner pixels.

No native execution, implementation conformance run, fresh context/addin run, original-reference measurement, GPU capture or full ABI proof was performed here. The last measured 77/125 and 0/22 remain unchanged.
