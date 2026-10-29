# C7c handoff — M4 windows and four M2 rows

**STATUS: PARTIAL — ANALYST under 14a, `codex/C7c`. Implementers receive
`client/spec` only.** All requested document areas are delivered: save/load
4/4 contexts, choices 12/12, splashes/turn presentation 10/10, M2 tail 4/4,
plus five supporting contexts. These counts mean bounded contracts with named
gaps, not original execution, engine acceptance or proof of ten-turn coverage.
The [provenance record](c7c-provenance.md) also records a gate-recheck cadence
deviation; resource thresholds passed before every analyzer launch.

Start with [the contract](c7c-contract.md), then the authoritative
[window matrix](c7c-windows.json), [56 save providers](c7c-save-providers.json),
[source seal](c7c-sources.json), [rule families](c7c-families.json) and
[unresolved proposals](c7c-unresolved.md). The five `c7c-calls-*.json` inventories
retain exact source call spelling and include sites; a spelling is not evidence
of a receiver's runtime type. Core readbacks must be real, legal and current.

## Save/load: expected results

| Context | Expected outcome through original source | Engine/client dependency and remaining boundary |
|---|---|---|
| GameMenu, row104 | Correct session/mod-dependent Save/Load/QuickSave visibility; quicksave returns to game first; balanced timer semaphore. | SESSION and CASE below; private SAVE adapter. No guessed victory/session flags. |
| SaveMenu | Edit/default name, exact byte validation and uppercase collision search; explicit overwrite/delete confirmation; local metadata/art or ten sparse cloud slots. NameBox Enter callback invokes OnSave even when validation disabled the button; the context itself has no Return branch. | SAVE, SESSION, CASE. Preserve failed private publication visibly and keep the old checkpoint. Native zero-result/false return is not persistence proof. Q-C7C-FILELIST remains material. |
| LoadMenu | Local/auto/cloud selection, source sorting, header/requirements/status rejection; SP emits PlayerChoseToLoadGame then disables Start/dequeues. Escape cancels confirmation first; Return does not load. | SAVE and SESSION. v2 loader/reconstruction, no direct UI.LoadSaveFile substitution. Status1 tooltip failure and unguarded cloud absence remain explicit. |
| LoadScreen | Suppress native popups during initialization; SP Continue emits LoadScreenClose, unpauses, then releases suppression. | Existing CL5 exact healthy-v2 reload, SESSION and POPUP-PRODUCERS. UI generations/selection/focus/queues are reconstructed, not serialized as native equality fields. |

`CL-C7C-SAVE` names **client integration** with the existing CL5 writer and
loader, not a missing engine gameplay command. Restrict every operation to the
PRIVATE save root. Keep M4-P1: autos after completed human rounds 2/4/6/8/10
from H130, keep20 after successful publication, and exact reload equality.
Native autosave requests have a separate absolute-turn/phase policy; log them
without moving M4-P1 publication into an unsafe AI phase. Cloud capability is
conditional; this task performed and authorizes no Steam save write.

The native file-list wrapper writes keys0…N−1, while both selected menus use
`ipairs`; raw keys, count, stale tail and visible rows require a later reference.
Do not silently turn that discrepancy into a claimed original one-based API.
Headers have thirteen projected fields and no thumbnail; preview uses source
civilization/map art. Cloud writers use the precise wrapped-arithmetic gate in
C7-SAVEFILES-16; an imagined general free-space comparison would differ.

### Original layout-8 header GameType (29 October)

The existing original-save header service must supply the missing `GameType`
to `PreGame.GetFileHeader`. For supported layout8, read one signed 8-bit integer
immediately after the 32-bit turn, following the two length-prefixed GameVersion
and Build strings and before PlayerCivilization. Its location follows parsed
lengths. Sign-extend to the exposed integer; do not infer it from a directory,
profile or filename, use a fixed owner-specific position, or substitute zero.
Keep existing layout8 and complete-header validation; no new layouts are admitted.

