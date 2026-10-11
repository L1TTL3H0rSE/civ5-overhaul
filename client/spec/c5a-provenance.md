# C5a provenance and verification

ANALYST under mandate 14a. Worktree `civ5-c5a`, branch `codex/C5a`, base
`ce74fdd3809e373035731e5686d719703670c3b2`. C5b receives **client/spec only**.
No client implementation, gamecore implementation or decompiled code is part
of this handoff. All claims are bounded by source/profile/area and by the
unresolved questions; no original-client runtime conformance is asserted.

## Evidence hierarchy and identities

Read the mandate's decisions 53–60, §8n/8ag/8ai and §9a/9b, HANDOFF, M2/C4b
handoff and the existing contracts before defining the M3 delta. Reused the
M2 source/callsite/asset ledgers and UI API catalog, then inspected turn Lua,
mod data, DLL Lua bindings and net-message/notification/turn sources. Static
executable analysis was confined to unresolved turn-provider areas. Runtime
questions became Astra measurement proposals; no static result substitutes for
the original game's event schedule.

`c5a-source-identities.json` records original-byte SHA256/size for 56 freshly
read corpus/interface files, inherited specification/callsite inputs, owner
reference files, save inputs, the original executable, committed CL3 inputs,
the cold data snapshot and all 42 pre-existing vector files. Source selection
is still subject to M2's activation/override gates. CRCRLF/CRLF/CR each count
as one newline when quoting source lines; the hashes are over unnormalized
bytes. Inherited repository identities were captured before the C5a reporting
additions. A filename or matching symbol alone is not identity evidence.

Aliases in the family tables:

| Alias | Meaning |
|---|---|
| CP ActionInfoPanel/ChoosePantheon/ChooseReligion/InGame/WorldView | `mods/(1) Community Patch/Core Files/Overrides/<name>.lua` |
| CP EventChoicePopup/EventChoicePopupCity | `mods/(1) Community Patch/Core Files/New UI/<name>.lua` |
| EUI UnitPanel/NotificationPanel/CityView/SocialPolicyPopup/TradeLogic | `mods/(3a) VP - EUI Compatibility Files/LUA/<name>.lua` |
| EUI TechTree | `mods/(3a) VP - EUI Compatibility Files/ImprovedTechTree/TechTree.lua` |
| EUI TopPanel | `mods/(3a) VP - EUI Compatibility Files/ImprovedTopPanel/TopPanel.lua` |
| CP CoreNewMissions.xml | `mods/(1) Community Patch/Database Changes/Misc/CoreNewMissions.xml` |
| CP/VP WorldView | Both CP Overrides/WorldView.lua and `(2) Vox Populi/Core Files/Overrides/WorldView.lua`; inherited resolver question remains. |
| vp | Open `CvGameCoreDLL_Expansion2` source tree, exact roots in the identities manifest. |
| vp-util | Open `CvGameCoreDLLUtil/include` interface headers. |
| CL3@commit:path | Open project source obtained from that committed Git object; never the CL3 working tree. |
| m2-* callsite ledger reference | Lexical reachability in the inherited named ledger, with concrete sample source/line/expression in the command map. Not proof of runtime execution. |

The C5a action inventory classifies 109 semantic groups: 88 2D-complete and
21 world-dependent. Grouped symbols and conditional choices are explicit.
The command map has 205 entry-point/variant rows, with 15 bounded mappings,
176 ABI-gap rows, 6 client providers and 8 map providers. These denominators
are different from action groups and runtime button counts. The 46-name
Network.Send lexical frontier accounts for 42 gameplay names and four excluded
SP-turn-independent names; it does not claim full dynamic-call coverage.

## Owner-save evidence

| Read-only input/reference | SHA256 |
|---|---|
| AutoSave_Post_0128 BC-0800.Civ5Save, 1,842,543 bytes | 613bc25e528579afc21fa44181edf2b6e74ef301cef72b426ccd04f2e04a2fff |
| astra-cl0-20261010.Civ5Save, 1,983,032 bytes | 020749c8b98913a56c646bc8bdae2745b22d425b9f9ae82f0245c36e040fa25e |
| CL0 game-status.md | 470506e1283ba80d44d88dd593b1f7772abd6a6ce39f59bf5923d218c79d5a9f |
| CL0 05-load-resume-france.jpg | 9f2c6d19db4c45b418a216b4ac767b9d5280fa145dcb184b2f542b3d0e116329 |
| CL0 06-loaded-T129.jpg | 309779b7560792900a79d707aadbff978db6e19d4c4e142dcef70a480fe7316d |

