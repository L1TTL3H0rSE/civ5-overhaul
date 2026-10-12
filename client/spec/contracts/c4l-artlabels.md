# C4-ARTLABELS — C4l addendum: landmark state spelling

Computational family. ANALYST 14a. This corrects two C4j expected vectors
without editing their input/expected bodies or the original registry file.
The input parser and Lua display exporter have different names for key 2.

| Rule | Class | Evidence | Required observable behavior |
|---|---|---|---|
| C4-ARTLABELS-01 | BINARY | UI-C4L-ART-STATE-INPUT; DATA case-sensitive state strings | Landmarks input State=UnderConstruction maps to key 2, Constructed to 4, Pillaged to 8. Other qualified strings, including the spaced Under Construction and case variants, use key 1. Do not change the installed DATA input spelling. |
| C4-ARTLABELS-02 | BINARY | UI-C4L-ART-LABEL; DATA exporter string table; C4-RENDERAPI-15 | Export key 2 as StateName="Under Construction", key 4 as Constructed, key 8 as Pillaged, otherwise AnyState. This is the Lua selector label, not the input parser spelling. Existing sparse numeric era/state keys and shared node reuse remain C4-ARTREG rules. |
| C4-ARTLABELS-03 | DATA | c4l-art-labels.json; original art-registries.json; c4l-supersessions.json | Applying only the supplied StateName correction changes 141 values in Improvements and leaves the other five registry payloads unchanged. Improvements still has 56 rows and canonical SHA256 1913db1df04007f090ebe018b097dc173905f797993bf336150e4ac5abd7338d. Preserve original C4-ARTREG.era-state-canonical and C4-ARTREG.owner-landmark-registry-hashes bodies as superseded historical expectations; run their C4l replacements against the corrected contract. No native runtime PASS is implied. |

Canonical JSON hashing retains C4j's UTF-8, sorted object keys and compact
separators. JSON encodings of integer map keys remain integer keys in Lua.
The correction changes labels only, not source DATA, keys, ordering, models,
attachment counts, era names or registry identity rules.
