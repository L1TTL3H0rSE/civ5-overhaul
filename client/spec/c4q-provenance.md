# C4q provenance and limits

ANALYST under mandate decisions 21/22(14a)/27/83/99 and the requested C4o/C7c/
C5d/C4p dependencies. Implementers receive `client/spec` only. Worktree launch
was `codex/C4q` at main `b04da6c`. The original game, mods, read-only database
copies, main worktree and concurrent CL9 code were not edited. The only main-
worktree write is the explicitly requested pipeline status file.

## Corpus and DATA first

Read C4p questions/evidence, C4o contract/handoff/unresolved, C7c contract/tail,
C2 Stack/Scroll/Text/Texture/Layout, progress/TextButton families, C4j VFS rules
and winners, and REPORT's C4p/C5d sections before area analysis. Source candidates
were reselected through the existing C4j mount/import inputs; this did not
establish a fresh Steam activation capture.

[c4q-data.json](c4q-data.json) contains 28 file identities, selected source paths,
font/glyph metrics, the two frozen layout scenarios, ten Bar expectations,
the exact localization row/call, SP read profile, and a fresh 147-package FPK
table inventory. All 28 source hashes were rechecked after generation.
Database connections used SQLite read-only immutable URIs. Queries were
`SELECT * FROM IconFontMapping`, `SELECT * FROM IconFontTextures`, and exact
LocalizedText tag selections for TXT_KEY_AT_WAR_WITH and TXT_KEY_IGE_IGE.

Key identities:

| Input | SHA-256 |
|---|---|
| CivilizationV_DX11.exe, installed and supplied analysis copy | `5676bbd768f03f5a3b35bacbd9bddb1aa2e1610ed7bf47da14edc15d685c27bf` |
| CvLocalizationWin32Final Release.dll | `9b783bc3828f3e56b9a117cd59fb4e8957b485da24569deb01a988db4c50eac4` |
| modded.db | `91a0816138851fac5c5cb0f08ab5ceb3d8e52087e0fde918a62ea17c08cc29e4` |
| localization.db | `38fcd7bbb2d78e9e031ef3e1458a283eca5a6d116c01ebe4b4b6ab3a0d0e466b` |
| selected CP Blank.dds | `b690f8c884b069cd32c90d3a023198fea9fc894c5075545e87e2539b1323662c` |

The retained C4p control JSON and preview are **client observations**, not native
reference frames. Their text/visibility/size inputs were used for explicitly
conditional arithmetic. Font and icon metrics independently reproduce all 20
retained TopPanel text dimensions. The 147 FPK tables were read without disk
extraction; table hashes, package sizes and names are preserved, not binary
positions. No loose or packed Blank-index.dds was found. A different packed
blank.dds is recorded so it cannot silently replace the selected CP file.

## Static areas

Ghidra **11.0.3**, private copy of the prior C7c analyzed EXE project, target
identity checked, no target execution and no new whole-binary analysis.
There were **27 headless invocations** and **74 completed decompilation export
records**. Record count is not a count of independently proved functions or
passing behaviors. Every relevant branch was checked against assembly;
decompiler prototypes and omitted branches were not treated as contracts.

