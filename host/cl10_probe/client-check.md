# CL10 unchanged-client check

**PARTIAL.** The unchanged client loaded the final CL10 bundle and owner-save
copy at T128, then exited during HUD initialization before its first pending
decision. It answered **0/2** original decisions and performed **0/5** requested
actions. Client R129, Library, three fortifies, End Turn, H130 and full
client/standalone parity are **NOT RUN**. Engine-probe R129 is separate evidence.

Build command: `python client/build.py`, through
`python -B host/cl10_probe/client.py build --name client-build-01`.
Final run command:

```text
python client/tools/c4b_check.py cl10-m3-05 --no-build --resume --m3 --reuse-m1 cl10-m3-03
```

`client.py` hashes every tracked client source before/after; no client source
changed. Its launch wrapper gates each client load and places the native M1
working directory under the physical E: runtime. `client_layout.py` retains
every existing output while moving the junction target; it deletes nothing.
Ignored input/binary copies and all run output are under
`E:/civ5-cl10-20261016`. Compiler parallelism is 1, below the jobs-2 ceiling.

M1 on the unchanged executable passed **707/707**, **45/45 contexts**, self-test
exit 0 and the three stable P2 frames
`8f206612ae6381604f3708893e2fdcb8c286476ea109e60d3d28bfcf0996157d`.
The final M3 driver verified/reused that exact `cl10-m3-03` checkpoint. Client
SHA-256 is `49a3137968332983ae3b2379f60e8f657e3be2ff308354f38eaded0c6c8cc582`.

The terminal native trace is sequence **77533**, `Game.GetTutorialLevel`,
`@game/Assets/Tutorial/lua/TutorialEngine.lua:543`, context
`InGame/WorldView/Tutorial`, stage `core enter`. `engine.GetTutorialLevel` is
unconfigured and exits **78**. CL9 requires the caller to supply its copied
TutorialSettings through `civ5core_set_tutorial_settings` before load; this
client does not do so. The existing unset-service contract was retained.
The final load took **10.833 s**; after load, private bytes were **310128640**
and working set **297222144** (load samples, not a measured peak). Save and
source database/text hashes remained unchanged; native working DB copies are
separate outputs.

The same startup trace contains two successful native `UI.ProposedDealExists`
reads at `mods/(1) Community Patch/Core Files/Overrides/MPList.lua:267,272`.
It also records four `Locale.ToUpper` returns and 720 `Locale.ToLower` returns
before the first non-ASCII refusal below. No `UI.HasMadeProposal` entry was
found in this core-call trace; its qualification remains the dedicated probe.

Earlier diagnostics in the same run remain visible:

| Call/source | Exact retained location | Verdict |
|---|---|---|
| `Locale.ToLower` | `mods/(2) Vox Populi/Core Files/Overrides/CivilopediaScreen.lua:555`, core trace 10267 | Resolved `Caçador` contains non-ASCII; explicit CL10 refusal. |
| `Matchmaking.GetHostID` | `mods/(1) Community Patch/Core Files/Overrides/MPList.lua:282`, provider trace 40618–40619 | `CL-C4G-SESSION`: session presence provider unavailable. |
| `Locale/XML.String` `upper` | `core.log:130`; original XML source/line not recorded | Unknown formatter mode; exact source attribution NOT RUN. |
| Paired `VPUI_loader.lua` | `core.log:131`; the requested Lua file is absent | `C4-PROFILE-06`; no existing Lua source line to attribute. |

These are not replaced with successful values. Another **potential,
not reached in this client run**, pending barrier is `Player.GetOpinionTable`
at `EUI_tooltip_library.lua:718` / `InfoTooltipInclude.lua:4482`:
`LeaderHeadRoot.lua:191` eagerly calls GetMoodInfo, but the full native opinion
composition remains unqualified/refused. See the complete source audit.

The historical C4i whole Mods DB blob is absent. `client_vfs.py` supplies a
separately named **CL10-current-DATA-query-equivalence** profile: native SQLite
3.7.17 reproduces all nine selected mod identities/order and imported rows/order;
every selected descriptor/source/include/shared-source hash and known include
winner is checked. The original blob guard is unchanged and its exact-blob
case is NOT RUN. Original activation chronology and extra include indexing
remain UNKNOWN. This input qualification is not client acceptance.

Receipts: `host/work/cl10/client-build-01-client.json`,
`cl10-m3-05-client.json`, `client-preparation.json`,
`client-vfs-equivalence.json`, and `client/out/m2-cl10-m3-05/{m2-core.json,
m2-core-calls.jsonl,core.log}`. Final binary identities and bounded summaries
are retained in [CL10 evidence](../../stand/evidence/cl10-pending-reads.json).
