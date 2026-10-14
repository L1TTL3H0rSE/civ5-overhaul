# C7b — implement M4 above C4f, C5b and C6f

C7a is the **ANALYST under 14a**. C7b receives `client/spec` only; private
analysis is neither an implementation dependency nor code to port. Implement
the owner's unchanged EUI/VP UI over the shared CL3/CL4 command boundary.
The first-pass contract is [m4-ten-turns-contract.md](m4-ten-turns-contract.md),
with the frozen M4-P1 policy and 49 interaction rows in
[m4-turn-events.json](m4-turn-events.json). This handoff does not declare M4
playable or authorize engine/game execution outside C7b's own brief.

The launch base was `3ec24bcc644c94d83df7c92092d07238511f47c4`.
R12 at `dc2bfbef9f0ec5eb53c65967e44f63c45f5bd9de` is provisional until
merged with CL4 and requalified. C4f was concurrent and is not audited here.
Preserve the current single core / single bundled `r1_lua.dll` arrangement.
Reuse the exact source-profile and viewport evidence instead of replacing
newly reached windows with lookalike custom forms.

## 1. Reconcile prerequisites before integrating new windows

Read the merged C4f result, `c5b-handoff.md`, `c6f-handoff.md`, and
`c7a-provenance.md`. Record actual revision/bundle/mod/source hashes and all
changed dependencies. Do not silently interpret an R12 command as available
on the older main ABI. Re-run only the affected qualified adapter checks in
the implementer's authorized environment; record retained failure evidence.

Accept M3's canonical L128→R129→H130 prefix with Library and three persistent
fortify choices first. CL3's historical Forge/move/skip script and T139 are
different scenarios. M3 not accepted means M4 start BLOCKED, not a reason to
count the load/resume as one of ten turns.

Carry C6f's omitted labels, route geometry, representative coverage, hidden
terrain history/native camera and A6 pixels as explicit open items. The
strategic map is already selected by decision62; do not reopen that choice.

## 2. Close the human-wait and command gaps that the UI will encounter

[m4-command-map.json](m4-command-map.json) has **51 bounded groups**:
20 mapped, 18 ABI gaps, 7 client providers, 4 world providers and 2 groups in
the separate 3D line. Mapped describes a semantic engine route, not a working
control or full native coverage. Eight mapped rows contain provisional R12
extensions; inspect the file's computed count if the map changes.

Prioritize Q-HUMAN-WAIT and Q-DIPLO with the engine owner. The current callback
requires an explicit answer before returning; the 90-second deadline includes
human response. Core calls stay on their opening OS thread. A worker thread,
recursive `Update`, blind deadline increase or automatically chosen response
is not a qualified solution. The 2D dialog also needs a coherent allowed read
surface while pending; idle-only CL4 getters cannot be called merely because
their Lua names exist.

Return precise gap requests for notification activation/dismissal, automation
and cycle/group input, any encountered nonfixed production flags, beliefs,
city events, ideology choice/change, free rewards, Congress votes, timer
mutation and missing state readback. An exact ordinary tenet
`SendUpdatePolicies(id,true,true)` may use an offered `policy` command; do not
misclassify it as `SendIdeologyChoice`. No direct Player/Unit/City/Game/Deal
mutation may bypass the common audit boundary.

Preserve `legal.next_sequence`, phase, active player, speaker/target and native
refusal semantics. Copy borrowed JSON/error strings at the prescribed boundary.
R12 gold/GPT examples1/2 do not forbid other amounts that its explicit native
amount-input contract permits. A reply `status:ok` with
`native_result.status:ai_refused` does not mean the deal was agreed.

## 3. Load original contexts and add their qualified providers

Use C7-CHOICE and C7-POPUP with C2/C4/C5's controls/input and lifecycle rules.
Seal source/include precedence for each new context (Q-SOURCE), including
the actual `TradeLogic` included by `DiploTrade`. Preserve producer-specific
payloads, legality/disabled state, selection counts, confirmation, focus,
popup priority, shown/processed emissions and modal semaphore balance.

