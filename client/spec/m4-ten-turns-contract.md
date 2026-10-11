# M4 — ten consecutive human turns, save v2 and reload in our client

**C7a is the ANALYST under decision 14a. C7b receives `client/spec` only.**
This is the first M4 contract pass, not an execution or playability result.
Mandate decisions 21, 22, 27, 62, 72, 74 and §§8n/8ak/8an/8as/8aw–8ay/9a/9b
govern this document. Keep the owner's unchanged VP/EUI Lua/XML, localization,
fonts and assets. Use the strategic view already selected in decision 62.
The earlier C5a wording that this map choice is pending is historical.

Evidence classes are CORPUS (installed open scripts or identified repository
source), CORPUS-public (identified public source), DATA (hashed inputs or an
explicit project requirement), BINARY (bounded named static area), and UNKNOWN
with a proposal. A project policy below is a normative M4 test/client rule,
not a claim about the original executable. Hashes, aliases, source-selection
limits and area IDs are in `c7a-source-identities.json` and `c7a-provenance.md`.
No original executable, client or engine was run for C7a.

## Boundary beyond M3

Reuse M2, `m3-turn-contract.md`, `m3-turn-actions.json`,
`m3-turn-event-flow.md`, C5 families and `c5b-handoff.md`. Layer C4f's HUD
work and the C6f strategic view over the merged CL3/CL4 package. The launch
base is `3ec24bcc644c94d83df7c92092d07238511f47c4`; C4f is concurrent and
is not certified here. R12 source/evidence at
`dc2bfbef9f0ec5eb53c65967e44f63c45f5bd9de` is **provisional until merged
and requalified with CL4**. A function present there is not a current main
capability. Refresh this dependency explicitly before implementing C7b.

`m4-turn-events.json` is the between-turn inventory: context, controls,
trigger, lifetime, command/gap, evidence, observation status and map/3D split.
Rows are conditional interactions, not assertions that each occurs in ten turns.

| Class | Meaning and M4 obligation |
|---|---|
| 2D-complete | A human can complete the interaction using original controls without a new plot target. Must work when offered in M4; engine/ABI gaps remain blockers. Includes choices, diplomacy speech/buttons/trade tables, notification list, AI progress, persistent unit orders, save/load. |
| world-dependent | Plot target, strategic camera/overlay or world outcome needs C6's current knowledge and input contract. Includes border-tile selection, camera focus, route/path preview and movement results. A 2D choice and its optional camera effect have separate rows. |
| 3D line | Animated leader scene, normal 3D map/city scene and world combat cinematics. Keep separate from usable 2D diplomacy. Screen splash images and screen-control animations are 2D. Do not wait for an unimplemented leader movie to make an answer available. Required engine acknowledgements still need qualification. |

The native UI can introduce research/free-tech, policy/tenet/ideology, belief,
production, great-person/free-item, event and Congress decisions after any
round. Informational growth/border, wonder, era, discovery, deal/war and
promotion notifications do not all open a modal automatically. Preserve their
actual producer and player visibility. A new/unclassified mandatory type stops
the scenario with its payload; it is never acknowledged as a generic success.

## Start and count

DATA: protected original inputs (hash before copy/use and after the run):

| Input | SHA-256 | Use |
|---|---|---|
| CL0 `AutoSave_Post_0128 BC-0800.Civ5Save` | `613bc25e528579afc21fa44181edf2b6e74ef301cef72b426ccd04f2e04a2fff` | Canonical original import. |
| CL0 `astra-cl0-20261010.Civ5Save` | `020749c8b98913a56c646bc8bdae2745b22d425b9f9ae82f0245c36e040fa25e` | Separate T139 conditional-coverage scenario; cannot replace the canonical start. |

The canonical start is **H130, M3's accepted end**: the preserved T128 input
has resumed to R129, then the bound M3 Library/fortify choices have produced
H130. Preserve M3's IDs, modifiers, production flags, diplomatic replies and
readiness state. Do not count load/resume or M3's first round toward M4.
If M3 is not yet accepted, label the precondition BLOCKED and qualify it first.
A historical CL0 log or CL3's different production/move script is not H130.