`GameTypes` in public `CvEnums.h` defines none=-1, single-player=0, network=1,
hotseat=2 and email=3. This is distinct from new/loaded `GameStartTypes`.
The field accessor preserves unknown signed values without clamping; they do
not establish load eligibility. The measured owner save SHA256
`613bc25e528579afc21fa44181edf2b6e74ef301cef72b426ccd04f2e04a2fff`
contains GameType0. This is an observation of that input, not a default.

Required cases for the real header service: `00 -> 0`, `01 -> 1`, `02 -> 2`,
`03 -> 3`, `7f -> 127`, `80 -> -128`, `ff -> -1`; varied version/build lengths
must move the field without changing the value. Missing field bytes, truncated
lengths/strings/turn, unsupported layouts, unreadable files and invalid complete
headers retain the existing failed-header path (zero Lua results), never a
successful single-player header. Preserve all downstream string/list/bounds checks.
These negative cases specify fail-closed service behavior; malformed-save
behavior in the original executable has not been measured.

Acceptance remains host header -> client `PreGame.GetFileHeader` -> actual
MainMenu/SinglePlayer/LoadMenu listing and selection of the owner save. Static
qualification and local prefix checks do not establish this integration or its
visual result. This closes one C5z dependency, not the save/load task itself.

## Mandatory choices: expected results

The abbreviations READBACK and POPUP-PRODUCERS below refer to named integration
gaps, not a request to rebuild existing CL5/CL7 verbs. Preserve C5c's distinct
native request, context visibility, timer semaphore and Shown/Processed state.
Closing a view never supplies the gameplay answer.

| Context | Expected accepted answer / outcome | Engine dependency |
|---|---|---|
| TechTree, with TechPanel | Research/free/stolen choice uses exact `research_choice` shift/free-count/theft-target/type tuple; queue clear is NO_TECH/free0/theft−1. | CL5 verb; READBACK and POPUP-PRODUCERS. Free count is read from player, not inferred from popup Data3. |
| SocialPolicyPopup | Policy/tenet, branch and ideology switch use their original distinct messages and CL5 tuples. Nested confirmations and the source's unusual ChangeIdeologyConfirm Escape behavior remain intact. | CL5 `policy`, `policy_branch`, `ideology_switch`; READBACK, POPUP-PRODUCERS. |
| ChooseIdeologyPopup | Confirm chosen branch once; Escape closes nested tenet/confirmation layers before the root. | CL5 `ideology_choice`; READBACK, POPUP-PRODUCERS. |
| ChoosePantheonPopup | Data2>0 selects pantheon list, otherwise reformation list; both source answers SendFoundPantheon with their own allowed belief domain. | CL5 pantheon/reformation; READBACK, POPUP-PRODUCERS. |
| ChooseReligionPopup | Found/enhance use city XY, exact belief ordering, optional bonus and encoded custom name as documented; Return is consumed without committing. | CL5 `religion_found`/`religion_enhance`; READBACK, POPUP-PRODUCERS. |
| ChooseFreeItem | Great-people branch shows currently trainable candidates and confirms SendGreatPersonChoice(player,unit); free-item count is not decremented by closing. | GREAT-PERSON, READBACK, POPUP-PRODUCERS. Original priority eUtmost68. |
| ChooseFaithGreatPerson | Confirm SendFaithGreatPersonChoice(player,unit), with real counter/eligibility readback. Selected source has no Escape/Close handler. | GREAT-PERSON, READBACK, POPUP-PRODUCERS. Do not invent a close-as-choice path. |
| EventChoicePopup | MODDER_10 Data1 player/Data2 parent event; accepted choice uses `event_choice`, then current state is read again. | CL5 verb; READBACK, POPUP-PRODUCERS. |
| EventChoicePopupCity | MODDER_8 additionally uses Data3 city; answer is `city_event_choice`, not the player event verb. | CL5 verb; READBACK, POPUP-PRODUCERS. Preserve source camera/FX differences between Close and commit. |
| LeagueOverview | Exact enact/repeal vote/choice and abstain tuples with current budget; reset edits local allocation; commit sends a sequence. | CL5 votes, existing proposal verbs; READBACK, POPUP-PRODUCERS. Sequence is not atomic; stop/refresh on rejection. |
| CityView | CHOOSEPRODUCTION acknowledges before selecting city. Original order/Alt/Shift/Ctrl flags map to `production_push`; unit/building purchase uses CL7 currency/type tuple. | CL5, CL7, CL6 city screen, READBACK; PRODUCTION for project purchase. Selected EUI ProductionPopup is empty. |
| PuppetCityPopup / GenericPopup | Extended CITY_CAPTURED retains five integer fields and two booleans. Annex/puppet/raze/liberate use exact original action semantics; View City creates no city decision. | CL7 city verbs; CAPTURE, READBACK, POPUP-PRODUCERS. OCC disband is not raze; close does not decide. |

