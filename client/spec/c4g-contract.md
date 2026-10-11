# C4g — M2 native UI surface contract

**ANALYST under decision 14a. C4h receives client/spec only.** Launch base is main `1e40793` (C4f included), worktree `civ5-c4g`, branch `codex/C4g`. This is the native-area closure pass; no client or host implementation and no game/engine execution are part of this deliverable.

## Surface and corpus

[m2-ui-surface.json](m2-ui-surface.json) is the machine-readable entry point. Follow its hashed numbered parts; every file is below 1 MiB. Native entries carry receiver/namespace, argument conversions and stack arity policy, return shape, effects/rule reference, provenance and separate exact/candidate corpus counts. The call-site parts preserve all 435 source identities and every lexer-recognized call, with an independent parenthesized-call audit. XML inspection found no inline Lua calls in the 168 selected XML sources.

The inventory contains **1458 effective entries across 63 receiver/namespace areas**, including 318 typed descriptor rows, 256 native event objects, 72 forwarded runtime members, six dynamic protocol slots and five returned callable protocols. The 256 event objects expand into seven named operations plus __call each; they are counted as objects in 1458, not as eight separate registry entries. The 193 OptionsManager names come from 194 rows, and 256 Events names from 257 rows. Duplicate registrations are recorded. ArtInfo and its internal listener are additional injected data, not callable API names.

**Native enumeration is independent of corpus use.** It includes zero-call entries. Registration tables were read by native area, then crossed with source. The raw closure scan is a discovery/audit tool, not a proof that each nearby string is a correct method name. Qualified registrar boundaries and typed descriptors supply the exported names. Dynamic LuaEvents/GameEvents, database proxies and conditional debug members are protocols, not finite lists of invented names.

| Area | Effective entries |
|---|---:|
| AlphaAnim | 5 |
| AnimControl | 12 |
| Automation | 6 |
| BarControl | 3 |
| ButtonControl | 10 |
| ButtonControlBase | 10 |
| CheckBoxControl | 6 |
| ColorBoxButtonControl | 1 |
| ColorBoxControl | 3 |
| ContentManager | 6 |
| ControlBase | 49 |
| ControlHandle | 3 |
| DB | 8 |
| EditBoxControl | 12 |
| Events | 256 |
| FlipAnim | 1 |
| GameDefines | 1 |
| GameEvents | 1 |
| GameInfo | 2 |
| Globals | 99 |
| GridButtonControl | 7 |
| GridControl | 4 |
| HttpRequest | 3 |
| ImageControl | 10 |
| LineControl | 4 |
| Locale | 32 |
| LuaContext | 16 |
| LuaEvents | 1 |
| Matchmaking | 29 |
| MemTracker | 6 |
| MeterControl | 4 |
| Modding | 64 |
| Network | 79 |
| NetworkSocket | 5 |
| OptionsManager | 193 |
| Path | 11 |
| PreGame | 104 |
| Profiler | 5 |
| ProfilerTimer | 2 |
| PullDownControl | 9 |
| RadioButtonControl | 1 |
| ReplayMapControl | 2 |
| SaveData | 5 |
| ScrollAnim | 5 |
| ScrollPanelControl | 10 |
| SlideAnim | 2 |
| SliderControl | 4 |
| StackControl | 2 |
| Steam | 13 |
| TextButtonControl | 2 |
| TextControl | 11 |
| TextureBarControl | 5 |
| ToolTipManager | 4 |
| UI | 207 |
| UIManager | 34 |
| UserData | 5 |
| WorldAnchorControl | 3 |
| coroutine | 6 |
| debug | 1 |
| math | 29 |
| os | 5 |
| string | 13 |
| table | 7 |

| Call-site disposition | Count |
|---|---:|
| mod-defined | 5630 |
| UNKNOWN | 7666 |
| Lua-defined | 10118 |
| native | 23348 |
| native-candidates | 3984 |

**50,746** lexical call sites: **39,096** have one static native/Lua/public-core ownership resolution; **3,984** retain native receiver candidates; **7,666** remain UNKNOWN with a proposal. Exact native calls total **23,348**, reaching **896** effective entries. None of those 896 has an unresolved normal return-shape clause in this pass. This last fact does not prove complete provider behavior, invalid-input coverage or successful context execution. Native producer qualifications and unsafe domains are separately explicit. The candidates include 1,644 otherwise single-entry instance links whose local names are reused or shadowed; they were not promoted to exact receivers.

The 435 identities comprise 251 Lua, 168 XML, 15 C++ and one header. The extracted InitLuaFramework Lua body remains under its C++ source identity and has a separate virtual-line coordinate and SHA256; its 88 calls do not create a 436th identity. 622 supplemental Lua source witnesses establish declarations without enlarging M2 or selecting an include winner. All selected source hashes matched C4e. Source declaration evidence is not an execution trace; no unexecuted function is labelled dead code.

## Normative interpretation