M4 round 1 is H130→H131; round 10 is H139→H140. Count ten successful
manual end-turn operations with intervening human-active checkpoints, exactly
once each. UI clicks that select a unit/open a blocker are not completed turns.
T139→T149 is an optional independent ten-turn exercise, labelled separately.
R12's policy T143 and event T178 therefore motivate conditional coverage, not
predictions for canonical H130→H140. Its checkpoint continuations reaching
T189 are NOT RUN for complete campaign qualification in the pinned evidence.

## Deterministic human test policy M4-P1

DATA / project acceptance policy. This is a reproducible **test human**, with
no model, hidden-state strategy, direct native mutation or saved-game edits.
The product itself never autoanswers for its owner. Record every test decision
as an original control click/keypress and exactly one audited boundary request.
The standalone replay consumes that same frozen decision trace.

At H130 freeze an entity/symbol binding manifest and a policy revision/hash.
Use loaded `Type` strings for tie-breaking (ordinal UTF-8 lexical order), then
numeric player/entity/choice ID. Do not sort the UI's native cycling list: the
test's chosen visit order and the native cycle operation are separate things.
Resolve symbols to current IDs and fresh `legal_commands` on each action.

1. At each human return, drain qualified events through their proper consumers;
   preserve source popup priority and modal focus. Inspect the post-update
   blocker. Close only informational cards by their original Close control.
2. Resolve a required choice in that blocker's entity/domain, choosing the
   lexically first currently **offered and executable** option. For empty
   production choose building, then unit, project, process, in that order;
   break ties by Type. Keep nonempty queues and existing research untouched.
   Ordinary research, policy/branch and player-event commands can use their
   bounded CL3 mappings. For free/stolen research, beliefs, city events,
   production flags, free people/items and Congress votes, stop if the exact
   UI tuple lacks a qualified command. Never replace it with ordinary research,
   a player event, a Congress proposal, or a direct DLL Lua setter.
3. Preserve units with no required order, automation, sleep or fortification.
   For each owned `needs_order` unit in ascending ID, continue a saved MOVE_TO
   only when `can_continue_mission` and the exact command are offered. Otherwise
   choose offered fortify, then sleep, then skip. Re-query after each command;
   an absent choice stops this unit's scripted path. This policy starts no new
   target movement or automation. Separate conditional tests cover those controls.
4. Re-run the original end-button preliminary helpers and re-read the blocker.
   Press End Turn once only when source and core permit it. A new required
   choice returns to step 2, with a bounded action ledger; a repeated identical
   unresolved state stops as stalled. Never silently use skip-all or advance
   until a target turn number happens to appear.
5. During AI processing use the frozen pending-diplomacy table in
   `m4-turn-events.json`: states 0/12 → offered Back(0); states 4/41 → offered
   Refuse(0); friendship state28 → Decline(2); cooperative-war state30 →
   Decline(1); state13 → offered Sorry(1). These IDs are the pinned native
   enum/command profile, not universal values for other builds. Record the complete state/speaker/target,
   original button and effects. A demand, denouncement or warning not covered
   by that exact state/tuple has **no default**: stop and extend the frozen
   scenario after engine/reference qualification. Refusing a generous offer can
   produce another dialog; answer it explicitly, not by closing the outer loop.
6. At the next completed human checkpoint, record equality and UI checks below
   before counting the round. Do not make another gameplay choice at H140;
   unresolved native choices remain state to preserve during save/reload.

The bounded script may complete before all conditional features occur. Publish
their separate NOT ENCOUNTERED/ABI BLOCKED/NOT RUN coverage; do not force a
policy, event, Congress or promotion by modifying the input. The policy is
deterministic once the legal/readiness/blocker inputs are bound, not a promise
that unexecuted turns will reach H140 under the present ABI.

Bound each round to 256 submitted gameplay requests (including refusals) and
32 pending-diplomacy presentations (including follow-ups). Reaching a bound
stops with STALLED, never forces a choice or End Turn. These are project test
limits, not gameplay rules. Match a repeated blocker using turn, phase,
blocker/entity, current observation hash and semantic legal tuples, excluding
request sequence/timestamps; if an attempted resolution leaves that tuple
unchanged, stop. Freeze these limits with the policy before either replay.

## Per-turn engine equality

CORPUS: CL3/CL4 ABI and R12's provisional parity contract. Start embedded and
standalone runs from separate copies of the same original input, original
gameplay/text DB baselines, mod registry, DLL/Lua bundle and RNG state. Execute
the bound M3 prefix and M4 policy identically. Use live city ID in the embedded
request and the documented coordinate selector in batch only when equivalent;
R12's stdio `legal_commands` is preferable once qualified. Request sequences
may restart after a new core generation; compare semantic action tuples and
their local sequence receipts, not a fabricated globally persistent counter.

