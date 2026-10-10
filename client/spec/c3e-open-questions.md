# C3e provider questions for the analyst

IMPLEMENTER under 14a, 10 October 2026. Contracts and vector expectations are
unchanged. Only own-client execution, public contracts and DATA loaders were
used; no private analysis or Firaxis executable/library was inspected.

## C3e-01 — component colors after native environment bootstrap

`InStrategicView` is now a function before unchanged `EUI_core_library` runs
(C2-ENV-11/12). `missing-civilization-color-fallback` passes, and EUI returns
component tables for all three cases. Two existing vectors still fail:

| Vector | Actual component | Expected component |
|---|---|---|
| `C2-GAMECORE-exposure.rome-default-colors` | 0.9409999847412109 / 0.7799999713897705 / 0.2750000059604645 | 0.941 / 0.78 / 0.275 |
| `C2-GAMECORE-exposure.minor-colors-swap` | 0.8999999761581421 (three primary components) | 0.9 |

Reachability: `game/Assets/DLC/UI_bc1/Core/EUI_core_library.lua:540-556`,
`ResetCache` → GameInfo Colors rows → `Color` component table. The own DATA
bridge applies C2-DB's single-precision floating-column conversion before
promoting to a Lua number. Differences exceed the unchanged runner's 1e-9
numeric tolerance. Please reconcile the component expectations with C2-DB's
conversion rule and the shared numeric tolerance. C3e does not round returned
components, change expected values, or weaken the comparator.

## C3e-02 — Options eagerly validates the cached SMTP password

The fresh Options context reaches `OptionsMenu.lua:1394`,
`ValidateSmtpPassword` → `OptionsManager.SetTurnNotifySmtpPassword_Cached`.
Both EditBox getters return the declared empty string; Lua treats it as true,
so equal fields enter this branch. This is top-level construction through
`UpdateOptionsDisplay`, not an edit/slider/language callback synthesized by
the client. `SetText`, `SetValue` and `SetCheck` remain silent.

C2-OPTIONS-menu-11 places setters at the later callback boundary, but this
unchanged source reaches this setter eagerly. Please specify its in-memory
cache behavior and whether subsequent `SetColorByName` is covered. No
credential provider is queried, no credential value is exported or persisted,
and no setter stub was added.

## C3e-03 — actual non-Lua map preview on all three routes

S/M/X `SelectMapType` reaches
`game/Assets/UI/FrontEnd/GameSetup/SelectMapType.lua:211`, after each real
`Modding.GetMapFiles` result supplied 29 rows. The first unfiltered argument
is `game/Assets/Maps/Americas.Civ5Map`. Its preview is not a `.lua`
short-circuit and cannot be replaced with nil merely because the provider
is unavailable (C2-GAME-menu-10/11/14). The declared profile has no preview
result for this map, so all three contexts retain an explicit UNKNOWN.

Please supply the bounded map-read/provider contract and the map/data
identities needed to derive MapSize, players, city states, speed, era and
victories, or an authorized captured result with provenance. The table shape
alone does not establish these values. No map was reported invalid and no
map rows were removed. This Lua source hash is
`c85f57bbd78c56e1a077996c1302a95c06a4e03a22f3f417885dd80f038e8eb6`.

## C3e-04 — nonempty CanEnableMod after real installed-mod sorting

`FrontEnd/MainMenu/ModsEULAScreen/ModsBrowser/InstalledPanel` completes 28
Locale comparisons over its 10 supplied installed listings, builds rows,
then reaches `game/Assets/UI/FrontEnd/Modding/InstalledPanel.lua:319`.
The actual pending batch contains mod
`36e88483-48fe-4545-b85f-bafc50dde315`, version 22, plus its EnableButton
handle as the Lua caller's third, unused native-query field (lines 317–318).
C2-MOD-menu-17 fixes result shape/order; rule 21 leaves the dependency,
version and conflict decision UNKNOWN. No status input is supplied for this
batch; no success status was invented.

Please contract the bounded status decision or supply the exact captured
input/output pair and database/content identities. Source hash:
`6eed4610fe9a270f65007af814299f46d1c2f0f910b7f3c42cebc21c40f7b81e`.
PremiumContent separately completes its 106 Locale comparisons with 23
package-ID entries, including duplicates; an empty DLC list was not used.

## C3e-05 — LoadGameScreen reaches the next global after all includes

Both L1/L2 now complete `UniqueBonuses → EUI_tooltips → EUI_tooltip_library`
and all other includes. Their next top-level statement is
`game/Assets/UI/FrontEnd/LoadMenu.lua:21`:
`g_GameType = GameTypes.GAME_SINGLE_PLAYER`. `GameTypes` is absent from the
contracted globals. The resulting nil-index error is retained; these two
contexts do not count as complete. Please specify this global's exposure,
members and values. A guessed enum table was not installed to cross the
boundary. The load-screen callbacks after this statement are **NOT RUN**.
Source hash: `dad6001a9ab024d0d9d5df35cfac608f830afc4161215aece9bb7b2210edc413`.

The next-frontier observations above come from a fresh own process with
96/96 includes complete, 24 actual UI member captures and eight actual
`UI.GetScratchDeal` calls returning one nil. No partial EUI table was resumed.
The existing EULA Unicode diagnostic is retained separately; its text/pixel
resolution remains outside C3e and is not a new pixel proposal here.