Save bytes were hashed before use and again at verification; neither file was
parsed or loaded. The historical report and inspected screenshots establish
T128→T129 resume and seed the human script. They do not expose native event
payloads. The cold Civ5DebugDatabase copy has SHA256
`0feb99dc6dd96975aa9d66f556ac7e7a02853ecc27ed38ec15f8dfac3f1fe65c`,
8,223,744 bytes, and lacks CustomModOptions. Its action/hotkey rows are discovery
DATA only, not the owner's active modded action registry.

## Committed engine ABI refresh

Initially examined `b58199391329cc92c443bfeb6a0b5bdc1f7ae136`; final committed
snapshot is `b798d5e7ddbf5ac3626627cd7296bf846db732ee`, still provisional until
merged. Read with `git show` and compared committed objects only. No CL3
working files, build/run tree or private analysis was read.

| Final committed input | SHA256 |
|---|---|
| host/core/civ5core64.h | 93f3b25728b7cd026de4d441a88d3b0dae8ab9295456a156c774a4d89a1ae01a |
| host/core/README.md | 1bb2fb885821eff168d367092addbb099e605f2cdd0a65691e8298f2f27af902 |
| host/core/commands.h | 7ec7dbebce3294f8f7c7d518bf57fa9d68b4d1cdcc09018978bf8baf30e10106 |
| host/core/events.h | 430ef9473f95faddc8300e97a9b688920f3cfa6ec9eb21a20e5bd3e1e4d1e3b2 |
| stand/evidence/cl3-turn-in-process.json | b9e8e303773849ab481f9f70e8bdef54fd49ef7797fbfce41e48eb86c12f9b7e |

The refresh changes README and the visible-target comment in commands.h, not
the examined command/ABI behavior. It adds committed probe evidence. CL3's
`full-turn-1` records PASS for an engine-only Post T128 resume followed by a
T129 human script ending at T130, and standalone host replay. That script uses
Forge, movement and skips; it differs from CL0's Library and fortification.
Its 79,568 raw records include 5,257 engine, 7,127 UI, 67,184 GameEvents and zero
LuaEvents. Those are **CL3-reported** counts for its probe, not original-client
deliveries or C5a execution. Zero LuaEvents is compatible with its absent full
gameplay mod Lua context stack. C5a did not rerun or independently qualify the
engine probe. Raw events include full-world data; legal-move omissions can
inherit invisible-blocker effects and are not a proven fog-safe preview.

## Original-client static areas

Target: installed `CivilizationV_DX11.exe`, 16,982,584 bytes, SHA256
`5676bbd768f03f5a3b35bacbd9bddb1aa2e1610ed7bf47da14edc15d685c27bf`.
Used existing Ghidra 11.0.3 with JDK 17 and a copied prior UI project. No download,
target execution, patching, CEG work or live-process memory access occurred.
Private intermediate files are excluded from the implementer handoff.

| Area ID | Static question | Bounded result |
|---|---|---|
| UI-C5-NET | Lua Network research/policy send bridge | Argument conversion/order and zero Lua results for these two sends only. |
| UI-C5-SELECTION | UI.SelectUnit and SetInterfaceMode bridges | Unit decoding, boolean/optional-integer flags and forwarding; full state/event side effects unresolved. |
| UI-C5-NOTIFICATION | Activate/remove provider bridges | Integer lookup argument, zero Lua results; native permission-before-dismissal path, bounded SP interpretation. |
| UI-C5-TURN-EVENTS | Named active/remote/player/status/blocker event objects | Examined methods, queued/immediate routes and exact delivery arities/types; no total runtime order. |
| UI-C5-DIRTY-EVENTS | Six named dirty event transports | Zero Lua arguments on those delivery routes; dirty-bit producer mapping/coalescing unresolved. |
| UI-C5-NOTIFICATION-EVENT | NotificationRemoved delivery | Two Lua numbers; NotificationAdded reuses C4's seven-argument contract. |
| UI-C5-SELECTION-EVENT | UnitSelectionChanged delivery | Five integers and two booleans; native coordinate population unresolved. |
| UI-C5-POPUP | Popup/Shown table transport and Processed linkage | Thirteen named typed fields and bounded array defaults; producer conversion/queue lifecycle remains partially source-specific/UNKNOWN. |

