# C5z — checkpoint 30 October 2026

**Source integrated; full gameplay acceptance remains open.** Owner-requested C5z `d09de63` and CL31 `0142f77`
merges are recorded in `db2b6b5` and `9c825bf`. Independent integration review passed. On merged `9c825bf`, all
71 required lightweight commands, 13 CL31 static tests and two actual-Lua harness tests pass; 41 skips and one
expected failure remain explicit. A full build compiled 120 objects; new EXE `f6d63c18…964e6` passed the actual
cold C++ self-test, including autosave intent/manual-receipt guards and LA1 enum installation. No gamecore loaded.
Receipts: `E:/civ5-astra-resume-20261029/integration-20261030/checks/receipt.json` and
`E:/civ5-astra-resume-20261029/integration-20261030/client-build/receipt.json`.
The full auto/manual-save cycle has not run on this EXE. CL31's corrected real T143 consumer and T160/save/reload
remain unverified; prefix04 stopped at T135 at the owner's request. The default bundle remains `cl30-r1`.
The long-running goal remains paused; the following runtime results retain their original source/binary identities.

**Primary play cycle pair PASS; full C5z remains open.** The owner can enter the original MainMenu, import the
qualified Rome T128 save, continue into the world, advance through the original mandatory choices, move warrior 1758
from `[67,31]` to `[68,31]` on T129, issue the offered Fortify action with F, advance to T130, save through SaveMenu,
exit through the menu, and reload that private save in a fresh process. Two complete cycles passed; all four native
processes exited 0 and closed the core. Each move/F command has its exact positive native reply and observed state.

The first cycle used the explicit header candidate; the second selected published `cl30-r1` without a bundle override.
All native bytes and the client EXE match; full decision journals `[16,0]` match between the cycles. Product source is
`384d45b291b02340a4a21f4cfe40efca09d666c1`, EXE `18e8237d952795cc0cc8abb369abd0d3878bc6495898e9f71d6d6d5ab6496292`,
bundle manifest `d40c77abdb33af30f657ff48b43bc764c1fb93a6fe972e5bed934f8b2b435116`. Root and independent evidence review
pass. This historical proof was recorded before the source integration described above; docs checkpoint was `708aec7`.

The full-lifecycle process commit peaks are 8029/8159 MiB in each cycle, leaving 33 MiB below the unchanged 8192 cap.
The 71 current-source lightweight checks pass; 41 explicit skips and one expected failure remain visible and do not
qualify native gates. The T130/world and SaveMenu previews were viewed: no minimap texture or world city banners,
and unknown SaveMenu metadata icons remain. C6y visual coverage, universal H6 and pixel parity are not claimed.

The remaining LA1 enum gap is implemented in `ada34f2`: 21 public values through the existing installer. Independent
source review and cold native self-test pass on new EXE `8382ad41…`; root verified all build inputs and reused objects.
Its M1 707/707 and three P2 frames pass; M2 has 120/125 completed contexts and successful core close, with addins
21 executed / 19 completed out of target22. The previous primary pair is not relabeled as a run of this new EXE.

On `ada34f2/8382ad41`, plain M3 reaches H130 and M4 completes ten turns to T140, including the previously failing
T138 production command. C5b audit has 28 actions and zero path/AI failures; historical listener failures remain.
SaveMenu publishes manual save `a58265cc…`; observations before/after save match, core close succeeds, and the
full-process OS commit peak is 6940.16 MiB. **Save UX remains PARTIAL:** the final frame displays `native autosave
request delivery was not enabled before load`. Plain M3 did not enable that service before load but its SaveMenu
loop polls it. Wrapper exit0 and m4-ui PASS do not qualify this error. Receipt and visual review:
`E:/civ5-c5z-20261021/resume-20261030/la1-enums-01/m4-t140/a/root-review.json`.

The frozen EXE successfully consumes that exact save in both fresh and same-process generations through LoadScreen;
both cores close and the full-process peak is 4355.59 MiB. All three comparisons of observation/UI/HUD and 15 present
hash-bound journals match, independently checked against the actual files. HUD controls differ only in CurrentTime,
without normalization. Each LoadScreen retains one InfoAddictHooks.lua:52 listener failure. The viewed reload HUD
has T140/500BC and no red save-error banner; its plain black world is not rendering acceptance. Reload receipt:
`E:/civ5-c5z-20261021/resume-20261030/la1-enums-01/m4-t140/a/reload-root-review.json`.

Independent evidence review accepts that bounded reload result without findings. Source `d09de63` now enables
autosave delivery before load for the actual M3 save intent and requires the expected named manual receipt with no
remaining error before positive SaveMenu acceptance. An automatic save cannot satisfy it. Independent source review
and the 71 required lightweight commands pass; root checked 407 source pins and 71 log hashes. That source-only
receipt is `E:/civ5-c5z-20261021/checks-20261030-03/receipt.json`. The merged build and C++ self-tests now pass as
recorded above; the real save cycle on the new EXE remains NOT RUN.

Remaining acceptance: verify autosave initialization in the real path; C5x T140/save/fresh and same-process reload/repeat,
including its distinct plain and `--sv-camera` paths; remaining LA1 client effects and engine dependencies.
Root receipt: `E:/civ5-c5z-20261021/resume-20261030/hotkey-01/primary-pair-root-review.json`, SHA256
`eb82b134490b4618f10291b7b02338621053840b2c007e1e9fcebc88abc8b85b`. The branch's
`stand/evidence/c5z-primary-20261030.json` pins reports, saves, loaded modules and previews; interrupted/failed runs
remain preserved and are not counted as successful cycles.

# T1

**DONE — checks for the owner's launch path (Claude Code, Opus 5.5), 21 October 2026, branch codex/T1.** Decision 175:
`python -m unittest client.tools.test_play` runs 21 tests in about 1 s, with no network, native core or build. Scratch
data goes to E:\civ5-t1-20261021 and is removed after each test.

- **play.py (14 tests):** bundle choice (highest clNN by number; no SHA256SUMS = not a bundle; empty E:\civ5-bundles,
  changed file, empty/malformed SHA256SUMS and missing listed file all refuse), the client/out junction rule (create;
  a real directory stops untouched; a junction elsewhere is re-pointed and the old data stays), and `main()` with recording
  fakes for prepare, build, disk/memory/native-slot gates and the client. Covered: the order prepare → build → disk_gate('core')
  → disk_wait → memory wait → client, prepare/build/seed skipped on a prepared root, a seed only when there is no manual save
  (auto/quick saves do not count), `--memory-cap-mb` in the client environment, the `--mode measure` flags, the m4-ui
  result (PASS 0, FAIL 1, missing receipt FAIL 1), and retention (oldest own run removed, foreign entries kept).
- **Shared hooks (7 tests):** c5h_prepare in PLAY mode (OUT against the play root from any checkout; private root from
  `CIV5_PRIVATE_SAVES`), sv_gate in PLAY mode (STORAGE_ROOT, C7D/C4P, `CIV5_CLIENT_RUNS_ROOT`), c7d_fonts in PLAY mode
  (any checkout). Without PLAY the behaviour is unchanged: the civ5-c5w worktree is admitted, a non-listed checkout is refused,
  and a plain checkout sets no flags.
- **Defects fixed in play.py (5):** (1) a client/out junction to another root stopped the launch, so every new clNN
  bundle needed manual junction removal; it is now re-pointed. (2) An empty E:\civ5-bundles raised a bare `max()` error.
  (3) An empty SHA256SUMS verified 0 files and passed, and a malformed line or a file name with spaces raised an unpack
  error. (4) Retention aborted the launch on any foreign `*-20*` entry in out/core/runs; only play's own junctions into
  `ROOT
uns` are now counted and removed. (5) A missing m4-ui.json raised a traceback; it is now a FAIL with a reason.
  The shared hooks had no defects.
- **Not testable here:** the client picks the newest manual save itself (`--m4 fresh`, client/src); play.py only decides
  whether to seed.

---

# C5x

**PARTIAL — CLIENT (Claude Code, Opus 5.5), 21 October 2026, codex/C5x.** Decision 172: close M4 on cl27, cut the
remaining memory growth, LA1 client items, gates. Questions: client/spec/c5x-open-questions.md (Q1 «CL-запрос»).
Evidence: stand/evidence/c5x-memory.json. Previews: host/work/astra/20261021-c5x.

