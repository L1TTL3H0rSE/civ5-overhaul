# C2-GAME-menu — FrontEnd providers

C2b ANALYST contract, 10 October 2026. Scope: the unchanged conditional M1
closure, including eager hidden contexts. A returned Lua number is not a
boolean; zero results and one nil have the same ordinary assignment result
but different return arity. Area names identify static observations, not
implementation material. No game or engine was executed.

| Rule | Class | Evidence | Required observable behavior |
|---|---|---|---|
| C2-GAME-menu-01 | CORPUS | `game-ui:FrontEnd/MainMenu.lua:14-16,19-41,114,259-309`; `game-dlc:UI_bc1/FrontEnd/FrontEnd.lua:6-26` | Version queries happen during MainMenu's top-level Lua, before handler registration finishes. The EUI FrontEnd initialization callback checks command-line invitations before queuing MainMenu. Both providers must exist before context initialization; supplying them after first draw is too late. The cold shown MainMenu requests cursor 1, ActivateDLC, LoadPreGameSettings, cursor 0, then queues RestoreUI. |
| C2-GAME-menu-02 | DATA | `game:CivilizationV_DX11.exe`, VS_FIXEDFILEINFO.FileVersionMS/FileVersionLS and StringFileInfo.FileVersion/ProductVersion; `steam:appmanifest_8930.acf`, AppState.appid/buildid/installdir | The examined fixed version is four unsigned components 1,0,3,279. Both textual version fields are `1, 0, 3, 279, (403694) (11/19/2014)`: comma-separated components followed by a parenthesized build identifier and date. The installed manifest identifies app 8930, buildid 4390913 and directory `Sid Meier's Civilization V`. The manifest buildid is a distribution identity, not the UI version or its parenthesized identifier. |
| C2-GAME-menu-03 | BINARY | UI-GAME-VERSION | UI.GetVersionInfo() returns one Lua string from the initialized application's cached version. Its resource reader formats the fixed four components with decimal dots, then appends a space and the first nonempty parenthesized substring from FileVersion, enclosed in parentheses. For rule 02 this derives `1.0.3.279 (403694)`; the subsequent resource date is not appended. MainMenu displays `1.0.3.279` by its own Lua. Repeated reads do not change state, emit events, access Steam or reread the file. Do not confuse the DATA resource literal with the returned string. |
| C2-GAME-menu-04 | BINARY | UI-GAME-INVITATION | UI:CheckForCommandLineInvitation() returns one boolean. With neither pending command-line invitation token set it returns false without queuing a screen or emitting an invitation event. This is the required ordinary M1 state. The positive paths consume a pending token and have navigation/state effects; they are not interchangeable with an unconditional false provider outside this state. |
| C2-GAME-menu-05 | BINARY | UI-GAME-DESKTOP-CAPS | In this examined DX11 desktop executable, UI.IsDX9() and UI.IsTouchScreenEnabled() each return one boolean false. They have no menu mutation or event effect. This is a build/profile property, not a claim about the DX9 or touch executable. |
| C2-GAME-menu-06 | BINARY | UI-GAME-LEADER-CAPS | UI.AreMediumLeadersAllowed() returns one boolean from the initialized graphics capability state. It is read during OptionsMenu's BuildLeaderQuality. It does not grant a Steam entitlement or derive from the launcher scale. Both boolean inputs must be supported; the owner's actual value remains rule 13. |
| C2-GAME-menu-07 | BINARY | UI-GAME-DISPLAY-MODES | UIManager:GetResCount() returns one integer-valued Lua number from the populated display-mode list. For each valid index 0 through count−1, GetResInfo(index) returns six integer-valued Lua numbers in order: width, height, refresh, scaling, display, adapter. These are display-mode values, distinct from logical GetScreenSizeVal. Queries do not change resolution. Do not divide mode dimensions by the launcher scale. Invalid indices are outside the established menu call range. |
| C2-GAME-menu-08 | BINARY | UI-GAME-CURSOR | UIManager:SetUICursor(id), for the menu's nonnegative integer IDs, returns the previous cursor ID as one Lua number and selects the requested cursor. Repeating the current ID leaves it selected. MainMenu's 0→1→0 sequence returns 0 then 1 and leaves 0 selected. The native path updates the window cursor; an own client must retain the observable cursor state rather than invoke original engine code. It emits no Lua event in this path. |
| C2-GAME-menu-09 | CORPUS | `game-dlc:UI_4K/Fonts/OptionsMenu.lua:1422-1460,1608-1628,1662-1664`; `game-ui:FrontEnd/GameSetup/SelectMapType.lua:197-211,399`; `game-dlc:UI_bc1/Core/EUI_core_library.lua:23-39,519-570` | Hidden OptionsMenu eagerly needs DX9/capability/mode providers and ContentManager. SelectMapType's top-level Refresh reaches GetMapFiles and, for unfiltered entries, UI.GetMapPreview. EUI_core_library calls UI.GetScratchDeal during its include if Game and PreGame are both present; that branch also reads Map and TradeableItems. It runs ResetCache at top level. Capturing ContentManager.IsActive/DB.Query as function values earlier is distinct from their later execution. Fixing the first two blockers does not prove this later closure complete. |
| C2-GAME-menu-10 | BINARY | UI-GAME-MAP-PREVIEW | UI.GetMapPreview(file) short-circuits a case-insensitive `.lua` extension with zero results. Other file types delegate to the gamecore map-preview interface. The call must not start a game. A valid map must not be reported invalid merely because the own client lacks a preview provider. |
| C2-GAME-menu-11 | CORPUS | `vp-src:CvGameCoreDLL_Expansion2/CvDllWorldBuilderMapLoader.cpp:127-130`; `vp-src:CvGameCoreDLL_Expansion2/CvWorldBuilderMapLoader.cpp:1959-2084` | The open map-preview provider returns one table on successful map read, or one nil on failed read. The table has numeric MapSize, PlayerCount, CityStateCount, MaxTurns, DefaultSpeed; string Name, Description, StartEra; and a one-based string array VictoryTypes. MapSize/speed/era/victories depend on initialized game data, not just a filename. The provider may reuse its temporary parsed-map cache. This establishes the open corpus contract; matching it to the selected installed gamecore remains rule 14. |
| C2-GAME-menu-12 | BINARY | UI-GAME-SCRATCH-DEAL; UI-GAME-VISIBLE-CONTEXT | UI.GetScratchDeal delegates the current UI scratch-deal object to the gamecore Lua bridge and returns one result; the bridge's absent-object case is nil (also corroborated by `vp-src:CvGameCoreDLL_Expansion2/CvDllScriptSystemUtility.cpp:94-105`). It is not a new independent deal for every Lua include. UIManager:GetVisibleNamedContext(name) returns one context handle when its lookup succeeds and zero results otherwise. MainMenu only calls the latter for non-MainMenu RestoreUI tags, so it is not needed by the ordinary first-frame branch. |
| C2-GAME-menu-13 | UNKNOWN | MEASURE-C2B-GAME-CAPS | Owner-specific AreMediumLeadersAllowed, complete display-mode tuples/order and their correspondence to OptionsManager's cached selection are not captured. Later, in an authorized Astra runtime session, record those queries before OptionsMenu construction, backend/DPI/client bounds, and selected-mode indices. Record the resource-derived version and displayed prefix to confirm the static prediction. Never invent a one-mode list to make initialization pass. |
| C2-GAME-menu-14 | UNKNOWN | MEASURE-C2B-GAME-STATE | Game/PreGame/Map exposure in each FrontEnd environment, scratch-deal availability, selected gamecore map-preview results/cache lifetime, and positive invitation navigation remain outside established M1 values. Later record types before EUI's include, and preview call arguments/results for the actual unfiltered map list; test pending invitations separately from the no-invitation M1 reference. No engine/game launch is authorized by this proposal. |

