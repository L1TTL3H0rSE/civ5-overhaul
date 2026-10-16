# C4r implementation receipts and remaining boundaries

Final result: **PARTIAL, 116/125** (was 115), 22/22 addins executed and 20 root
chunks completed. Remaining IDs: **7, 16, 19, 20, 35, 71, 76, 104, 110**.
The 119-context target is not met. Numeric TopPanel placement is fixed; the
separate raw IGE overlap remains open.

IMPLEMENTER 14a. Only public contracts, own client code, permitted core
interfaces and DATA through own loaders were used. No host analysis artifacts,
Firaxis executable inspection, original game, x86 engine or Computer Use.

## Fresh baseline

Main `0660bc25a07e04e6bccd53ed19ffa15a3e5fbf8b`, final CL8, owner T128 copy:
**115/125**, 22 addins executed and 20 root chunks completed. The ten incomplete
manifest IDs and their recorded causes are:

| ID | Context | Recorded cause |
|---|---|---|
| 7 | CityBannerManager | `MEASURE-C6H-HEIGHT`: loaded composed raster unavailable |
| 16 | NotificationPanel | `SmallScrollPanel:GetRatio()` at line 398 has no established zero-height ratio |
| 19 | UnitPanel | `Blank-index.dds` missing at the old same-source lookup |
| 20 | MPList | `Network.IsPlayerConnected` provider unavailable at line 34 |
| 35 | Tutorial | TutorialEngine include fails; guarded native tutorial service belongs to CL9 |
| 71 | RelationsPanel | `C5D-LOCALE-ARG`: exact one-argument call is fatal in pinned CL8 |
| 76 | EndGameReplay | XML DeferLoad; no source-owned show request reached |
| 103 | TopPanel | ten Bar controls fail raster submission; Stack rules discard offsets and misplace Left growth |
| 104 | GameMenu | `CL-C4O-CASE` plus `Modding.AnyActivatedModsContainPropertyValue` provider |
| 110 | TouchControlsMenu | XML DeferLoad; no source-owned show request reached |

## Row 16 follow-on provider boundary

The fresh `row16` run passes all 20 ScrollPanel Lua vectors, including zero/zero
ratio 0 and the original offset-18 branch. NotificationPanel's root and init
complete, but its later update now reaches `NotificationPanel.lua:1591 ->
UI.HasMadeProposal` and fails with `CL-C4G-UI-SELECTION` (`C4-NATIVEUI-10`).
The row therefore remains incomplete; the ledger was not relaxed. The public
`ICvGameDeals1::HasMadeProposal` declaration is a player-valued native deal read,
not an unconditional false/-1 flag. The pinned CL8 public client ABI does not
offer that getter. A safe host provider is needed; inventing an empty deal
state or skipping the original update is outside this implementation.

## Row 19 follow-on renderer boundary

The fresh `row19` run loads the exact 132-byte CP Blank.dds and completes
UnitPanel's root, init, show, callback and update phases without provider
failures. It then exposes three `BuildMeter` TextureBars from UnitPanel.xml:143
at `[-7,70,64,64]`, `[-7,126,64,64]` and `[-7,182,64,64]`. Each fails raster
submission on all three frames: `UNKNOWN C4-PROGRESS-11 raster/crop/shadow`.
The ledger therefore keeps row 19 incomplete. C4q explicitly excludes
TextureBar cropping; C4-PROGRESS-10/11 also leave constructor defaults and full
sampling/compositing unqualified. The recorded percent 0 does not authorize
hiding these controls or declaring a successful empty draw. A TextureBar
contract/measurement is needed before this later renderer cause can be closed.

## Row 20 follow-on deal provider boundary

The `row20` owner load records ordinary-SP startup, core generation 1, native
player 0/civilization 14, member map `[0]`, local transport and empty pending /
joining collections. Original MPList then reads `Network.IsPlayerConnected(1)`
as false and reaches `UI.ProposedDealExists`, which stops its root with
`CL-C4G-UI-SELECTION` (`C4-NATIVEUI-10`). The public `ICvGameDeals1` declaration
requires a real from/to proposed-deal lookup; no such getter is offered by the
pinned client ABI. The 21 isolated client-Lua Network vectors pass, but the
original owner MPList does not reach its player-0, ping or hot-join reads after
this earlier failure. Those owner-context calls are NOT RUN, not inferred from
the isolated vectors. The row remains incomplete until a safe deal provider
is supplied. This joins row 16's `HasMadeProposal` as a separate host dependency.

