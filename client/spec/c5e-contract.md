# C5e — Original AI diplomacy UI and answer contract

**ANALYST under 14a. Implementers receive client/spec only.** This is the
executable-owned 2D diplomacy contract for C7a Q-DIPLO and C5b C5B-RESUME-UI,
conditional on CL8 qualifying attached Lua during a returned pending decision.
It changes no client or engine implementation. Branch `codex/C5e`, launch HEAD
`2df6c05071749a609c34d2eeb99a9ffe81f6a3a5`, 12 October 2026.

Both recorded T128 answers map to the original controls:

| Decision | Original context/control | Original terminal call | Recorded player_v1 request |
|---|---|---|---|
| Speaker9, state12 BLANK_DISCUSSION | DiscussionDialog / BackButton | `UI.RequestLeaveLeader()`; no FromUIDiploEvent | `1 2 128 diplomacy 0 -1 diplomacy_choice 9 0 -` |
| Speaker16, state4 TRADE_AI_MAKES_OFFER | DiploTrade / CancelButton, labelled REFUSE | Clear scratch, `Players[16]:DoTradeScreenClosed(true)`, reset repeat count, dequeue, `UI.RequestLeaveLeader()` | `1 3 128 diplomacy 0 -1 diplomacy_choice 16 0 -` |

The first speech is information about an existing friendship. It is not the
state28 invitation to become friends. The second decision is an open-borders
offer. Its optional Equalize visibility and ACCEPT-versus-PROPOSE label require
a native value not retained in the two pending descriptors. These mappings do
not claim that either original screen was executed or visually accepted.
Evidence: DATA.C5b, DATA.CL5, retained CL5 canonical receipt; CORPUS
VP.Discussion:194-195,272-307,765-794 and EUI.Trade:517-608,825-849,963-967.

## Evidence and source selection

[c5e-diplo.json](c5e-diplo.json) seals source hashes, nine mod descriptors,
public enum values, retained receipts, label values, both decisions and every
rule. Source references use its normalized newline convention. CORPUS is the
installed source selected by the C4j profile; CORPUS-public is the open DLL
source; DATA is a retained measurement or an explicitly identified adapter
requirement; BINARY names a bounded static area. UNKNOWN includes a proposal.
No binary addresses, disassembly or decompiled implementation are handed off.

The C4j `owner-nine-active` reconstruction in [vfs-winners.json](vfs-winners.json)
is authoritative for this profile. It is not a new native load capture.

| Surface | Selected source alias | Selection evidence |
|---|---|---|
| LeaderHeadRoot Lua/XML | EUI.Root / EUI.RootXML, mod3a | C4j collision winners; verified bytes |
| DiscussionDialog Lua/XML | VP.Discussion / VP.DiscussionXML, mod2 | C4j collision winners; verified bytes |
| TradeLogic include | EUI.Trade, mod3a | C4j include winner and collision winner |
| DiploTrade Lua | EUI.DiploTrade, game `UI_bc1/Improvements/DiploTrade.lua` | No mod Lua import; C4j mount precedence and EUI.Package Improvements skin |
| DiploTrade XML | CP.DiploTradeXML, mod1 | C4j imported source |
| DiploCorner Lua | EUI.DiploCorner, mod3a | C4j collision winner |
| NotificationPanel Lua | EUI.Notification, mod3a | C4j collision winner |

Do not use the base-game leader files or the game's unmodified EUI TradeLogic
in place of these winners. Root XML loads hidden DiscussionDialog and DiploTrade
children (83-84); DiscussionDialog XML also declares hidden DiscussLeader (163),
used by human navigation outside the bounded pending answer set. No
DiplomacyUIAddin entry was found in the nine sealed mod descriptors.

## Dispatch, scene and modal ownership

The native boundary is
`GameplayDiplomacyAILeaderMessage(speaker,state,speech,animation,data)`.
The Lua event is `Events.AILeaderMessage` with those five arguments, in that
order. `speech` is already formatted UTF-8. Copy the callback and borrowed ABI
records before another call can invalidate them. `data` is not automatically a
player: its meaning is state-dependent; state30 uses the target major player.
Evidence: CORPUS-public VP.Engine:276; BINARY UI-C5E-DISPATCH/Payload.

