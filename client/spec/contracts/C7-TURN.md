# C7-TURN — ten-turn counting, deterministic decisions and progress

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
| C7-TURN-01 | DATA | Plan:8n,8an,decisions72/74; m4-ten-turns-contract.md:Start and count (project policy) | Count exactly ten successful UI end-turn requests after accepted M3 H130, each followed by the next human-active checkpoint. Load/resume, M3 and preliminary selection/blocker clicks do not count. H140 is round10; T139 input is an independent scenario. |
| C7-TURN-02 | DATA | m4-ten-turns-contract.md:Deterministic human test policy M4-P1 (project policy) | For a required empty production queue M4-P1 ranks executable building, unit, project, process, then ordinal UTF-8 Type and numeric IDs. Other mandatory domains sort their offered executable choices by Type/ID. Preserve existing research/queues and re-query legal state after each command. An unsupported exact tuple stops, never substitutes. |
| C7-TURN-03 | DATA | m4-ten-turns-contract.md:M4-P1 unit policy (project policy) | Visit only owned needs_order units in ascending ID. Prefer exact offered saved MOVE_TO continuation with can_continue_mission, then fortify, sleep, skip. Preserve automatic/persistent units that need no order. No offered safe action or an identical stalled blocker stops; the client product does not autoanswer for its owner. |
| C7-TURN-04 | CORPUS | Base.Progress:25-102 | SP AI progress uses native active-player/met state: unmet major gets the generic unmet title with playerID+1 and generic icon; met major gets civilization description. Minors share a grouped title; a repeated minor while that group is displayed returns without replacing it. NO_BARBARIANS suppresses the barbarian update. Do not expose hidden civilization names from full-world diagnostics. |
| C7-TURN-05 | CORPUS | Base.Progress:98-129 | Showing the processing animation resets its branch only when it was hidden. Human/remote turn start reverses and plays it if the context is visible; hide the animation and context only when the callback observes stopped AND alpha exactly zero. Human return alone is not immediate hiding. |
| C7-TURN-06 | CORPUS | CL3.README:109-189,349-396 | Use opening-thread calls, copy borrowed JSON before the next JSON call, and drain ordered queues until empty. A progress notification is not final turn success. CL3 raw events and CL4 UI callbacks have independent sequences; never deduplicate solely by equal sequence number across streams. UI scheduling/visibility is still the client obligation. |
| C7-TURN-07 | UNKNOWN | Q-HUMAN-WAIT; Q-NATIVE-REF; Q-OBSERVE | Native player-phase to Lua lifecycle mapping, full responsiveness while AI runs, all nine parity projections plus missing state getters, and H130→H140 execution require separate engine/client/reference qualification. R12 repeated failed turns do not close these questions. |
