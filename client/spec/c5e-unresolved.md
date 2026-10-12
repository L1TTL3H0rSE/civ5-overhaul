# C5e — Remaining diplomacy questions and measurement proposals

**PARTIAL; ANALYST under 14a. Implementers receive client/spec only.**
The [contract](c5e-contract.md) and [manifest](c5e-diplo.json) settle both
recorded answer mappings, not original UI execution. One of five requested
areas is settled within its stated domain (text for the retained decisions).
The six questions below are represented by five UNKNOWN family rules;
UNKNOWN has no passing behavior vector.

These are proposals for a separately authorized measurement after the relevant
CL8 providers exist. C5e did not run the game, an engine or attached Lua. The
brief reports Astra blocked while Steam runs elevated; this task neither
attempted that run nor changed elevation, processes or installation. Static
posting order is not a measured listener/frame order.

## Q-C5E-DISPATCH — Delivery, application state and input ownership

**Known:** UI-C5E-DISPATCH establishes the five argument payload, ingress gates,
first-speaker application-state posting, same-speaker delivery and different-
speaker FIFO. Selected Lua establishes Root/Discussion/Trade priorities,
show/hide handlers, NotificationPanel parenting and SimpleDiploTrade overlap.
UI-C5E-ROOT establishes the stored RootUp flag and waiting predicates.

**Unknown:** the total order across application-state entry/exit, AILeaderMessage
listeners, popup promotion, show/hide, focus, interface mode, root flag reset,
LeavingLeaderViewMode and rendered frames. Startup context initialization does
not prove leader-state Begin behavior. The examined event registration helpers
do not prove event emission order. No protected-code investigation was used.

**MEASURE-C5E-ORDER:** retain one monotonic UI trace for first entry, same-speaker
reply, two queued speakers, Back and overlapping SimpleDiploTrade. Record event
name/arguments, context queue/visibility, RootUp, current speaker, focus, interface
mode, popup count, end-turn predicates and frame ID. Include NotificationPanel
parent/offset and scratch before/after each open-trade listener. Compare source
handler order separately from delivered cross-context order. The 3D scene has
its own lifecycle trace; it must not become an answer-completion gate by inference.

## Q-C5E-ANSWER-SURFACE — Full original callbacks during pending

**Known:** seven observed pending states have exact bounded terminal response
calls, enum/argument domains and existing player_v1 mappings. The contract also
catalogs original root navigation, trade commodities and compound edits for
which no existing one-op pending mapping is established. Source-local state3
after a trade edit does not change the host's pending state4 authority.

**Unknown:** pending-safe read closure of every original title, mood, tooltip,
player/team, deal and localization call; root Discuss/Trade/Demand/War/Peace
navigation; nonqualified trade commodities/compound edits; post-edit WhatWant/
WhatGive; complete synchronous GameEvents and acknowledgement behavior.

**MEASURE-C5E-BUTTONS:** load the C4j-selected Lua/XML through the original
contexts at each actually encountered pending state. Retain provider-call
inventory, control hidden/disabled/label state, source callback, scratch before/
after and exactly one semantic mutation journal entry per original answer/edit.
Qualify unsupported operations through an explicit native command/provider
contract before exposing them; do not split bilateral source actions into two
independently resumable commands or fall back to unguarded native mutation.
Use fresh decision identity/sequence checks for every click. CL8 owns provider
safety; the client owns original control dispatch and atomic interception.

## Q-C5E-VALUE — Second T128 offer's actual optional controls

**Known:** the retained offer has reciprocal open borders and 1 GPT from speaker16,
duration70. At peace, source GetTotalValueToMeNormal zero keeps ACCEPT without
Equalize; nonzero changes that label to PROPOSE and exposes Equalize. Public DLL
source specifies sentinel/range normalization, including the asymmetric half-G
tie. GetDealValue also writes duration/value metadata.

**Unknown:** that native value and all visibility/legality predicates at the
second retained T128 UI entry. The legal wire choice2 is not evidence that its
original button was shown. Inferring value from only the three serialized items
would omit native player/deal state.

**MEASURE-C5E-BUTTONS, T128 slice:** on a separately authorized replay, read the
original valuation on the pending-safe native scratch, retain before/after
metadata and all branch predicates, and capture the original labels and control
visibility. Qualify the apparent read's effects in CL8. Preserve the recorded
Refuse path; evaluate Accept/Equalize only on separate authorized copies.

## Q-C5E-RESUME — Hooks, acknowledgement screens and final completion

**Known:** native RequestLeave returns on RootUp, advances a queued speaker
without DLL completion, or completes after the queue empties. DLL active fields
are set after the outbound callback returns. CL5 interactive answers resume
the existing continuation on its opening thread and exclude human wait from
the engine deadline. No second end_turn command is a pending answer.

**Unknown:** exact LeavingLeaderViewMode emission timing; cross-modal routing
of an unconsumed Return from Trade; equivalence of host direct response and the
original enabled UiDiploEvent hook; acknowledgement display after host completion.
The latter matters for states13/28/30 and accepted trade: acknowledgement Back
must not accidentally answer the next native pending request.

**MEASURE-C5E-HOOKS:** compare enabled hook arguments/returns/counts, original
native response, outgoing leader messages, DLL active/from state, scratch,
pending identity, continuation transitions and final journal for each qualified
answer. Include gift refusal to mandatory state13, all four coop-war answers,
same-speaker acknowledgements, queued speakers, stale/duplicate/rejected inputs,
Escape and Return with nested controls. Assert a single mutation and correct
final completion, without invoking both raw provider and player_v1 paths.
Do not promote CL6's introduction-only cohort to general queue coverage.

## Q-C5E-TEXT — Text outside the retained bounded domain

**Known:** native speech is formatted UTF-8; Lua assigns it directly. Original
response labels use XML keys or Locale.ConvertTextKey. Retained en_US label
values and both exact T128 speeches are sealed in the manifest. The embedded
TXT_KEY_CIV_NETHERLANDS_SHORT_DESC in the first retained speech is preserved.

**Unknown:** overlong/malformed speech termination and rendering, other installed
locale behavior, and pixel/layout equality. Static fixed-size copying is not
enough to specify all boundary behavior; no truncation rule is invented.

**MEASURE-C5E-TEXT:** use separately authorized non-save-mutating UI fixtures for
empty, multibyte and boundary-length messages, preserving raw byte length and
displayed text. Compare original label resolution under the actual locale and
font/viewport. Do not replace the retained embedded key with a guessed name.
These cases lie outside the area4 bounded settlement.

## Q-C5E-T128-VISUAL — Original presentation and end-to-end acceptance

**Known:** both recorded terminal answers map: speaker9/state12 Discussion Back
to `1 2 128 diplomacy 0 -1 diplomacy_choice 9 0 -`; speaker16/state4 Trade Refuse
to `1 3 128 diplomacy 0 -1 diplomacy_choice 16 0 -`. The retained CL5 receipt
reports unchanged friendship for the first and declined for the second.
Animation/data predictions come from public producer branches, not the retained
five-argument callback (those descriptor fields are absent).

**MEASURE-C5E-T128:** after CL8 qualification, reach first pending from Post T128
through original UI, retain the full five arguments, source/context identities,
text and button frames, click original Back once, resume the same continuation,
retain the second decision and click original Refuse once. Compare native
journals/outcomes, then continue the separately authorized C5b scenario. Record
original-client reference, replacement execution, repeatability, native parity
and conditional coverage separately. An engine replay and this document suite
cannot increase C5b's historical 0/5 human UI actions or establish pixel PASS.
