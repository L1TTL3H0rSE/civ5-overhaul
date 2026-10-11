# C4b open questions

Decision 59 resolves the former deployment stop: M2 explicitly builds with
the copied CL2 Lua import library and deploys that bundle's Lua DLL. The
default build path stays unchanged. C4b independently repeated the initial
M1 checkpoint: 707 PASS, self-test PASS, three P2 frames `8f206612…`.

## Source and registration frontier

The frozen nine-mod declaration contains 47 missing imported paths and 24
different-byte duplicate import names. Diagnostics retain every candidate;
the loader refuses unresolved winners. MEASURE-C4A-SOURCES must establish
actual activation/import order and evaluated paths. An installed descriptor
or Enabled row alone does not establish that order.

The private M2 session registry uses the nine exact ID/version pairs selected
by the owner. It is separate from both the untouched persisted input and M1's
private database. Its Activated flags are session inputs, never inferred
from Enabled. This does not claim a captured native activation transcript.

## Public core ABI frontier

The supplied `host/core/civ5core64.h` exposes open/load/attach/close, but no
selected City/Unit/Deal push bridge or notification rebroadcast/update and
core-to-client callback transport. What client-facing ABI will CL2/CL3 supply
for these routes, including ownership and callback lifetimes? C4b must not
replace them with gameplay tables, an invented notification list or a
cold-menu null scratch deal.

`RegisterScriptData` and `InitLuaFramework` are separate in the public VP
source. The latter owns the Threads/VPUI bootstrap and the caught missing
VPUI_loader path. How is that framework connected to the attached client
root? A missing LoadNewContext request remains an error; historical counts
of two failed requests must not be replayed as engine behavior.

M2 currently shares one MapModData guard table across its context environments
to execute the installed EUI/VPUI existing-value guards. M1 keeps its existing
profile behavior. Native cross-context identity is still C2-ENV-06 UNKNOWN;
this candidate identity must be included in MEASURE-C4A-SOURCES/ENV.

## Remaining control and acceptance gates

Bounded percent arithmetic does not resolve C4-PROGRESS-11 raster, UV/crop,
shadow or Meter shader behavior. Those draws require the additional contract;
recognizing the XML control or passing numeric vectors is not pixel coverage.
TextButton color-layer/state transitions beyond the bounded XML rules remain
MEASURE-C4A-CONTROLS.

Native first-frame phase (T128 versus automatic T129), full engine emission
order, minimap metadata, expected region geometry and independent world/HUD
compositing remain the C4a Astra gates. Conformance is NOT VERIFIED until that
independent reference exists. A client lifecycle event trace is candidate
behavior, not a captured native engine sequence.

## Observed frontier after the 11 October restart

The real CL2 save load and attachment now execute in the client process:
T128, active player 0, map 166x118. The run attempts 125 in-game contexts;
24 complete without caught failures or diagnostics. ToolTips is one additional
clean support context. These counts describe this candidate execution, not
the 183-instance conditional native envelope.

1. **Scratch deal is the first provider frontier.** There are 67 failed
   `UI.GetScratchDeal` calls, beginning in `InGame/CivilopediaScreen` at
   `mods/(3a) VP - EUI Compatibility Files/LUA/EUI_core_library.lua:42`.
   C4-STATE-04 requires a core-pushed Deal. Which public ABI returns/pushes
   the actual scratch deal, with which lifetime? The current five-function
   CL2 ABI has no route. This stops EUI includes and therefore the TopPanel,
   NotificationPanel and UnitPanel initialization. Returning nil would hide
   a missing bridge and is not an implementation of the loaded-state rule.
2. **Minimap dependency:** `MiniMapPanel.lua:92` reaches
   `UI.RequestMinimapBroadcast` once. C4-MINIMAP-02/03 require native metadata
   and an opaque resource, whose producer/lifetime is absent. Which map-side
   bridge provides handle, width, height and padding, and when may the client
   deliver the event? The world remains empty; no synthetic handle is used.
3. **Further exact provider contracts:** `game/Assets/UI/InGame/TaskList.lua:50`
   reaches `Control.DoAutoSize` (C2-TEXT-09 UNKNOWN);
   `mods/(1) Community Patch/Core Files/VPUI/VPUI_common.lua:12` reaches
   `Modding.GetActivatedMods`; `game/Assets/UI/InGame/DebugMenu.lua:8` reaches
   `Network.GetSynchRandSeed`. Each fails once. Please contract the actual
   argument/return shapes, enumeration order, source of state and side effects.
   The shared VPUI context is created under `InGame/ChooseReligion` in this run.
4. **Source failures:** 12 context attempts fail XML/source construction,
   seven retain a constructed XML context but cannot select paired Lua, and
   two are explicitly deferred. Four EUI XML files contain only the 38-byte
   XML declaration: `PlotHelp/PlotHelpText.xml`, `TechTree/TechPopup.xml`,
   `NotificationPanel/DiploList.xml`, `CityView/ProductionPopup.xml`, all under
   `game/Assets/DLC/UI_bc1/`, SHA256
   `86e0a4d4f900f574d917587d8767680fdedc64da8e542a31f08b5a06c3fe389b`.
   C2-DEFAULTS-07 leaves rootless recovery unknown. What is the native result?
   `ConfirmKick.xml` and `ChangeSmtpPassword.xml` exist under Shared/UI but are
   outside the eligible mounts; Shared's descriptor supplies no UI skin roots.
   What exact activation/mount rule makes them eligible? No guessed fallback
   or repair is applied. Different-byte source candidates remain retained.
5. **Failed draws:** both MPTurnPanel Meter controls stop on C4-PROGRESS-11;
   TopPanel's `GoldenAgeString` TextButton stops on missing font style `Base`.
   Exact crop/UV/shader rules and missing-style behavior are needed before
   these draws can pass.
   Numeric progress-vector PASS does not establish these pixels.
6. **Other reached framework diagnostics:** NotificationPanel has one
   `Instance.template` failure (C2-INSTANCE-11); UnitPanel's `15;1` and
   LeagueProjectPopup's `385` pairs fail XML attribute parsing. The graph
   also reaches FlipAnim (2 diagnostics), RadioButton (35), HideOnMouseOver
   (18), ReplayMap (1) and inline-icon alignment (256). Which remaining C2
   measurements resolve these exact inputs? Their side effects are retained,
   and none of their contexts is counted clean merely because Lua returned.

The two candidate lifecycle emissions have zero arguments. Only TechTree's
SequenceGameInitComplete listener is reached and it fails an include; no
LoadScreenClose listener is delivered. Initial EndTurn dirty execution,
scheduled TopPanel/ribbon updates, 22 addin entrypoints, native notification
production and missing VPUI_loader bootstrap are NOT RUN. The three passing
NotificationAdded payload vectors start after native producer population;
they test transport only. They do not close the callback/producer ABI question.

All source selections, parent identities, errors and actual calls are retained
in the context ledger and hashed diagnostics referenced by
`stand/evidence/c4b-m2.json`. No independent first-frame order, region geometry,
T128/T129 choice or pixel conformance has been inferred from the partial frame.