1. Resolve the actual receiver using the manifest Lua exposure hierarchy; retain concrete virtual overrides. Do not put every method on every control. TextButton, CheckBox, RadioButton, EditBox and animation classes have distinct bindings.
2. Actual Lua stack position includes colon-injected self. Exact-count diagnostics, checked Lua errors and unchecked Lua conversion are different. Zero results, one nil, false, zero and an empty table must remain distinct.
3. Use qualified old C2/C4 rules together with these new families. A new rule closes only its stated receiver/input/state domain. Per-entry UNKNOWN and provider dependencies remain normative; a registration row does not authorize a generic fallback.
4. Keep the real shared core, native control handles, Lua tables and returned service userdata distinct. Core player/unit/city methods remain CORPUS-public/CL dependencies. Copying a core object into a client-authored table changes identity and ownership.
5. Native Events Call/CallImmediate/Dispatch and native-to-Lua delivery are separate paths. Follow the per-event producer clause and delivery tuple. The manifest includes every fixed event name, even where no corpus producer call exists.
6. Restore the complete registration phase, including ArtInfo and the embedded framework listener, before executing unchanged source in a fresh generation. Replaying init into a generation that failed earlier is not the requested lifecycle.

## New family coverage

| Family | Qualified rules | UNKNOWN rules | Vectors |
|---|---:|---:|---:|
| [C4-SURFACE](contracts/C4-SURFACE.md) | 13 | 1 | 39 |
| [C4-HANDLES](contracts/C4-HANDLES.md) | 29 | 1 | 87 |
| [C4-MOTION](contracts/C4-MOTION.md) | 7 | 1 | 21 |
| [C4-UNICODE](contracts/C4-UNICODE.md) | 7 | 1 | 21 |
| [C4-NATIVEUI](contracts/C4-NATIVEUI.md) | 24 | 1 | 73 |
| [C4-SIGNALS](contracts/C4-SIGNALS.md) | 23 | 2 | 69 |
| [C4-SETTINGS](contracts/C4-SETTINGS.md) | 7 | 1 | 21 |
| [C4-PROTOCOLS](contracts/C4-PROTOCOLS.md) | 19 | 2 | 57 |
| [C4-RENDERAPI](contracts/C4-RENDERAPI.md) | 15 | 1 | 45 |

Every qualified rule group has at least three stipulated vectors; every new computational family has at least ten. UNKNOWN rows are excluded from passing vectors. These vectors describe supplied state and observable boundaries; the validator checks schema/references and does not execute native code or prove owner pixels. The original 1332 default vectors, 303 3D vectors and 1068 strategic-view vectors are retained byte-for-byte.

## C4e adjacent spelling closure

Each row below links the earlier UI-C4E-ADJACENT target to its bounded C4g rule and concrete manifest entries. It covers all 58 prior UNKNOWN spellings and the two PARTIAL replay spellings. The eight outer-envelope spellings remain included in native enumeration where registered; their zero-M2-call status is not deletion authority. Existing BOUNDED entries retain their older rules and receive the new per-entry signatures.

