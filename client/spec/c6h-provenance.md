# C6h — provenance, reproducibility and limits

**ANALYST under mandate 14a; implementers receive `client/spec` only.** Branch
`codex/C6h` began at main `d364e674b1357ba4468b960c7ca2ca47076b26c5`.
This is a static/data contract delivery: **2 of 5 areas settled, 25 rules
(20 resolved, five UNKNOWN), 141 vectors**. No native API, game, client or engine
was executed. No loaded terrain sample or completed owner camera was observed.

## Source identities and order

Read first: plan mandate/brief rules, C4l world contract/outcomes/unresolved,
C4g world adapters, C6/SV and C6a–C6f contracts, S1 scene contracts, and C4l/C4i
report sections. Selected Lua callers and public core/map serialization were
read before interpreting the native areas. Installed DATA preceded static work;
focused DATA follow-ups qualified terrain pieces and packed shoreline inputs.

All **47** manifest inputs have byte lengths and SHA-256 in
[c6h-world-basis.json](c6h-world-basis.json): nine mod descriptors, gameplay DB,
preserved C4i snapshot and observation, read-only T128 save, EuroGiant, owner
camera settings, public core headers/serializer, relevant gameplay XML, six Lua
consumers, six terrain descriptors with DDS data, terrain archive/three named
members, and the executable copy. Only the selected numeric configuration fields
are published. No asset payload or decompiled source is delivered.

The read-only gameplay DB hash is
`91a0816138851fac5c5cb0f08ab5ceb3d8e52087e0fde918a62ea17c08cc29e4`.
T128, map and executable hashes are in the contract and manifest. Preserved C4i
data establishes Rome at (65,33), terrain/feature types and the matching map census;
it is not a newly run host result. The saved map is found through validated chunk
framing and a unique public-serializer record; inflated bytes have their own hash.
The saved and installed map's non-wrapping state independently contradicts the
brief's X-wrap assumption. This discrepancy is preserved, not silently normalized.

A bounded additional search inspected **1,495** XML/INI/CSV/FXSXML/TXT entries
smaller than 2 MiB across **147** installed FPK archives for FOV, FieldOfView,
NearClip, FarClip, WaterLevel, CameraPitch, CameraYaw, zoom-limit and TerrainHeight
names. Ten matches were leader-scene FarClip values. No main-map camera default
was identified by this search; it does not prove that all possible settings are
absent. Loose camera/graphics/terrain files and owner config were also inspected.
Leader-scene parameters were not promoted into main-map camera rules.

## Bounded static areas

The executable copy and installed executable both match
`5676bbd768f03f5a3b35bacbd9bddb1aa2e1610ed7bf47da14edc15d685c27bf`.
Ghidra 11.0.3 used the copied project, MAXMEM=3G, and bounded no-analysis export
passes. REA used its independent Ghidra 12.1.4 provider for static readback.
Decompiler results alone were not accepted for branches: the camera FOV stack
arithmetic, cube tie comparison and anchor/picker paths were checked as instructions.

| Area ID | Primary route and independent check | Contract scope |
|---|---|---|
| UI-C6H-ADAPTER | Existing C4g/C4l wrappers, fresh Ghidra inverse-grid wrapper, selected Lua consumers; integer orientation forward/inverse constructors | Shapes, grid/cube parity, audited identity orientation and no-map distinction. |
| UI-C6H-BASIS | Loaded basis matrix construction versus independent piece-basis construction; game-map dimensions/wrap interface versus padded terrain initialization | Native matrix constants, mode-specific padding/translation and world extents. |
| UI-C6H-TERRAIN-SCALE | Terrain initialization argument assembly versus receiving provider fields and XY/index consumers | Raster interval 64, scales 1/.866/.2 and centred origin. |
| UI-C6H-HEIGHT | Ghidra11 unsigned sample reader/world caller; REA instruction reader; DATA red-channel reproduction from named DDS files | Finite sample arithmetic, signed X remainder, raster bounds; not loaded piece composition. |
| UI-C6H-CAMERA-INIT | Main/base constructors and resets; Ghidra11 startup chain independently checked with REA startup assembly/rotation/clipping setters | Constructor versus startup values, phase separation, partially computed startup matrix. Getter protection boundary retained. |
| UI-C6H-CAMERA-ZOOM | Constructor/reset constants versus event/clamp/exponential movement and inverse log-height position paths | Zoom parameter interval, step, nonlinear height and supplied ray. |
| UI-C6H-CAMERA-BOUNDS | Position acceptance versus independent camera clamp/drag paths | Ground-focus correction and X-wrap/no-wrap bounds; distinct endpoint conventions retained. |
| UI-C6H-PROJECT | Camera view/projection producer, renderer viewport initializer and anchor consumer; Ghidra11 and REA readbacks | RH row-vector perspective, identity world, depth range, extent cull, round-half-away and storage branches. |
| UI-C6H-PICK-PLANE | Normal hover producer versus independent camera drag plane; view/unproject bridge | Fixed Z=60*sz=12 plane, not a terrain raycast. |
| UI-C6H-PICK-ROUND | Cube round routine plus assembly comparison/parity branches; explicit signed tie calculations | Finite rounding and q/r/s repair priority. |
| UI-C6H-PICK-STORE | Normal hover update and inherited C4l store/event consumer; CP InGame lookup callers | Grid conversion, signed16 storage before delivery; no command-legality substitution. |