The native ingress rejects a game not finally initialized, or a game with a
victory and GAMESTATE_OVER. For a first SP speaker it posts a leader
application-state request before the AILeaderMessage serial record. A message
from the current speaker is posted immediately; a different speaker is appended
to a FIFO presentation queue. This establishes posting order. It does not
establish the order of native listener calls, Lua listeners, show/hide callbacks
and rendered frames. Root context initialization is present in game startup.
Evidence: BINARY UI-C5E-DISPATCH/IngressQueue, ContextStartup.

The original Root listens to every leader message and queues itself at
`PopupPriority.LeaderHead=63`. Root states0/1/2 set RootUp=true; other states
seed an anything-else prompt behind their child screen without resetting RootUp.
Discussion handles the discussion states and queues at LeaderDiscuss=64 when
hidden. DiploTrade registers the included TradeLogic handler and queues at
LeaderTrade=65 when hidden. For the seven observed pending states:

| State | Symbol suffix | Foreground source route | Required response controls |
|---|---|---|---|
| 0 | DEFAULT_ROOT | LeaderHeadRoot | Back plus source-controlled human navigation |
| 4 | TRADE_AI_MAKES_OFFER | DiploTrade | Refuse, Accept/Propose; conditional Equalize; permitted pockets/table |
| 12 | BLANK_DISCUSSION | DiscussionDialog | Back only; Button1–Button11 hidden |
| 13 | BLANK_DISCUSSION_MEAN_HUMAN | DiscussionDialog | Button1 Sorry, Button2 Get over it; Back hidden |
| 28 | DISCUSS_WORK_WITH_US | DiscussionDialog | Button1 Yes, Button2 No; Back hidden |
| 30 | DISCUSS_COOP_WAR | DiscussionDialog | Buttons1–4; Back hidden |
| 41 | TRADE_AI_MAKES_GENEROUS_OFFER | DiploTrade | Accept, Refuse; pockets hidden and table covers shown |

Evidence: CORPUS EUI.Root:319-351, VP.Discussion:189-307,461-467,561-583,765-772,
EUI.Trade:276-410,825-977,984-1006; BINARY UI-C5E-DISPATCH/PriorityRegistration.
These seven states are the union found in retained CL5/R12 pending records,
not a promise that the owner's game can never produce another state.

The actual getter is **UI.GetLeaderHeadRootUp()**. SetLeaderHeadRootUp uses Lua
truth conversion (including truthy numeric zero), stores a boolean and returns
no Lua values. The flag controls root navigation and the RequestLeave gate; it
is not the native request's active flag and does not certify scene visibility.
`IsLeaderHeadRootUp` is not an established alias. Root's noninitial show emits
LuaEvents.EUILeaderHeadRoot then applies RootOptions visibility. DiploTrade's
noninitial show runs TradeLogic.OnShowHide before LuaEvents.OpenAILeaderDiploTrade.
Its OpenSimpleDiploTrade listener dequeues a visible trade context. The selected
DiploCorner has no AILeaderMessage/LeavingLeaderViewMode registration. The
LeaderheadPopupClosed/LeaderheadRootShow animation block in this Root is inside
`civBE_mode`; do not invoke it as BNW behavior. Evidence: BINARY UI-C5E-ROOT/Flag;
CORPUS EUI.Root:485-510,624-738; EUI.DiploTrade:22-44; EUI.DiploCorner.

NotificationPanel is another consumer of AILeaderMessage. If its leader
contexts exist, it stores the speaker and reparents CivPanel to the first
nonhidden context in source order Root, DiploTrade, DiscussionDialog, at
offsetY=0. EUILeaderHeadRoot forces root parenting; LeavingLeaderViewMode
restores the notification parent and original offset, clears leader mode/ID
and refreshes the list. This source order is not popup-priority order.
OpenAILeaderDiploTrade also calls OnBack on a visible SimpleDiploTrade; that
shared TradeLogic path can affect scratch. Preserve original show/listener
delivery and qualify overlap, rather than emitting repeated show events on
repaint. Evidence: CORPUS EUI.Notification:1886-1931,
EUI.SimpleTrade:28-45; C5-DIPLOUI-08.

