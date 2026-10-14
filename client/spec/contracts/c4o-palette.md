# C4-NAMEDPALETTE — Named font-palette selection

Computational family. Synthetic palette inputs test the native resolution contract; owner DATA vectors use the bounded unchanged loose-XML palette profile, not a live registration/pixel claim.

| Rule | Class | Evidence | Required observable behavior |
|---|---|---|---|
| C4-NAMEDPALETTE-01 | BINARY | UI-C4O-PALETTE | For an initialized TextControl, SetColorByName hashes the name and copies a complete four-entry font palette. Search context named palettes first, then active skin stack newest first, enabled layers0 then1 within each skin, then global palette. Miss copies the context default palette. Mark text dirty and rebuild; no scalar XML color or gameplay Colors fallback. |
| C4-NAMEDPALETTE-02 | DATA | c4o-palette-data.json; game/Assets/UI/InGame/WorldView/MPList.xml:2,53 | Owner loose XML declares Beige_Black_Alpha but no ColorSet named White or COLOR_NEGATIVE_TEXT. MPList Name declares Beige_Black_Alpha, whose Color0 is Beige (255,255,200,255) and Color1 Black with alpha200. White scalar and database negative color exist in other namespaces. Under unchanged supplied registrations both missing named-palette requests select the context default. |
| C4-NAMEDPALETTE-03 | UNKNOWN | MEASURE-C4O-PALETTE | Capture dynamically registered palettes, complete context/skin stack and raster colors in a future permitted session. Do not infer arbitrary names, context inheritance or per-state rendering from the two owner misses. |

All vectors are declarative analyst expectations. `contract_vectors.py` validates schema/references and per-rule coverage; UI/engine behavior is NOT RUN. See [C4o provenance](../c4o-provenance.md) and [unresolved proposals](../c4o-unresolved.md).
