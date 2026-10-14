# C4-UNITERA — Owner-team era unit icons

Computational family. Scope: valid owner and era-only unit variation; all15 loaded era-enabled types have cultural variation off. The120 DATA projections are hypothetical team-era inputs, not a claim about current player0 era.

| Rule | Class | Evidence | Required observable behavior |
|---|---|---|---|
| C4-UNITERA-01 | BINARY | UI-C4O-UNIT-ERA | For era variation, resolve the real owner player to its team and read that team current era. Do not use technology popup era, active player when owner differs, civilization art-style prefix, or a fixed modern era. Existing C4l no-era selection remains unchanged. |
| C4-UNITERA-02 | BINARY | UI-C4O-UNIT-ERA | For era-only variation search base + underscore + trimmed uppercase Eras.ArtPrefix from current era downward, taking first existing art. If current era>=LAST_UNIT_ART_ERA and no match or matched era<current, try base_LATE; an existing late record replaces an earlier-era candidate, absence retains it. If none, try base, then ART_DEF_UNIT_SPEARMAN. Do not clamp the era to LAST_UNIT_ART_ERA before the search. |
| C4-UNITERA-03 | BINARY | UI-C4O-UNIT-ERA; C4-UNITICONS-02/03 | Selected art portrait overrides Units portrait/atlas iff art index>=0; flag independently overrides iff its offset>=0. SQL NULL indices retain native -1 defaults. Empty atlas does not negate a nonnegative index. Return index followed by atlas, not an art dictionary index. |
| C4-UNITERA-04 | DATA | c4o-unit-art.json; db/modded.db | The supplied database has15 era-enabled unit types, all cultural-variation0,8 eras and LAST_UNIT_ART_ERA=4. Every one of the120 listed candidate sequences and returned portrait/flag pairs follows rule02 with that immutable data. Worker base double underscore is significant; modern worker art is first available at era5 and remains selected for6/7 when late is absent. |
| C4-UNITERA-05 | UNKNOWN | MEASURE-C4O-UNIT-ERA | Combined cultural+era variation, invalid/missing owner, absent final fallback and embarked/strategic representatives remain outside this scope. Later record real owner/team/era, candidate sequence, selected row and returned pair; no fabricated owner state or default-era fallback. |

All vectors are declarative analyst expectations. `contract_vectors.py` validates schema/references and per-rule coverage; UI/engine behavior is NOT RUN. See [C4o provenance](../c4o-provenance.md) and [unresolved proposals](../c4o-unresolved.md).
