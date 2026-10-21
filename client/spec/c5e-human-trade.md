# C5x Q2 — human opening of AI Trade

Analyst source answer for C5z, 21 October 2026. **Integration and visual acceptance
NOT RUN.** This answers which existing message opens DiploTrade and identifies
the provider change needed to use it. Implementers receive this specification
and its acceptance cases, not private disassembly or analysis programs.

## Original call and message

The selected `EUI.Root:544–552` executes, in order:
`Players[AI]:DoTradeScreenOpened()`, the Root speech placeholder, then
`UI.OnHumanOpenedTradeScreen(AI)`. The first return is ignored.

The EXE UI wrapper reads argument 1 through `lua_tointeger` and returns **zero
Lua values**. For a valid player interface, a human target returns without
requesting speech or a leader message. For a nonhuman target, it obtains the
native diplomacy AI's `GetDiploStringForMessage(DIPLO_MESSAGE_LETS_HEAR_IT=31,
NO_PLAYER=-1, "")`, then invokes the established callback:

`GameplayDiplomacyAILeaderMessage(AI.GetID(), TRADE=3, speech, LETS_HEAR_IT=15, -1)`.

Here `3` is `DIPLO_UI_STATE_TRADE`; `15` is `LEADERHEAD_ANIM_LETS_HEAR_IT`.
The returned speech is already formatted text, borrowed until copied by the
existing delivery path; do not retain it across unqualified later core calls.
The temporary diplomacy/player interfaces are released after the AI callback.
The Lua consumer is the existing
five-argument **Events.AILeaderMessage**, in that order. There is no new opening
event, direct popup-only replacement, or fabricated terminal diplomacy answer.

This handler does not directly clear scratch, toggle RootUp or complete a
diplomatic request. Its callback enters the already accepted C5e ingress:
not-finally-initialized and victory-plus-GAMESTATE_OVER guards; first speaker,
same speaker and queued-other-speaker behavior remain as specified in
[C5e](c5e-contract.md). Those ingress guards run **after** the speech call.
No total Lua/listener/show/frame order is newly established.

The native wrapper's conversion is not safe admission for arbitrary IDs. A valid
player interface is necessary but not sufficient: the context/game must be live,
and the AI branch also requires a nonnull diplomacy interface and engine callback.
The inspected handler has no null-player or null-diplomacy guard; the SDK can
return a null diplomacy interface. The complete Root click additionally requires
the existing native scratch lifecycle before its preparation prefix.
Do not execute unsafe native inputs as acceptance tests. Keep validated-ID
admission (QUIRKS Q-059) and the provider's separate speaker/generation lifetime
checks distinct from original guards. A human/no-message guard also does not undo the
earlier `Player.DoTradeScreenOpened` of a full Root click.

## Why core participation is required

The pinned SDK `CvDealAI::DoTradeScreenOpened` is not a UI-only no-op:

- At peace its guarded body is not entered.
- At war it resets the **Player** cached peace value, even if either treaty
  willingness threshold is below white peace and scratch rebuilding is skipped.
- When both thresholds permit peace, it clears the actual scratch and temporary
  deals, prepares/values temporary surrender terms where applicable, then builds
  scratch human→AI with bilateral peace and eligible allied city-state peace
  items. It finally sets scratch treaty type to white peace. Preserve the native
  preparation; an empty offer is not equivalent. It does not accept a peace deal.

The speech path resolves `RESPONSE_LETS_HEAR_IT` through actual gameplay and
localization data. The inspected SDK replaces its member speech string and uses
a cached database query. Selection derives from map seed, turn and candidate
count; this path does not advance a Soren/ASync RNG stream. Do not hardcode a
phrase, treat speech as an invariant constant, or count this as a read with no
side effects. These are source facts, not qualification of a particular running
DLL, world or translated response.

## Existing consumers and present implementation gap

The selected `EUI.DiploTrade:6,13` subscribes the winning TradeLogic handler.
`EUI.Trade:147–175,276–359` uses the event's speaker/state, queues hidden DiploTrade
at `LeaderTrade=65`, sets scratch parties and displays the existing deal/speech.
Its `DoClearTable` resets visual controls; it does **not** clear scratch items.
Do not lose prepared peace terms. State3 uses the ordinary PROPOSE/CANCEL branch,
subject to the source's remaining button conditions, not state4 ACCEPT/REFUSE.

On noninitial show, TradeLogic.OnShowHide runs before
`LuaEvents.OpenAILeaderDiploTrade` (`EUI.DiploTrade:34–38`). The latter closes a
visible SimpleDiploTrade through its original OnBack. Root and NotificationPanel
also consume the leader event. Preserve these existing consumers and C5e's
RootUp/queue rules; sending only QueuePopup misses them.

At main `126c1d8`, and in the inspected C5z client sources, the UI operation is
absent. More than that missing client function must be addressed:

1. `host/core/lua_bridge_pending.cpp` does not admit Player.DoTradeScreenOpened
   in the pending or CL22 reply window; the normal idle forwarding path does not
   qualify the full transition.
2. The current engine callback does not admit `TRADE=3` as a decision or reply.
   Existing state4/state41 trade answers are separately scoped.
3. The pending-response transaction, and the client's `m3PendingCallback`, require
   a real staged answer consuming one command sequence. Opening Trade must not
   fake that answer or release the underlying request/scratch. CL22's no-command
   Back applies only to its answered-but-suspended reply window, not automatically
   to navigation from an unanswered leader request.

The next owner integration therefore needs a bounded navigation operation with
the current speaker/request lifetime, native preparation and native speech,
followed by the existing event consumers. Reuse existing machinery where its
preconditions hold. Do not broadly relax pending guards or mark human-created
offer submission/equalization accepted by this opening result.

## Acceptance cases for the owner implementation

These are required experiments and expected source behavior, **not executed
runtime vectors or PASS claims**. Capture real provider calls, command sequence,
pending speaker/lifetime, scratch and emitted/delivered payloads.

| Case | Required observation |
|---|---|
| Original Root Trade, valid current AI at peace | Preparation precedes native speech and `(AI,3,speech,15,-1)`; original DiploTrade shows; no invented answer or terminal continuation. |
| War, both peace thresholds allowed | Core-prepared bilateral/allied peace items survive UI table reset/show; exercise white peace and each surrender direction. |
| War, one threshold below white peace | Player peace cache reset still occurs; no invented scratch reconstruction. |
| Valid human target, UI operation in isolation | No speech call or leader callback; zero Lua returns. Do not generalize this to the earlier preparation call. |
| Not-finally-initialized or victory+over ingress | No serial leader message; do not claim that the already executed prefix had no side effects. |
| Same versus different speaker | Reuse accepted C5e immediate-post versus presentation-queue behavior; do not invent a second pending answer. |
| Invalid/stale ID, speaker, generation or unavailable scratch | Provider rejects before unsafe dispatch/partial preparation according to its explicit admitted preconditions; no mutation of another request. |
| Trade Cancel, reopen and Root Back | Original OnBack/scratch/DoTradeScreenClosed/RootUp lifetime is preserved; Cancel is not forced into AI-offer refusal. Existing state4/41 regressions still pass. |

Separately capture the visible Trade screen with actual speech/deal and the
return to Root. Provider and consumer checks alone do not provide visual
acceptance. C5x Q1's demand/equalization remains outside this answer.

## Evidence and bounds

CORPUS: five installed C5e-selected sources rehashed unchanged: EUI.Root,
EUI.Trade, EUI.DiploTrade, EUI.SimpleTrade, EUI.Notification; identities and
line normalization remain in [c5e-diplo.json](c5e-diplo.json).
CORPUS-public: clean SDK `dcb33a654cd9e8efb038a0733b4025e19cbcd8ba`,
CvLuaPlayer:11382–11389, CvDealAI:6141–6245, CvDiplomacyAI:37156–37158/41942–41950,
CvGame:5954–6063/10126–10137/10165–10168 and the pinned public interface/enums.
BINARY: bounded registration→wrapper→complete handler→existing C5e ingress,
with public-interface slot and enum cross-checks. Original image SHA256
`5676bbd768f03f5a3b35bacbd9bddb1aa2e1610ed7bf47da14edc15d685c27bf`;
prepared research image `a4d263e29809c1ec3d59ab2dab842d6a011e63b3c6886f0d8aea5571899c44d3`.
Private raw evidence stays outside the implementation handoff. No game, core,
JVM or new fixture was run for this answer; no product implementation changed.
