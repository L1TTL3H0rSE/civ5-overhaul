# C4h measured implementation limits

This is the IMPLEMENTER's gap register, not an amendment to C4g. The complete
1,458-entry / 63-area surface is the registration envelope. The 3,984 candidate
receiver sites and 7,666 UNKNOWN sites keep their existing proposals; a captured
function, registered context or successful frame is not successful execution.
Final counts, hashes and each affected source:line are in
`stand/evidence/c4h-m2.json` and the retained per-run `c4h-observed.json`.

| Dependency | Measured state and implementation boundary | Required input |
|---|---|---|
| CL-C4G-GAMECORE-SURFACE | `client/src/lua_host.cpp:282`: the exact attached CL5 namespace list has no dynamic GameEvents service. Its full manifest method set is registered, but operations refuse instead of pretending a client-local subscription is a real core hook. The intermediate generation's TeamTechResearched/GetBombardRange local registrations were identified during self-review and are not final native-hook successes. `client/src/sv_session.cpp:99`: interactive T129 returns a mandatory production pause; ordinary caller Lua then refuses engine reentry. | Real dynamic core hook/aggregation bridge. For live interactive HUD at a mandatory pause, a supported caller-Lua read boundary. Static T129 captures use the existing synchronous API on the same CL5; the isolated interactive command copy explicitly submits the canonical Library choice before resuming. |
| CL-C4G-PREGAME | `client/src/m2_settings.cpp:15`: all 104 names are registered, but CL5 exposes no shared `ICvPreGame1` acquisition/forwarding ABI. The owner's EUI core library reaches GetCivilization at line 544; IsMultiplayerGame, GetSlotStatus and Network seed reads also fail explicitly. Cold-menu fields are not loaded-session data. `client/src/m2_renderapi.cpp:29` keeps the PreGame timer-length getter separate from CL5's actual DLL timer readback. | A public shared-core PreGame bridge for the 92 linked members, including found/missing options and optional-interface qualification. Public VP interface declarations alone do not provide an acquisition route. |
| CL-C4G-LOCALIZATION | `client/src/m2.cpp:199`: the isolated real `Game.GetTurnString()` call on the exact CL5 bundle exits 78 with `Localization::String::toUTF8.transform "number #"`. Independent core turn/year and economy values are retained; they are never inserted as replacement TopPanel labels. For this exact core/gamecore hash pair, capture calls raise a named Lua error at that fatal method. The isolated date probe still calls the original method. | Core localization transform implementation and a successful real date call. The error boundary is not a localization fix or a completed native date lifecycle. |
| CL-C4G-MOD-REGISTRY | `client/src/assets.cpp:505` admits only an exact declared physical/evaluated addin source and checks its hash. This executes all 22 root sources. `client/src/assets.cpp:527` preserves the 24 import collisions; 47 missing declarations and unresolved TradeLogic include order remain. Shared ConfirmKick/ChangeSmtpPassword are absent from the eligible mount profile. `Modding.GetInstalledMods` also lacks its provider. | Owner ordered Activated ModFiles and IncludeFileList trace, eligible Common package order/flags, installed-mod metadata. No winner may be inferred from Enabled rows or an addin's absolute path. |
| CL-C4G-ART-DATA | `client/src/m2_surface.cpp:121`: shared ArtInfo table/listener identity and supplied ordered registry vectors work. Actual Units/UniqueUnits/UnitMembers/Wonders/Resources/Improvements registry input is absent; DebugMode fails on the explicit art error. | Native art registry order, key shape and records. GameInfo.Units is not an art registry. |
| CL-C4G-WORLD-C6 | `client/src/loaded.cpp:97`, `client/src/m2_renderapi.cpp:53`, `client/src/m2_handles.cpp:85`: loaded M2 has no qualified native world/view, terrain-height, orientation, projection or anchor visibility provider. Missing is not the explicit no-map branch. The separate C6 diagnostic camera is retained; its tests do not establish native restoration. Water resource presence/refresh remains unavailable. | Qualified loaded world/camera conversions and renderer resource lifecycle, with actual texture dimensions and legend/style-clear consumers. |
| CL-C4G-UNIT-COMBAT-INFOS | `client/src/m2_providers.cpp:23`: overlay native mode 6 refuses without ordered unit-combat IDs/descriptions. The dropdown-to-native mode mapping is explicit; database row positions do not become IDs. | Published core/data enumeration with count, IDs, ordering and localized names. |
| CL-C4G-UI-SELECTION | `client/src/m2_bridge.cpp:80`: CL5 selection, notification, UI and timer state are copied from the shared core. Live Unit/City/scratch wrapper checks are separate from panel execution. `client/src/loaded.cpp:127` requires the owner portrait/flag override provider. `client/src/m2_nativeui.cpp:57` and `client/src/m2_nativeui.cpp:124` refuses missing real semaphore, city-blocked and city-refresh mutations. Failed UnitPanel/TopPanel/NotificationPanel initialization is not repaired by substituting labels or objects. | Owner art override and missing native mutation bridges, plus successful source-owned panel initialization and selected-object content callbacks. |
| CL-C4G-NETWORK-COMMANDS | `client/src/m2_bridge.cpp:63` uses the current CL5 envelope and records exact requests/replies. Research free/steal/Shift, production Alt/Shift/Ctrl, policy adoption, notification actions and clear=true unit cycling use named CL5 routes. `Game.CycleUnits` without the complete tuple or with clear=false refuses. Policy removal and other unqualified Network tuples remain unsupported; Network.IsPlayerKicked has no provider. | Remaining exact native command/query mappings and legal state coverage. The disposable command probe cannot qualify every tuple or the original input phase. |
| CL-C4G-DATABASE | `client/src/m2_application.cpp:57`: DB/query/UserData adapters have retained lifetime and scalar/null/exhaustion checks. Owner `Modding.OpenSaveData` has no qualified persistence provider; InfoAddict and IGE report this failure. No empty database is created to impersonate saved mod state. | Actual serialized SaveData backend bound to the loaded save generation, with explicit write policy for working copies. |
| CL-C4G-OPTIONS-CORE | `client/src/m2_settings.cpp:47`: typed cache/current fields and bounded Sync/Commit vectors execute. Platform/core propagation is separate and fails when unavailable. No owner option file is written by the probes. | Native apply/persist provider and resolution/AutoSmall input qualification. |
| CL-C4G-SESSION | `client/src/m2_session.cpp:12`: supplied lists, socket/HTTP objects and result shapes execute without external connections. Owner lobby, remote wait, slot claims/names and platform session provenance remain absent. | Real session provider with absence versus empty-list distinction and ordered records. |
| CL-C4G-MAPLOADER | `client/src/map_preview.cpp:105`, manifest map-loader entries: existing bounded DATA loader is retained. General scenario and slot setup are not established by M2 source registration. | Qualified map/scenario identity and forwarded result tuples for the requested path. |
| CL-C4G-FILES | `client/src/m2_application.cpp:86`: ordered SaveFileList/category plans and supplied metadata are checked; no owner saves are changed. Native filesystem enumeration order/path-category mapping is not supplied for every service. | Explicit qualified read-only path/category/metadata provider. |
| CL-C4G-STEAM | `client/src/m2_session.cpp:12`, `client/src/lua_host.cpp:1182`: registration and supplied-state boundaries do not prove cloud/overlay/achievement availability. | Real platform provider and separately authorized external operations. No network/cloud action was performed. |
| CL-C4G-AUDIO | `client/src/m2_signals.cpp:100`: script resolution and typed requests are distinct from live playback. Missing sound IDs/output fail explicitly, and negative IDs do not become successful silence. | Actual audio script/model/output service and option application. |
| CL-C4G-APPLICATION | `client/src/m2_application.cpp:49`, manifest fallthrough in `client/src/lua_host.cpp:1182`: typed supplied application/file/profiler state is tested. Missing capabilities, replay/credits/leaderboard rows and unresolved diagnostics remain named failures. | Actual provider state for each requested row/domain. |
| CL-C4G-INPUT | `client/src/sv_input.cpp:3`, `client/src/m2_yield.cpp:11`: the client's own pointer/modifier/focus stream is separate from native world picking. Source-owned plot help and yield consumers are not completed by retaining a request. | Qualified logical-to-world picking and event phase at the declared camera. No Computer Use was used. |