- **T138 stop — cause and fix (client).** c01 (cl27, client as merged) stopped at T138 exactly as C5w b07: Rome's
  returned CHOOSEPRODUCTION click staged `production_push 0 4 UNIT_ARCHER` and `UI.SelectCity 2655` (CONTRACT row 60, EUI
  CityView.lua:1178–1190, CL26 appends the follow-up to `choice_commands`); the client counted two commands. Now one
  production_push plus one ok `UI.SelectCity` follow-up is accepted, and the selected city's CityView is answered in place
  (c05: T138 Rome → Archer, then the second city's CityView → its production; T138 completed).
- **New stops met on the way (all client, fixed):** with the full PopupPriority table TechAwardPopup now queues at T134
  as in the original (before: nil priority, the queue call failed); its context had no draw ownership (hit-tested, not
  drawn) — splash contexts are screen-hud now and the M4 driver closes them with their original Continue/Close button.
  Inside a returned choice such a UI-only click was sent as a choice response and refused; splash close and the city-event
  row selection now run as plain callbacks (QUIRKS Q-010, declared). c02 also ended with 0xC0000005 after its stop (Q7).
- **M4 on cl27: 10/10 (c06, exe `a0d7bce3…`).** T130–T139 through the original UI with `--sv-camera`: productions (T130,
  T136, T138 Rome + the row-60 second city), diplomacy answers (T131, T133 ×2, T139), TechAwardPopup closed + research
  (T134), city event (T139). **Save at T140** through TopPanel Menu → GameMenu → SaveMenu: PASS («C5q T140 34340», c5rt
  `addf8488…`, metadata `1a2b3dbe…`). Path c01 → c06: 7, 3, 3, 3, 8, 10 turns (one client stop per run, each fixed).
- **Reload: NOT PASS.** `c5g_m4_run reload01 --scenario fresh-reload`: the fresh process's original LoadMenu selected the
  T140 checkpoint (frontend PASS), then generation 0 crashed with 0xC0000005 before m2-core.json (peak 355 MB). Same
  class as c02's crash after its stop and C5w b06 (Q7). Not analysed (budget). Same-process reload, the run without
  `--sv-camera`, the repeat of two full runs: NOT RUN.
- **Memory (same save, cl27, `--m2 --m2-resume --m3 --sv-camera`, M4 10; before c01 = C5w's client, after c05):**

  | point | private before / after | heap allocated before / after | GPU local | Lua |
  |---|---|---|---|---|
  | T128 leader 1 | 2367 / 2299 MB | 1593 / 1506 | 157 | 199 / 200 |
  | R129 | 2956 / 2524 | 2512 / 1864 | 165 | 253 / 254 |
  | H130 | 4692 / 3439 | 4165 / 2957 | 157 | 334 / 335 |
  | turn 130 | 4367 / 2989 | 3611 / 2267 | 157 | 336 / 337 |
  | turn 131 / 132 / 133 | 4600 / 4793 / 4874 → 3187 / 3147 / 3461 | 3697 / 3821 / 3957 → 2279 / 2400 / 2445 | 156 / 120 / 166 | ~250–320 |
  | turn 134 / 135 / 136 / 137 | 5192 / 5254 / 6093 / 5727 → 4387 / 3715 / 4392 / 3895 | 4123 / 4323 / 4463 / 4809 → 2573 / 2718 / 2785 / 3051 | 199 / 181 / 204 / 183 | ~195–335 |
  | turn 138 | — (c01 stopped) / 4181 | — / 3211 | 220 | 321 |

  Growth between turns (heap allocated): 171 → 126 MB/turn (c01 T130→T137 / c06 T130→T139); private 194 → 158 MB/turn.
  Peak private 7625 → 6947 MB (inside AI turns). Turn marks 4.4–6.1 → 3.0–4.4 GB. **Plateau ≤ 4 GB: NOT reached**
  (4.18 GB at T138, 4.39 at T134/T136).
- **What was cut:** per-node Grid XML copies (every node kept its whole XML subtree in `n->grid`; tree XML 218 → 115 MB,
  tree 398 → 295 MB); R129/H130 snapshots out of the report (c5g_compare reads `snapshot_path` + `snapshot_sha256`; report
  353 → 110 MB at H130); effects histories with readers slimmed at driver boundaries (old cl5_commands /
  c5j_choice_responses rows keep request/stamp/reply/outcome, full rows in client/out/c5x-full-*.jsonl; cl4_inputs keeps
  the last; c5n_resume_rows spilled; effects at T137 460 → 143 MB); streamed JSON writes (m3-ui-run, m4-ui, m2-bridges on
  every pump, m3-commands, end-of-run m2-calls/effects/lua/events: no whole-document string, same bytes — self-test).
- **Left (per turn, c05):** report +20 MB (per-step checkpoints/frames), call ledger +22, effects +16 (drain streams between
  boundaries), the rest ~60 in the heap unattributed — attribution run (CIV5_C5W_ALLOC_ATTRIBUTION=1) NOT RUN (time).
- **LA1:** PopupPriority all 70 from c7c-popup-data.json in every profile (self-test checks all); QueuePopup priority by
  `lua_tointeger`, nil → 0 (Q-003: repeat 1:1, recorded); Keys: VK_SHIFT/VK_CONTROL added — all 38 LA1 keys defined.
  Client gaps: `UI.UpdateCityScreen` (→ SerialEventCityScreenDirty), `UI.AddPopup` (→ SerialEventGameMessagePopup with the
  table), `UI.ChangeStartDiploRepeatCount` (already handled by the Set/Change stem table) — 3/7; measurement on the path
  NOT RUN (those windows are not met on T130–T140). `UI.OnHumanDemand`, `UI.DoWhatDoesAIWant/WillAIGive` → «CL-запрос» Q1;
  `UI.OnHumanOpenedTradeScreen` → analyst Q2. GameViewTypes/EndGameTypes/NetKicked not guessed.
- **Gates: NOT RUN** — c5g_check (M1 707, SV, schemas, M2, M3 → H130), C5b audit, same-exe repeat: the one native core
  was taken by the six M4 runs (each ~36–68 min). Client self-test parts run outside a prepared root: PopupPriority/Keys/
  writeJson PASS, then the known junction refusal ("writable database cannot traverse a reparse point", C5w).
- **Disk/memory waits:** 0 waits; E:\civ5-c5x-20261021 5.8 GB at the end (runs hashed into run-hashes.txt and removed;
  kept: reports, journals, previews, saves). C: untouched except git. Role 14a: no analysis artifacts read.

---

# C5w

**PARTIAL — CLIENT memory (Claude Code, Opus 5.5), 20–21 October 2026.** Decision 166: the client of C5v's M4 run grew
to 15.5 GB. Measured, split by article, fixed in three rounds, and a permanent memory cap is in the client. The ≤ 4 GB
target and a flat plateau are not reached (numbers below). Questions: client/spec/c5w-open-questions.md (5, no CL
request). Evidence: stand/evidence/c5w-memory.json. Previews: host/work/astra/20261020-c5w/b07 (29, 1917×1060).

- **Journal (new, always on):** client/out/c5w-memory.jsonl — private/commit, working set, DXGI local/non-local video
  memory every 10 s; per frame and per turn: Lua heap, GPU texture cache, frames written, UI nodes (live/retired, XML),
  the in-memory J ledgers by key, the report, heap committed/allocated, VFS caches, the strategic world. Env-gated
  `CIV5_C5W_ALLOC_ATTRIBUTION=1` adds live heap bytes per calling module (measurement only).
- **Cap (new, always on):** `CIV5_CLIENT_MEMORY_CAP_MB` (default 8192): over the cap the client stops (exit 86) with the
  reason in the journal and client/out/client-memory-gate.json; the peak and the stop are in the c5j_dev, c5g_check and
  c5g_m4_run receipts. Fired twice: b02 at 8255 MB (H130), b04 at 8602 MB (after the T130 AI turn).
- **Causes (before):** the engine drain streams copied into `effects` (+386 MB per AI turn, ~37 % of the T130 turn's
  +1055 MB), the call ledger (609 MB after the load; +117 MB per AI turn, 11 %), CL4 callback rows (+41, 4 %), Lua (+58,
  5 %), the rest of the turn unattributed (~40 %); the NT/LFH heap kept 1.2–2.9 GB committed but free; static: whole FPK
  files 472 MB, per-node XML subtree copies, R129/H130 snapshots in the report (2×124 MB). The engine is flat
  (civ5core64 ≈ 0, CvGameCore +69 MB T128→T130).
- **Fixes:** call ledger compaction at driver boundaries (completed records → exit_sequence; failures/open whole; full
  records stay in m2-execution.jsonl); drain streams and CL4 rows spilled to client/out/c5w-spill-*.jsonl; built nodes
  drop their child XML; FPK mapped read-only; Segment Heap (manifest); J::dumpTo (one buffer, same bytes); HeapCompact.
- **Before/after (same save, cl26, `--m2 --m2-resume --m3 --sv-camera`, M4 10):**

  | point | before b02 private / heap allocated | after b07 private / heap allocated | GPU local (both) | Lua |
  |---|---|---|---|---|
  | T128 leader 1 | 4061 / 2984 MB | 2389 / 1593 MB | 157 MB | 199 MB |
  | R129 | 4629 / 3983 | 2955 / 2503 | 165 | 253 |
  | H130 | 7328 / 5624 (cap stop 8255 MB next) | 4683 / 4138 | 157 | 333 |
  | turn 130 | — (b04: 7427 / 4570) | 4355 / 3605 | 157 | 335 |
  | turn 131 / 132 / 133 | — | 4576 / 4766 / 4964 | 156 / 120 / 166 | 251 / 320 / 246 |
  | turn 134 / 135 / 136 / 137 | — | 5946 / 5280 / 6056 / 5792 | 199 / 181 / 204 / 183 | 192 / 262 / 206 / 325 |

  Growth between turns: before ~1055 MB allocated per AI turn (b04 T130; C5v 2.4 GB per 10 min); after +168 MB
  allocated / +205 MB private per turn (T130→T137). Peaks after: 6.06 GB at turn marks, 7.32 GB inside AI turns, 7.59 GB
  in the end-of-run diagnostics dump. GPU local 7–222 MB, non-local 0–47 MB, flat; frames are written to disk at once
  (64 frames, PNG written by screenshot(), nothing kept).
- **Not reduced (b07, T137 turn mark, 4781 MB allocated):** report 470 (snapshots 250 kept for c5g_compare), effects 460
  (histories with readers), compacted ledger 335, UI tree 416 + retired 74, Lua 325, decoded textures ~200 + GPU cache
  192, CvGameCore ~260; per-turn +168 MB as in Q3.
- **Equality:** R129/H130 state hashes and 17–19 checkpoint observations equal between b02/b04/b05 and b07 (different
  builds, same game state); frames after R129 differ between any two runs, also b02 vs b04 before the XML change
  (TopPanel clock, as C5u). SV gate in a prepared root on the final exe `856f7b2c…`: 915/22/131 (= inherited). M1/M2
  gate, schema suites: NOT RUN.
- **M4 on the fixed client (b07):** M3 PASS, M4 8/10 (T130–T137), stop at T138 "C5b original click did not submit
  exactly one command"; the T140 save/reload/repeat (brief item 5) NOT RUN → C5x, with LA1.
- b06: BLOCKED at the T128 answer click (Ctrl/Alt/Shift held on the real keyboard, m3_input.cpp:205), then 0xC0000005 in
  the failure path (not analysed).
- Disk: E:\civ5-c5w-20261020 ≤ 3 GB during runs, 0.5 GB at the end (runs hashed into run-hashes.txt and removed; kept:
  reports, journals, previews). C: untouched. Role 14a: no analysis artifacts read.

---

# Q1

**DONE — QUIRKS.md filled in retroactively (Claude Code, Opus 5.5), 21 October 2026.** Static work: no native core,
no build, no game. Decision 168. The register [QUIRKS.md](../QUIRKS.md) now has **98 rows**. Rows Q-010…Q-098 (89) are
new and were collected from host/CONTRACT.md, client/spec (contracts, open-questions, unresolved), comments in client/src
and host/core, the 38 VP patches with `host/check_v3_patches.py`, this report and plan §8. Analysis artefacts (§9b) were not read.

- **New rows by layer:** DLL 24 / exe 58 / Lua-UI 4 / data 3.
- **Gameplay or saves affected:** yes 25 / no 52 / unknown 12.
- **Status:** repeated 26 / deviated 63. Of the deviations, 25 are deliberate, 26 are declared rules (the original is
  UNKNOWN) and 12 are INTERIM.
- **The DLL rows:** each VP patch is its own deviation row (Q-010…Q-025), so Q-008 now has per-patch detail. Q-027:
  three VP rule sets are in use — installed x86 V3 = 5 patches, the x86 check = 11, the x64 core = 21 (17 + R12 + CL9).
- **Fix candidates (no gameplay change, small/medium):** 11, listed in the QUIRKS.md summary. Q-001 and Q-098 (EUI/VP Lua
  bugs in our UI bundle), Q-037/Q-038 (exit-78 guards), Q-086 (90 s deadline), Q-081, Q-066, Q-024, Q-047, Q-048, Q-093, Q-036.
- **Fixes that need the owner** (they touch gameplay or compatibility): Q-017, Q-027, Q-044, Q-078.
- **Format check:** `python tools/quirks_check.py` checks the column set, sequential unique IDs, and that each layer,
  gameplay value and status is an allowed one. It prints the counts. `python tools/test_quirks_check.py` gives 3 OK.
- **Found while sweeping:** Q-078. The x86 host's GameEvents shim (`host/host.cpp:323–325`) exits TestAll/TestAny early
  and starts Accumulate at 0. C4l's native rule differs.
- **Limits:** contract line numbers are as of f93f38d. INTERIM rows move with each CL bundle. The per-family rule bodies in
  `client/spec/contracts/*.md` were not opened one by one, so finer declared rules may still add rows. About 250 open
  questions have no rule chosen yet; they are not quirks until a rule is picked.

---

# C5y

**PARTIAL — one-command client launch (Claude Code, Opus 5.5), 21 October 2026, branch codex/C5y.** `python
client\tools\play.py` (or `client\tools\play.cmd`) picks the highest `clNN` in E:\civ5-bundles and verifies its
SHA256SUMS (cl27: 17/17). Data goes to `E:\civ5-play\clNN`, and client/out becomes a junction to it. On the first
launch it prepares the inputs through the unchanged `c5h_prepare.py` (new hook `CIV5_PLAY_ROOT` in sv_gate,
c5h_prepare and c7d_fonts; no code copied) and builds the client. It then waits on the memory, disk and native-slot
gates and opens the original **LoadMenu → owner's save → LoadScreen → world under the original HUD** (`--m4 fresh`).
The first launch on an empty root seeds one manual save from the owner save copy through the original GameMenu →
SaveMenu (`--m4 save`). `--mode measure` runs the C5u/C5v path (`--m2 --m2-resume --m3 --sv-camera`, not run here).
The script keeps the two newest run directories (about 1.2 GB each). Details: [client/README.md](../client/README.md)
(section «Запуск одной командой»). Questions: client/spec/c5y-open-questions.md (6). Evidence:
stand/evidence/c5y-play.json.

- **cl27, owner save:** seed PASS (manual "C7d T128 34952", 393 s). Game 1 PASS: menu 45 s after the client starts,
  world 317 s. The first launch took 1067 s from the command to the world (prepare 15 s, client build 300 s, seed).
  Game 2 (same command) PASS: menu 10 s, world 322 s after the client starts. Before that it waited 47 min for the
  native slot (the C5x client c01). Nothing was terminated.
- Game 3 (after the prune and status change) PASS, play.py exit 0: menu 4 s, world 261 s after the client starts,
  after a 28 min wait for the C5x client c02. The oldest run was removed first.
- **Repeat:** the LoadMenu frames are byte-equal in all three game runs (`load-menu` f9b080a5…, `load-auto-filter` bcc58eac…). The world
  frames differ only in the TopPanel clock strip (y < 68: CurrentTime 08:26 vs 09:20). The LoadScreen frames differ only
  in the original random tip text.
- **Memory cap:** `CIV5_CLIENT_MEMORY_CAP_MB` (default 8192, `--memory-cap-mb`) is passed. The client reads it only
  after C5w (codex/C5w 0b6619d) is merged; main's client ignores it.
- **Limits (client/src, not edited — C5x):** the private-save root is built into the client (Q1), so play uses
  `E:\civ5-c7d-20261016\saves`. The window closes after the load because there is no idle play loop (Q2). Frames are
  always written (Q3). There is no save-choice argument (Q4). The flow starts at LoadMenu, not MainMenu (Q5).

---

# CL30

**PARTIAL — ENGINE (Claude Code, Opus 5.5), 21 October 2026.** Decision 171: the RG1 runner on cl27, rows 70–78 measured on
cl27 + CL29 (bundle cl30), `Player.HasReachedEra`, trade-gift at decision turns. Details: [core/README.md](core/README.md#cl30);
rows 59 and 70–79 in the single table of [CONTRACT](CONTRACT.md); evidence `stand/evidence/cl30-longgame-runner.json`.

- **RG1 runner: running on cl27** (detached, pid 19896, data `E:\civ5-cl30-20261021\regress`, probe `host/cl30_probe`
  with `CIV5_CL30_DEADLINE` so its batches outlive the session). Reconciliation runner = `regressions.py` on
  `unit-build_remove_forest`: PASS = PASS, inputs equal, 22 sha256 fields equal (6 differing: journals with the run
  directory name, memory samples). Rows passed so far: PASS 9 / FAIL 0 / NOT RUN 151 at the status (queue left 150, estimate 6.9 h). Window rule (decision 170 (c)): `<data>/UNTIL` + typical
  length from the row's own history (test 7/7 on the stand-in core).
- **Long game T130→T160: PASS** (state30-05, bundle cl30): 35 decisions, new blocking windows censused in the client form —
  T139 city event (EventChoicePopupCity) and T143 policy (SocialPolicyPopup): **0 refusals**, state equal; T160 save + fresh
  reload equal by row 47. The T139 notification click changes serialized state, so the client path's T140 is `0db5dc64…`, not
  the policy path's `a9ef66f3…`.
- **Rows admitted with measurement:** 77 (CityView: focus, avoid growth, unit purchase — one command each, 5/5), 78 (leader
  reads 24/24), the reads of 70/71/72/74/75/76 (39/39 idle, 23/23 inside the click's response; refused forms refused), 79
  confirmed for SocialPolicyPopup and TechTree; staged answers of 71/72/75/76 routed and rejected without their blocker,
  state equal. Popups of 70/71/72/75/76 and the espionage/player events NOT RUN (not met by T160; labs not run).
- **Fixes:** espionage reads require one of the owner's spies (VP PRECONDITION fatal here; QUIRKS Q-010); CL29 reads also
  inside the click's response; probe: the answer is re-chosen after the census steps, repeated state labels numbered.
- **Row 59: TechPanel 0 refusals** — `HasReachedEra` admitted for any int32 (the listener passes `#GameInfo.Eras - 1` = −1).
- **trade-gift:** PASS, result equal (same 28 turns, commands, answers and final state; reload equal); copies 24 → 1, audits 41 → 1; 2354 s → 1774 s (−220 s net of the old run's 360 s memory waits).
- **Bundle** `E:\civ5-cl30-20261021\host-out\cl30`: civ5core64 `82f9ea1b…` (build-04), everything else = cl27 by hash; 17/17
  OK. Not copied to `E:\civ5-bundles`.

---
# S2b

**DONE — CLIENT 3D preparation, the static rest of S2a (Claude Code, Opus 5.5), 20 October 2026.** G02, G03, G04 and
A07 (only its client/s2 part) from the P1 registry. They are data and checks in `client/s2/s2b.py`, with no renderer,
no stack choice and no native core. Details: [client/s2/README.md](../client/s2/README.md) (section S2b). Questions:
`client/s2/s2b-open-questions.md` (10). Evidence: `stand/evidence/s2b-summary.json`.

- **G02 — 3/3 diagnosed, 0/3 under the exact key.** An index of 46 327 installed names (loose files plus all FPK entry
  tables, names only) has no exact hit for any of the three, so each one is `skip-with-reason`. Olive: VP ships and
  imports the permuted `pil_olive_trees_diff.dds`; it is not aliased (owner/A6 question). Gibraltar H: only the Shared
  loose TerrainDef row asks for it; the packed table's row resolves `Euro_Mountain_Base_H.dds`, and which table is
  admitted is UNKNOWN. Whale breach trigger: declared by both whale FXSXML and shipped nowhere.
- **G03 — 278 candidates, 23 unresolved against C6i.** Visible plots only: 7 improvement types on 16 plots and roads on
  6 plots, with 0 ID errors. 341 `ArtDefine_Landmarks` rows are annotated (no row chosen); 269 FXSXML are closed, and
  the routes use `RoadsandRails_new.gr2` `Road_*`, `bridges.gr2` and the decals. The 23 unresolved: 18 are client-DB
  rows outside C6i (the visible farms and the mine join them, so A07 matters at T128), 2 are G02 files, and 3 are a
  **C6i index gap** (loose `.ftsxml` under `DLC/Shared/Buildings` that are installed under the exact key).
- **G04 — 2 rules with tests.** Every knowledge file names its observation generation, and generations never mix.
  X wrap = `flags & 1`, the header has no Y bit, the save decides, and a disagreement is reported. Both rules pass on
  the T128 file.
- **A07 — 5/36 closed** through the C6i catalogs. 31 rows are not cataloged, though their FXSXML are installed; the DB
  choice or a closure extension is for the lead/Astra.
- **Tests:** `client/s2/test_s2b.py` 10 OK (with rejection cases); `test_s2a.py` 10 OK. Two runs give the same hashes.
  Not run: the game, the native core, any renderer or build. Disk: about 20 MB on E: (inputs 12 MB), C: untouched apart from git files.
  Role 14a: contracts/catalogs and installed names only.

---

# LG1

**DONE — ENGINE (Claude Code, Opus 5.5), 20 October 2026.** Decision 164: when each CL28 long-game window (CONTRACT rows
70–84) first appears in the owner's game and which save measures it. Static (modded.db, VP Lua/DB rules, CL28 map, owner
state T128–T140); nothing native ran. Details and full table: [stand/longgame/README.md](../stand/longgame/README.md);
evidence `stand/evidence/lg1-window-map.json`; tool `stand/longgame/windows.py` (+ 5 tests).

- **80/80 windows with a condition, 68 with a first-turn estimate, 12 NOT REACHABLE**, 12 reachable only after T189.
  Owner T140: Classical, 14 techs, 21.4 science/turn; projection (+2 %/turn, cost ×1.57): Medieval T191 (boundary,
  T184–T203), Renaissance T243, Printing Press T257 (leading AI T216), Archaeology T323.
- **Row 76 (UN vote) NOT REACHABLE:** `NOTIFICATION_DIPLO_VOTE` is never added in VP, no building has DiplomaticVoting,
  Buildings has no DiploVoteType → VoteSources inactive; diplomatic victory goes through the League (row 70).
  **Row 75 (Maya) NOT REACHABLE** for Rome. Also without a raise site: VoteResults, BarbarianRansom, LiberateMinor,
  MinorCivEnterTerritory, MinorCivGold, CityPlotManagement.
- **Row 70 (Congress) not before T189:** founded by the first civ that met everyone and has TECH_PRINTING_PRESS
  (AllowsWorldCongress) — ~T216 (AI) / T257 (owner); R12's organic run saw none up to T189. Measure on the existing
  cl9-choice-league_* / cl5-case-league_* labs (astra-cl0 T139). Row 72 (archaeology, TECH_ARCHAEOLOGY Industrial) ~T323.
- **Order (by first appearance):** 78, 79, 80 (T128) → 77 (T129) → 73, 83 (T134) → 74 (T139) → 71, 81, 82, 84 (on demand
  from T140) → 70 (~T216) → 72 (~T323); 75, 76 not reachable.
- **Saves:** existing save/lab covers rows 70, 73, 77, 79, 80, 81, 82, 84 (8); new lab needed for 71 (combat capture: city
  at 1 HP + attack_city in r12_unit_cases.lua), 72 (archaeology lab), 74 (espionage event), 78 (unseen AI messages),
  83 (new era / own wonder) (5). Every DLL lab needs astra-cl0 T139; no natural late-game save loads (Casimir T371 fails).

---

# LA1

**DONE (static) — Claude Code, Opus 5.5, 20 October 2026.** Decision 164: the constant and enumeration tables the
original Lua of a long game reads, against who defines them — so the next chooser does not stop on a nil constant the
way TechTree stopped on `PopupPriority.InGameUtmost` at T134 (C5s Q3.3). No native core, no build. Tool
`host/lua_audit/constants.py` (+ `la1_gaps.py` hand notes, `test_constants.py`: 5 tests; with CL28's 10 OK); evidence
`stand/evidence/la1-constants-audit.json` (468 KB); handoff for C5w `host/lua_audit/la1-handoff.md`.

- **Scope and method.** CL28's input and lexer (259 Lua files, include-closed). A read is `T.K` / `T[*]` / `pairs(T)` on a
  global `T` — locals, parameters and loop variables excluded, `local PopupPriority = PopupPriority` style aliases followed
  (EUI SocialPolicyPopup/CityStateDiploPopup). Providers from source: VP `CvLuaEnums.cpp`/`CvLuaGameInfo.cpp` (registered on
  the root by `civ5core_lua_attach`, copied into every context after the client's constants, so they win), the client's
  constant builders (`ui.cpp constants()`, `environment.cpp menuConstants()`, `lua_host.cpp` additions with their profile
  conditions), globals the original Lua assigns, and the `PopupPriority` enumeration of `client/spec/c7c-popup-data.json`.
  DB-built keys checked against the owner's VP debug database (read-only, sha256 in the evidence).
- **66 tables, 934 keys read (5,281 sites):** есть 568, built from the DB 263, Lua-defined 2, nil 101 — **83 the client's**
  (67 keys of exe tables the client stands in for + 16 keys of 3 tables nobody defines), **18 nil in the original too**
  (Civ BE leftovers in DLL/DB tables, two original typos, 2 `PopupPriority` names outside the enumeration).
- **The 45 DLL tables are complete** for what the UI reads (ButtonPopupTypes 75 keys, InterfaceModeTypes, NotificationTypes
  from the DB …). ContextPtr: 16 methods, all handled.
- **Client nil, in blocking windows: 8 names in 10 windows.** `PopupPriority` — the client sets 17 of 70 values;
  `SocialPolicy` (SocialPolicyPopup, ChooseIdeology, ChoosePantheon, ChooseReligion, ChooseArchaeology), `eUtmost`
  (ChooseFreeItem), `DiploVote`, `VoteResults` (Congress), `GenericPopup` (city fate) are nil and passed to
  `UIManager:QueuePopup` — the TechTree stop again. Plus `Keys.H/VK_LEFT/VK_RIGHT` in CityView (silent compares).
  29 `PopupPriority` keys are nil in all, 21 of them in informational windows.
- **Contract mismatch found:** the surface contract converts the `QueuePopup` priority with `lua_tointeger` (nil → 0,
  C2-POPUP-02), the client uses `luaL_checknumber` (`lua_host.cpp:1267`) — the original queues nil-priority popups
  (`GreatWorkPopup`, `Priority_GreatPersonReward`) at 0, the client raises.
- **Missing tables:** `GameViewTypes` (InGame.lua:1307, every view change), `EndGameTypes` (EndGameMenu: the end of the
  game), `NetKicked` (MP). Values are exe-only — a contract request for the analyst. `Keys`: 38 keys missing (Win32
  values); `WorldView.lua:189 wParam >= Keys["0"]` raises on every key press with the Squads mod on.
- **CL28's 65 client gaps, annotated 65/65:** 21 already have a provider (CL28's `"UI.X"` literal scan missed m2_yield,
  m2_nativeui stems, the core's `CL6_PREGAME_READERS` X-macro, m2_settings); in the long game 15 client effects, 8 core
  routes, 4 to measure (no stubs: PLACE_UNIT, SaveMap, replay); 17 MP/hotseat/debug only. Blocking-window ones:
  `UI.UpdateCityScreen` (CityView), `UI.OnHumanDemand`, `UI.OnHumanOpenedTradeScreen` (leader root),
  `UI.ChangeStartDiploRepeatCount` (Congress), `UI.AddPopup`, `UI.DoWhatDoesAIWant/DoWhatWillAIGive` (DiploTrade).
- **E25, 3 ambiguous receivers:** 2 resolved (`IsWater` → Plot, `GetOriginalOwner` → City); `CanRangeStrikeAt` stays
  City *and* Unit — a real runtime alternative in Bombardment.lua, engine side.
- **Limits.** Static (reachability not claimed); exe tables without a contract (Keys, Mouse, the three missing tables): a
  key is assumed to exist because the original UI reads it, minus evident typos; the client-table parser knows three C++
  forms; the DB is the owner's 19 October cache, not the client profile's snapshot.
- Disk: E:\civ5-la1-20261020 (drafts, 43 KB); nothing written on C: except the worktree files; nothing run natively.

---
# S2a

**DONE — CLIENT 3D preparation (Claude Code, Opus 5.5), 20 October 2026.** S2 steps 1–3 of `client/spec/3d/c6i-handoff.md`
as renderer-independent data and checks; no render code, no stack choice (S1d stays open). Details:
[client/s2/README.md](../client/s2/README.md); questions: `client/s2/s2a-open-questions.md` (12); evidence
`stand/evidence/s2a-summary.json`.

- **Step 1 — world basis: YES, vectors PASS 111/111** (c6h-world 66, c6h-pick3d 31, c6i owner_anchor 3 + source_height 11),
  recomputed by `client/s2/world.py`: C6h Z-up basis, odd-row parity, 166×118 without wrap (installed EuroGiant header
  read: v12, flags 6), seven anchors within 0.0005 of C6h with loaded Z `null`. All 19 588 owner plots pick back to
  themselves. The single axis boundary is `to_renderer/from_renderer` (`native-z-up`, `y-up-rh`); S1d picks the entry.
- **Step 2 — knowledge: YES, 204 visible / 2800 hidden / 16 584 unrevealed** from the CL5 canonical T128 viewer-0 v2
  observation (`132bc203…`). It is qualified by its run record: PASS, byte-equal to the independent host, save
  `613bc25e…`. Hidden plots keep `current: null` and only the remembered owner/improvement/route. No audit/snapshot.
  Output on E: with viewer, map/save identity and observation generation.
- **Step 3 — tables and candidates: YES, 253 candidates, 3 unresolved.** IDs resolve through the client `modded.db`
  (`91a08161…`, = C6h's DB; C6i used `0e65f626…`), with 0 ID errors. The per-type tags match C6i exactly. Landmarks:
  36 client-DB rows are not in the C6i catalog, and none of them is used at T128. 99 FXSXML models / 107 candidates are
  closed through the C6i request catalogs (1696 references). Unresolved: a whale FX trigger, a pillaged olive texture
  and one TerrainDef heightmap. Art continent: explicit request, `available: false`.
- **Tests:** `client/s2/test_s2a.py` 10 tests OK, including 15 mutated expectations that must fail. `--suite c6h`/`c6i`
  and their self-tests PASS (spec unchanged). 172 later-step vectors are reported as not in scope, not as PASS.
- **Not run:** the native core, the game, any renderer or GPU work, C++ builds. Disk: about 14 MB on E:, C: untouched.
  Role 14a: contracts/vectors only.

---

# RG1

**PARTIAL — standing regression runner (Claude Code, Opus 5.5), 20 October 2026.** Roadmap §6a, stage 3: the regression
ledger becomes a standing check that outlives sessions. Details: [stand/regress/README.md](../stand/regress/README.md); dry-run
evidence `stand/evidence/rg1-dryrun-regressions.json`.

- **Runner (`stand/regress/runner.py`).** It starts detached (`Win32_Process.Create` through pythonw, like
  `launch_claude.py`, with a pid file and a log) and runs one row per probe batch. The probe's own `regressions.py` (cl8
  ledger contract) supplies the queue, its order and how each row runs. The runner gets the queue with
  `--only __rg1_queue__` and then runs each row with `--only <row>`. It waits at `host/memory_gate.py` at 4096 MB before
  each native start; the 1024 MB check inside the process is the engine's own. The ledger is written before and after
  every row. It records seconds, the runner's memory wait, the probe's own memory waits in the row window, core seconds,
  status, reason and the receipt hash.
- **Resuming.** A restart reads the ledger and continues. If the runner was killed while its probe was alive, it waits
  for that probe and records its result; there is never a second native process. If both were killed, the row is
  queued again and the interrupted attempt is kept.
- **Disk (decision 99).** The runner caps its own usage at 40 GiB including a 2 GiB row reserve; at the cap it stops
  with a reason. After each row only reports remain, and every pruned file's sha256 goes to `pruned.jsonl`.
- **Slot protocol.** While the PAUSE file exists (path in `config.json`; default `stand/regress/PAUSE`) no new row starts
  and the running one finishes. `<data>/STOP` ends the runner after the current row. Nothing is ever killed.
- **`status.py` / `report.py`.** `status.py` shows counts, whether the runner is alive, PAUSE, the current and last row,
  mean and max durations, total memory waits and a queue estimate. `report.py` writes `stand/evidence/<tag>-regressions.json`
  in the `regressions` shape of `cl26-regressions-techpanel.json`.
- **Tests: 6/6 PASS** (`stand/regress/test_runner.py` on the stand-in `fake_core.py`, no native core).
- **Dry run on the stand-in core: PASS.** 5 queued rows at 45 s each, plus cl2 excluded, started detached. The runner
  was killed during row-b while its core was alive; after the restart it waited for that core and recorded row-b FAIL
  (the planted failure). PAUSE was then held for 30 s and no row started. Runner and core were both killed during the
  dependent pair; after the restart the interrupted attempt was recorded and the pair ran again. Final result
  PASS 4 / FAIL 1 / NOT RUN 1 (cl2). Data is in `E:\civ5-rg1-20261020`, 73 KB in total.
- **Real row: NOT RUN.** Free commit was 8.7 GB at 16:35 UTC, but `host/cl26_probe/common.py` only runs from
  `C:\Dev\_Personal\_Mods\civ5-cl26`. That worktree was removed after the merge, and its storage is
  `E:\civ5-cl26-20261020`. Recreating it is outside RG1's files. The lead runs the first real batch after CL27, with
  CL27's probe and bundle (command in the README).

---

# CL28

**DONE (static) — ENGINE (Claude Code, Opus 5.5), 20 October 2026.** Decision 161: a full static list of what the
original UI of a long game (after T140) will call without an engine provider, instead of discovering one window per
session. No native core run, no build, no package (free commit ~3–4 GB; the slot belongs to C5v and CL27). Tool
`host/lua_audit/audit.py` (+ `test_audit.py`, 5 tests OK); evidence `stand/evidence/cl28-lua-api-audit.json` (865 KB);
project rows 70–84 in the single table of [CONTRACT](CONTRACT.md).

- **Scope.** Every Lua file of the 183 contexts in `client/spec/m2-contexts.json` (the InGame tree, add-ins, InfoAddict;
  the inputs of the client's `m2Ownership` table) plus the leader-screen roots outside the InGame tree (C5e:
  LeaderHeadRoot, DiscussionDialog, DiploTrade), closed over `include` (C4j winners, C7c selections, C4l all-match
  patterns such as GenericPopup's `PopupsGeneric\%w+Popup.lua`; 10 requests stay unresolved: tutorials, calendar
  overrides, `IntrigueHelper`, IGE's `RSD_Utils`). Installed game + VP mods read only; hashes equal to the C4 records
  (0 drift). **259 Lua files, 2,663 names, 19,199 call sites.**
- **Method (CL10's).** The client's Lua lexer (`client/tools/ui_catalog.py`): calls only, cached aliases
  (`local f = Game.X`), receiver hints for `pPlayer:`/`pCity:`/`Map.GetPlot():` chains, `Events/LuaEvents/GameEvents`,
  `GameInfo*`. Providers from source: VP `Method(...)` registrations (CvLua*.cpp); host/core window lists (every
  `Cl8ReadList`, the argument-checked `strcmp(type,..)/strcmp(name,..)` tests per function, cache/answer/opinion
  functions, `cl9UiNames`, the `cl9UiCall` rule names, `UI.SelectCity` installed after the wrap); core-installed
  UI/Network/Locale/PreGame names; the client's handler literals (client/src, command maps) and the exe surface
  (`m2-ui-surface*`).
- **Statuses** (in the returned mandatory choice, where popups are delivered; the leader windows use the diplomacy
  status): **есть 1,457; частично (аргументы) 26** (admitted for table IDs/player slots only); **частично (окно) 82**
  (a provider exists but the window wrapper refuses it: `cl9UiCall`, `cl9OtherNetwork`, or a list of another window);
  **нет 1,098**. Without a provider in the window: **1,206** names (engine 1,141, client 65); 1,123 of them are VP
  natives that pass in the idle state (no pending decision) — the refusals appear only inside a returned choice.
- **Window map: 80 windows** (20 blocking, 59 informational, 1 IGE editor add-in). A window is a context whose own Lua
  compares a `ButtonPopupTypes` value with the popup type (or keys `PopupLayouts`), or a leader-screen root. The VP raise
  site (file:line, function, notification case) is in the evidence; **blocking** = a raise under a notification case of
  `CvNotifications::GetEndTurnBlockingType`, or R6 diplomacy. Gaps are split into the window's own files and its
  includes. **Blocking windows: 70 names without provider in their own files, 182 more only in their includes**
  (mostly CP InfoTooltipInclude / EUI tooltip libraries and EUI_core_library's compatibility `Deal.Add*` branch).
- **Blocking windows, by own gaps:** CityView production (15: purchase/sell/focus/buy-plot mutations), leader screen
  DiscussionDialog (17 VP diplomacy getters for message states not met by T140) and LeaderHeadRoot (5), ChooseArchaeology
  (12), PuppetCityPopup city fate (7), ChooseMayaBonus (5, Maya only), LeagueOverview World Congress (5),
  EspionageChoicePopup (3), DiploVotePopup (3), TechPanel (1), EventChoicePopupCity (1). **No own gap:** TechTree,
  SocialPolicyPopup, ChooseIdeology, ChoosePantheon, ChooseReligion, ChooseFreeItem, ChooseFaithGreatPerson,
  EventChoicePopup, DiploTrade (TechTree: consistent with CL24's measured 0 refusals).
- **Informational, by own gaps:** CityStateDiploPopup 48, NotificationPanel 41, Espionage 37, VictoryProgress 32,
  Vassalage 28, Culture 24, Religion 23, Corporations 22, DeclareWarPopup 22, international trade route 20, … ;
  WonderPopup, NewEra, GoldenAge, NaturalWonder, GreatPersonReward, TechAward, GoodyHut, BarbarianCamp, TextPopup:
  0 own (only the shared tooltips).
- **Project rows 70–84** (CONTRACT): League (70), city fate (71), archaeology (72), the shared tooltip include (73),
  event choices (74), Maya (75), UN vote (76), CityView mutations (77), leader-screen branches (78), the gap-free
  blocking choosers to confirm (79), NotificationPanel (80), city-states (81), war/peace confirmations (82),
  splashes (83), player-opened overviews (84) — each with the calls it covers and the save/turn measurement that
  admits it. None is admitted.
- **Reconciliation with CL10 and rows 48–60: 1 divergence.** 241 CL10-admitted names + 71 names from rows 48–60:
  289 consistent (`есть` in the choice or leader window), 19 in their admitted argument-checked form, 3 named by row 59
  itself as not admitted (`Game.GetBuildingYieldChange/Modifier`, `Player.GetScalingNationalPopulationRequired`),
  0 absent from the loaded UI. The one divergence: row 50's `Player.GetRecommendedWorkerPlots` is an idle-state call
  (worker selection) — not in any window list, so the audit's window status is `нет` (it works idle, as row 50
  measured).
- **Limits.** Static: reachability is not claimed (conditional and startup-only sites are included); receiver hints can
  misattribute a method that two VP classes register (3 names stay `ambiguous`); the client column is literal-based
  (a handler literal is not proof of argument coverage); the "window" is assumed to be the returned mandatory choice for
  every popup — a popup delivered while idle sees all natives. Rows 70–84 are designs; their numbering follows CL27's
  61–69 and will need a merge of the single table.
- Disk: E:\civ5-cl28-20261020 69 KB (drafts, patch scripts); C 99 GB, E 368 GB free; nothing run natively.

---

# CL27

**PARTIAL — ENGINE (Claude Code, Opus 5.5), 20 October 2026.** Decision 160: C5v's engine requests, the regression queue
from unit-build_remove, the reload and repeat pair on cl26, TechPanel's last three reads. Details:
[core/README.md](core/README.md#cl27); row 59 (extended) in the single table of [CONTRACT](CONTRACT.md); evidence
`stand/evidence/cl27-regressions-reload-techpanel.json`.

- **C5v requests: 0/0** — `c5v-open-questions.md` appeared at 20:17 (Q1–Q4, client fixes and analyst questions, no
  CL-запрос); unchanged to the status. `UI.SelectCity` on the client's T138 path: not measured by the client yet (NO).
- **Regressions: PASS 11 / FAIL 0 / NOT RUN 149** (batch 1, 18:35–20:25, cl26 binaries): unit-build_remove … unit-build_well
  and unit-disembark PASS; cl5-canonical cut by the admission deadline after 37 min of memory waits. Batch 2 NOT RUN (the
  session stood still 20:44–22:40, likely a session pause). Long rows: almost all memory waits (C5v's client held ~9.8 GB commit); trade-gift's 39
  min are its 28 AI turns with per-turn evidence — proposals in the README.
- **Reload on cl26: YES** — state26-01's T140 save in a fresh process: state `4f048e3b…` (= CL25's reload of the same
  `a9ef66f3…`, row 47 rule), observation `0e361433…` = saved. Repeat pair on cl26: NOT RUN.
- **TechPanel 0 refusals: NO (row 59).** `Game.GetBuildingYieldChange/Modifier` (Buildings + Yields IDs) and
  `Player.GetScalingNationalPopulationRequired` (Buildings IDs) admitted; state27-02 census 63/63, state equal; next
  refusal `Player.HasReachedEra` (12).
- **M4 on cl27 to T140: YES** (state27-02: `a9ef66f3…` = CL24–CL26, save + fresh-process reload equal by row 47).
- **Bundle** `E:\civ5-cl27-20261020\host-out\cl27`: civ5core64 `7d65bc4d…` (build-03), everything else = cl26 by hash;
  17/17 OK. Not copied to `E:\civ5-bundles`.

# CL26

**PARTIAL — ENGINE (Claude Code, Opus 5.5), 20 October 2026.** Decision 158: regressions first, C5u's engine request,
the TechPanel remainder. Details: [core/README.md](core/README.md#cl26); rows 59 (extended) and 60 in the single table
of [CONTRACT](CONTRACT.md); evidence `stand/evidence/cl26-regressions-techpanel.json`.

- **Regressions: PASS 13 / FAIL 0 / NOT RUN 147** in two one-slot batches, each its own background command (no waiting wrapper). Batch 1
  (13:59–15:45, cl25 binaries): trade-embassy-duplicate (CL25's interrupted row) PASS, trade-gift PASS, trade-gold cut at
  the admission deadline (NOT RUN, not a failure). Batch 2 (from 17:16, final cl26 bundle): trade-gold, trade-gpt, trade-malformed, trade-t139-accept and seven unit-build rows (fort, lumbermill, mine, pasture, plantation, quarry, railroad) PASS — 11 PASS, 0 FAIL; the admission deadline (18:25) left the rest NOT RUN.
  Order: the interrupted row, then the rows not run since CL21 or earlier, then CL22–CL25 PASS rows.
- **C5u Q3 CL-запрос — `UI.SelectCity` in the returned production choice: implemented, measurement NOT RUN (row 60).**
  The core installs `UI.SelectCity` (own, non-puppet city); inside a returned-choice response it is staged and applied
  after an accepted answer as the shared `city_select` (head-selected city, city screen, native production prompt for an
  empty queue), as CL18's staged `UI.SelectUnit`; `UI.LookAtSelectionPlot` admitted in the window. The probe's T138
  production choice had no other own city with an empty queue, so the step did not run. Q2/Q4 (no request) and Q5
  (camera, analyst question) need nothing from the engine.
- **TechPanel 0 refusals: NO (row 59).** `Player/City.GetBuildingProductionNeeded` (Buildings IDs) and
  `Player.GetBuildingClassCount/Making` (BuildingClasses IDs) admitted, census 56/56, state equal; the `Locale.Lookup`
  error was the refused calls' nil results and is gone. Next reads: `Game.GetBuildingYieldChange`,
  `Game.GetBuildingYieldModifier`, `Player.GetScalingNationalPopulationRequired` (not admitted).
- **M4 on cl26 to T140: YES** (state26-01: T140 `a9ef66f3…` = CL24/CL25, save written); reload NOT RUN (run stopped by
  my 90-min background limit after the save; it had waited ~40 min for memory at start).
- **Bundle** `E:\civ5-cl26-20261020\host-out\cl26`: civ5core64 `ec212765…` (build-02), everything else = cl25 by hash.
  Not copied to `E:\civ5-bundles` (lead's step).
- Gates/disk: memory (host/memory_gate.py; 6144 builds, 4096 native starts, 1024 in-process) 535 records, 144 waits (C5u's client running; state26-01 waited ~40 min at start), lowest free commit 349 MB (a waited record); disk 765 records, 0 waits, minimum E 345.4 GB, C 99.1 GB; my E: use 11 GB (< 40). Nothing killed by me; C5u's processes and E:\civ5-bundles untouched (read only).

# CL25

**PARTIAL — ENGINE (Claude Code, Opus 5.5), 20 October 2026.** Decision 156: C5t's engine requests, the TechPanel
remainder, T140 on the final bundle with a repeat pair, regressions. Details: [core/README.md](core/README.md#cl25); rows
57 (in force), 58, 59 in the single table of [CONTRACT](CONTRACT.md); evidence `stand/evidence/cl25-moves-snapshot.json`.

- **C5t Q4 — move offers for a fortified/sleeping head: YES (row 57).** The path commands (`move_to`, `move`,
  embark/disembark) are offered and accepted for a sleeping/fortified (`ACTIVITY_SLEEP`) or alert (`ACTIVITY_SENTRY`) head,
  as VP's selection-list move (`PushMission(MOVE_TO)` clears the queue and wakes it); skip/found/build/attacks keep
  `ReadyToSelect`, heal excluded. Measured on the final bundle at T140: fortified warrior 1002 `move_to` and sleeping worker
  1628 `move` → moved, awake, fortify 0; legal query state-equal. Alert case NOT RUN (no such unit). C5t's right-click
  now takes the offer directly (Q4 at 11:26: no original Wake button exists).
- **C5t Q1 — Map reads inside a returned decision: YES (row 58).** Exactly the calls of C5t's `sv_snapshot.lua` (per-team
  reads only for a team slot, no debug form; `UI.GetHeadSelectedUnit` also in the leader window) are admitted in the
  returned mandatory choice and the leader/reply window outside responses, and declared in the operation lists. The snapshot
  inside the T130 choice and the T131 leader message: 0 refusals, 19,588 plots, state equal. The CL8 census still refuses
  every undeclared native.
- **TechPanel 0 refusals: NO (row 59).** `GetTradeBuildingModifier`, `IsWorldWonderClass` and the next two
  (`GetStartEra`, `GetNumTimesAccomplishmentCompleted`) admitted with argument checks, census 48/48; the tooltip then
  meets `GetBuildingClassMaking`, `GetBuildingClassCount`, Player/City `GetBuildingProductionNeeded` (not admitted —
  no build/measure cycle left). M4 not blocked.
- **T140 on the final bundle: YES** (state25-03: T140 `a9ef66f3…` = CL24's, save + fresh-process reload equal by row 47).
  **Repeat pair: YES** — state25-04 equals state25-03 in every compared field (final step `2a92ecb8…`).
- **Regressions: PASS 2 / FAIL 1 / NOT RUN 157** (batch from 11:30, ≥ 2.5 h before the deadline; at 12:46 the session's background limit stopped the queue wrapper and the batch with it — trade-embassy-duplicate cut mid-run and recorded FAIL, an interruption, not a product failure; trade-edit-full and trade-embassy PASS).
- **Bundle** `E:\civ5-cl25-20261020\host-out\cl25`: civ5core64 `ed4fb2a2…` (build-05), everything else = cl24 by hash
  (civ5host64 `f32a7043…` not rebuilt: the row-57 rule lives in civ5core64). Not copied to `E:\civ5-bundles` (lead's step).
- **C5t Q5** (10:54, TechTree clickable buttons at T134 on the client): client side, not an engine request; our probe on
  cl25 again reaches the TechButton click (82 clickable) — the difference stays in the client's TechTree environment.
- Gates/disk: memory 540 records, 93 waits (C5t's client running), lowest free commit 397 MB (a waited record); disk 1,246 records, 0 waits, minimum E 318.9 GB, C 100.2 GB; my E: use ≤ 16 GB; finished runs' files ≥ 1 MiB hashed into work\pruned-hashes.txt and deleted. Nothing killed; C5t's processes, worktree and `E:\civ5-bundles` untouched.

---

# C5u

**PARTIAL — IMPLEMENTER 14a (Claude Code, Opus 5.5), client track, 20 October 2026, bundles cl24 then cl25.**
- cl24: SHA256SUMS 0 failures, civ5core64 `3348ee8d…` (17/17).
- cl25: landed 13:52, SHA256SUMS 17/17, 0 failures, civ5core64 `ed4fb2a2…`; CONTRACT rows 57 (in force), 58, 59.

Decision 157: the client's T134 TechTree stop (C5t Q5), the gates C5t did not run, cl25's map moves and decision
snapshots. Questions: [c5u-open-questions.md](../client/spec/c5u-open-questions.md) (Q1–Q4); evidence
`stand/evidence/c5u-m4.json`.

- **TechTree T134 clickable: YES. The cause was the client's.**
  - Per-button census inside the T134 window (d01/d02): TechTree's own locals, read through its CloseButton handler's
    upvalues, equal the active player's reads for all 82 techs. `g_activePlayer` is the active player and science is
    enabled. 68 TechButtons carry the left click (3 available + 65 unavailable, shift-clickable).
  - `m2Ownership` did not list `techtree.xml` (nor `eventchoicepopupcity.xml`) as screen HUD, so the opened chooser
    was never drawn and `find()` rejected its clickable buttons. The bounded rejection list was filled by researched
    buttons ("no click callback"), which hid the reason. Both files are now screen-HUD owned.
  - Inside the returned choice the click needs the engine's own CL9 `Network.SendResearch` (row 55). The client now
    hands the call to it (plain submit is refused there). m4b: Optics TechButton → one `research_choice`, ok.
- **M4 8/10 on cl24 (T130–T137): TechTree at T134, production at T135 and T137.**
  - **T138 stops: CL-запрос (Q3).** EUI CityView.lua:1189 calls `UI.SelectCity` after the production click (another
    city has no order). Neither the client nor the core (cl24, cl25) provides it; C4-NATIVEUI-10 forbids a stand-in.
  - T139 city event, (7,12) Back, the T140 save, both reloads and the repeat pair: NOT RUN on the T140 path.
- **Gates (build-07, exe `1ec4a028…`, cl24): PASS.**
  - M1 707/707, self-test 0, P2 `8f206612…` ×3; SV 915/22/131 (unchanged); 7 schema suites + self-tests 14/14.
  - M2 120/125 (lost 0, add-ins 21/19); M3 2/2 decisions + 5/5 actions → H130.
  - R129 `b45766e9…`, H130 `a0c26a88…` = C5s/C5t in the gate and in d01, d02, m4a, m4b. Audit C5b 0 in all.
  - `--sv-camera` stays opt-in: the gate's M2/M3 runs take the plain path.
- **cl25 used: YES (run w25, M4 T130–T136 + idle T137; previews 34).**
  - **Map → command: YES (row 57).** The map click selects fortified warrior 1758 on (67,31) (InGame `ClickSelect` →
    `UI.LocationSelect`). The core offers 5 path commands without a wake, the right release over (67,30) submits the
    offer, outcome ok, and the unit stands on (67,30).
  - **Row 58: `stale_in_decision` removed for CL25+ bundles.** The snapshot is re-read once on entering a returned
    decision. 44 world frames, 0 stale, 29 from in-decision snapshots, 0 errors; R129/H130 unchanged, audit 0.
  - **Save at T137** (GameMenu → SaveMenu, c5rt `721c2674…`) and **reload (r25, `fresh-reload`): YES.** Fresh-process
    load (gen 0) and same-process reload (gen 1) PASS and close cleanly; owner listing equal. Save = fresh = reload on
    observation, ui and hud, hash-bound journals equal; `hud_controls` differ only in `CurrentTime` (as C5s).
  - **Repeat (w25b vs w25):** **YES.** w25 = w25b (same exe, cl25) on all 37 checkpoints, R129/H130 included; w25b repeats the map move (1758 → (67,30)) and the T137 save (save file bytes differ by the save name/time; state checkpoints equal); audit 0.
  - T138 stops on cl25 as on cl24 (Q3), so the save point is T137, not T140.
- **Camera (item 4): NOT RUN** (time). CP InGame's only camera handlers are the edge controls
  `ScrollTop/Bottom/Left/Right` (mouse enter/exit → `Events.SerialEventCameraStartMoving*/StopMoving*`). Arrow keys and
  the zoom wheel have no InGame Lua handler (exe camera). No contract gives the strategic pan/zoom response.
- **Previews** (1917×1060): host/work/astra/20261020-c5u (E:).

# CL24

**PARTIAL — ENGINE (Claude Code, Opus 5.5), 20 October 2026.** Decision 154: the client's M4 stop at T134 (C5s Q4,
EUI TechTree in the returned research choice) and the other C5s Q5 requests. Details: [core/README.md](core/README.md#cl24);
rows 54 (status), 55–56 in the single table of [CONTRACT](CONTRACT.md); evidence `stand/evidence/cl24-techtree-requests.json`.

- **TechTree at T134 on the client's path: 0 refusals.** The probe now installs EUI TechTree itself (context loaded at
  startup) and answers T134 as the client does: NotificationPanel click → `notification_activate` → `BUTTONPOPUP_CHOOSETECH`
  → TechTree's `SerialEventGameMessagePopup` handler (as delivered and with the full refresh that runs TechButtonInclude's
  `AddSmallButtonsToTechButton`) → the Construction TechButton click → `research_choice TECH_CONSTRUCTION`. Admitted window
  reads (row 55): `GetCivilizationBuilding` / `AnyoneHasWonder` only for table IDs, `GetSpecificUnitType` only for a
  unit-class string, `IsCorporationFounded`. On the final bundle (state24-04, TechTree listeners as the
  client's): the full refresh reads `GetCivilizationBuilding` 231, `GetSpecificUnitType` 182, `AnyoneHasWonder` 155 times — 0
  refusals, 82 clickable buttons, the click submits the same `research_choice`.
- **M4 through TechTree to T140: YES** (state24-02, build-01 binaries; save at T140 and fresh-process reload equal by the
  row-47 rule). T140 state `a9ef66f3…` ≠ CL23 `f60016c3…` because the client's `notification_activate` now precedes the
  T134 answer. On the final bundle (build-02) M4 was run to T135 with save/reload (state24-04) — no T140 run on it.
- **C5s requests: 9/9 admitted with measurement** (rows 55–56): requests 1, 2, 4–10; request 5's call is
  `Player.GetOthersGreatWorks` (CultureOverview.lua:1796, `DisplayOthersWorks`). T130 returned choice: client call forms
  admitted, out-of-bounds forms refused or nil, 27/27 (build-01) and 32/32 (build-02), state equal; TechPanel/CultureOverview listeners 0 refusals.
  Request 2's next reads (TechPanel unit tooltip: `GetUnitProductionNeeded`, `GetUnitUpgradeCost`) admitted for Units IDs.
  TechPanel's listener still fails further on in its building tooltip (`GetTradeBuildingModifier`,
  `IsWorldWonderClass`, not admitted). Listener-level checks of CityBannerManager, PlotHelpManager, YieldIconManager, CityView 1865, Destination and Squads
  stay with the client.
- **Probe fidelity fixes:** exe text services `Locale.Length`/`TruncateString`; GameInfo table conditions as the engine's
  SQL (case-insensitive columns, booleans 1/0); the probe's `UI.GetUnitPortraitIcon` returns the unit's portrait.
- **Questions files watched by hash** (C5s, then main's copy after its merge, and C5t's): changes at 05:17, 05:48, 05:58
  (merge), 07:01 (C5t created) without engine requests; 08:52 C5t Q4 "CL-запрос" (move offers for a fortified/sleeping
  head) — **NOT RUN**, design in row 57 (our legal list gates path commands on `ReadyToSelect`; VP's MOVE_TO wakes the unit).
- **Regressions:** **PASS 9 / FAIL 0 / NOT RUN 151** of 160 (CL23's 131 NOT RUN rows: 9 / 0 / 122; CL23's 29 PASS rows not queued). One native slot, cl24-batch-1 07:37–09:10 local (93 min, capped at 09:10); the queue started 2 h 01 min before the 09:38 deadline — later than the 2.5 h rule, because the final-bundle run state24-04 (the item-1 measurement) went first. Ledger `E:\civ5-cl24-20261020\work\final-ledger.json` (receipt host/work/cl8/cl24-batch-1/summary.json).
- **Bundle `E:\civ5-cl24-20261020\host-out\cl24`:** civ5core64 `3348ee8d…` (build-02, the only rebuilt binary); the rest =
  cl23 by hash; SHA256SUMS with bare names. build-01's package kept beside it as `cl24-build01` (civ5core64 `3c154690…`).

---

# C5t

**PARTIAL — IMPLEMENTER 14a (Claude Code, Opus 5.5), client track, 20 October 2026, bundles cl23 then cl24.**
- cl23: SHA256SUMS 0 failures, civ5core64 `bfc8c00c…`.
- cl24: landed 09:41, SHA256SUMS 0 failures, civ5core64 `3348ee8d…`, CONTRACT row 55.

Stage 3 (§6a): the client's strategic view is now the world of the live M3/M4 session, drawn under the original HUD
every turn. Questions: [c5t-open-questions.md](../client/spec/c5t-open-questions.md) (Q1–Q5); evidence
`stand/evidence/c5t-m4.json`.

- **Map in M3/M4: YES — 5 turns (T128–T133 on the M3/M4 path), 11 drawn layers.**
  - `client.exe --m2 --m2-resume --m3 --sv-camera` (declared C6c camera with `show_city_banners = true`). The client
    enters strategic view before the resume and draws the C6f scene first in every `m3-frame`, `m4-frame` and
    `c5t-map` frame.
  - The scene is rebuilt from a fresh team-knowledge snapshot after every command. Inside a returned decision, where
    Map reads are refused (CL8), the last snapshot is drawn and named `stale_in_decision`.
  - Drawn layers at L128: terrain 84, borders 76, fog 157, unknown background 74, relief 23, river 14, ordinary
    features 11, resources 8, units 6, city bases 2.
  - Snapshots per turn change with the game: units, cities, borders and fog all follow; T129 terrain draws 73 plots.
  - Six full runs measured it: dev01–dev06 on cl23, m4a and m4b on cl24.
- **Banners: 2 drawn (Rome, Cumae) of 50 CityBannerManager anchors.**
  - In strategic view the C4l branch ignores world Z. The CAMERA-04 calibration pairs the art centres and C6h world
    X/Y of plots (0,0) and (1,1) (client pairing; native B6 UNKNOWN, Q2).
  - All 50 anchors are projected every frame (Z stays unresolved and marked). The 2 that are on screen are drawn over
    their cities in every M3/M4 frame. Pixel-exact placement is not claimed.
- **Map click → command: NO (selection YES).**
  - Own-HWND messages go to the HUD hit test, then to the contexts' input handlers. CP InGame `InputHandler` runs
    `ClickSelect`, which calls `UI.LocationSelect`. The client serves only the C6f rule there (a single own unit →
    CL4 selection; other cases UNKNOWN, Q3).
  - Measured: warriors 1758 and 1002 and worker 1628 are selected by map clicks (`up_handler` InGame).
  - A right-click goes to the engine selection-list move, which takes the `move_to` offer. But the core offers no
    move for a fortified or sleeping head (Q4, CL-запрос; CL24 row 57 has the design, NOT RUN).
  - The original UnitPanel has no Wake button (433) for these heads, so no command is submitted.
- **Audit C5b: 0** in every run (dev01–dev06, m4a, m4b).
- **R129 `b45766e9…` and H130 `a0c26a88…` equal C5s** in all eight runs, on cl23 and cl24.
- **cl24 used: YES; M4 4/10.**
  - The C5s engine stop is gone: TechTree.lua:668 completes with 0 refusals.
  - The client then stops at T134: every TechButton loses its left-click in `RefreshDisplayOfSpecificTech`
    (`isClickable` false). Measured: `NO_SCIENCE` = 17 and `IsOption` false, so `g_scienceEnabled` is true (Q5).
  - T135–T140 and the T140 save/reload/repeat are NOT RUN.
  - The save at T133 goes through the original GameMenu → SaveMenu (m4b on cl24; dev01–dev06 on cl23).
- **NOT RUN:** the c5g gate on the final build (M1, SV, schemas, M2 count). M2 ≥ 120/125 is unverified for this build,
  but the M2-only path is unchanged without `--sv-camera`. Reload compare and repeat pair on cl24 are NOT RUN.
- **Previews (1917×1060):** host/work/astra/20261020-c5t (E:): dev01 (22), dev04, dev06, m4a (18), m4b (19).
- **Commits (codex/C5t, local):** 7996d89, 645e9df, 7337887, the input-handler, Wake, cl24 and probe commits, and the
  final docs commit.

# CL23

**PARTIAL — ENGINE (Claude Code, Opus 5.5), 20 October 2026.** Decision 153: the client's engine requests (C5s),
InfoAddict's last refusal, a repeat pair on the final bundle, the reply window's other shapes and the regression
remainder. Details: [core/README.md](core/README.md#cl23); rows 48 (amended), 52–53 in the single table of
[CONTRACT](CONTRACT.md); evidence `stand/evidence/cl23-repeat-turnyear.json`.

- **C5s requests: 1/10.** Q5 "CL requests" appeared at 04:12 (read 04:31, after the bundle/pair/regressions; my watcher
  matched only «CL-запрос»): request 3 is `Game.GetTurnYear` (row 52, closed); the other nine are NOT RUN with an admission
  design in row 54 — request 1 (`Player.GetCivilizationBuilding`, TechTree display) **stops the client's M4 at T134**.
- **`Game.GetTurnYear` (row 52): admitted with measurement.** InfoAddictHistoricalData's `ActivePlayerTurnStart` listener
  in the returned choice: refusal 1 → 0, its follow-on Lua error gone; 0 refusals over all seven chain contexts (R129
  frame and M4 run); T140 state unchanged `f60016c3…`.
- **Repeat pair (row 53): EQUAL.** state23-04 and state23-05, `state20.py --chains --m4 10` on the final bundle, client
  path to T140, save and fresh-process reload: no differing field; T140 `f60016c3…`, reload `d0e24a4f…`. A first attempt
  (state23-03) stopped at T132 on the turn deadline after nine in-process memory waits (free commit 384 MB) — excluded.
- **Reply window, other shapes (row 48): rule, no probe.** The speaker's entries posted inside a completing answer always
  form the window and move to the FIFO head; other entries keep their order and follow the CL8 rule after the close.
  Not observable on the owner's path (all four M4 answers have an empty FIFO before; one reply, the speaker's).
- **Regressions:** **29 PASS / 0 FAIL / 131 NOT RUN** on the final bundle (one native slot, cl23-batch-1 02:41–04:29 local, 108 min, queue started 2 h 38 min before the 05:19 deadline; 37 min of native-start memory waits): CL22's 108 unrun rows first — 29 PASS, 79 NOT RUN (budget; cl2 outside the batch); CL22's 52 PASS rows NOT RUN (budget).
- **Bundle `E:\civ5-cl23-20261020\host-out\cl23`:** civ5core64 `bfc8c00c…` (build-02, the only rebuilt binary); the rest
  cl22's by hash. Not copied to `E:\civ5-bundles` (lead's step).

---

# C5s

**PARTIAL — IMPLEMENTER 14a (Claude Code, Opus 5.5), client track, 20 October 2026, bundle cl22 (SHA256SUMS 17/17,
civ5core64 `cbdb95e9…`).** C5s wired CL22 rows 48–50 in the client. M4 now runs through the original UI from T130 to the
T134 research choice, where an engine refusal stops it. C5s also started stage 3: with the measured C6n camera, the
original CityBannerManager places and draws the Rome city banner.

- **Row 48 (reply window): YES.**
  - The answer is followed by `CL22.LeaderReplyOpened` from `civ5core_ui_drain_callbacks`.
  - Dispatch delivers the reply to the original DiscussionDialog: `[1, 0]`, "Fantastic.", BackButton visible.
  - A click on the original BackButton runs `OnBack` → `UI.RequestLeaveLeader` as a plain Lua call, with no command.
    The engine answers `LeaderReplyClosed(16, RequestLeaveLeader)` and `LeavingLeaderViewMode`, and the turn continues.
  - Measured in dev02–dev06.
- **Row 50 (exit 78): closed.** The T132 worker selection gives `GetRecommendedWorkerPlots` → a table. InGame highlights
  (66,38), the worker sleeps, and T132 ends.
- **C5b audit on cl22: 0** in all six dev runs (UnitPanel 1988 gone). Row 49 (InfoAddict) adds no audit entry; its
  next read, `Game.GetTurnYear`, is refused (CL request).
- **M4: T130 → T134 (4/10 turns answered; evidence counter 3).**
  - T130: production `UNIT_ARCHER`.
  - T131: Venice Button1 + reply window + Back.
  - T132: pathfinder and worker orders.
  - T133: Venice (14, 13) Button1 and (18, 4) TradeLogic Cancel.
  - T134: the research notification opens EUI TechTree, but its display listener stops at TechButtonInclude.lua:154
    (`Player.GetCivilizationBuilding` refused in the returned choice). No TechButton gets a click callback. This is
    engine work (client/spec/c5s-open-questions.md Q4, CL request 1).
- **Client fixes on the way** (Q3):
  - A continuation's `blocking_type` routes the chooser.
  - A returned choice gets the copied callbacks and a drawn frame before its notification is clicked.
  - `PopupPriority.InGameUtmost = 62` (c7c-popup-data) for EUI TechTree.
- **Stage 3** (Q6):
  - In the qualified static T129 resume (ban05), the C6n camera snapshot `A6-r5c-idle-1` is served as a named fixture,
    only beside the C6k MEASURED-SNAPSHOT binding.
  - C6y's SVRangeStrikeButton stop at 1009 is gone. TeamCityBanner is created (1019) and placed (1041), and the
    **Rome banner is drawn** (34 drawn banner rows, preview `ban05/m2-preview-3.png`).
  - The world itself is still black.
  - In the M3/M4 path, 47 banners are created with unresolved Z, so none is drawn. There, line 1833 (96–285 core calls)
    and the branch after 1597 (`UpdateRangeIcons`, 7–13) run.
- **CL requests: 10** (Q5). All are refusals in the returned mandatory choice. #1 blocks M4.
- **Save and reload at T133 (the last idle turn before the stop): YES, equal.**
  - dev07 saves through the original TopPanel Menu → GameMenu → SaveMenu (c5rt `6fa3349b…`, "Turn: 133 675 BC").
  - reload01: a fresh process loads it through LoadMenu, then it is reloaded in the same process. Both generations PASS,
    and the owner listing is unchanged.
  - Save point = fresh = reload on observation, ui, hud and 15/15 hash-bound journals; hud_controls differ only in
    `CurrentTime`.
  - T140 was not reached, so its save is NOT RUN.
- **Repeat dev07 = dev08: YES.**
  - All 23 checkpoints are equal, R129/H130 included, and so are the commands.
  - Live refusals PASS 4/4, and the audit is 0 in both runs.
  - The save checkpoints are equal except `CurrentTime`.
- **Gates `c5s-build-01`** (exe `ac8b5f7d…`):
  - M1 707/707, self-test 0, P2 `8f206612…` ×3, SV 915/22/131.
  - The 7 schema suites with their self-tests: 14/14 exit 0.
  - **M2 120/125** (lost 0, add-ins 21/19).
  - M3 2/2 + 5/5 → H130, audit 0.
  - R129 `b45766e9…` and H130 `a0c26a88…` equal C5r's.

# C6y measured-snapshot integration

**Accepted bounded integration; client PARTIAL, visual BLOCKED — Astra,
19 October 2026.** The actual world provider now supplies measured XYZ to
original CityBannerManager in the qualified static T129/CL20 snapshot. The
finite point reaches the hidden SVRangeStrikeButton.Anchor at line 1009;
missing projection/visibility aborts before ordinary TeamCityBanner1041.
Fresh frames and draw manifests do not show placed world city banners.
This accepts the provider/consumer connection and records its display blocker;
it does not turn the one-snapshot table into a universal terrain generator.

Product c865a80 includes accepted C5r/main 59938de. Fable's four approved
connection blocks and additional exact C6y save-root admission preserve C5r.
Ordinary integrated5: one measured point, 15 hidden refusals, unchanged
state/save, successful core close, 116 resumed contexts including recovered
GameMenu104. Standard M2 separately preserves the exact 120 accepted IDs.
M1 707/707 and three P2 hashes pass; SV retains 915/22/131. M3 reaches H130 with
2 decisions/5 actions and the same single M3-path UnitPanel1988 audit failure.
Pending observation matches public C5r; all 101 M3 height calls stay unresolved.
The full C5r raw trace is unavailable, so no complete command-list equality
is claimed. Own 13 commands, seq 6/7 anchors, native exit 2 versus wrapper 0,
and the remaining listener/display limitations are recorded explicitly.

[Full bounded acceptance](../client/spec/c6y-integration-acceptance.md) separates
component, actual dispatch, ordinary consumer, native compatibility and visual
results. Unchanged provider05 numerical evidence is reused by exact object
identity; synthetic full-map coverage is not live UI coverage. Final independent
review has no actionable findings; parent verified its 70 artifact pins.
Required 67 project checks passed on the combined product; post-merge checks
and exact tree identity are in E:/civ5-c6y-20261019/parent-acceptance-merged.
Only acceptance documentation follows the frozen product; no engine edit.

Owner decision 152: finish existing work, start no new wave. The running-process
cancellation fixture is closed with OS exit proof and FAILED_ACQUISITION;
G0 remains uncaptured. No further fixture/game session or research task starts.

---

# CL22

**PARTIAL — ENGINE (Claude Code, Opus 5.5), 19 October 2026.** Decisions 150–151: both engine stops on the client's
M4 path (C5r Q1 at T132, C5q Q1 at T133), the InfoAddict writes in the returned choice, CityBannerManager with banners and
the regression remainder. Details: [core/README.md](core/README.md#cl22); rows 48–51 in the single table of
[CONTRACT](CONTRACT.md); evidence `stand/evidence/cl22-leader-reply.json`.

- **Capability:** the C5q client path now passes T132 and T133 and reaches **T140** on the engine with the CL20 controls
  (T130 production, T131 Venice Button1, T132 Fortify/Sleep, T133 state 13 Button1 and state 4 TradeLogic Back, T134
  research, T136/T138 production, T139 city event and state 12 Back); save at T140 and fresh-process reload equal by
  the row-47 rule (state22-05, final bundle).
- **`GetSelectedUnits` (row 50):** an enumerator over the engine selection list; worker 1628 → recommended plot `66,38`
  build 0, settler 3531 → found plots `74,31 73,32 61,37`; no exit 78.
- **Leader reply (row 48): delivered, not consumed.** An answer that completes the decision and whose speaker replies
  opens a reply window; `civ5core_lua_dispatch_pending` delivers the reply (T131: state 12 "Fantastic.") to the installed
  DiscussionDialog handler; the client control is DiscussionDialog's **BackButton** (`UI.RequestLeaveLeader`), which
  closes it without a command and emits `CL8.LeavingLeaderViewMode`. Before delivery the leave and any answer refuse,
  the continuation refuses while a delivered reply is open, a second leave refuses; a caller that never delivers it
  retires it at the continuation. The window changes no game state (dump equal across it; the retired path reaches the
  same T140 state `f60016c3…`).
- **InfoAddict (row 49): admitted with measurement.** `SavePlayerDataTurnEnd`'s reads and its `Player.SetReplayDataValue`
  in the returned choice outside a transaction: 0 refusals, 80 writes = 80 replay rows (turn 130), dump +640 B, observation
  and legal commands unchanged; the state hash includes replay data (repeat pairs need the same contexts). Left:
  InfoAddictHistoricalData `Game.GetTurnYear` (1 refusal).
- **CityBannerManager 1833 / after 1597 (row 51): NOT RUN** (0/2) — C6y merged into main during CL22 (`3b722ce`) but its banner callback stops at the hidden anchor (1009) before TeamCityBanner (1041); no banners.
- **Regressions:** **52 PASS / 0 FAIL / 108 NOT RUN** on the final bundle (one native slot, cl22-batch-1 22:17–00:05 local, 108 min, queue started 3 h 03 min before the 01:21 deadline): CL21's 128 unrun rows first — 52 PASS, 76 NOT RUN (budget; cl2 outside the selected batch); CL21's 32 PASS rows NOT RUN (budget).
- **Bundle `E:\civ5-cl22-20261019\host-out\cl22`:** civ5core64 `cbdb95e9…` (build-04, the only rebuilt binary); the rest
  cl21's by hash. Not copied to `E:\civ5-bundles` (lead's step).

# C6z analytical integration

**PARTIAL — ANALYST 14a, Astra, 19 October 2026.**

Supplied pre-storage XY vertices and ordered triangles now have a public
coverage contract and executable checker. The result retains exact rounded
coefficients, area/rectangle decisions, cumulative row/column factors,
ordered barycentric samples and duplicate emissions. The unsigned Y limit
does not clip X. Geometry generation, storage normalization/material effects,
actual job order and live FPU state remain supplied conditions. Raw16 owner
generation remains 0/7.

Public corpus: 29 full synthetic results, 40 domain rejects, 16 corruption
self-tests. Independent public review found the inherited private model's
minimum-normal carry defect: 2^-126*(1-2^-24) must round ties-even to00800000.
The fixed quantization uses the IEEE subnormal step, admits its carry into
normal, and still rejects subnormal/zero-rounded nonzero results. Four signed
boundary results and two below-boundary rejects were added. Historical private
source/review receipts remain intact with a separate correction addendum;
the public contract explicitly discloses that missed boundary.

Independent review on0f3c1e3: 80 additional cases,162 triangles,8431 candidates,
1800 samples;25 extra domain rejects;16 signed rounding accepts plus10
arithmetic rejects;33 semantic corruptions;input nonmutation/alias isolation;
actual LF/CRLF standalone self-tests. Original25 literal hashes match the
previous independent oracle and four new full outputs were independently
computed. Private source proof is reused explicitly rather than claimed as
a new target execution. Public reviewer report and manifest are pinned at
E:/civ5-c6t-20261019/analysis/c6z-review.

Author dbfbc0e, isolated hook636c989, boundary fix0f3c1e3. Parent verified the
hook as exactly one suite choice and early dispatch, preserving all prior
suite code. Fresh origin/main17c3f03 was merged before the full combined run.
67/67 commands PASS:31 suites plus self-tests, unit discovery67/148/65/31,
skips3/34/2/2 and one expected failure in bench; v3 patches x86 11/x64 17
with existing whitespace warnings. Native tests were not enabled. Logs and
exact code/blob/LF pins: E:/civ5-c6z-20261019/analysis/integration and
reviewed-code-pins.json. Only acceptance prose follows the checked code.

C6y remains a separate clean implementation checkpoint89f4a9a. Its latest
independent review confirms19588 grid plus19588 cube tuples,40 refusals and
actual CL20 receipt replay with144 visible plots, exact seq1/2/3/4 and87
production-blocker reads equal2. Those data/receipt checks do not establish
hooked live UI calls or visual placement. The concrete four-block connection
patch has no present C5r block overlap but still awaits file-scope agreement;
no forced context7 PASS or camera default was added. Engine:none.

# C6x analytical integration

**PARTIAL — ANALYST 14a, Astra, 19 October 2026.**

C6x composes a supplied initial uint16 and 0..256 ordered already-covered
sample updates. Every event retains the scalar RN32 sum/product order,
lower-only alpha clamp, prior-height normalization, valid signed-i32
truncation and low16 feedback. No geometry, barycentric construction,
material, scheduling or original event sequence is inferred. The finite
profile rejects nonzero subnormal intermediates and invalid conversion;
genuine IEEE rounding to zero and up to minimum normal is explicit.
Zero signs are canonical for numeric/raw16 behavior only.

Parent independent review freshly checked 281 paired source bytes, 35 decoded
facts and 16 constant bytes. A separate integer-dyadic reference reconstructed
all 36 literal sequences and 42 domain rejects before importing the public
Fraction-based implementation. It also verified 512 additional ordered
sequences, 176 rounding boundaries and all 65536 zero-alpha roundtrips
(512 decrements, first 257 to 256). Input nonmutation, 46 additional semantic
corruptions, four LF/CRLF combinations and four file-pin corruptions pass.
The earlier independent private arithmetic review remains distinct evidence.

Author 647d7c3 plus isolated suite hook c0c2342; all five reviewed files are
pinned in verify_integration.json. Fresh origin/main ee69dc6 and local main
c698ddb were merged before the full combined checks at 52a356d.
65/65 commands PASS, 30 suites and all self-tests; unit discovery
67/148/65/31, skips3/34/2/2 and one expected failure in bench; patches x86 11
and x64 17 with existing whitespace warnings. Native tests were not enabled
by these checks. Logs: E:/civ5-c6x-20261019/analysis/integration; independent
review: analysis/parent-review. Only acceptance prose follows these checks.

This later writer can replace an H9-stage height, so a conditional H9 result
is not automatically the captured idle raster. No class selection, RNG fit,
pixel shift or measured target fitting occurred. Named owner generation stays
0/7. C6y is a separate clean-context measured-table implementation on accepted
C5q main; its own-client provider/runtime/visual checks are separate, and its
additional M2 connection scope is being coordinated with Fable. No original
game/NoCEG/native target function was executed for C6x.

---

# C5r

**PARTIAL — IMPLEMENTER 14a (Claude Code, Opus 5.5), client track, 19 October 2026, bundle cl20 (cl21 landed at 19:44,
without a leader-FIFO fix).** C5r wired CL20 rows 29 and 30 in the client and diagnosed dev06's exit 78. It repeated C5q's
save/reload and repeat on cl20 at the last reachable turn, and dry-ran the M4 controls for the states CL20's engine
passed.

- **C5b audit on cl20: 4 → 1.** The remaining entry is engine: the UnitPanel update (handler 1988) in the T130
  returned choice (CL21).
  - **Row 29 takes effect.** C5q's root install was overwritten: the client's `nativeEnvironment` re-registered the
    native-surface `Globals.IsGameCoreBusy` after the core globals were copied. Now a global the core installed
    keeps the engine binding, and NotificationPanel 1403 is gone.
  - **Row 30 takes effect.** The client's `Network` table now carries the engine's own `SendUpdateCityCitizens`.
    The R129 CityView enter submits `1 6 129 … 1174 city_update_citizens -1 -1 -` → ok, then Library at
    sequence 7. Both match CL20's probe.
- **Exit 78 (dev06, reproduced in dev01): engine.**
  - T132's original End Turn selects worker 1628. CP InGame.lua:995 `UI.CanSelectionListWork()` is now true
    (row 32), so InGame.lua:997 calls `player:GetRecommendedWorkerPlots()`.
  - The DLL then calls `GetEngineUserInterface()->GetSelectedUnits()`, which the core does not implement:
    `r1_unsupported` → `TerminateProcess(78)` (run/calls.jsonl, last line `unsupported ui.GetSelectedUnits`).
  - A settler's `GetRecommendedFoundCityPlots` uses the same path. Request: client/spec/c5r-open-questions.md Q1
    (CL21/CL22).
- **M4 on cl20: 2/10 turns (T130 → T132).**
  - T130: production notification → CityView → `UNIT_ARCHER`.
  - T131: Venice state 28 → DiscussionDialog Button1 → `diplomacy_choice 16 1`.
  - Stop at T132, at the first worker selection (exit 78). The T133 FIFO stop (C5q Q1, CL22) is behind it.
- **Save and reload at T132: YES, equal.**
  - The M3 process saves at T132 through the original TopPanel Menu → GameMenu → SaveMenu (c5rt `6c225553…`).
  - Fix on the way: one idle frame before SaveMenu. dev02's save point drew TopPanel T131.
  - reload02: a fresh process loads it through the original LoadMenu, then reloads it in the same process. Both
    generations PASS and close cleanly, and the owner listing is unchanged.
  - Save point = fresh load = same-process reload on observation, ui, hud and 15/15 hash-bound journals.
    hud_controls differ only in `CurrentTime`.
- **Repeat dev03 = dev04: YES.**
  - R129 `b45766e9…` and H130 `a0c26a88…` are equal, and equal to C5q's.
  - All 18 checkpoints, the commands, the live refusals (4/4) and the T132 save checkpoints are equal (clock only).
- **Gates `c5r-build-01`** (exe d35fc74f): M1 707/707, self-test 0, P2 `8f206612…` ×3, SV 915/22/131, the 7 schema
  suites with their self-tests, **M2 120/125**, M3 2/2 + 5/5 → H130. The gate audit is 1.
- **Dry run (6/6 states, no engine delivery; Q3):**
  - States 28 and 13: DiscussionDialog Button1 → `diplomacy_choice P 1`.
  - State 12: DiscussionDialog BackButton → `diplomacy_choice P 0`.
  - State 4: TradeLogic CancelButton (Refuse) → `diplomacy_choice P 0`.
  - Research: EUI TechTree `TechButton` → `Network.SendResearch` → `research_choice`.
  - Production: EUI CityView → `Game.CityPushOrder` → `production_push`.
  - City event: new chooser in CP EventChoicePopupCity, choice `Button` then `ConfirmButton` →
    `City.DoCityEventChoice` → `city_event_choice`.
  - A returned mandatory choice is routed by `blocking_type`.
  - Neither the research nor the city-event chooser met a real choice; both lie beyond T132.
- **cl21:** landed in E:\civ5-bundles at 19:44 (SHA256SUMS 17/17 verified), after the cl20 work. It was not used,
  and M4 to T140 is NOT RUN: CL21's README rows 35–47 contain no leader-FIFO fix (C5q Q1 is CL22) and no
  `GetSelectedUnits`, so T132/T133 would stop as on cl20. CL21 admits UnitPanel 1988 (row 45); the client audit
  on cl21 was not measured.
- Evidence `stand/evidence/c5r-m4.json`; previews (1917×1060) in `host/work/astra/20261019-c5r` (E:).

# C6w analytical integration

**PARTIAL — ANALYST 14a, Astra, 19 October 2026.**

The supplied H7 composition now connects an explicit4096-byte class buffer,
integer direct/fill polylines and explicit seeds to a complete final map and
ordered write/push/pop ledger. The finite domain covers periods up to16384,
coordinates±32768, injective rectangles with extent≤64, at most131072 inclusive
line visits, and preallocated stack capacity≥4096. Initial values, upstream
geometry, labels, periods/bounds, side0..64 and normal stable completion remain
supplied conditions. C6w can feed C6v only after those inputs are qualified.

Independent review freshly compared12 original/prepared source regions2629B,
52 instruction facts and8 endpoint conversions. New numerical checks include
28561 small and102 large closed-form line cases,4160 residue/extent cases,
256 BFS final maps,144 complete randomized compositions, exact4096 stack and
131072/131073 visit boundaries. All30 complete literal outputs and32 domain
rejects were independently reconstructed;57 additional semantic corruptions
were rejected. Actual LF/CRLF copies pass normal and12-corruption self-tests.
Earlier narrow-domain83521/512 checks are prior evidence, not new counts.

Five reviewed blobs (author d5177a0 plus isolated hook c398d32) are unchanged.
Fresh origin/main18eede4 was merged before integration.63/63 commands PASS,
29 suites and all self-tests; unit discovery67/148/65/31, skips3/34/2/2 and one
expected failure in bench;11 x86 and17 x64 patches with existing whitespace
warnings. Native checks were not enabled. Logs and independent-pin verification:
E:/civ5-c6w-20261019/analysis/integration and verify_integration.json.
Only acceptance prose changes follow the completed code checks.

The original side-provider return at H7 entry remains unqualified; two idle64
observations and original-loaded code do not prove a universal return. Owner
geometry, class production, scheduler completion, upstream FP and pre-H6 RNG
remain separate frontiers. No native game/client/engine/NoCEG execution occurred.
Generated named raw16 stays0/7. Measured-height implementation still waits for
Fable's accepted C5q main/reply3, world-provider/context7 ownership, engine:none.

# C6v analytical integration

**PARTIAL — ANALYST 14a, Astra, 19 October 2026.**

The supplied main-path composition now connects ordered placement records to
directed descriptors, tile candidate occurrences, decoded source texels and an
H8/H9 pixel ledger. Synthetic fixtures preserve repeated occurrences, flips,
clipping, class rejection, material ties and accumulation order. Transform
outputs, orientation rectangles, decoded pieces, H7 classes, arithmetic profile,
normal completion and valid capacities remain supplied conditions. Low-memory
builder equivalence, owner initialization and native generation are not claimed.

Independent review checked 15 original/prepared source spans (15,030 bytes),
90 instruction facts, five constants, all 24 literal results and 30 domain
rejections, 480 additional geometric cases, 96 rational arithmetic sequences,
22 anchor boundaries and the 255/256/257 occurrence-capacity frontier. Actual
LF/CRLF copies each reject 53 contract/corpus corruptions. The review corrected
the intake's anchor precision description and found the inherited C6j constant
hex typo: 3e70fcf1 matches its existing numeric value; 3e70f4f1 does not. Fresh
constructor/data bytes support the correction without claiming live lifetime
state. The C6j validator now checks three numeric/bit pairs; each corrupted pair
is independently rejected, while the existing 49 vectors pass in LF and CRLF.

Seven reviewed files retain their exact Git blobs: four author files from
fa0b5b373f4f389f71b4febacbbacdef12425b5d, two legacy annotations and the isolated
suite hook/consistency check. Fresh main4bf3065 (decision147, Fable quota only)
was merged before the complete run. Integration: 61/61 commands PASS, 28 suites
and all self-tests; unit discovery67/148/65/31, skips3/34/2/2 and one expected
failure in bench; patch application11 x86/17 x64 with existing whitespace warnings.
Native checks were not enabled. Logs: E:/civ5-c6v-20261019/analysis/integration.
Only acceptance prose changes follow the combined code checks.

No original game, client, engine, NoCEG or captured function was executed.
Generated named raw16 remains0/7. Separate private conditional H6 and finite H7
research is not this public contract's acceptance. Measured-height implementation
still waits for Fable's accepted C5q main/reply3, world-provider/context7 ownership,
engine:none. Fable receives public filenames; active product work is unchanged.

# C6t / C6u analytical integration

**PARTIAL — ANALYST 14a, Astra, 19 October 2026.**

C6t qualifies local clock-read order, uint32 baseline selection and conditional
forwarding of a supplied finite binary32 value. Four BINARY rules, one separately
attributed API-unit rule and one UNKNOWN boundary; 16 literal examples and 33
corruptions. Independent review covers all initialization combinations, 144
unsigned boundary pairs, 32 forwarding combinations, 16 exact widening patterns,
46 malformed inputs and actual LF/CRLF copies. The review corrected an impossible
completed-helper reachability combination. Generated float bits, live FPU control,
cadence, callback execution, lifecycle and the complete frame remain unqualified.

C6u accepts five supplied primitives: classification, directed edges, local
adjacency selection, ordered closed reciprocal cycles and explicit jitter-site
counts. Its 47 literal outcomes, 32 domain rejections and 14 corruptions pass.
An independent source review rejected the draft's clean open-chain termination;
the accepted public domain excludes terminal/open graphs. Constructor/sentinel
bytes are not assumed zero; scheduled phase completion and stable objects are
conditions, not findings. The private conditional grid replay is separate from
the public oracle and does not establish owner initialization. Transitive helper
RNG, later selection and the total pre-H6 offset remain open. Generated raw16: 0/7.

Source, public-checker and four-file continuation/hook reviews have no remaining
findings. Eight author files retain their reviewed committed bytes. Integration:
59/59 commands PASS, 27 suites plus self-tests. Unit discovery host/stand/bench/play
67/148/65/31, skipped 3/34/2/2 and one expected failure in bench. Native checks
were not enabled; the isolated checkout has no legacy host executable/DB inputs.
Patch application x86 11 / x64 17 PASS, with existing whitespace warnings.
Logs: `E:\civ5-c6t-20261019\analysis\integration`. Only acceptance prose changed
after the combined check run. No original game, native function, client, engine or
NoCEG was executed. Private read-only source investigations are separate work.

Fable receives the public filenames after the main push. The measured-height
implementer still waits for accepted C5q main, world-provider/context7 ownership
and engine:none. No active Fable worker or product file was changed.

---

# CL21

**PARTIAL — ENGINE (Claude Code, Opus 5.5), 19 October 2026.** Decision 146: the reload field, UnitPanel 1988 in the T130
returned choice, the analyst track's engine requests (C6o Q1–Q3, C6q, C6r), the chains outside M3 and the regression
remainder. Details: [core/README.md](core/README.md#cl21); rows 35–47 in the single table of [CONTRACT](CONTRACT.md);
evidence `stand/evidence/cl21-engine-requests.json`.

- **Reload field named: `CvCity::m_aiStaticCityYield[YIELD_FOOD]` of Geneva (player 55, city 1166), 2131 → 2106.** Traced
  with `CIV5_STATE_TRACE` + `save_trace.py` to `CvCity::Serialize` (CvCity.cpp:32407), the city's cached
  `getYieldRateTimes100`. The load path's post-load step (`DoGameStarted`, `ICvMap1::RecalculateLandmasses`, as the exe)
  rebuilds plot yields and refreshes the cache; the continuing game held it stale. The same step run in the continuing
  process after the save (read lab) makes the state dump **byte-equal** to the fresh-process reload (state21-03:
  `9806bfac…` both). Recorded as an expected difference with a rule (row 47), not forced byte-equal.
- **UnitPanel 1988 admitted (row 45).** Head unit 1003 in the T130 returned choice; the next read after `GetID` (2002) is
  `Game.CanHandleAction` (1044), then the portrait/stats getters; then `UI.GetUnitFlagIcon` (presentation, as CL18's
  `GetUnitPortraitIcon`). Final bundle (state21-04): 1,102 natives, 0 refused, state equal.
- **C6o Q1 (row 35)** — `UI.CanSelectionListWork/Found` = any resolvable entry of the engine selection list via
  `ICvUnit1::CanWork/CanFound`, arguments ignored; the engine list holds at most one entry (multi-entry INTERIM).
  Measured: worker 1628 true/false, settler 3531 false/true, empty false/false, same with arguments.
  **Q2 (rows 36–41)** — `IsGameCoreBusy(args)` returns no results (C6O-BUSY-01); the busy value per window measured on the
  engine: 503/503 AI-progress callbacks true, 9/9 returned choices/diplomacy and 10/10 idle turns false; the exe mapping is
  explicit INTERIM except idle (C6O-BUSY-04). **Q3 (rows 42–44)** — differences reported, nothing reordered: no pending
  dirty set (R129: 2,905 `setDirty`, 9 ScoreDirty vs 1 by C6O-DIRTY-01/02; no merge point, C6O-DIRTY-03); frame F1 is
  neither the C6q pump nor the C6r root entry (R129: 82 intermediate events precede 10 gameplay ones, 820 inverted pairs).
  Q1/Q3 closed as rows with measurements; Q2 closed as a phase map with 4 INTERIM rows.
- **Chains outside M3 (row 46, census contexts `--chains`):** CityBannerManager 1597: `Plot.GetPlotIndex` admitted, 321 refusals (state21-01) → 0 (state21-04, 331 listener calls); the 1833 `ActivePlayerTurnStart` loop and the branch after 1597 are not reachable in the probe (no city banners are created there: `g_cityBanners` is empty), so their reads are unmeasured. TechHelpInclude 677 (CP TechPanel, `SerialEventGameDataDirty`): `Player.HasTech` ×5 refused (state21-03) → 0 (state21-04, 263 natives). CultureOverview 1679: `GetSwappableGreatWriting` and the great-work reads admitted; refused 8 (state21-01) → 12 next reads (state21-03) → 0 (state21-04, 925 natives; its 1655 error is the harness GameInfo stand-in, not a refusal). InfoAddict: **not admitted** — the DataManager listener at 354 (`SerialEventEndTurnDirty`) also writes `Player.SetReplayDataValue` (80 writes at the idle resume, which change the T140 state: state21-03/04 `7e02e431…` vs CL20/state21-01 `222c7407…`), a state write in the returned choice needs a contract decision, not a read admission; 298 `GetPlayerColors` and 105 `GetRealPopulation`/`GetNumPlots` are admitted and pass, their chains then stop at `Game.GetStartTurn` and `Player.CalculateGrossGold`/`GetMilitaryMight` (refused, left for that decision). Admitted with measurement 3/4 (CityBannerManager only for 1597).
- **Regressions:** 32 PASS / 0 FAIL / 128 NOT RUN on the final bundle (one native slot, cl21-batch-1 17:09–18:56 local, within 110 minutes; queue started 3 h 02 min before the 20:11 deadline). CL20's 117 unrun rows first: 32 PASS, 0 FAIL, 85 NOT RUN (budget; cl2 missing inputs); CL20's 43 PASS rows: NOT RUN (budget).
- **Bundle `E:\civ5-cl21-20261019\host-out\cl21`:** civ5core64 `33612e8b`; civ5host64 `f32a7043…`, CvGameCore_Expansion2
  `5acc5e02…`, r1_lua, r1_sqlite, zlib1 = cl20's by hash. No gamecore relink, no VP patch.

---

# C6r / C6s analytical integration

**PARTIAL — ANALYST 14a, Astra, 19 October 2026.** No product implementation.

C6r qualifies five binary rules and two unknown boundaries for selected actions
and direct calls of an enclosing root entry. Early admission and mode selection
precede a busy-gated gameplay call, intermediate/serial and a single later gate
for the state/helper pair. The earlier unnamed queue remains distinct. Fourteen
literal projections and 22 corruptions pass. Review independently checks 6,144
branch combinations, nine mode boundaries, all fourteen result substitutions,
both EXE hashes and seven spans/3,167 bytes. The corrected wording distinguishes
state actions from calls. Consumer admission/delivery, complete frame frequency,
Lua callback execution, lifecycle and native AI busy remain outside scope.

C6s compares selected parsed T128 fields with qualified T129 idle inputs. One
ordinary FOREST-to-none difference does not change any of 20,740 derived scalar
cells. Independent framing checks cover 28 chunks/73 DEFLATE blocks and the full
inflated stream. A separate source-guided parser verifies all 19,588 plots,
57 resource quantities, 64 team rows and the complete map suffix: 299 areas,
98 landmasses, 17 continents and 148 rivers, including membership/backlinks.
This is bounded map/selected-field evidence, not a complete semantic save loader.
Area city/wonder discrepancies and the serialized hill bit are explicitly
excluded as equality gates; no reason for their differences is inferred.
Natural-wonder classification uses the captured feature catalog; the exact save
writer DLL remains unknown. The public checker reuses accepted C6p semantics:
16 literal pairs, nine input/scope rejections, 17 corruptions and LF/CRLF.
Neither this comparison nor local coast-reader findings observe H6 entry or
prove no intervening writes. Pre-H6 RNG and generated raw16 remain **0/7**.

Acceptance: **55/55 commands PASS**, 25 suites plus self-tests. Unit discovery
host/stand/bench/play 67/148/65/31, skipped 3/34/2/2 and one expected failure in bench.
Native checks were not enabled; isolated tree has no legacy host executable/DB
inputs. Patch application x86 11 / x64 17 PASS with existing whitespace warnings.
Source/checker and legacy continuation reviews have no outstanding finding.
Logs: `E:\civ5-c6r-20261019\analysis\integration`. Private next-block JVM/source
work is separate evidence, not an enlargement of this public acceptance.

The measured-height implementer still waits for accepted C5q main with the
agreed world-provider/context7 boundary and engine:none. C6t/C6u names are
protected for the next bounded analyst work; no Fable product file was changed.

# C6p / C6q analytical integration

**PARTIAL — ANALYST 14a, Astra, 19 October 2026.** Two independently reviewed
contracts and public-only checkers; no client/engine implementation in this wave.

C6p qualifies the map-cell scalar writer, initially false occupancy and the
owner's (+2,+2) padded coordinates. Independent loaded-code/getter checks and
fresh full dump hashes support all 19,588 captured T129 idle rows and 25 feature
metadata records. The derived 20,740-cell grid includes 1,152 border cells;
it is not an observed generation-entry grid. The checker covers 49 valid and
13 malformed inputs, rejects 14 contract/vector corruptions and accepts LF/CRLF.
Review additionally checks 8,064 supplied combinations and embedded-NUL rejection.
Complete indirect mutations, coast/RNG input, generated raw16 and reload remain
unproven: **0/7 generated named heights**.

C6q links checked native/Lua AI progress routes to intermediate and checked
native active-turn-start/UI-thread score routes to gameplay. Normal intermediate
swap/reentry and next-drain posts are bounded. Gameplay calls the synchronization
helper for any nonempty resulting delivery buffer, including retained-only,
then delivers only the new suffix. Twenty-four supplied examples and 25
corruptions qualify routes, drains and local cross-queue behavior. Review checks
48 original/prepared spans (4,635 bytes), registration/listener and SDK slot
links, 193 additional supplied cases and all expected-result mutations.
No wait-completion, AI-phase busy, complete record lifecycle or whole-frame
runtime acceptance follows from these static boundaries.

The C5p blanket single-queue/total-order claim is corrected in its Markdown,
JSON and schema vector. Counts remain 32 rows/32 schema vectors. New CL requests
and current interim limits are in `client/spec/c6o-open-questions.md`.

Acceptance: **51/51 commands PASS**, 23 suites plus all self-tests. Unit discovery
host/stand/bench/play: 67/148/65/31, skipped 3/34/2/2 and one expected failure in
bench. Native tests were not enabled; the isolated checkout has no legacy host
executable/DB inputs. Patch application x86 11 / x64 17 PASS with existing
whitespace warnings. Logs: `E:\civ5-c6p-20261019\analysis\integration`.
Both source commits and the narrow legacy-document integration have independent
Ship verdicts. C6r/C6s names are protected for the next bounded analyst wave;
the height implementer still waits for accepted C5q main, with no engine export.

# C6m / C6n / C6o analytical integration

**PARTIAL — ANALYST 14a, Astra, 19 October 2026.** Three independently reviewed
contracts and isolated public checkers; no client implementation in this wave.

C6m supplies nine H6 placement rules and 59 literal examples. The recovered
caller/constructor chain and both dumps qualify a 170×122 padded H6 grid from
the logical 166×118 map, including all 19,588 coordinate pairs. Its 21,924
expanded anchors imply 33,105,235 explicit shuffle draws. Incoming RNG state,
map mask/tag inputs, downstream ordering and generated raw16 remain unresolved:
**0/7 named generated heights**, no full-map generation or independent reload.
The former 31,317,395 figure survives only as a supplied 166×118-grid example.

C6n links the live idle camera object to its view/projection and world-anchor
consumer. Both preserved same-load snapshots have a 1914×1051 viewport. Fourteen
analytical projections, including seven world centres and edge/depth sentinels,
are separately checked; they are not captured native pixels. Other load/re-entry
phases, DPI, clipping/occlusion and wrap qualification remain open.

C6o specifies Work/Found as any resolvable selected-unit capability, the signed
counter busy predicate, pending-dirty replay, local three-queue priority and a
single preparation/dispatch gameplay pass. The 41 supplied examples preserve
compare-exchange(counter,1,0), including a negative supplied counter that remains
negative on dispatch. No negative runtime occurrence, concurrent admission or
AI-phase busy value is claimed. Full frame/eligibility rules remain UNKNOWN.
Engine questions are in `client/spec/c6o-open-questions.md`.

Acceptance: **47/47 commands PASS**. Unit discovery host/stand/bench/play:
67/148/65/31, skipped 3/34/2/2, one expected failure in bench. Native tests were
not enabled; the isolated checkout has no legacy host executable/DB inputs.
Patch application x86 11 / x64 17 PASS (existing whitespace warnings retained).
All 21 vector suites and self-tests PASS; new corruptions rejected: C6m 10,
C6n 15, C6o 16. Independent reviewers checked semantic replay, source identity,
LF/CRLF portability and the padded-grid call chain. Findings in RNG prose,
source pins and scheduler CAS semantics were corrected and re-reviewed.
Logs: `E:\civ5-c6n-20261019\analysis\integration`; review receipts:
`E:\civ5-c6n-20261019\pipeline` and `E:\civ5-c6o-20261019\pipeline`.

No game, engine, replacement client or NoCEG execution. Private code/addresses,
dumps and analysis projects remain outside git. Height implementation still
waits for accepted main after C5q, in the Fable-agreed world-provider/context-7
scope. It needs no new engine export and cannot use idle camera values as
generic defaults. New analytical worktrees C6p/C6q are protected before use.

# C6l intake

**PARTIAL — ANALYST 14a, Astra, 19 October 2026.** Took ownership of the analytical
track under decision 145. The supplied research input opens the former H6 target
boundary; its behavior remains UNKNOWN. Replayed C6k extraction against both
hashed source dumps: all 19,588 raw16 and XYZ entries match the existing table.
Added the previously absent `c6k` acceptance suite; 18 suites and all corresponding
self-tests PASS, including 12 corrupted C6k tables rejected. These checks qualify
the measured snapshot, not generation, another map state or original-game UI.
No game/client/engine execution or downloads in this intake. Public results and
implementer instructions: `client/spec/c6l-intake.md`, `c6k-height-handoff.md`.
Private provenance/check logs: `E:\civ5-c6l-20261019\analysis`. The absent camera
and queue reports are explicitly recorded as not delivered. The implementation
brief is ready but no implementer has been launched into C5q's active files.

Integration acceptance: 41 commands PASS. Unit discovery: host 67 (3 skipped),
stand 148 (34 skipped), bench 65 (2 skipped, 1 expected failure), play 31
(2 skipped); native tests were not enabled and the isolated checkout has no
legacy host inputs. Patch apply checks: x86 11 / x64 17. All 18 vector suites
and their self-tests pass. Independent C6l review found no actionable issue;
five additional corrupted inputs were rejected. Logs:
`E:\civ5-c6l-20261019\analysis\integration`, review:
`E:\civ5-c6n-20261019\pipeline\c6l-review.md`.
Fable acknowledged the handoff and checker ownership in the shared reply;
the measured-height implementation starts from accepted main after C5q,
with the world-provider/context-7 files reserved for it.

---

# CL20

**PARTIAL — ENGINE (Claude Code, Opus 5.5), 19 October 2026.** The cl19 engine refusals on the M3 path admitted with
measured effects, and M4 played on the engine from H130 to T140 through the contract controls, saved and reloaded.
Details: [core/README.md](core/README.md#cl20); rows 29–34 and `city_update_citizens` in [CONTRACT](CONTRACT.md);
evidence `stand/evidence/cl20-m3-m4.json`.

- **M3 engine refusals 5/5 (a–e) plus UnitPanel 2002.** (a) `IsGameCoreBusy` = engine predicate (`civ5core_ui_core_busy`,
  `civ5core_lua_install_core_busy`): true in every AI-progress frame (44 at T128→T129, 45 at T129→T130), NotificationPanel's
  update returns at 1394 → 0 refusals (C5o's client: 1 per end turn at 1403). (b) `city_update_citizens CITY -1 -1 -`
  (`ResponseUpdateCityCitizens`), installed as `Network.SendUpdateCityCitizens`: at the R129 CityView enter (after the CL6
  transition up, before the Library response) `1 6 129 … 1174 city_update_citizens` ok, 0 changed bytes; the Library
  choice unchanged (18 buttons, `production_push 1 4 BUILDING_LIBRARY` ok, now sequence 7). (c) `Unit.IsDead`/`GetID`:
  UnitMemberOverlay `OnDimEvent` on the 1,805 R129 dim events reaches `IsDead` 1,796× with 0 refused (cl19: 1,022).
  (d) `UI.CanSelectionListWork/Found` (Units.WorkRate/Found of the selected unit): read by the `UnitSelectionCleared`
  listener at T129 (false/false), worker 1628 true/false, settler 3531 false/true. (e) `Deal.ClearItems` in non-trade
  leader states: admitted at states 28, 13, 12, state hash equal before/after. Whole M3 path: 0 refusals, every raw pair
  0 bytes, H130.
- **M4 10/10** (T130 → T140): 10 decisions answered by contract rows (production ×4, research, city event, state 28
  Button1, state 13 Sorry, state 4 Back, state 12 Back), two units without Fortify slept; no state without a row.
- **Save YES** at T140 (private v2, hash-bound). **Reload in a fresh process: observation equal; state hash NOT equal** —
  one int32 in the players section (2131 → 2106, offset 47,146,803), not identified.
- **Repeat equal YES** (state20-03 dev core vs state20-04 packaged bundle: deliveries, refusals, commands, M4 decisions,
  saved state `222c7407…`, reload state, final step).
- **Unchanged client `cl20-m3-01`** (C5o's sources from this worktree, final bundle, P2 3834x2120, exit 2, 1,062 s): T128 2/2, notification, Library, T129 idle, fortify ×3 with CycleLeft, End Turn → **H130**; then BLOCKED on the C5b audit with 4 entries. Three are client wiring of the CL20 rows: NotificationPanel 1403 ×2 (the client keeps its own constant `IsGameCoreBusy` instead of installing `civ5core_lua_install_core_busy` before its contexts) and CityView 2731 (`Network.SendUpdateCityCitizens`: the client's "provider unavailable" function replaces the engine binding). One is engine: the UnitPanel update (handler 1988) in the T130 returned choice is still refused (CL8 window) after line 2002 — the next read is not named in the client diagnostic; CL21/C5q.
- Regressions on the final bundle: **43 PASS / 0 FAIL / 117 NOT RUN** (one native slot; cl20-batch-1 12:48–14:37 local, within 110 minutes, queue started 2 h 48 min before the deadline; cl20-batch-2/2b re-ran cl9-readbacks). CL19's 111 unrun rows first: 43 PASS, 0 FAIL, 68 NOT RUN (budget; cl2 missing inputs); CL19's 49 PASS rows: 49 NOT RUN (budget). cl9-readbacks first FAILed on two stale expectations of its own body (`host/cl9_probe/readbacks.py`): its inventory of UI functions that must refuse in the returned choice did not know CL19's `GetSelectedUnitID` or CL20's `GetInterfaceMode`/`CanSelectionList*` admissions, and it expected every `Network` function to refuse outside a choice transaction, which row 30 deliberately changes for `SendUpdateCityCitizens` (it refused on its missing city ID, nothing executed). Both lists updated as CL18 updated the same list; PASS in batch 2b. Memory: 1,090 gate records, 32 waits (all `cl3-load-caller-dlls` inside regression rows, each retried after 60 s), minimum free commit 1,660 MB (in-process gate, minimum 1024). Disk: 1,921 records, 0 waits, minimum E 364.9 GB, C 104.3 GB.
- Bundle `E:\civ5-cl20-20261019\host-out\cl20`: civ5core64 `f0ff9ffa…`, civ5host64 `f32a7043…` (rebuilt: `host/actions.h`),
  CvGameCore_Expansion2 `5acc5e02…`, r1_lua `6811db72…` and the rest CL19's by hash. No gamecore relink, no VP patch.
- Not admitted (outside the M3 path, contexts not loaded by the probe, chains unmeasured): CityBannerManager 1597/1833,
  InfoAddict (DataManager 354, Lib 298, FactBook 105), TechHelpInclude 677, CultureOverview 1679 — still refused by the
  returned-choice read lists (README CL16 "Choice-window reads"). `UI.GetInterfaceMode` (InGame 926, Bombardment 267) is
  admitted in the returned choice; those two listener chains were not run by the probe (NOT RUN).

---

# C5q

**PARTIAL — IMPLEMENTER 14a (Claude Code, Opus 5.5), client track, 19 October 2026, bundle cl19 (cl20 had not landed
by the status time).** M4 continued from C5o's T133 through the original UI. Save and reload were run at the last
reached turn, and repeat equality was measured on the final build.

- **M4: 3/10 turns on cl19 (T130 → T133).** T130 production `UNIT_ARCHER` (first CityView item); T131 Venice state 28
  DiscussionDialog Button1 → `diplomacy_choice 16 1`; T132 pathfinder Fortify, worker Sleep; then the T133 End Turn.
  - **First state without a dispatchable control:** T133, player 14, state 13 (`BLANK_DISCUSSION_MEAN_HUMAN`,
    "not get too close with Venice"). The contract control exists: CONTRACT R11, DiscussionDialog Button1 "Sorry",
    `OnButton1` → `OnBack(true)` → `diplomacy_choice 14 1`. The client maps it as of build 89444f63.
  - **Why it stops:** the engine refuses to dispatch the leader message ("queued leader event is not the current
    pending decision", host/core/lua_bridge_pending.cpp:371), so the dialog never opens and no command is staged.
  - **Measured cause:** Venice's reply to the T131 answer ("Fantastic.", `TXT_KEY_GENERIC_HUMAN_RESPONSE_PLEASED_6`)
    calls `GameplayDiplomacyAILeaderMessage` inside `civ5core_lua_pending_response`. The CL8 FIFO keeps that reply, and
    no later pending dispatch consumes it. Engine, CL20 request (Q1 in `client/spec/c5q-open-questions.md`).
  - **Also added:** a research chooser (End Turn → notification → first researchable EUI TechTree `TechButton` →
    `research_choice`). It was not exercised: no research choice came up before the stop.
- **Save and reload at T133 (deliverable 2): YES, equal.** The M3 process at T133 human_active saves through the
  original TopPanel Menu → GameMenu Save → SaveMenu NameBox + Return ("C5q T133 25984", private c5rt `840dfdd…` on E:).
  - A fresh process loads it through the original LoadMenu (generation 0), then reloads it through LoadMenu again in the
    same process (generation 1, new `fresh-reload` scenario). Both generations PASS and close cleanly.
  - Save point = fresh load = same-process reload on observation, ui, hud and every hash-bound journal; hud_controls
    differ only in `CurrentTime`. The owner Saves/ModdedSaves listing is unchanged.
  - Fix on the way: the M3 process must record the HUD view metadata before SaveMenu (dev03 refused "saving requires
    initialized private view metadata").
- **Repeat (deliverable 3): YES.** dev04 = dev05 (build 2fe642cd, M3 + M4 to T133 + save).
  - R129 `b45766e9…` and H130 `a0c26a88…` state hashes are equal, and equal to C5o's.
  - All 19 later checkpoints, through T133, are equal; commands are equal; live refusals stale / wrong_speaker /
    duplicate / escape 4/4 in both runs; the T133 save checkpoints are equal (clock only).
  - calls.jsonl differs only in localization lines, as in C5o.
- **Gates on the final build (2fe642cd, cl19, `c5q-build-01`):** M1 707/707, self-test 0, P2 `8f206612…` ×3, SV
  915/22/131, M2 119/125 (InGame `UI.CanSelectionListWork`, C5o Q11), M3 2/2 + 5/5 → H130. The 7 gate schema suites
  pass with their self-tests, and all suites pass 36/36 (default + 17, each with self-test).
  C7d accept PASS (3 generations) and fresh PASS (1), owner listing unchanged.
- **C5b audit: cl19 4 → cl20 4.** On cl19: NotificationPanel 1403 ×2, UnitPanel 2002, SendUpdateCityCitizens, all engine.
  cl20 landed at 15:16 (SHA256SUMS 17/17).
  - Gates with the unchanged client rebuilt on cl20 (exe a4622e08, `c5q-build-02`): M1 707/707, self-test 0, P2 ×3,
    SV 915/22/131, **M2 120/125** (InGame back through row 32), M3 2/2 + 5/5 → H130.
  - The audit is still 4, as CL20's README measured: NotificationPanel 1403 ×2 and SendUpdateCityCitizens are client
    wiring of rows 29/30; the fourth is a UnitPanel update refused in the returned choice (engine, CL21).
  - Row 29 wiring (`civ5core_lua_install_core_busy` before the contexts, exe 15899689, c12f2de): dev06 still shows
    1403 ×2, so the install did not take effect (not diagnosed).
  - dev06 (cl20, M4 10) **exited 78 during T132** after T130 production and T131 Button1. Not diagnosed: it is not
    known whether the busy change or cl20 causes it, because the unchanged client was not run through M4 on cl20.
  - Row 30 (do not shadow the engine's `Network.SendUpdateCityCitizens`): not done. Deliverables 1–3 were not re-run
    on cl20.
- Evidence `stand/evidence/c5q-m4.json`; previews (1917×1060) in `host/work/astra/20261019-c5q` (E:).

# C5o

**PARTIAL — IMPLEMENTER 14a (Claude Code, Opus 5.5), client track, 19 October 2026, runs 1 (cl18) and 2
(cl18 + cl19).** One M3 turn through the original UI on both bundles: client-owned failures fixed, and every
remaining failure attributed to its window, line and owner. H08 judged by the C4v rule, and M4 begun.

- **C5b audit per bundle: cl18 59 → 58, cl19 58 → 4** (gate build-13, exe `85cd6ef7`, core `802c7421`).
  Client-owned fixes: (run 1) the Lua-fired `SerialEventExitCityScreen` now runs inside the Library response
  (CityView.lua:2766); (run 2) the client's dispatcher follows CL19's table whenever the core exports
  `civ5core_ui_enable_c5p_stream`. Under that table the stream is enabled at load, one native frame is drain →
  [idle: cycle frame, drain] → `civ5core_ui_flush_dirty`, the direct rows 7/11/16/21–25 are delivered, and the
  AI-progress callback only draws, because row 22 is the only producer of AIProcessingStarted/Ended. The 4
  that remain are engine-owned: 2 × NotificationPanel.lua:1403 in the first AI frame of each end turn (the update
  is armed by ActivePlayerTurnEnd, and the original returns at `IsGameCoreBusy()` before any read; CL20: the busy
  predicate inside AI-progress callbacks); 1 × UnitPanel.lua:2002 `unit:GetID()` in the T130 returned choice
  (CL20 admission); and 1 × `Network.SendUpdateCityCitizens` (CL20 command; the DLL reallocates citizens, so a
  no-op would not be legitimate). UnitPanel.lua:486 is gone on cl19 (CL19 admission). Outside the five audited
  panels: UnitMemberOverlay.lua:568 `unit:IsDead()` ×1022 (R129; CL20), CityBannerManager.lua:1597 ×138 on
  the now-delivered `SpecificCityInfoDirty` rows, and InfoAddict reads, all refused in the returned choice.
- **Gates.** cl18 build-06: M1 707/707, self-test 0, P2 `8f206612…` ×3, SV 915/22/131, M2 120/125, suites 32/32,
  M3 2/2 + 5/5 → H130, refusals 4/4, repeat equal, C7d PASS. cl19 build-13: M1 707/707, self-test 0, P2
  `8f206612…` ×3, SV 915/22/131, suites 34/34 (17 incl. `a6`), M3 2/2 + 5/5 → H130, **M2 119/125**: InGame
  is lost because CL19 row 16 now delivers `UnitSelectionCleared`, and InGame's `OnUnitSelectionCleared`
  calls `UI.CanSelectionListWork`, which has no provider in any contract (C4-NATIVEUI-10; request CL20/analyst).
  Frames on cl19 differ from cl18 where the deliveries refresh state: Rome's production shows the Library in the
  city list, plus the unit badges and the civ ribbon.
- **H08 by rule (run 1, scale-1 1914×1051, 1x UITextures.fpk pages).** label extent PASS, 28/28 top-panel
  rects PASS, five counters ±2 px PASS; Turn/Date ink 1 px off at one edge (unchanged, to keep P2); clock NOT
  SYNCHRONIZED by rule (03:24 vs 23:54).
- **M4.** From H130 the policy is: End Turn names the next item, a presented unit fortifies, production takes the
  first original CityView item, and a returned diplomacy is answered with the control the contract names
  (state 12 Back, 4 Cancel, 28 Button1 per R6 `WORK_WITH_US_RESPONSE`). T130 UNIT_ARCHER → T131; T131 End Turn
  → Venice state 28 answered `diplomacy_choice 16 1` → T132 (worker: original Sleep, `sleep`) → T133: **3/10 at the
  deadline** (build-14 dev10, still in the T133 End Turn). No unanswerable state was reached in dev10 (dev09 had stopped at the T132
  worker before Sleep was added). Save/reload NOT RUN.
- Evidence `stand/evidence/c5o-m3.json`; questions `client/spec/c5o-open-questions.md` (Q1, Q4, Q6, Q10, Q11).

# A6 r5

**Run 5c PARTIAL — ANALYST 14a, 19 October 2026.** Native Computer Use and D3D11
attachment worked. RenderDoc ref-all OFF did not prevent load crashes: wrapper
route exited `0xE06D7363`, direct x86 fallback `0xC0000005`. Two crash dialogs
were closed with their own OK buttons; all related processes ended. The prior
run-5b game was already absent and its exit code remains unknown.

- The authorized unhooked fallback completed France Back / Venice REFUSE and
  reached T129 / 775 BC with Rome visible. Two full-memory D1 dumps and one
  PrintWindow PNG were obtained; raw data and module bases stay private on E:.
  No dump analysis beyond module listing. F10 strategic/3D round trip followed,
  then Yes to the explicit exit-without-saving dialog; game exit code 0.
- Zero GPU captures, 0/7 measured heights, 0 raster samples, no camera/banner/SV
  capture or repeat. B6, C1–C5 and Part A NOT RUN after the final allowed crash.
  No further restart, workaround, replay or device probe. Prior r3 BC1 reused.
- [Report](../client/spec/r5-a6-world-measurements.md), matching JSON and
  [C5o/C6k/CL19+ handoff](../client/spec/r5-a6-handoff.md) replaced in place;
  C6h/C6j addenda and this section replace their run-5/5b text. Earlier rules
  remain unchanged. Decision 130 and C5p queue-drain UNKNOWN remain in force.
- All 17 suites and self-tests PASS; 5,285 inherited vectors. `a6` rejects 23
  corrupt reports, validates two D1 artifact identities and preserves null Z.
  Zero measured vectors, no native world conformance or context completion;
  requested measured-vector replacement has no qualifying source yet.
- Post-exit audit: 63 saves; two game-written automatic saves changed, no new
  or deleted saves. Reference save and protected INI/launcher/wrapper hashes
  unchanged. Nothing restored. Crash Logs inspected only by names/sizes/times.
- Six 60-second memory-gate waits preceded D1-1; all launch/dump/disk gates
  subsequently passed. No external-input pause, firewall prompt or helper
  listener. qrenderdoc debug remains false; helpers outside the game hook.
  ChatGPT/concurrent client/probe processes and other windows left untouched.
- Start 22:49:30 UTC on 18 October / 01:49:30 Moscow on 19 October; deadline
  03:19:30 UTC. Authorized fallback exhausted, not budget exhaustion. All run
  data stays on E:, below 40 GB. No pixels, textures, shaders, dump contents or
  addresses enter git. Prior r4 status remains preserved.

Local commits on codex/A6-r2 only; no push/merge.

---

# C4v

**DONE (analyst; 2 rows UNKNOWN with static boundaries) — ANALYST 14a (Claude Code, Opus 5.5), client track, area
text layout and fonts (C4u H08), 19 October 2026.** No code in client/src or host/**; contracts, vectors and handoff only.

- **Source.** CivilizationV_DX11.exe sha256 `5676bbd768f03f5a3b35bacbd9bddb1aa2e1610ed7bf47da14edc15d685c27bf`
  (read-only); lua51_Win32.dll sha256 `f58ceffeb317e42b7691d823b0db4da63da0b988d2b381ccec9c3c18a58c0e35` (read-only).
  Ghidra 11.0.3 headless: C5p's fully analysed project (same exe hash) copied to `E:/civ5-c4v-20261019/analysis/c4v`;
  5 script batches on it plus one small read-only import of the Lua DLL. Every JVM start passed the memory/disk gate
  (free commit ≥ 6144 MB, free physical ≥ 7200 MB, C: ≥ 30 GB, E: ≥ 100 GB; -Xmx3G/2G; 6/6 admitted, 0 refused).
  No downloads. Game not launched, nothing patched, no CEG/DRM path followed (0 protected stubs hit). E: use 317 MB.
- **Method.** Anchor strings of the font loader ('No font padding specified', 'ascadj', '.kern') → loader, glyph record,
  texture/style loaders, line-step accessor (asm checked for the FPU control word), literal width routine. DATA through
  the hashed Corpus (six TwCenMT ggxml; 60 1x pages in UITextures.fpk via fpk_probe; 60 x2, 60 x3), EUI TopPanel via
  c5j_source (hashes = frozen M2 profile), owner EUI option DB read immutable. Top-panel rects from C4-QSTACK-03..05
  (self-check: reproduces C4q's 1917 scenario exactly), then checked against A5 r6-load2-early-1 pixels.
- **Results.** `client/spec/c4v-text.md/.json`, `contracts/C4-TEXT.md`: 17 rows, BINARY 7 / DATA 6 / CORPUS 2 /
  UNKNOWN 2; 25 vectors; suite `--suite c4v` PASS and self-test 7/7 corrupted documents rejected; all 15 inherited
  suites and self-tests PASS unchanged. Key facts: loader fields and defaults; float advance, padded quad/UV, space
  without padding; line step `trunc((asc+desc)×1.2f)` chop (client formula exact for 0..199); no kerning; ≤3 baked
  style layers; ASCII + Latin-1 only; proportional digits; scale-1 pages = UITextures.fpk; FHD top-panel bounds match
  A5 (Turn/Date/clock exact); clock = EUI `%H:%M`, local time, per update tick, width 37..40 shifts the right cluster.
- **P2.** Rows that move M1 P2 `8f206612…`: 0.
- **Limits / UNKNOWN.** ReduceOnTruncate, the system-font/IME provider and the U+00A0 padded quad; native bounds of
  top-panel images/icons (A5 is a transient R1 frame). See `client/spec/c4v-open-questions.md`.

---

# CL19

**PARTIAL — ENGINE (Claude Code, Opus 5.5), 19 October 2026, branch codex/CL19 from 5effd97.** The final bundle is
`E:\civ5-cl19-20261019\host-out\cl19`: civ5core64 `802c7421`. civ5host64 `aad40cd3`, CvGameCore_Expansion2 `5acc5e02`,
r1_lua `6811db72`, r1_sqlite and zlib1 are CL18's, by hash. No VP patch, no gamecore relink, host.cpp unchanged.

- **One resume table** (host/CONTRACT.md top), CL18's interim rows re-stated against C5p (exe not opened here):
  32 rows **BINARY 14 / CORRECTED 12 / INTERIM 6**; the 37-bit dirty table 28 BINARY / 9 CORRECTED. Corrected: the
  flush order 31,18,21,22,19,8,11,13,24,32,33,34,35,36 (not first-set order); ScoreDirty inside setDirty for true and
  false; CityInfo immediate, suppressing CityScreen; turn-change drop; InterfaceModeChanged only on a change (second
  queue); UI.SelectUnit posts no UnitSelectionChanged and forwards to CvGame::selectUnit; updateCityScreen → bit 21
  at the next flush; makeInterfaceDirty's 16 bits; setCanEndTurn → EndTurnDirty; bits 22/24/32 have events
  (InfoPane, CityHexHighlight, EventPoliciesDirty); popup type 16 Data4 = iFlags, Data5 = 0, Priority 10000.
  INTERIM: drain point, cross-queue order, non-UI-thread setDirty, TURN_STEP name, SpecificCityInfoDirty field 3,
  Choice1..3, IsProcessingMessages, the Q7 staging.
- **Stream fixes (7, opt-in `civ5core_ui_enable_c5p_stream`)**: the adapter publishes makeInterfaceDirty's bits,
  setInterfaceMode's change event and dirties, ClearSelectionList's UnitSelectionCleared/dirties/counter, the selectUnit
  forwarding records, updateCityScreen's bits; new `civ5core_ui_flush_dirty` (the exe flush on the live set);
  `civ5core_ui_cycle_frame` gains the C5P-SELECT-02 gates and UpdateTestEndTurn. Without the opt-in, CL18's stream.
- **T129 path: 0 refusals** (CL18: 1). Admitted in the returned choice: `Player.GetUnitByID`, `UI.GetSelectedUnitID`,
  the ribbon's 14 Unit and 3 Plot getters (UnitPanel.lua:415-487) and `Player.IsObserver` (TopPanel's
  AIProcessingStartedForPlayer listener). UnitFlagManager/CityBannerManager are not loaded by the probe: NOT RUN.
- **Probe `state19-06`** (final core) and **repeat `state19-07`** (packaged bundle): **equal**. Library, the CityView close
  (`civ5core_ui_set_city_screen(0)`), resume, **fortify 3/3** (End Turn → 1002, CycleLeft → 1758, → 1003), **End
  Turn → T130 YES**, TopPanel `Turn: 129` YES; every raw pair 0 bytes; one command per action.
- **Unchanged client** `cl19-m3-01` (exe `a038157a`): 2/2 answers, the notification, the Library, T129 idle, then
  BLOCKED at UnitPanel CycleLeft, as CL18 (it does not enable the stream or deliver rows). Client work for C5n/C5o.
- **Regressions:** **49 PASS / 0 FAIL / 111 NOT RUN** on the final bundle (one native slot; batches cl19-batch-1 02:33–04:21 and cl19-batch-2 04:21–05:03 local, each within 110 minutes; queue started 2 h 49 min before the deadline). CL18's 110 unrun rows first: 49 PASS, 0 FAIL, 61 NOT RUN (budget; cl2 missing inputs); CL18's 50 PASS rows: 50 NOT RUN (budget).
- **Gates.** Memory: 1388 gate records, 21 waits (20 cl3-open-core, 1 cl3-load-caller-dlls during regressions, each retried after 60 s), minimum free commit 1198 MB (in-process gate, minimum 1024). Disk: 2509 records, 0 waits, minimum E 382.4 GB, C 109.1 GB. E: use 30 GB (intermediate probe snapshots hashed and deleted). Nothing was killed by me (the harness stopped the first probe, state19-01, at its 10-minute background limit); Docker untouched; nothing written to C: (besides the worktree) or D:.

[Evidence](../stand/evidence/cl19-resume-stream.json) · [contract](CONTRACT.md) · [README](core/README.md#cl19)

# C5p

**DONE (analyst; 6 rows UNKNOWN with static boundaries) — ANALYST 14a (Claude Code, Opus 5.5), client track, area
turn/event flow, 18 October 2026.** No code in client/src or host/**; contracts, vectors and handoff only.

- **Source.** CivilizationV_DX11.exe sha256 `5676bbd768f03f5a3b35bacbd9bddb1aa2e1610ed7bf47da14edc15d685c27bf`
  (read-only). Ghidra 11.0.3 headless: the earlier C6h project was copied into
  `E:/civ5-c5p-20261018/analysis/c5p` and fully auto-analysed there (317 s, -Xmx3G, -max-cpu 2); 13 script batches
  afterwards (string/pointer/type scans, callers, decompilation). Every JVM start passed a memory/disk gate
  (free commit ≥ 6144 MB, free physical ≥ 7200 MB, C: ≥ 30 GB, E: ≥ 100 GB; 1 start refused and retried). No
  downloads. Game not launched, nothing patched, no CEG/DRM path followed (0 protected stubs hit). E: use 236 MB.
- **Method.** Lua event name strings → the event-type registrar (type id → name) → the shared queued-event template
  (same size/type as each Lua Call route) → native post sites → the exe's UI vtable (ICvDLLUserInterface.h order
  minus QueryInterface/Destroy; ICvUserInterface2 adapter with AddPopup overload at 150 and
  PublishRemotePlayerTurnStart at 151) and the ICvEngineUtility vtable (slots 158, 205) → control flow in words.
- **Established (BINARY 26).** Turn start/end/remote and PlayerTurnStatus producers; EndTurnBlockingChanged(prev,new)
  without dedupe; UpdateEndTurn = PublishEndTurnDirty → SerialEventEndTurnDirty; complete 37-bit dirty table with
  flush order, coalescing, cancel, Score-in-setDirty, synchronous CityInfo that suppresses CityScreen, turn-change
  drop; auto unit cycle (gates, counter, CvGame::UpdateSelectionList/UpdateTestEndTurn); selectUnit forwarding;
  VisuallyDeselectUnit/ClearSelectionList/setInterfaceMode/UnitShouldDimFlag events; load
  GameplaySetActivePlayer(active,−1) before SetupGraphical (CL16 interim confirmed); PublishActivePlayer(new,old);
  updateCityScreen = dirty bits only (CL17 timing corrected); popup tables for both AddPopup overloads
  (Data4 = iFlags, Data5 = 0, Priority = 10000; CL17 corrected); RemoveNotification (C5m Q6 confirmed); FIFO queue.
- **UNKNOWN (6).** Queue drain point and cross-queue order; non-UI-thread setDirty merge; load order against
  SequenceGameInitComplete/LoadScreenClose (virtual dispatch); TURN_STEP name; SpecificCityInfoDirty field 3;
  popup Choice1..3 content.
- **Deliverables.** `client/spec/c5p-event-producers.md/.json` (31 KB / 44 KB), `c5p-open-questions.md`,
  C5-DIRTY-05/06, C5-SELECT-07/08, m3 Q05/Q06/Q08 closure, m2 GameplaySetActivePlayer row,
  `contract_vectors.py --suite c5p` (32 rows, 32 vectors; self-test rejects 5 corrupted documents). All 13 existing
  suites still PASS unchanged (c2 1840, 3d 303, sv 1068, m4 191, c5c 200, c4l 222, c6h 141, c5e 112, c4o 347,
  c7c 277, c4q 152, c4s 141, c6i 185 vectors) and the c2 self-test passes.
- **Clean-room.** Git files carry behaviour, vtable slot indices and event type ids only; no exe addresses,
  decompiled code or game files (the suite rejects address-like strings).

---

# C6j

**PARTIAL — ANALYST 14a (Claude Code, Opus 5.5), 18 October 2026. Static analysis only; the game, engine,
client and Astra were not run.** Exe 5676bbd7…, T128 save 613bc25e…, compiled library 86faac1e…. Private
Ghidra 11.0.3 project, decompiles and logs stay under host/work/analysis (E:\civ5-c6j-20261018); C6h's
REA decompiles and C6i's Ghidra exports (same exe hash) were reused there as notes.

- **Height (C6-WORLD-09): stages settled 6/11; plots with a derived Z 0/7.** Settled: seed (save offset 8387,
  mapRandomSeed 386486090 → terrain-thread `srand`, via GameContext slot 7 → PreGame slot 70), library winner
  (compiled fxsb v20), run-length decode (283/299 height channels equal the flipped loose DDS; 16 wonder pieces
  differ), SSE accumulation, x87 truncating store (uncovered sample 15423) and 16×16-block raster read.
  **Boundary:** the height-blend dispatcher's first stage — piece choice, placement, rotation, order — is a
  protected stub; analysis stopped there. Plot classes, coast polylines and tile masks are located only. Water:
  the stored formula `f32(f32(P·sz)·255)` is settled; P and its consumer are not.
- **Basis (C6-WORLD-10): rows settled 2/6.** Mode = IsWrapX ? 1 : 0 (owner 0; translation −1,−2,3 confirmed from
  the exe) and the exe-native XY/index tail. Matrix bits come from d3dx9_42.dll imports (external boundary);
  (0,0)/(1,0)/(0,1), edge cases and strategic calibration stay UNKNOWN.
- **Camera:** unchanged (C6h's protected getters).
- **Deliverables:** client/spec/c6j-height.md/.json, contract-vectors/c6j-worldz.json, suite `c6j`
  (49 vectors, 15 rules; all 14 suites PASS), C6-WORLD-09/10 rows and c6h-unresolved.md updated in place,
  c6h-world-basis.json `c6j_continuation`, c6j-open-questions.md (Q1–Q8).
- **To close Z:** one owner-present `GridToWorld` sweep over all 19,588 plots, repeated after a second load;
  z → raw16 is exact (C6-WORLDZ-15).

---

# CL18

**PARTIAL — ENGINE (Claude Code, Opus 5.5), 18 October 2026, branch codex/CL18 from 65f41eb.**
The final bundle is `E:\civ5-cl18-20261018\host-out\cl18`: civ5core64 `005f3b0d`. civ5host64 `aad40cd3`,
CvGameCore_Expansion2 `5acc5e02`, r1_lua `6811db72`, r1_sqlite and zlib1 are CL17's, by hash. No VP patch, no gamecore
relink.

- **Interim resume contract** (host/CONTRACT.md top, every row INTERIM, from vp-src and the installed consumers):
  - `PublishActivePlayerTurnStart` → `ActivePlayerTurnStart()`;
  - `SetEndTurnBlockingChanged(prev, new)` → `EndTurnBlockingChanged(prev, new)`;
  - `UpdateEndTurn`/`PublishEndTurnDirty` → `SerialEventEndTurnDirty()`;
  - `setDirty(bit, true)` → one coalesced transport per bit per frame. The complete 37-bit table has 10 bits with
    a transport; `false` cancels;
  - `setInterfaceMode` → `InterfaceModeChanged(old, new)` only on a change;
  - `GameplayUnitShouldDimFlag` → `UnitShouldDimFlag(owner, id, dim)`;
  - a native selection change → `SerialEventUnitInfoDirty`, after which UnitPanel emits `UnitSelectionChanged` itself;
  - the cycle counter → the new idle ABI `civ5core_ui_cycle_frame` (the DLL's `UpdateSelectionList` with the
    user's AutoUnitCycle).
- **The frames.** C5m's "resume" callbacks are two native frames:
  - The **R129 frame** (6,180 records, more than one 4096-record pull) already holds the T129 activation:
    `PublishActivePlayerTurnStart`, `setCycleSelectionCounter(1)`, `SetEndTurnBlockingChanged(-1, 2)`.
  - The **resume frame** (9 records) holds `SetEndTurnBlockingChanged(2, 3)`, `UpdateEndTurn` and 5 dirties.
- **Head unit.** The owner's `AutoUnitCycle = 0` turns both the DLL's and ActionInfoPanel's auto-selection off. At T129
  idle there is no head unit, which is the original state. The first selection is the original End Turn button
  (`A UNIT NEEDS ORDERS` → `GetFirstReadyUnit`), which selects **1002**. UnitPanel CycleLeft then selects 1758, then
  1003. With AutoUnitCycle on, ActionInfoPanel would pick 1002 and the DLL's `findUnit(0,0)` would pick 1003.
- **Probe `state18-04`** (final core): Library `production_push 1 4 BUILDING_LIBRARY`, then resume, then
  **fortify 3/3**. Each fortify is the original click, one command, through the original controls. **End Turn →
  T130 YES.** **TopPanel `Turn: 129` YES**, both at R129 and at idle. Every raw pair is 0 bytes. The only refusal is
  UnitPanel's ribbon `Player.GetUnitByID` at R129 (window).
- **Engine.** Besides the ABI, there are three changes:
  - `UI.SelectUnit` follows C5-SELECT-02 (the unit alone = replacement);
  - `IsProcessingGameCoreMessages` returns false (it was an unsupported stub, and the End Turn click ended the
    process);
  - `window_reads` in `civ5core_choice_lua_operations`.
- **Q7 ADMITTED.** `Unit.MovesLeft` is admitted in the choice window. The exit listener's `UI.SelectUnit` inside
  the response is staged and applied after `ok`. Measured in `state18-05` (`--last-selected`): 1002 is head-selected
  at T129, then T130.
- **Unchanged client** `cl18-m3-01` (exe `6e9cf757`). It reaches 2/2 answers, the notification, the Library and T129
  idle, then stops BLOCKED at C5B-CONTROL CycleLeft (no head unit; it delivers no contract rows). Its exit listener
  passes `MovesLeft` but runs after the response, so `SelectUnit` refuses there. This is client work (C5n).
- **Regressions:** **50 PASS / 0 FAIL / 110 NOT RUN** on the final bundle (one native slot, batches cl18-batch-1 and cl18-batch-2b, each within 110 minutes). CL17's 3 FAIL rows: 3 PASS, 0 FAIL. CL17's 93 unreached rows: 47 PASS, 0 FAIL, 46 NOT RUN. CL17's 64 PASS rows: 0 PASS, 0 FAIL, 64 NOT RUN (budget; cl2 missing inputs). The CL17 FAIL causes were stale expectations. The cl9-choice and cl9-readbacks refusal inventories did not know the CL16 window reads (`window_reads`, additive) or the CL15–CL17 returned-choice ABI/UI admissions. cl9-mandatory-checkpoint compared the CL13 `running-memory-gates.jsonl` admission telemetry as a gameplay journal; CL12 already excludes it the same way.
- **Gates.** Memory: 784 gate records, 0 waits, minimum free commit 5940 MB. Disk: 1693 records, 0 waits, minimum E 388.1 GB, C 109.3 GB. Nothing was killed; Docker untouched; nothing written to C: (besides the worktree) or D:.

[Evidence](../stand/evidence/cl18-resume-callbacks.json) · [contract](CONTRACT.md) · [README](core/README.md#cl18)

---

# C5n

**PARTIAL — IMPLEMENTER 14a (Claude Code, Opus 5.5), CL17 then CL18 (from 23:29), 18–19 October 2026.**
Final build-02: exe a01ef22b…, commit 6cedd28, core cl18 005f3b0d. Build-01 (f495d0af…, cl17) is recorded too.

- **Reproduction (cl17).** dev00 reproduces C5m build-02 and stops at CycleLeft with no head unit. The T129 rows
  (activation 6216–6269, notification/CityView 6270–6283, resume 6284–6287) are listed with their stream positions,
  all NOT RUN.
- **Preparation (cl17, build-01).** The dispatcher delivers named events with payloads only from the contract table,
  which was empty on cl17. Each delivered row gets a receipt: listeners, handler file:line, completed or failed. An
  idle dry run records the head unit, UnitPanel, TopPanel, End Turn text and the CycleLeft/Fortify/EndTurn
  candidates. The End Turn handler (CP ActionInfoPanel 536–576) was traced from the sources. Gates: M1 707/707, P2,
  SV, suites, M2 120/125, C7d accept/fresh PASS and manual/quick/fresh equal, repeat-01 equal at R129/Library/T129.
- **CL18 (verified 17/17; cl17 set aside).** The client side follows the INTERIM contract:
  - direct rows in stream order;
  - dirty bits coalesced per frame through the 37-bit table;
  - a native selection change marks UnitInfo dirty;
  - `InterfaceModeChanged` is delivered only on a change (never seen);
  - `civ5core_ui_cycle_frame` runs once per idle frame with AutoUnitCycle = false;
  - `UI.LookAt`/`LookAtSelectionPlot` are recorded camera requests (move NOT RUN).
- **Actions (build-02 gate M3).** T129 idle: TopPanel `Turn: 129`, End Turn `A UNIT NEEDS ORDERS`, no head unit.
  - End Turn button → `UI.SelectUnit(1002)`, 0 commands.
  - Fortify `1 7 … 1002 fortify` ok.
  - CycleLeft `unit_cycle 1 0` → 1758; Fortify `1 9` ok.
  - CycleLeft → 1003; Fortify `1 11` ok. End Turn now reads `NEXT TURN`.
  - End Turn: `EndTurnsForReadyUnits(true)` has no candidate, so there is no `end_ready_units`. It submits
    `1 12 129 human_active 0 -1 end_turn -1 -1 -` → `pending_decision`, and **H130** is the T130 mandatory choice
    (`CHOOSE PRODUCTION`, 750 BC).
  - **5/5 actions**, one command per action. Live refusals 4/4.
- **Stop.** The unchanged C5b final audit finds 59 original callback failures, so the run status is BLOCKED (spec Q9):
  - 54 × NotificationPanel.lua:1403, refused inside an AI-progress callback;
  - 3 × UnitPanel.lua:486, refused in the returned choice;
  - CityView 2731 `Network.SendUpdateCityCitizens` (no provider);
  - CityView 2766 `UI.SelectUnit`: the exit listener runs after the response, not inside it as CL18 requires.
- **Gates (build-02).** M1 707/707, self-test, P2 8f206612 ×3, SV 915/22/131, 7 suites + self-tests, M2 120/125
  (gained [1], lost []). C7d accept (3 generations) and fresh PASS, owner listing unchanged; manual/quick/fresh equal
  (CurrentTime only). Memory 253 gate records / 0 waits (min 9810 MB); disk 535 / 0 waits; storage 15 GB after pruning.
- **Repeat (repeat-02).** Equal at R129, every intermediate checkpoint (notification, Library, T129-idle,
  select-first, each fortify/cycle, end-turn) and H130:
  - observation, legal, state hash, commands and refusals are equal;
  - core requests are equal without pid;
  - calls.jsonl differs only in Localization lines;
  - frames differ in the clock.
- **Frames** (P2 → 1917×1060, host/work/astra/20261018-c5n), source/preview sha256 prefixes: T129-idle
  226a94a7/7fa763ba; select-first dc960ae0/da937da3; fortify-1002 e780f09d/2c521cdb; cycle-2 035c285c/62f26a16;
  fortify-1758 e25e4b70/613d0fb8; cycle-3 16baaa74/d81b5106; fortify-1003 f0396b79/314cabc2; end-turn = H130
  4caae3d7/539a7b0a.
- **By eye.**
  - After the selection, UnitPanel shows WARRIOR with CycleLeft/Right, 2/2 moves and the action row.
  - H130 shows Turn 130 750 BC, CHOOSE PRODUCTION, the production notification, and Pathfinder as the last
    selection.
  - Against A5 (HUD only, no T129/T130 reference) the top panel, ribbon and civ list sit as before. The world,
    minimap and unit flags are absent as in C5m.

[Evidence](../stand/evidence/c5n-m3.json) · [open questions](../client/spec/c5n-open-questions.md)

# C5m

