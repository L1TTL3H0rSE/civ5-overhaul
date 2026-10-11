# C6 strategic-view families

ANALYST C6a. C6b consumes these contracts after C4b. Existing C2/C4 and S1
files are unchanged. Run `python client/tools/contract_vectors.py --suite sv`
and the same command with `--self-test`. The default suite remains C2/C4;
the 3D suite remains separately selected with `--suite 3d`.

| Family | Kind | Rules | CORPUS | DATA | BINARY | UNKNOWN | Vectors |
|---|---|---:|---:|---:|---:|---:|---:|
| C6-VIEW | Provider | 9 | 5 | 0 | 2 | 2 | 21 |
| C6-PLOT | Computational | 9 | 7 | 0 | 0 | 2 | 42 |
| C6-HEX | Computational | 10 | 1 | 0 | 6 | 3 | 24 |
| C6-ART | Computational | 10 | 1 | 3 | 5 | 1 | 53 |
| C6-LAYERS | Computational | 13 | 6 | 0 | 5 | 2 | 44 |
| C6-INPUT | Provider | 10 | 6 | 0 | 2 | 2 | 29 |
| C6-PATH | Provider | 6 | 5 | 0 | 0 | 1 | 12 |
| Total | 7 families | 67 | 31 | 3 | 20 | 13 | 225 |

There are no new CORPUS-public or MEASURED rules. All 54 resolved rules have
at least one vector; UNKNOWN rules have none. Computational families exceed
the ten-vector floor; providers exceed the three-vector floor. Provenance
classes count rule rows, not repeated citations or vector multiplicity.

Vectors describe explicitly supplied states, core results, candidate DATA
joins and bounded native observations. They do not assert that the loaded
primary save contains each synthetic state. `expected.results` preserves
Lua return arity: `[]` is zero results, `[[]]` is one empty table. Named
stimulus fields such as renderer pan, native-hit result or supplied core
path are harness inputs, not new engine ABI fields. Partial expectations
assert only the listed observations. Scene, CPU enqueue and GPU draw order
are distinct assertions.

Core paths are supplied results in these vectors; the pathfinder is not
reimplemented. Texture candidate lists do not resolve mount winners. Bitmap
size is not hex picking geometry. Artifact hashes are DATA identities, not
runtime pixel hashes. Runtime native/implementation outcomes remain NOT RUN.

Validation checks JSON shape, minimum counts, finite values, unique IDs,
profile asset/source references, known resolved rule references, BINARY
confidence and absence of private analysis references/addresses in vectors.
It does not execute their expected behavior. The existing self-test checks
rejection cases and family parsing with the selected registry; no validator
predicate is relaxed for this suite.

Acceptance, regions and tolerances are in `sv-contract.md`; commands and
gaps in `sv-command-map.json`; ordered implementation in `c6b-handoff.md`;
native capture gates in `c6a-unresolved.md`. Do not report schema PASS as
behavioral or pixel PASS.
