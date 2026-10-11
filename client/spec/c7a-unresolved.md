# C7a — unresolved engine, client and reference questions

ANALYST under 14a. These are bounded requests for later work, not permission
to run the original game, change installed scripts, alter saves, instrument a
live process or implement a guessed substitute. Nine UNKNOWN rule groups
refer to the thirteen requests below; one request may serve several groups.
Resolved corpus/static shapes do not establish runtime ordering or UI usability.

All measurements record exact source/bundle/mod/settings/input hashes,
scenario/policy revision, turn/phase, player/entity IDs, viewport and timestamps.
Use copied protected inputs and a separate private run. Return actual events,
commands, refusal outcomes and minimal reproductions, not only screenshots
or an overall exit code. Retain failed cases and unchanged comparison limits.

## Q-HUMAN-WAIT — wait for a real person during AI diplomacy

**Engine owner first; blocks unrestricted M4 play.** Current CL3 invokes the
pending callback synchronously on the opening thread, expects an explicit
accepted response before return, and includes human think time in its
1…90000ms deadline. A completed progress label can still end in a timeout.
R12's two full continuations both failed at T178 under that deadline; matching
failures establish repeatability of failure only.

Qualify a protocol that preserves the native stack/phase while allowing UI
pumping, arbitrary human delay and cancellation/error handling without
recursive native Update or cross-thread VP calls. Exercise delayed response
beyond90s, a multi-dialog refusal→follow-up chain, invalid answer corrected
within the same pending state, and window input/paint throughout. Report the
actual engine wall-limit policy separately from the in-game turn timer. Do not
mask the gap by answering automatically, enlarging a test timeout or disabling
the timer display. C7a specifies no new ABI signature prematurely.

## Q-DIPLO — safe pending reads, exact answers and leader exit

**Engine + C7b; Astra for original visible behavior.** Inventory the actual
read calls reached by selected LeaderHeadRoot, DiploTrade, included TradeLogic
and DiscussionDialog during a pending callback. CL4 scratch objects are real,
but general CL4 calls are idle-only. Existing legal.trade metadata does not
prove every original Lua read is safe or complete.

Return a qualified immutable snapshot or allowed native read bridge with
speaker/state/target, speech, exact scratch items/costs/disabled reasons and
button availability. Seal each answer tuple and native consequences. Cover
state4 accept/refuse/equalize/edit, state41 accept/refuse→state13, state13
Sorry/hostile, state0/12 Back, friendship state28, cooperative-war state30,
then every actually reached demand/warning/denouncement state. Unknown states
stop; a denouncement announcement and a request to denounce are different.

Measure RootUp/RequestLeaveLeader, queued leader messages and
LeavingLeaderViewMode acknowledgements. The static five-argument AI message
shape and guarded leave are resolved; queue timing and any required scene
acknowledgement remain open. Qualify 2D control completion without waiting for
an unimplemented animated leader scene. Preserve actual still-image fallback.

## Q-CHOICE — complete the native mutation vocabulary

**Engine + C7b; source messages are already identified.** For each encountered
blocker return the selected context, producer payload, offered native choices,
disabled reasons, exact original input tuple, shared request and postcondition.
Priority gaps are free/stolen/queued research; production push flags/purchase/
queue edits; pantheon/reformation/founding/enhancement; ideology select/change;
free/faith great people; city events; border tile selection; Congress votes.

Do not request redundant ABI additions: ordinary policy/branch, player events,
promotions and Congress proposals already have bounded routes. A tenet's exact
`SendUpdatePolicies(id,true,true)` may use offered `policy`; ideology choice
uses `SendIdeologyChoice`, and switching uses `SendChangeIdeology`.
Reformation uses ChoosePantheonPopup's Data2 branch and the same
SendFoundPantheon message with a different available-belief domain. City events
need city identity and cannot be mapped to player `event_choice`.

Test one legal choice, an unavailable/stale choice, and cancel/confirmation
per reached group, preserving current native state on refusal. For Congress,
test vote budget, resolution/choice identity, abstention and reset/commit.
Missing encounters are NOT ENCOUNTERED. Do not modify owner input to force one;
any separate laboratory scenario needs its own authorization and label.

## Q-UNIT — cycling, automation and persistent orders