Require exact values at H130, before/after every mutation/refusal, at each
pending-diplomacy boundary, and H131…H140. Retain the existing nine parity paths:
`turn`, `active_player`, `players`, `map`, `diagnostics.rng.sync`,
`diagnostics.economy`, `diagnostics.work`, `diagnostics.combat.events`,
`diagnostics.city_health`; observation v2, legal choices and accepted/refused
outcomes also agree. Compare corresponding native combat/city-damage,
diplomacy/trade and mission journals when produced. No added tolerance or
volatile exclusion may hide a mismatch. PID, timestamps and host identity are
reported separately under the existing comparator's documented exclusions.

Those projections are not the whole save state. Add explicit native readback
for unit activity/automation/mission queues, production queues/progress/flags,
research, policies/beliefs touched, pending events/diplomacy, notification IDs,
permission and blocker. Record absent exposure as OBSERVABILITY GAP, not equal.
Never display raw full-world journals in the human HUD. The core must retain
its own fog/readiness rules; C6 input/rendering uses active-team knowledge.

Current CL3 runs on its opening OS thread. All pending reads/replies must obey
its documented reentrancy set; CL4 getters/selection are generally idle-only.
Installing CL4 scratch objects does not make arbitrary native Lua queries safe
inside a pending callback. **R12/engine must qualify a diplomacy UI read bridge
and human waiting semantics.** The 1…90000 ms cooperative timeout includes
the callback and human response; it is not an in-game turn timer. A faster
scripted answer does not qualify an unrestricted human session. Incomplete
turn/NULL/error is terminal under the current contract; preserve diagnostics,
close Lua then core and recover from a confirmed checkpoint. No timeout PASS.

## Per-turn UI acceptance

At every human checkpoint and each intervening modal, capture the normal owner
window first; record physical viewport, DPI, scale, language, frame/update time,
selected assets and declared C6 camera. P2 comparisons use 3834×2120 physical,
scale 2, logical 1917×1060, DPI 144, en_US and matching fonts. A different real
window is a separate profile. Restore temporary viewport overrides afterwards.

- HUD: turn/calendar, active player, yields/resources, research and city
  production match the live core; scheduled refresh finishes without duplicate
  listeners, Lua errors or frozen controls.
- Choices: correct context, entity, legal/disabled buttons, cost/help, confirm
  versus cancel, one mutation per decision, source shown/processed emissions,
  focus/input consumption and balanced timer semaphore.
- Notifications: current IDs and bundles survive/expire from native callbacks;
  mandatory choices cannot be dismissed. No blanket new-turn clear or replay of
  a previous generation. Growth/border/wonder/deal entries remain distinct.
- AI interval: show the original met/unmet/minor/barbarian labeling and screen
  animation lifecycle, remain responsive, expose only the offered diplomacy
  controls and never reenter unrelated gameplay while the core is busy.
- Units/map: sleep/fortify/automation and selection reflect native state;
  cycling honors the source and `AutoUnitCycle` setting. Strategic overlays,
  fog, camera/picking and selection follow C6; do not substitute current hidden
  terrain, repair unknown roads, or call omitted labels visually accepted.
- Return: no stale popup, pressed key, old unit userdata, busy spinner or
  duplicate end-turn submission. A required choice may legitimately remain
  visible at the new checkpoint; record it rather than making the HUD look idle.

Retain C6f's known omissions (native labels, route geometry, unqualified unit
representatives, hidden terrain history and A6 pixels). Their prior vector
counts are not an M4 visual acceptance. Screenshots cannot establish hidden
event arity/order or full-world equality.

## Save through the in-game UI

BINARY UI-C7-SAVE/DirectoryClasses and CORPUS CP.Save: the original provider
appends `.Civ5Save` and has `Saves/single` and `ModdedSaves/single` classes,
with `quick`, `auto` and `auto/prev` subdirectories. Auto listing includes
the previous-auto class; listing does not prove rotation/retention timing.
SaveMenu's default name is a nonempty custom leader name or localized leader
description, followed by `_` and `Game.GetTimeString()`. Preserve these source
controls while giving the private v2 provider truthful file metadata.

