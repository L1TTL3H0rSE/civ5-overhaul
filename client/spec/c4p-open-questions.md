# C4p remaining contracts and measured limits

IMPLEMENTER 14a, pinned final CL8. The final context ledger and receipts are in
[C4p evidence](../../stand/evidence/c4p-m2.json). A covered receiver does not
remove an independent later failure or qualify original-client pixels.

## NotificationPanel 16: zero-height scroll producer

The unchanged selected `NotificationPanel.lua` measures an empty SmallStack,
sets SmallScrollPanel's height to zero, reanchors, calculates internal size,
then calls `GetRatio()` at line 398. `C2-SCROLL` covers finite positive geometry;
rule 11 explicitly leaves zero geometry UNKNOWN. `C4-HANDLES-26` reads the
stored float ratio and explicitly forbids inventing a default ratio of one.
The prior Button boolean setter is already implemented. Denmark's declared
Paks address the independent missing textures, not this zero-height case.

Needed: analyst contract for the internal-size producer at V=0/C=0, stored
ratio, chrome state and later positive-size recovery. Do not patch original
Lua, suppress the callback or substitute a positive viewport.

## TopPanel 103: remaining layout and progress raster

The inherited C5d TextButton setter copies measured text extent to bounds and
reanchors. C4p tests this and the source CalculateSize/reanchor/bar-width
sequence with qualified ordinary Right growth. Original Lua remains unchanged.

The actual TopPanelDiploStack has Left growth, Padding=10, and nonzero child
offsets (`TopPanel.xml:110-152`). Those combinations remain explicitly UNKNOWN
under `C2-STACK-07`. The ten progress/shadow controls retain
`UNKNOWN C4-PROGRESS-11 raster/crop/shadow`; numeric state is not raster evidence.
Needed: reversed-stack padding/offset contract and Bar raster contract, then
real viewport verification. C4p does not qualify overlap-free HUD acceptance.

The raw IGE caption remains `TXT_KEY_IGE_IGE`, because its rows are absent from the
pinned localization database (C4o); engine database assembly owns that gap.

## RelationsPanel 71: independent CL8 locale argument failure

Denmark's eligible declared Pak resolves the exact color atlas payload through
the own DATA loader. The payload is physically 76x28; logical atlas metadata
does not authorize guessed rescaling. Current cold Steam ownership was not
queried; eligibility is the supplied owner activation profile.

`C5D-LOCALE-ARG` remains separate: original CityStateStatusHelper calls
`TXT_KEY_AT_WAR_WITH` with one argument while the frozen template needs
`2_Num`. C5d's explicit guard remains, preserving the recorded CL8 exit-78
boundary without injecting another argument or replacement caption.

## Later causes reached after covered receivers

UnitPanel 19 now executes the original Button:SetColor calls. Its reached
CP `Assets/UI/Blank.dds` is BC-tagged and requires a matching `Blank-index.dds`,
which is absent. This exact asset was already listed in
`MEASURE-C4A-ASSETS` (`c4a-unresolved.md`); `C2-TEXTURE-06` requires the index.
Dropping the marker, manufacturing an index, painting a substitute blank or
removing the diagnostic is not covered. Needed: qualified same-source DATA or
an analyst contract for this specific missing-index path.

MPList 20 now executes its named White palette setter and then reaches
`Network.IsPlayerConnected`. The C4g manifest specifies its integer argument
and boolean result but delegates the value to `CL-C4G-NETWORK-COMMANDS`.
`C4-SPSESSION` covers wait/kick flags, not this query. Needed: actual connection
state/absence semantics; local player, AI slot or IsAlive is not a substitute.

TechTree 37's era selection reaches `UnitPortraits45_DLC_01.dds`. Its exact
payload is in the sealed M2 DATA envelope. C4p applies C7c's declared-Pak
algorithm to the separately eligible Mongol package, preserving package
filters and hashing descriptor, containers and payload. It does not mount
unrelated DLC or alter portrait dimensions.

## Engine-owned and deferred contexts

- 7 CityBannerManager: `MEASURE-C6H-HEIGHT`, composed loaded terrain height.
- 35 Tutorial: `CL-C4O-TUTORIAL`, real tutorial service; CL9 owns the receiver.
- 104 GameMenu: `CL-C4O-CASE` and
  `Modding.AnyActivatedModsContainPropertyValue` (`CL-C4G-MOD-REGISTRY`).
- 76 EndGameReplay and 110 TouchControlsMenu: declared DeferLoad; no original
  source-owned show request was reached. They remain NOT RUN.

`C5D-PREGAME-PENDING` is not C4p work. Preserve first leader dispatch at T128,
`GameplayUtilities.lua:24 -> PreGame.GetLeaderName(9)`, and its exact observation
hash. Later answers/actions, R129/H130 and client/standalone parity are NOT RUN.

## Art mode and visual acceptance

C4p constructs ArtInfo from actual modded SQL DATA and freshly parsed, hashed
WonderDefines XML. Active ReloadUnitSystem=1 owners and absent UnitVisConfig.ini
qualify the own client's flags2 path and float scale/count 1.0/1.0. The C4l
`Under Construction` correction remains. This does not observe the original
client's final startup/reload mode (`MEASURE-C7C-ART-RUNTIME`).

Six P2 captures and half-size previews are implementation observations only.
Original-game/Astra reference, native pixel parity, normal world/minimap
rendering, loaded city anchors and leader 3D remain unqualified or separate.
See the final frame inspection for specific visible defects and stability.

## Final C4p observations

Final M2 is **115/125**, gained 14/37/77/78/118 and retained all inherited 110.
Remaining IDs are **7,16,19,20,35,71,76,103,104,110**. All 22 addins execute;
20 root chunks complete. CameraView 139 still needs height, and YnaemInGame 149
still fails its YnaemDefines include. Descendant completion is not implied.

All six final 1917x1060 previews were inspected. Both three-frame P2 sets are
byte/pixel stable: normal `8cf1e9ca...`, SV `2d023cab...`. Each has 93 drawn
viewport HUD controls, with actual text/state values in evidence. Normal world
and minimap remain black; SV draws terrain/resources/borders/units but its
minimap is empty and city-name banners are absent. Turn/resource labels overlap
the raw IGE key; notification border markers are superposed; progress bars are
absent. **Overlap-free/full HUD acceptance is not met.** Rectangle intersections
include font padding, so their full list is not itself proof of glyph collisions.

SV remains a read-only T128 capture: no resume, no commands, unchanged state.
The camera is the inherited declared C6 test camera. Native pixel comparison
and original-client mode/viewport acceptance remain NOT RUN.

No host analysis, Firaxis executable inspection or original game was used.