Pantheon and reformation share ChoosePantheonPopup and SendFoundPantheon,
but Data2 selects different available belief lists. Player and city events
use different receivers and tuples. A splash card's Close is not a native
choice. An unhandled mandatory popup is a visible blocker with its exact
payload, never a generic success acknowledgment.

Expose all offered 2D diplomacy controls: root text, title/icon, trade items,
demands, warnings and denouncements where their exact state is qualified.
The still-image fallback is also 2D. Animated leader scenes belong to the 3D
line; keep required native leave/queue acknowledgements explicit so a missing
animation cannot hold the human decision hostage.

## 4. Maintain the complete turn-to-turn UI lifecycle

Use C7-TURN, C7-NOTIFY, C7-UNIT and C7-TIMER. Install consumers before draining
load/turn events, retain source ordering, map only qualified event signatures
and keep CL3 and CL4 sequence namespaces distinct. Native notification expiry
and waitExtraTurn decide lifetime; no blanket panel reset each human turn.
Reload and active-player reset are separate operations.

AI progress must preserve met/unmet privacy, grouped minors, barbarian option
and animation fade. Native full-world diagnostic events are not HUD knowledge.
Unit sleep/fortify/alert/automation survive according to current native state;
the owner has AutoUnitCycle=0. Do not reuse M4-P1's sorted testing order as the
implementation of native CycleUnits. Timer screen math, native game timer and
core wall deadline remain separate.

After each mutation, reacquire native objects and synchronize source dirty
consumers. Test the normal user window first and preserve usable scrolling,
confirmation buttons and modal Escape/Return behavior. A fixed P2 capture
does not establish fit in a smaller actual window.

## 5. Implement private saving before wiring success into the menus

Record an absolute private root, conventionally
`<C7b-private-run>/saves/{manual,quick,auto,imports}`. **No writes into the
owner's real Saves/ModdedSaves without the owner's word**, including overwrites,
delete, quicksave and autosave. Validate resolved containment, reparse escape,
device/stream names and lossless core path encoding after source name checks.

Use original GameMenu → SaveMenu and CL3 `civ5core_save` at a healthy idle
human checkpoint. Keep `.c5rt` metadata truthful: layout2, producing adapter,
bundle/database identities, actual turn and checkpoint hash. The existing
core refuses existing output; confirmed overwrite uses a new sibling and
verified publication preserving the old checkpoint on failure. Quicksave
uses the same private service and persisted latest entry.

Source `UI.SaveGame` returning no Lua values is not success. Qualify a visible
failure path and disable/refuse save while busy or pending. If metadata is
separate, never expose a new checkpoint with stale authoritative metadata.
Private listings and deletion must never enumerate/mutate the owner directory
as their implicit fallback.

TurnsBetweenAutosave=2 and NumAutosavesKept=20 are recorded owner data. CL4
already captures native `AutoSave(initial,postTurn)` requests; it does not
write files. M4-P1's separate private policy saves after completed rounds
2/4/6/8/10 at healthy human return and prunes only private autos after success.
Report original cadence as Q-AUTO until measured; do not claim this project
cadence is native conformance or change the owner's settings.

## 6. Make both reload paths create a fresh native generation

Use C7-RELOAD. Provide LoadMenu headers/list/time/mod metadata for private v2
without calling the original Civ5Save parser on a v2 file. Validate contents
and identities before destructive teardown where possible. Original imports
remain copies routed through CL2's loader; v2 follows runtime validation.
Never rewrite `host_sha256` to load a DLL checkpoint in the standalone EXE.

Same process closes old contexts/listeners/updates, then Lua, then core;
opens fresh DB copies/core/Lua with one bridge; loads once and rebuilds HUD/SV.
Fresh process starts from the persisted list and compatible bundle, with no
old variables. A post-teardown error returns a usable load-error/menu path,
not a dangling prior game. Preserve saved native unit selection and core
state; use hash-bound metadata for the declared strategic camera/zoom/layers.
Reset transient input, focus, tooltips, previews and menus. Reconstruct native
notifications/mandatory choices without historical popup replay.

