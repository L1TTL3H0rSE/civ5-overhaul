# C7-POPUP — information cards and source-specific popup lifecycles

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
| C7-POPUP-01 | CORPUS | CP.Wonder:21-39,86-110 | WonderPopup accepts only WONDER_COMPLETED_ACTIVE_PLAYER with a loaded building and currentTurn strictly greater than startTurn; other messages and opening-turn history do not queue it. |
| C7-POPUP-02 | CORPUS | CP.Wonder:88-110 | The screen-image update adds dt/5 to pct. While pct is at most 1, each original image dimension is multiplied by 1+0.5*(1-pct)^2. Only pct greater than 1 clears the update and restores original dimensions. This 2D art animation is not a world wonder movie. |
| C7-POPUP-03 | CORPUS | CP.Wonder:115-149; CP.Era:34-69 | For these two contexts only: ignore initialization show/hide, increment semaphore and emit Shown on actual show; decrement and Processed(type,0) on hide. Close dequeues and source cleanup unloads screen texture. Do not infer this lifecycle for every popup family. |
| C7-POPUP-04 | CORPUS | CP.Era:11-24; VP.Natural:13-42; Base.GPReward:12-45 | Preserve each informational payload domain: NEW_ERA Data1 is era; NATURAL_WONDER_REWARD Data1/2 are plot coordinates and Data3 finder gold; GREAT_PERSON_REWARD Data1 unit type and Data2 city ID. These are not interchangeable data slots or commands. Natural-wonder lookups must obey the qualified discovery producer. |
| C7-POPUP-05 | UNKNOWN | Q-POPUP; Q-NATIVE-REF | Native popup priority, acknowledgement queue, initialization ordering and double-delivery protection across ten turns/reload remain unmeasured. Capture callbacks with original context identity; do not turn an acknowledgement into a gameplay command or replay historical splash cards on reload. |