The sealed GenericPopup include closure also covers CONFIRM_CITY_TASK raze
confirmation and ANNEX_CITY. Their Yes/Annex callbacks map to CL7 tasks;
No/Leave Puppet have no gameplay callback. Legacy LIBERATE_MINOR is distinct:
Yes calls SendLiberateMinor, No Puppet creates a puppet, **No Annex has no
callback**. Its native producer/equivalence remains CAPTURE if actually reached.
See C7-CHOICEUI-14/15; do not manufacture a current capture producer from this
legacy source fragment.

## Informational and turn windows: expected results

| Context | Expected display and dismissal | Dependency / acknowledgement |
|---|---|---|
| WonderPopup | Valid completed building, quote/audio and five-second 2D image zoom; early/start-turn guard honored. | READBACK, POPUP-PRODUCERS; source Close/Escape/Return and balanced Shown/Processed. |
| NewEraPopup | Data1 era art/text; close unloads texture. | READBACK, POPUP-PRODUCERS; source Shown/Processed, no era mutation. |
| NaturalWonderPopup | Plot XY/feature and era-scaled positive yields, supplied gold/first-finder metadata. | READBACK, POPUP-PRODUCERS; close only acknowledges. Selected source's undefined OnClose active-player hook is not a working close guarantee. |
| GreatPersonRewardPopup | Unit type and active-player city, original portrait/name; unload portrait before dequeue. | READBACK, POPUP-PRODUCERS; no great-person-choice command. |
| TechAwardPopup | Data3 technology, quote/help/unlocks; ignore −1; ContinueButton closes. | READBACK, POPUP-PRODUCERS; no new research command. |
| GoldenAgePopup | Fixed 2D art/text/audio; source ignores payload data. | POPUP-PRODUCERS; effect already exists, close does not activate it. |
| EventPopup | MODDER_9 outcome choice/player; parent art/default and scaled help, source notification before queue. | READBACK, POPUP-PRODUCERS; outcome acknowledgement, not event choice. |
| CityEventPopup | MODDER_7 city or spy owner/spy route; source city fallback and conditional notification; FindOnMap optional. | READBACK, POPUP-PRODUCERS; close and map focus remain separate. |
| EndGameMenu | Typed EndGameShow(type,winningTeam), original win/loss branches, 2D zoom/audio/defer and optional ranking/replay/demographics. | ENDGAME plus READBACK/POPUP-PRODUCERS integration. No SerialPopup Shown/Processed; permitted Back requires extended-game command. |
| TurnProcessing | Correct met/unmet player identity, minor grouping and barbarian filtering; reverse fade at human/remote completion. | Existing CL5 flow/C5c timer; POPUP-PRODUCERS. No popup acknowledgement or Escape-to-end-AI. |

City capture is the mandatory GenericPopup path above. The examined public
**raze path sends city messages and replay text, not a separate razed modal**;
owner/observer/revealed-alive-player visibility is specified by C7-SPLASHUI-14.
It needs no invented Close or Processed event. All listed cards and zoom/fade
controls stay 2D. World LookAt/FX, leader scenes and world/city rendering retain
their independent 3D contracts and acceptance boundary.

## M2 tail and supporting contexts