## 7. Run contract checks before claiming runtime behavior

The additive validator suite is:

```text
python client/tools/contract_vectors.py --suite m4
python client/tools/contract_vectors.py --suite m4 --self-test
```

C7 has 9 families, 64 rules (55 resolved, 9 UNKNOWN) and 191 vectors;
`c7a-vector-coverage.json` identifies each group. Five computational families
each exceed10; every resolved group has at least3. Default/3d/sv remain
1332/303/1068. The validator checks structure, references, minimum coverage
and provenance class; it does not run expected behavior.

For implementation report each actual vector PASS/FAIL/NOT RUN with rule ID,
input, actual/expected output, profile and minimal reproduction. Do not turn
UNKNOWN or missing producers into guessed passing values. Include meaningful
failure cases: invalid/private-escape name, cancelled/failed overwrite,
incompatible/corrupt reload, repeated generation ID, timer boundaries and
the generous-offer refusal followed by state13.

## 8. Qualify ten UI turns and exact save/reload equality

Freeze M4-P1 inputs, symbol binding and policy hash. Use only original control
clicks/keys and legal audited requests. At H130, each action/refusal/pending
dialog, and H131…H140 retain observation, legal state, semantic action trace,
native journals and the nine shared parity paths. Missing additional state
exposure is an observability gap. Compare to standalone replay from separate
copies of the same inputs and identical decisions.

At H140 save v2 through the in-game UI. Compare unchanged H140 to same-process
and fresh-process reload, then run the labelled extra H140→H141 continuation
on both uninterrupted/reloaded branches. Standalone saves and reloads its
own producer-compatible file. Preserve exact RNG/queues/pending decisions
and all qualified native state; no new tolerance/exclusion to hide mismatch.

Run UI checks per round for HUD refresh, original popup controls, notification
IDs/bundles, selected units/persistent orders, AI progress, timer, responsive
input and current-team strategic rendering. Conditional classes not reached
remain NOT ENCOUNTERED; use separate authorized scenarios rather than changing
the owner input to force them. Failure stops the scenario with evidence.

## 9. Compare against Astra/A5/A6 and report the actual scope

Use `c7a-unresolved.md` measurement requests. The owner-away real-game session
is separately authorized, with Fable save backups/restoration and the game's
own autosaves inventoried. Original named-save/reload is a UI reference;
the real game cannot validate `.c5rt`. No analyst or implementer permission
to launch/instrument the game is implied by this handoff.

Report execution, repeatability, host/core parity, original conformance,
reload equality and conditional coverage separately. The pinned R12 evidence
is PARTIAL: repeated T178 timeouts, some checkpoint continuations to T189
marked NOT RUN for full qualification, and bounded intermediate reload
successes. It is not an M4 or complete-campaign PASS. Leave no monitor process
running and list exact commits, protected input hashes, gate waits and limits.


## C5c addendum — M4 popup, timer and persistence boundaries (12 October 2026)

**ANALYST 14a. C7b receives client/spec only.** The [contract](c5c-contract.md), [manifest](c5c-turnflow.json), seven c5c family/vector files and [UNKNOWN ledger](c5c-unresolved.md) are additive to C7a. Original runtime remains NOT RUN.