**Engine + C7b, optional bounded Astra comparison.** R12 adds persistent unit
orders, builds and visible path intents but no qualified worker/explore
automation or full cycle/group input. Its wake is explicitly for nonautomated
activity, so it is not stop-automation. Trade-route establishment/relocation
is also absent even though native legal filtering avoids cargo land moves.

Qualify Game.CycleUnits' exact order/flags and AutoUnitCycle=0 behavior,
UnitPanel omitted-clear SelectUnit versus explicit CL4 supported selection,
automation start/stop, worker/explore CanAutomate visibility vs execution,
mission queues and interruption at turn return. At H130…H140 and both reloads
read activity, automate type, ready/busy/movement and mission queue identities.
Preserve sleep/fortify without repeated issuance. Compare visible map outcomes
through C6; visible-only R12 preview is not fog exploration support or certainty
about actual hidden-blocker execution.

## Q-NOTIFY — audited interaction and exact lifetime trace

**Engine + C7b.** CL4 supplies callback cache, seven-scalar Added conversion,
rebroadcast/update and native dismissal permission. Activation/dismissal still
raise missing `notification_activate/notification_dismiss`; the pinned R12
snapshot does not close them. Add and qualify the shared mutation boundary.

Record raw Add/Remove, native lookup/player IDs, broadcast/update boundaries,
expiry, waitExtraTurn, user permission and resulting popup/map effects across
ten turns and reload. Test duplicate Add, bundled removal, mandatory refusal,
growth/border information, notification born during automoves and generation
ID reuse. Keep native nonuser expiry distinct from user dismissal and EUI
active-player clear distinct from an ordinary new turn. Retain inherited C5
sparse-table Ctrl-right behavior until measured; do not silently repair it.

## Q-POPUP — producer conversion and acknowledgement scheduling

**C7b + engine, Astra if native reference tracing is authorized.** Inventory
the exact CL4 callback→Lua popup conversion for every reached context, including
Type/Data1… fields, booleans/strings and player visibility. Record queue
priority, actual show/hide/init flags, shown/processed emission, timer counts
and any required native acknowledgement. A player event choice is not its
popup-processed receipt.

Include nested choice/confirmation and informational wonder/era/discovery
cards, Escape/Return, duplicated producer callback, context reload and a
pending mandatory choice preserved in v2. Screen splash zoom is 2D; optional
map focus is world-dependent. Source rules prove individual callback bodies,
not the executable's complete scheduling. If no approved trace exposes
ordering, retain UNKNOWN and use screenshots only for visible controls.

## Q-TIMER — native gameplay clock behind the screen timer

**Engine + C7b, Astra for original time behavior.** Read actual game timer
enablement and duration; do not infer disabled solely from SP. Native static
semaphore and interrupt calls are resolved, as are float32 transport and
countdown formatting. A local counter does not implement their game effects.

Qualify the native timer read/mutation bridge and measure nested popup
increment/decrement, zero-floor/restart, interrupted timer and return from
GameMenu/choice/diplomacy. Verify active/ended meters and exact boundary text
at0/59/60/3600/86400 seconds. Keep source fraction transport separate from
renderer clamp. Enabled-timer execution was NOT RUN in C7a; CL3 deadline
remains Q-HUMAN-WAIT regardless of timer option.

## Q-AUTO — original cadence, phase and retention

**Astra/Fable reference + engine callback trace.** Owner data is
TurnsBetweenAutosave=2 and NumAutosavesKept=20. CL4 captures actual
AutoSave(initial,postTurn), but neither that capture nor original filename
prefixes establishes modulo, Pre/Post phase, rotation or retention. Native
directory classes include auto/prev; listing them is not a deletion policy.

Fable first backs up/hashes the protected save directory. During separately
authorized original ten-turn play, record each actual request if an approved
trace exists and every game-created autosave before/after a round: name,
time, size, hash, changed/deleted predecessor and exposed turn/phase. Keep
settings unchanged. Correlate independent repeat, initial import/resume,
normal turns and reload. The game's own writes are accounted for by Fable.

Our client always writes privately. M4-P1's round2/4/6/8/10 healthy-human v2
policy is explicit project behavior pending the native comparison, not a
claim of original autosave conformance. Do not write an AI-phase v2 just to
match a filename or use the owner's folder as a convenient test destination.

