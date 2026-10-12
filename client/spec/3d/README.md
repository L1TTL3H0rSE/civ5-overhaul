# S1a — analytical handoff for the 3D stack measurement

Role: **ANALYST, mandate 14a**. S1b and S1c receive `client/spec`, not the
analyst's programs, extracted assets, executable analysis or a ready-made importer.
Profile **S1-3D-v1** is a small real-data scene plus a precisely specified terrain
and lighting convention. It makes the two implementations comparable; it does
not claim a faithful reconstruction of the full native map renderer.

Read in this order:

1. [Scene and common conventions](s1-scene.md).
2. [Asset identities](assets.json), then the eight [format contracts](contracts/).
3. [Vector semantics](vectors.md) and `contract-vectors/S1-*.json`.
4. [Measurement protocol and ordered handoffs](s1-measurement-protocol.md).
5. [Assessment form](s1-assessment-template.md) and [coverage/verification](verification.md).

The earlier FPK and DDS contracts remain authoritative for their existing
families: [FPK](../fpk-container.md), [DDS](../texture-and-font-formats.md).
The map extension starts after the header covered by C2-GAME-menu-15–24.
Nothing here changes M1/M2, native package precedence, the selected gamecore,
BV1 pins, or the stack decision. BV1 tested the menu path; its Sleep/vsync
comparison was not a 3D GPU benchmark.

## Evidence and conventions

Use the [existing provenance definitions](../contracts/README.md). Each numbered
rule has one primary class; a supporting observation does not promote its scope.
`CORPUS-public` references have a URL and named section in
[public-sources.md](public-sources.md). `DATA` means an observation or calculation
from the named, hashed installed files. `BINARY` identifies a bounded static
area, never a runtime observation. `UNKNOWN` cannot be a passing vector.

Rules marked `CORPUS` with evidence **S1-CONVENTION** are requirements newly
written in this specification, not discoveries about Civilization V. They fix
the scene, terrain approximation, sampling boundaries, lighting and benchmark
procedure identically for both implementers. Keep their counts separate from
native findings. In particular, successfully drawing the prescribed terrain
does not resolve native terrain-piece composition or native shader mathematics.

No asset payload, production implementation, native code listing, process
address or private analysis location belongs in this handoff. Hashes of decoded
buffers are measurements; they are not redistributed buffers. Runtime file
locations must be supplied by the owner. A path beginning `game/` is relative to
that read-only installation. `container::entry` identifies a single FPK member.

## Validation

From the repository root:

```text
python client/tools/contract_vectors.py --suite 3d --self-test
python client/tools/contract_vectors.py --suite 3d
python client/tools/contract_vectors.py --self-test
python client/tools/contract_vectors.py
```

These commands validate schema, family registration, rule references and asset
membership only. They do not decode assets, run the 3D vectors, launch a renderer
or establish conformance. Implementers must independently execute the vectors
and report actual versus expected values. Do not count a skipped vector as a
pass. The unchanged default suite remains the C2/M1 vector suite.

All files in this directory are below 1 MiB. Rendered game images, imported
meshes, texture caches and measurement build outputs must remain outside Git.

## C6h addendum — later native world geometry

[C6h](../c6h-contract.md) supplies a renderer-independent native world basis for
the later loaded map, with [hashed matrices/results](../c6h-world-basis.json),
[camera and picking families](../c6h-vectors.md), and [remaining measurements](../c6h-unresolved.md).
Role remains **ANALYST 14a; implementers receive `client/spec` only**.

Native coordinates use world Z up, odd-row grid parity, a padded raster basis
with native .866/.2 scales and terrain-sampled height. This differs from S1's
declared radius-1, Y-up scene and its fixed 50-degree camera. Keep S1-3D-v1 and
all 303 benchmark vectors unchanged so the paired stack measurement remains
comparable. Adopt the C6h basis only for an explicitly qualified native-map path;
do not silently change S1's workload or call its height approximation native.

The owner EuroGiant/T128 profile is 166×118 with both wraps false. C6h computes
three non-collinear XY samples and Rome/neighbour XY, but cannot supply their
loaded ground Z or the completed owner camera matrix. Constructor/startup matrix
examples are labelled by phase. Normal 3D hover uses a Z=12 flat plane; it is
separate from a future renderer's terrain collision feature and from strategic
C6 picking. Ground Z, water surface, feature mesh height and Lua anchor Z offsets
must retain separate meanings.

C6h's 141 vectors pass schema/reference validation with explicit static-model
tolerances. No 3D renderer, engine or game ran during this analysis. S1 terrain
piece composition and native owner visual acceptance remain unqualified.
