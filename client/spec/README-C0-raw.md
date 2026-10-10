# C0 raw site dumps — kept out of git

38 files / 32.8 MB of per-call-site dumps (`ui-api-sites-*.json`, `ui-control-method-sites-*.json`,
`ui-excluded-references-*.json`, `ui-gamecore-references-*.json`) were moved out of git after the C0 merge: they are regenerable
deterministically with `python client/tools/ui_catalog.py` from the owner's installed corpus (`corpus-manifest.json`), and the catalogs
that summarize them (`ui-api-catalog.*`, `ui-api-entries-*.json`, `ui-api-table-001.md`, `ui-unknown-api-001.md`) stay here.
Archive: `host/work/c0-catalog-raw.zip` (ignored), sha256 `12a9f40717cb8e670cd8a5091ed5dc9ff7f3209fef576e204f3ee84a9cb5d148`, 1.9 MB zipped.
