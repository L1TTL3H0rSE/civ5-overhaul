# C1 asset measurement tools

Python 3.11+ standard library only; tested with the installed Python 3.13.
Run from this worktree. These tools read data files and produce metadata,
contracts and hashes. They never launch/import the launcher, execute Lua/SQL
from the game, load DLLs, analyze executables or extract assets to disk.

```powershell
python -m unittest discover -s client/tools -p 'test_*.py'
python client/tools/asset_inventory.py
```

The second command recreates `asset-inventory.json/.md`,
`fpk-test-vectors.json`, `texture-font-test-vectors.json`,
`ui-asset-closure.json/.md` and `asset-manifest.json` in `client/spec`.
It does not rewrite the two explanatory format contracts. The source roots
can be supplied with `--game`, `--mods`, `--cache`, `--launcher`; `--out`
selects the metadata output directory. Use an output path inside C1.
Unchanged input files produce byte-identical generated artifacts, without
timestamps or directory-enumeration order in the output.

The cached mod registry identifies Enabled=Activated=1. The cached debug
database supplies presentation table rows. Both are opened immutable/read-only;
the tool rejects databases with journal/WAL/SHM sidecars and detects size/mtime
changes in content-read inputs during the scan. These are last-session snapshots,
not a new engine observation. No save or user-history database is read.

Each output is checked against the 1 MiB cap before writing. Manifest rows
intern directory prefixes: combine `directories[row[0]]` and `row[1]`, then
expand its first component through `roots`; row[2] is size, row[3] full SHA256.
This is lossless path representation, not omitted files or truncated hashes.
It covers physical content-read files, including entire FPK containers; virtual
entry hashes are additionally in FPK/format vectors and closure records.
Files counted only through directory metadata, including executables, do not
receive content hashes and are explicitly outside content analysis.

In the closure JSON, integers in roots/assets/edges address `files[]`; each
record has its full loose path or `package::entry` location, bytes and SHA256.
Packed records additionally provide the package path and absolute byte offset.
The separate static and dynamic-atlas candidate totals are payload bytes,
not a proved exact minimum, GPU allocation or whole-package memory requirement.
Lua asset call sites record file/line/operation only; no game source text is
copied and arguments are not evaluated.

Measurement errors fail the command or are retained in explicit parse/error
fields. In particular, the source comment-only EUI XML placeholder remains a
documented parse gap; no source file is repaired. Missing references, equal
priority candidates, optional contexts, shader and dynamic-loading gaps remain
UNKNOWN/PARTIAL. The tests use only original synthetic bytes and trees under
`client/tools`, then remove their own temporary fixtures.

Provenance: the requested `d579aa4` plan snapshot contains decisions 21/22 and
§9a/§9b, but not decision 27 or §8n. The owner's C1 brief is the authority for
the newly selected client track. No C0 worktree or artifacts were read or
modified; context paths were derived directly from the installed files.
