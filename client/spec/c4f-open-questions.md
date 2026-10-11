# C4f implementer frontier

Role 14a; observations from unchanged source on the qualified CL4 bundle.
This file requests contracts/providers. It does not infer native behavior
from a method's name or treat a partially drawn HUD as accepted.

1. **InGame addins:** CP `InGame.lua:570` calls
   `Events.ClearHexHighlightStyle` before the addin loop at 1325–1349.
   PointerUp now exists. C6-PATH-05 lists the styles to clear, but the
   executable event adapter/consumer contract is still absent. C6 owns the
   strategic consumer. Establish callable/event arity, immediate/deferred
   delivery and retained style state; do not bypass the source's first error.
   The 22 declared addins remain distinct from actual executions.
2. **VPUI framework:** the qualified ToolTips/VPUI_loader request now creates
   its context/environment and retains the missing-Lua diagnostic. The
   following native framework chunk reaches `Control.ReleaseChild` at line
   90 (embedded source identity is in the run ledger). Its C4e inventory
   disposition is UNKNOWN, `UI-C4E-ADJACENT-RELEASECHILD`. Define identity,
   parent/ownership, lifecycle and callback behavior before implementation.
3. **TopPanel:** the initialization callback advances past texture crop and
   normalization to `TopPanel.lua:3218`, `GetTextButton`. C4e explicitly marks
   this method UNKNOWN, `UI-C4E-ADJACENT-GETTEXTBUTTON`. Its update callback
   also reaches `TopPanel.lua:3161`, `UI.IsPopupUp`, absent from the qualified
   Lua UI bridge. Define the exact embedded TextButton identity and popup
   read export. Displayed XML/default text is not real-core update evidence.
4. **NotificationPanel:** fresh initialization advances past SetColor/GetGrid
   and now reaches global `LookUpControl` at `NotificationPanel.lua:1757`.
   C2-LOAD-05 supplies control/context path lookup but not this global's
   receiver/root adapter. Define the global export before inferring its
   relationship to ContextPtr:LookUpControl. Preserve the Lua-owned height
   locals and CL4 notifications; do not replay init into a failed generation.
5. **UnitPanel:** `UnitPanel.lua:656` uses the Unit-userdata route of
   `UI.GetUnitPortraitIcon`. C4-STATE-09 only closes the numeric unit-type,
   no-owner route. Contract the userdata/owner override and portrait source.
6. **MiniMap/CityBannerManager:** globals GetOverlayLegend and GridToWorld
   require native overlay mode and C6's qualified four-component world
   conversion. Dropdown index is not a native mode; loaded-map bridge absence
   is not the no-map branch. UnitCombatClass info enumeration also needs a
   public core bridge. Minimap texture/metadata remains a renderer gap.
7. **Civilopedia:** declared ScrollPanel chrome is now exported. The next
   call is `CivilopediaScreen.lua:178`, ScrollBar:SetSize(vector). Establish
   that receiver's overload; SetSizeVal alone does not close it.
8. **Existing provider/source gates:** CL4-PREGAME slot claims, nicknames,
   statuses and seeds; SESSION-REMOTE-WAIT; owner Activated ModFiles order,
   actual IncludeFileList and Shared/import collisions; native animation
   initial state/phase and nonlinear/non-Alpha drawable behavior; debug/tool
   globals. Keep the C4e named UNKNOWNs and source identities.
9. **Research:** free/discover, theft and Shift queue tuples require
   R12-RESEARCH-TUPLE. Concurrent R12 changes are not launch-HEAD capabilities.
10. **Acceptance:** execution, repeatability and bounded vector conformance
    are separate. Owner pixel conformance is NOT VERIFIED until the independent
    Astra M2 reference, region/compositing inputs and accepted phase exist.
11. **CL4 date formatter:** a read-only root audit of `Game.GetTurnString()`
    on T128 terminated the qualified core process with exit 78:
    `unsupported: Localization::String::toUTF8.transform "number #"`.
    The preceding public player-number reads returned. The failed run is
    `client/out/m2-c4f-session`; its native call trace identifies this final
    call. Subsequent audits read `Game.GetGameTurnYear()` directly and mark
    date formatting NOT RUN. R12/core localization must resolve the transform;
    no client-created date is substituted into TopPanel.
12. **UnitFlagManager shutdown:** the ordinary-container reparent at init
    succeeds. Shutdown at `UnitFlagManager.lua:1284` reparents SelectedFlags
    directly to the UnitFlagManager Context. C4-CONTROL-02 leaves Context/root
    parent semantics UNKNOWN. The full lifecycle ledger therefore fails this
    context despite its clean initialization/capture; the two counts are kept.
13. **Clock/accepted-frame phase:** raw P2 frames may differ in the top-right
    clock region as the unchanged TopPanel update prefix reads wall time.
    Compare all RGBA pixels and retain the differences; do not mask the clock
    or substitute a frozen timestamp to obtain an acceptance/stability PASS.
14. **Visible geometry/assets:** own T129 frame inspection shows overlapping
    default TopPanel labels, clipped notification titles and an empty minimap.
    The draw manifest also records `NotificationPanel.xml:1645`, Portrait,
    `LeaderPortraits64_DLC_04.dds` absent from eligible mounts. Preserve source
    eligibility and missing-asset evidence; a DRAWN row only proves submission,
    not visible coverage or accepted geometry. Unit action content remains
    absent behind the UnitPanel provider failure and no selected unit.
15. **Notification animation:** on actual T129 native notification delivery,
    `NotificationPanel.lua:651` resets a branch containing SlideAnim. The
    AlphaAnim reset/state path is implemented, but applying SlideAnim at zero
    remains C4-ANIMATION-10 UNKNOWN. Its explicit failure is retained before
    the pre-existing height-local callback cascade; no empty reset is used.

The final evidence and pipeline status retain every observed context, control
value, callback failure and exact source location, including successors to
the initial frontier above.