| Binary area | Evidence read and conclusion | Qualification |
|---|---|---|
| UI-C4Q-STACK-ATTACH | Stack child attachment normalizes growth-axis anchors; outside exemption preserved. | High; fresh branch inspection. |
| UI-C4Q-STACK-FLOW | Growth-vector table, zero/hidden/outside tests, signed projection, pre/post-advance selection. | High; finite unwrapped domain only. |
| UI-C4Q-STACK-EXTENT | Separate control-size and outer-bound unions; offsets and reverse padding. | High; calculated rectangles, not pixels. |
| UI-C4Q-STACK-ANCHOR/DRAW | Common anchoring followed by reversed flow-origin shift; draw/update traversal preserves list order and local offsets. | High; no post-attachment anchor mutation claim. |
| UI-C4Q-TEXTBUTTON-SIZE | Text setter copies layout dimensions and calls anchoring. | High; fresh export plus C7c/C2 ancestry. |
| UI-C4Q-BAR-PIECES/DRAW, UI-C4Q-BOX-DRAW, UI-BAR-PERCENT | Bar construction creates Box pieces; initialization colors them; draw order and percent geometry checked. | High for geometry/submissions. GPU coverage remains UNKNOWN. UI-BAR-PERCENT is the rechecked C4a Bar percent area. |
| UI-C4Q-SCROLL-ZERO/CHROME/VALUE | Internal-size zero denominator branch, exact ratio-zero chrome test, stored-value reapplication and finite clamp. | High for public ratio/state. Zero step arithmetic excluded. |
| UI-C4Q-TEXTURE-COMPANION/FALLBACK | Marker parse, filename construction, common VFS open, companion-success branch, missing/failed companion alias and base-failure path. | High; assembly required because decompiler omitted the companion branch. |
| UI-C4Q-NET-MEMBERSHIP | Lua boolean adapter, backend/session checks and keyed member lookup. | High; no human/alive substitution. |
| UI-C4Q-NET-SP-START | Mode-0 startup, concrete backend/session creation, local-member insertion and listener's single-player selection. Public ICvPreGame1/gameType and GameTypes declarations identify the branch. | High for successful ordinary SP startup; actual save-load receipt remains a proposal. |
| UI-C4Q-NET-PING/HOTJOIN | Concrete transport-mode ping branch and pending/joining collection queries/reset. | High for stated local/empty-collection profile. |
| UI-LOCALE-MISSING-ARGUMENT/FORM-OUTPUT; UI-C4O-LOCALE-RETURN | Rechecked retained C4o DLL argument/form/UTF-8 exports and EXE wrapper against the same DLL identity; missing selector fails the entire form and pushes one empty string. | High static evidence; DLL was never loaded/executed. |

UI-TEXT-METRICS/GLYPH, UI-C4L-TEXT-LAYOUT and UI-C4J-VFS are inherited bounded
areas, applied with fresh file/data identities. No binary address, binary
offset, disassembly or decompiled code is included in these deliverables.
The new formulas are short behavioral descriptions, not copied code.

Two Ghidra limitations are retained in the private audit: an early inspector
attempted to read an uninitialized memory block and failed; a corrected static
inspection followed. A Bar-constructor export reported a preexisting function-
boundary conflict; its instructions were inspected separately, and the called
Box constructor/draw routines were exported. Neither successful process exit
nor a decompiler's inferred signature was used to hide these limitations.

## REA, gates and storage

REA made **6 static/session tool calls**: two session inspections, one open,
one procedure-assembly attempt, one complete evidence bundle, one close.
The procedure request failed admission because the supplied target path traversed
the analysis junction. No REA deep-analysis result was used. Its provider also
advertised a system-drive runtime location, so retrying with a changed target
path would not have established compliance with the disk rule. The complete
failure bundle was saved before `close_binary`; close returned successfully.
The advertised runtime directory was absent when checked afterwards. No REA
registration/configuration was changed, and no dynamic tool was called.

All authored analysis files and the private Ghidra project reside on the E:
analysis junction. Ghidra used Java 17 with MAXMEM=3G and temporary/cache/user
directories there. There were **29 recorded admission checks**, including open,
project copy and all headless launches. Minimum observed free commit was
**22650.01 MiB**, C free **65.31 GiB**, E free **508.66 GiB**, above the required
8192 MiB / 30 GiB / 100 GiB thresholds. **Gate waits: 0**; no below-threshold
recheck occurred, so no 60-second wait cadence was needed.

One read-only FPK helper import emitted a bytecode cache under client/tools.
That new cache was moved to the analysis directory after checking both literal
paths; no source was changed or file deleted. Subsequent helpers used Python
`-B`. No monitor was created, no process killed, and every headless command
completed. No game/engine/DLL harness, CEG, live memory, downloads or npm/npx.

## Validation and delivery

Seven new computational families, **37 rules = 30 resolved + 7 UNKNOWN**,
**152 vectors**. The isolated c4q self-test passes 7 synthetic family sets and
54 rejection cases; all 11 suites and self-tests pass. The inherited ten suites
retain 140 byte-identical vector documents and 4701 vectors. The combined
inventory is 4853 vectors. Validator checks schema/provenance/coverage/references
only, with no renderer or gameplay execution.

The final self-review checked scope, numerical boundaries, provenance classes,
UNKNOWN exclusions, private-reference leakage, new-file size limits and the
minimal additive validator integration. This was self-review, not an independent
agent review. Three local commits separate contract/data, families/vectors, and
handoff/report. No push or merge. Pending measurements are fully listed in
[c4q-unresolved.md](c4q-unresolved.md).
