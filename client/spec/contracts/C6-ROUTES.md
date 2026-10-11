# C6-ROUTES — C6e bounded rules and explicit topology stop

ANALYST under 14a. Sources: [provenance](../c6e-provenance.md).

| Rule | Class | Evidence | Required observable behavior |
|---|---|---|---|
| C6-ROUTES-01 | BINARY | UI-C6E-ROUTE-CONSUMER; UI-C6E-ROUTE-CACHE | A route draw requires a qualified per-plot cached geometry key, an enabled road/rail cache flag and a matching geometry-list entry. Emit all geometry entries in that list. A Routes DB row or neighbor connection mask alone is not that geometry. The stage samples no route DDS; it transforms supplied artwork vertices with pan/zoom and uses a supplied-color shader. |
| C6-ROUTES-02 | BINARY | UI-C6E-ROUTE-CONSUMER; UI-C6E-ROUTE-CACHE; UI-C6E-ROUTE-SHADER | Given qualified geometry and current route/pillage facts, color precedence is: pillaged => (.4,.1,.1,1); otherwise route absent => (.2,.2,.2,.4); otherwise route type 1 => (.3,.2,0,1); otherwise => (.2,.2,.2,1). These are float32 constants and source RGBA, before C6-PIPELINE blending/target conversion. Pillage takes precedence over the absent-route branch. In the two pinned DB profiles route 0 is ROAD, 1 is RAILROAD. |
| C6-ROUTES-03 | CORPUS | CvPlot.h m_aeRevealedRouteType/m_bRoutePillaged; CvPlot.cpp getRevealedRouteType/setRevealed/serialization; DATA Routes | Active-team remembered route type is available on revealed-hidden plots; pillage is a current singleton, not a remembered team field. Remembered type does not authorize current pillage, topology, bridge ownership or all neighbor route facts. A hidden route may supply its remembered identity to later qualified geometry, but C6e does not make hidden native route meshes drawable. |
| C6-ROUTES-04 | UNKNOWN | A6-C6E-ROUTES | Road/rail mesh generation, width, joins, dead ends, mixed road/rail connections, pillage geometry changes and bridge/crossing topology remain UNKNOWN. Capture existing isolated/dead-end, straight, bend, three-way and mixed road/rail cases plus one river crossing, with both intact/pillaged cases where already present. Preserve per-plot route/pillage/river/owner facts, full vertex/index buffers and all draws for the geometry key. Check whether a bridge is a separate primitive or the same planar route strip. Do not invent a six-neighbor polyline as native geometry. |

Computational group: `color` (ten or more cases, 0.000001 tolerance).
Provider groups: `geometry-provider`, `remembered-route` (three or more each).
They test refusal/availability as well as supplied values. No vector asserts
that an UNKNOWN mesh has been produced. C6f stops this layer before drawing
unless separately supplied geometry has qualified provenance.