## C4s addendum — progress-control follow-on

The analyst [C4s contract](c4s-contract.md) supplies TextureBar defaults,
primary/second-piece geometry, source UVs, shadow tint/order and direct
Size/Offset behavior for row 19. BuildMeter's source calls SetPercents(0,q);
the recorded first percent alone does not determine its second piece or
whether initialization was followed by a setter. Native lookup, conditional
clipped smooth lookup, shader tint and screen-pass blend are qualified;
actual owner resource/dispatch, GPU output precision and frame p/q history
remain [explicit gates](c4s-unresolved.md). No new row-19 run or M2 count was
produced. Row 103's final Bar completion is retained, not counted twice.

## Localization boundary

C4q requires one empty string when a positional localization argument is
missing. It also explicitly requires keeping the exact CL8 fatal-call guard
until a safe host receipt exists. Isolated client-Lua tests can establish the
client formatter's result; they cannot qualify the attached native formatter
or complete row 71. No added warscore, replacement caption or suppressed source
callback is authorized. The known exit-78 call must not be retried.

The ten C4q locale vectors now pass through the client Lua path. The loaded
en_US template is read from the hash-checked CL8 localization copy; it requires
positions 1 and 2, and the original call supplies only the joined enemy string.
The whole form returns one empty string and retains a DIAGNOSTIC. Production
client formatting already had that behavior; C4r adds the executable receipt,
without changing or bypassing `core_trace.cpp`'s pinned native guard.

## Visual and source limits

The frozen C4q scenario is a geometry expectation, not an original screenshot.
The IGE caption remains the raw `TXT_KEY_IGE_IGE` (142 logical units); database
assembly belongs to CL9. Its independently authored fixed position intersects
resource-image control bounds even with contracted Stack placement. Numeric
text overlap and padded/icon control intersections must be reported separately.
No source repositioning, font shrink, Lua/XML/DDS modification or substituted
localization row is part of C4r.

All six final P2 captures were inspected at 1917x1060; each three-frame set is
pixel- and PNG-stable. Nineteen visible nonempty TopPanel text controls have no
pairwise rectangle intersections; the 20 contracted text-extent vectors pass.
Ordinary T128 has a black world field and minimap. The declared-camera strategic
view shows terrain, resources, borders, city sprites and unit markers, but its
minimap stays black, with terrain visible through part of its area. Both views
retain cramped left city labels/statistics, absent city banners/BuildMeters
and the raw IGE overlap. The strategic camera explicitly disables city banners;
it does not qualify restored native placement. Native camera, fog composition
and original GPU/pixel equivalence remain NOT RUN/UNKNOWN.

Wrapping, anchor mutation after Stack attachment, zero-geometry scroll wheel
steps, general network transitions, manager fallback pixels and original GPU
pixel equivalence remain outside C4q's resolved contracts. Missing evidence is
NOT RUN. Rows 7/35/104 and deferred 76/110 retain their owners.

Five of the 152 C4q expectations are explicitly NOT RUN in this implementation:
the complete 147-FPK inventory is not repeated by the Lua test adapter, and the
four general base-load failure/null-resource cases are outside its implemented
companion path. C4q does resolve their resource/diagnostic semantics; this is
an implementation/coverage gap, not a claim that those rules lack a contract.
Only the manager fallback's pixels remain unqualified. The selected existing
CP Blank.dds and all four companion success/failure dimension cases are tested.

## M3 boundary

Keep C5d's exact T128 pending observation and first original leader dispatch
stop at `GameplayUtilities.lua:24 -> PreGame.GetLeaderName(9)`. The engine
dependency `C5D-PREGAME-PENDING`, later answers/actions and H130 are not C4r work.