Speech, titles, mood, table, button labels, input and BackupTexture belong to
the 2D client. The inspected backup branch uses player IDs greater than21,
not a test for “modded civilization”; it uses a still image. Native scene
consumers separately use speaker and animation. The animated 3D scene remains
the separate scene line. Neither rendering nor completing a 3D animation may
stand in for the required human answer. Evidence: CORPUS EUI.Root:121-156,
EUI.Trade:180-273; BINARY UI-C5E-DISPATCH/SceneConsumers.

Reuse C5-POPUPQ for queue/focus and C5-MODE/C5-ENDTURN for mode/control behavior.
The leader handlers do not establish a universal SetInterfaceMode-on-entry
transition. Native isDiploOrPopupWaiting combines popup/application-state and
native diplomacy conditions after an active-player guard; it is not RootUp.
Native CanDoControl(ENDTURN) requires canEndTurn and no focused UI; execution
also has its own AI-processing guards. In the CL5 pending phase ordinary
gameplay and a second end_turn command remain unavailable. No new popup semaphore
increment is justified merely by a leader panel being visible. Evidence:
BINARY UI-C5E-ROOT/WaitingPredicates; CORPUS-public VP.Game:3543-3549,3738-3772;
DATA CL5.README:524-555. Native entry/exit mode and cross-channel order remain
Q-C5E-DISPATCH.

## Exact original answers and wire domains

In the following table `S` is the copied pending AI speaker, `H` the active
human and `T` the copied fifth-argument target. `E(name,S,a,b)` means the
original `Game.DoFromUIDiploEvent(FromUIDiploEventTypes.name,S,a,b)`; this notation
does not authorize a raw DLL call in addition to the mapped command.
All diplomacy-choice requests use `UNIT=-1, X=S, SYMBOL=-` and `Y=choice`.
The completion mappings are for the current AI-initiated pending request.
Discussion Back with RootUp=true returns toward human-opened root navigation;
RequestLeaveLeader then does nothing and no completion choice is authorized.
The bounded offer path excludes PVP/review and a preceding concessions subflow.
Native AI proposal also requires no deal in transit; preserve that gate instead
of turning an original no-op into a submitted mutation.

| State/control | Original label key or source | Original calls relevant to the decision | choice |
|---|---|---|---|
| 0 Back | TXT_KEY_GOODBYE_BUTTON | Dequeue Root; SetLeaderHeadRootUp(false); RequestLeaveLeader | 0 |
| 12 Back | TXT_KEY_BACK_BUTTON | Dequeue Discussion; hide LeaderPanel; RequestLeaveLeader | 0 |
| 13 Button1 | TXT_KEY_DIPLO_DISCUSS_MESSAGE_SORRY | OnBack(true), as above; no E | 1 |
| 13 Button2 | TXT_KEY_DIPLO_DISCUSS_MESSAGE_DEAL | E(FROM_UI_DIPLO_EVENT_MEAN_RESPONSE,S,2,0), enum40 | 2 |
| 28 Button1 | TXT_KEY_DIPLO_DISCUSS_YES_WORK_TOGETHER | E(FROM_UI_DIPLO_EVENT_WORK_WITH_US_RESPONSE,S,1,0), enum18 | 1 |
| 28 Button2 | TXT_KEY_DIPLO_DISCUSS_NO_GO_IT_ALONE | E(FROM_UI_DIPLO_EVENT_WORK_WITH_US_RESPONSE,S,2,0) | 2 |
| 30 Button1 | TXT_KEY_DIPLO_DISCUSS_SORRY_NO_INTEREST | E(FROM_UI_DIPLO_EVENT_COOP_WAR_RESPONSE,S,1,T), enum22 | 1 |
| 30 Button2 | TXT_KEY_DIPLO_DISCUSS_HOW_DARE_YOU | E(FROM_UI_DIPLO_EVENT_COOP_WAR_RESPONSE,S,2,T) | 2 |
| 30 Button3 | TXT_KEY_DIPLO_DISCUSS_COOP_WAR_SOON | E(FROM_UI_DIPLO_EVENT_COOP_WAR_RESPONSE,S,3,T) | 3 |
| 30 Button4 | TXT_KEY_DIPLO_DISCUSS_COOP_WAR_YES | E(FROM_UI_DIPLO_EVENT_COOP_WAR_RESPONSE,S,4,T) | 4 |
| 4/41 ProposeButton | TXT_KEY_DIPLO_ACCEPT; state4 can become TXT_KEY_DIPLO_PROPOSE | If nonempty: scratch SetFromPlayer(H), SetToPlayer(S), UI.DoProposeDeal(); clear message flag; DoDemandState(false), which dequeues trade | 1 |
| 4 CancelButton | TXT_KEY_DIPLO_REFUSE | ClearItems; Players[S]:DoTradeScreenClosed(true); SetOfferTradeRepeatCount(0); dequeue; RequestLeaveLeader | 0 |
| 4 WhatWillMakeThisWorkButton | Original XML label | UI.DoEqualizeDealWithHuman(); clear message flag | 2 |
| 41 CancelButton | TXT_KEY_DIPLO_REFUSE | ClearItems; DoDemandState(false); clear/reset display; value=Players[S]:GetDealMyValue(empty scratch); E(FROM_UI_DIPLO_EVENT_REQUEST_HUMAN_REFUSAL,S,value,0), enum7 | 0 |