| C4e area suffix / spelling | C4g rules | Native receiver areas |
|---|---|---|
| CallParentShowHideHandler | C4-HANDLES-16 | LuaContext |
| ClearCallback | C4-HANDLES-13 | ButtonControlBase |
| ClearString | C4-HANDLES-17 | EditBoxControl |
| EnableToolTip | C4-HANDLES-09 | ControlBase |
| GetAlt | C4-NATIVEUI-14 | UIManager |
| GetControl | C4-NATIVEUI-14 | UIManager |
| GetMouseDelta | C4-NATIVEUI-14 | UIManager |
| GetMousePos | C4-NATIVEUI-14 | UIManager |
| GetNamedContextByIndex | C4-NATIVEUI-03 | UIManager |
| GetNamedContextCount | C4-NATIVEUI-03 | UIManager |
| GetNumChildren | C4-HANDLES-08 | ControlBase |
| GetNumPointers | C4-NATIVEUI-14 | UIManager |
| GetOffsetVal | C4-HANDLES-07 | ControlBase |
| GetOffsetX | C4-HANDLES-07 | ControlBase |
| GetRatio | C4-HANDLES-26 | ScrollPanelControl |
| GetShift | C4-NATIVEUI-14 | UIManager |
| GetTextButton | C4-HANDLES-02 | CheckBoxControl |
| GetTextControl | C4-HANDLES-03 | ButtonControl, GridButtonControl |
| GetVoid1 | C4-HANDLES-12 | ButtonControlBase, EditBoxControl |
| GetVoid2 | C4-HANDLES-12 | ButtonControlBase, EditBoxControl |
| HasMouseOver | C4-HANDLES-08 | ControlBase |
| IsDisabled | C4-HANDLES-08 | ControlBase |
| IsHidden | C4-HANDLES-08 | ControlBase |
| IsModal | C4-HANDLES-08, C4-NATIVEUI-15 | ControlBase, UIManager |
| IsTopModal | C4-NATIVEUI-15 | UIManager |
| IsTrackingLeftMouseButton | C4-HANDLES-13 | ButtonControlBase |
| PopModal | C4-NATIVEUI-15 | UIManager |
| PushModal | C4-NATIVEUI-15 | UIManager |
| RegisterSelectionCallback | C4-HANDLES-14 | PullDownControl |
| RegisterSliderCallback | C4-HANDLES-14 | SliderControl |
| ReleaseChild | C4-HANDLES-04 | ControlBase |
| Resize | C4-HANDLES-23 | ImageControl |
| SetAnchor | C4-HANDLES-11 | ControlBase |
| SetConsumeMouseOver | C4-HANDLES-09 | ControlBase |
| SetDisabled | C4-HANDLES-10 | ControlBase, PullDownControl |
| SetEndVal | C4-HANDLES-24, C4-MOTION-01 | LineControl, SlideAnim |
| SetFGColor | C4-HANDLES-25 | BarControl |
| SetFontByName | C4-HANDLES-19 | TextControl |
| SetHexPosition | C4-HANDLES-27 | WorldAnchorControl |
| SetMapSize | C4-HANDLES-28 | ReplayMapControl |
| SetMask | C4-HANDLES-22 | ScrollAnim |
| SetModal | C4-HANDLES-09 | ControlBase |
| SetOffsetX | C4-HANDLES-07 | ControlBase |
| SetPauseTime | C4-MOTION-06 | AnimControl |
| SetPlot | C4-HANDLES-29 | ReplayMapControl |
| SetShutdown | C4-HANDLES-16 | LuaContext |
| SetStartVal | C4-HANDLES-24 | LineControl |
| SetString | C4-HANDLES-17 | TextControl |
| SetTextureHandle | C4-HANDLES-21 | ButtonControl, ImageControl |
| SetTextureOffset | C4-HANDLES-20 | AlphaAnim, ButtonControl, GridButtonControl, GridControl, ImageControl, ScrollAnim |
| SetTextureOffsetVal | C4-HANDLES-20 | AlphaAnim, ButtonControl, GridButtonControl, GridControl, ImageControl, ScrollAnim |
| SetTruncateWidth | C4-HANDLES-19 | TextControl |
| SetVoid1 | C4-HANDLES-12 | ButtonControlBase, EditBoxControl |
| SetVoid2 | C4-HANDLES-12 | ButtonControlBase, EditBoxControl |
| SetVoids | C4-HANDLES-12 | ButtonControlBase, EditBoxControl |
| SetWidth | C4-HANDLES-24 | LineControl |
| SetWorldPosition | C4-HANDLES-27 | WorldAnchorControl |
| SetWorldPositionVal | C4-HANDLES-27 | WorldAnchorControl |
| SortChildren | C4-HANDLES-15 | ControlBase |
| TakeFocus | C4-HANDLES-18 | EditBoxControl |

The prefix for the table is `UI-C4E-ADJACENT-` followed by the upper-case spelling. Reparent-to-Context is C4-HANDLES-05; SetSize(vector) is C4-HANDLES-06; concrete Slide/Scroll/Flip zero application is C4-MOTION-02/03/04/07. Those close successor clauses of previously BOUNDED methods rather than adding names.

## C4e retained UNKNOWN crosswalk

| Earlier rule | Bounded closure here | Retained boundary |
|---|---|---|
| C4-EXPORTS-07 | Manifest names, ArtInfo registration, render/tool globals | Actual source winners, debug/runtime phase |
| C4-CONTROL-14 | C4-HANDLES receiver-specific overloads and Context reparent | Stale handles, cycles, malformed values, resource lifetime |
| C4-ANIMATION-10 | C4-MOTION concrete application/easing/pause setters | Driver cadence, accepted phase, reentrant/edge sequences |
| C4-OPTIONS-05 | All Options members and C4-SETTINGS cache/commit behavior | Live values and remaining platform apply effects |
| C4-SESSION-10 | Full namespace inventory, public PreGame member links, list/status shapes | Real slot/session state and missing-provider behavior |
| C4-DATA-06 | Retained iterators, scalar/row/exhaustion semantics | Active database generation and malformed filter domain |
| C4-PROFILE-09 | Real framework/ArtInfo registration signal and full API names | Actual init/update ordering and eligible source selection |
| C4-PROFILE-10 | C4h full-generation/context/addin acceptance procedure | Astra phase/pixels and independent reference |
| C4-CALLBACKS-08 | All event names/delivery shapes, native producers, world adapters | Native emission timing, live values and C6 loaded conversion |

## Engine and service dependencies

The named CL-C4G dependencies and their acceptance records are defined in [c4h-handoff.md](c4h-handoff.md). They extend or consume existing CL4, CL3/R12, C6, database, localization, mod-registry and file/audio/session capabilities; they are not permission to add client rules for core behavior.

The expected implementation target is 125/125 clean full context lifecycles and 22/22 actually executed addins after required providers, source winners and fresh initialization are present. C4f remains the last measured result: 77/125 full lifecycles, 78 capture-stage contexts and 0/22 addins. No numeric improvement is claimed from this analyst pass. [c4g-unresolved.md](c4g-unresolved.md) records each remaining clause/proposal; [c4g-provenance.md](c4g-provenance.md) records evidence and verification.