- **Q-POPUP:** CvPopupInfo Flags becomes Data4, not context priority; Data5 defaults to zero on that route. Native suppression/deferred requests, repeated-Type requests, open Types and UIManager context priority are distinct. Immediate Processed dispatch can synchronously release/replay bookkeeping, but the replacement request remains queued. Closing a mandatory view cannot satisfy the native choice.
- **Q-TIMER:** Retain C7-TIMER and apply C7-TURNCLOCK. The exe bridge keeps a UI popup count separately from the game semaphore; interrupt increments only the game semaphore. The countdown uses core clocks, positive loaded duration and strict expiry/move-slice boundaries. Do not equate a popup with a frozen visible countdown, or the processing deadline with a gameplay clock. The owner timer-disabled report is historical engine evidence; enabled original presentation still needs a reference.
- **Q-AUTO:** Native SP normal cadence is absolute turn modulo; retention deletes the same-phase filename at turn−interval×kept only when positive. Initial rotation uses 0ld (digit zero) and has no established atomic IO guarantee. The SP Post request occurs at first-alive-player deactivation, not healthy human return. **Keep approved M4-P1** private autos at completed rounds 2/4/6/8/10 from H130, retaining at most 20 only after success. Log native requested phase separately from private publication.
- **Q-SAVE-UI:** Native SaveGame/QuickSave expose zero Lua results. SaveGame appends .Civ5Save even when already present; QuickSave reads QUICKSAVE define in its quick class. Source menu closure/Quick Saving message is not proof of persistence. Keep private path validation, healthy-checkpoint guards, safe overwrite publication and visible failure preserving the prior checkpoint.
- **Q-LOAD:** PlayerChoseToLoadGame is an intent route, distinct from direct LoadSaveFile. Existing-game stop clears the UIManager context queue without promoting another head before game-view cleanup. Loader entry resets players then slots. Source LoadScreen completion/Continue has a known local order; full native context creation/event delivery/rollback remains UNKNOWN.

CL5 has already supplied the owner-thread pending-decision continuation and expanded research/production/religion/event/notification commands, ui_state and turn_timer. CL6 supplies city-screen transitions and separate popup count. The old missing-core-provider premise in Q-ABI/Q-HUMAN-WAIT must not be treated as an instruction to rebuild these. Keep unknown/simultaneous diplomacy limits and use fresh legal readback. A healthy human mandatory-choice checkpoint can be saved; pending diplomacy/executing AI cannot. v2 reload has fresh sequences and native mandatory state, not the old popup stack, selection, camera, focus or modifier state. Rebroadcast delivery flags intentionally reset and are not save-equality fields.

The new suite is python client/tools/contract_vectors.py --suite c5c (and --self-test): seven families, 200 vectors, 56 resolved groups plus seven UNKNOWN rows. All original m4 191 vectors remain intact; default/3d/sv remain 1765/303/1068. Record execution, repeatability, bounded conformance and coverage separately. No engine/game run, original-save write, fixture/pin change or altered M4 policy is authorized by C5c.

## C5e addendum — Q-DIPLO and Q-HUMAN-WAIT (12 October 2026)

**PARTIAL; ANALYST under 14a. C7b receives client/spec only.** The
[contract](c5e-contract.md), [hashed manifest and mappings](c5e-diplo.json),
[five families](contracts/c5e-diploui.md), [validation](c5e-validation.json) and
[UNKNOWN ledger](c5e-unresolved.md) narrow Q-DIPLO without claiming original UI
execution. The manifest links all five family files and their vectors.

The retained CL5/R12 union reaches states0,4,12,13,28,30,41. State12 uses only
Back; state13 Sorry/Get over it; state28 two friendship answers; state30 four
coop-war answers carrying the fifth inbound target. Trade state4 uses Refuse,
Accept/Propose and conditional Equalize; state41 uses Accept/Refuse with covered
tables. Mandatory discussion Back is hidden. Exact calls, numeric event enums,
source labels, legal domains and one-operation mappings are in C5-DIPLOANS.
Other root navigation/commodities retain explicit gaps; this state union is not
proof of campaign-wide reachability coverage.

T128's speaker9 state12 is an informational friendship sentence, answered by
`1 2 128 diplomacy 0 -1 diplomacy_choice 9 0 -` through original Discussion Back.
The next speaker16 state4 is an open-borders offer, answered by
`1 3 128 diplomacy 0 -1 diplomacy_choice 16 0 -` through original Trade Refuse.
Both mappings are established; second-screen optional controls remain conditional
on native valuation. Keep native speech separate from the host's offer summary.