## Q-SAVE-UI — complete the private file providers and failure experience

**C7b; Astra for source UI reference.** Qualify original selected SaveMenu/
LoadMenu includes, quicksave binding/name, source popup/modal entry modes,
mod/DLC metadata and disabled controls. Native zero-result save/load wrappers
cannot communicate successful publication by themselves. Establish the
original error surface if available; any explicit project error surface must
be labelled until compared, never a silent successful close.

Supply private v2 list/header/filetime/delete providers. Metadata must bind
the exact checkpoint and producer identity; an original header parser does
not parse v2. Exercise source-invalid and filesystem-invalid names, case
collision, cancel, failed sibling save, failed publish, stale metadata,
quicksave restart, corrupt/incompatible file and private-root/reparse escape.
Preserve existing good checkpoints. Cloud/MP/map export are outside SP M4;
unsupported controls must not report success or access owner accounts/folders.

## Q-LOAD — same-process and fresh-process restoration

**C7b + engine, Astra for original UI policy.** Measure exact new-generation
bootstrap, callbacks and source listeners around load. Same-process reload
must not retain old contexts/native userdata or subscribe twice; fresh
process cannot depend on old borrowed strings. Close Lua before core and
make fresh DB copies. Preflight where possible; show recoverable errors if
load fails after teardown rather than returning to destroyed state.

Compare pre-save H140 to both reload paths and matched extra H141
continuations using each producer's own v2. Read native selected-unit history,
queues, RNG, mandatory decisions and notifications. Separately verify declared
hash-bound client SV camera/zoom/layers and reset transient input/focus/menu/
animation state. Original camera/selection reload policy is an A6 observation;
it does not change the mandated client usability requirement or bypass v2
identity. Original named-save UI reference remains separate from `.c5rt`.

## Q-OBSERVE — equality beyond the current nine projections

**Engine owner.** Publish which fields the existing observation/snapshots
actually expose and which need readback: full activity/automation/mission
queues, production flags/progress/queue, policies/beliefs/research affected,
pending event/diplomacy, notifications/permission and selection distinctions.
Use native read-only getters on an allowed phase/thread; do not inspect live
process memory. Missing fields are OBSERVABILITY GAP, not equal by omission.

At each native mutation/refusal, pending dialog and human turn compare exact
semantic values with standalone replay. Do not compare DLL-produced bytes by
cross-loading them in EXE; save each compatible producer independently. Keep
existing comparator exclusions limited to their documented volatile fields,
and publish an exact mismatch path instead of widening tolerances.

## Q-SOURCE — seal the newly reached UI source profile

**C7b read-only resolver trace; Astra as needed.** The manifest records72
hashed sources/candidates including XML twins, open engine source, settings
and pinned R12 artifacts. Existing C4/C5 source precedence is inherited, but
runtime selection for newly reached contexts/includes was not executed.

Seal path/hash and selected context tree for SaveMenu, LoadMenu, GameMenu,
TechTree, policy/ideology/belief choosers, both event choosers, Congress,
LeaderHeadRoot, DiploTrade→TradeLogic, DiscussionDialog, TurnProcessing and
MPTurnPanel. Distinguish selected override from same-name base/expansion/mod
candidates. Missing VPUI/CPK/InstanceManager/asset dependencies are actual
errors; no empty-success context or fixture GameInfo fallback. Return new
source hashes before revising a bounded rule; no downloads are needed here.

## Q-NATIVE-REF — owner-away ten-turn visible reference

**Astra with Fable, separately authorized.** Follow the full procedure in
`m4-ten-turns-contract.md`: Fable backups/hashes first; reconcile accepted M3
H130; freeze M4-P1 against original controls; capture H131…H140 and all actual
interruptions; inventory the game's own autosaves; preserve original named
save/reload evidence separately from v2; Fable accounts for restoration.

Record normal user viewport first, then the declared P2 profile and C6 camera
without changing owner settings to force a match. Retain C6's predeclared
region coverage and pixel tolerances. A6 GPU frames resolve composition and
camera, not Lua arity or hidden timing. Only already authorized passive traces
may supply those; new instrumentation requires a separate task. Stop on owner
return, unknown mandatory choice, divergence or invalid H130. Report original
execution/repeatability/conformance/coverage separately from host parity.
