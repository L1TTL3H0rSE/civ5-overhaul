# C7-CHOICE — mandatory choices keep their native domain and tuple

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
| C7-CHOICE-01 | CORPUS | EUI.Tech:195-217,649-706 | Tech clicks use SendResearch(tech,freeCount,stealingPlayer,shift): ordinary/free take current GetNumFreeTechs and -1; stealing takes zero and its target. PopupShown precedes QueuePopup. Closing emits Processed(type,0) and releases the held semaphore; closing is not researching. Map only the exact supported tuple. |
| C7-CHOICE-02 | CORPUS | EUI.Policy:1078-1084,1146-1151,1182-1188 | Confirmed policy/branch calls SendUpdatePolicies(id,adoptingPolicy,true); tenet uses (id,true,true). Switching ideology calls SendChangeIdeology(), potentially opening a separate chooser. A shared native library does not authorize bypassing the audited command boundary. |
| C7-CHOICE-03 | CORPUS | CP.Pantheon:169-209; CP.Religion:406-437 | Founding and enhancement are separate messages. Founding preserves religion/name, four belief slots and popup city coordinates; enhancement preserves religion, nil name, two belief slots and city coordinates. No hides only confirmation. Pantheon/reformation use their own context and shared message as specified separately. |
| C7-CHOICE-04 | CORPUS | CP.Pantheon:30-37,80-99,169-177 | FOUND_PANTHEON uses Data2>0 for the pantheon list/title and Data2<=0 for the reformation list/title. Both Yes paths send SendFoundPantheon(activePlayer,belief). Preserve the native distinction through current state and permitted belief set; do not invent a SendReformation message. No only hides confirmation. |
| C7-CHOICE-05 | CORPUS | XP2.Ideology:47-54,253-272 | ChooseIdeologyPopup handles CHOOSE_IDEOLOGY; confirming sends SendIdeologyChoice(activePlayer,selectedBranch). Cancel hides its confirmation only. Keep this distinct from adopting a regular branch and from SendChangeIdeology in SocialPolicyPopup; all require current native legality and the exact audited tuple. |
| C7-CHOICE-06 | CORPUS | CP.PlayerEvent:19-160,170-228; CP.CityEvent:174-184,225-241 | Player MODDER_10 takes Data1 player and Data2 parent event; confirmation calls that Player.DoEventChoice(choice,parent). City MODDER_8 also takes Data3 city and calls City.DoCityEventChoice(choice). Both source selectors support exactly one choice and disable invalid candidates; neither may be replaced by the other command. |
| C7-CHOICE-07 | CORPUS | VP.League:1163-1171,1560-1564,1679-1681 | Congress enact/repeal proposals and enact/repeal/abstain votes are distinct messages. Preserve league, resolution type or proposal ID, player, choice and vote count as supplied by the source. Proposal support is not vote support; require native remaining-vote validation and original Reset/Commit/Confirm behavior. |
| C7-CHOICE-08 | CORPUS | XP2.FreeItem:79-100,122-145; XP2.FaithGP:106-128,148-165 | Free-person and faith-person selection retain their different counters/messages. Confirm is enabled only at the requested selection count; commit rechecks positive native reward count before sending each selected valid unit. The free-item context queues a popup; the faith context uses SetHide(false), so do not impose one universal queue lifecycle. |
| C7-CHOICE-09 | UNKNOWN | Q-CHOICE; Q-SOURCE; Q-POPUP | Qualify production queue/purchase flags and audited legality/mapping for ideology/reformation and every newly reached mandatory chooser. Source message shape does not establish a usable ABI. Preserve selected source, exact tuple, producer payload and shown/processed order; absence in ten turns is NOT ENCOUNTERED, not support. |
