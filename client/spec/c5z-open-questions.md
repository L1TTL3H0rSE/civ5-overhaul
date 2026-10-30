# C5z — open questions (game mode, client/tools/play.py)

Implementer 14a, branch codex/C5z; resumed by a separate Codex implementer on 29 October 2026. Runs and journals: E:\civ5-c5z-20261021
(new runs: resume-20261029; old incomplete journals are not acceptance evidence). CL requests are marked «CL-запрос» (CL31 reads this file
by hash).

## Q1 — LA1 client gaps that need engine routes (repeated from C5x Q1)

«CL-запрос». `UI.OnHumanDemand(player)`, `UI.DoWhatDoesAIWant()`, `UI.DoWhatWillAIGive()` (LeaderHeadRoot «Demand»,
DiploTrade via TradeLogic) need the deal AI of the engine (`ICvDealAI1::DoHumanDemand`, `DoEqualizeDealWithHuman` on a
human-initiated deal). The core exposes the deal AI only as the answers of a pending AI offer (`UI.DoProposeDeal` /
`UI.DoEqualizeDealWithHuman`, CONTRACT row 78). Request: a shared command (or an admitted Lua native in the leader window)
for (a) the human's demand to an AI with the current scratch deal, (b) «what does the AI want» / «what will the AI give»
equalisation of the scratch deal, each with its reply and the deal state after it. In the game mode these buttons do
nothing visible today (the original handler's call is refused, nothing is stubbed).

## Q2 — `UI.OnHumanOpenedTradeScreen` (analyst, not CL; repeated from C5x Q2)

LeaderHeadRoot «Trade» calls `Players[ai]:DoTradeScreenOpened()` then `UI.OnHumanOpenedTradeScreen(ai)`. Which leader-head
state and which `Events.*` open DiploTrade for a human-initiated trade is not in the contract. Not implemented.

## Q3 — which leader control answers which returned diplomacy decision

«CL-запрос» (contract row, with the analyst). In the game mode an owner's click on a leader control inside a returned
diplomacy decision is staged as the M3 driver stages it: DiscussionDialog `ButtonK` → the offered `diplomacy_choice` with
y = K; `BackButton`/`CancelButton` → y = 0 (R6/CL8). Every other control (DiploTrade **ACCEPT** = `ProposeButton`, table
and pocket items, the Demand/Trade buttons) stages no answer, so the C5d gate refuses it and nothing happens. So the owner
can refuse an AI offer (T128: Venice's open-borders offer, REFUSE → continued) but cannot **accept** one. Request: for each
returned diplomacy state the offered requests name the control (or the answer value) the original UI sends — at least
DiploTrade Accept (state 4) and the DiscussionDialog buttons of states other than 12/13/28.

## Q4 — engine audit snapshots on every command and notification read

«CL-запрос». Each command and each `civ5core_ui_notifications` read makes the core write `snap_*.json` (~7 MB),
`observation_audit_*.json` (~5 MB) and `obs_*_p0.json` (~0.4 MB) (civ5core64.cpp `submitRequest` → `snapshot`): ~8 s per
read on this machine and ~340 MB of run journals per turn (T128 → T129). The game mode now avoids the notifications reads
(the player comes from the legal envelope, the cache read is skipped; QUIRKS Q-105), but every map move and every answer is
still a command with its snapshot (~3–8 s before the next input is taken). Request: a play profile of the core (an option
at open) that keeps the decision journal (`commands.jsonl`, `diplomacy.jsonl`, …) and the rejection check but writes the
full snapshot/observation audit only on demand (save, crash, a test run).

## Q5 — input during the AI turn

End Turn runs `civ5core_end_turn_interactive` inside the original Lua handler (as M3/M4); the window draws the original AI
progress through the CL8 progress callback, but mouse/keyboard messages are only taken after the call returns (9–30 s per
AI turn here). The original also blocks most input then; not changed.

## Q6 — loading an AutoSave_Post (imported .Civ5Save)

`--save PATH.Civ5Save` imports the file into the private imports folder and loads it at generation 0 (`civ5core_load_save`).
For the owner's T128 AutoSave_Post copy the human turn is active after the load (phase `human_active`, End Turn offered), so
no CL12 load-scheduler continuation is sent; the owner's End Turn starts the AI turn. Whether every Post-turn autosave of
the original loads human-active is not verified (one save).

## Q7 — C5x Q7 (0xC0000005 on reload / after a stop): renderer lifetime defect (client)

The C5w memory journal's sampler thread (c5w_memory.cpp) read `gpu->videoMemory()` every 10 s through the Renderer pointer
given to `c5wMemoryStart`. `frontList` (the fresh-process LoadMenu) and every finished `runM2` destroy their Renderer while
the thread keeps the pointer, so the next sample read freed memory: reload01 (LoadMenu renderer freed, generation 0 still
building its UI — peak 355 MB, before m2-core.json), C5x c02 and C5w b06 (after the stop report, during shutdown). This is a
source-grounded failure mechanism; attribution of the historical crashes was not independently measured. Fixed: the sampler
reads the renderer under the journal's lock and `~Renderer` detaches itself (`c5wMemoryDetach`). The old draft's claim that
smoke passes was unsupported: the last journal has a truncated NUL tail and no completed smoke report. Fresh qualification
uses the dated resume directory and final evidence only.

## Q8 — original MainMenu and replacing its window (client)

The inherited draft had replaced MainMenu with a synthetic parent and the original LoadMenu because the M2 profile's
source envelope excludes front-end files. The launcher now supplies the separately prepared M1 profile for FrontEnd,
preserving M2's source guards. MainMenu → Single Player → Load Game uses original handlers. Back/Escape from a child
popup keeps MainMenu alive. A separate defect posted WM_QUIT whenever a Renderer was destroyed, including a successful
load: the following play loop read it as owner exit. WM_CLOSE now posts quit; programmatic renderer replacement does not.
The native self-test checks both paths. Fresh menu/reload acceptance is recorded separately from the old runs.

## Q9 — first-launch original-save header (C7c / scoped host dependency)

Default play no longer bypasses MainMenu when there are no published saves. The known owner import is listed under its
verified private path and SHA256. C7c's 29 October source-only clarification qualifies GameType as the signed byte after
the parsed version/build strings and turn in layout8. The existing host reader now exposes it through metadata; the
client obtains it through m4Header, without a second parser or a profile default. Header commit 6e59ad2 and its local
cl30-based candidate passed 273 real header-export cases without core_open, including the owner copy. Consumer acceptance
is separate. Published cl30 lacks that metadata field and refuses original import selection; explicit --bundle-dir selects
the local candidate with its complete SHA256SUMS and fresh prepared-data identity.

The cold private front end exposes the existing C7d save adapter operations without enabling loaded-state providers.
LoadMenu's optional LeaderName/CivilizationName overrides remain absent, so its original nil guards retain DATA names;
PlayerColor is not read by that consumer. This is not a complete thirteen-field original-header implementation.

## Q10 — source recovery checkpoint after the 29 October interruption

Attempt5 used build11 (`8e52cbffa11c2b1f060f567919173f4e67d2b1b371ebccd7a642bba9fd3f764d`). Pass 1 completed original
MainMenu → owner import → LoadScreen/Continue → world T128 → End Turn T129 → manual save → Exit Game, with process
exit 0, core close success and peak process commit 8029 MiB. It did **not** move a unit: the initial own units had zero
movement. This is a completed exploratory first pass, not a successful full smoke. Pass 2 loaded that private T129 save
and reached LoadScreen/Continue before the PC interruption. Its durable memory prefix peaks at 8162 MiB; the tail and
latest play-state/journal files contain NULs. No final process exit, core close or full-lifecycle peak is established.
Both runs and the partial smoke report are preserved unchanged; no completed second pass or repeat equality is claimed.

The source checkpoint adds only the existing C7c-qualified `game/Assets/Gameplay/Lua/MapUtilities.lua` to the play front
profile's include roots. The M1 manifest still verifies its 2333 bytes and SHA256
`dc0377b7872ea2f6ec82362955efcc6218425385f8f3aa0fa5c52cc60951e5ea`; ordinary M1 and loaded-world source envelopes are
unchanged. Its focused cold-front self-test retains nil ScratchDeal, absent loaded world/core and refused SelectUnit.
This addition was unbuilt at the recovery checkpoint; the 30 October build and cold native self-test now pass (Q11).
SaveMenu metadata question-mark placeholders remain a visual limitation.

The smoke now permits an ordinary bootstrap End Turn only when a pinned initial observation proves zero movement for
every own unit and all visible-unit probes select their unit without a legal move. It then requires an offered move,
native right-click submission and decision-journal entry, readback of that same unit at the destination, and another
End Turn before saving. Candidate-03 and default-01 passed this branch, actual movement and both complete
play/save/fresh-reload cycles on 30 October (Q12). Default bundle
selection accepts only numeric `clNN` / `clNN-rN`, with major version taking priority; arbitrary candidates remain
explicit-only. The coordinator published the identical eighteen-file header candidate as cl30-r1. The second cycle
selected it without `--bundle` / `--bundle-dir`, using separate private data/saves roots and the same prepared EXE.
The smoke forwards no bundle override for that default path. Repeat admission compares the complete verified manifest
file hashes, the run's Lua copy and m2-core's core/gamecore/Lua hashes in all four processes, as well as the client EXE
and decisions. Paths and bundle tags may differ; native bytes may not. Movement is tied to its exact decision sequence
and target coordinates, not merely to another move by that unit during the same turn.

The 29 October post-reboot recovery work was source-only: no native process, compiler or GPU run. All 150 C++ inputs matched build11
before the bounded MapUtilities change; all 23 WIP files were valid UTF-8 without NUL. Fresh recovery pins and light
test results are stored under `E:\civ5-c5z-20261021\resume-20261029\recovery-source-*`. C5z remains incomplete.

## Q11 — 30 October smoke sender DPI mismatch (automation)

Frozen 319332f built successfully as client `0c9d3a5207b1557b0fd4afcbe673934c63cff17ce852e14d4ffa4d0a288f28e7`;
its cold native self-test passes, including MapUtilities and absent loaded-state/core guards. Candidate-01 then failed
before opening the core: one posted MainMenu SinglePlayer click did not invoke its callback. A separate opt-in diagnostic
build measured the cause at DPI 168 (175%): the sender recorded `[1918,797]`, but both received mouse messages contained
`[3357,1395]`. The actual client rectangle remained 3834×2120. After conversion to logical coordinates, the point missed
the button and `armed` stayed false. Input acknowledgement alone did not establish a successful click; the smoke failed.

Only the smoke sender changes: `Window.post` temporarily adopts the target HWND's DPI awareness context, posts the same
coordinates, and restores its previous context in `finally`. API failures remain failures, including under Python `-O`.
The same diagnostic EXE then received exact DOWN/UP `[1918,797]`, observed `armed` false→true→false, invoked the original
SinglePlayer callback once and opened SinglePlayer. Sender context was restored and the process closed with exit 0;
the core was not opened. Twelve smoke tests pass in normal and optimized Python. Diagnostic C++ changes were preserved
outside git and removed from product sources; the accepted native EXE and build receipt are unchanged.

Evidence: `E:\civ5-c5z-20261021\resume-20261030\front-input-01\diagnosis.json`, `sender-fix-v2.json`, and
`proof\receipt.json`. This closes the measured automation blocker; the full gameplay/save/reload pair remains pending.

## Q12 — 30 October action hotkey Lua query and unit-order proof

Candidate-02 reached MainMenu → owner import → LoadScreen/Continue → T128 → ordinary bootstrap T129 and moved warrior
1758 from `[67,31]` to `[68,31]`, with the matching native decision and plot readback. It then failed End Turn: both
hotkey callers embedded a JSON `[id,...]` array in a Lua `ipairs` expression. The resulting `unexpected symbol near '['`
was an input error before action dispatch. The harness repeatedly sent F/Space to the same selected unit. Core load and
close succeeded, the process exited 0 after the harness closed it, and peak process commit was 8030 MiB; the smoke failed.

Both callers now share the numeric-ID query with Lua sequence delimiters `{...}`. ID 0 remains a sequence value;
CanHandleAction, highest HotKeyPriority and the existing ascending-ID tie order are preserved. The native self-test
executes that actual generated query in both result modes for empty, zero-ID, tied-priority and refused candidates,
and checks action failure propagation and invalid input rejection. It does not load gamecore or prove live action success.

The smoke now clicks the original EndTurnButton to select GetFirstReadyUnit, then uses an offered Fortify/Sleep control.
It must exercise one F on the moved warrior with offered Fortify and verify the actual hotkey action ID, unit, turn and
decision sequence. Each order also requires the exact native wire request and its unique `status: ok` reply: an advanced
sequence and decision journal alone do not prove acceptance. A refused F fails immediately, without a button fallback.
F and all subsequent orders are checked again from the saved request/reply journal. Game.HandleAction's supported
mission boundary is unchanged. Fifteen targeted Python tests pass, including a matching command/key/sequence with a
late rejected reply. Independent bounded source review passes.

Separate incremental build `18e8237d952795cc0cc8abb369abd0d3878bc6495898e9f71d6d6d5ab6496292` and its native self-test
pass. Only c5t_world/main were compiled, with 118 identity-checked objects reused. The accepted prior out/EXE and both
failed smoke artifacts are preserved. Evidence is under
`E:\civ5-c5z-20261021\resume-20261030\hotkey-01` (`review-source-v2.json`, `build-receipt.json`,
`selftest-receipt.json`, `receipt.json`).

The primary pair now passes: candidate-03 on the explicit header candidate, then default-01 on published cl30-r1
without a bundle override, both on source `384d45b291b02340a4a21f4cfe40efca09d666c1` and the EXE above. Each first
process uses original MainMenu (including child Back/Escape), owner import and LoadScreen/Continue; the zero-movement
bootstrap reaches T129, warrior 1758 moves `[67,31]` → `[68,31]`, and F dispatches offered action 465
(`MISSION_FORTIFY`) for that warrior at T129. Its exact native request has an accepted `status: ok` reply in both
cycles. Original End Turn reaches T130; Save Game and Exit Game finish the first process. A fresh second process
uses MainMenu and LoadScreen/Continue to restore that cycle's private T130 save and the warrior's position, then
exits through the original menu. All four processes exit 0 with core close success and no input errors.

The verified eighteen-file manifest and loaded core/gamecore/Lua identities match across all four processes;
the manifest SHA256 is `d40c77abdb33af30f657ff48b43bc764c1fb93a6fe972e5bed934f8b2b435116`.
Decision journals match byte-for-byte between cycles, and default-01 reports `repeat_equal: true`. This is decision
and observation equality, not a claim of byte-identical save files. Full-lifecycle process commit peaks are
8029/8159 MiB in each cycle, leaving only 33 MiB below the unchanged 8192 MiB cap. Root and independent evidence
review pass. The recorded primary result supersedes the pending pair statements at the Q10/Q11 checkpoints;
their interrupted and failed artifacts remain unchanged.

[Primary evidence](../../stand/evidence/c5z-primary-20261030.json) pins reports, saves/sidecars, build, previews,
the root pair receipt and current-source static checks (71 commands pass; 41 native/input-dependent skips and one
expected failure retained). Mandatory current-EXE M1/707/P2/M2/M3 gates, C5x T140 save/fresh and same-process reload
with repeat, LA1/CL31/CL32 dependencies and full C5z integration/status remain open. The previews show world/HUD
and the original SaveMenu but no minimap texture or world city banners, and unknown SaveMenu metadata icons.
They do not qualify C6y visual coverage, universal H6/world heights or pixel parity; the observed outer window
also extends 18 pixels right and 24 pixels below its monitor. No full C5z completion is claimed.

## Q13 — inherited LA1 EXE enum registration (source implementation, runtime pending)

The public `la1-exe-enums.md` / `.json` now answers C5x Q3. `constants()` supplies exactly GameViewTypes (3),
EndGameTypes (11) and NetKicked (7) through the existing context installer, unconditionally like PopupPriority.
The JSON SHA256 is `539c35cd94da6bcbcb269ad832db96f43bc49c1d0219ce08209fd5e80a49507a`.
The existing native self-test starts with a new LuaHost before any context is installed, reads the installed plain
tables through Lua, and checks all 21 integer values and exact key sets against that public contract. It also checks
ordinary nil for GameViewTypes.NONE, EndGameTypes.technology and NetKicked.UNKNOWN. This is fresh-table value
coverage only; original UIEnumsLibrary reuse, shared references and later Lua/core writes are not qualified.

Build and execution of this new self-test are pending. The accepted primary pair in Q12 belongs to product source
`384d45b291b02340a4a21f4cfe40efca09d666c1` / EXE `18e8237d952795cc0cc8abb369abd0d3878bc6495898e9f71d6d6d5ab6496292`;
neither its artifacts nor its acceptance are rewritten for this source change.

Existing measure-mode output is sufficient for the next InGame consumer check: `m2-execution.jsonl` retains actual
GameViewTypeChanged delivery, the InGame callback's source/line and completion, the GetGameViewRenderType result,
and SetHide calls for WorldViewControls/StagingRoom. Their hidden/visible fields are also in `m2-tree.json` and
`m3-<frame>-tree.json`. Use the actual callback's sequence interval and the following tree; a getter result or event
argument alone is insufficient. No new producer, event or measurement instrumentation was added. The required
current-EXE gates and both existing T140 variants (with and without --sv-camera), persistence and repeat remain pending.
EndGameShow, multiplayer kick/observer and debug endgame paths are not accepted by constant registration. Demand,
equalization and human Trade preparation/speech/scratch lifetime remain the separate CL32 dependency; no CL32/C8a
provider or diplomacy-state admission is implemented here.

## Q14 — T140 save/reload evidence and autosave initialization (source fix, runtime pending)

Frozen `ada34f2` / EXE `8382ad41a027107f81116d2162dd17d0d105b1b00b7d36032056ad6467d9bea2` passed
the current M1 707/707, 45/45 contexts and three P2 identities, M2 120/125, M3 and ten plain M4 turns to T140.
The manual save `a58265cc075f97a2e6dd5d256b448373fb811a0fc39e4b88d6291b965db2ca54` was published and
loaded in a fresh process and a second core generation. Both generations close successfully; all three comparison
pairs have equal observation/UI/HUD and 15 equal hash-bound journals. HUD controls differ only in CurrentTime,
without normalization. Reload full-lifecycle peak commit is 4,567,166,976 bytes, below the 8192 MiB cap.
Each LoadScreen Continue completed; its existing InfoAddictHooks.lua:52 diagnostic is retained.
Receipts under `E:/civ5-c5z-20261021/resume-20261030/la1-enums-01/m4-t140/a/` remain immutable:
`receipt.json` (plain save), `reload-receipt.json` SHA256
`cc35ad8079cebb81ad6b565dbe4503cec1c6689da22b786a2735861f57cd6250`, and the two root review receipts.

The saving run still displayed `native autosave request delivery was not enabled before load`; its SaveMenu PASS
did not qualify save UX. The source now passes explicit autosave intent to Core::load for private generations or
`--m3` plus presence of `CIV5_C5Q_SAVE` (including empty/`0`, matching the existing scenario trigger). Plain M2
does not opt in from that environment variable alone. The native enable-once-before-load guard and actual queue
polling/publication remain intact. No profile generation is fabricated and autosave policy is unchanged.

Positive `m3-save` acceptance now requires the generated exact manual name/kind and no remaining visible
save/autosave error at its final checkpoint. An automatic save or an earlier differently named save cannot satisfy
that admission. Existing `m4SelfTest` covers the actual intent and admission helpers, including rejected auto/wrong-name
receipts, missing publication, the measured autosave error and cleared-error recovery. Explicit negative-name tests
and owner-play recovery retain their existing behavior. Build and native execution of this fix and its new tests are
pending; the accepted old artifacts are not reclassified. World-camera T140/repeat, real InGame view-change consumer,
current-product primary acceptance and full C5z completion remain open. CL32 demand/trade remains separate.