The native event registrations, argument conversions and consumer records do
not qualify missing producer payloads. `MEASURE-C4G-EVENT-PAYLOAD`,
`MEASURE-C4G-UI-PHASE`, `MEASURE-C4G-WORLD` and the existing per-entry UNKNOWNs
remain in force. Full-world engine callbacks stay private until fog/visibility
and event conversion are qualified. Registered handlers with no delivered event
are reported as NOT RUN for that phase.

The fixed target ledger uses manifest IDs 0–124. C4f's historical 77/125 count
was remeasured on CL5, but its denominator was the contexts actually attempted:
it included conditional CivilopediaScreen/VPUI_common while the fixed
EspionageOverview/EmptyPopup target was never constructed. On the fixed envelope
the same baseline is 76 complete / 124 attempted of 125. Both counts are kept.
The lower fresh C4h count exposes real missing loaded providers that the previous
cold-menu path did not distinguish; it is not a completed HUD regression fix.

Strict historical vector outcomes are retained, including inherited C4 failures
and SV's river/route failures. Two C4-HANDLES texture-offset vectors expose
float32 UV values versus decimal expectations (for example 0.20000000298023224
versus 0.2). No expected files, pins or tolerance were changed to make them pass.
The full runner keeps all 1,765 vectors and reports NOT RUN separately.
Its 238 NOT RUN results include 156 C5 vectors outside the M2 adapter,
27 older C4e source/provider fixture paths not exercised by
`client/src/vectors_c4e.cpp:262`, and real core/framework/selected-object or
declarative-evidence cases. These are coverage limits, not passing provider
implementations; separate live command records do not turn those vectors green.

Owner M2 pixel conformance is **NOT VERIFIED until the Astra reference**.
Three stable own frames and successful draw submissions do not establish native
geometry, readable HUD content, completed controls or accepted owner pixels.

Own 1917x1060 preview inspection also fails basic HUD readability: TopPanel
labels overlap/clip at the top corners, unit/notification content is absent,
and the minimap has no scene texture or legend. The visible-control ledger
means node/ownership inclusion, with FAILED draws retained; it is not a claim
that every submitted label is readable. The underlying source initialization
failures remain listed above rather than being hidden by replacement labels.
