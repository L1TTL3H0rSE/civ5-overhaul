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

The final-package `cl12-native-06-fhd` completed all five state-12 subscribers but
stopped at the original Back input check. The FHD physical option does not alter
the unchanged client's hardcoded scale 2. This experiment is not A5 scale-1 parity.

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
suspend a running engine. A foreground qualification then uses the same single
native slot; the queue resumes only after that qualification has closed.

The bounded evidence distinguishes native original-handler success from the
unchanged client's reached UI boundary. Standalone handler replay reached the
T129 mandatory-choice boundary; this alone establishes neither client R129 nor
H130. The frozen gamecore still emits the raw Netherlands key: the formatter
source fix has only library-vector acceptance until an admitted gamecore link.
