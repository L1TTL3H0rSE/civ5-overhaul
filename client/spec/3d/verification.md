# S1a coverage and verification

Analytical handoff completed on 2026-10-10 UTC (2026-10-11 Moscow). Role: ANALYST.
No game, engine, original Granny decoder or new renderer was executed. S1b/S1c
vector execution, screenshots, GPU behavior and all performance metrics remain
**NOT RUN**. This document reports the analyst's DATA/math checks and schema
validation, not client conformance.

## Rule and vector counts

Counts below are numbered rules, not percentages of the native engine. Of 73
rules, 65 are resolved for their stated scope and 8 remain UNKNOWN. The 29
CORPUS rules include **26 benchmark conventions** and three VP source rules;
those conventions must not be counted as discoveries of native behavior.

| Family | CORPUS | CORPUS-public | DATA | BINARY | UNKNOWN | Vectors |
|---|---:|---:|---:|---:|---:|---:|
| S1-ANIMATION | 3 | 2 | 3 | 1 | 1 | 39 |
| S1-GRANNY | 1 | 4 | 3 | 2 | 1 | 66 |
| S1-HEX | 9 | 0 | 0 | 0 | 0 | 28 |
| S1-MATERIAL | 4 | 0 | 5 | 0 | 1 | 30 |
| S1-MESH | 2 | 0 | 5 | 0 | 1 | 31 |
| S1-PLOT | 4 | 0 | 3 | 0 | 1 | 30 |
| S1-SKELETON | 2 | 1 | 3 | 0 | 1 | 33 |
| S1-TERRAIN | 4 | 0 | 4 | 0 | 2 | 46 |

The 303 vectors have primary classes DATA 153, CORPUS-public 13 and CORPUS 137.
Of the CORPUS vectors, 21 apply the VP plot-record rule to measured files and
116 exercise declared benchmark conventions. No BINARY vector claims a native
runtime result. The three BINARY rules are bounded static corroboration.

FPK and DDS format definitions are inherited from C1, not recounted as new
families. The manifest pins four FPK containers and 48 payload identities:
18 selected packed members and 30 loose files. It includes 30 DDS resources,
of which six color textures and five H maps are scene inputs. FXSXML dependency
and GR2 sampler relations are contracted in S1-MATERIAL. Exactly 23 payloads
are scene=true. The whole C1 inventory/441 extraction-vector corpus was not
reexecuted or claimed as newly passing.

## Executed analytical checks

| Check | Observed result |
|---|---|
| GR2/GSD container CRC and bounded section decoding | Five files, 14 nonempty sections, 4619 validated relocation tuples |
| Descriptor/string resolution | Complete selected object graphs; 3629 unit and 245 terrain dictionary keys, no collisions |
| Bind hierarchy and inverse bind | 23 bones; maximum identity component error 0.00004577413847753342 |
| Bind skin reconstruction | All 863 vertices; maximum source-position error 0.00001957018375872699 |
| Independent quadratic evaluations | Cox basis versus independently written de Boor recurrence: 4777 samples, largest difference 0.000000000000021316282072803006 |
| Packed quaternion reconstruction | Largest control norm-squared residual 0.0000000000000002220446049250313 |
| Malformed GR2 inputs | 14 in-memory boundary/rejection checks, no game-file mutation |
| Base-map scan | 11 installed maps / 50654 records; versions 7 (nine), 11 (one), 12 (one) |
| Malformed map inputs | 11 in-memory rejection checks for lengths, dimensions and field IDs |
| Terrain geometry | Five pieces, 4590 vertex slots, 7680 triangles; finite unit normals, upward winding and zero corner heights |
| Camera arithmetic | Sixteen conservative workload-box corners inside the prescribed frusta; no renderer visual acceptance inferred |
| Repeatability | Two fresh-process regenerations plus self-check runs reproduced all 48 manifest identities and all 303 vector documents byte-for-byte |
| S1 schema self-test | Eight synthetic family sets, 27 rejection cases PASS |
| S1 schema/references | Eight families / 303 vectors PASS; computation in clients NOT RUN |
| Unchanged C2 schema self-test | 27 synthetic family sets, 34 rejection cases PASS |
| Unchanged C2 schema/references | 27 families / 707 vectors PASS; M1/M2 runtime regressions NOT RUN by this analyst |

