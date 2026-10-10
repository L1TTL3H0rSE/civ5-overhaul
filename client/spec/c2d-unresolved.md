# C2d unresolved ledger and following frontier

ANALYST under 14a, 10 October 2026. C3e receives `client/spec` only. The
analysis/specification pass can finish while native runtime acceptance remains
open. This ledger proposes later measurements; it authorizes no game, engine,
original DLL, process-memory observation, installed-file change or live probe.

## What the supplied C3c evidence establishes

C3c completed shown MainMenu and RestoreUI, but only 22/45 eager contexts
(21 diagnostic-free). Its 123 diagnostics consist of Lua.execute 47,
InStrategicView 28, include 24, Locale.ToLower 8, SetToolTipString 6,
BuildInstanceForControlAtIndex 3, Path 3, Locale.Compare 2,
Locale/XML.String 1 and GetSupportedLanguages 1. These counts overlap in
cause: they are not 123 independent API contracts.

The 24 include failures are three nested records in each of **eight**
contexts: two LoadGameScreen plus three setup roots and their three
SelectCivilization children. The named entry includes resolve, their hashes
match installed sources, and execution reaches the EUI tooltip library's
missing Locale.ToLower member. There is no trace evidence here for a bad
include path or a new environment per include. The brief's nine-context
description does not match this frozen trace. All 23 incomplete contexts are
enumerated in the [C3e handoff](m1-main-menu-contract.md#ordered-c3e-implementation-and-execution-handoff--c2d).

The three GAMECORE-exposure failures retain their expected values. Native
InStrategicView is a function at the menu; unchanged EUI consequently returns
component-table colors. Packed numbers in the C3c fixture expose its missing
global. This resolves the expectation review, not the implementer's failures:
C2d did not change or execute that implementation.

## Next calls, with their actual reachability

Each row below is CORPUS unless a named existing BINARY contract is cited.
Rows describe the branch after the current blocker, not a claim that C3c
already executed it. A member read/capture is distinct from a function call.
The S/M/X/L1/L2 routes are defined in the ordered handoff.

| Context / trigger | Following frontier in source order | Contract and boundary |
|---|---|---|
| OptionsMenu_FrontEnd after line 78 | GetSupportedSpokenLanguages (79), four GetVolumeKnobIDFromName calls (83–86), GetVolumeKnobValue (515–518), ToPercent (520–523), language entries in BuildPulldowns (1530–1544), GetCurrentLanguage/GetCurrentSpokenLanguage and audio values in UpdateOptionsDisplay (754–765), invoked at 1663–1664 | C2-LOCALE-12–16 and AUDIO-menu. Existing OPTIONS-menu and GAME-menu mode/capability contracts still apply. Current audio/language state must be a named input. `game-dlc:UI_4K/Fonts/OptionsMenu.lua` is the source for these line numbers. |
| EUI_tooltip_library in S/M/X, each SelectCivilization, L1/L2 | ToLower and ToUpper captures (49–50), UI.GetHeadSelectedCity/GetNumCurrentDeals/LoadCurrentDeal captures (58–60), UI.GetScratchDeal call (70) | LOCALE-11, LOAD-22/23 and GAME-menu-12. The three captures are EXE exports; invoking their gameplay behavior is a separate DLL/state boundary. With Game=nil the calls guarded at 71–76 do not execute. Source `game-dlc:UI_bc1/Core/EUI_tooltip_library.lua`. |
| Return from PopulateUniques include | EUI.GetHelpTextForUnit/Building/Improvement captures (16–18), ContentManager.IsActive (38), localized unknown label (41), query/unique-icon initialization on caller demand | Existing MOD-menu, DB, GAMECORE-exposure and LOCALE, plus TOOLTIP. Source `game-dlc:UI_bc1/GameSetup/PopulateUniques.lua:13-50,95-137`. The original Lua uses pcall around extended tooltip generation; preserve any provider diagnostic even if its Lua fallback catches the exception. A fallback label does not make an unsupported provider PASS. |
| Return from UniqueBonuses include, L1/L2 | EUI helper captures (24–27), Vector2 (31), IconLookup (33), unknown label localization (34); extended tooltip formatting when rows are populated | Existing layout/texture/locale rules and new tooltip setters; source `game-dlc:UI_bc1/ToolTips/UniqueBonuses.lua:23-44,65-99`. Dynamic rows depend on actual inputs. Do not load or inspect save contents to manufacture this frontier in C2d. |
| S/M/X SelectMapType after Path at 194 | Modding.GetMapFiles (197), filename filter (203), conditional UI.GetMapPreview (211), IsNilOrWhitespace (217/219/225), filename without extension (222/233), Compare sorting (310/328), LocalizeAndSetToolTip (347/387) | ENV-13–17, LOCALE-09/17, TOOLTIP and existing MOD-menu-19 / GAME-menu-10–14. A .lua preview has zero results; non-Lua preview is a gamecore interface. Source `game-ui:FrontEnd/GameSetup/SelectMapType.lua`. Actual mounted map list and non-Lua result are not established by a filename. |
| S/M/X SelectGameSpeed after indexed construction (68) | IconHookup, Help/Name text, tooltip, Void1/callback registration, stack and scroll layout (69–79) | INSTANCE-12–15 plus TOOLTIP and earlier text/texture/layout rules; source `game-ui:FrontEnd/GameSetup/SelectGameSpeed.lua`. A button's registered callback is not invoked during construction. |
| S/M/X SelectDifficulty and SelectMapSize | Remaining row setters and final stack/scroll calculations after the six tooltip failures | TOOLTIP plus existing instance/layout rules; `game-ui:FrontEnd/GameSetup/SelectDifficulty.lua:52-67`, `SelectMapSize.lua:144-171`. Recheck every row and route, not one representative context only. |
| InstalledPanel and PremiumContentScreen after Compare | Complete sorting, remaining instance rows, condition/capability queries and layout | LOCALE-09/10 plus existing MOD-menu/INSTANCE contracts; `game-ui:FrontEnd/Modding/InstalledPanel.lua:39,194-205,909-910`, `game-ui:FrontEnd/PremiumContentMenu.lua:53-149`. Do not substitute empty installed-mod/DLC lists to avoid the branch. |
| Tooltip manager bootstrap | Load ToolTips XML/Lua, RegisterBasicControls; any later ToolTipType declaration/GetTypeControlTable/SetToolTipType/SetToolTipCallback | TOOLTIP-02–10. The six observed C3c failures themselves are string setters. The other requested tooltip APIs are native supporting contracts with isolated vectors, not fabricated claims that each already appears in the C3c provider trace. Track the support context separately from the original 45. |
| Actual Options navigation, not eager construction | LookupLanguage (302/305/310), SetCurrentLanguage (562), SetCurrentSpokenLanguage (1092), SetVolumeKnobValue and SaveAudioOptions | `game-dlc:UI_4K/Fonts/OptionsMenu.lua`. Language switching/reload/persistence and audio change scheduling are P1/next navigation. Programmatic SetValue/SetCheck and callback registration must remain silent. These bodies need no synthetic interaction to finish M1 construction. |

This is a source-derived following frontier. It is not a proof that no further
call will appear after branch/data-dependent work; C3e must retain and report
the next actual unsupported call rather than erase it with a success stub.

## New measurement proposals

| Proposal / rules | Later Astra observation | What remains UNKNOWN |
|---|---|---|
| MEASURE-C2D-LOCALE; LOCALE-18 | Before Options, log active Type/DisplayName, both full language arrays, current spoken record and resource/database identities. Under separately authorized probes compare equal/reversed pairs, composed/decomposed accents, ß/SS, dotted I, format-like text, percent rounding boundaries and multi-language order. Observe switching separately. | Live registry versus cached DATA, uncommon collation/case/invalid-text behavior, rounding ties and locale change/reload/persistence. The installed ICU resource and en_US bounded vectors are resolved without claiming runtime coverage. |
| MEASURE-C2D-AUDIO; AUDIO-menu-09 | Record readiness and all four names/IDs/values at menu entry and Options construction; later observe a real slider action, getter timing and explicit save, comparing only the four whitelisted persisted fields. | Device/model readiness and live values, setter scheduling/coercion, floating persistence boundaries, playback/mixer behavior. No settings write or sound playback is part of C2d. |
| MEASURE-C2D-ENV; ENV-18 | Record type(InStrategicView), call arity/result at FrontEnd and pure Path results for a labelled matrix. Keep active-game view transitions separate. | Non-ASCII extension matching, malformed strings/arguments and exotic path roots; active-game view transitions are M3 scope. Presence of the cold global function is resolved statically. |
| MEASURE-C2D-TOOLTIP; TOOLTIP-11 | On a plain string and a registered type, log control identities, configured delay, actual hover/exit timestamps, callback payload/order, setter replacement while hovered and resulting frames. Use an authorized disposable context for duplicate-name/lifetime/error cases. | Display timing, positioning/clamping, wrapping, animation, callback invocation payload and unusual registration/destruction cases. Cold storage/registration/hidden creation are resolved. |
| MEASURE-C2D-INSTANCE; INSTANCE-16 | In a separately authorized disposable context, insert at 0/interior/count and record before/after direct-child order, owner, output table and result arity. | Invalid index/failure policy and wrapper identity/error details. Do not risk negative/out-of-range probes against the ordinary owner session; no clamping expectation is supplied. |
| MEASURE-C2D-LOAD; LOAD-24 | In a fresh generation, record all include source/hash/stage events, provider captures/calls and environment identity; record scratch-deal and actual map-preview inputs/results without starting a game. | Full native execution closure, partial-state recovery details and live dynamic provider data. C3e can first test its own declared profile, but that does not become a native reference. |

No UNKNOWN rule appears as a passing executable vector. Invalid or unmeasured
behavior is not assigned an invented default merely to raise completion counts.

## Existing Astra gates that C2d does not close

- C2/C2b source activation/mount precedence in the owner's session, reload and
  context generations, real map-preview/gamecore correspondence and scratch
  object availability.
- C2c live FrontEnd database versus last-game caches, pregame state, display
  mode/capability/cache correspondence, indirect activation events and queued
  event delivery timing.
- EULA Unicode wrapping, mixed-font/complex text and tooltip display pixels,
  interaction/IME, reference capture and all regional M1 comparison criteria.

See [c2c-unresolved.md](c2c-unresolved.md) and the existing M1 reference section.
EXE UI registration, CvLocalization data processing and pure path helpers do
not establish M3 gamecore execution or full compatibility. Native acceptance
remains NOT VERIFIED even if C3e later completes every eager context and vector.
