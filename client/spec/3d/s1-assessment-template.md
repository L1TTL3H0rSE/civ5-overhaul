# S1 paired assessment — fill after execution

Status: **NOT RUN**. Recommendation: **NO DECISION** until the eligibility and
paired measurements below are complete. This is a blank form, not a result.

Profile/spec commit and digest: …
S1b commit / compiler / flags: …
S1c commit / Rust / Bevy / Cargo.lock digest / features: …
Machine / OS / GPU / driver / display / power / free-commit readings: …
Input/container identity report: …
Run dates/order, contention exclusions and raw report hashes: …

| Gate | C++/D3D11 | Bevy/wgpu | Evidence / unresolved issue |
|---|---|---|---|
| Schema checker + self-test | NOT RUN | NOT RUN | |
| Executed vectors PASS / FAIL / ERROR / SKIP (total 303) | NOT RUN | NOT RUN | |
| Repeat execution matches | NOT RUN | NOT RUN | |
| Scene semantic audit | NOT RUN | NOT RUN | |
| Small frames 0/90/180 + heavy frame 0 at P2 | NOT RUN | NOT RUN | |
| M1/M2 or BV1 applicable regression gates | NOT RUN | NOT RUN | |
| Equivalent present mode / queue depth | NOT RUN | NOT RUN | |
| Quiet paired campaign / valid GPU queries | NOT RUN | NOT RUN | |

Copy this table for each of small/heavy × P2/1080p. Record primary Vulkan and
diagnostic D3D12 Bevy runs separately. All timing entries need units, five-run
median and min/max; include p50/p95/p99 per run in the linked raw table.

| Workload / viewport / backend: … | C++ | Bevy | Bevy/C++ | Spread / evidence |
|---|---:|---:|---:|---|
| Startup process → first correct Present, ms | | | | |
| Startup process → first-frame GPU complete, ms | | | | |
| Input/hash/decode/terrain/pipeline/upload stages, ms | | | | |
| CPU update/animation p95, ms | | | | |
| CPU render preparation/submission p95, ms | | | | |
| Present blocking p95, ms | | | | |
| End-to-end frame interval p95, ms | | | | |
| GPU frame p50 / p95 / p99, ms | | | | |
| Frames measured / invalid queries | | | | |
| Logical / submitted draws and triangles | | | | |
| Palettes evaluated/uploaded per frame | | | | |
| Private commit ready / steady / peak, MiB | | | | |
| Working set ready / steady / peak, MiB | | | | |
| Attributable GPU residency / peak, MiB or unavailable | | | | |
| Owned texture / vertex / index / palette bytes | | | | |

| Build / maintenance metric | C++ | Bevy | Ratio / explanation |
|---|---:|---:|---|
| Cold artifact build seconds, 3-run median and range | | | |
| Warm no-op seconds, 5-run median and range | | | |
| Warm incremental seconds, file and rebuilt units | | | |
| Download/setup seconds (outside build metric) | | | |
| Deployable EXE + non-OS dependency bytes | | | |
| Debug-symbol bytes, separately | | | |
| Resolved build packages / runtime modules | | | |
| New S1 dependencies / features | | | |
| Own new source lines by required category | | | |
| Reused own lines / modified lines | | | |
| Total target own-code footprint | | | |
| Engineering hours / remaining issues | | | |

| Capability | Exact facility in each stack | Our integration lines | Exercised evidence | Remaining constraint |
|---|---|---:|---|---|
| FPK / DDS / GR2 / GSD import | | | | |
| Skeleton hierarchy and curve sampling | | | | |
| GPU skinning | | | | |
| Animation blending | | | NOT EXERCISED by baseline | |
| Culling / animated bounds | | | Limited by fixed full-patch camera | |
| Batching / instancing | | | | |
| Render graph / pass scheduling | | | | |
| Materials / shader binding / pipeline creation | | | | |
| Memory/resource lifetime and instrumentation | | | | |

Written assessment:

1. Eligibility and evidence quality, including every skipped/unverified item.
2. The numerical advantage or tradeoff at P2 under heavy load; CPU/GPU causes
   distinguished from present pacing and background interference.
3. Which exercised engine facilities removed our code, and the measured cost
   paid in build time, size, dependencies, startup, memory or frame time.
4. Remaining native-format/rendering gaps: terrain composition/cache, native
   shader math, river/road/water/fog/LOD, forest distribution, animation
   transitions and unselected Granny encodings. Nothing is closed by assertion.
5. Recommendation with actual numbers and limitations, or NO DECISION with the
   missing experiment. Describe the next bounded map slice this evidence supports.
6. Owner approval record for adopting the map stack; no migration or merge is
   implied by filling this form.