CORPUS evidence and per-rule vectors: [C5-DIPLOANS](contracts/c5e-diploans.md).
Public enum values are sealed in the manifest; resolve names through the loaded
enum surface rather than importing unrelated UI action IDs. The labels are
localized from these keys. Manifest `labels_en_US` preserves the retained
database values, including “Give us 10 turns to prepare.” for state30 Button3.

The native engine validates player and choice legality. Require integer S/H
within the current native player domain and the actual pending speaker/human;
state30 additionally requires T to match the offered target, a distinct valid
major player. Its target is not a new wire parameter. State13 data1 is exactly2
for the hostile button; state28 data1 is1/2 and data2=0. State41's refusal value
is a native signed evaluation of **cleared** scratch, not its earlier gift value.
Never supply a fabricated zero just because a retained example returned zero.

State4 starts with ACCEPT/REFUSE. At peace, if
`Players[S]:GetTotalValueToMeNormal(scratch) ~= 0`, original Lua reveals
WhatWillMakeThisWorkButton and changes ACCEPT to PROPOSE. At-war and concessions
branches have separate controls. After a human edit, DoUIDealChangedByHuman
sets the **Lua display state** to TRADE=3 and recomputes buttons; the host can
still have **pending state4**. Do not overwrite the native pending descriptor
with this local UI state. A legal choice2 does not prove Equalize was visible.

The value getter is a native normalization, not an exact-zero raw price test:
GetTotalValueToMeNormal maps invalid sentinels to -999999 and an acceptable
net price to zero. With one-GPT value G, the public predicate accepts
`2*abs(value)<G` or `2*value==G`; the positive half-G tie passes, the negative
tie does not. GetDealValue also updates duration/value metadata in the deal.
CL8 must qualify this apparent read instead of treating it as a pure shadow
lookup. This formula does not establish the actual T128 value. Evidence:
CORPUS-public VP.LuaPlayer:16877-16894, VP.DealAI:105-119,832-912;
C5-DIPLOANS-09.

| Original bounded scratch call | One player_v1 operation | Domain and retained behavior |
|---|---|---|
| AddGoldTrade / ChangeGoldTrade(giver,amount) | deal_gold, Y=amount, SYMBOL=giver | 1..2147483647; native IsPossibleToTradeItem on submit |
| AddGoldPerTurnTrade / ChangeGoldPerTurnTrade(giver,amount,duration) | deal_gpt, Y=amount, SYMBOL=giver | Same amount domain; duration must be current Game.GetDealDuration |
| AddAllowEmbassy(giver) | deal_embassy, Y=0, SYMBOL=giver | Native legality; existing same-type/giver item rejected |
| AddOpenBorders(giver,duration) | deal_open_borders, Y=0, SYMBOL=giver | Native legality and current deal duration |
| RemoveByType(type,giver) | deal_remove, Y=current unique item index, SYMBOL=- | Index is zero-based; exactly one matching type/giver; refresh after every edit |