Eight bounded headless passes produced 172 named private decompilation outputs
(some helper functions are shared across events). These are analysis units,
not 172 independently resolved API functions. The tables and vectors contain
behavior only, no addresses, offsets, disassembly, decompiled implementation
or translated native pseudocode.

## Rule groups and vectors

| Family | Kind | CORPUS | DATA | BINARY | UNKNOWN | New vectors |
|---|---|---:|---:|---:|---:|---:|
| C5-COMMAND | computational | 8 | 0 | 1 | 1 | 28 |
| C5-INPUT | provider | 4 | 1 | 0 | 1 | 10 |
| C5-SELECT | provider | 4 | 0 | 2 | 1 | 12 |
| C5-TURN | computational | 8 | 0 | 0 | 1 | 32 |
| C5-EVENT | provider | 2 | 0 | 6 | 1 | 25 |
| C5-DIRTY | computational | 4 | 0 | 0 | 1 | 14 |
| C5-POPUP | provider | 4 | 0 | 1 | 1 | 15 |
| C5-NOTIFY | computational | 6 | 0 | 1 | 1 | 20 |
| Total | 8 families | 40 | 1 | 11 | 8 | 156 |

There are 60 rule groups, 52 bounded resolved groups and eight UNKNOWN groups.
CORPUS-public count is zero; no web/download dependency was needed. “Resolved”
describes the written rule's bounded evidence, not whole-family conformance.
No passing vector references an UNKNOWN rule.

| Executed check | Result | Limit |
|---|---|---|
| contract_vectors.py --self-test | PASS, 42 synthetic family sets, 40 rejection cases | Validator only. |
| contract_vectors.py | PASS, 42 families, 947 vectors | Schema/references; UI behavior NOT RUN. |
| contract_vectors.py --suite 3d --self-test | PASS, 8 sets, 27 rejection cases | Existing validator regression. |
| contract_vectors.py --suite 3d | PASS, 8 families, 303 vectors | Schema/references; 3D behavior NOT RUN. |
| Pre-existing vector byte identities | PASS, all 42 original JSON files unchanged | 791 default + 303 3D preserved; not rerun native behavior. |
| Specification consistency and scope | PASS, 24 new spec files, largest 368,129 bytes; all action IDs mapped; every non-UNKNOWN rule has a vector | Checks declarations/references, allowed paths, unchanged H1 and inherited report content; no behavior driver. |

Only the allowed family registry, rule-name discovery and M2 asset selection
were extended in `contract_vectors.py`; validation guarantees were not weakened.
The eight new families each exceed their required provider/computational vector
minimum. Generated input/expected values are synthetic contract fixtures.

## Resource gate and limits

Before every Ghidra process, checked system free commit using the requested
Win32_PerfFormattedData_PerfOS_Memory calculation. Eight admissions, minimum
21,782.34765625 MiB, all above 6,144 MiB. **Waits: 0.** Java heap capped at 3G,
two analysis/GC/compiler threads. Each headless process finished; no monitor
was started or left running, and no process was killed.

No game, engine, launcher or client launch; no builds; no installed game/mod/save,
fixture, pin, reference bundle, VP source, main tracked file or other worktree
mutation. No `.env` read. The only explicitly authorized write outside this
worktree is the owner's C5a pipeline status. Local commits only; no push/merge.
Own HANDOFF/REPORT updates are the requested reporting exceptions to spec-only
outputs. Private static scripts, project, logs and data copy stay ignored.

Execution of schema checks is reproducible from the committed spec. Native
runtime repeatability and original-client conformance are NOT RUN by C5a.
Coverage is the declared static inventory/areas, with Q01–Q12 and G01–G12 still
bounded as documented. Canonical M3 acceptance remains blocked on those actual
dependencies, especially fortify/UI-state/notification/production semantics.