An initially tested assumption of exact raw pose equality at clip duration and
zero was **false**. Quantized position knots extend beyond duration; the common
sampler gives a maximum world-matrix component difference of 0.0194483759203834.
The contract and endpoint vectors preserve that result, explicitly define
modulo playback and leave native loop behavior UNKNOWN. No crossfade or expected
value was introduced to hide the discrepancy.

## Vector document identities

Hashes below use UTF-8 with CRLF normalized to LF, for stable checkout comparison.
Game/container/payload hashes in assets.json always use original raw bytes.
The fresh-process repeatability check additionally compared actual on-disk bytes.

| Document | SHA-256 of canonical UTF-8/LF bytes |
|---|---|
| assets.json | `207dc2787cbf1172afb4b1ccee914b907032a8d1f4af0fa6c9c86c0fb40bd07b` |
| S1-ANIMATION.json | `a1b5bb186c400b3a923286dc22463a52b4d2123dc545c5e2a4dfc43650b26f3d` |
| S1-GRANNY.json | `f2885056b63ced99fca221048922f1bb97230b3b0070d9302e4da34e16e1d72d` |
| S1-HEX.json | `5e2d75b2a80cf8dfbcfffc466d1d253b5e162417fed78dcd30b60938e120c133` |
| S1-MATERIAL.json | `ae8fbc2ede2e44b3a656111298201f0150c6d025602a89f72986fb672639b4df` |
| S1-MESH.json | `46bb988ea28de5a32cfd9ed7608eaba91e0ce5e9f767863d105308b53ffbd4c9` |
| S1-PLOT.json | `ecdfb661c5e80e22615865b72dd53f8ae93c3d1741d8f9239d230bb5209d2559` |
| S1-SKELETON.json | `48ed5828fff64814f8cd4b4b0d9780150e972cc58e6b4c10032dce05001465d8` |
| S1-TERRAIN.json | `d2d0086d9de86c393f9fffa4c3d8e756eb71d91e91b30c56533db939c508f540` |

## Static-analysis and safety record

Public documentation/readers were read as pages; no source repository/archive,
package or tool was downloaded in S1a. No third-party/decompiled code was copied
into the handoff. The existing read-only Ghidra 11.0.3 installation was used
with a private project and MAXMEM=3G, targeting S1-GRANNY-LINK, -CODEC, -SPLINE
and -STRINGS. Early heuristic function boundaries were not accepted as semantic
proof; the codec wrapper and complete quadratic evaluator areas supplied the
stated static corroboration. No binary offsets/listings are in client/spec.

| Ghidra memory-gate time UTC | Free commit MiB | Result |
|---|---:|---|
| 2026-10-10 20:52:02 | 7404.921875 | Above 6144; start permitted |
| 2026-10-10 20:54:29 | 7397.0078125 | Above 6144; start permitted |
| 2026-10-10 20:55:23 | 7538.015625 | Above 6144; start permitted |

Memory-gate waits: **zero**. All three headless invocations completed; no monitor
was launched. All new Git files are below 1 MiB. Only this specification tree
and one small main-function hunk of the shared vector registry/checker change
in the implementation handoff. No client renderer, Bevy, host source, client/out,
fixture, pin, reference bundle, VP source, installed game, mod or save was edited.

## Remaining limits

Native terrain cache/composition, blend masks/units, native material/shader
states and loop boundaries remain UNKNOWN; deterministic common conventions
make the bounded scene implementable. Other Granny formats/models and full-map
rivers/roads/fog/water/LOD require the listed later measurements. The decoder
evidence combines public descriptions, selected-file structural invariants and
bounded static corroboration; it is not a differential test against a running
native Granny implementation. No stack winner or full-map compatibility follows
from analytical/schema success.
