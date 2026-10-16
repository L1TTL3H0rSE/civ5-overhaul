# C4-QTEXTURE — missing companion index

ANALYST 14a. Valid loaded base DDS and bounded BC marker; second named lookup uses the inherited C4j VFS.

See [C4q contract](../c4q-contract.md) and [data](../c4q-data.json).
Every numerical result is a contract expectation, not an original-client run.

| Rule | Class | Evidence | Required observable behavior |
|---|---|---|---|
| C4-QTEXTURE-01 | BINARY | UI-C4Q-TEXTURE-COMPANION; UI-C4J-VFS | For a BC-tagged base texture, request stem-index.extension through the ordinary named-file VFS independently of the selected base source. Same-source identity is not a native prerequisite. Use C4j path/mount/import/package ordering for each name. A cache hit returns the retained resource without a new selection. |
| C4-QTEXTURE-02 | BINARY | UI-C4Q-TEXTURE-FALLBACK | If the companion lookup returns no file or companion texture creation returns no handle, retain the loaded base texture, use its own logical dimensions, alias companion handle to base, leave paired=false and retain the parsed marker. A valid companion gives paired=true and logical dimensions index dimensions times marker tile size. Missing companion does not take the base-failure diagnostic branch. |
| C4-QTEXTURE-03 | DATA | c4q-data.json blank/blank_scan | Selected CP Blank.dds and the EUI loose duplicate have the same hash, 132 bytes, BC001, uncompressed RGBA8, 1x1 and zero alpha. Current scan: 147 FPK tables, no parse failures, no loose or packed Blank-index.dds. One different packed blank.dds exists but is not a license to replace the selected CP resource. Expected selected logical size is 1x1 with paired=false. |
| C4-QTEXTURE-04 | BINARY | UI-C4Q-TEXTURE-FALLBACK | Null/empty texture name returns no resource. Failure to load/create the base texture follows a load diagnostic and returns the manager fallback resource; it does not manufacture a blank matching requested dimensions. Exact fallback pixels/dimensions are not qualified here. |
| C4-QTEXTURE-05 | UNKNOWN | MEASURE-C4Q-TEXTURE | Later capture selected base/companion identities, logical dimensions, paired flag and pixels for the exact transparent Blank. Qualify malformed companion contents, device failure and manager fallback pixels separately; no original GPU sampler behavior is asserted by the source alpha bytes. |