Every row also uses `UNIT=-1, X=S`; giver is H or S, encoded as decimal SYMBOL.
Gold pocket starts at min(30,available); GPT pocket starts at min(2,effective
rate). Their amount-edit callbacks parse the text, clamp against native
availability and replace zero with1. Apply the original handler first as an
intent, then validate the resulting typed operation; negative/fractional,
unparseable or out-of-domain values gain no transport authority. The host's
gold/GPT op implements replacement internally. Do not send its internal remove
and add as two commands. Source: EUI.Trade:3082-3403; HOST.Trade:1-37.

## Other original controls: explicit mapping limits

State0 is not fully implemented by its Back mapping. Original visibility and
disabled predicates must be retained. These navigation calls have **no
qualified pending player_v1 mapping** at the launch HEAD:

| Root control | Original BNW call | Evidence |
|---|---|---|
| Discuss | E(FROM_UI_DIPLO_EVENT_HUMAN_WANTS_DISCUSSION,S,0,0), enum2 | EUI.Root:535-540 |
| Trade | Players[S]:DoTradeScreenOpened(), then UI.OnHumanOpenedTradeScreen(S); [producer and provider boundary now specified](c5e-human-trade.md), integration still open | EUI.Root:544-552 |
| Demand | UI.OnHumanDemand(S) | EUI.Root:556-562 |
| War, currently at war | E(FROM_UI_DIPLO_EVENT_HUMAN_NEGOTIATE_PEACE,S,0,0), enum1 | EUI.Root:566-582 |
| War, currently at peace | UI.AddPopup with BUTTONPOPUP_DECLAREWARMOVE, Data1=AI team, Option1=true | EUI.Root:575-576 |

The non-BNW Yes/No confirmation uses HUMAN_DECLARES_WAR enum0 or only hides
WarConfirm; it is not the selected owner branch. Do not map navigation to Back
or execute it as an unrestricted raw mutation while pending.

Trade pockets/choosers are source-driven. Besides the qualified operations
above, the following original handlers can be reached conditionally in trade
state4 or its local TRADE=3 continuation. The available ABI cannot represent
every one as a single qualified pending edit. Their exact original native
calls are cataloged to make the missing boundary explicit:

| Control/handler group | Original scratch/UI calls | Current mapping |
|---|---|---|
| Defensive pact, research agreement pockets | AddDefensivePact(H,d), AddDefensivePact(S,d); or AddResearchAgreement(H,d), AddResearchAgreement(S,d) | UNKNOWN one-op bilateral edit |
| Their table buttons | RemoveByType of that type for H, then S | UNKNOWN one-op bilateral removal; do not split a click into two submits |
| Resource pockets/amount edit/table | AddResourceTrade(giver,resource,amount,d); ChangeResourceTrade(giver,resource,amount,d); RemoveResourceTrade(resource) | UNKNOWN resource-specific op; generic type/giver removal is not equivalent |
| City chooser/table | AddCityTrade(player,city); RemoveCityTrade(player,city) | UNKNOWN city-specific op |
| Tech pockets/table | AddTechTrade(giver,tech); RemoveTechTrade(tech) | UNKNOWN tech-specific op |
| Map pocket/table | AddMapTrade(giver); RemoveByType(MAPS,giver) | Add UNKNOWN; unique table removal can use existing deal_remove |
| Vassalage/revocation pockets | AddVassalageTrade or AddRevokeVassalageTrade(giver), then remove corresponding type for other giver | UNKNOWN compound op |
| Vassalage/revocation table | RemoveByType(corresponding type,giver) | Existing unique deal_remove domain |
| Third-party war/peace chooser/table | AddThirdPartyWar(giver,targetTeam); AddThirdPartyPeace(giver,targetTeam,peaceDuration); RemoveThirdPartyWar/Peace(giver,targetTeam) | UNKNOWN team-specific ops; source protects some allied-minor peace terms |
| Vote chooser/table | AddVoteCommitment / RemoveVoteCommitment(giver,resolution,choice,count,repeal) | UNKNOWN vote-specific op |
| WhatDoYouWant / WhatWillYouGiveMe | UI.DoWhatDoesAIWant() / UI.DoWhatWillAIGive() | UNKNOWN; not interchangeable with Equalize |
| WhatWillEndThisWar / WhatConcessions | UI.DoEqualizeDealWithHuman() | Same call, but at-war/concessions availability beyond the retained T128 facts |
| Substack, city/leader close/chooser controls | Toggle/hide/rebuild original controls and enumerate native choices | No gameplay command until a choice mutates scratch |