DATA / mandate decision74: **all client writes go only to its private save
directory. The owner's real Saves/ModdedSaves, quick and auto folders are
read-only unless the owner explicitly authorizes writing there.** Never use
Documents or an original file's parent as the default output root.

For qualification define `<private-run>/saves/{manual,quick,auto,imports}` under
the implementer's own ignored work directory. Record the resolved absolute
root before execution. Imported original files are copied into `imports` with
hash receipts. All creation, overwrite, deletion, quicksave, autosave, list and
reload providers resolve within this root. Reject absolute/name traversal,
device/stream names and reparse escapes; require lossless path encoding for
the current Windows ANSI core API. Never silently transliterate two names to
one file. Original SaveMenu text validation is an additional UI check, not the
filesystem boundary.

At H140 use GameMenu → SaveGameButton → original SaveMenu NameBox and
SaveButton. A unique recorded name such as `M4-P1-H140-01` publishes a **v2
checkpoint** with a `.c5rt` extension. It is not a Civ5Save export. The
`UI.SaveGame` provider calls `civ5core_save` at a healthy idle human checkpoint;
its normal zero Lua results are not proof of success. Capture explicit success,
the resulting file SHA-256/size, actual saved turn, envelope version and
compatible identity. On failure keep the old file and report the error through
the qualified UI failure path; do not let an unconditional menu close look
like a successful save.

CORPUS: SaveMenu performs case-insensitive display-name collision confirmation;
CL3 refuses an existing output path. The private provider must implement the
confirmed overwrite as save-to-new sibling, verify publication, then atomically
replace the selected private checkpoint (and matching metadata); failure
preserves the old checkpoint. No unlink-before-save or weakened core guard.
Cancel performs no write. Quicksave uses the same v2 path and safe publication
in `quick`, retaining a confirmed latest entry across fresh client starts.
Quicksave during an AI callback, pending diplomacy or failed generation is
unavailable; it never redirects to an owner QuickSave.Civ5Save.

DATA: owner's `UserSettings.ini` has `TurnsBetweenAutosave = 2`,
`NumAutosavesKept = 20`, `AutoUnitCycle = 0`, quick combat/movement enabled.
These are data, not authorization to change settings or evidence of native
phase/modulo/retention semantics. Original `AutoSave(false,true)` requests and
actual Pre/Post file timing require Q-AUTO. The merged CL4 engine override
captures `engine.AutoSave(initial,postTurn)` when its UI bridge is enabled;
it does not write a file or establish original executable cadence. For M4-P1
explicitly use the **private
checkpoint policy**: one v2 autosave after completed rounds 2,4,6,8,10 at a
healthy human return, retention at most 20 private auto entries only after
successful publication. Record requested versus actual phase. This is a safe
project policy, not original-autosave conformance; never write an AI-phase v2
or count the resume/M3 prefix. Keep original timing UNKNOWN until measured.

## Reload in the same and a fresh process

CORPUS: the LoadMenu uses `UI.SaveFileList`, `PreGame.GetFileHeader`, file times,
required mod/DLC checks and `Events.PlayerChoseToLoadGame`. Supply metadata for
private `.c5rt` files without pretending that the original header parser reads
them. If external metadata is used, bind it to the exact checkpoint hash and
publish it consistently; stale metadata cannot change core identity validation.
Cloud, multiplayer saves, map export and arbitrary old mod profiles are outside
this SP M4 acceptance. Their controls must not report successful unsupported
actions or access the owner's account/folders.

Original `CIV5` files use CL2's existing loader via `civ5core_load_save` on a
new core, copied first and with the pinned mod set. Runtime `C5RTSAVE` layout 2
uses its own strict checksum/identity/lifecycle route through the same load
entry point. Detect format from validated content, not extension; mismatched,
corrupt or incompatible files refuse without rewriting headers. A core-produced
v2 binds `civ5core64.dll`; a standalone EXE save binds its producer. **Do not
load the DLL checkpoint in the EXE or weaken `host_sha256`.**

Same process: use the in-game LoadMenu to choose H140's private save, preflight
metadata/format/identity, stop input, copy pending error/diagnostic buffers,
dispose old contexts/subscriptions/updates and Lua, close the old core, make
fresh DB copies, reopen the same compatible bundle, load once, attach one
matching Lua, install UI bridges/listeners and rebuild HUD/SV. No old native
Unit/City/Plot/Deal object survives. Full original event scheduling remains Q-LOAD.
If load fails after teardown, present a recoverable load error/menu; do not
resume the destroyed generation or claim rollback.

