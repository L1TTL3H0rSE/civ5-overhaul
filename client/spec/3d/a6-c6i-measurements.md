# A6 C6i measurement addendum — run 2

**NOT RUN — ANALYST 14a.** Parts A and B did not produce captures. The
requested P2 profile was not established at preflight; no game was launched.
See [the A6 disposition](../a6-gpu-measurements.md). Implementers receive
`client/spec` only; there are no private capture artifacts to consume.

| Proposal | Existing UNKNOWN rule | Result |
|---|---|---|
| A6-C6I-SURFACE | C6-TERRAIN3D-08 | NOT RUN; no composed terrain resource or loaded samples. |
| A6-C6I-MESH | C6-TERRAIN3D-09 | NOT RUN; no mesh, partition, topology or LOD observation. |
| A6-C6I-COAST | C6-TERRAIN3D-10 | NOT RUN; no native shoreline conversion or transition samples. |
| A6-C6I-MATERIAL | C6-MATERIAL3D-05 | NOT RUN; no texture/sampler/weight/projection observations. |
| A6-C6I-LIGHT | C6-MATERIAL3D-06 | NOT RUN; no lighting constants or shadow bindings. |
| A6-C6I-ATMOSPHERE | C6-MATERIAL3D-07 | NOT RUN; no fog distance domain, ramp or equation. |
| A6-C6I-WATER | C6-WATER3D-05 | NOT RUN; no surface/depth/normal/time or blend observations. |
| A6-C6I-FOAM | C6-WATER3D-06 | NOT RUN; no foam geometry, joins, phase or suppression. |
| A6-C6I-RIVERROAD | C6-RIVERROAD3D-06 | NOT RUN; no curve, draping, part selection or crossing. |
| A6-C6I-FOW | C6-FOG3D-05 | NOT RUN; no knowledge-qualified masks or transitions. |
| A6-C6I-FEATURES | C6-FEATURE3D-10 | NOT RUN; no instance placement, variants, density or culling. |
| A6-C6I-ARTCONTINENT | C6-FEATURE3D-11 | NOT RUN; no loaded continent/art selection observation. |

Zero rules resolved, zero new vectors, zero capture IDs. Existing contracts,
qualified static arithmetic and UNKNOWN gates are unchanged. No textures,
shader code, addresses or game pixels are published. The S1 capture identity,
camera, viewer/team, effective graphics state and discriminating-case protocol
has not been executed; an existing asset catalog or passing arithmetic check
does not replace it. Additional views/time samples absent from the permitted
HUD capture must remain unavailable until separately authorized.