Evidence: CORPUS EUI.Trade:1023-1107,1203-1222,3411-3475,3480-3778,
3867-3974,4031-4077,4316-4401; EUI.DiploTrade:15-19. PVP/review controls
(Modify, denounce, declaration-of-friendship, finalize/withdraw) are separate
source branches, outside this AI/SP contract. The contract does not claim those
buttons were visible at T128. State41's covered tables disable these edits.
Q-C5E-ANSWER-SURFACE lists the required extension/qualification proposal.

## Exit, queued requests and safe resume

RequestLeaveLeader with RootUp=true returns without completing anything.
With RootUp=false and a nonempty exe queue, it advances the oldest message
and posts AILeaderMessage without completing the DLL request. Only the empty
queue path clears the current speaker, schedules return to the SP game state,
clears native diplo-active and invokes the active player's
ActiveDiplomacyRequestComplete. There is no scene-ack wait in this method.
The exact later LeavingLeaderViewMode emission point is still UNKNOWN.
Evidence: BINARY UI-C5E-EXIT/RequestLeave, UI-C5E-DISPATCH/IngressQueue.

LeavingLeaderViewMode delivers no Lua arguments. Its source listeners clear
RootUp/dequeue Root, dequeue Discussion, and dequeue DiploTrade. They do not
choose an answer. ClearDiplomacyTradeTable is a distinct event clearing scratch
and table display. DoDemandState(false) also dequeues trade during propose or
gift refusal, so a hidden trade panel does not imply a complete request.
Evidence: BINARY UI-C5E-EXIT/LeavingPayload; CORPUS EUI.Root:367-378,
VP.Discussion:1674-1678, EUI.DiploTrade:22-28, EUI.Trade:984-1018.

| Focused source handler | Escape | Return |
|---|---|---|
| Root, BNW | OnClose; consumed | OnClose; consumed |
| Discussion, Back permitted | Close nested confirmation/leader panel first; otherwise Back; consumed | Same |
| Discussion, Back forbidden (13/28/30) | Close nested UI if present; otherwise no answer; consumed | Same |
| Trade, state4 | OnBack/refuse; consumed | Handler returns false; no answer in this handler |
| Trade, state41 | No answer; consumed | Handler returns false; no answer in this handler |

Evidence: CORPUS EUI.Root:516-529, VP.Discussion:868-890,
EUI.Trade:736-753. A consumed key must never fall through to root/end-turn.
Unconsumed trade Return routing across modal parents needs measurement; it is
not permission to make root Back answer a mandatory gift.

The DLL sets its active-request fields **after** the outbound leader callback
returns. Do not answer reentrantly during that callback. Its completion method
only clears active/from fields; it does not run Update. Once CL5 has returned
`pending_decision`, answer on the same opening OS thread. After a completed
answer, call end_turn_interactive with its original timeout to resume the
existing continuation; another pending decision can follow. An edit/incomplete
answer stays pending. Waiting for a human is excluded from the interactive
engine deadline. The older synchronous callback mode has a different deadline
contract. This supersedes the broad human-wait wording in C7-DIPLO-06 and the
older C5b handoff for the **CL5 interactive** path only. Evidence: CORPUS-public
VP.Requests:424-429,659-663; DATA CL5.README:524-555.

CL6's same-Update introduction cohort is separately qualified. It is not proof
that the full native exe queue, or both sequential T128 decisions, have that
same lifecycle. Keep event ingestion, selected dialog, wire request sequence,
DLL active request and suspended continuation distinct.

There are two concrete compatibility gaps for CL8. First,
Game.DoFromUIDiploEvent invokes the enabled UiDiploEvent hook before engine sendFromUIDiploEvent,
whereas the host currently calls ResponseDiplomacyFromUI directly. Second,
the host collects acknowledgement text and completes several answers (28,30,
13 hostile, accepted trade), while original Lua can display another leader
message. A raw original call followed by player_v1 would duplicate mutation;
an extra completion or acknowledgement Back submit can target the next dialog.
Qualify a single intercepted operation, original hook semantics and subsequent
presentation before claiming full parity. Evidence: CORPUS-public
VP.Game:5640-5661; DATA/CORPUS HOST.Session:121-162, HOST.Coop:17-45,
HOST.Trade:44-97. These are Q-C5E-RESUME and MEASURE-C5E-HOOKS.

