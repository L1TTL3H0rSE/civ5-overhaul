# C7-TIMER — gameplay timer transport and screen countdown

ANALYST C7a under 14a; computational family. C7b consumes this specification only.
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
| C7-TIMER-01 | BINARY | UI-C7-TIMER/Semaphore; VP.Interfaces:990-991; VP.Game:11769-11789 | inc/decTurnTimerSemaphore return no Lua values and invoke the corresponding native game semaphore method; increment also increments the UI-local count, decrement floors its UI-local count at zero. The native game decrement starts its turn-timer tick when the game semaphore reaches zero or below. Preserve separate native and UI-local counts. |
| C7-TIMER-02 | BINARY | UI-C7-TIMER/Interrupt | interruptTurnTimer returns no Lua values and invokes native EndTurnTimerSemaphoreIncrement without incrementing the examined UI-local count. It is not a command to end the turn or a generic dec/cancel operation. Qualification must connect actual timer enablement and lifetime before exposing a functional interrupt button. |
| C7-TIMER-03 | BINARY | UI-C7-TIMER/EndTurnTimerUpdate | EndTurnTimerUpdate transport converts its first numeric value to float32 then delivers one Lua number promoted from that float. Transport does not clamp to zero/one; downstream meter rendering and countdown math are separate contracts. |
| C7-TIMER-04 | CORPUS | CP.TimerPanel:271-310 | Countdown timeLeft=max(0,ceil(length-length*fraction)). Format integer-truncated days with remaining hours, else hours with remaining minutes, else minutes with seconds, else seconds. SetPercents receives the original fraction. At turnEnded=true show the ended meter/waiting tooltip and hide my-turn animation; otherwise the active equivalents. |
| C7-TIMER-05 | CORPUS | CP.TimerPanel:242-244,361-386; CL3.README:118,145-169 | MPTurnPanel timer visibility follows GAMEOPTION_END_TURN_TIMER_ENABLED, not an assumption based only on SP. Human start clears turnEnded. Gameplay countdown, popup semaphore and CL3 wall timeout are three distinct mechanisms; a disabled gameplay timer does not remove the core API deadline. |
| C7-TIMER-06 | UNKNOWN | Q-TIMER; Q-HUMAN-WAIT; Q-NATIVE-REF | Measure actual owner-game timer enablement/length, semaphores through nested contexts, native tick pause/resume and interrupt behavior. No enabled-timer scenario or human wait was executed. Add a shared audited native timer command if the provider requires gameplay mutation; never equate timeout with End Turn. |
