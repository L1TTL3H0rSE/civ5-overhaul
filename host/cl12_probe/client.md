# CL12 unchanged-client measurement

Every tracked client source is copied byte-for-byte from the CL12 worktree and
checked again after each command. The client executable is
`0d542878c6cd8a7619528c3943d4e6fed3f4a3011f96810c8873f582ba20fed1`.
Private profiles, databases, extracted DATA and run outputs live only in the
CL12 E area. No private-save root outside that area is enabled.

The provisional P2 run `cl12-native-05` completed both five-subscriber dispatches
with return values 1/1 and no pending callback failures. Original Back submitted
`diplomacy_choice 9 0` through `civ5core_lua_pending_response`. The second window
was `(16,4)`, but the original Refuse control failed the rendered-control check:
its caption required the absent active `UI_4K/Fonts/TwCenMT22Shadow.dds`. This run
therefore completed 1/2 answers and 0/5 actions. It used a provisional core;
its result is not final-package M3 acceptance.
The successful command count also does not mean every Back side callback
completed: nested LeaderHeadRoot show and NotificationPanel event callbacks
reported reentry errors in that provisional run.

The final-package `cl12-native-06-fhd` completed all five state-12 subscribers but
stopped during the original Back response. The control query found one eligible
button, the click reached its original handler, and `pending_response` returned
0 after nested LeaderHeadRoot/NotificationPanel callbacks failed. The last
completed NotificationPanel text update precedes its line-1591
`UI.HasMadeProposal` query. Source inspection identifies the current exclusion
of active responses, whose caught refusal now invalidates the transaction.
This is a source-correlated engine boundary, not a missed-coordinate finding.
The FHD option still retains scale 2 and is not A5 scale-1 parity.

The minimal native probe's original answer bodies do not reproduce this full
nested show/hide chain. Its two answers cannot waive the unchanged-client
failure. A new admission for response-time reads needs its own qualification;
the staged-clear restriction and sticky failure checks are not relaxed to
force a command through. `response_analysis.py` retains the bounded attempts,
including nested failures, source identity and the directly inspected frames.
The next engine qualification is the recipient-only proposal read from that
state-12 original response chain, with unchanged state/values and retained
atomic refusal tests. The state-4 chain after staged ClearItems is a separate
scope and cannot inherit that permission. C5h must not skip these callbacks or
substitute a direct command for the original button to bypass the remaining gap.

Initial M1 had 706 PASS / 1 FAIL (`C2-SCALE.font-tier`), self-test exit 0. The
standalone `m3-direct` runs deliberately retain that failed M1 gate as a separate
limitation; they never manufacture an accepted checkpoint. The existing C7d
font preparation specifies the remedy: select stored `x2` pages in private
profiles only, after matching their hashes to both tracked asset manifests.
CL12's `fonts.py` verified all 60 pages and applied that same selection. No
installed Fonts directory, asset, fixture or pin was changed.

The subsequent real M1 driver reached 707 PASS / 0 FAIL and self-test exit 0,
then waited in the unchanged shader compiler's legacy 6144 MiB gate. This was a
CL12 launch-configuration error: decision 113 explicitly assigns shaders and
other work inside an existing process the 1024 MiB floor. Future `client.py`
launches select the existing `CIV5_C7D=1` policy and remove the overriding C5g
flag; compiler/linker admission remains 6144 and native launch remains 4096.
The running process is not patched or forcibly ended under the no-kill rule.
Its eventual status and any corrected launch are recorded in the final evidence.

The regression queue can yield at `cl3-load-caller-dlls`, before loading any
engine DLL. The pause receipt identifies that exact boundary. It does not
suspend a running engine. A foreground engine qualification uses the same
single slot and must close before the queue resumes.

The stuck M1 is different: live module inventories verify that it has no
GameCore. `hold_client_driver.py` temporarily holds only its waiting Python
parent (PID 2256/thread 32684), preventing that parent from launching M3. This
lets one engine regression run while the non-engine M1 waits. Exact process,
parent, command, creation-time, thread and module checks precede the hold;
no client or engine thread is suspended and no process is killed. A finally
block releases the same thread, automatically after the five-hour admission
deadline or on an explicit private release receipt. The final evidence records
the hold/release, rather than implying only one OS process existed.

The inherited DLL also checks 6144 MiB inside both open and load_save. A lower
Python admission floor alone cannot make those entry points usable. Twenty-seven
final-02 attempts were refused before GameCore loaded; their original FAIL
receipts remain intact and their proven lack of engine execution is NOT RUN in
the derived ledger. The runner again waits before both internal guarded calls.
The earlier retry-01 worker, still before its first DLL load, is held at its
known Python main thread until its 10:20 UTC admission deadline expires. Pipe
reader threads are not held. The original queue remains at its file admission
pause, leaving only final-02 eligible to load GameCore.

The bounded evidence distinguishes native original-handler success from the
unchanged client's reached UI boundary. Standalone handler replay reached the
T129 mandatory-choice boundary; this alone establishes neither client R129 nor
H130. The frozen gamecore still emits the raw Netherlands key: the formatter
source fix has only library-vector acceptance until an admitted gamecore link.
