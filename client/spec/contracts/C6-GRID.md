# C6-GRID — C6e gap composition

ANALYST under 14a. Sources: [provenance](../c6e-provenance.md).

| Rule | Class | Evidence | Required observable behavior |
|---|---|---|---|
| C6-GRID-01 | BINARY | UI-C6C-TERRAIN-PLACEMENT; UI-C6E-GRID-DISPATCH; UI-C6E-FOG-DRAW; UI-C6E-BORDER-DRAW | Grid on insets normal terrain around its unchanged center as C6-TERRAIN-03. Rivers, owner borders and fog keep their own full-size geometry. A sample in a gap receives no terrain fragment; its destination remains the earlier destination until a later covering pass blends/writes it. It is not a sample from transparent terrain alpha: terrain shader output alpha is always 1 inside its triangles. Picking uses unchanged centers and is independent of the inset. |
| C6-GRID-02 | BINARY | UI-C6E-GRID-ENTRY | The strategic entry queues a stage named Clear before its Strategic View stage. This identifies a clear-labelled packet; the label alone does not qualify its actual GPU operation, target, selected attachment, clear execution or final gap color. Do not promote the C6d diagnostic black background to measured native output. |
| C6-GRID-03 | UNKNOWN | A6-C6E-BASE | Add only a grid-on counterpart to the existing base capture. At one interior gap and one visible/hidden frontier, record pixel history from Clear through terrain, border, fog and resolve, including initial/clear color, attachment formats and sample count. This closes the remaining destination/coverage gap; a separate grid texture request is not justified by the inspected dispatcher. |

Computational group `composition` uses explicit synthetic destination colors
and covered/not-covered samples (at least ten cases), with C6-PIPELINE blend
semantics. It validates conditional composition, not raster sample ownership.
Provider group `clear-request` records three distinct unsupported promotions.