Numeric constants were accepted only with DATA reproduction or two static
derivations/readbacks identified above. Two tools reading one routine are not a
runtime observation. Matrix arithmetic was additionally reproduced mathematically;
this does not eliminate unknown native floating-point last bits. Source-piece
values and normalized coast XML are separately named DATA, not renderer constants
invented from terrain labels.

## Verification

The first deliverable is local commit **83b2bf8**; families/vectors/additive
validator are **6917b88**. The third local handoff/report commit is recorded by
its final hash in the requested pipeline status. No push or merge occurred.

`contract_vectors.py --suite c6h` passes **141** schema/reference vectors and
its self-test passes three synthetic family sets / 34 rejection cases. Each
resolved group has at least three vectors. All inherited suites and self-tests
pass at **1840 / 303 / 1068 / 191 / 200 / 222**. SHA-256 comparisons preserve
all **117** inherited vector files. The validator extension is isolated to new
families and does not claim numerical native execution.

The independent scalar XY cross-check covers 19,588 centres, maximum difference
0.0009699555030238116 against the declared binary32 model; NumPy agrees with its
stored inverse. Projection and unprojection/plane round trips and explicit cube
tie fixtures pass analytical checks. Input/output and matrix groups have canonical
JSON hashes. Unknown Z/matrix values stay null and cannot become passing native
observations. The public formulas, matrices, inputs and expected vectors are
sufficient for an implementer to reproduce the computations independently.

Execution: offline readers and validators only. Repeatability: hashed DATA and
analytical results. Native conformance: NOT RUN. Coverage: bounded static areas
and 20 resolved rule groups, no new context lifecycle or owner pixel acceptance.
The [UNKNOWN ledger](c6h-unresolved.md) names the remaining tests and prerequisites.

## Gates and tool lifecycle

**18 Ghidra11 passes**, one REA static session, **107 unique preserved REA evidence
records** (53 pseudocode, eight assembly, 38 containing-procedure resolutions,
four reference queries, four name queries). Repeated/failed requests are not
inflated into distinct records. `tools: Ghidra11 18, REA 107` in the pipeline
status uses these definitions. REA's complete evidence bundle was saved **before**
successful close. Its SHA-256 is
`62ccd53bd81d8886a352ce0208b179878b15051286e8da052d7aab0d190be568`.
Analysis artifacts and original-location details remain in the ignored analyst
area, outside this implementation handoff.

All **21** gate samples passed; **zero waits**. Minimum observed free commit was
10414.33984375 MiB; C: free 89.9129753112793 GiB; D: free 166.62775802612305 GiB.
Memory was checked before tool opening/headless runs and disk before large writes.
No monitor was started or left running; no process was killed and nothing deleted.
No REA dynamic tool or registration, live-memory read, protection bypass, download,
npm/npx, installed-file modification or save write was performed. Protected getter
paths were left unresolved rather than followed. No `.env` was read.

Tracked changes are new C6h specifications/vectors, clearly headed handoff addenda,
the additive validator extension and the explicitly requested HANDOFF/REPORT
updates. C5b's client implementation and CL7's host implementation are untouched.
The sole write to the read-only main worktree is the explicitly requested external
pipeline status. All new tracked files are below 1 MiB.
