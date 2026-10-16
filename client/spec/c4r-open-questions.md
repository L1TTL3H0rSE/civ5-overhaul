# C4r implementation receipts and remaining boundaries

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

## Localization boundary

C4q requires one empty string when a positional localization argument is
missing. It also explicitly requires keeping the exact CL8 fatal-call guard
until a safe host receipt exists. Isolated client-Lua tests can establish the
client formatter's result; they cannot qualify the attached native formatter
or complete row 71. No added warscore, replacement caption or suppressed source
callback is authorized. The known exit-78 call must not be retried.

## Visual and source limits

The frozen C4q scenario is a geometry expectation, not an original screenshot.
The IGE caption remains the raw `TXT_KEY_IGE_IGE` (142 logical units); database
assembly belongs to CL9. Its independently authored fixed position intersects
resource-image control bounds even with contracted Stack placement. Numeric
text overlap and padded/icon control intersections must be reported separately.
No source repositioning, font shrink, Lua/XML/DDS modification or substituted
localization row is part of C4r.

Wrapping, anchor mutation after Stack attachment, zero-geometry scroll wheel
steps, general network transitions, manager fallback pixels and original GPU
pixel equivalence remain outside C4q's resolved contracts. Missing evidence is
NOT RUN. Rows 7/35/104 and deferred 76/110 retain their owners.

## M3 boundary

Keep C5d's exact T128 pending observation and first original leader dispatch
stop at `GameplayUtilities.lua:24 -> PreGame.GetLeaderName(9)`. The engine
dependency `C5D-PREGAME-PENDING`, later answers/actions and H130 are not C4r work.