P0 UIManager popup, modal, screen-size, lifetime and event methods keep their
C2 contracts. Callback-only map mutation, save/delete/load, ExitGame and lobby
navigation are not made valid by this menu subset. `GetCurrentGameState` in
OptionsMenu's OnAutoUI is an input callback, not a consequence of SetCheck:
programmatic SetCheck does not call its handler (C2-EDIT).

Source prefixes and the exact executable identity are documented in
[c2b-provenance.md](../c2b-provenance.md). Runtime-dependent inputs and the
next provider frontier are listed in [c2b-unresolved.md](../c2b-unresolved.md).

## C2f addendum — C3e-03 bounded map preview, 10 October 2026

### Explicit relocation of a saved map identifier, 1 November

The remote M2 run reached `GameMenu` with `PreGame.GetMapScript()` returning
the original absolute map path from the unchanged save. It is outside the new
machine's DATA roots. Relocating profile settings does not change this core value.
An optional `provider_state.map_source_bindings` object may bind that exact
saved identifier to `{path, bytes, sha256}` for a declared `game/`, `mods/` or
`user/` DATA key. This is an explicit own-client portability adapter, not a
claim about native path aliasing. Use it only for absolute inputs outside the
current DATA roots; normal in-root and relative reads retain their behavior.
Unknown saved identifiers still fail. Do not infer aliases from basenames,
search disks, rewrite saves/core state, or replace the real decoder with a
header fixture. Reject malformed bindings, traversal/absolute target keys,
wrong size/hash and unavailable bound files before decoding their bytes.
Keep both the requested identifier and resolved DATA key in `map_reads`.
The `.lua` zero-result shortcut and ordinary missing-file nil remain unchanged.
Acceptance covers a real relocated `EuroGiant.Civ5Map` GameMenu consumer plus
unknown identifier, wrong bytes/hash, missing file and invalid-target refusals.
The existing source is 322258 bytes, SHA256
`cef5c38ba72832794fc33b38c45a10e9d6cedbd336e81066f49eb0a0f5c6a033`.