## Text and the two T128 vectors

The first callback speech retained by CL5 is exactly:

> Your friendship with TXT_KEY_CIV_NETHERLANDS_SHORT_DESC is an example to us all, and I want to be a part of it. I hope that others will see the benefit of such cooperation.

The metadata identifies TXT_KEY_HUMAN_DOF_SO_AI_DOF_4, resolved=true, with a
string argument whose base text is the embedded civilization key and whose
lookup_input is null. Preserve that sentence. The executable callback takes
formatted text, not a key+args package; Lua does not separately localize the
inserted fragment. VP.Discussion assigns it to LeaderSpeech. Response Back
comes from the XML key TXT_KEY_BACK_BUTTON, retained en_US value “Back”.
Evidence: DATA CL5 canonical decision0; CORPUS-public VP.DiploAI:41942-41950;
CORPUS VP.Discussion:265 and VP.DiscussionXML:8-12.

The second callback speech is exactly:

> Come, let us open our borders as a sign of goodwill and faith.

It uses TXT_KEY_GENERIC_OPEN_BORDERS_EXCHANGE_4 in the retained provenance.
Use `descriptor.native_message`; `legal.diplomacy.message` additionally contains
a host “Offered items” explanation, which is not native speech. Its scratch is:

| Index | Item | Giver | Amount | Duration | Final turn |
|---|---|---|---|---|---|
| 0 | OPEN_BORDERS, type5 | 16 | — | 70 | -1 |
| 1 | OPEN_BORDERS, type5 | 0 | — | 70 | -1 |
| 2 | GOLD_PER_TURN, type1 | 16 | 1 | 70 | -1 |

The recorded REFUSE empties it and returns `native_result.status=declined`.
The original ProposeButton alternative calls UI.DoProposeDeal and maps to
`1 3 128 diplomacy 0 -1 diplomacy_choice 16 1 -`; source-visible Equalize maps
to `1 3 128 diplomacy 0 -1 diplomacy_choice 16 2 -`. Those alternatives require
separate copies/replays and are not claimed measured for this T128 receipt.
Table removals map to current indexes0/1/2, subject to a fresh legal snapshot.

Public producer branches predict first animation30/POSITIVE and second
animation9/REQUEST, both data=-1. The retained descriptors omit those fields;
the manifest labels these predictions CORPUS-public, not DATA observations.
Evidence: VP.DiploAI:34875-34885,34418-34424; VP.Requests:579-581.

## Implementer boundary and acceptance

CL8 owns whether the actual attached source's Game/Players/Teams/Deal/GameInfo,
localization and synchronous hook calls are safe at the pending boundary.
Particular required reads include title/mood/civilization methods, discussion
enumeration of major players, scratch ResetIterator/GetNextItem/GetNumItems,
GetDealDuration, native trade legality/value/availability and corresponding
tooltip methods. A synthetic copy of three deal items is not that read closure.
Original harmless display setters must not bypass the command guard for
ClearItems, endpoint changes, deal edits or DoFromUIDiploEvent.

C4m/C5b own the selected original 2D contexts, control framework, event delivery,
focus, atomic command adapter and human input. Do not change client/src or engine
code from this analyst handoff. The separate scene owner supplies animated
leaders. All parties consume this specification, not private static artifacts.

Run the additive `c5e` suite and its self-test through contract_vectors.py.
It checks schema, rule references, provenance, per-group coverage and inherited
inventory preservation; it is not a Lua/native behavioral oracle. Subsequent
acceptance must load the selected sources, reach both pending decisions, display
their original controls, send each recorded answer once, resume the same turn,
and compare native outcomes and UI traces. Include rejected/stale/duplicate
input, gift refusal→state13, four coop-war choices, same-speaker replies,
queued speakers and Escape. The exact original reference remains NOT RUN while
elevated Steam blocks Astra. See [c5e-unresolved.md](c5e-unresolved.md) for bounded
measurement proposals and [c5e-provenance.md](c5e-provenance.md) for limits.
