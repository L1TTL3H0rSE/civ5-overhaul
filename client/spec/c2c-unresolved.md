# C2c — remaining measurements and limits

ANALYST under 14a. These are proposals for a later separately authorized
Astra/owner runtime session, not records of measurements and not permission
to launch anything during C2c. No UNKNOWN is encoded as a passing vector.
C3c receives `client/spec` only.

C2c resolves the bounded cold FrontEnd exposure, settings-load policy,
Options getter surface, SQLite Lua semantics and specified event/text/edit
behavior. It does not certify the owner's current runtime state, all hidden
contexts, the complete native event schedule, or M1 reference pixels.

## Owner-profile prerequisites

| Proposal | Rules / question | Later measurement | Required evidence / consequence |
|---|---|---|---|
| MEASURE-C2C-DATABASE-PROFILE | GAMECORE-exposure-13; DB-14. What is the actual FrontEnd database after DLC activation? | In the ordinary cold menu, identify the active database generation before/after ActivateDLC. Use read-only queries for sqlite_master, Defines, Worlds, Civilizations, Civilization_Leaders, Leaders, PlayerColors, Colors, Yields, Units, IconTextureAtlases and the menu's setup tables. Record active packages/mods and selected DLL identity. | Preserve schema/row fingerprints, constants, source identities and ordering where relevant. Core is base data and Debug is last-game modded data; neither file by itself proves this live view. Missing MAX_CIV_PLAYERS must remain a profile error. A declared Debug fixture can support implementation tests while owner parity stays NOT VERIFIED. |
| MEASURE-C2C-PREGAME-PROFILE | PREGAME-menu-18. Which defaults/slots survive bootstrap, last-settings load and the advanced overlay in the installed DLL? | Record typed getter results for all valid slot IDs, plus one safely observed boundary case only if authorized. Snapshot state at initial pre-game availability, after native FrontEnd bootstrap and after MainMenu's explicit reload. Include civilization, color, four overrides, team/status/claim, difficulty, game type, map/random flags, size/speed/era/minor count, max turns and options. | Tie IDs to the same active SQL view and DLL/profile constants. Distinguish persisted types from resolved IDs and from slot status. Do not infer 20 available slots from 20 persisted history rows. Do not disclose passwords: record only empty/nonempty and synthetic probe results. |
| MEASURE-C2C-OPTIONS-PROFILE | OPTIONS-menu-12. What display/capability data belongs with FSResID 146? | Record primary desktop metrics, physical client bounds, Windows DPI, DX11 backend, UIManager:GetResCount and every zero-based GetResInfo six-result tuple. Record selected cached/committed mode, window dimensions, AA-supported sample counts, GPU-decode and medium-leader capabilities. | Preserve the entire ordered list with timestamp, GPU/driver and result arity. A stored selected index, 3840×2160 window dimensions or MSAA=8 does not prove enumeration, desktop size or capability. A synthetic list must have its own profile name and cannot qualify owner M1 acceptance. |
| MEASURE-C2C-OPTIONS-CACHE | OPTIONS-menu-13. What values exist before hidden Options constructs? | Record every getter in the contract's input table before construction and after an explicit authorized cache synchronization. Compare current versus cached values and the INI snapshot. Observe credential presence and masked result without reading/logging a real secret. | Preserve bool/number/string distinctions, empty strings, multi-result arity, tooltip units and initialization order. Missing INI fields are not zero defaults. Do not perform Apply/Commit or overwrite the owner's configuration as part of observation. |
| MEASURE-C2C-EXPOSURE | GAMECORE-exposure-12. Does replacement Lua change the cold-state exposure, and how do other entry routes differ? | Log type/nil for Game, Map, Players, Teams, PreGame, DB, GameInfo and GameDefines immediately before each EUI core include, with context generation/source hash. Treat cold entry, hotload, return-from-game, invitation and dedicated entry as separate experiments. | Cold static EXE gating is resolved, but a truthy Lua-injected Game changes the EUI branch. Record actual lookups separately from function invocations. Do not manufacture a gameplay namespace in order to probe it, and do not call a map function without a valid game. |

## Event, text and control observations

