# M2 contract families and ledger guide

ANALYST C4a, mandate 14a. C4b receives this specification, the existing C2
contracts and the owner's identified corpus. Native analysis artifacts are
not implementation inputs. Start with [the M2 acceptance contract](m2-hud-contract.md).

## New bounded rules

Counts refer to numbered rule groups, not resolved API methods, tested native
paths or first-frame coverage. A resolved rule applies only within its stated
preconditions. UNKNOWN rows have measurement proposals and no passing vector.

| Family | Kind | CORPUS | CORPUS-public | DATA | BINARY | UNKNOWN | Vectors |
|---|---|---:|---:|---:|---:|---:|---:|
| [C4-LOAD](contracts/C4-LOAD.md) | activation/context providers | 3 | 0 | 4 | 2 | 1 | 8 |
| [C4-EVENT](contracts/C4-EVENT.md) | init/notification transport | 6 | 0 | 0 | 5 | 2 | 13 |
| [C4-STATE](contracts/C4-STATE.md) | loaded UI state providers | 3 | 0 | 0 | 9 | 2 | 16 |
| [C4-MINIMAP](contracts/C4-MINIMAP.md) | frame metadata/providers | 4 | 0 | 0 | 3 | 2 | 8 |
| [C4-PROGRESS](contracts/C4-PROGRESS.md) | computational control state | 2 | 0 | 0 | 7 | 3 | 23 |
| [C4-TEXTBUTTON](contracts/C4-TEXTBUTTON.md) | computational XML state setup | 1 | 0 | 0 | 3 | 2 | 10 |
| [C4-CORE](contracts/C4-CORE.md) | in-process core exposure | 6 | 0 | 1 | 0 | 2 | 6 |
| **Total** | **73 groups** | **25** | **0** | **5** | **29** | **14** | **84** |

All provider families have at least three vectors; both computational
families have at least ten. Synthetic state and query rows are explicit
fixtures, not observed T128 values. Lua null is represented by JSON null in
result arrays, with result count distinguishing one nil from zero returns. C4-CORE push-bridge
fixtures instead count values pushed onto the Lua stack; the C++ methods
return void.
Named font/color fixture values are already resolved distinct provider
objects; these tests do not redefine the C2 parsers. Progress extents are
logical units after layout and before scale. Native pixel behavior was not run.

`contract_vectors.py` now registers C4 and selects the M2 asset manifest for
C4 files while retaining the M1 manifest for C2 files. Validation reports
**34 families / 791 vectors**, including all **707 original vectors unchanged**.
Its self-test covers 34 synthetic family sets and 36 rejection cases.
Neither check executes the UI or proves native conformance.

## Reuse the contracted framework

These 27 families remain unchanged. A namespace appearing in the frontier
does not invalidate its existing contract, and does not make every unlisted
member resolved. Apply the exact named rule before extending coverage.

| Existing families | M2 use / limit |
|---|---|
| C2-ENV, C2-LIFETIME | context Lua environments, registries, callbacks and destruction |
| C2-DEFAULTS, C2-LOAD | XML defaults, mount eligibility, companion/include resolution and hidden eager construction; add C4-LOAD's session inputs |
| C2-LAYOUT, C2-STACK, C2-SCALE | anchors, dimensions, stacks, clipping and P2 physical conversion |
| C2-TEXT, C2-LOCALE, C2-STYLE, C2-TEXTURE | fonts, strings, color/style resources, images and sampling; additional progress/TextButton rules are bounded |
| C2-INPUT, C2-POPUP, C2-EVENT, C2-TIME | input/context routing, popups, specifically contracted event transports and time; no inferred universal event schedule |
| C2-INSTANCE, C2-EDIT, C2-SCROLL, C2-TOOLTIP | dynamic instances, text entry, scrolling and tooltip support, including hidden windows |
| C2-GAME-menu, C2-NET-menu, C2-MOD-menu | reuse resolved providers; menu-state behavior is not a loaded-game default |
| C2-PREGAME-menu, C2-OPTIONS-menu, C2-GAMECORE-exposure | settings, profile storage and environment exposure; CL2 provides actual loaded game objects |
| C2-DB, C2-AUDIO-menu | database/provider precision and contracted audio surfaces; cached rows are DATA, not new game rules |

## Navigating the source frontier

- `m2-callsite-sources.json`: source index to path, original-byte SHA256 and
  size; caller index to lexical function name/declaration line; phase labels.
- `m2-exe-api-calls.json`: 830 distinct lexical provider expressions and
  5,143 reference sites. `name` indexes its names array; `source`, `caller`
  and `phase` index the shared source document. `operation` separates calls
  from member reads. Namespace/member spellings can include unresolved chains.
- `m2-event-callsites.json`: 1,614 subscription or Lua-origin event sites,
  source argument spellings and lexical enclosures. Anonymous bodies are
  omitted. This is not an engine event trace.
- `m2-gamecore-calls.json`: binding index to registered core symbol and its
  registration source/line; each site links to caller and source. Separate
  receiver-gap files retain ambiguous method names without inventing types.

Phases mean lexical enclosure only: `chunk-conditional` may be behind an
unmet branch; `init-event-direct` is directly in a SequenceGameInitComplete
body; `function-not-proven-at-first-frame` may still execute via another call.
None is a runtime reachability result. File-level aliases are conservative
candidates, not flow-sensitive type proofs. The parsed envelope has 260 Lua
files; 199 contain resolved core-reference candidates. Dynamic names,
conditional includes and alternate import winners remain measurement gates.

## New EXE provider routing

| Surface | Contract / remaining frontier |
|---|---|
| Modding.GetActivatedModEntryPoints, GetEvaluatedFilePath | C4-LOAD-03/04; existing Modding iterator/exposure rules still apply |
| Events.SequenceGameInitComplete | C4-EVENT-02/03 transport; producer sequence remains UNKNOWN |
| UI.RebroadcastNotifications | C4-EVENT and C4-CORE; native wrapper selects active player, core owns notification update |
| UI.GetHeadSelectedUnit/City, GetSelectedUnitID, GetScratchDeal | C4-STATE-01–04 and C4-CORE object pushes |
| InStrategicView, GetGameViewRenderType, UI.IsLoadedGame/GetCurrentGameState/GetInterfaceMode/IsCityScreenUp, IsGameCoreBusy | C4-STATE-05–08; actual first-frame values need capture |
| UI.GetUnitPortraitIcon/GetUnitFlagIcon | C4-STATE-09 numeric fallback route; owner overrides/userdata remain UNKNOWN |
| UI.RequestMinimapBroadcast, GetStrategicViewOverlays/GetStrategicViewIconSettings | C4-MINIMAP; native texture and scheduling remain UNKNOWN |
| ContextPtr and control instances | reuse C2 first; C4 progress/TextButton cover additional bounded behavior; unlisted control methods require MEASURE-C4A-CONTROLS |
| OptionsManager, UI option/input queries, remaining UI helpers | existing exact C2 rules plus MEASURE-C4A-API/STATE for loaded-only behavior; never blanket zero/nil success |
| WorldView, camera/plot conversion, world anchors, minimap texture handles | providers may be called during load despite map pixels being excluded; MEASURE-C4A-API/MINIMAP |
| Remaining engine-fired Events | [partial ordering and payload frontier](m2-event-sequence.md); MEASURE-C4A-EVENTS |

The normative division is explicit rules versus UNKNOWN proposals. There is
no claim that 830 expressions, 73 rule groups or a successful schema check
constitute a complete executable HUD provider implementation.
