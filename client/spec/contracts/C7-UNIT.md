# C7-UNIT — cycling, automation and persistent orders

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
| C7-UNIT-01 | CORPUS | EUI.Unit:1544-1553; Settings:AutoUnitCycle,QuickSelectionAdvance | CycleLeft requests Game.CycleUnits(true,true,false); CycleRight requests (true,false,false). These are native cycle operations, not sorted unit IDs. Owner AutoUnitCycle=0 and QuickSelectionAdvance=0 are data; preserve them and do not automatically advance selection just because M4-P1 uses sorted visits. |
| C7-UNIT-02 | CORPUS | VP.Unit:5788-5840 | Automation uses native CanAutomate(eAutomate,testVisibility), not a client approximation. BUILD requires worker or worker-sea AI; execution can be disabled even when visible. EXPLORE excludes zero-base-combat, AIR and IMMOBILE and at execution requires available exploration plots plus native option guards. Keep visibility and executability separate. |
| C7-UNIT-03 | CORPUS | EUI.Unit:463-474,709-720,973-1003 | Automation/action icons and state come from current native unit and loaded action metadata. The automate action subtype uses GameInfo.Automates; click routes Game.HandleAction(actionID), which must be translated through the audited boundary. Showing an action or drawing an automated badge never itself mutates the unit. |
| C7-UNIT-04 | CORPUS | R12.README:unit command additions; R12.Commands:181-195; CL3.Save:selection history and native state | Provisional R12 fortify/sleep/alert/wake/heal/upgrade/pillage are distinct offered actions, not aliases for skip. Re-query needs_order and activity; do not resend persistent orders at every turn. Native v2 serialization preserves its supported unit/mission state; persistence through ten UI turns and both reload forms still needs readback/equality qualification. |
| C7-UNIT-05 | UNKNOWN | Q-UNIT; Q-OBSERVE; Q-SOURCE | R12 snapshot has no qualified build/explore automation command or general cycle/group command. Qualify exact action translation, native cycle ordering, stop-automation, queued mission/activity readback and persistent behavior at turn/reload boundaries. Map preview and automation world outcomes remain C6/core, not client-authored effects. |