Fresh process: quit our client normally after confirming the save, start the
same client/bundle from a clean process and select it in LoadMenu. Load must
not depend on an old process's selected-file variable or borrowed JSON. Repeat
both forms from unchanged H140 bytes, recording new core generations.

At both reloaded checkpoints require exact native state/observation/semantic
projection equality with pre-save H140, including pending mandatory choices,
queues, RNG and persisted unit selection. Save v2's native selected-player/unit
history is distinct from CL4's transient city/plot/mode/focus flags. Reacquire a
valid saved unit; dead/absent IDs become no selection. Rebuild notifications from
the new core; no duplicate IDs or historical informational-popup replay.

DATA / client restoration requirement: preserve strategic view enabled,
declared camera/zoom and user layer toggles through both reload forms using
hash-bound client metadata if the core does not serialize them. Rebuild HUD
from core state. Reset keys/modifiers/focus, transient tooltips, drag/path
previews, open Save/Load menu, animation progress and modal semaphore to a
fresh balanced context lifecycle. Reopen a mandatory decision only from current
core state. Do not persist raw Lua tables, callbacks, pointer identities or
scratch-deal storage. Original native camera/selection restoration policy remains
an A6 comparison, independent of this explicit client usability requirement.

For standalone parity run its own H140 save/reload with its own compatible
producer identity, then compare semantic outputs to embedded H140. Each adapter
also compares its unchanged continuation against its own same/fresh reload
through one additional matched round H140→H141. This diagnostic round is outside
M4's ten-turn count and must be labelled. It detects latent state loss that
an immediate readback can miss. A missing comparable field is still a gap.

## Owner-away Astra reference, following A5/A6

This is a **proposal for a separately authorized owner-away session**. C7a
neither starts the game nor instruments a live process. Fable first records
and backs up the owner's named, quick and autosave files with hashes and a
receipt; it supplies the exact protected start copy and owns restoration of
temporary reference copies and game-created overwrites after the session.
No deletion/restoration is delegated implicitly to the analyst or C7b.

Record game/DLL/mod/source/settings hashes and the real viewport. Reconcile
A5's L128/R129/H130 results before ten turns; reproduce the same accepted M3
prefix and freeze M4-P1 choices against actual original buttons. Capture every
human boundary, informational/mandatory popup, pending diplomacy (including
speaker/state/target if a previously approved trace exposes them), explicit
answer, AI progress and save/load menus. Bind screenshots to the decision log.
An original game cannot read our `.c5rt`; its own named-save/reload procedure
is only a UI/visible-state reference, recorded separately from v2 acceptance.

Inventory the game's own autosaves before/after each round and at session end:
full filename, size, timestamp, SHA-256, turn/phase if exposed and overwrite
history. A game's expected autosave is not a manual analyst write; preserve
the distinction and never substitute a rotated file for the hashed input.
Do not alter `TurnsBetweenAutosave=2` to force a cleaner trace.

Use the already approved A6 capture setup only within its actual authorization.
Screenshots/video can qualify visible controls and layer regions; callback
arguments, native ordering, timer pause and file phase require an existing
approved passive trace. If absent, leave them UNKNOWN and return the smallest
measurement request in `c7a-unresolved.md`. New instrumentation, mod edits,
engine hooks or owner-folder writes require their own authorized task.

Stop on a mismatched H130, unsupported/unclassified mandatory choice, missing
legal command, native error, reference divergence or the return of the owner.
Do not use R12's automated policy as consent for real-game choices outside the
frozen reference procedure. Fable's post-session receipt verifies protected
inputs/named saves and accounts for every autosave changed by the game.

## Acceptance statement

Report **execution**, **repeatability**, **embedded/standalone parity**,
**original-reference conformance**, **reload equality**, and **conditional
coverage** separately. Completion needs ten consecutive client UI turns,
H140 in-game v2 save, both reload forms, equality at all named boundaries and
usable HUD/strategic view. Schema validation and isolated host experiments do
not earn M4 PASS. The first C7a pass supplies the contract, bounded rules and
vectors; outstanding engine, source-order and Astra gates remain explicit.