Consumer acceptance: `bc36da3` (merge `d5f612f`) passed the ordinary native cold
self-test with real file/decoder and negative binding cases. One remote M2
resume completed the real GameMenu chunk and twice decoded the relocated map
as version12,166x118 with that size/SHA. Header fixtures were absent. Supplied
font DATA also allowed TradeLogic/SimpleDiploTrade/DiploCurrentDeals/EspionageOverview
to complete. The bounded terrain/HUD and read-only/core-close checks remained
valid. Exit2 and five unrelated Lua failures are retained; interactive GameMenu
navigation and the complete UI are not accepted by this check. Evidence:
`E:/civ5-remote-transfer-20261101/map-preview-m2-bc36da3/`; independent acceptance:
`E:/civ5-terrain-ui-20261101/map-preview-acceptance/`.

Rules 15-24 resolve the valid installed-map subset of rules 10/11/14. They do
not establish active owner DLL/cache lifetime or every damaged/legacy format.
The EXE supplies the Lua entry point and `.lua` shortcut; the preview mapping
is delegated to a DLL map-loader interface. The examined stock Expansion2 DLL
agrees with the cited open implementation. M1 may implement that bounded
read-only DATA adapter without loading either DLL or exposing gameplay globals.

| Rule | Class | Evidence | Required observable behavior |
|---|---|---|---|
| C2-GAME-menu-15 | CORPUS | `game-ui:FrontEnd/GameSetup/SelectMapType.lua:197-262,274-295,399` | S/M/X SelectMapType each traverse 29 supplied GetMapFiles rows; the first unfiltered non-Lua input is game/Assets/Maps/Americas.Civ5Map at 211. A truthy preview takes Name/Description from the preview unless explicit map-list strings override them. Lua performs Locale.Lookup and basename fallback itself. A failed preview selects the invalid-map presentation. A valid file cannot become invalid merely because its provider is unimplemented. |
| C2-GAME-menu-16 | BINARY | UI-C2F-MAP-PREVIEW; UI-GAME-MAP-PREVIEW | A successful non-Lua read returns one table with exactly the nine fields listed below. An unreadable/missing file returns one nil. A case-insensitive .lua suffix returns zero results in the EXE, before the DLL reader. No game is started, no map is activated and no Lua event is emitted. Keep zero results, one nil and provider-unavailable diagnostics distinct. |
| C2-GAME-menu-17 | BINARY | UI-C2F-MAP-WORLD-SIZE | MapSize first resolves the map's world-type string against Worlds.Type and returns that row's ID. If unresolved, choose the Worlds row with the smallest absolute difference between map width*height and GridWidth*GridHeight. Start with best difference 64000 and ID -1; replace only on a strictly smaller difference. A tie retains the first row in the supplied database iteration order. An exact world-type match takes priority over dimensions. No candidate below 64000 leaves -1. |
| C2-GAME-menu-18 | BINARY | UI-C2F-MAP-PREVIEW; UI-C2F-MAP-READ | Name and Description are raw NUL-terminated map metadata strings, including localization keys. PlayerCount and CityStateCount come from the scenario game-description counts, not the early leading player marker, the number of playable players, or Worlds defaults. MaxTurns is the scenario unsigned count, with zero valid. Absent scenario data is cleared to empty speed, zero counts/MaxTurns and no players before preview mapping. |
| C2-GAME-menu-19 | BINARY | UI-C2F-MAP-PREVIEW | DefaultSpeed is the initialized GameSpeeds numeric slot whose Type exactly matches the scenario speed string; if none matches, use initialized STANDARD_GAMESPEED. StartEra is the localized GetText value of the first recognized era belonging to a playable major-player record in file order. Skip nonplayable records and unrecognized eras; if none qualifies return the empty string. City-state records do not choose it. VictoryTypes is a one-based array of every initialized victory Type in numeric slot order, with an empty string for a missing slot. It is not filtered by the scenario's enabled-victory flags. |
| C2-GAME-menu-20 | CORPUS | `vp-src:CvGameCoreDLL_Expansion2/CvWorldBuilderMapLoader.cpp:1845-1884,1959-2069`; `vp-src:CvGameCoreDLL_Expansion2/CvInfos.cpp:54-87`; `vp-src:CvGameCoreDLL_Expansion2/CvDllWorldBuilderMapLoader.cpp:127-130` | The open code independently specifies rules 16-19. Era GetText is initialized from its Text localization key, falling back to localized Description when Text is empty. Supply initialized era text and data slots explicitly in fixtures; do not substitute ERA_ANCIENT or TXT_KEY_ERA_0 for a localized label. This DLL service does not imply cold-menu Game/Map/Players/Teams exposure. |
| C2-GAME-menu-21 | DATA | Installed .Civ5Map files, VersionFlags/Width/Height/metadata lengths/WorldType/game description/player records; inventory below | The independently parsed installed inputs use format versions 7, 11 and 12. The sequential field description below locates the preview's data without executing engine code. Fourteen complete files parse to their exact ends; the eleven base map-list files have zero major/minor scenario counts. The Mongol scenario's leading player marker is 1 while its scenario counts are 9 major and 11 minor; this distinguishes the fields decisively. |
| C2-GAME-menu-22 | BINARY | UI-C2F-MAP-READ | The examined reader dispatches the version-7 and version-11/12 layouts below. Dimensions are bounded to at most 32768 plots, combined base metadata to 1..1048576 bytes, world-type payload to at most 64 bytes and combined scenario variable payload to at most 8388608 bytes. The own adapter must additionally bound every read/skip by file length and reject unsupported structures explicitly; it must never allocate from unchecked file counts. The DATA parser's truncation rejections are safety checks, not a claim of identical native diagnostics for every corrupt file. |
| C2-GAME-menu-23 | DATA | Declared C3e Debug snapshot, Worlds.ID/Type/GridWidth/GridHeight, GameSpeeds.ID/Type, Defines.STANDARD_GAMESPEED, Eras, Victories.ID/Type | The declared fixture has world IDs 0..5 for areas 960,2016,2772,4160,6656,10240; speed IDs MARATHON=0, EPIC=1, STANDARD=2, QUICK=3 and fallback 2; victory IDs TIME=0, SPACE_RACE=1, DOMINATION=2, CULTURAL=3, DIPLOMATIC=4. Preserve numeric slot order, not a Type-index SQL ordering. This snapshot is not proof of the native active FrontEnd database. |
| C2-GAME-menu-24 | UNKNOWN | MEASURE-C2F-MAP | Later Astra: capture arguments/arity/nine fields for the 11 installed maps and three scenario samples under an identified DLL/data/localization profile, plus a nonexistent path and a supplied .lua name. Measure warm-cache reuse separately. Other versions, non-UTF8 names, malformed-count native diagnostics, exotic paths, mounted-mod resolution and active owner DLL differences remain unestablished. Do not run or instantiate an engine to close these items in C3g. |