| Proposal | Rules / question | Later measurement | Required evidence / consequence |
|---|---|---|---|
| MEASURE-C2C-PREGAME-EVENTS | PREGAME-menu-17; EVENT-14. What indirect events surround settings and DLC reload? | Record monotonic markers at FrontEnd entry, both settings-load entry/return points, ActivateDLC entry/return, AfterModsDeactivate/AfterModsActivate, context destruction/recreation, shown-handler return, SystemUpdateUI post and RestoreUI handler entry/exit. Record all actual subscribed Events/LuaEvents in that interval. | The explicit MainMenu post follows settings return; the settings provider must not synthesize RestoreUI. Identify selected-DLL or rebuild effects rather than attributing every subsequent event to LoadPreGameSettings. Preserve context generation and nesting. |
| MEASURE-C2C-EVENT-QUEUE | EVENT-13. When and in what order are queued records drained? | In a separately authorized probe context, post distinct tags and duplicates, nested posts during a handler, and CallImmediate separately. Put sequence markers before/after posting and at update/draw/handler boundaries; include two contexts. Observe controlled callback failure/removal only as a separate case. | Enqueue keeps distinct records and LuaEvents is synchronous. Neither fact proves frame scheduling, multi-producer delivery order or reentrant drain policy. C3c may use an explicit fixture pump, clearly labelled; native scheduling remains NOT VERIFIED. |
| MEASURE-C2C-TEXT | TEXT-26. Which rich-text/Unicode behavior remains beyond the bounded menu cases? | Use original EULA, LegalScreen and ContentSwitch strings with real selected fonts, plus synthetic non-secret text in an authorized probe. Capture resolved localization output, stored GetText, glyph runs/font identities, color layers, line advances and rectangles. Vary wrap/truncation limits immediately below/at/above a measured boundary. Include an icon beside text and a nested color reset/pop distinction. | C2c resolves the 22 named upper expressions, absent positional argument, plain © wrapping and token/data lookup. Mixed-font baselines, complex formatting, malformed tokens, language-dependent breaks, combining characters, UTF-8 look-behind edges, ReduceOnTruncate and IME remain open. Preserve glyph and screenshot hashes; do not use a missing glyph as evidence for full Unicode fallback. |
| MEASURE-C2C-EDIT | EDIT-23. What are actual user-action callback payloads? | Separately stimulate a keyboard edit/commit, check toggle, slider movement and pulldown selection in real menu controls. Record callback arity/types/values, void payloads, focus, CallOnChar and control state. Probe obscure empty/ASCII/non-ASCII synthetic strings with screenshots and glyph counts. | Initialization produces no such interaction payloads. Obscure stars are resolved for bounded plain text; long inputs, grapheme clusters, IME, focus/selection and markup-like passwords are not. Never record a real password. |
| MEASURE-C2C-DB | DB-13. Which error/cache edge semantics are still unbounded? | Use read-only SELECT/PRAGMA queries with supported menu columns, then separate malformed-SQL and duplicate-alias cases if authorized. Observe table-filter booleans, missing indices/columns, cached row identity, iterator lifetime and cache generation across an actual data rebuild. | Do not infer write permission from native DB.Query capabilities. Normal menu query/iterator/metatable rules are resolved. Error wording/timing, exotic column types, concurrent cursor mutation and rebuild invalidation remain open; no passing vector assumes them. |

## Subsequent navigation and newly reachable providers

| Proposal | Rules / boundary | Later action and evidence |
|---|---|---|
| MEASURE-C2C-PREGAME-NAVIGATION | PREGAME-menu-19 | Observe Reset's full seed/clock policy, save-header/active-slot result shapes, write timing and network-slot transitions only under a separate navigation brief. This task did not read saves, invoke GetFileHeader, start/load a game or persist settings. Native bodies existing in a loaded Lua chunk are not evidence they ran before RestoreUI. |
| MEASURE-C2C-OPTIONS-ADJACENT | OPTIONS-menu-14 | After GetMaxResolution is implemented, account for the real audio knob and language/capability calls reached next. UserSettings.ini audio inputs are Music=44, Effects=44, Ambience=45, Speech=44, but they do not establish knob ID/normalization semantics. Search existing contracts first; otherwise obtain typed read-only observations and a new contract. C3c must retain newly reached UNKNOWNs instead of supplying fabricated success values. |

Earlier C2/C2b gaps persist where not explicitly narrowed: live mount/skin
selection and activation/reload identity, reference capture and pixel tests,
interactive input/IME, ScrollAnim pixels and other unmeasured renderer paths.
The static finding that the cold menu omits Game/Map is not full DLL ABI
conformance or evidence that the x64 M3 host has already supplied gameplay.

## Stop/acceptance distinction

The analyst deliverables can be complete while these runtime questions remain
open. C3c's execution checkpoint requires real completion of all 45 eager
contexts and their includes, the shown handler and RestoreUI, with explicit
profile inputs and actual vector outcomes. A new unsupported call makes that
run partial. Even a complete declared-profile run cannot pass owner M1 until
the applicable runtime/source/reference gates in m1-main-menu-contract.md
are measured and satisfied. Missing evidence is NOT VERIFIED, never PASS.