| Row/context | Established contract and expected result | Remaining dependency |
|---|---|---|
| 103 TopPanel | TextButton SetText rebuilds text, updates control bounds from measured text extent, then reanchors; source measures both stacks and sets bars to stack width+15. | C5d control/layout adapter after formatter; real-window overlap/pixels still Q-C7C-TEXTBUTTON-PIXELS. |
| 71 DiploRelationships | Eligible Denmark package's unique FPK entry provides CivSymbolsColor32_DLC_04.dds; exact package, payload hash and atlas metadata in c7c-tail.json. | C5d conditional package mount/texture adapter. Historical activation is not a current cold Steam entitlement query. |
| 118 DebugMode | Successful owner mod reload uses flags2; absent UnitVisConfig.ini gives normal unit/member scale1/1; alternate bit0 mode is distinct. | C5d registry adapter; Q-C7C-ART-RUNTIME for actual final-session mode. Preserve C4l UnderConstruction correction. |
| 95 CultureOverview | Tourism tooltip passes float(times100)/100 before widening to localization; exact loaded formats and early returns are sealed. | CL-C4O-TOURISM exact City.GetYieldRateTooltip(6) rerun on compatible bundle; retain old containment until that receipt. |

TechPanel is the selected research producer companion. ProductionPopup's empty
source is intentional. GenericPopup supplies shared capture/confirmation
lifecycle and ordered all-match includes. VictoryProgress is optional navigation;
MPTurnPanel remains a sealed companion outside ordinary one-human SP flow.
They do not add five invented mandatory encounters to the denominator.

## Nine named engine dependency groups

| Full identifier | Concrete work / existing boundary |
|---|---|
| CL-C4O-CASE | Implement hash-bound formatter upper/lower and qualified Unicode/context/locale behavior; key lookup precedes transformation. Other C4o named modes remain separate. |
| CL-C7C-SESSION | Real loaded PreGame values, header/map/session/capability readback. Use the 56-provider table; missing core map-preview delegation is explicit. |
| CL-C7C-READBACK | Qualify actually reached provider calls, receiver identity and fresh legality/counters on the owner thread, including pending-safe routes where needed. |
| CL-C7C-POPUP-PRODUCERS | Connect ordinary/extended payloads and typed lifecycle events, current request identity, suppression and acknowledgements; preserve already contracted C5c shapes. |
| CL-C7C-GREAT-PERSON | Audited free and faith great-person commands with legal unit/counter/spawn preflight. Public decrement behavior does not justify decrementing with no valid spawn city. |
| CL-C7C-CAPTURE | OCC disband, UI.ChooseProduction follow-up and legacy SendLiberateMinor equivalence if reached. Existing CL7 annex/puppet/raze/liberate remain available. |
| CL-C7C-PRODUCTION | Project purchase command/preflight if reached; unit/building purchase and ordinary queue operations already have routes. |
| CL-C7C-ENDGAME | Extended-game command and special end-game producers if reached; ordinary typed producer is statically contracted. |
| CL-C4O-TOURISM | Exact-context compatible-bundle tooltip execution and matching numeric/format receipt; contract only here. |

These are work groups, not nine newly designed ABI functions. CL9 and C5d are
concurrent; this launch checkout does not contain the requested CL8 report/core
sections, and no unseen implementation is asserted. Preserve C5e pending
diplomacy ownership and interactive continuation; never execute both raw source
mutation and its player_v1 interception.

## Acceptance and delivery

Eight isolated computational families contain **87 groups:79 resolved and8
UNKNOWN,277 vectors**. Every resolved group has at least3 vectors and every
family at least10. UNKNOWNs have proposals rather than fabricated passing
expectations. `python client/tools/contract_vectors.py --suite c7c` and the
same command with `--self-test` pass. All ten suites and their self-tests pass
document checks; all132 inherited vector files remain byte-identical.
[Verification](c7c-verification.json) records the exact counts and limits.

Implementers must report execution, repeatability, host/core parity, bounded
original conformance, private reload equality and encountered coverage
separately. No game/engine/UI preview/ten-turn run occurred here. An unencountered
conditional window is NOT ENCOUNTERED, not PASS. Exact current state must select
the next original window; this contract does not pre-script ten turns' choices.

Local commits: contract/data `ef85d4c`; families/vectors and final provider
clarifications `09bcc6f`; this handoff/provenance/report set is the third commit.
No push or merge is part of C7c.