### Sequential DATA layout for the bounded reader

This describes file fields and lengths, not native object layout. Integer
fields are little-endian; fixed strings end at their first NUL. All skip
lengths must fit in the remaining file. Source: DATA rule 21, corroborated by
the version-specific reader area in BINARY rule 22.

1. One version/flags byte (low seven bits are version, high bit means scenario),
   unsigned 32-bit width and height; one leading player marker; unsigned
   32-bit map flags; seven unsigned 32-bit payload lengths for terrain types,
   feature types, natural-wonder types, resource types, map mod-data, map name
   and map description. Read those seven payloads in that order.
2. Versions 11/12 then have a 32-bit world-type string length and that payload;
   version 7 has no world-type field. Skip width*height base plot records,
   each eight bytes. A scenario-free file supplies the cleared values in rule 18.
3. Scenario data begins with a 64-byte speed string, unsigned 32-bit starting
   turn, maximum turns and target score, signed 32-bit start year, one byte
   each for major players, city states and teams, then one padding byte.
   Next are nine unsigned section lengths in version 7, eleven in 11/12.
4. Skip the section-length sum, five team-pair bitmaps (each rounded up to
   whole bytes), a team*width*height bitmap rounded up to whole bytes, and,
   in 11/12, 256 bytes per major player. Then skip 64 bytes per team.
5. Read the major-player records before city-state records. Version 7 records
   have: 32 policy bytes; 64-byte civilization, team-color and era strings;
   60-byte handicap string; four 32-bit values (culture, gold, start X/Y);
   team byte, playable byte, two padding bytes. Versions 11/12 insert 64-byte
   leader-name and civilization-name strings after policies and use a 64-byte
   handicap string. Their total record lengths are 304 and 436 respectively.
6. The bounded samples end after another width*height eight-byte scenario
   plot records. The preview does not simulate any of these plot contents.

The fields returned are MapSize, Name, Description, PlayerCount,
CityStateCount, MaxTurns, StartEra, DefaultSpeed and VictoryTypes. Neither
the leading player marker, start year, starting turn nor target score is
an additional returned field.

Real-file inventory, hashes and declared profile identities are recorded in
[c2f-provenance.md](../c2f-provenance.md); vectors contain the relevant decoded
headers and identities rather than bundling map files.