Q-HUMAN-WAIT / C7-DIPLO-06 correction is limited to the CL5 interactive API:
the engine deadline excludes returned pending human wait. Submit on the same
opening thread, then resume the suspended continuation with its original timeout
after completion. An edit remains pending; a subsequent dialog is not another
end_turn gameplay command. The older synchronous callback deadline is distinct.
CL6's introduction cohort is not the full exe queue contract.

Native RequestLeave with RootUp=true does nothing; with queued messages it
advances presentation without DLL completion; the final empty-queue path calls
ActiveDiplomacyRequestComplete. LeavingLeaderViewMode has zero arguments, but
its exact emission timing is unmeasured. Preserve focused Escape consumption
and distinguish acknowledgement Back from answering the next request.

CL8 owns pending-safe source reads and synchronous hook behavior. Current host
direct responses differ from Game.DoFromUIDiploEvent's enabled UiDiploEvent hook,
and host completion may precede presentation of original acknowledgement text.
Require one intercepted operation, one native mutation and the correct request
identity across these transitions; never execute both raw and wire mutation.
Q-C5E-RESUME supplies the hook/acknowledgement measurement proposal.

All eight suite/self-tests pass: inherited1840/303/1068/191/200/222/141, new112;
all120 inherited vector files are byte-identical. This is schema/reference
validation only. M4 execution, repeatability, original UI/scene/pixel conformance
and additional-state coverage stay separately reported and NOT RUN by C5e.

## C7c addendum — M4 window contracts and M2 tail (15 October 2026)

**PARTIAL; ANALYST14a. C7b receives client/spec only.** Read the
[contract](c7c-contract.md), [per-window handoff](c7c-handoff.md),
[window/source matrix](c7c-windows.json), [56 save providers](c7c-save-providers.json),
[87 rule groups](c7c-families.json), [UNKNOWN proposals](c7c-unresolved.md) and
[provenance](c7c-provenance.md). Coverage is4/4 save/load,12/12 choice,10/10
splash/turn contexts and4/4 requested M2 rows, plus five supporting sources;
these are conditional contracts, not observed ten-turn encounters or UI PASS.

Save/list/header/time/requirements/cloud/session returns and failures are
specified. Native file-list keys0…N−1 versus source ipairs remain an explicit
reference discrepancy; do not silently normalize it. SaveMenu Enter belongs
to the edit callback; LoadMenu Return does not load. SP load uses
PlayerChoseToLoadGame. Keep private v2 persistence, safe overwrite failure,
healthy checkpoint guards and the existing M4-P1 autosave/reload policy.
No owner save or Steam write is authorized by this addendum.

Original per-context payloads, answers, player_v1 mappings, Close/Escape,
priority and acknowledgement order are sealed. Existing CL5/CL7 commands stay
authoritative. Nine named engine dependency groups identify remaining CASE,
SESSION, READBACK, POPUP-PRODUCERS, GREAT-PERSON, CAPTURE, PRODUCTION, ENDGAME
and exact TOURISM work. CL-C7C-SAVE is client integration with the existing
writer, not a redundant new engine command. No unmerged CL9/C5d capability is
assumed; preserve the preceding C5c/C5e continuation and mutation ownership.

TextButton control bounds/reanchor, eligible Denmark atlas mount, art reload
mode/scale and tourism float path now have contracts. Actual pixels/final mode
and CL9's exact tooltip call remain separate acceptance work. Informational
cards stay2D; ordinary razing emits city/replay messages rather than a new
modal. EndGameShow is typed and has no SerialPopup acknowledgement handshake.

The isolated c7c suite has8 computational families,79 resolved/8 UNKNOWN groups
and277 vectors. All ten suites/self-tests pass document checks;132 inherited
vector files are byte-identical. No game/engine/UI run occurred. Ghidra11 had14
launches, REA one static session with31 saved records and successful close.
Every admission passed resource thresholds, but three rechecks happened before
the required60seconds; provenance records the deviation and all waits. No
monitor remains. Report execution, repeatability, conformance, reload equality
and coverage separately; UNKNOWN/NOT ENCOUNTERED cannot become PASS.
