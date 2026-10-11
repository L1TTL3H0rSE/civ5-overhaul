# C7-DIPLO — AI-turn diplomatic controls and leader separation

ANALYST C7a under 14a; provider family. C7b consumes this specification only.
Additive to C2/C4/C5 and C6; their contracts and vectors remain unchanged.
Source aliases and raw SHA-256 identities: `../c7a-source-identities.json`.
Line numbers use its normalized newline convention. CORPUS names a specific
installed candidate or open engine source; Q-SOURCE retains runtime precedence.
DATA / project requirement is normative client/test policy, not native evidence.
BINARY identifies a bounded static area, not observed execution or timing.
UNKNOWN rows have no passing vectors and refer to `../c7a-unresolved.md`.
Each resolved row is one rule group, with at least three distinct stimuli.
Vectors are synthetic expectations; validation is schema/reference coverage,
not Lua, UI, engine, gameplay or original-reference acceptance.

| Rule | Class | Evidence | Required observable behavior |
|---|---|---|---|
| C7-DIPLO-01 | BINARY | UI-C7-DIPLO/AILeaderMessage; EUI.Root:52-68 | AILeaderMessage delivers exactly five Lua arguments: integer speaker, integer diploUIState, string speech, integer animationAction, integer data1. Preserve signed sentinels, text and arity; the animation argument does not turn the speech or answer buttons into a 3D-only feature. |
| C7-DIPLO-02 | BINARY | UI-C7-DIPLO/RootLeave; EUI.Root:358-378 | SetLeaderHeadRootUp uses Lua truth conversion and returns no values; getter returns the flag. RequestLeaveLeader returns no values and advances/leaves the pending leader view only while RootUp is false. EUI Back dequeues, clears RootUp, then requests leave. Neither flag manipulation nor leave transport is a replacement for an audited diplomatic answer. |
| C7-DIPLO-03 | CORPUS | EUI.Root:121-156; EUI.DiploTrade:1-80; EUI.Trade:825-849 | Titles, speech, trade tables, buttons and the EUI backup leader texture are 2D. For the source backup branch player IDs greater than 21 use its still-image lookup. Trade AI offer/demand/request/generous states display Accept/Refuse; ordinary negotiation uses Propose/Cancel. Animated leader presentation remains the 3D line. |
| C7-DIPLO-04 | CORPUS | R12.README:136-176; R12.Contract:44-85; R12.Commands:89-125; EUI.Trade:517-608 | Provisional R12: state4 offers Refuse0/Accept1/Equalize2 plus bounded edits; state41 offers Refuse0/Accept1 with no edits. Generous refusal may lead to state13, whose Sorry1 and hostile2 are distinct; state13 has no generic Back. Re-query after each answer and preserve native_result: an accepted request with ai_refused is not an agreed deal. |
| C7-DIPLO-05 | CORPUS | R12.Commands:104-125; R12.Actions:deal command handlers | Provisional edits use pending speaker in X. deal_remove Y is current zero-based scratch index with unique type/giver; gold/GPT Y is positive amount and SYMBOL is giver player; embassy/open_borders use Y=0. Listed amounts1/2 are examples, with metadata allowing 1..2147483647 and native validation on submit. No arbitrary scratch mutator bypass; generous offers expose no editing. |
| C7-DIPLO-06 | CORPUS | CL3.README:158-176,297-301; R12.README:pending diplomacy | A pending turn callback permits only its documented observe/legal/drain and qualified offered answer/edit set. Ordinary gameplay/save/close/nested turn are unavailable; generally idle-only CL4 getters are not made reentrant by a cached Deal. The outer 1..90000ms deadline includes human response and is checked after callback return; final reply outranks a completed progress label. |
| C7-DIPLO-07 | UNKNOWN | Q-DIPLO; Q-HUMAN-WAIT; Q-SOURCE | Qualify a safe pending-dialog read bridge and unbounded human waiting or suspend/resume protocol on the opening thread. Complete each demand/warning/denouncement/cooperative-war state with exact button/target and reject unmapped tuples. Establish leader leave/queue acknowledgements without an animated scene and verify included TradeLogic source. |
