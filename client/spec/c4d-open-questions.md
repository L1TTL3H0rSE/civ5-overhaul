# C4d next contract frontier

IMPLEMENTER under 14a. These are executed client failures and remaining
contract boundaries, not inferred native behavior. The final counts, exact
source hashes, per-context failures and repeated frames are in
`stand/evidence/c4d-m2.json`; full diagnostics remain in ignored `client/out`.
No analyst-private output or Firaxis executable was inspected.

## Newly reached blockers

| Boundary | Executed callsite | Required answer |
|---|---|---|
| InGame input constants | CP `Core Files/Overrides/InGame.lua:197`: indexing `MouseEvents.PointerUp` fails | Exact exported Pointer/touch constants and their registration. C2-INPUT supplies mouse/keyboard constants only. A Windows constant with a similar name is not a qualified EXE export. This stops the source-owned InGame path before its 22 addin loads. |
| Image texture sizing | EUI `ImprovedTopPanel/TopPanel.lua:3081`, followed by `NormalizeTexture` at :3082 | `SetTextureSizeVal` and `NormalizeTexture`: return arity, texture-window versus destination geometry, normalization basis and rebuild timing. The runtime catalog lists consumers, but does not establish these semantics. TopPanel initialization stops here, so its visible numbers are not yet refreshed by the real-core update body. |
| Control color | EUI `LUA/NotificationPanel.lua:633` | `SetColor` receiver kinds, packed-number/table representation, channel order/range, alpha and return arity. This precedes the panel's normal rebroadcast and civ-ribbon initialization. |
| Notification animation | EUI `LUA/NotificationPanel.lua:651`, reached by real T129 NotificationAdded callbacks | `BranchResetAnimation` subtree traversal, reset state, callback timing and return arity. Three initial deliveries fail here; a fourth reaches :354 with `g_maxTotalStackHeight` still nil after the earlier init failure. These are panel failures after real callback transport, not a reason to fabricate notifications or acknowledge success. |
| UnitPanel offset | EUI `LUA/UnitPanel.lua:916` | `GetOffsetY` exact adapter and return arity for the reached control; existing GetOffsetVal does not by itself qualify a new method. |
| Mod metadata | CP `Core Files/VPUI/VPUI_common.lua:13` | `Modding.GetModProperty` argument/result and missing-property semantics; activated-mod rows now execute and expose this next query. |
| PullDown grid | EUI `LUA/DiploCorner.lua:77` | `GetGrid` object/identity/lifetime and return arity. C2-INSTANCE resolves GetButton, not this member. |
| Animation callback | `game/Assets/UI/InGame/TurnProcessing.lua:129` | RegisterAnimCallback storage and callback payload/timing. No animation-completed callback is fabricated. |
| Label wrapping setter | CP `Core Files/Overrides/MPTurnPanel.lua:26` | SetWrapWidth adapter/arity and rebuild timing; separate from the existing XML WrapWidth arithmetic. |
| Reparenting | EUI `LUA/UnitFlagManager.lua:73` | ChangeParent ownership, ordering and layout recalculation, already retained by C2-STACK-07. |
| Loaded EXE providers | See each final ledger/callsite | UI.WaitingForRemotePlayers, PreGame.GetSlotClaim, Matchmaking.GetPlayerList, loaded options and other newly reached members require provider contracts. No cold-menu default is silently applied. |

## Bridges and source qualification

- **CL4-PREGAME remains absent from the supplied public ABI.** Neither
  Network.GetSynchRandSeed nor Network.GetMapRandSeed gets a zero fallback.
  Supply the valid PreGame read interface and temporary-interface ownership.
- **VPUI_loader is absent from the declared owner corpus.** The native
  InitLuaFramework listener runs on the client root and requests it through
  the real context loader. Registration success does not mean that VPUI loaded.
  Recorded requests are actual native executions, not replayed CL0 history.
- **24 different-byte import names and 47 missing descriptor paths remain
  unqualified.** The implementation accepts explicitly qualified evaluated
  rows and a separately qualified include order; supplied vector order proves
  the replacement algorithm only. No descriptor/GUID/version sort selects the
  owner's unknown winners.
- **Shared Common eligibility/rank/override flags remain unknown.** Explicit
  `qualified_common_index` input supports the supplied UI subtree and excludes
  declared other-mode directories. The contract does not enumerate the native
  speech/scenario exclusion patterns; other package subtrees remain refused
  until that detail is supplied. Descriptor presence alone does not activate
  Shared or repair ConfirmKick/ChangeSmtpPassword.
- **Minimap remains renderer-owned.** CL4 requests retain pending_renderer,
  map-cell dimensions and null texture metadata. There is no manufactured
  texture handle or MinimapTextureBroadcastEvent. C6 resource sprites do not
  constitute a minimap renderer.
- **Notification dispatch has a qualified seven/two-scalar route.** Native
  add/update occurrences and removals are kept in order, filtered to the active
  player's cache identity and delivered through existing Events subscribers.
  Callback errors and zero listeners remain visible. Dirty-bit mapping,
  gameplay popup acknowledgements, cross-context ordering and original first
  update timing still require the independent native trace. Activation and
  dismissal remain the R12 player_v1 dependency.

## Bounded implementations are not pixel acceptance

Meter defaults, half windows and submission order are implemented; its
radial shader/filter/blend coverage remains UNKNOWN. FlipAnim implements
initial rate and explicit SetFrame crop; automatic phase remains UNKNOWN.
RadioButton implements bounded programmatic group selection; reentrant/input
ordering is unqualified. HideOnMouseOver constructs the parent's retained
child list; hover transitions remain UNKNOWN. ReplayMap preserves its grid,
integer inputs, optional color values (including -1) and dirty state, but
does not invent Lua returns or a GPU resource.

Named-style fallback and inline icon quads use C4-GLYPHS. Mixed-token wrapping,
truncation, font winner and final pixels remain unverified per occurrence.
All 256 prior diagnostic occurrences must retain individual dispositions;
ambiguous anonymous-control matches do not become PASS.

M2 conformance is **NOT VERIFIED** until the independent Astra reference
exists. T128 diagnostic load and C6's human-active T129 remain separate
phases. Stable own-client frames and passing computational vectors establish
neither original scheduling nor a completed owner HUD.
