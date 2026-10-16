# CL11 unchanged-client evidence

The client was built from all 876 tracked client files copied byte-for-byte
from `codex/CL11` into `E:/civ5-cl11-20261016/client-runtime`. The copied public
core header is the worktree header. Build outputs, profile copies, run data,
logs and downloads remain on the task E area. No worktree `client/**` file or
output junction was created or edited. The client build is sequential (jobs
ceiling 2), with CL11 admission around compilers and every client process.

`client-build-01` passed in 418.55 seconds. Its executable SHA-256 is
`677d4e85bce49112e481dbae20704a3b024b60da5fc135e1ab2d9608b01f74ad`.
M1 passed all 707 vectors, self-test and 45/45 contexts. All three P2 frames
match `8f206612ae6381604f3708893e2fdcb8c286476ea109e60d3d28bfcf0996157d`.
This is the unchanged driver's exact-frame check, not a new original-game run.

The final invocation was the unchanged
`python client/tools/c4b_check.py cl11m3-02 --no-build --resume --m3
--reuse-m1 cl11m3-01`. Before explicit checkpoint reuse, both the executable
and M1 profile were independently confirmed byte-identical. The new core was
deployed as private copies; the prior deployment and first attempt are retained.
The existing CL10 DATA preparation still qualifies selected current SQL rows,
order and source identities separately from the unavailable historical whole
Mods DB blob. Historical client guards and fixtures are unchanged.

The final M3 run loads and attaches T128 successfully, then reaches
`InGame/WorldView/Tutorial`, `TutorialEngine.lua:543`, native
`Game.GetTutorialLevel`. The unconfigured engine method refuses with native
exit **78**; the Python driver exits **1**. The trace stops at that core-enter
record, before returning from tutorial initialization. There are **0/2 original
answers and 0/5 M3 actions**; M4 is **NOT RUN**. C5f must connect the existing
`civ5core_set_tutorial_settings` API at its required lifecycle point. CL11 does
not auto-install providers or supply a success stub.

The client's existing locale check passes 85 cases. Its XML path still reports
`UNKNOWN localization mode  upper`; routing that path to the qualified engine
formatter is client work. The missing VPUI_loader and session presence/
Matchmaking.GetHostID diagnostics also remain. The earlier resolved non-ASCII
Locale refusal is absent from this final log. None of those observations is
used to claim M3 acceptance.

`client_proof.py --name cl11m3-02` verifies the exact failure boundary, final
core/gamecore/Lua hashes, M1 results, unchanged save copy, and absence of a
completed M3 resume/action report. See the hashed final proof and driver/native
receipts referenced by `stand/evidence/cl11-case-opinion.json`. `client.py`
provides the reproducible layout/prepare/build/m3 steps; fresh names retain
earlier attempts, and the source hash check brackets every build/run.
