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
credential is read from the owner or persisted, and no setter stub was added.
